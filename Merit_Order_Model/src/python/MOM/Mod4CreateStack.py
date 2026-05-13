import numpy as np
import numba
#from constants import PYTHON_VBA_INDEX_OFFSET
PYTHON_VBA_INDEX_OFFSET = 1
@numba.jit(nopython=True, cache=True)
def CreateMeritOrder(
    temperature, DemandHR,Electrification,Lastupdates, remit, StepSizeD, T_day, OutageList, Ipo, PlantList, Fuels, FuelAddOn, Ifp,
    UseFuelLoadFactor, TstartFuelLF_day, FuelLoadFactor, nCountries, nFuels, CoalTax, Yr, CarbonFloor,
    Availability, Umax, StepSizeHR, CHPProduction, CHPGeneration, UnitPrice, nPriceRegions, StackUIndex, Uprmax, StackPrice, 
    StackCumCapacity, Markup, MarkupDummy, nInterconnectors, NTCFactor, Intc, NuclearPricing, RegionName, Iav, season, outageFactor, 
    carbonTax, waterValue, InflationYR, PriceRegions, UKA, CSP, ES_GCAP, res_generation: np.ndarray
):  
    #Collecting the remit messages.
    remit, Lastupdates, Ipo = SetRemitMessages(Lastupdates, remit, StepSizeHR, T_day, OutageList, Ipo, PlantList)

    #Calculating the Fuel cost.
    Ifp, F, gasPrice, CSP_SS = CalcFuelCosts(StepSizeD, T_day, Fuels,FuelAddOn, Ifp, UseFuelLoadFactor, TstartFuelLF_day, FuelLoadFactor, nCountries, \
                           nFuels, CoalTax, Yr, UKA, CSP, RegionName)

    #Setting the availability of the plants.
    Iav, AvailabilityTemp = SetAvail(StepSizeD, nCountries, T_day, Availability, Iav, TstartFuelLF_day)
       
    #Determining the plants capacity.
    Cap_Max, Cap_Min, Act_Gen, VC_Max, VC_Min, MC_Min, MSGShare, StartCost, AVCapTemp, DSRDemand, CHPProd, CommitedProduction = DeterminePlantCapacity(
        temperature,DemandHR,Electrification,Umax, StepSizeHR, StepSizeD, nCountries, nFuels, PlantList,
        T_day, AvailabilityTemp, remit, CHPProduction, Yr, CHPGeneration, F, gasPrice, season, CarbonFloor, outageFactor,
        carbonTax, waterValue, InflationYR, CSP_SS, ES_GCAP, RegionName, res_generation=res_generation
    )
            
    UnitAddOn = AddNuclearShape(PlantList, nCountries, nFuels, StepSizeD,Umax, Cap_Min, Cap_Max, VC_Max, NuclearPricing, AVCapTemp, MSGShare)

    PlantList, UnitPrice, StackUIndex, StackPrice, StackCumCapacity, MarkupFactor = DetermineMO(
        StepSizeD, PlantList, Cap_Max, Act_Gen, VC_Max, UnitPrice, nPriceRegions,
        StackUIndex, Uprmax, StackPrice, StackCumCapacity, Markup, MarkupDummy, UnitAddOn, res_generation=res_generation
    )

    Intc, HourlyNTC = SetHourlyNTC(StepSizeHR, nInterconnectors, T_day, NTCFactor, Intc)
    
    PowerToGasDemand = AVCapTemp[:,:,14]
    
    caesFuel = np.zeros((nCountries, StepSizeHR), dtype=float)
    for C in range(nCountries):
        for D in range(StepSizeD):
            if C == 0:
                caesFuel[C,D]   =   (F[D, C, 16] + carbonTax) * 0.2 + gasPrice[D, PriceRegions.GasHub[C] -1]
            else:
                caesFuel[C,D]   =   (F[D, C, 16]) * 0.2 + gasPrice[D, PriceRegions.GasHub[C] -1]
    
