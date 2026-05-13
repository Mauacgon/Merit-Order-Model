# -*- coding: utf-8 -*-
import numpy as np
import numba
import time
import copy
import math
#import logging
from MOM import Mod4CreateStack
from MOM import ModStartStopHeuristic
#from MOM import Mod10FB
#logger = logging.getLogger("ltmo")

# @numba.jit(nopython=True, cache=True)
def DeterminePricesAndFlows(importConDE,timerSet,AuctionSpecs, auctionVol, ASModule, PeakDummy, resPlants,waterValue, resAvailability, DSRDemand, FBDummy, NTCMatrix, EPrices, IntraDayPrices, \
                            Flows, StepSizeHR, nPriceRegions, nCountries, PriceRegions, ResidualLoad, \
                            CHPProduction, CHPGeneration, ExoFlows, PowerToGasDemand, \
                            ResidualLoadID, IDRampShare, StartHeuristic, StepSizeD, T_excel, FBToDate, \
                            FBStartDate, nInterconnectors, HourlyNTC, Uprmax, StackCumCapacity, StackPrice, \
                            PlantList, StackUIndex, IDPremium, MC_Min, VC_Min, VC_Max, Cap_Min, Cap_Max, Act_Gen, MarkupFactor, MSGShare,\
                            StartStatus, ExportOppLoss, UnitPrice, StartCost, HoursOffline,\
                            nStartStopIterations, LastOppLoss, Umax, Tstart_excel, StepSize, Yr, nFuels, Mindex2, GenTemp, \
                            ExportPlantGeneration, CalculateIntraday, CurrentProductionDA, CurrentProductionIDUP, \
                            DARampUp, DARampDown, IDRampUp, IDRampDown, \
                            StartStop, UnitAddOn, FBDateIndex, FBMatrixInput, FBPrices, FBImports, GrossRevenues,GrossRevenuesID, CarbonEmissions, FuelConsumption, GenerationMonthly,RunningHours, ExportToDB, TotalFlows,MonthlyPrice, season, CHPProd,storageCapacity, caesFuel, CommitedProduction, startCostAllocation: int):
    
    startTime          = time.time()
    initialRun         = True
    ASCommitted        = np.zeros((Umax, StepSizeHR), dtype=np.int32)
    ASStorageCom       = np.ones((4, StepSizeHR), dtype=float)
    CapShareAll        = np.zeros((Umax, StepSizeHR), dtype=float)
    Act_GenTemp        = copy.deepcopy(Act_Gen)              
    inputs = []
    inputs.append(copy.deepcopy((nCountries, StepSizeHR,nPriceRegions,importConDE,DSRDemand, FBDummy, NTCMatrix, \
               Flows, Yr, PriceRegions, ResidualLoad,CHPProduction, CHPGeneration, ExoFlows, PowerToGasDemand, \
               ResidualLoadID, IDRampShare, StartHeuristic, StepSizeD, T_excel, FBToDate, \
               FBStartDate, nInterconnectors, HourlyNTC, Uprmax, StackCumCapacity, StackPrice, \
               PlantList, StackUIndex, FBDateIndex, FBMatrixInput, FBPrices, FBImports,CHPProd, StartStop, initialRun,\
               MC_Min, VC_Min, VC_Max, Cap_Min, Cap_Max, Act_Gen, MarkupFactor,  MSGShare, StartStatus, ExportOppLoss, UnitPrice, StartCost, HoursOffline, \
               nStartStopIterations, LastOppLoss, Umax, Tstart_excel, StepSize, UnitAddOn, season, resPlants,waterValue, resAvailability, storageCapacity, caesFuel
                ) ) )
    
    # Calculate the spot prices
    CommitedProduction, MFuel, MarUnit, storageProduction, RL, NTCMatrix, EPrices, Flows, FBPrices, FBImports, InitialDispatch,\
        FinalDispatch, StartExp, waterValue, Act_Gen, ExportOppLoss, StackPrice, StackCumCapacity, StackUIndex,UnitPrice,StartStatus, HoursOffline, PlantList, LastOppLoss = \
               CalcPowerPrices(nCountries,ASCommitted,ASStorageCom,CapShareAll, StepSizeHR,nPriceRegions,importConDE,DSRDemand, FBDummy, NTCMatrix, \
               Flows, Yr, PriceRegions, ResidualLoad,CHPProduction, CHPGeneration, ExoFlows, PowerToGasDemand, False, \
               ResidualLoadID, IDRampShare, StartHeuristic, StepSizeD, T_excel, FBToDate, \
               FBStartDate, nInterconnectors, HourlyNTC, Uprmax, StackCumCapacity, StackPrice, \
               PlantList, StackUIndex, FBDateIndex, FBMatrixInput, FBPrices, FBImports,CHPProd, StartStop, initialRun,\
               MC_Min, VC_Min, VC_Max, Cap_Min, Cap_Max, Act_Gen, MarkupFactor,  MSGShare, StartStatus, ExportOppLoss, UnitPrice, StartCost, HoursOffline, \
               nStartStopIterations, LastOppLoss, Umax, Tstart_excel, StepSize, UnitAddOn, season, resPlants,waterValue, resAvailability, storageCapacity, caesFuel, CommitedProduction, startCostAllocation)
     
#    if np.isnan(EPrices).any():
#        print('warning NAN value in Eprices')
#        
#    if np.min(EPrices) < -10:
#        print('warning prices are too low')
        
    EPricesAS       = EPrices 
    if ASModule:
        auctionResult, ASCommitted, ASStorageCom, CapShareAll, RevID = \
            AncillarySerive(storageCapacity[:,Yr,:],caesFuel,AuctionSpecs,auctionVol, Uprmax[0], EPrices[:, 0], MarkupFactor, MC_Min, VC_Min, VC_Max, StartCost, MSGShare, FinalDispatch, HoursOffline, StepSizeD, \
                            Cap_Max,Cap_Min, PlantList, StepSizeHR, Act_GenTemp, StackUIndex, StackPrice, StackCumCapacity,CommitedProduction, ASCommitted,ASStorageCom, CapShareAll)
            
#        nCountries, StepSizeHR,nPriceRegions,importConDE,DSRDemand, FBDummy, NTCMatrix, \
#               Flows, Yr, PriceRegions, ResidualLoad,CHPProduction, CHPGeneration, ExoFlows, PowerToGasDemand, \
#               ResidualLoadID, IDRampShare, StartHeuristic, StepSizeD, T_excel, FBToDate, \
#               FBStartDate, nInterconnectors, HourlyNTC, Uprmax, StackCumCapacity, StackPrice, \
#               PlantList, StackUIndex, FBDateIndex, FBMatrixInput, FBPrices, FBImports,CHPProd, StartStop, initialRun,\
#               MC_Min, VC_Min, VC_Max, Cap_Min, Cap_Max, Act_Gen, MarkupFactor,  MSGShare, StartStatus, ExportOppLoss, UnitPrice, StartCost, HoursOffline, \
#               nStartStopIterations, LastOppLoss, Umax, Tstart_excel, StepSize, UnitAddOn, season, resPlants,waterValue, resAvailability, storageCapacity, caesFuel = inputs[0]    
#        inputs = []
#
#        # Calculate he final spot prices which takes the plants in the Ancillary Service market into account             
#        CommitedProduction, MFuel, MarUnit, storageProduction, RL, NTCMatrix, EPrices, Flows, FBPrices, FBImports, InitialDispatch,\
#            FinalDispatch, StartExp, waterValue, Act_Gen, ExportOppLoss, StackPrice, StackCumCapacity, StackUIndex,UnitPrice,StartStatus, HoursOffline, PlantList, LastOppLoss = \
#                CalcPowerPrices(nCountries, ASCommitted,ASStorageCom,CapShareAll,StepSizeHR,nPriceRegions,importConDE,DSRDemand, FBDummy, NTCMatrix, \
#                                Flows, Yr, PriceRegions, ResidualLoad,CHPProduction, CHPGeneration, ExoFlows, PowerToGasDemand, False, \
#                                ResidualLoadID, IDRampShare, StartHeuristic, StepSizeD, T_excel, FBToDate, \
#                                FBStartDate, nInterconnectors, HourlyNTC, Uprmax, StackCumCapacity, StackPrice, \
#                                PlantList, StackUIndex, FBDateIndex, FBMatrixInput, FBPrices, FBImports,CHPProd, StartStop, initialRun,\
#                                MC_Min, VC_Min, VC_Max, Cap_Min, Cap_Max, Act_Gen, MarkupFactor,  MSGShare, StartStatus, ExportOppLoss, UnitPrice, StartCost, HoursOffline, \
#                                nStartStopIterations, LastOppLoss, Umax, Tstart_excel, StepSize, UnitAddOn, season, resPlants,waterValue, resAvailability, storageCapacity, caesFuel)
    else:
        EPricesAS       = EPrices
        auctionResult   = 0
    
    if CalculateIntraday: #If applicable start the ID Heuristic
       
