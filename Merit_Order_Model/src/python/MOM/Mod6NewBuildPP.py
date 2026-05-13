# -*- coding: utf-8 -*-
import datetime
import numba
import numpy as np
import pandas as pd
import numpy_financial as npf
from MOM import DateTimeHelper
from MOM import ModStartStopHeuristic
from MOM import Mod9Hydro

#@numba.jit(nopython=True, cache=True)
def CalculateLOLE(DemandHR, YearOfRun, nCountries, PriceRegions, EPrices, PeakDemand, GenTemp, AveragePrice, CumProdCountry, SpotPremiaCountry, \
                  CumProdLocation, SpotPremiaLocation, ExpRenAtLoc, renAtLoc, CAESRev, caesFuel, storageCapacity, ASModule, auctionResult):
    
    AveragePrice[YearOfRun,nCountries] += len(EPrices) #dummy to count the hours 
    for C in range(nCountries):
        PR          = PriceRegions.Region[C]
        CIMonthly   = PriceRegions.ExportMonthly[C]
        AveragePrice[YearOfRun,C] += EPrices[:,PR].sum()
#        PeakDemand[YearOfRun,C,0] += (EPrices[:,PR] >= 3000).sum()
        for i in range(3):
            maxValue = DemandHR[:,C,i].max()
            if maxValue > PeakDemand[YearOfRun,C,i+1]:
                PeakDemand[YearOfRun,C,i+1] = maxValue
        
        if C == 0 and storageCapacity[3,C] > 0:
            nDays= len(EPrices)//24
            CAESGen         = np.zeros((len(EPrices),4), dtype=float)
            CAESStor        = np.zeros((len(EPrices),4), dtype=float)
            CAESGen[:,0]    = GenTemp[:,CIMonthly,24]

            # CAES optimization with fixed power prices (optimal revenues)
            CAESGen[:,1], CAESStor[:,1],_ =  ModStartStopHeuristic.CAES_Optimization(EPrices[:,PR],caesFuel[C,:], storageCapacity[3,C])
            
            # CAES optimization with double storage volume
            CAESGen[:,2], CAESStor[:,2],_ =  ModStartStopHeuristic.CAES_Optimization(EPrices[:,PR],caesFuel[C,:], storageCapacity[3,C],2)            
            
            # CAES optimization with perfect foresight of 1 day   
            for D in range(nDays): 
                CAESGen[D*24:(D+1)*24,3], CAESStor[D*24:(D+1)*24,3],_  = ModStartStopHeuristic.CAES_Optimization(EPrices[D*24:(D+1)*24,PR],caesFuel[C,D:D+1], storageCapacity[3,C])            
           
            revenues = 0
            for export in range(3):
                for H in range(len(EPrices)):
                    if CAESGen[H,export] > 0:
                        CAESRev[YearOfRun, export*2]     += (EPrices[H,PR] - 2.7 - 1.12* caesFuel[C,H//24]) * CAESGen[H,export]
                        if export == 1: revenues += (EPrices[H,PR] - 2.7 - 1.12* caesFuel[C,H//24]) * CAESGen[H,export]
                        CAESRev[YearOfRun, export*2+1]   += CAESGen[H,export]
                    if CAESGen[H,export] < 0:
                        CAESRev[YearOfRun,export*2]      += (EPrices[H,PR] + 2.3) * CAESGen[H,export]
                        if export == 1: revenues += (EPrices[H,PR] + 2.3) * CAESGen[H,export]
                        
            # CAES storage revenues
            prices          = EPrices[:,PR]
            if ASModule:
                averageAuction  = np.average(auctionResult[:,0,0])
                ASRevenues      = (np.sum(prices) - (np.sum(caesFuel[C,:])*1.12*24 + len(prices)*2.7)) * 90/160
                compHours       = int(round((90/160.1/1.8 * len(prices)) / (123.6/160.1)))+1
                permutation     = prices.argsort()
                prices          = prices[permutation]
                ASRevenues     -= (np.average(prices[:compHours])+2.3) * 90/160 * len(prices) / 1.8
                ASRevenues     += averageAuction * len(prices) *70/160.1
                if revenues/storageCapacity[3,C] < ASRevenues:
                    revenues = ASRevenues * storageCapacity[3,C]
                    CAESRev[YearOfRun, 4*2+1] += len(prices)
                    CAESRev[YearOfRun, 5*2+1] += (ASRevenues -  averageAuction * len(prices) *70/160.1)
                else:
                    CAESRev[YearOfRun, 5*2+1] += revenues / storageCapacity[3,C]
                permutation     = permutation.argsort()
                prices          = prices[permutation]
             
            CAESRev[YearOfRun, 4*2] += revenues / storageCapacity[3,C]
            
            # Battery storage revenues
            _, revenues = ModStartStopHeuristic.Battery_Optimization(prices, 1,4, 0.9, 20)
            CAESRev[YearOfRun, 5*2] += revenues
            if ASModule:          
                if revenues < averageAuction/2 * len(prices):
                    CAESRev[YearOfRun, 6*2] += revenues* 1/6 + averageAuction * len(prices) * 2/6
                    CAESRev[YearOfRun, 6*2+1] += len(prices)
                    CAESRev[YearOfRun, 3*2+1] += averageAuction * len(prices) * 2/6
                else:
                    CAESRev[YearOfRun, 6*2] += revenues

        if CIMonthly >=0:                   
            for Commodity in range(3):
                for H in range(len(EPrices)):
                    CumProdCountry[YearOfRun,C, Commodity]     += GenTemp[H, CIMonthly, 20 + Commodity]
                    SpotPremiaCountry[YearOfRun,C, Commodity]  += EPrices[H,PR] * GenTemp[H, CIMonthly, 20 + Commodity]
                    if ExpRenAtLoc and C == 0 and Commodity < 2:
                        for location in range(30):
                            CumProdLocation[YearOfRun,location, Commodity]        += renAtLoc[H, Commodity,location]/100  
                            SpotPremiaLocation [YearOfRun,location, Commodity]    += EPrices[H,PR] * renAtLoc[H, Commodity,location]/100  
                        
    return PeakDemand,AveragePrice, CumProdCountry, SpotPremiaCountry, CumProdLocation, SpotPremiaLocation, CAESRev

@numba.jit(nopython=True, cache=True)
def BuildNewConnection(NTCMatrix, NewBuildInterconnectors, T, Iint, nPriceRegions, nInterconnectors):

    while T >= NewBuildInterconnectors[Iint+1, 0]:
        Iint               += 1
        if NewBuildInterconnectors[Iint, 0] > 0:
            CFrom           = NewBuildInterconnectors[Iint, 1]
            CTo             = NewBuildInterconnectors[Iint, 2]
            newConnection   = True
            #  Check if there is already a link between the two price region, if yes increase this capacity
            for i in range(nInterconnectors):
                if NTCMatrix.PRFrom[i] == CFrom and NTCMatrix.PRTo[i] == CTo:
                    NTCMatrix.CapFrom[i]    += NewBuildInterconnectors[Iint, 3]
                    NTCMatrix.CapTo[i]      -= NewBuildInterconnectors[Iint, 4]
                    newConnection            = False
                elif NTCMatrix.PRFrom[i] == CTo and NTCMatrix.PRTo[i] == CFrom:
                    NTCMatrix.CapFrom[i]    += NewBuildInterconnectors[Iint, 4]
                    NTCMatrix.CapTo[i]      -= NewBuildInterconnectors[Iint, 3]
                    newConnection            = False

            if newConnection:
                NTCMatrix.PRFrom[nInterconnectors]      = CFrom
                NTCMatrix.PRTo[nInterconnectors]        = CTo
                NTCMatrix.CapFrom[nInterconnectors]     = NewBuildInterconnectors[Iint, 3]
                NTCMatrix.CapTo[nInterconnectors]       = -NewBuildInterconnectors[Iint, 4]
                nInterconnectors                       += 1

    return NTCMatrix, nInterconnectors, Iint

def NewBuildManual(PlantList,NewBuildSpecs,ManualNewBuild, nCountries, PriceRegions, Umax, Uprmax,  SolarCapacity, LastYear, OffshoreWindCapacity, OnshoreWindCapacity,WindLocationCapacityOn, StackUIndex, UOutputmax, storageCapacity, firstYear):  
    
    nYears = LastYear -ManualNewBuild[0,0] +1
    for YR in range(nYears):
        for C in range(nCountries):
            for NB in range(1, len(NewBuildSpecs[1])+1):
                for i in range(int(ManualNewBuild[NB+C*len(NewBuildSpecs[1]) , YR])):
                    PlantList, Umax, UOutputmax, Uprmax, SolarCapacity, OffshoreWindCapacity, OnshoreWindCapacity,WindLocationCapacityOn, storageCapacity, StackUIndex = \
                         ContructNewPP(NB-1, PriceRegions, C, Umax, PlantList, NewBuildSpecs, Uprmax, SolarCapacity, OffshoreWindCapacity, OnshoreWindCapacity,WindLocationCapacityOn, StackUIndex, UOutputmax,  ManualNewBuild[0,YR],YR -(firstYear-ManualNewBuild[0,0]), storageCapacity)
                                             
    return PlantList, Umax, UOutputmax, Uprmax, SolarCapacity, OffshoreWindCapacity, OnshoreWindCapacity,WindLocationCapacityOn, storageCapacity, StackUIndex


def ContructNewPP(NewTechnology, PriceRegions, C, Umax, PlantList, NewBuildSpecs,Uprmax, SolarCapacity, OffshoreWindCapacity, OnshoreWindCapacity,WindLocationCapacityOn, StackUIndex, UOutputmax, T,Yr, storageCapacity):

    PR = PriceRegions.Region[C]
   
    if NewTechnology < 6 or NewTechnology == 10 or NewTechnology == 11:
        Umax = Umax + 1
        Uprmax[PR] = Uprmax[PR] + 1

        #Redim Plantlist
        SCFixed     = PlantList.SCFixed[:] 
        EMax        = PlantList.EMax[:] 
        SCEnergy    = PlantList.SCEnergy[:] 
        EMin        = PlantList.EMin[:] 
        VOC         = PlantList.VOC[:] 
        CO          = PlantList.CO[:]
        FT          = PlantList.FT[:]
        PT          = PlantList.PT[:] 
        CHP         = PlantList.CHP[:] 
        EF          = PlantList.EF[:] 
        CD          = PlantList.CD[:]
        DD          = PlantList.DD[:] 
        DtS         = PlantList.DtS[:]
        AC          = PlantList.AC[:] 
        MC          = PlantList.MC[:]
        CMin        = PlantList.CMin[:]
        CMax        = PlantList.CMax[:] 
        UOutput     = PlantList.UOutput[:]
        GT          = PlantList.GT[:]
        ID          = PlantList.ID[:] 
        RR          = PlantList.RR[:]
        EGR         = PlantList.EGR[:]
        AO          = PlantList.AO[:]
        MUSTRUN     = PlantList.MUSTRUN[:]
 
        del PlantList
        PlantList = np.recarray((Umax,),
                        dtype=[('SCFixed', float), ('EMax', float), ('SCEnergy', float), ('EMin', float), ('VOC', float),
                               ('CO', int), ('FT', int), ('PT', int), ('CHP', int), ('EF', float), ('CD', int), ('DD', int), ('DtS', int),
                               ('AC', float), ('MC', float), ('CMin', int), ('CMax', int), ('UOutput', int), ('GT', int), ('ID', int), ('RR', int),
                               ('EGR', int), ('AO',float), ('MUSTRUN', int)])
         
        ID1         = np.array(Umax+10000, dtype=int)
        CO1         = np.array(C+1, dtype=int)
        CD1         = np.array(DateTimeHelper.excel_date(datetime.datetime(T,1,1)) , dtype=int)
        DD1         = np.array(DateTimeHelper.excel_date(datetime.datetime(T +50,1,1)), dtype=int)
        CMax1       = np.array((NewBuildSpecs[15, NewTechnology] * PriceRegions.NBMultiplier[C]),dtype=int)
        CMin1       = np.array((CMax1 * NewBuildSpecs[13, NewTechnology]),dtype=int)
        CHP1        = np.array(0, dtype=int)
        MUSTRUN1    = np.array(0, dtype=int)
        EMax1       = np.array((NewBuildSpecs[1, NewTechnology] * 100), dtype=float)
        EMin1       = np.array((NewBuildSpecs[14, NewTechnology] * 100),dtype=float)
        SCFixed1    = np.array((NewBuildSpecs[11, NewTechnology]), dtype=float)
        SCEnergy1   = np.array((NewBuildSpecs[12, NewTechnology]),dtype=float)
        PT1         = np.array(8, dtype=int)
        RR1         = np.array(1, dtype=int)
        EGR1        = np.array(0, dtype=int)
        AO1         = np.array(0, dtype=float)
        FT1         = np.array((NewBuildSpecs[0, NewTechnology]),dtype=int)
        EF1         = np.array((NewBuildSpecs[10, NewTechnology]),dtype=float)
        VOC1        = np.array((NewBuildSpecs[4, NewTechnology] - (Umax+1) / 50000),dtype=float)
        DtS1        = np.array(1, dtype=int)
        GasIndex    = np.array(1, dtype=int)
 
        PlantList.ID        = np.append(ID, ID1)
        PlantList.CO        = np.append(CO, CO1)
        PlantList.CD        = np.append(CD, CD1)
        PlantList.DD        = np.append(DD, DD1)
        PlantList.CMax      = np.append(CMax, CMax1)
        PlantList.CMin      = np.append(CMin, CMin1)
        PlantList.CHP       = np.append(CHP, CHP1)
        PlantList.EMax      = np.append(EMax, EMax1)
        PlantList.EMin      = np.append(EMin, EMin1)
        PlantList.SCFixed   = np.append(SCFixed, SCFixed1)
        PlantList.SCEnergy  = np.append(SCEnergy, SCEnergy1)
        PlantList.PT        = np.append(PT, PT1)
        PlantList.RR        = np.append(RR, RR1)
        PlantList.FT        = np.append(FT, FT1)
        PlantList.EF        = np.append(EF, EF1)
        PlantList.VOC       = np.append(VOC, VOC1)
        PlantList.DtS       = np.append(DtS, DtS1)
        PlantList.AC        = np.append(AC, [0])
        PlantList.MC        = np.append(MC, [0])
        PlantList.UOutput   = np.append(UOutput, [0])
        PlantList.GT        = np.append(GT, GasIndex)
        PlantList.EGR       = np.append(EGR, EGR1)
        PlantList.AO        = np.append(AO, AO1)
        PlantList.MUSTRUN   = np.append(MUSTRUN, MUSTRUN1)

        if PriceRegions.ExportMonthly[C] > 0:
            UOutputmax += 1
            PlantList.UOutput= np.append(UOutput, [UOutputmax])        
        StackUIndex[0, PR, Uprmax[PR]+2] = Umax -1

    if NewTechnology == 6:
        storageCapacity[0,Yr:,C]            += int(round(NewBuildSpecs[15, NewTechnology] * PriceRegions.NBMultiplier[C]))
    
    if NewTechnology == 7:
        storageCapacity[1,Yr:,C]            += int(round(NewBuildSpecs[15, NewTechnology] * PriceRegions.NBMultiplier[C]))
        
    if NewTechnology == 8:
        storageCapacity[2,Yr:,C]            += int(round(NewBuildSpecs[15, NewTechnology] * PriceRegions.NBMultiplier[C]))
        
    if NewTechnology == 9:
        storageCapacity[3,Yr:,C]            += int(round(NewBuildSpecs[15, NewTechnology] * PriceRegions.NBMultiplier[C]))
        
    if NewTechnology == 12:
        storageCapacity[4,Yr:,C]            += int(round(NewBuildSpecs[15, NewTechnology] * PriceRegions.NBMultiplier[C]))
        
    if NewTechnology == 13:
        WindLocationCapacityOn[Yr:, 16]     +=  int(round(NewBuildSpecs[15, NewTechnology] * PriceRegions.NBMultiplier[C]))
    
    if NewTechnology == 14:
        storageCapacity[5,Yr:,C]            += int(round(NewBuildSpecs[15, NewTechnology] * PriceRegions.NBMultiplier[C]))

    return PlantList, Umax, UOutputmax, Uprmax, SolarCapacity, OffshoreWindCapacity, OnshoreWindCapacity,WindLocationCapacityOn, storageCapacity, StackUIndex
    
def NewBuild(NPVResults,NewBuildSpecs, ManualNewBuild, nCountries, startYear, endYear , NewBuildMethod, SpreadRevenues, PriceRegions, LOLE,lastCompleteRun, InflationYR):    
    nNewBuilds          = len(NewBuildSpecs[1])
    NPVMatrix           = np.zeros((nCountries * nNewBuilds), dtype=float)
    NPVPositiveAtStart  = np.zeros((nCountries * nNewBuilds), dtype=float)
    NPVCapacityMarket   = np.zeros((nCountries * nNewBuilds), dtype=float)
    inflation           = np.zeros((110), dtype=float)
    WACCaddOn           = 0.01 # this value is added to the WACC to make sure that if a plant is constructed it the NPV remains positve
    nYears              = endYear - startYear +1
    CapacityMarketTrigger = False
    SpreadRevenues[:,:10,:]  *=  0.9 # adjust the spread revenues of the convenitoal units to incorporate unavailability 
    
    if NewBuildMethod == 3 or NewBuildMethod == 5 or NewBuildMethod == 6 or NewBuildMethod == 7:
        CapacityMarketBool = True
    else:
        CapacityMarketBool = False
    
    for Yr in range(len(inflation)):
        inflation[Yr] = (1+InflationYR[1]) ** (Yr)
    
    for C in range(nCountries):
        for NB in range(nNewBuilds):
            if startYear >= NewBuildSpecs[8, NB]:
                if ManualNewBuild[1+ C*nNewBuilds + NB, startYear - ManualNewBuild[0,0]] < 5:
                    if LOLE[0,C] > PriceRegions.CapMarket[C] and CapacityMarketBool and NB<10:
                        NPVCapacityMarket[C*nNewBuilds + NB]  = 1000000
                        CapacityMarketTrigger                 = True
                    
                    SpreadRevenues[C,NB,nYears:]        = SpreadRevenues[C,NB,nYears -1] * inflation[1:SpreadRevenues.shape[2]+1-nYears]
                    FixedCosts                          = NewBuildSpecs[3, NB] * 1000 * InflationYR[0]
                    WACC                                = NewBuildSpecs[5, NB] *1.0 #+InflationYR[1]
                    EconomicLifetime                    = int(NewBuildSpecs[6, NB])
                    Constructiontime                    = int(NewBuildSpecs[7, NB])                        
                    
                    # Given the cashflows determine the NPV of the new project
                    Cashflow                            = np.zeros((EconomicLifetime + Constructiontime))
                    InvestmentCosts                     = int(NewBuildSpecs[2, NB]) * (1 - NewBuildSpecs[16, NB]) ** (startYear-2018) * 1000 * InflationYR[0]
                    Cashflow[:Constructiontime]         = -InvestmentCosts/Constructiontime      
                    Cashflow[Constructiontime:]         = -FixedCosts * inflation[:EconomicLifetime]
                    Cashflow[Constructiontime:]        += SpreadRevenues[C, NB,:EconomicLifetime]
                    NPVMatrix[C*nNewBuilds + NB]        = npf.npv(WACC + WACCaddOn , Cashflow[:])
                    NPVResults[1+ C*nNewBuilds + NB, startYear - ManualNewBuild[0,0]]       = npf.npv(WACC , Cashflow[:])
                    
                    # Determine if the project has a positive NPV based on the first year (otherwise we delay)
                    Cashflow[Constructiontime:]         = -FixedCosts * inflation[:EconomicLifetime]
                    Cashflow[Constructiontime:]        += SpreadRevenues[C, NB, 0] * inflation[:len(Cashflow)-Constructiontime]
                    if npf.npv(WACC + WACCaddOn , Cashflow[:]) >= 0: 
                        NPVPositiveAtStart[C*nNewBuilds + NB] = 1
      
    if np.max(NPVMatrix*NPVPositiveAtStart) > 0:
        NewBuildBool        = True          # Construct a plant based on a positive NPV
        NPVMaxIndex         = np.argmax(NPVMatrix*NPVPositiveAtStart)          
    elif np.max(NPVMatrix+NPVCapacityMarket) > 0 and CapacityMarketTrigger:
        NewBuildBool        = True          # Construct a plant based a capacity market
        NPVMaxIndex         = np.argmax(NPVMatrix+NPVCapacityMarket)
    else:
        NewBuildBool        = False          # no new plant is build and we continue to the next year
        startYear          +=1
    
    Tstart = datetime.datetime(year=(startYear), month=1, day=1)       

    if NewBuildBool:
        if lastCompleteRun:
            print('WARNING: New build loops is over but there is still a trigger')
        else:
            print('Constructed new build ' + str(NPVMaxIndex) + ' in ' + str(startYear))
            ManualNewBuild[NPVMaxIndex + 1, startYear - ManualNewBuild[0,0]] += 1
        
    return ManualNewBuild,NPVResults, Tstart

#@numba.jit(nopython=True, cache=True)
def CalculateMarginNewBuilds(StepSizeHR, StepSizeD, PriceRegions, nCountries, NewBuildSpecs, EPrices, F, CumSpreadRevenues, T, Country_LFS,Location_LFS, \
                              YearOfRun,CHPProd, PowerToGasDemand,gasPrice, carbonFloor, InflationYR, caesFuel, auctionVol, auctionResult, ASModule, Yr,carbonTax):
    
    nNewBuilds      = 6    # The number of conventional New Builds
    techIndex       = 10   # Startindex for Electrification and renewable new build optinos
    if ASModule:
        averageAuction  = np.average(auctionResult[:,0,0]) 

    for C in range(nCountries):
        revenues        = np.zeros((nNewBuilds + 4), dtype=float)
        prices          = EPrices[:, PriceRegions.Region[C]]
        
        # Revenues of conventional power plants
        revenues[:nNewBuilds]  += RevenuesConventional(nNewBuilds, StepSizeHR, StepSizeD, PriceRegions.GasHub[C] -1, NewBuildSpecs,InflationYR, gasPrice, F, C,YearOfRun, carbonFloor, prices, auctionVol, ASModule,auctionResult, Yr,carbonTax)
            
        # Battery storage revenues
        for storage in range(3):
            _, revenues[nNewBuilds+storage]     = ModStartStopHeuristic.Battery_Optimization(prices, 1,(storage+1)*2, NewBuildSpecs[1,nNewBuilds+storage], 20)
            if C == 0 and ASModule:          
                if revenues[nNewBuilds+storage] < averageAuction/2 * len(prices):
                   revenues[nNewBuilds+storage] = revenues[nNewBuilds+storage] *(2-storage)/6 + averageAuction * len(prices) * (1+storage)/6  
      
        # CAES storage revenues
        #_,_,revenues[9]      = ModStartStopHeuristic.CAES_Optimization(prices, caesFuel[C,:], 500) 
        #if C == 0 and ASModule:
        #    ASRevenues      = (np.sum(prices) - (np.sum(caesFuel[C,:])*1.12*24 + len(prices)*2.7)) * 90/160
        #    compHours       = int(round((90/160.1/1.8 * len(prices)) / (123.6/160.1)))+1
        #    permutation     = prices.argsort()
        #    prices          = prices[permutation]
        #    ASRevenues     -= (np.average(prices[:compHours])+2.3) * 90/160 * len(prices) / 1.8
        #    ASRevenues     += averageAuction * len(prices) *70/160.1
        #    if revenues[9] < ASRevenues:
        #        revenues[9] =ASRevenues
        #    permutation     = permutation.argsort()
        #    prices          = prices[permutation]
        
        CumSpreadRevenues[C,:10,YearOfRun]  += revenues
        
        # Electrificatino and renewable revenues
        PforHeatBound   = False
        if CHPProd[C] > PowerToGasDemand[0,C]: PforHeatBound   = True # Only allow for new Hybrid boilers if capacity does not exceed CHP heat demand
        CumSpreadRevenues[C,10:,YearOfRun]      += RevenuesRenewables(prices, StepSizeD, NewBuildSpecs, F,C, T, Country_LFS, Location_LFS,PforHeatBound, InflationYR, techIndex)
    print(T)
               
    return CumSpreadRevenues   

#@numba.jit(nopython=True, cache=True)
def RevenuesConventional(nNewBuilds, StepSizeHR, StepSizeD, gasIndex, NewBuildSpecs,InflationYR, gasPrice, F, C, YearOfRun, carbonFloor, prices,auctionVol,  ASModule, auctionResult, Yr,carbonTax):
    
    Max_Cap         = np.ones((nNewBuilds, StepSizeHR), dtype=np.int32)
    Max_VC          = np.zeros((nNewBuilds, StepSizeD), dtype=float)
    Min_VC          = np.zeros((nNewBuilds, StepSizeD), dtype=float)
    Min_MC          = np.zeros((nNewBuilds, StepSizeD), dtype=float)
    CapShare        = np.zeros(StepSizeHR, dtype=float)
    Markup_Factor   = np.ones((nNewBuilds, StepSizeHR), dtype=float)
    StartCost       = np.zeros((nNewBuilds, StepSizeD), dtype=float)
    MSG             = np.ones((nNewBuilds), dtype=float)
    revenues        = np.zeros(nNewBuilds, dtype=float)
    resrevenues     = np.zeros(nNewBuilds, dtype=float)
    
    for NewBuild in range(nNewBuilds):
        FuelType        = int(NewBuildSpecs[0, NewBuild]-1)
        MSG[NewBuild]   = NewBuildSpecs[13, NewBuild]
        Eff_Max         = NewBuildSpecs[1, NewBuild]
        Eff_Min         = NewBuildSpecs[14, NewBuild]
        VOC             = NewBuildSpecs[4, NewBuild] * InflationYR
        SCFixed         = NewBuildSpecs[11, NewBuild] * InflationYR
        StartEnergy     = NewBuildSpecs[12, NewBuild]
          
        for D in range(StepSizeD):
            if FuelType == 4:
                FuelCosts = gasPrice[D, gasIndex]
            else:
                FuelCosts =  F[D, C, FuelType]
                
            CarbonCosts                       = (F[D, C, 16] + carbonFloor[Yr, C]) * NewBuildSpecs[10, NewBuild]
            if C == 0:
                 CarbonCosts     = (F[D, C, 16] + carbonTax) * NewBuildSpecs[10, NewBuild]
            Max_VC[NewBuild, D]               = (FuelCosts + CarbonCosts) / Eff_Max + VOC
            Min_VC[NewBuild, D]               = (FuelCosts + CarbonCosts) / Eff_Min + VOC
            StartCost[NewBuild, D]            = SCFixed + StartEnergy * (FuelCosts + CarbonCosts)    
            Min_MC[NewBuild, D]               = (Max_VC[NewBuild, D] - (Min_VC[NewBuild, D] * MSG[NewBuild])) / (1 - MSG[NewBuild])   
            
        a,b,c,revenues[NewBuild]    = ModStartStopHeuristic.OptimalDispatch(prices, Markup_Factor, Min_MC, Min_VC, Max_VC, StartCost, MSG, 0, 0, NewBuild, StepSizeD, Max_Cap,CapShare, False)

    if C == 0 and ASModule:
        auctionShare    = 0.25 # Specifies which part of the rampinf volume is offerd for Ancillary services
        AuctionStep     = int(round(auctionVol[0,0]))
        nAuctions       = int(StepSizeD/AuctionStep) + (StepSizeD % AuctionStep > 0)
        for Auction in range(nAuctions):
            stD         = Auction * AuctionStep
            endD        = min((Auction + 1) * AuctionStep, StepSizeD)
            for NewBuild in range(nNewBuilds):
                Share           = np.ones(((endD - stD +1)*24), dtype= float) * (1-NewBuildSpecs[13, NewBuild])*auctionShare
                a,b,c, result   = ModStartStopHeuristic.OptimalDispatch(prices, Markup_Factor, Min_MC[:,stD:endD], Min_VC[:,stD:endD], Max_VC[:,stD:endD], StartCost[:,stD:endD], MSG, 0, 0, NewBuild, endD-stD, Max_Cap, Share, False)       
                resrevenues[NewBuild] += result + auctionResult[Auction,0,0] * (endD - stD) * 24 * (1-NewBuildSpecs[13, NewBuild])*auctionShare
        
        for NewBuild in range(nNewBuilds):
            if resrevenues[NewBuild] > revenues[NewBuild] : 
                revenues[NewBuild] = resrevenues[NewBuild]

    return revenues

#@numba.jit(nopython=True, cache=True)
def RevenuesRenewables(PowerPricePR, StepSizeD, NewBuildSpecs, F,C,  T, Country_LFS,Location_LFS, PforHeatBound, InflationYR, techIndex):
           
    Tend                 = T + datetime.timedelta(days=StepSizeD)
    Efficiency           = NewBuildSpecs[1, techIndex:]
    VOC                  = NewBuildSpecs[4, techIndex:] * InflationYR
    revenues             = np.zeros(5, dtype=float)
    
    for TValue in [d for d in (T + datetime.timedelta(n) for n in range(StepSizeD)) if d <= Tend]:
        D           = (TValue - T).days
        Hindex      = D * 24 -1
        FuelCosts   = F[D, C, 4] + F[D, C, 16] * 0.34
        #HoYindex cannot exceed 8760 because of LoadFactorfiles 
        if (datetime.datetime(T.year,12,31) - datetime.datetime(T.year,1,1)).days >= 365 and T > datetime.datetime(T.year,2,29):
            HoYindex2 = (TValue -datetime.datetime(T.year,1,1)).days*24 -24
        else:
            HoYindex2 = (TValue -datetime.datetime(T.year,1,1)).days*24
        for H in range(24):
            HoYindex     = HoYindex2 + H
            Hindex      += 1
            if PforHeatBound:
                if PowerPricePR[Hindex] < FuelCosts / Efficiency[0] + VOC[0]:
                    revenues[0] += FuelCosts * Efficiency[0] + VOC[0] - PowerPricePR[Hindex]
            if PowerPricePR[Hindex] < FuelCosts / Efficiency[1] + VOC[1]:
                revenues[1] += FuelCosts * Efficiency[1] + VOC[1] - PowerPricePR[Hindex]
            if PowerPricePR[Hindex] > VOC[2]:
                revenues[2] += (PowerPricePR[Hindex] - VOC[2]) * Country_LFS[2,HoYindex, C] / 100# * 0.95
            if PowerPricePR[Hindex] > VOC[3] and C == 0:
                revenues[3] += (PowerPricePR[Hindex] - VOC[3]) * Location_LFS[1,HoYindex, 16] / 100# * 0.95
            if PowerPricePR[Hindex] > VOC[4]:
                revenues[4] += (PowerPricePR[Hindex] - VOC[4]) * Country_LFS[1, HoYindex, C] / 100# * 0.95

    return revenues