#    for PR in range(nPriceRegions):
#        for Uindex in range(1, Uprmax[PR]-3): 
#            for H in range(StepSizeHR):
#                if StackPrice[H, PR, Uindex] > StackPrice[H, PR, Uindex +1]:
#                    print('price error')
#                if StackCumCapacity[H, PR, Uindex] > StackCumCapacity[H, PR, Uindex +1]:
#                    print('capacity error create merit order module')    

    return remit, Lastupdates, Ipo, Ifp, F, Iav, AvailabilityTemp, Cap_Max, Cap_Min, Act_Gen, \
           VC_Max, VC_Min, MC_Min, MSGShare, StartCost, AVCapTemp, PlantList, UnitPrice, StackUIndex, StackPrice, \
           StackCumCapacity, MarkupFactor, Intc, HourlyNTC, UnitAddOn,PowerToGasDemand, DSRDemand, gasPrice, CHPProd, caesFuel, CommitedProduction

#==========================================================================================================================================================================
@numba.jit(nopython=True, cache=True)
def SetRemitMessages(Lastupdates, remit, StepSizeHR, T, OutageList, Ipo, PlantList):

    #Checks if a remit message became active during last step. If true the last availabilityfactor will be set for all hours.
    Uindex      = 0
    while Lastupdates[Uindex] > 0:
        U                   = Lastupdates[Uindex] - PYTHON_VBA_INDEX_OFFSET
        remit[U, :]         = remit[U, StepSizeHR -1]
        Uindex             += 1

    #Defines the availabilityfactor for remit messages which become active during this step.
    Lastupdates = np.zeros(len(OutageList), dtype=np.int16)
    Uindex      = 0 
    T_hr        = T * 24
    T_outage_hr = int(round(OutageList[Ipo,1] * 24))
    while T_hr + StepSizeHR > T_outage_hr and Ipo + 1 < len(OutageList):
        U                    = int(round(OutageList[Ipo,0]))
        Dstart               = max(T_outage_hr - T_hr, 0)
        AvailabilityFactor   = OutageList[Ipo,2] / PlantList.CMax[U]
        remit[U, Dstart:]    = AvailabilityFactor
        Lastupdates[Uindex]  = U + PYTHON_VBA_INDEX_OFFSET
        Ipo                 += 1
        Uindex              += 1  # Uindex is offset corrected (-1)
        T_outage_hr         = int(round(OutageList[Ipo,1] * 24))
        
    return remit, Lastupdates, Ipo

#==========================================================================================================================================================================

@numba.jit(nopython=True, cache=True)
def SetAvail(StepSizeD, nCountries, T, Availability, Iav,TstartFuelLF_day):

    AvailabilityTemp = np.zeros( (StepSizeD, nCountries, 9), dtype=float )
    for D in range(StepSizeD):
        while T + D > Availability[Iav, 0, 0]:
            Iav += 1
        AvailabilityTemp[D, :, :] = Availability[Iav, :, 1:]
#        if T + D < TstartFuelLF_day:
#            AvailabilityTemp[D, 0, :] = 0.95
            
    return Iav, AvailabilityTemp

#==========================================================================================================================================================================

@numba.jit(nopython=True, cache=True)
def SetHourlyNTC(StepSizeHR, nInterconnectors, T_day, NTCFactor, Intc):

    HourlyNTC   = np.zeros((StepSizeHR, nInterconnectors, 2), dtype=float )
    for H in range(StepSizeHR):  
        while round(T_day + H / 24.,2) > round(NTCFactor[Intc, 0, 0],2):
            Intc += 1
        HourlyNTC[H, :nInterconnectors, :] = NTCFactor[Intc, 1:nInterconnectors+1, :]

    return Intc, HourlyNTC

#==========================================================================================================================================================================

