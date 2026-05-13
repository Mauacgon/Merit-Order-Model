# -*- coding: utf-8 -*-
import numpy as np
import numba
from MOM import DateTimeHelper

@numba.jit(nopython=True, cache=True)
def smartCharging(FlexDemand, nCountries, StepSizeD, PriceRegions, calculateIntraday, ResidualLoad, residualLoadID, GenTemp, ResGeneration: np.ndarray, daily_ev_hp_zero_indices: np.ndarray):
    PriceRegions_ExportMonthly = PriceRegions.ExportMonthly
    
    for C in range(nCountries):
        for D in range(StepSizeD):

            # i added this ugly stuff to determine on what day we should no longer set EV and HP to zero (after THist)
            set_daily_ev_hp_zero = False
            if daily_ev_hp_zero_indices.size != 0:
                for i in range(daily_ev_hp_zero_indices.shape[0]):
                    if daily_ev_hp_zero_indices[i] == D:
                        set_daily_ev_hp_zero = True

            Start           = D * 24
            End             = Start + 24
            EVShape         = np.zeros(24, dtype=np.int32)
            HPShape         = np.zeros(24, dtype=np.int32)
            tempResGen      = ResGeneration[Start:End, C].sum(axis=1).sum(axis=1)
            tempResLoad     = ResidualLoad[Start:End, C].copy() - tempResGen
            tempResLoad    *= -1 
            permutation     = tempResLoad.argsort() #gives the indexes of the values if arranges in ascending order. 
            tempResLoad     = tempResLoad[permutation] #rearranged tempResLoad

            if not set_daily_ev_hp_zero:
                EVShape = reservoirOptimization(tempResLoad, int(round(FlexDemand[C,D,0]/6)), 1, FlexDemand[C,D,0], EVShape) # if it is not the past (where EV is set to 0), we add an EV shape to the residual load
                
            tempResLoad -= EVShape

            if not set_daily_ev_hp_zero:
                HPShape = reservoirOptimization(tempResLoad, int(round(FlexDemand[C,D,1]/6)), 1, FlexDemand[C,D,1], HPShape)

            permutation = permutation.argsort()

            if not set_daily_ev_hp_zero: # only sort EV shape and HP shape by permutation if it shouldn't be set to 0. 
                EVShape = EVShape[permutation]
                HPShape = HPShape[permutation]

            ResidualLoad[Start:End, C] += EVShape + HPShape
            if calculateIntraday == True: 
                residualLoadID[Start:End, C] += EVShape + HPShape

            CIMonthly = PriceRegions_ExportMonthly[C]
            if CIMonthly >= 0:
                GenTemp[Start:End, CIMonthly, 27]   += EVShape
                GenTemp[Start:End, CIMonthly, 28]   += HPShape

    return ResidualLoad, residualLoadID, GenTemp