#        _, _, MarUnitID, RLID, IntraDayPrices, FlowsID,_, _= \
#            CalculatePricesAndFlows(importConDE,DSRDemand, FBDummy, False, NTCMatrix, \
#                                Flows, StepSizeHR, Yr, nPriceRegions, nCountries, PriceRegions, ResidualLoad, \
#                                CommitedProduction, CHPProduction, CHPGeneration, ExoFlows, PowerToGasDemand, True, \
#                                ResidualLoadID, IDRampShare, StartHeuristic, StepSizeD, T_excel, FBToDate, \
#                                FBStartDate, nInterconnectors, HourlyNTC, Uprmax, StackCumCapacity, StackPrice, \
#                                PlantList, StackUIndex, FBDateIndex, FBMatrixInput, FBPrices, FBImports,CHPProd, storageProduction)
        MarUnitID = MarUnit
        RLID = RL
        IntraDayPrices = EPrices
        FlowsID = Flows

#        MarUnitID, RLID, IntraDayPrices, FlowsID, FBPrices, FBImports,StackPriceID, StackCumCapacityID = \
#                CalcPowerPrices(nCountries, ASCommitted,ASStorageCom,CapShareAll, StepSizeHR,nPriceRegions,importConDE,DSRDemand, FBDummy, NTCMatrix, \
#                                Flows, Yr, PriceRegions, ResidualLoad,CHPProduction, CHPGeneration, ExoFlows, PowerToGasDemand, True, \
#                                ResidualLoadID, IDRampShare, StartHeuristic, StepSizeD, T_excel, FBToDate, \
#                                FBStartDate, nInterconnectors, HourlyNTC, Uprmax, StackCumCapacity, StackPrice, \
#                                PlantList, StackUIndex, FBDateIndex, FBMatrixInput, FBPrices, FBImports,CHPProd, False, initialRun,\
#                                MC_Min, VC_Min, VC_Max, Cap_Min, Cap_Max, Act_Gen, MarkupFactor,  MSGShare, StartStatus, ExportOppLoss, UnitPrice, StartCost, HoursOffline, \
#                                nStartStopIterations, LastOppLoss, Umax, Tstart_excel, StepSize, UnitAddOn, season, resPlants,waterValue, resAvailability, storageCapacity, caesFuel)

        
        bidPriceLadder  = np.zeros((StepSizeHR, 121), dtype =float)
        stepsInLadder   = (np.arange(121) * 50)-3000 # steps of 50 MW starting at -1000 MW
        CumCapTemp      = copy.deepcopy(StackCumCapacity)
        RLIDTemp        = copy.deepcopy(RLID)
#        print(np.array_equal(CumCapTempInitial,CumCapTemp))
        
        for H in range(StepSizeHR):
            SliceStack          = CumCapTemp[H, 0,:Uprmax[0]+3]
            SliceIndex          = StackUIndex[H, 0,:Uprmax[0]+3]
            if ASModule:
                for U in RevID:
                    if U < 10000: 
                        if ASCommitted[U,H] > 0:
                            i                   = np.where(SliceIndex == U)
                            if len(i[0]) == 1:
                                i                   = int(i[0])
                                marginalUnit        = np.searchsorted(SliceStack, RLIDTemp[0,H])
                                SliceStack[i:]     += ASCommitted[U,H] * 2
                                RLIDTemp[0,H]      += ASCommitted[U,H]
                            # else:
                            #     logger.info("Cannot find AS unit with ID '%s'", U)
                    
#            for Uindex in range(Uprmax[0]): # remove start-stop units, 
#                U   = StackUIndex[H, 0, Uindex+3]
#                if Cap_Max[U,H] <= SliceStack[Uindex+3] - SliceStack[Uindex+2] and PlantList.FT[U] < 12:
#                    SliceStack[Uindex+3:] -= SliceStack[Uindex+3] - SliceStack[Uindex+2]
                        
            for i, bidStep in enumerate(stepsInLadder):
                marginalUnit        = np.searchsorted(SliceStack, RLIDTemp[0,H]+bidStep)
                bidPriceLadder[H,i] = StackPrice[H,0,marginalUnit]
                
    else:
        bidPriceLadder  = 0
        MarUnitID       = np.zeros((1, 1), dtype=np.int16)
        RLID            = np.zeros((1, 1), dtype=np.int32)
        FlowsID         = np.zeros((1, 1), dtype=np.int32)

    timerSet["run_model"] += time.time() - startTime
    startTime              = time.time()
    HourlyGasDemand        = np.zeros((StepSizeHR, nCountries), dtype=float)
    
    if not FBDummy and ExportToDB:
        GenTemp, PlantGeneration, CurrentProductionDA, CurrentProductionIDUP, DARampUp, DARampDown, IDRampUp, IDRampDown, \
           ExoFlows, GrossRevenues, GrossRevenuesID,CarbonEmissions, FuelConsumption, HourlyGasDemand,GenerationMonthly,RunningHours, TotalFlows, MonthlyPrice = CollectModelResults(DSRDemand,MFuel, MarUnit, \
                        MarUnitID, nPriceRegions, StartHeuristic, StepSizeD,  Uprmax, StackUIndex, PlantList, \
                        PriceRegions, nFuels, StepSizeHR, EPrices, Mindex2, UnitPrice, Act_Gen, Cap_Max, RL, StackCumCapacity, VC_Max, \
                        VC_Min, GenTemp, ExportPlantGeneration, CalculateIntraday, \
                        CurrentProductionDA, IntraDayPrices, RLID, IDPremium, IDRampShare, CurrentProductionIDUP, \
                        Flows, FlowsID, nCountries, CHPProduction, CommitedProduction,\
                        CHPGeneration, Yr, ExoFlows, nInterconnectors,NTCMatrix, DARampUp, DARampDown, IDRampUp, IDRampDown, GrossRevenues, \
                        GrossRevenuesID,CarbonEmissions, FuelConsumption, HourlyGasDemand,GenerationMonthly,RunningHours, PowerToGasDemand, TotalFlows,MonthlyPrice, StartExp, PeakDummy,storageProduction)
    else:
        PlantGeneration = 0
    
    timerSet["collect_result"] += time.time() - startTime
    
    return timerSet, NTCMatrix, MFuel, EPrices, IntraDayPrices, Flows, Cap_Min, Cap_Max, Act_Gen, MSGShare, ExportOppLoss, CommitedProduction, StackPrice, \
           StackCumCapacity, StackUIndex, UnitPrice, StartStatus, HoursOffline, PlantList, LastOppLoss, GenTemp, PlantGeneration, CurrentProductionDA, \
           CurrentProductionIDUP, DARampUp, DARampDown, IDRampUp, IDRampDown, ExoFlows, FBPrices, FBImports, GrossRevenues, GrossRevenuesID, CarbonEmissions, \
           FuelConsumption, HourlyGasDemand,GenerationMonthly,RunningHours,TotalFlows, MonthlyPrice, EPricesAS, auctionResult,bidPriceLadder, waterValue