@numba.jit(nopython=True, cache=True)
def AddNuclearShape (PlantList, nCountries, nFuels, StepSizeD,Umax, Cap_Min, Cap_Max, VC_Max, NuclearPricing, AVCapTemp, MSGShare):
    CumCapacity     = np.zeros((nCountries, StepSizeD), dtype=np.int32)
    UnitAddOn       = np.zeros((Umax, StepSizeD), dtype=float)
    for U in range(Umax):
        FuelType = PlantList.FT[U] - PYTHON_VBA_INDEX_OFFSET
        if FuelType == 0:
            C = PlantList.CO[U] - PYTHON_VBA_INDEX_OFFSET
            if NuclearPricing[0,C] == 1:
                for H in range(StepSizeD*24):
                    D = H // 24
                    CumCapacity[C,D]      += (Cap_Max[U,H] - Cap_Min[U,H])/24
                for D in range(StepSizeD):        
                    NuclearMustRun         = int(round(AVCapTemp[D, C,0] * MSGShare[U]))
                    Index                  = int(round((CumCapacity[C,D]+NuclearMustRun)/ AVCapTemp[D, C,0]*100))
                    UnitAddOn[U, D]        = NuclearPricing[Index+1,C] # - VC_Max[U, D]
    return UnitAddOn

#==========================================================================================================================================================================

@numba.jit(nopython=True, cache=True)
def DeterminePlantCapacity(temperature, DemandHR, Electrification, Umax, StepSizeHR, StepSizeD, nCountries, nFuels, PlantList, \
    T_day, AvailabilityTemp, remit, CHPProduction, Yr, CHPGeneration, F, gasPrice, season, CarbonFloor, outageFactor, carbonTax, \
    waterValue, InflationYR, CSP_SS, ES_GCAP, RegionName, res_generation: np.ndarray):

    # Added Aug 2024 to incorporate must-runs for plants
    CommitedProduction = np.zeros((nCountries, StepSizeHR), dtype=float)

    #creating numpy array for each spec.     
    Cap_Max     = np.zeros((Umax, StepSizeHR), dtype=np.int32)
    Cap_Min     = np.zeros((Umax, StepSizeHR), dtype=np.int32)
    Act_Gen     = np.zeros((Umax, StepSizeHR), dtype=np.int32)
    DSRdemand   = np.zeros((nCountries, StepSizeHR), dtype=np.int32)
    VC_Max      = np.zeros((Umax, StepSizeD), dtype=float)
    VC_Min      = np.zeros((Umax, StepSizeD), dtype=float)
    MC_Min      = np.zeros((Umax, StepSizeD), dtype=float)
    MSGShare    = np.zeros(Umax, dtype=float)
    StartCost   = np.zeros((Umax, StepSizeD), dtype=float)
    CHPCapacity = np.zeros((nCountries, StepSizeHR), dtype=np.int32)
    CHPFactor   = np.zeros((nCountries, StepSizeHR), dtype=float)
    CHPProd     = np.zeros((nCountries, StepSizeHR), dtype=np.int32)
    AVCapTemp   = np.zeros((StepSizeD, nCountries, nFuels), dtype=np.int32)
    CoalTransportCosts = [0,4,5,8]
    
    tempConstant     = [1.00236,1.00748,1.00748,1.00748,0.989347,0.989347,0.989347,0.989347,0.989347,1.00748,1.00748]
    tempFactors    = [0.0021411,0.0017615,0.0017615,0.0017615,0.0037448,0.0037448,0.0037448,0.0037448,0.0037448,0.0017615,0.0017615]
    tempIndex       = [1,1,1,1,0,0,0,0,0,1,1]
    
    for U in range(Umax):    #U is offset corrected (-1)
        
        #Getting the value for each spec from the PlantList recarray. 
        C_Max           = PlantList.CMax[U]
        C_Min           = PlantList.CMin[U]
        SCFixed         = PlantList.SCFixed[U] * InflationYR
        StartEnergy     = PlantList.SCEnergy[U]
        Eff_Max         = PlantList.EMax[U] / 100.
        Eff_Min         = PlantList.EMin[U] / 100.
        VOC             = PlantList.VOC[U]
        C               = PlantList.CO[U] - PYTHON_VBA_INDEX_OFFSET
        PlantType       = PlantList.PT[U] - PYTHON_VBA_INDEX_OFFSET   #PlantType is offset corrected (-1)
        CHPPlant        = PlantList.CHP[U] - season
        EmissionFactor  = PlantList.EF[U]
        MSGShare[U]     = min(PlantList.CMin[U] / PlantList.CMax[U],0.95)
        ComDate         = (PlantList.CD[U] - T_day) * 24
        DecDate         = (PlantList.DD[U] - T_day+1) * 24
        
        #Increasing the coal cost if the plants's distance to shore is not zero.         
        TransportCosts = 0.0
        if PlantList.DtS[U] >= 0 :TransportCosts  = CoalTransportCosts[PlantList.DtS[U]] / (25.12 / 3.6)      

        FuelType        = PlantList.FT[U] - PYTHON_VBA_INDEX_OFFSET

        # For the negative stack curve we don't want to add inflation (e.g. we don't want -543 €/MWh but keep -500 €/MWh instead)
        # hence, for renewables (fuel types 19, 20, 21) we don't multiply the VOC by the inflation of that year
        # also don't want to do this for demand side response (fuel type 11)! 
        if FuelType in [11, 12, 19, 20, 21]:
            VOC = PlantList.VOC[U]
        else: # anything besides renewables, add inflation to variable costs
            VOC = PlantList.VOC[U] * InflationYR
        
        if FuelType == 4: 
            gasIndex    = PlantList.GT[U] - PYTHON_VBA_INDEX_OFFSET
        
        HStart = max(0, ComDate)
        Hend   = min(DecDate, StepSizeHR)
        
        for H in range(HStart,Hend):
            D = H // 24
            
            #Based on the fuel type, a fuel factor is introduced.
            if FuelType < 11 and temperature[H,C,0] != -100:
                tempFactor    = min(tempConstant[FuelType] - tempFactors[FuelType] * temperature[H,C,tempIndex[FuelType]],1)
            else:
                tempFactor    = 1
            #Getting the Max capacity of the plant based on its availability. 
            Cap_Max[U, H] = int(round(C_Max * AvailabilityTemp[D, C, PlantType] * remit[U, H] * outageFactor * tempFactor))