@numba.jit(nopython=True, cache=True)
def storage(nCountries,sumResLoad,StartHeuristic, nFuels, resInputs, storageInputs, T, StepSizeD, PriceRegions, Yr, calculateIntraday, nMonthlyExport, hydroInflow, ResidualLoad, residualLoadID, CurrentProductionDA, GenTemp, storageCapacityInput, ResGeneration: np.ndarray):
    nTimeSteps = 4
    
    # This temporary variable is necessary because recarray.__getitem__ is relatively expensive
    # when not using numba, so manually hoisting it out of the loops gains performance.
    PriceRegions_ExportMonthly = PriceRegions.ExportMonthly
    Efficiency                 = 0.8
    resAvailability            = np.zeros((nCountries), dtype=float)
    resLoad                    = np.zeros((nCountries), dtype=float)
    for C in range(nCountries):
        resLoad [C]  = np.sum(ResidualLoad[:,C])
        for TS in range(nTimeSteps):
            optimizeStep        = int(resInputs[TS+1, 0])
            resCapacity         = int(round(resInputs[0, C+1] * resInputs[TS+1, C+1]))
            batteryStorage      = 0
            if TS == 0:
                batteryStorage  = storageCapacityInput[0,Yr, C]
            storageCapacity     = 0
            storageCapacity     = int(round(storageInputs[TS, C] + batteryStorage))
            minDif              = storageInputs[TS+4, C]
            if resCapacity > 0 or storageCapacity > 0:
                for D in range(0, StepSizeD, optimizeStep):
                    optimizeStep        = min(optimizeStep, StepSizeD - D)
                    y_, m_, d_          = DateTimeHelper.getYearMonthDayExcelDay(T + D)
                    StartInflow         = DateTimeHelper.getDayOfYear(2016, m_, d_)
                    hydroLevel          = np.sum(hydroInflow[StartInflow:StartInflow+optimizeStep, C])*24*resInputs[TS+1,C+1]
                    if sumResLoad[C] > 0:
                        resAvailability[C] += hydroLevel * (resLoad[C]/sumResLoad[C])
                    else:
                        resAvailability[C] += hydroLevel
                    Start               = D * 24
                    End                 = Start + optimizeStep * 24
                        
                    # Set the right dimensions for variables
                    tempResGen          = ResGeneration[Start:End, C].sum(axis=1).sum(axis=1)
                    tempResLoad         = ResidualLoad[Start:End, C].copy() - tempResGen
                    resProduction       = np.zeros(optimizeStep * 24, dtype=np.int16)
                    storageProduction   = np.zeros(optimizeStep * 24, dtype=np.int16)

                    # Sort the residual load but store initial order in permutation
                    permutation         = tempResLoad.argsort()
                    tempResLoad         = tempResLoad[permutation]

                    # Call the functions resProduction and storageProduction which determine the hydroproduction
                    if resCapacity > 0 and StartHeuristic[PriceRegions.Region[C]] == 0: # and C != 4:
                        resProduction           = reservoirOptimization(tempResLoad, resCapacity, optimizeStep, hydroLevel, resProduction)
                        tempResLoad            -= resProduction
                    if storageCapacity > 0:    
                        storageProduction       = storageOptimization(storageCapacity, optimizeStep, minDif, tempResLoad, storageProduction, Efficiency)
                    
                    # Put the sorted hydroproduction in orignal order and substract hydroProduction from the ResidualLoad
                    permutation                 = permutation.argsort()
                    resProduction               = resProduction[permutation]
                    storageProduction           = storageProduction[permutation]
                    hydroProduction             = resProduction + storageProduction
                    ResidualLoad[Start:End, C] -= hydroProduction

                    # export the storage production in the correct
                    if calculateIntraday == True and nMonthlyExport > 0:
                        residualLoadID[Start:End, C]               -= hydroProduction
                        CurrentProductionDA[C, nFuels, Start:End] += hydroProduction
                    CIMonthly = PriceRegions_ExportMonthly[C]
                    if CIMonthly >= 0 :
                        GenTemp[Start:End, CIMonthly, 18] += resProduction
                        if storageCapacity >  0:
                            for rowId in range(len(storageProduction)):
                                GenTemp[Start + rowId, CIMonthly, 19] += storageProduction[rowId] * (storageInputs[TS, C] / storageCapacity)
                                GenTemp[Start + rowId, CIMonthly, 23] += storageProduction[rowId] * (batteryStorage / storageCapacity)
    
    sumResLoad = resLoad
    
    return ResidualLoad, residualLoadID, CurrentProductionDA, GenTemp, resAvailability, sumResLoad

#==========================================================================================================================================================================
    