# @numba.jit(nopython=True, cache=True)
def CalcPowerPrices(nCountries,ASCommitted,ASStorageCom,CapShareAll,StepSizeHR,nPriceRegions,importConDE,DSRDemand, FBDummy, NTCMatrix, \
                                Flows, Yr, PriceRegions, ResidualLoad,CHPProduction, CHPGeneration, ExoFlows, PowerToGasDemand, IDPrices, \
                                ResidualLoadID, IDRampShare, StartHeuristic, StepSizeD, T_excel, FBToDate, \
                                FBStartDate, nInterconnectors, HourlyNTC, Uprmax, StackCumCapacity, StackPrice, \
                                PlantList, StackUIndex, FBDateIndex, FBMatrixInput, FBPrices, FBImports,CHPProd, StartStop, initialRun,\
                                MC_Min, VC_Min, VC_Max, Cap_Min, Cap_Max, Act_Gen, MarkupFactor,  MSGShare, StartStatus, ExportOppLoss, UnitPrice, StartCost, HoursOffline, 
                                nStartStopIterations, LastOppLoss, Umax, Tstart_excel, StepSize, UnitAddOn, season, resPlants,waterValue, resAvailability, storageCapacity, caesFuel, CommitedProduction, startCostAllocation: int):
    
    # CommitedProduction = np.zeros((nCountries, StepSizeHR), dtype=float)
    storageProduction  = np.zeros((nCountries, StepSizeHR,5), dtype = float)
    RecoverStartDummy  = False
    
    while not RecoverStartDummy:
        
        NTCMatrix, MFuel, MarUnit, RL, EPrices, Flows, FBPrices, FBImports = \
            CalculatePricesAndFlows(importConDE,DSRDemand, FBDummy, initialRun, NTCMatrix, \
                                Flows, StepSizeHR, Yr, nPriceRegions, nCountries, PriceRegions, ResidualLoad, \
                                CommitedProduction, CHPProduction, CHPGeneration, ExoFlows, PowerToGasDemand, IDPrices, \
                                ResidualLoadID, IDRampShare, StartHeuristic, StepSizeD, T_excel, FBToDate, \
                                FBStartDate, nInterconnectors, HourlyNTC, Uprmax, StackCumCapacity, StackPrice, \
                                PlantList, StackUIndex, FBDateIndex, FBMatrixInput, FBPrices, FBImports,CHPProd, storageProduction)

        if StartStop:
            RecoverStartDummy   = False
            if initialRun:
                InitialDispatch     = np.zeros((Umax, StepSizeHR), dtype=np.int32)
                FinalDispatch       = np.zeros((Umax, StepSizeHR), dtype=np.int32)
                StartExp            = np.zeros(Umax, dtype= float)
                nStartStopLoops     = 0
                countLoops          = 0
                initialRun          = False

            Act_Gen, ExportOppLoss, CommitedProduction, StackPrice, StackCumCapacity, StackUIndex, InitialDispatch, FinalDispatch, UnitPrice, \
            StartStatus, HoursOffline, PlantList, LastOppLoss, RecoverStartDummy, nStartStopLoops, StartExp, waterValue, storageProductionIncr = \
                    ModStartStopHeuristic.StartStopHeuristicThree(InitialDispatch, FinalDispatch, MC_Min, VC_Min, VC_Max, Cap_Min, Cap_Max, Act_Gen, \
                            MarkupFactor, CommitedProduction, MSGShare, StartStatus, ExportOppLoss, PlantList, PriceRegions, StackPrice, StackUIndex, \
                            StackCumCapacity, UnitPrice, StartHeuristic, StartCost, HoursOffline, EPrices, nStartStopLoops, \
                            nStartStopIterations, LastOppLoss, StepSizeD, T_excel, Uprmax, Umax, StepSizeHR, Tstart_excel, StepSize, nPriceRegions, 
                            RecoverStartDummy,UnitAddOn, StartExp, season, resPlants,waterValue, resAvailability, storageCapacity[:,Yr,:], caesFuel, nCountries, ASCommitted, ASStorageCom,CapShareAll, startCostAllocation)

            if countLoops < nStartStopIterations:
                countLoops        += 1
                storageProduction += storageProductionIncr/nStartStopIterations

        else: 
            StartExp            = np.zeros(Umax, dtype= float)
            RecoverStartDummy   = True

    if IDPrices:
        return MarUnit, RL, EPrices, Flows, FBPrices, FBImports, StackPrice, StackCumCapacity
    else:
        return CommitedProduction, MFuel, MarUnit, storageProduction, RL, NTCMatrix, EPrices, Flows, FBPrices, FBImports, InitialDispatch,\
               FinalDispatch, StartExp, waterValue, Act_Gen, ExportOppLoss, StackPrice, StackCumCapacity, StackUIndex,UnitPrice,StartStatus, HoursOffline, PlantList, LastOppLoss