#            if C ==1 and FuelType == 4: Cap_Max[U, H] = int(round(C_Max * AvailabilityTemp[D, C, PlantType] * tempFactor))
            if FuelType == 11:
                if VOC > 50:
                    Cap_Max[U, H]   = int(round((DemandHR[H,C,0] * Electrification[Yr,0])/3))
                else:
                    Cap_Max[U, H]    = int(round(((np.max(DemandHR[:,C,0])-DemandHR[H,C,0]) * Electrification[Yr,1])/3))
                    DSRdemand[C,H]  += Cap_Max[U, H]
                    AVCapTemp[D, C, FuelType] -= int(round(Cap_Max[U, H]/24))
            if FuelType == 17:
                Cap_Max[U, H] = int(round(C_Max))

            # right now fueltype 14 in the plantlist equals curtailment so its index is 13
            # NOTE: why is hydro hardcoded as 18 in the PL when its 17 in the settings (so would be 16)? Inconsistencies???

            # we removed if FuelType==13 (14 in plantlist, was curtailment) as it was replaced by 19, 20 and 21 (=20, 21, 22 in plantlist)
            if FuelType == 19 or FuelType == 20 or FuelType == 21:
                # C_Max-1 because if bin = 1 we want the 0th index, same for C_Min
                Cap_Max[U, H] = res_generation[H, C, C_Min-PYTHON_VBA_INDEX_OFFSET, C_Max-PYTHON_VBA_INDEX_OFFSET]
                     
            if CHPPlant > 0:
                CHPCapacity[C, H] += Cap_Max[U, H]