@numba.jit(nopython=True, cache=True)
def reservoirOptimization(tempResLoad, resCapacity, optimizeStep, hydroLevel, resProduction):
    j = 1
    lastHour = optimizeStep * 24 - 1

    # Start allocating hydro production to the hour(s) with the highest residual load and while hydrolevel > 0
    while hydroLevel > 0 and lastHour - j > 0:
        
        NextJ = 0
        if (tempResLoad[lastHour] - resProduction[lastHour]) - (tempResLoad[lastHour - j] - resProduction[lastHour - j]) >= (resCapacity - resProduction[lastHour]):
            QWith = (resCapacity - resProduction[lastHour])
        else:
            QWith = (tempResLoad[lastHour] - resProduction[lastHour]) - (tempResLoad[lastHour - j] - resProduction[lastHour - j])
            NextJ = 1

        # if hydrolevel is insufficient for the next step divide the remaining hydroproduction over the hours
        if hydroLevel < QWith * j:
            QWith = round(hydroLevel / j)
        hydroLevel -= QWith * j
        
        for index in range(lastHour-j+1, lastHour+1):
            resProduction[index] += QWith

        # If resProduction in lastHour equals resCapacity start use the next lastHour
        if NextJ == 0:
            lastHour -= 1
            j = 1

        j += NextJ
    
    if hydroLevel > 0:
        resProduction +=  int(round(hydroLevel/(optimizeStep* 24)))

    return resProduction

#==========================================================================================================================================================================

@numba.jit(nopython=True, cache=True)
def storageOptimization(storageCapacity, optimizeStep, minDif, tempResLoad, storageProduction, Efficiency):
    firstHour   = 0
    lastHour    = optimizeStep * 24 - 1
    i           = 1
    j           = 1
    loadFactor   = 1

    while loadFactor > 0 and (lastHour - j+1) > (0.4 * optimizeStep * 24) and (firstHour + i+1) < (0.6 * optimizeStep * 24):
        NextI = 0
        if (tempResLoad[firstHour + i] - storageProduction[firstHour + i]) - (tempResLoad[firstHour] - storageProduction[firstHour]) >= (storageCapacity / Efficiency + storageProduction[firstHour]):
            QPump = (storageCapacity / Efficiency + storageProduction[firstHour])
        else:
            QPump = ((tempResLoad[firstHour + i] - storageProduction[firstHour + i]) - (tempResLoad[firstHour] - storageProduction[firstHour]))
            NextI = 1
        NewFirstHourDummy = (NextI == 0)

        NextJ = 0
        if (tempResLoad[lastHour] - storageProduction[lastHour]) - (tempResLoad[lastHour - j] - storageProduction[lastHour - j]) >= (storageCapacity - storageProduction[lastHour]):
            QWith = storageCapacity - storageProduction[lastHour]
        else:
            QWith = (tempResLoad[lastHour] - storageProduction[lastHour]) - (tempResLoad[lastHour - j] - storageProduction[lastHour - j])
            NextJ = 1
        NewLastHourDummy = (NextJ == 0)

        if (QPump * i) * Efficiency < QWith * j:
            QWith = round((QPump * Efficiency) * i /j)
            NewLastHourDummy = False
            NextJ = 0
        else:
            QPump = round(QWith * j / i)
            NewFirstHourDummy = False
            NextI = 0

        if QPump > 0:
            if (tempResLoad[lastHour] - storageProduction[lastHour]) - (tempResLoad[firstHour] - storageProduction[firstHour]) - minDif * tempResLoad[firstHour] < (QPump + QWith):
                loadFactor = ((tempResLoad[lastHour] - storageProduction[lastHour]) - (tempResLoad[firstHour] - storageProduction[firstHour]) - minDif * tempResLoad[firstHour]) / (QPump + QWith)
                if loadFactor < 0.001: break

            for index in range(firstHour, firstHour + i):
                storageProduction[index] -= round(QPump * loadFactor)
            for index in range(lastHour - j+1, lastHour+1):
                storageProduction[index] += round(QWith * loadFactor)

        if NewFirstHourDummy == True:
            firstHour += 1
            i = 1

        if NewLastHourDummy == True:
            lastHour -= 1
            j = 1

        i += NextI
        j += NextJ

    return storageProduction