#@numba.jit(nopython=True, cache=True)
def AncillarySerive(storageCapacity,caesFuel, AuctionSpecs, auctionVol, nUnits, PowerPricePR, MarkupFactor, MC_Min, VC_Min, VC_Max, StartCost, MSGShare, FinalDispatch, HoursOffline, StepSizeD, Cap_Max, Cap_Min,PlantList, StepSizeHR, Act_Gen, StackUIndexAS, StackPriceAS, StackCumCapacityAS, CommittedProduction, ASCommitted,ASStorageCom,CapShareAll):
    
    PR              = 0 # we only apply this function for Dutch plants --> priceRegion 0
    C               = 0
    extraASUnits    = 4
    auctionShare    = 0.25 # Specifies which part of the rampinf volume is offerd for Ancillary services
    AuctionStep     = int(round(auctionVol[0,0]))
    nAuctions       = int(StepSizeD/AuctionStep) + (StepSizeD % AuctionStep > 0)
    auctionResult   = np.zeros((nAuctions,5, nUnits+ extraASUnits), dtype= float)
    CAESProduction  = np.zeros((len(PowerPricePR)), dtype= float) + (storageCapacity[3,C] * 90/160)
    
    for Auction in range(nAuctions):
        stD         = Auction * AuctionStep
        endD        = min((Auction + 1) * AuctionStep, StepSizeD)
        auctionVolume   = int(round(auctionVol[stD,1]))
        RevUnres    = np.zeros(nUnits + extraASUnits, dtype= float)
        RevRes      = np.zeros(nUnits + extraASUnits, dtype= float)
        RevID       = np.zeros(nUnits + extraASUnits, dtype= np.int16)
        RevCap      = np.zeros(nUnits + extraASUnits, dtype= np.int16)
        Cap_max_Unit = np.zeros(nUnits + extraASUnits, dtype= np.int16)
        for Uindex in range(nUnits):
            U               = StackUIndexAS[0, PR, Uindex+3]
            startSt         = FinalDispatch[U, stD*24]
            HrOffline       = HoursOffline[U]
            if PlantList.CHP[U] > 0: 
                isCHP = True
                Share           = np.ones(((endD - stD +1)*24), dtype= float) *auctionShare
            else:
                isCHP = False  
                Share           = np.ones(((endD - stD +1)*24), dtype= float) * (1-MSGShare[U])*auctionShare
            ShareTemp       = np.zeros(((endD - stD +1)*24), dtype= float)
            Cap_max_Unit[Uindex] = np.min(Cap_Max[U,stD*24:endD*24]-Act_Gen[U,stD*24:endD*24])
            RevID[Uindex]   = U
            if PlantList.CHP[U] > 0:    isCHP = True
            else:                       isCHP = False     
            if Cap_max_Unit[Uindex] > 6:
                a,b,c, RevUnres[Uindex] = ModStartStopHeuristic.OptimalDispatch(PowerPricePR[stD*24:endD*24], MarkupFactor, MC_Min[:,stD:endD], VC_Min[:,stD:endD], VC_Max[:,stD:endD], StartCost[:,stD:endD], MSGShare, startSt, HrOffline, U, endD-stD, Cap_Max,ShareTemp, isCHP)
                a,b,c, RevRes[Uindex]   = ModStartStopHeuristic.OptimalDispatch(PowerPricePR[stD*24:endD*24], MarkupFactor, MC_Min[:,stD:endD], VC_Min[:,stD:endD], VC_Max[:,stD:endD], StartCost[:,stD:endD], MSGShare, startSt, HrOffline, U, endD-stD, Cap_Max, Share, isCHP)
                if RevUnres[Uindex] <  RevRes[Uindex]:
                    print(RevUnres[Uindex])
                    print(Uindex)
                RevCap[Uindex]          = Cap_max_Unit[Uindex] * Share[0]
        
        Uindex += 1
        for storage in range(4):
            if storageCapacity[storage,C] > 0:
                if storage <3:
                    _,RevUnres[Uindex + storage]= ModStartStopHeuristic.Battery_Optimization(PowerPricePR[stD*24:endD*24], storageCapacity[storage,C], storageCapacity[storage,C]*((storage+1)*2), 0.9, 20)/storageCapacity[storage,C]
                    RevCap[Uindex + storage]   = storageCapacity[storage,C] * ((storage +1)/6)
                else:
                    a, b, RevUnres[Uindex + storage] = ModStartStopHeuristic.CAES_Optimization(PowerPricePR[stD*24:endD*24],caesFuel[C,stD:endD], storageCapacity[storage,C])
                    RevCap[Uindex + storage]    = 70/160 * storageCapacity[storage,C]
                    genCap                      = storageCapacity[storage,C] - RevCap[Uindex + storage]
                    temp                        = (np.sum(PowerPricePR[stD*24:endD*24]) - np.sum(caesFuel[C,stD:endD])*1.12*24)*genCap - (2.7 * storageCapacity[storage,C] *(endD-stD) *24)
                    compHours                   = int(round((genCap/1.8 * (endD-stD) *24) / (123.6/160.1 * storageCapacity[storage,C])))+1
                    tempPrices                  = PowerPricePR[stD*24:endD*24]
                    permutation                 = tempPrices.argsort()
                    tempPrices                  = tempPrices[permutation]
                    RevRes[Uindex + storage]    = (temp - (np.average(tempPrices[:compHours])+2.3) * (genCap/1.8 * (endD-stD) *24))/storageCapacity[storage,C]
                    Compressor                  = np.zeros((len(tempPrices)), dtype= float)
                    Compressor[:compHours]      = (genCap/1.8 * (endD-stD) *24)/compHours
                    permutation                 = permutation.argsort()
                    Compressor                  = Compressor[permutation]                  
                    CAESProduction[stD*24:endD*24] -= Compressor  
                    
                Cap_max_Unit[Uindex + storage]  = storageCapacity[storage,C]
                RevID[Uindex + storage]         = 10000 + storage 

        RevLoss     = RevUnres - RevRes
        for U in range(len(RevLoss)):
            if RevID[U] <10000:
                RevLoss[U] = RevLoss[U]/((1-MSGShare[RevID[U]])*auctionShare)/((endD-stD)*24)
            elif RevID[U] < 10003:
                RevLoss[U] = RevLoss[U]/((endD-stD)*24)
            else:
                RevLoss[U] = RevLoss[U]/((endD-stD)*24)/(70/160)
        
        permutation = RevLoss.argsort()
        RevLoss     = RevLoss[permutation]
        RevID       = RevID[permutation]
        RevCap      = RevCap[permutation]
        Cap_max_Unit= Cap_max_Unit[permutation]
        RevCapCum   = np.cumsum(RevCap)
              
        for i, cumCap in enumerate(RevCapCum):
            if i == len(RevCapCum):
                print('insufficient Ancillary Service capacity')
                i -=1
            if cumCap >= auctionVolume: break
        
        # put the bids in an array for export later 
        auctionResult[Auction,0,0] = RevLoss[i]
        auctionResult[Auction,1,0] = auctionVolume
        auctionResult[Auction,1,1] = auctionVolume        
        auctionResult[Auction,2,:] = RevCapCum
        auctionResult[Auction,3,:] = RevLoss
        auctionResult[Auction,4,:] = RevID
        
        RevID   = RevID[:i+1]
        
        for H in range(stD*24,endD*24):
            for i, U in enumerate(RevID):
                if RevLoss[i] > 0:
                    if U < 10000:
                        ASCommitted[U,H]  = RevCap[i]
                        CapShareAll[U,H]  = RevCap[i]/Cap_max_Unit[i]
                    elif U < 10003:
                        ASStorageCom[U-10000,H] = 1 - (RevCap[i]/Cap_max_Unit[i])
                    else:
                        ASStorageCom[U-10000,H] = CAESProduction[H]
        
    return auctionResult, ASCommitted, ASStorageCom,CapShareAll, RevID
                