#            else:
#                Cap_Min[U, H] = int(round(max(min(C_Min * AvailabilityTemp[D, C, PlantType] * remit[U, H],Cap_Max[U, H]-1),0)))

            Cap_Min[U, H] = int(round(max(min(C_Min * AvailabilityTemp[D, C, PlantType] * remit[U, H]* outageFactor * tempFactor,Cap_Max[U, H]-1),0)))    
            if FuelType < nFuels: AVCapTemp[D, C, FuelType] += int(round(Cap_Max[U, H]/24))
            
        for D in range(StepSizeD):
            #Depending on the fuel type, the fuelcost is assigned.
            if FuelType == 4:
                FuelCosts = gasPrice[D, gasIndex]
                
                #If the country is Spain we apply a gas price cap from 14-6-2022 until 31 May 2023
                if T_day+D >= ES_GCAP[0,0] and T_day+D <= ES_GCAP[-1,0] and RegionName[C] == "ES":
                    if FuelCosts > ES_GCAP[T_day+D - 44726, 1] and ES_GCAP[T_day+D - 44726, 1] != 0:
                        FuelCosts =  ES_GCAP[T_day+D - 44726, 1] #44726 is 1- June 2022, the start of the measure. 

            elif FuelType == 17:
                FuelCosts = waterValue[C]
            # if the fuel type are renewables (20, 21, 22 in plantlist), then set fuelcosts to 0 because CalcFuelCosts function only goes up to fueltype 16.
            elif FuelType == 19 or FuelType == 20 or FuelType == 21:
                FuelCosts = 0
            else:
                FuelCosts = F[D, C, FuelType] + TransportCosts

            CarbonCosts     = (F[D, C, 16]+CarbonFloor[Yr, C]) * EmissionFactor
            if C == 0 and CarbonFloor[Yr, C] > 0:
                 CarbonCosts     = (F[D, C, 16] + carbonTax) * EmissionFactor

            if C == 0 and FuelType == 1 and max(CSP_SS) > 0: 
                FuelCosts = FuelCosts + CSP_SS[D,0] #If the countrys is NL and the FuelType is coal, add the shadow cost to the Fuel cost

            #Variable cost and Marginal costs.
            VC_Max[U, D]    = (FuelCosts + CarbonCosts) / Eff_Max + VOC
            VC_Min[U, D]    = (FuelCosts + CarbonCosts) / Eff_Min + VOC
            MC_Min[U, D]   = (VC_Max[U, D] - (VC_Min[U, D] * MSGShare[U])) / (1. - MSGShare[U])
            #Start costs.. 
            StartCost[U, D] = SCFixed + StartEnergy * (FuelCosts + CarbonCosts)


    for H in range(StepSizeHR):
        for C in range(nCountries):
            if CHPCapacity[C, H] > 0:
                CHPFactor[C, H] = min(CHPProduction[Yr, C] * CHPGeneration[H, C] / CHPCapacity[C, H], 0.9)
                    
    for U in range(Umax): 
        if PlantList.CHP[U]-season > 0:
            C = PlantList.CO[U] - PYTHON_VBA_INDEX_OFFSET
            for H in range(StepSizeHR):
                if PlantList.FT[U] != 10 and PlantList.FT[U] != 11:   
                    if int(round(min(CHPFactor[C, H] * Cap_Max[U, H], Cap_Max[U, H]-1))) > Cap_Min[U, H]:
                        Cap_Min[U, H] = int(round(min(CHPFactor[C, H] * Cap_Max[U, H], Cap_Max[U, H]-1)))
                    else:
                        Cap_Min[U, H] = (int(round(min(CHPFactor[C, H] * Cap_Max[U, H], Cap_Max[U, H]-1))) + Cap_Min[U, H])/2
