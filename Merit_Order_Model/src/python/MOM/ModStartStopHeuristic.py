# -*- coding: utf-8 -*-
import math
import numpy as np
import numba
from MOM import Mod4CreateStack
from MOM import Mod1RunModel

@numba.jit(nopython=True, cache=True)
def StartStopHeuristicThree(InitialDispatch, FinalDispatch, MC_Min, VC_Min, VC_Max,
            Cap_Min, Cap_Max, Act_Gen, MarkupFactor, CommittedProduction,
            MSGShare, StartStatus, ExportOppLoss, PlantList, PriceRegions, StackPrice, StackUIndex,
            StackCumCapacity, UnitPrice, StartHeuristic, StartCost, HoursOffline, EPrices,
            nStartStopLoops, nStartStopIterations, LastOppLoss, StepSizeD, T, Uprmax, Umax, StepSizeHR, Tstart, StepSize,
            nPriceRegions, RecoverStartDummy,UnitAddOn, StartExp, season,resPlants,waterValue, resAvailability, storageCapacity, caesFuel, nCountries, ASCommitted,ASStorageCom, CapShareAll, startCostAllocation: int):
    
    #Variables to calculate the opportunity losses for a power plant. Based on the prices that is determined in the previous function...  
    StartExpOpti    = np.zeros(Umax, dtype= float)
    OppLoss         = np.zeros(Umax, dtype=float)
    OppLossID       = np.zeros(Umax, dtype=np.int16)
    storageProduction  = np.zeros((nCountries, StepSizeHR,5), dtype = float)

    # ====================================================================================================================================================
    #Looping through each Price region...                  
    for PR in range(nPriceRegions):
        
        #=================================================================================================================================
        if StartHeuristic[PR] > 0: #This IF statement is given so that we can skip the startstopheuristic to particular PRs if needed..   
            nUnits          = np.int64(Uprmax[PR]) #Total no. of units 
            
            #Getting the power price for the price region which was determined in the previous function using the MO created for one day.
            PowerPricePR    = EPrices[:, PR]              

            #=============================================================================================================================
            #If nStartloops == 0 means this part is executed only during the first iteration. The below part is neglected afterwards.           
            if nStartStopLoops == 0:
                for Uindex in range(nUnits):
                    U = StackUIndex[0, PR, Uindex+3] #Unique plant ID of plant that is present in the stack. 
                    #=====================================================================================================================
                    #if the current unit is a normal conventional type and not hydro... It is then Optimized. CHPs are also not optimized. 
                    if PlantList.FT[U] < 13 and PlantList.CHP[U] - season < 1 and PlantList.MUSTRUN[U] == 0:
                        InitialDispatch[U,:], StartExp[U], HourlyRevenues, OptimalRevenues  = OptimalDispatch(PowerPricePR, MarkupFactor, MC_Min, VC_Min, VC_Max, StartCost, MSGShare, StartStatus[U], HoursOffline[U], U, StepSizeD, Cap_Max,CapShareAll[U,:], False)
                        #InitialDispatch is the dispatch pattern optimized in the above function. 
                        
                #=========================================================================================================================                
                #After the plants are optimized in the above step. Its initial dispatch is used to calculate its actual cost and capacity. 
                #The cost and capacity is calculated per hour per price region below. 
                        
                for H in range(StepSizeHR):
                    UnitPrice, PlantList, Act_Gen, FinalDispatch, CommittedProduction = DefineCostAndCapacity(StackUIndex, PlantList, Cap_Min, Cap_Max, Act_Gen,\
                        UnitPrice, VC_Max, MC_Min, MarkupFactor, InitialDispatch, CommittedProduction, FinalDispatch, StartCost, nUnits, StepSizeHR, H, PR, UnitAddOn, season,ASCommitted, startCostAllocation)
            
                    #The plant list with updated Actual plant capacity and marginal cost is used to create a new merit order for each hour...
                    StackUIndex, StackPrice, StackCumCapacity = Mod4CreateStack.SetStackCurveInput(PlantList, StackUIndex, StackPrice, StackCumCapacity, H, nUnits, PR)                        

                    for Uindexx in range(1, Uprmax[PR]-3): 
                        if StackPrice[H, PR, Uindexx] > StackPrice[H, PR, Uindexx +1]:
                            print('price error')
                        if StackCumCapacity[H, PR, Uindexx] > StackCumCapacity[H, PR, Uindexx +1]:
                            print('capacity error')    
            #===========================================================================================================================================
            #The hourly merit order is created only in the above part i.e. only during the first iteration. 
            #In the below section the plants are only optimized i.e. they are shifted to the right or left in the merit order. 
            #IF the nstartstoploops is other than zero (this part is executed everytime after the first iteration)
            #i.e. If the nstartstoploops is other than zero.
            else:
                for Uindex in range(nUnits):
                    U = StackUIndex[0, PR, Uindex+3]
                    if PlantList.FT[U] < 13 and PlantList.CHP[U] - season < 1 and PlantList.MUSTRUN[U] == 0:
                        InitialDispatch[U,:], StartExpOpti[U], HourlyRevenues, OptimalRevenues = OptimalDispatch(PowerPricePR, MarkupFactor, MC_Min, VC_Min, VC_Max, StartCost, MSGShare, StartStatus[U], HoursOffline[U], U, StepSizeD, Cap_Max,CapShareAll[U,:], False)
                        
                        #This Final dispatch is the dispatch of the previous run. (The value determined in the " DefineCostAndCapacity" ) 
                        #Just to compare the dispatch in the previous run and current run.
                        OptiDis         = FinalDispatch[U,:]

                        #If OptimalRevenue is bigger then OppLoss is -Ve (which means that the revenue obtained with the new dispatch pattern is preffered than the previous dispatch pattern)
                        #Comparing it with revenues that we got in the previous dispatch.
                        #OppLoss can never be positive. 
                        OppLoss[U]      = (np.sum(OptiDis * HourlyRevenues)- StartExp[U]) - OptimalRevenues #Comparing it with revenues that we got in the previous dispatch. 
                        OppLossID[U]    = U
                        
                        #OppLoss is an array that holds the Opportunity loss amount for all plants(its not country specific). If a plant has -Ve value it means that in the new  dispatch pattern is preffered for the that plant. 
                        #OppLossID is the array that holds the ID of the plants in the OppLoss array.                         
                        #If its zero, it means that the plant is already at the best dispatch pattern thats possible.                   

            #===========================================================================================================================================            
            
            if StartHeuristic[PR] == 3:
                nStartStopLoops += 1
                
                if nStartStopLoops > 1:
                    #Just to export a csv file to account for the Opportunity loss at each iteration. (per step of 8 days) 
                    ExportOppLoss[int(round((T - Tstart) / StepSize)), nStartStopLoops-2] = np.sum(OppLoss)
                    
                    #In this function, the unit commitment is changed for certain units based on the OppLoss determined above...
                    OppLoss, OppLossID, CommittedProduction, StackPrice, StackCumCapacity, StackUIndex, Act_Gen, FinalDispatch, UnitPrice, StartStatus, HoursOffline,\
                    LastOppLoss, RecoverStartDummy, nStartStopLoops = StartStopHeuristicPostprocessing(nStartStopLoops, nStartStopIterations, OppLoss, OppLossID, 
                        LastOppLoss, PlantList, PriceRegions, Uprmax, StepSizeHR, Cap_Max,
                        FinalDispatch, InitialDispatch, StackPrice, UnitPrice, MarkupFactor, Cap_Min, MC_Min, VC_Max, CommittedProduction, StackCumCapacity,
                        StackUIndex, Act_Gen, StartCost, Umax, StartStatus, HoursOffline, RecoverStartDummy, UnitAddOn, StartExp, StartExpOpti)

                if RecoverStartDummy == False:
                    StackPrice, StackCumCapacity, StackUIndex, UnitPrice, waterValue = changeHydroPrice(nPriceRegions, resPlants,StartHeuristic,PlantList,PriceRegions,Uprmax, StepSizeHR, StackPrice, UnitPrice,waterValue, MarkupFactor,Cap_Max,StackCumCapacity, StackUIndex, UnitAddOn, resAvailability, EPrices)
                    for C in range(nCountries):
                        PowerPricePR = EPrices[:,PriceRegions.Region[C]]
                        if storageCapacity[0,C] > 0: storageProduction[C,:,0],_ = Battery_Optimization(PowerPricePR, storageCapacity[0,C], storageCapacity[0,C]*2, 0.9, 20)
                        if storageCapacity[1,C] > 0: storageProduction[C,:,1],_ = Battery_Optimization(PowerPricePR, storageCapacity[1,C], storageCapacity[1,C]*4, 0.9, 20)
                        if storageCapacity[2,C] > 0: storageProduction[C,:,2],_ = Battery_Optimization(PowerPricePR, storageCapacity[2,C], storageCapacity[2,C]*6, 0.9, 20)
                        if storageCapacity[3,C] > 0: storageProduction[C,:,3], storageProduction[C,:,4],_  = CAES_Optimization(PowerPricePR,caesFuel[C,:], storageCapacity[3,C])
                        if C == 0: 
                            for storage in range(4):
                                if storage < 3:
                                    storageProduction[C,:,storage] *= ASStorageCom[storage,:]
                                else:
                                    for H in range(StepSizeHR):
                                         if ASStorageCom[storage,H] != 1: 
                                             storageProduction[C,H,storage] = ASStorageCom[storage,H]
                        
    return  Act_Gen, ExportOppLoss, CommittedProduction,\
            StackPrice, StackCumCapacity, StackUIndex, InitialDispatch, FinalDispatch, UnitPrice, StartStatus, HoursOffline, PlantList,\
            LastOppLoss, RecoverStartDummy, nStartStopLoops, StartExp, waterValue, storageProduction