@numba.jit(nopython=True, cache=True)
def CollectModelResults(DSRDemand, MFuel, MarUnit,MarUnitID, nPriceRegions, StartHeuristic, StepSizeD, Uprmax, StackUIndex, PlantList, PriceRegions, \
                        nFuels, StepSizeHR, EPrices, Mindex2, UnitPrice, Act_Gen, Cap_Max, RL, StackCumCapacity, VC_Max, VC_Min, GenTemp, \
                        ExportPlantGeneration, CalculateIntraday, CurrentProductionDA, IntraDayPrices, RLID, IDPremium, \
                        IDRampShare, CurrentProductionIDUP, Flows,FlowsID, nCountries, CHPProduction, CommitedProduction, CHPGeneration, Yr, \
                        ExoFlows, nInterconnectors, NTCMatrix, DARampUp, DARampDown, IDRampUp, IDRampDown, GrossRevenues, GrossRevenuesID, \
                        CarbonEmissions, FuelConsumption, HourlyGasDemand,GenerationMonthly,RunningHours, PowerToGasDemand, TotalFlows, MonthlyPrice, StartExp, PeakDummy,storageProduction):

    PRExport = np.zeros(nPriceRegions, dtype=np.int16)
    
    if ExportPlantGeneration and CarbonEmissions.shape[1] > 0:
        PlantGeneration = np.zeros((StepSizeHR,GrossRevenues.shape[1]+2), dtype=np.int32) 
    else:
        PlantGeneration = np.zeros((1, 1), dtype=np.int32)
        
    for C in range(nCountries):
        PR = PriceRegions.Region[C]
        if PriceRegions.ExportMonthly[C] > -1 and PRExport[PR] == 0 :
                PRExport[PR] = 1
                GenTemp, PlantGeneration, CurrentProductionDA,CurrentProductionIDUP, GrossRevenues, GrossRevenuesID, CarbonEmissions, FuelConsumption, HourlyGasDemand,RunningHours\
                        = CreateMonthlyValues(MarUnit, MarUnitID, PR, StartHeuristic, \
                                Uprmax, StackUIndex, PlantList, PriceRegions, \
                                StepSizeHR, EPrices, UnitPrice, Act_Gen, Cap_Max, RL, \
                                StackCumCapacity, VC_Max, VC_Min, GenTemp, \
                                ExportPlantGeneration, PlantGeneration,\
                                CalculateIntraday, CurrentProductionDA, IntraDayPrices, RLID, IDPremium, \
                                IDRampShare, CurrentProductionIDUP, Mindex2, GrossRevenues, GrossRevenuesID, CarbonEmissions, FuelConsumption, HourlyGasDemand, RunningHours, StartExp)
    
    for H in range(StepSizeHR):
        Mind                             = Mindex2[H]
        TotalFlows[Mind,:nInterconnectors]  += Flows[H,:nInterconnectors]
        MonthlyPrice[Mind,1:,0]           += EPrices[H,:]
        MonthlyPrice[Mind,0,0]            += 1
        if PeakDummy[H] == 1:
            MonthlyPrice[Mind,1:,1]     += EPrices[H,:]
            MonthlyPrice[Mind,0,1]      += 1
               
    for C in range(nCountries):
        CIMonthly = PriceRegions.ExportMonthly[C]
        PR        = PriceRegions.Region[C]
        if CIMonthly >= 0:
            for H in range(StepSizeHR):
                if RL[PR,H] < 0: 
                    GenTemp[H, CIMonthly, 14] -= RL[PR,H]
                GenTemp[H, CIMonthly, 12] -= DSRDemand[C,H]
                GenTemp[H, CIMonthly, 15] -= PowerToGasDemand[H // 24,C]
                GenTemp[H, CIMonthly, 23] = storageProduction[C ,H,0] + storageProduction[C ,H,1]+storageProduction[C ,H,2]
                GenTemp[H, CIMonthly, 24] = storageProduction[C ,H,3]
                GenTemp[H, CIMonthly, 29] = storageProduction[C ,H,4]
                GenTemp[H, CIMonthly, 25] = CHPProduction[Yr, C] * CHPGeneration[H, C]
                GenTemp[H, CIMonthly, 26] = CommitedProduction[C, H]
                Htemp = Mindex2[H]
                
                # Old loop before implementing the demand from data centers. 
                #for fuelType in range(29):
                #    GenerationMonthly[Htemp,CIMonthly,fuelType]+= GenTemp[H, CIMonthly, fuelType]/1000000

                # New code to export Data center monthly demand...
                for fuelType in range(31):
                    if fuelType == 29:  # Skip index 29 completely
                        continue
                    elif fuelType == 30:  # Assign index 30 data to index 29
                        GenerationMonthly[Htemp, CIMonthly, 29] += GenTemp[H, CIMonthly, 30] / 1000000
                    else:  # Normal case
                        GenerationMonthly[Htemp, CIMonthly, fuelType] += GenTemp[H, CIMonthly, fuelType] / 1000000
               
    if CalculateIntraday:
        for H in range(StepSizeHR):
            for PR in range(nPriceRegions):
                if RLID[PR, H] > RL[PR, H]:
                    IntraDayPrices[H, PR] +=  IDPremium
                elif RLID[PR, H] < RL[PR, H]:
                    IntraDayPrices[H, PR] -=  IDPremium
        
        for C in range(nCountries):
            if PriceRegions.ExportMonthly[C] >= 0:
                for H in range(StepSizeHR):
                    CurrentProductionDA, CurrentProductionIDUP, DARampUp, DARampDown, IDRampUp, IDRampDown, \
                            ExoFlows, RL = CollectRampingSupply(C, H, PriceRegions, nFuels, ExoFlows, Mindex2, \
                                    RL, CurrentProductionDA, RLID, CurrentProductionIDUP, IDRampShare, nInterconnectors, \
                                    NTCMatrix, Flows,FlowsID, DARampUp, DARampDown, IDRampUp, IDRampDown, StepSizeHR)
        Flows[StepSizeHR,:] = Flows[H,:]

    return GenTemp, PlantGeneration, CurrentProductionDA, CurrentProductionIDUP, DARampUp, DARampDown, IDRampUp, IDRampDown, \
            ExoFlows, GrossRevenues, GrossRevenuesID, CarbonEmissions, FuelConsumption, HourlyGasDemand, GenerationMonthly,RunningHours, \
            TotalFlows, MonthlyPrice

#==========================================================================================================================================================================

@numba.jit(nopython=True, cache=True)
def CalculatePricesAndFlows(importConDE,DSRDemand,FBDummy, initialRun, NTCMatrix, \
                            FlowsTemp, StepSizeHR, Yr, nPriceRegions, nCountries, PriceRegions, ResidualLoad, \
                            CommitedProduction, CHPProduction, CHPGeneration, ExoFlows, PowerToGasDemand, IDPrices, \
                            ResidualLoadID, IDRampShare, StartHeuristic, StepSizeD, T_excel, FBToDate, \
                            FBStartDate, nInterconnectors, HourlyNTC, Uprmax, StackCumCapacity, StackPrice, \
                            PlantList, StackUIndex, FBDateIndex, FBMatrixInput, FBPrices, FBImports, CHPProd, storageProduction):
    
#    if FBDummy:
#        FBHour, nFBHours, nNTCConstrains, NTCConstrains, nPTDFConstrains, StackInput, ResLoadFB, FBMatrix, plantIndex = \
#            Mod10FB.FirstFBInput(T_excel, FBStartDate, FBToDate, StepSizeD, nInterconnectors, NTCMatrix, FBDateIndex, len(PlantList), nPriceRegions)
            
    IntFlow     = np.zeros(FlowsTemp.shape[1], dtype=np.int32)   
    RLTemp      = np.zeros((nPriceRegions, StepSizeHR+1), dtype=np.int32)
    MUTemp      = np.zeros((nPriceRegions, StepSizeHR), dtype=np.int16)      
    MFuel       = np.zeros((nPriceRegions, StepSizeHR), dtype=np.int16)
    PriceTemp   = np.zeros((StepSizeHR, nPriceRegions), dtype=float)  
    AffectedPR  = np.zeros((nInterconnectors,20), dtype=np.int16)
    
    for i in range(nInterconnectors):
        PRFrom  = NTCMatrix.PRFrom[i]
        PRTo    = NTCMatrix.PRTo[i]
        k       = 0
        for j in range(nInterconnectors):
            PRFrom2 = NTCMatrix.PRFrom[j]
            PRTo2   = NTCMatrix.PRTo[j]
            if PRFrom == PRFrom2 or PRFrom == PRTo2 or PRTo == PRFrom2 or PRTo == PRTo2:
                k               +=1
                AffectedPR[i,k] = j
        AffectedPR[i,0] = k+1
             
    doFB = False
    #===================================================================================================================================
    #Calculating the residual load for each hour of each price region...    
    
    #Initial Model Run (during the first run)
    #Calculating the residual load for each PriceRegion... 
    #First substract the commited production (MustRun plants are subtracted)
    #CHP units are substracted
    #PowerToGasDemand is not really important in the short-term but in long-term. Eg: Hydrogen demand, etc. demand from the electrolysis 
    #DSR is Demand Side Response
    #CAES - Compressed Air Energy Storage
    
    for H in range(StepSizeHR):          #Initial Model Run  
        # For the current hour determine the residual Load
        ResLoad = np.zeros(nPriceRegions, dtype = np.int32)
        D       = H // 24
        for C in range(nCountries):
            PR = PriceRegions.Region[C]
            ResLoad[PR] += ResidualLoad[H, C] - \
                           CommitedProduction[C, H] - \
                           CHPProd[C,H] + \
                           PowerToGasDemand[D,C] + \
                           DSRDemand[C,H] - \
                           storageProduction[C,H,0] -\
                           storageProduction[C,H,1] -\
                           storageProduction[C,H,2] -\
                           storageProduction[C,H,3]
                           
            if IDPrices: ResLoad[PR] += round((ResidualLoadID[H, C] - ResidualLoad[H, C]) / IDRampShare)
        
        #Sets an index use daily or hourly when startstopheuristic is used.
        Sth     = np.ones(nPriceRegions, dtype=np.int16)*H
        # commented out since addition of negative merit order making things hourly
        #IF Start StartHeuristic is equal to 0 
        # for PR in range(nPriceRegions):
        #     if initialRun or StartHeuristic[PR] == 0: Sth[PR] = D
        
        #===================================================================================================================================
        #The cross border capacity is determined using the CreateNTCinput func...
        
        #In the CreateNTCInput function, we determine the cross border capacities. Given the NTC matrix. if we have the hour;y 
        
        if not FBDummy or (T_excel + D> FBToDate) or (T_excel + D + 1 <= FBStartDate):
            ResLoad, MarginalUnit, NTCMatrix, IntFlow = CreateNTCInput(importConDE,ResLoad, initialRun, H, nInterconnectors, \
                    NTCMatrix, HourlyNTC, IntFlow, IDPrices, StartHeuristic, FlowsTemp, nPriceRegions, Sth, Uprmax, StackCumCapacity)
                
            #Determination of the final price and flows..    
            if nPriceRegions > 1: 
                ResLoad, MarginalUnit, IntFlow = NTCOptimizer(ResLoad, MarginalUnit, initialRun, IDPrices, nInterconnectors, \
                    StartHeuristic, NTCMatrix, nPriceRegions, StackPrice, Sth, IntFlow, StackCumCapacity, AffectedPR)
            RLTemp[:, H]    = ResLoad
            MUTemp[:, H]    = MarginalUnit
            FlowsTemp[H,:]  = IntFlow
            
#            if not IDPrices:
            PriceTemp[H,:], MFuel   = DeterminePrices(ResLoad, MarginalUnit, MFuel, nPriceRegions, Sth, StackPrice, H, StackCumCapacity, \
                                                        PlantList, StackUIndex, IntFlow, NTCMatrix, nInterconnectors)
#                PriceTemp[H,:]      = TempEPrice
#            else:
#                for PR in range(nPriceRegions):
#                    PriceTemp[H, PR] = StackPrice[Sth[PR], PR, MUTemp[PR, H]]
    
        #===================================================================================================================================
                    
#        elif FBDummy:
#            if not doFB: doFB = True
#            FBHour += 1
#            NTCConstrains, StackInput, ResLoadFB, FBMatrix, plantIndex = Mod10FB.CreateFBInput(FBMatrix,FBMatrixInput, NTCConstrains, nNTCConstrains, FBHour, \
#            NTCMatrix, ResLoadFB,ResLoad, StackInput, StackCumCapacity, StackPrice, nInterconnectors,len(PlantList), Uprmax, nPriceRegions, Sth, T_excel,\
#            FBStartDate,FBDateIndex, H, D, plantIndex)
#       
##    if FBDummy and doFB:
#        FBPrices, FBImports= Mod10FB.FlowBasedModule(ResLoadFB, StackInput, FBMatrix, nFBHours, nPriceRegions, StepSizeHR, T_excel, FBToDate, FBStartDate, NTCConstrains, plantIndex)           

    return NTCMatrix, MFuel, MUTemp, RLTemp, PriceTemp, FlowsTemp, FBPrices, FBImports,

@numba.jit(nopython=True, cache=True)
def NTCOptimizer(ResLoad, MarginalUnit, initialRun, IDPrices, nInterconnectors, StartHeuristic, NTCMatrix,
                 nPriceRegions, StackPrice, Sth, IntFlow, StackCumCapacity, AffectedPR):

    Endpoint    = np.zeros(nInterconnectors, dtype=np.int32)
    MaxFlow     = np.zeros(nInterconnectors, dtype=np.int32)
    PRPrices    = np.zeros(nPriceRegions, dtype=float)
    
    if not initialRun:
        for i in range(nInterconnectors):
            IDCheck = IDPrices and (not StartHeuristic[NTCMatrix.PRFrom[i]] == 2 or not StartHeuristic[NTCMatrix.PRTo[i]] == 2)
            if StartHeuristic[NTCMatrix.PRFrom[i]] == 0 or StartHeuristic[NTCMatrix.PRTo[i]] == 0 or IDCheck :   
                MaxFlow[i] = 1

    #Determination of the Price for all the Priceregions for the current hour.
    for PR in range(nPriceRegions):
        PRPrices[PR] = StackPrice[Sth[PR], PR, MarginalUnit[PR]]

    #Determine the max spread between the countries and cross borders.
    MaxSpread, SecondSpread, IMax = DetermineMaxSpread(Endpoint, MaxFlow, PRPrices, nInterconnectors, NTCMatrix)

    #If possible, flow between countries with the highest spread
    while not MaxSpread == 0:
        SpreadSign  = -int(np.sign(MaxSpread))
        FlowMax     = NTCMatrix.FlowFrom[IMax] * (SpreadSign + 1) / 2 + \
                      NTCMatrix.FlowTo[IMax] * (SpreadSign - 1) / -2
        PRFrom      = NTCMatrix.PRFrom[IMax] #Specifies the priceregion from
        PRTo        = NTCMatrix.PRTo[IMax] #Specifies the priceregion TO
        RLFrom      = ResLoad[PRFrom] #Residual load of the FROM priceregion
        RLTo        = ResLoad[PRTo] #Residual load of the TO priceregion
        SthFrom     = Sth[PRFrom]
        SthTo       = Sth[PRTo]
        MUFrom      = MarginalUnit[PRFrom]
        MUTo        = MarginalUnit[PRTo]
        Flow        = IntFlow[IMax]

        #A varriable which is used to consider the price changes in the indirectly affected region. Fl from FR and DE can affect 
        #prices in the Spain too. Example: FR prices will affect the ES prices. 
        CompLoop    = False
        while abs(PRPrices[PRFrom] - PRPrices[PRTo]) >= SecondSpread:
            #Calculate the potential flow until a new plant becomes marginal or cross border capacity is reached.
            if SpreadSign > 0:
                if StackCumCapacity[SthFrom, PRFrom, MUFrom] - RLFrom <= 0:
                    MUFrom += 1
                if RLTo - StackCumCapacity[SthTo, PRTo, MUTo - 1] <= 0:
                    MUTo -= 1
                
                #Flowstep is the amount of the flow (this is the difference in the residual load)
                FlowStep = min(StackCumCapacity[SthFrom, PRFrom, MUFrom] - RLFrom,RLTo - StackCumCapacity[SthTo, PRTo, MUTo - 1])
            else:
                if RLFrom - StackCumCapacity[SthFrom, PRFrom, MUFrom - 1] <= 0:
                    MUFrom -= 1
                if StackCumCapacity[SthTo, PRTo, MUTo] - RLTo <= 0:
                    MUTo += 1
                FlowStep = max(RLTo - StackCumCapacity[SthTo, PRTo, MUTo],StackCumCapacity[SthFrom, PRFrom, MUFrom - 1] - RLFrom)    

            #Stop flowing when location spreads reverse
            if (StackPrice[SthFrom, PRFrom, MUFrom] - StackPrice[SthTo, PRTo, MUTo]) / MaxSpread < 0:
                Endpoint[IMax] = 1
                break

            #Stop flowing when max cross border capacity is reached
            if (Flow + FlowStep) * SpreadSign > abs(FlowMax):
                FlowStep        = FlowMax - Flow
                MaxFlow[IMax]   = 1
                if FlowStep == 0: break

            #Define the new flows, residual load and marginal unit (Updated values after the flows)
            Flow                += FlowStep
            RLFrom              += FlowStep
            RLTo                -= FlowStep
            MarginalUnit[PRFrom] = MUFrom
            MarginalUnit[PRTo]   = MUTo
            PRPrices[PRTo]       = StackPrice[SthTo, PRTo, MUTo]
            PRPrices[PRFrom]     = StackPrice[SthFrom, PRFrom, MUFrom]
            CompLoop             = True

        if CompLoop:
            for i in range(1,AffectedPR[IMax,0]):
                Endpoint[AffectedPR[IMax,i]] = 0
            ResLoad[PRFrom]     = RLFrom
            ResLoad[PRTo]       = RLTo
            IntFlow[IMax]       = Flow

        MaxSpread, SecondSpread, IMax = DetermineMaxSpread(Endpoint, MaxFlow, PRPrices, nInterconnectors, NTCMatrix)

    return ResLoad, MarginalUnit, IntFlow

#==========================================================================================================================================================================

@numba.jit(nopython=True, cache=True)
def DetermineMaxSpread(Endpoint, MaxFlow, PRPrices, nInterconnectors, NTCMatrix):
    """ Determine the maximum location spread """

    MaxSpread    = 0
    SecondSpread = 0
    IMax         = 0
    for i in range(nInterconnectors):
        if Endpoint[i] == 0 and MaxFlow[i] == 0:
            Spread = PRPrices[NTCMatrix.PRFrom[i]] - PRPrices[NTCMatrix.PRTo[i]]
            if abs(Spread) > abs(MaxSpread):
                SecondSpread = abs(MaxSpread)
                IMax         = i
                MaxSpread    = Spread
            elif abs(Spread) > SecondSpread:
                SecondSpread = abs(Spread)

    return MaxSpread, SecondSpread, IMax

#==========================================================================================================================================================================

@numba.jit(nopython=True, cache=True)
def CreateNTCInput(importConDE,ResLoad, initialRun, H, nInterconnectors, NTCMatrix, HourlyNTC, \
                   IntFlow, IDPrices, StartHeuristic, Flows, nPriceRegions, Sth, Uprmax, StackCumCapacity):
    
    MarginalUnit = np.zeros(nPriceRegions, dtype=np.int16)

    #==========================================================================================================================================================================
    #IF the previous hours capacity is avaiable then it is used else a factor of 0.85 is used. For eg. that's case b/w DE and NL.
    #Determining the interconnector capacity.. 
    for i in range(nInterconnectors):
        if HourlyNTC[H, i, 0] == 0.85:
            NTCMatrix.FlowFrom[i] = round(NTCMatrix.CapFrom[i] * HourlyNTC[H, i, 0])
        else:
            NTCMatrix.FlowFrom[i] = -round(HourlyNTC[H, i, 0])
        if NTCMatrix.FlowFrom[i] < 0 : NTCMatrix.FlowFrom[i] =0 
        
        #If i = 0 means it is Netherlands. Therefore, the importConDE is used. 
        #ImportConDE is import constraint Germany. This is usually taken into account when there is a lot of wind. 
        #When there's a lot of wind. The importConDE value is lowered which means the available trans cap is low.        
        if HourlyNTC[H, i, 0] == 0.85:
            NTCMatrix.FlowTo[i] = round(NTCMatrix.CapTo[i] * HourlyNTC[H, i, 0])
            if i == 0: NTCMatrix.FlowTo[i] = round(NTCMatrix.CapTo[i] * HourlyNTC[H, i, 0]*importConDE[H])
        else:
            NTCMatrix.FlowTo[i] = -round(HourlyNTC[H, i, 1]) 
        if NTCMatrix.FlowTo[i] > 0 : NTCMatrix.FlowTo[i] =0    
            
        if IntFlow[i] > NTCMatrix.FlowFrom[i]:
            IntFlow[i] = NTCMatrix.FlowFrom[i]
        elif IntFlow[i] < NTCMatrix.FlowTo[i]:
            IntFlow[i] = NTCMatrix.FlowTo[i]
        
        # Residual load is modified based on whether the country is importing or exporting. 
        ResLoad[NTCMatrix.PRFrom[i]] += IntFlow[i]
        ResLoad[NTCMatrix.PRTo[i]] -= IntFlow[i]

    #==========================================================================================================================================================================    
    #Fix all import/export flows after the initil run or when calculating ID prices
    if not initialRun:
        for i in range(nInterconnectors):
            IDCheck = IDPrices and (not StartHeuristic[NTCMatrix.PRFrom[i]] == 2 or not StartHeuristic[NTCMatrix.PRTo[i]] == 2)
            if StartHeuristic[NTCMatrix.PRFrom[i]] == 0 or StartHeuristic[NTCMatrix.PRTo[i]] == 0 or IDCheck :            
                FixedFlow                       = Flows[H, i] - IntFlow[i]
                ResLoad[NTCMatrix.PRFrom[i]]   += FixedFlow
                ResLoad[NTCMatrix.PRTo[i]]     -= FixedFlow
                IntFlow[i]                      = Flows[H, i]
                
    #==========================================================================================================================================================================
    # Determine the marginal unit at the start of the optimization
    # Based on the residual load calculated above. The marginal unit is determined below.         
    # Determining the marginal unit at the start of the optimization.    
    for PR in range(nPriceRegions):
        SliceStack          = StackCumCapacity[Sth[PR], PR,:Uprmax[PR]+3]
        MarginalUnit[PR]    = np.searchsorted(SliceStack, ResLoad[PR])

    return ResLoad, MarginalUnit, NTCMatrix, IntFlow

#==========================================================================================================================================================================
    
@numba.jit(nopython=True, cache=True)
def DeterminePrices(ResLoad, MarginalUnit, MFuel, nPriceRegions, Sth, StackPrice, H, StackCumCapacity, \
                    PlantList, StackUIndex, IntFlow, NTCMatrix, nInterconnectors):
    
    TempEPrice  = np.zeros(nPriceRegions, dtype=float)-100
    nPrices     = 0
    nLoops      = 0
                
    for PR in range(nPriceRegions):
        SthPr = Sth[PR]
        MUnit = MarginalUnit[PR]
        
        if ResLoad[PR] <= 0:
            TempEPrice[PR] = StackPrice[SthPr, PR, MUnit]
            MFuel[PR, H] = 14
            nPrices += 1
        elif ResLoad[PR] > StackCumCapacity[SthPr, PR, MUnit -1] and ResLoad[PR] < StackCumCapacity[SthPr, PR, MUnit]:
            TempEPrice[PR] = StackPrice[SthPr, PR, MUnit]
            MFuel[PR, H] = PlantList.FT[StackUIndex[SthPr, PR, MUnit]]
            nPrices += 1
                            
    while nPrices < nPriceRegions:
        for PR in range(nPriceRegions):
            if TempEPrice[PR] == -100:
                for i in range(nInterconnectors):
                    if PR == NTCMatrix.PRFrom[i] or PR == NTCMatrix.PRTo[i]:
                        if IntFlow[i] < NTCMatrix.FlowFrom[i] and \
                           IntFlow[i] > NTCMatrix.FlowTo[i]:
                            if PR == NTCMatrix.PRFrom[i]:
                                PRMarginal = NTCMatrix.PRTo[i]
                            else:
                                PRMarginal = NTCMatrix.PRFrom[i]
                            if TempEPrice[PRMarginal] > -100 and MarginalUnit[PRMarginal] > 0:
                                TempEPrice[PR] = TempEPrice[PRMarginal]
                                MFuel[PR, H] = PlantList.FT[StackUIndex[Sth[PRMarginal], PRMarginal, MarginalUnit[PRMarginal]]]
                                nPrices += 1
                                break

        nLoops += 1
        if nLoops > nPriceRegions:
            for PR in range(nPriceRegions):
                if TempEPrice[PR] == -100:
                    TempEPrice[PR] = StackPrice[Sth[PR], PR, MarginalUnit[PR]]
                    MFuel[PR, H] = PlantList.FT[StackUIndex[Sth[PR], PR, MarginalUnit[PR]]]
                    nPrices += 1

    for PR in range(nPriceRegions):
        if ResLoad[PR] > 0:
            SthPr = Sth[PR]
            MUnit = MarginalUnit[PR]
            if TempEPrice[PR] > StackPrice[SthPr, PR, MUnit + 1] or TempEPrice[PR] < StackPrice[SthPr, PR, MUnit -1]:
                TempEPrice[PR] = StackPrice[SthPr, PR, MUnit]
                MFuel[PR, H] = PlantList.FT[StackUIndex[SthPr, PR, MUnit]]

    return TempEPrice, MFuel

#==========================================================================================================================================================================

@numba.jit(nopython=True, cache=True)
def CreateMonthlyValues(MarUnit, MarUnitID, PR, StartHeuristic, Uprmax, StackUIndex, PlantList, PriceRegions, StepSizeHR, EPrices, UnitPrice, \
                        Act_Gen, Cap_Max, RL, StackCumCapacity, VC_Max, VC_Min, GenTemp, ExportPlantGeneration, PlantGeneration, CalculateIntraday, \
                        CurrentProductionDA, IntraDayPrices, RLID, IDPremium, IDRampShare, CurrentProductionIDUP, Mindex2, GrossRevenues, \
                        GrossRevenuesID, CarbonEmissions, FuelConsumption, HourlyGasDemand, RunningHours, StartExp):

    if StartHeuristic[PR] == 0:
        STDummy1 = 1
        STDummy2 = 0
    else:
        STDummy1 = 0
        STDummy2 = 1

    for Uindex in range(Uprmax[PR]):
        U           = StackUIndex[0, PR, Uindex+3]
        C           = PlantList.CO[U] - 1  #C is offset corrected (-1)
        CIMonthly   = PriceRegions.ExportMonthly[C]
        FuelType    = PlantList.FT[U]
        UICountry   = PlantList.UOutput[U]-1
        EmmFactor   = PlantList.EF[U] / 1000000.
        for H in range(StepSizeHR):
            PowerPrice  = EPrices[H, PR]
            D           = H // 24
            SthPr       = D * STDummy1 + H * STDummy2
            MInd        = Mindex2[H]
            if UnitPrice[U, SthPr] > PowerPrice:
                Productie   = Act_Gen[U, SthPr]
            elif UnitPrice[U, SthPr] < PowerPrice:
                Productie   = Cap_Max[U, SthPr]
            else:
                Productie   = RL[PR, H] - StackCumCapacity[SthPr, PR, MarUnit[PR, H] - 1] + Act_Gen[U, SthPr]
            if Productie > 0:

                # We do not update the GenTemp if FuelType is onshore, offshore and solar. 
                # This is done so that we do not export the renewables data that is curtailed
                if FuelType < 20 or FuelType > 22:     
                    GenTemp[H, CIMonthly, FuelType] += Productie #- Act_Gen[U, SthPr]
                if Productie > Act_Gen[U,SthPr]: 
                    efficiency      = PlantList.EMax[U] / 100.
                    varCosts        = VC_Max[U,D]
                else: 
                    efficiency      = PlantList.EMin[U] / 100. 
                    varCosts        = VC_Max[U,D]
                GrossRevenues[MInd, UICountry]                  += Productie * (PowerPrice - varCosts)
                CarbonEmissions[MInd, CIMonthly]                += Productie/efficiency * EmmFactor
                if FuelType-1 < FuelConsumption.shape[2]: FuelConsumption[MInd, CIMonthly, FuelType-1]    += Productie/efficiency
                if FuelType == 5: HourlyGasDemand[H, CIMonthly] += Productie/efficiency
                
                RunningHours[MInd, UICountry] += 1
                if ExportPlantGeneration:
                    PlantGeneration[H, UICountry] = Productie

            if CalculateIntraday:
                if FuelType - 1 < CurrentProductionDA.shape[1]: CurrentProductionDA[C, FuelType - 1, H]     += Productie
                Productie   -= Act_Gen[U, SthPr]
                IDProductie  = 0.0
                IDPrice      = IntraDayPrices[H, PR]
                Uprice       = UnitPrice[U, SthPr]
                if RLID[PR, H] > RL[PR, H]:
                    if Productie < Cap_Max[U, SthPr] - Act_Gen[U, SthPr]:
                        if IDPrice > Uprice:
                            IDProductie = Cap_Max[U, SthPr] - Productie - Act_Gen[U, SthPr] 
                        elif IDPrice == Uprice:
                            IDProductie = RLID[PR, H] - (StackCumCapacity[SthPr, PR, MarUnitID[PR, H]-1] + Productie)
                elif RLID[PR, H] < RL[PR, H]:
                    if Productie > 0:
                        if IDPrice < Uprice:
                            IDProductie = -Productie
                        elif IDPrice == Uprice:
                            IDProductie = RLID[PR, H] -(StackCumCapacity[SthPr, PR, MarUnitID[PR, H]-1] + Productie)
                if IDProductie != 0.0:
                    if FuelType - 1 < CurrentProductionIDUP.shape[1]: CurrentProductionIDUP[C, FuelType - 1, H] += IDProductie * IDRampShare
                    GrossRevenuesID[MInd, UICountry] += IDProductie * (IDPrice - Uprice) * IDRampShare
        GrossRevenues[MInd, UICountry] -= StartExp[U] * PlantList.CMax[U]

    return GenTemp, PlantGeneration, CurrentProductionDA, CurrentProductionIDUP, GrossRevenues,GrossRevenuesID, CarbonEmissions, FuelConsumption, HourlyGasDemand, RunningHours

#==========================================================================================================================================================================

@numba.jit(nopython=True, cache=True)
def CollectRampingSupply(C, H, PriceRegions, nFuels, ExoFlows, Mindex2, RL, CurrentProductionDA, RLID, \
                         CurrentProductionIDUP, IDRampShare, nInterconnectors, NTCMatrix, Flows, FlowsID,\
                         DARampUp, DARampDown, IDRampUp, IDRampDown, StepSizeHR):

    IDImport    = 0
    DAImport    = 0
    CIMonthly   = PriceRegions.ExportMonthly[C]
    PR          = PriceRegions.Region[C]
    Mind        = Mindex2[H]

    if RL[PR, H] < 0:
        CurrentProductionDA[PR, nFuels +1, H] = RL[PR, H]

    if RLID[PR, H] < 0 or RL[PR, H] < 0:
        if RLID[PR, H] > 0 and RL[PR, H] < 0:
            CurrentProductionIDUP[PR, nFuels +1, H] = round(-RL[PR, H] * IDRampShare)
        elif RL[PR, H] > 0 and RLID[PR, H] < 0:
            CurrentProductionIDUP[PR, nFuels +1, H] = round(RLID[PR, H] * IDRampShare)
        else:
            CurrentProductionIDUP[PR, nFuels +1, H] = round((RLID[PR, H] - RL[PR, H]) * IDRampShare)

    for i in range(nInterconnectors):   
        if NTCMatrix.PRFrom[i] == PR:
            IDImport -= FlowsID[H, i]
            DAImport -= Flows[H, i]
        elif NTCMatrix.PRTo[i] == PR:
            IDImport += FlowsID[H, i]
            DAImport += Flows[H, i]
            
    CurrentProductionDA[C,nFuels +2,H]      = DAImport + ExoFlows[H, C]
    CurrentProductionIDUP[C,nFuels +2,H]    = (IDImport - DAImport) * IDRampShare
    
    #Add the DA ramping supply to the Monthly Total
    if np.sum(CurrentProductionDA[C,:,H]) > np.sum(CurrentProductionDA[C,:,H-1]):
        DARampUp[Mind,CIMonthly,:nFuels +3] += CurrentProductionDA[C, :, H] - CurrentProductionDA[C, :, H - 1]
    else:
        DARampDown[Mind,CIMonthly,:nFuels +3] -= CurrentProductionDA[C, :, H] - CurrentProductionDA[C, :, H - 1]
        
    #Add the ID ramping supply to the Monthly Total
    if np.sum(CurrentProductionIDUP[C,:,H]) > 0:
        IDRampUp[Mind, CIMonthly, :nFuels +3]      += CurrentProductionIDUP[C, :, H]
    else:
        IDRampDown[Mind, CIMonthly, :nFuels +3]    -= CurrentProductionIDUP[C, :, H]
        
    if H == StepSizeHR - 1:
        RL[PR, StepSizeHR]                          = RL[PR, H]
        CurrentProductionDA[C, :, StepSizeHR]       = CurrentProductionDA[C, :, H]
        CurrentProductionIDUP[C, :, StepSizeHR]     = CurrentProductionIDUP[C, :, H]
        CurrentProductionDA[C, :, :StepSizeHR]      = 0
        CurrentProductionIDUP[C, :, :StepSizeHR]    = 0

    return CurrentProductionDA, CurrentProductionIDUP, DARampUp, DARampDown, IDRampUp, IDRampDown, ExoFlows, RL