#                Cap_Min[U, H] = int(round(max(min(C_Min * AvailabilityTemp[D, C, PlantType] * remit[U, H],Cap_Max[U, H]-1),0)))
                Act_Gen[U, H]   = Cap_Min[U, H]
                CHPProd[C,H]    += Cap_Min[U, H]

    for U in range(Umax): 
        if PlantList.MUSTRUN[U] == 1 and PlantList.CHP[U]-season <= 0:
            C = PlantList.CO[U] - PYTHON_VBA_INDEX_OFFSET
            for H in range(StepSizeHR):
                Act_Gen[U, H] = Cap_Min[U, H]
                CommitedProduction[C,H] += Cap_Min[U, H]

    return Cap_Max, Cap_Min, Act_Gen, VC_Max, VC_Min, MC_Min, MSGShare, StartCost, AVCapTemp, DSRdemand, CHPProd, CommitedProduction

#==========================================================================================================================================================================
    
@numba.jit(nopython=True, cache=True)
def DetermineMO(StepSizeD, PlantList, Cap_Max, Act_Gen, VC_Max, UnitPrice, nPriceRegions, \
                StackUIndex, Uprmax, StackPrice, StackCumCapacity, Markup, MarkupDummy, UnitAddOn, res_generation: np.ndarray):
    MarkupFactor = np.ones((10000, StepSizeD*24), dtype=float)

    for H in range(24*StepSizeD):
        D = H // 24
        maxAuctionPrice = 4000 # This should be input from the LTMO
        if MarkupDummy: # When MarkupDummy is active we need to determine a multiplier (markupfactor) for each unit
            
            # First create a stack with the full availability capacity
            for U in range(len(Cap_Max)):
                PlantList.AC[U]     = int(round(Cap_Max[U, H]))
                if PlantList.AC[U] == 0:
                    PlantList.MC[U] = 10000 # We do this to move units which are not available to the right of the stack
                else:
                    PlantList.MC[U] = VC_Max[U, D] + UnitAddOn[U,D]
            
            # Calculate the stack curve for each price region
            for PR in range(nPriceRegions):    
                StackUIndex, StackPrice, StackCumCapacity = SetStackCurveInput(PlantList, StackUIndex, StackPrice, StackCumCapacity, H, Uprmax[PR], PR)
                
                # Determine the markupFactor for each unit in a price region, find the capacity which belongs to the most expensive unit in the stack
                U = Uprmax[PR] + 2  
                while StackPrice[H, PR, U] >= maxAuctionPrice:
                    U -= 1
                
                Capacity = StackCumCapacity[H, PR, U] - np.sum(res_generation[H, PR]) # added feb 2024 for negative stack curve change, we only are interested in dispatchable generation so RES production is removed

                # Find the relative position of each unit in the stack and apply markupfactor accordingly
                for U in range(Uprmax[PR]): # U is NOT offset corrected
                    Uindex = StackUIndex[H, PR, U+3]
                    i = int(round(100. * (float(StackCumCapacity[H, PR, U+3]) - np.sum(res_generation[H, PR])) / Capacity))
                    i = max(i, 0) # make sure it cannot be negative otherwise if i==-5 it will index array[-5] and you end up at the end of the MOM for example. 
                    if i > 110: 
                        i = 0
                    MUFactor = 1.0 + Markup[PR, i + 10] # i + 10 why????

                    # If the MUFactor would push the costs above the maxAuctionPrice reduce the factor such that the price will be lower than the cap
                    if StackPrice[H, PR, U+3] * MUFactor > maxAuctionPrice: 
                        MUFactor = maxAuctionPrice / (StackPrice[H, PR, U+3] + np.random.normal(10,1))

                    MarkupFactor[StackUIndex[H, PR, U+3], H] = MUFactor      

        # Create a stack with the dispatchable capacity of the unit (MSG share of must-run units is removed)                 
        for U in range(len(Cap_Max)):
            Capacity    = (Cap_Max[U, H] - Act_Gen[U, H]) 
            PlantList.AC[U]     = int(round(Capacity))
            if PlantList.AC[U] == 0:
                PlantList.MC[U] = 10000
            else:
                PlantList.MC[U] = (VC_Max[U, D] + UnitAddOn[U,D])*MarkupFactor[U,H]
            UnitPrice[U,H]     = PlantList.MC[U]

        # Calculate the stack curve for each price region
        for PR in range(nPriceRegions):    
            StackUIndex, StackPrice, StackCumCapacity = SetStackCurveInput(PlantList, StackUIndex, StackPrice, StackCumCapacity, H, Uprmax[PR], PR)
                
    return PlantList, UnitPrice, StackUIndex, StackPrice, StackCumCapacity, MarkupFactor