#===================================================================================================================================================================    

@numba.jit(nopython=True, cache=True)
def CAES_Optimization(ePrices, fuelPrices, TC, storageMultiplier = 1):

    # ==================================================== INPUTS ======================================================
    CC              = int(round(TC * (123.6/160.1)))       #rescaled Capacity of the compressor
    max_storage     = int(round(TC * storageMultiplier * (1072/160.1)))      #rescaled Capacity of the storage
    fuelRatio       = 1.12                             #gas consumption per unit of power
    v_t             = 2.7                              #variable cost of turbine 
    v_c             = 2.3                              #variable cost of compressor 
    EinEoutRatio    = 1.800                            #ratio power generation versus compressed air input
    revenues        = 0                                #variable to calculate and store the revenues at each step 
    # ================================================ END OF INPUTS ===================================================
    
    usedGen         = np.zeros(len(ePrices))
    usedComp        = np.zeros(len(ePrices))
    t_prod          = np.zeros(len(ePrices))
    c_prod          = np.zeros(len(ePrices))
    storageLevel    = np.zeros(len(ePrices))
  

    while np.max(usedGen) >= 0:
        #Step 1: Determining the maxhour
        MAXhour = np.argmax(ePrices + usedGen) #Multiplying with usedGen in order to eliminate the previous hour

        #Step 2: Determining the range to look for minimum electricity prices
        minIndex = MAXhour
        maxIndex = MAXhour

        if minIndex > 0: #last hour of full storage before MAXhour or it goes to zero 
            while storageLevel[minIndex-1] < max_storage:
                minIndex -= 1
                if minIndex == 0: break

        if maxIndex < len(ePrices)-1 and storageLevel[maxIndex] > 0: #1st hour of emptystorage afterMaxhour else maxhour itself
            while storageLevel[maxIndex+1] > 0:
                maxIndex += 1
                if maxIndex == len(ePrices)-1: break

        #Step 3: Looking for the minimum price hour to operate the compressor 
        MINhour = np.argmin(ePrices[minIndex:maxIndex+1]+usedComp[minIndex:maxIndex+1]) + minIndex

        #Step 4: Calculating the MC
        MC = fuelPrices[MAXhour // 24] * fuelRatio + v_t + (ePrices[MINhour]+v_c)/(EinEoutRatio)
        
        if ePrices[MAXhour] <= MC:
            usedGen[MAXhour] = -5000
            continue

        #Step 5: # Determining the Operational Bottlenecks

        if MINhour < MAXhour:
            storageConstrain = max_storage - np.max(storageLevel[MINhour:MAXhour])

        elif MINhour > MAXhour:
            storageConstrain = np.min(storageLevel[MAXhour:MINhour+1])

        else:
            storageConstrain = max_storage #bypassing the storage

        bottleneck = min(storageConstrain, (TC-t_prod[MAXhour])/EinEoutRatio, (CC-c_prod[MINhour]))

        #Step 6: Operating the turbine and compressor at the respective hours
        t_prod[MAXhour] += int(round(bottleneck * EinEoutRatio))
        c_prod[MINhour] += int(round(bottleneck))

        if int(round(bottleneck * EinEoutRatio)) == 0 and int(round(bottleneck)) == 0: usedGen[MAXhour] = -5000

        revenues        += (ePrices[MAXhour] - MC) *  int(round(bottleneck * EinEoutRatio))
        storageLevel[0] =  int(round(- t_prod[0]/EinEoutRatio + c_prod[0]))
        
        for i in range(1, len(storageLevel)):
            storageLevel[i] = storageLevel[i-1] + int(round(-t_prod[i]/EinEoutRatio + c_prod[i]))
            if storageLevel[i] > max_storage: storageLevel[i] = max_storage
        
        #Just to eliminate these production again at these hours in the next loop 
        if t_prod[MAXhour] >= TC or MAXhour == MINhour:
            usedGen[MAXhour] = -5000

        if c_prod[MINhour] >= CC:
            usedComp[MINhour] = 5000   
    
    total_production = t_prod + (-1*c_prod)
    revenues        /= TC  

    return total_production, storageLevel, revenues
    
@numba.jit(nopython=True, cache=True)
def Battery_Optimization(ePrices, P, max_storage, efficiency, VOC):          
    revenues            = float(0)
    usedWith            = np.zeros(len(ePrices), dtype= float)
    usedInj             = np.zeros(len(ePrices), dtype= float)
    production          = np.zeros(len(ePrices), dtype= float)
    storageLevel        = np.zeros(len(ePrices), dtype= float)
    maxPrice            = int(10000)
    PowerIn             = P
    PowerOut            = P
    
    while np.min(usedWith) == 0:
        #Step 1: Determining the maxhour
        MAXhour  = np.argmax(ePrices-usedWith) #Multiplying with usedWith in order to eliminate the previous hour

        #Step 2: Determining the range to look for minimum electricity prices
        minIndex = MAXhour
        maxIndex = MAXhour

        if minIndex > 0: #last hour of full storage before MAXhour or it goes to zero 
            while storageLevel[minIndex-1] < max_storage:
                minIndex -= 1
                if minIndex == 0: break

        if maxIndex < len(ePrices)-1 and storageLevel[maxIndex] > 0: #1st hour of emptystorage afterMaxhour else maxhour itself
            while storageLevel[maxIndex+1] > 0:
                maxIndex += 1
                if maxIndex == len(ePrices)-1: break

        #Step 3: Looking for the minimum price hour to charge battery
        MINhour  = np.argmin(ePrices[minIndex:maxIndex+1]+usedInj[minIndex:maxIndex+1]) + minIndex  

        #Step 4: Calculating the MC
        MC       = ePrices[MINhour]/efficiency + VOC
        if ePrices[MINhour] < 0: MC = ePrices[MINhour] + VOC
        
        if ePrices[MAXhour] <= MC or MAXhour == MINhour:
            usedWith[MAXhour]    = maxPrice
            usedWith[MINhour]    = maxPrice
            continue   # skip to next hour, cannot recorver price is lower then marginal costs

        #Step 5: # Determining the Operational Bottlenecks --> Skip for battery storage
        if MINhour < MAXhour:
            storageConstrain = max_storage - np.max(storageLevel[MINhour:MAXhour])
        elif MINhour > MAXhour:
            storageConstrain = np.min(storageLevel[MAXhour:MINhour+1])
        elif MINhour == MAXhour:
            print('error')
        
        injCap      = PowerIn + production[MINhour]
        withCap     = PowerOut - production[MAXhour]
        Power       = min(storageConstrain, injCap, withCap)

        #Step 6: Operating the turbine and compressor at the respective hours
        production[MAXhour] += Power
        production[MINhour] += -Power
        revenues            += (ePrices[MAXhour] - MC + VOC) * Power #adding VOC as it are no actual costs but paramter to avoid unnecessary cycles
        storageLevel        = np.cumsum(-production)

        #Just to eliminate these production again at these hours in the next loop 
        if production[MAXhour] >= PowerOut:
            usedWith[MAXhour] = maxPrice 
        if -production[MINhour] >= PowerIn:
            usedInj[MINhour] = maxPrice

    return production, revenues

@numba.jit(nopython=True, cache=True)
def changeHydroPrice(nPriceRegions, resPlants,StartHeuristic,PlantList,PriceRegions,Uprmax, StepSizeHR, StackPrice, UnitPrice,waterValue, MarkupFactor,Cap_Max,StackCumCapacity, StackUIndex, UnitAddOn, resAvailability, EPrices):
    
    hydroUsage      = np.zeros(len(waterValue), dtype= float)
    for Utemp in resPlants:
        U           = Utemp -1
        C           = PlantList.CO[U] - 1
        PR          = PriceRegions.Region[C]
        for H in range(StepSizeHR):
            PowerPrice  = EPrices[H, PR]
            if UnitPrice[U, H] < PowerPrice:
                hydroUsage[C]   += Cap_Max[U, H]
            elif UnitPrice[U, H] == PowerPrice:
                hydroUsage[C]   += Cap_Max[U, H] *0.5                   
    
    for C in range(len(waterValue)):
        if resAvailability[C] > 0 and StartHeuristic[PriceRegions.Region[C]] > 0:  
             waterValue[C]  = max(min(hydroUsage[C] /resAvailability[C]*waterValue[C],waterValue[C]+3),waterValue[C]-3)
             waterValue[C]  = max(min(waterValue[C],1000),1) # By increasing the waterValue to 1000 we effectively remove the max price
        
    for Utemp in resPlants:
        U           = Utemp -1
        C           = PlantList.CO[U]-1
        if StartHeuristic[PriceRegions.Region[C]] > 0: 
            PR          = PriceRegions.Region[C]
            nUnits      = Uprmax[PR]
            VOC         = PlantList.VOC[U]
            Eff_Max     = PlantList.EMax[U]  / 100.
            for H in range(StepSizeHR):
                D           = H // 24
                PriceHPR    = StackPrice[H, PR,:nUnits] # Slice away the junk for axis 2
                Uindex      = np.searchsorted(PriceHPR, UnitPrice[U, H])#, side="left")
                if Uindex == len(PriceHPR) or \
                    math.fabs(UnitPrice[U, H] - PriceHPR[Uindex-1]) < \
                    math.fabs(UnitPrice[U, H] - PriceHPR[Uindex]): Uindex -= 1
                MarkupMultiplier = MarkupFactor[U, H] # changed D to H feb 2024
                MC               = (waterValue[C] / Eff_Max + VOC + UnitAddOn[U,D]) * MarkupMultiplier
                MC               = min(MC, 2500+VOC) # we have to avoid that the MC of hydro exceed the max price of 3000
                PDProduction     = Cap_Max[U, H]
                if PDProduction <= 0 or PDProduction >= 2000: 
                    print('error production')
    
                if MC < UnitPrice[U, H]:
                    while StackPrice[H, PR, Uindex - 1] > MC:
                        StackPrice[H, PR, Uindex]       = StackPrice[H, PR, Uindex - 1]
                        StackCumCapacity[H, PR, Uindex] = StackCumCapacity[H, PR, Uindex - 1] + PDProduction
                        StackUIndex[H, PR, Uindex]      = StackUIndex[H, PR, Uindex - 1]
                        Uindex                         -= 1
                else:
                    while StackPrice[H, PR, Uindex + 1] < MC:
                        StackPrice[H, PR, Uindex]       = StackPrice[H, PR, Uindex + 1]
                        StackCumCapacity[H, PR, Uindex] = StackCumCapacity[H, PR, Uindex + 1] - PDProduction
                        StackUIndex[H, PR, Uindex]      = StackUIndex[H, PR, Uindex + 1]
                        Uindex                         += 1
                
                StackPrice[H, PR, Uindex]       = MC
                StackCumCapacity[H, PR, Uindex] = StackCumCapacity[H, PR, Uindex - 1] + PDProduction
                StackUIndex[H, PR, Uindex]      = U
                UnitPrice[U, H]                 = MC
    
    if Mod1RunModel.doAdditionalLogging: 
        for PR in range(nPriceRegions):
            for Uindex in range(1, Uprmax[PR]-3): 
                for H in range(StepSizeHR):
                    if StackPrice[H, PR, Uindex] > StackPrice[H, PR, Uindex +1]:
                        print('price error')
                    if StackCumCapacity[H, PR, Uindex] > StackCumCapacity[H, PR, Uindex +1]:
                        print('capacity error')    
            
    return StackPrice, StackCumCapacity, StackUIndex, UnitPrice, waterValue

#===================================================================================================================================================================
            
@numba.jit(nopython=True, cache=True)
def StartStopHeuristicPostprocessing(nStartStopLoops, nStartStopIterations, OppLoss, OppLossID, LastOppLoss, 
                                     PlantList, PriceRegions, Uprmax, StepSizeHR, Cap_Max,
                                     FinalDispatch, InitialDispatch, StackPrice, UnitPrice, MarkupFactor, Cap_Min, MC_Min, VC_Max, CommittedProduction, StackCumCapacity,
                                     StackUIndex, Act_Gen, StartCost, Umax, StartStatus, HoursOffline, RecoverStartDummy, UnitAddOn, StartExp, StartExpOpti):
    
    TotalOppLoss    = np.sum(OppLoss) #Summing up the OppLoss 
    nUnitsOL        = np.sum(OppLoss != 0)  #No. of units with an opportunity loss 
    
    #If the iteration is over and the LastOppLoss is greater than the TotalOppLoss then the the code ended at the previous step.  
    if nStartStopLoops > nStartStopIterations and TotalOppLoss < LastOppLoss:
        nStartStopLoops -= 1
    #Continued for 30 iterations and skipped for the first time alone (i.e. when nStartStopLoops is 0 or 1)
    if nStartStopLoops <= nStartStopIterations and nStartStopLoops > 1:
        
        permutation = OppLoss.argsort() #Gives the indices of the plants arranged in ascending order. 
        OppLoss     = OppLoss[permutation] #Opploss all the plants re-arranged or sorted in ascending order. (A better way is possible to do this) 
        OppLossID   = OppLossID[permutation] #Getting all the relevant IDs of the plants in the same order that is present in OppLoss. 
#        Uupper = int(round(nUnitsOL/3 - 1))
        #Uupper is a variable that takes into account the number of plants for which the unit commitment is changed. 
        nCountries = 6
        if nStartStopLoops <2:          #During the second iteration 
            Uupper = nCountries * 3      #Uupper = 18, which means that the unit commitment of the first 18 plants are optimized. 
        elif nStartStopLoops < 4:       #Similarly if the no. of iteration is between 4 to 7, the unit commitment of the first 6 plants are optimzied. 
            Uupper = nCountries
        elif nStartStopLoops < 7:
            Uupper = nCountries
        elif nStartStopLoops < 12:
            Uupper = int(round(nCountries/2)+1)
        else:                           #Else the unit commitment done unit by unit. 
            Uupper = 1
        if Uupper > nUnitsOL /2:            #If Uupper is greater than the no.of units with the opportunity loss.
            Uupper = int(round(nUnitsOL/2)) # Example if there nUnitsOL = 10 units have opploss, then Uupper is 5.

        
        #===============================================================================================================================================================================
            
        for indexOL in range(Uupper):
            U           = OppLossID[indexOL]        # U is the plantID
            C           = PlantList.CO[U] - 1       #Its respective country
            PR          = PriceRegions.Region[C]    # Its price region 
            nUnits      = Uprmax[PR]                #No. of units in the PR determined 
            StartExp[U] = StartExpOpti[U]           #Start expenditures (Overwritten. it is the updated unit commitment pattern with a new startup cost)

            
            #=======================================================================================================================================================
            for H in range(StepSizeHR): #Looping through each hour 
                
                if Cap_Max[U,H] - Cap_Min[U,H]> 0:
                    D = H // 24 #determination of the day 
                    
                    
                    #Changes are made only if the final dispatch is different to the initial dispatch. 
                    if FinalDispatch[U, H] != InitialDispatch[U, H]: 
                        
                        #To search where the unit is located in the merit order.
                        #Note: StackUindex is to search for the plant in the plantlist. So do not confuse this with the StackUindex. 
                        PriceHPR    = StackPrice[H, PR,:nUnits] # Slice away the junk for axis 2
                        Uindex      = np.searchsorted(PriceHPR, UnitPrice[U, H])#, side="left")
                        
                        #=======================================================================================================================================================
                        if Uindex == len(PriceHPR) or \
                            math.fabs(UnitPrice[U, H] - PriceHPR[Uindex-1]) < \
                            math.fabs(UnitPrice[U, H] - PriceHPR[Uindex]): Uindex -= 1
                            
                        MarkupMultiplier = MarkupFactor[U, H] # changed D to H feb 2024
                        
                        #=======================================================================================================================================================
                        
                        # If a unit needs to be turned on in the final dispatch. 
                        if InitialDispatch[U, H] == 1:    
                            MSGProduction   = Cap_Min[U, H]                                                 #MSG is the minimum capacity 
                            PDProduction    = Cap_Max[U, H] - Cap_Min[U, H]                                 #The price dependent production
                            MC              = MC_Min[U, D] * MarkupMultiplier  + UnitAddOn[U,D]             #The marginal cost       
                            
                            #During the first hour and last hour of the day. MC = Variable cost.
                            if ( H - 1 < 0 or InitialDispatch[U, H - 1] == 0 ) or ( H + 1 >= StepSizeHR or InitialDispatch[U, H + 1] == 0 ):
                                MC = VC_Max[U, D] * MarkupMultiplier + UnitAddOn[U,D]
                            CommittedProduction[C, H]                += MSGProduction  #Committed production is the sum of msgs of all the plants that are ON. This is then reduced in the residual load. 
                            StackCumCapacity[H, PR, Uindex:nUnits+3] -= MSGProduction  #Subtracting the MSGs from the cummulative capacity of the stack.  

                            while StackPrice[H, PR, Uindex - 1] > MC:
                                StackPrice[H, PR, Uindex]       = StackPrice[H, PR, Uindex - 1] #Interchanging the prices in the stack. 
                                StackCumCapacity[H, PR, Uindex] = StackCumCapacity[H, PR, Uindex - 1] + PDProduction #Interchanging the units in the stack. 
                                StackUIndex[H, PR, Uindex]      = StackUIndex[H, PR, Uindex - 1] #Plants IDs are interchanged now.
                                Uindex                         -= 1
                            Act_Gen[U, H]   = MSGProduction
                        
                        #=======================================================================================================================================================
                        
                        #The ELSE condition below is the exact oppposite of the steps carried out in the above IF statement. 
                        # If a unit needs to be turned off in the final dispatch
                        else: 

                            MSGProduction   = Act_Gen[U, H]
                            PDProduction    = Cap_Max[U, H]
                            MC              = VC_Max[U, D] * MarkupMultiplier + UnitAddOn[U,D] + StartCost[U, D] / 3
                            if ( H - 1 >= 0 and InitialDispatch[U, H - 1] == 1 ) or ( H + 1 < StepSizeHR and InitialDispatch[U, H + 1] == 1 ):
                                MC = VC_Max[U, D] * MarkupMultiplier + UnitAddOn[U,D]
                            CommittedProduction[C, H]                -= MSGProduction
                            StackCumCapacity[H, PR, Uindex:nUnits+3] += MSGProduction

                            while StackPrice[H, PR, Uindex + 1] < MC:
                                StackPrice[H, PR, Uindex]       = StackPrice[H, PR, Uindex + 1]
                                StackCumCapacity[H, PR, Uindex] = StackCumCapacity[H, PR, Uindex + 1] - PDProduction
                                StackUIndex[H, PR, Uindex]      = StackUIndex[H, PR, Uindex + 1]
                                Uindex                         += 1
                            Act_Gen[U, H]     = 0
                        
                        #=======================================================================================================================================================
                            
                        StackPrice[H, PR, Uindex]       = MC
                        StackCumCapacity[H, PR, Uindex] = StackCumCapacity[H, PR, Uindex - 1] + PDProduction
                        StackUIndex[H, PR, Uindex]      = U
                        UnitPrice[U, H]                 = MC
                        FinalDispatch[U, H]             = InitialDispatch[U, H]
                        
                        #=======================================================================================================================================================
                        
    elif nStartStopLoops > nStartStopIterations:
        # This module stores if a Unit is running in the last hour of the timestep, the "StartStatus".
        # Afterwards it counts the number of hours a unit is offline, the "HoursOffline".
        for U in range(Umax):
            StartStatus[U] = FinalDispatch[U, -1]
            for nHoursOff in range(StepSizeHR - 1):
                if FinalDispatch[U, StepSizeHR - nHoursOff - 2] == 1:
                    HoursOffline[U] = nHoursOff
                    break
            if nHoursOff == StepSizeHR:
                HoursOffline[U] += StepSizeHR
        RecoverStartDummy = True

    LastOppLoss = TotalOppLoss

    return OppLoss, OppLossID, CommittedProduction, StackPrice, StackCumCapacity, StackUIndex, Act_Gen, FinalDispatch, UnitPrice, StartStatus, HoursOffline, LastOppLoss, RecoverStartDummy, nStartStopLoops

#=====================================================================================================================================================================================

@numba.jit(nopython=True, cache=True)
def DefineCostAndCapacity(StackUIndex, PlantList, Cap_Min, Cap_Max, Act_Gen, UnitPrice, VC_Max, MC_Min, MarkupFactor, InitialDispatch,\
                          CommittedProduction, FinalDispatch, StartCost, nUnits, StepSizeHR, H, PR, UnitAddOn, season, ASCommitted, startCostAllocation: int):

    D = H // 24
    for Uindex in range(nUnits):
        U      = StackUIndex[0, PR, Uindex + 3]
        
        #This plant has no capacity left to be included in the merit order... (Act_Gen is applicable only to CHPs)
        if Cap_Max[U, H] - Act_Gen[U, H] <= 0:
            UnitPrice[U, H]     = 10000
        #If a plant is a CHP. its cost is just its Variable cost at MAX.. MarkupFactor is a factor that takes into account whether a plant is OFF for very long time or not..
        #For Eg: feel plants would come in the margin only during few days in a month or even in a year. Therefore, these plants need significant money to cover there costs.     
        elif PlantList.CHP[U] - season > 0:
            UnitPrice[U, H]     = VC_Max[U, D] * MarkupFactor[U, H]
        elif PlantList.MUSTRUN[U] == 1:
            UnitPrice[U, H]     = MC_Min[U, D] * MarkupFactor[U, H]
        elif ASCommitted[U, H] > 0:
            UnitPrice[U, H]     = MC_Min[U, D] * MarkupFactor[U, H]
            Act_Gen[U, H]       = Cap_Min[U, H] + ASCommitted[U, H]
            CommittedProduction[PlantList.CO[U]-1, H]  += Act_Gen[U, H]
            FinalDispatch[U, H]                         = 1
        #If the current plant is ON for the present hour under consideration.... 
        elif InitialDispatch[U, H] == 1:
            
            #Checking if the plant was OFF for the previous hour and the next hour.. Then the cost is the Variable Cost. 
            if ( H - 1 < 0 or InitialDispatch[U, H - 1] == 0 ) or ( H + 1 >= StepSizeHR or InitialDispatch[U, H + 1] == 0 ):
                UnitPrice[U, H] = VC_Max[U, D] * MarkupFactor[U, H]
            
            #Else the unit price of the plant is the Marginal Cost.. (i.e. the planbt was ON during the previous)
            else:
                UnitPrice[U, H] = MC_Min[U, D] * MarkupFactor[U, H]   
            
            #Actual generation of the plant is set to Cap_Min and then comitted proudction is updated each time.(PlantList.CO is the country ID)
            Act_Gen[U, H]                               = Cap_Min[U, H]
            CommittedProduction[PlantList.CO[U]-1, H]  += Act_Gen[U, H]
            FinalDispatch[U, H]                         = 1
        
        #If the plant was ON for present hour and the hour before or after present hour.... Unit price is VC at MAX. 
        elif (H - 1 >= 0 and InitialDispatch[U, H - 1] == 1 ) or ( H + 1 < StepSizeHR and InitialDispatch[U, H + 1] == 1 ):
            UnitPrice[U, H]     = VC_Max[U, D] * MarkupFactor[U, H]
        
        #Else its VC_max + start_up cost...
        else:
            UnitPrice[U, H]     = VC_Max[U, D] * MarkupFactor[U, H] + StartCost[U, D] / startCostAllocation

        UnitPrice[U, H]     += UnitAddOn[U,D]
        PlantList.AC[U]      = Cap_Max[U, H] - Act_Gen[U, H] - ASCommitted[U , H] #Actual capacity of the plant is updated...
        PlantList.MC[U]      = UnitPrice[U, H]                   #The marginal cost of the plant is updated...  
      
    return UnitPrice, PlantList, Act_Gen, FinalDispatch, CommittedProduction
#===================================================================================================================================================================
  

@numba.jit(nopython=True, cache=True)
def OptimalDispatch(PowerPricePR, MarkupFactor, MC_Min, VC_Min, VC_Max, StartCost, MSGShare, PlantStatus, nHoursOff, U, StepSizeD, Cap_Max, CapShareArray, isCHP):

    #variables to calculate the revenues a particular plant makes given the Power prices in that PR and the plant running characteristics. 
    revenues            = 0.0
    last_revenues       = 0.0
    CumStartCosts       = 0
    last_hour           = -1
    Dispatch            = np.zeros(StepSizeD * 24, dtype=np.int32)
    HourlyRevenues      = np.zeros(StepSizeD * 24, dtype=float)
    colderStartCosts    = 0.25
    
#    if CapShare != 0 and PlantStatus == 0: 
#        CumStartCosts  += (StartCost[U, 0] + nHoursOff * colderStartCosts)
#        PlantStatus     = 1
    #for each day in the stepsize of 8 days... 
    for D in range(StepSizeD):
        MCMin       = MC_Min[U, D] * MarkupFactor[U, D]         #marginal cost at minimum
        VCMax       = VC_Max[U, D] * MarkupFactor[U, D]         #Variable cost at Maximum
        VCMin       = VC_Min[U, D] * MarkupFactor[U, D]         #Variable cost at minimum 
        MSG         = MSGShare[U]                               #The plants MSG. Minimum run level. 
        CapShare    = CapShareArray[D*24]  
        #Only if ancillary service is used... 
        if CapShare != 0 or isCHP:
            # coeficient  = (VCMax - VCMin) / (1-MSG) 
            # VCMax       = VCMax - coeficient * CapShare
            # VCMin       = VCMin + coeficient * CapShare
            if PlantStatus == 0:
                if not isCHP: CumStartCosts  += (StartCost[U, 0] + nHoursOff * colderStartCosts)
                PlantStatus     = 1
                
        CostToStart = StartCost[U, D]
        for H in range(24):
            Hindex = D * 24 + H
            MCMin       = MC_Min[U, D] * MarkupFactor[U, H]         #marginal cost at minimum
            VCMax       = VC_Max[U, D] * MarkupFactor[U, H]         #Variable cost at Maximum
            VCMin       = VC_Min[U, D] * MarkupFactor[U, H]         #Variable cost at minimum
            #The capacity of the plant has to be larger than zero.             
            if Cap_Max[U,Hindex] > 0: 
                #If the Powerprice is greater than the marginal cost. Then the plant is ran at MAX.
                if PowerPricePR[Hindex] >= MCMin:
                    HourlyRevenues[Hindex] = (PowerPricePR[Hindex] - VCMax) * (1 - CapShare)
                #Else run at the minimum. (Capshare is 0 above and below if ancillary service is not used).                 
                else:
                    HourlyRevenues[Hindex] = (PowerPricePR[Hindex] - VCMin) * (MSG + CapShare) #Calculation of the hourly revenues.
                    
                revenues                  += HourlyRevenues[Hindex] #revenues are accumulated for each day for every hour.    
                Dispatch[Hindex]           = PlantStatus
                #If the plant is running or not. 0 for OFF. 1 for ON. 
                #Assumption: If the PlantStatus is 0 for even one hour. The following hour should also cover the startup-cost. It doesn't matter if its OFF for just 1 hour or more than that.  
                #The 8 days are optimized as one block. Therefore, we know that price for all 8 days and information about the plantstatus is passed on from one day to the another within this 8 days. 
                
                #If ancillary service is not used... (CapShare == 0) 
                #Because if the plant participates in the ancillary services, it runs all the time and there is no need for optimization. 
    
                if CapShare == 0 and not isCHP:
                    #The plant is running. Therefore, we need to consider if we need to Turn OFF the plant or not. 
                    if PlantStatus == 1:
                        #If revnues is greater than the last revenue, simply continue to run. 
                        if revenues > last_revenues:
                            last_revenues      = revenues
                            last_hour          = Hindex
                        #if the drop in revenue is more than the start-up cost. Then turn OFF the plant. 
                        elif revenues + (CostToStart + nHoursOff * colderStartCosts) < last_revenues:
                            PlantStatus        = 0
                   
                    #Else if the plant is OFF. We need to consider if it makes sense to turn it ON or not. 
                    else:
                        #If the revenues you make is lesser than the revenues made in the last hour then TURN OFF the plant. i.e if the current hour have -Ve spark spreads then revenues < last_revenues. 
                        if revenues < last_revenues: 
                            last_revenues      = revenues #the current revenue becomes the last revenue now and then move on. 
                            last_hour          = Hindex #current hour becomes the last hour. 
                            nHoursOff         += 1 #Now its considers to be OFF for this hour. Therefore 1 is added to nHoursOff.
                        elif revenues - (CostToStart + nHoursOff * colderStartCosts) > last_revenues: #if the current revenue is greater than previous considering the startup too. Then turn on the plant.
                            CumStartCosts     += (CostToStart + nHoursOff * colderStartCosts)
                            PlantStatus        = 1
                            nHoursOff          = 0
                            
                    if Dispatch[Hindex] != PlantStatus:
                        Dispatch[last_hour + 1:Hindex+1]    = PlantStatus #The last hour and upto the current hour should be updated. 
                        last_revenues                       = revenues
                        last_hour                           = Hindex
                        
                else:
                    last_revenues               = revenues
                    last_hour                   = Hindex                            
                                       
#                if ASCommitted[U,Hindex] > 0:
#                    if PlantStatus == 0:
#                        CumStartCosts     += (CostToStart + nHoursOff * colderStartCosts)
#                        PlantStatus        = 1
#                
#                if Dispatch[Hindex] != PlantStatus or ASCommitted[U,Hindex] > 0:
#                    Dispatch[last_hour + 1:Hindex+1] = PlantStatus
#                    last_revenues       = revenues
#                    last_hour           = Hindex
                    
    OptimalRevenues =  np.sum(Dispatch * HourlyRevenues) - CumStartCosts #How much money is finally made by each power plant per day per hour. 
                               
    return Dispatch, CumStartCosts, HourlyRevenues, OptimalRevenues