@numba.jit(nopython=True, cache=True)
def AddMarkup(PR, nUnits, StackPrice, StackCumCapacity, StackUIndex, Markup, UnitPrice, MarkupFactor, H, res_generation: np.ndarray):
    U = nUnits + 2   # + 2 why??????

    while StackPrice[H, PR, U] >= 3000:
        U -= 1
    Capacity = StackCumCapacity[H, PR, U] - np.sum(res_generation[H, PR]) # added feb 2024 for negative stack curve change.
    for U in range(nUnits):    #U is NOT offset corrected
        Uindex = StackUIndex[H, PR, U+3]
        i = int(round(100. * (float(StackCumCapacity[H, PR, U+3]) - np.sum(res_generation[H, PR])) / Capacity))
        if i > 110: 
            i = 0
        MUFactor = 1.0 + Markup[PR, i + 10] # i + 10 why????
        if StackPrice[H, PR, U+3] * MUFactor > 3000:
            if StackPrice[H, PR, U+3] < 3000:
                MUFactor = 1.0 + 1000.0 / StackPrice[H, PR, U+3]
            else:
                MUFactor = 1.0
        StackPrice[H, PR, U+3]  *= MUFactor
        UnitPrice[Uindex, H]     = StackPrice[H, PR, U+3]
        MarkupFactor[Uindex, H]  = MUFactor

    return StackPrice, UnitPrice, MarkupFactor

#==========================================================================================================================================================================

@numba.jit(nopython=True, cache=True)
def CalcFuelCosts(StepSizeD, T, Fuels,FuelAddOn, Ifp, UseFuelLoadFactor, TstartFuelLF, FuelLoadFactor, nCountries, \
                  nFuels, CoalTax, Yr, UKA, CSP, RegionName):

    GasOilFactor        = 1.2
    HSFOFactor          = 0.8
    LSFOFactor          = 0.8
    LigniteFactor       = 0.5
    BiogasFactor        = 0.8
    PeatFactor          = 0.8
    BiomassFactor       = 0.4
    WasteBiomassaFactor = 0.2

    F           = np.zeros((StepSizeD, nCountries, nFuels+1), dtype=float )
    CSP_SS       = np.zeros((StepSizeD,1), dtype = float)     #Creating an array to store the CSP details for the current stepsize
    gasPrice    = np.zeros((StepSizeD, 14), dtype=float )
    Ifp         = 0
    for D in range(StepSizeD):
        while T + D >= Fuels[Ifp + 1, 0]:#updating IfP until the present date + D is greater than the dates present in the Fuels array.
            Ifp += 1
            
        #Getting the fuel prices from the Fuel array. 
        FXEurDol        = Fuels[Ifp, 1]
        PBrent          = Fuels[Ifp, 2] + FuelAddOn[0,2]/FXEurDol
        PCoal           = Fuels[Ifp, 3] + FuelAddOn[0,3]/FXEurDol
        PGas            = Fuels[Ifp, 4] + FuelAddOn[0,4]
        PCarbon         = Fuels[Ifp, 5] + FuelAddOn[0,5]
        PCarbon_UK      = UKA[Ifp,0]    + FuelAddOn[0,5] #Creating a new UKA array for the current step. 
        
        # VERY IMPORTANT # The last 14 columns in FuelPrices.csv should only consists of the gas prices from different hubs.
        gasPrice[D,:]   = (Fuels[Ifp, -14:]  + FuelAddOn[0,-14:])/0.9035

        #Coal shadow price..
        CSP_SS[D,0]    = CSP[Ifp,0] / (25.12 / 3.6)
        
        #If FuelLoadFactor is used, the prices are further updated. 
        if UseFuelLoadFactor and T + D >= TstartFuelLF:
            Iflf = T + D - TstartFuelLF
            PBrent *= FuelLoadFactor[Iflf, 0]
            PCoal *= FuelLoadFactor[Iflf, 1]
            PGas *= FuelLoadFactor[Iflf, 2]
            PCarbon *= FuelLoadFactor[Iflf, 3]
            PCarbon_UK *= FuelLoadFactor[Iflf,3]  # If needed applying the same EUA fuel load factor to UKA
            gasPrice[D, :] *= FuelLoadFactor[Iflf, 2]

        
        #The fuel prices are stored in F array for each country.        
        for C in range(nCountries):  #C is offset corrected (-1)                            
            F[D, C, 0] = 0. # changed at request of Jorim Mar 2025 (makes nuclear less expensive)
            F[D, C, 1] = (PCoal / FXEurDol + CoalTax[Yr, C]) / (25.12 / 3.6)
#            F[D, C, 2] = (PCoal * LigniteFactor / FXEurDol + CoalTax[Yr, C]) / (25.12 / 3.6)
            F[D, C, 2] = 1
            F[D, C, 3] = (PCoal * PeatFactor / FXEurDol + CoalTax[Yr, C]) / (25.12 / 3.6)
            F[D, C, 4] = PGas / 0.9035
            F[D, C, 5] = PGas / 0.9035 * BiogasFactor
            F[D, C, 6] = (PBrent / FXEurDol) / (6.12 / 3.6) * GasOilFactor
            F[D, C, 7] = (PBrent / FXEurDol) / (6.12 / 3.6) * HSFOFactor
            F[D, C, 8] = (PBrent / FXEurDol) / (6.12 / 3.6) * LSFOFactor
            F[D, C, 9] = (PCoal * BiomassFactor / FXEurDol) / (25.12 / 3.6)
            F[D, C, 10] = (PCoal * WasteBiomassaFactor / FXEurDol) / (25.12 / 3.6)
            F[D, C, 11] = 0.
            F[D, C, 12] = 0.
            F[D, C, 13] = 0.
            F[D, C, 14] = PGas
            F[D, C, 15] = 0
            if RegionName[C] == 'GB' and PCarbon_UK > 0:  
                F[D, C, 16] = PCarbon_UK # If the region name is "GB" then UKA is used. Else EUA a is used
            else: F[D, C, 16] = PCarbon # +CarbonFloor[Yr, C]
            

    return Ifp, F, gasPrice, CSP_SS

#==========================================================================================================================================================================

@numba.jit(nopython=True, cache=True)
def SetStackCurveInput(PlantList, StackUIndex, StackPrice, StackCumCapacity, H, UmaxPr, PR):
    """
    Sort prices, indices, and capacity of plants for a particular SthPr and PR,
    and create a cumulative capacity stack.
    """

    # StackUIndex array starts at -2, but we have to ignore the first 2 values, so -2+1 offset
    StackUIndexSlice    = StackUIndex[max(0, H-1), PR,3:UmaxPr+3]
    StackPriceSlice     = PlantList.MC[StackUIndexSlice]
    PlantCapacitySlice  = PlantList.AC[StackUIndexSlice]

    # Sort the arrays, based on the values of StackPrice and calculate cumulative capacity stack
    permutation                          = StackPriceSlice.argsort()
    StackUIndex[H, PR, 3:UmaxPr+3]       = StackUIndexSlice[permutation]
    StackPrice[H, PR, 3:UmaxPr+3]        = StackPriceSlice[permutation]
    StackCumCapacity[H, PR, 3:UmaxPr+3]  = np.cumsum(PlantCapacitySlice[permutation])
    
    return StackUIndex, StackPrice, StackCumCapacity