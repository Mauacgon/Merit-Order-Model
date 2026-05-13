# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np
import numba
import datetime

# Column numbers for PlantList table
PL_CMin     = 5
PL_SCFixed  = 9
PL_EMax     = 7
PL_SCEnergy = 10
PL_EMin     = 8
PL_VOC      = 16
PL_CO       = 1
PL_FT       = 15
PL_PT       = 14
PL_CHP      = 6
PL_EF       = 18
PL_CD       = 2
PL_DD       = 3
PL_DtS      = 17
PL_AC       = 23
#PL_MC       = 20
PL_EGR       = 19 #Column location for Export Generation boolean
PL_AO       = 20 #Column location for afrr capacity offered
PL_CMax     = 4
PL_UOutput  = 31
PL_GT       = 12
PL_ID       = 0
PL_RR       = 13
PL_MUSTRUN  = 21 # must run boolean (0 or 2, similar to CHP) column number (added Aug 2024)

def PlantAggregation(UUmax, UOutputmax, PlantList, PriceRegions, AggregationSettingsFilePath, StepSizeHR, nCountries, Umax, Tstart):

    StackUIndex = np.zeros((StepSizeHR, nCountries, 701), dtype=np.int16)
    TempPlantList = np.zeros((len(PlantList), len(PlantList[0])))
    Uprmax = np.zeros((len(PriceRegions)), dtype=int)
    Uprmax -= 1
    UnitID = np.zeros((Umax+1, 2), dtype=int)
    TempUmax = Umax+1
    Umax = -1
    UOutputmax = 0

    AggregationAssumptions = pd.read_csv( AggregationSettingsFilePath, delimiter = ';', decimal=',')
    AggregationAssumptions = AggregationAssumptions.drop('FuelType',1)
    AggregationAssumptions = np.array(AggregationAssumptions, dtype=float , ndmin =2 )

    for U in range(TempUmax):
        if UnitID[U, 0] == 0:
            C = int(PlantList[U, PL_CO])
            PR = PriceRegions.Region[C-1]
            Umax += 1
            Uprmax[PR] +=1
            if PriceRegions.Aggregation[C-1] > 1:
                FuelType= int(PlantList[U, PL_FT])
                AggEffFactor = AggregationAssumptions[FuelType-1, (PriceRegions.Aggregation[C-1] - 2) * 2 ]* 100
                AggAgeFactor = AggregationAssumptions[FuelType-1, 1 + (PriceRegions.Aggregation[C-1] - 2) * 2]
                Efficiency = PlantList[U, PL_EMax] / AggEffFactor
                x = int(PlantList[U, PL_CD])
                Age = (datetime.date.fromordinal(Tstart).year - datetime.date.fromordinal(x).year) / AggAgeFactor
                CHP = PlantList[U, PL_CHP]
                Capacity = 0
                for Utemp in range(U, TempUmax):
                    if UnitID[Utemp, 0] == 0:
                        if C == PlantList[Utemp, PL_CO]:
                            if FuelType == PlantList[Utemp, PL_FT]:
                                if round(Efficiency) == round(PlantList[Utemp, PL_EMax] / AggEffFactor):
                                    if round(Age) == round((datetime.date.fromordinal(Tstart).year - datetime.date.fromordinal(int(PlantList[Utemp, PL_CD])).year) / AggAgeFactor):
                                        if CHP == PlantList[Utemp, PL_CHP]:
                                            if Capacity < 500:
                                                UnitID[Utemp, 1] = Umax
                                                UnitID[Utemp, 0] = PlantList[Utemp, 0]
                                                Capacity = PlantList[Utemp, PL_CMax]
                                                for ColId in range(1,PL_EF):
                                                    if ColId == PL_CMax:
                                                        TempPlantList[Umax, ColId] += Capacity
                                                    elif ColId == PL_CMin:
                                                        TempPlantList[Umax, ColId] += PlantList[Utemp, ColId]
                                                    else:
                                                        TempPlantList[Umax, ColId] += PlantList[Utemp, ColId] * (Capacity / 1000)
                Capacity = TempPlantList[Umax, PL_CMax]
                CapacityMin = TempPlantList[Umax, PL_CMin]
                TempPlantList[Umax,1:PL_EF] = TempPlantList[Umax,1:PL_EF] / (Capacity / 1000)
                TempPlantList[Umax, 0] = PlantList[U, 0]
                TempPlantList[Umax, PL_CMax] = Capacity
                TempPlantList[Umax, PL_CMin] = CapacityMin
                TempPlantList[Umax, PL_CHP] = CHP
                TempPlantList[Umax, PL_EF] = PlantList[U, PL_EF]
            elif PriceRegions.Aggregation[C-1] <= 1 :
                TempPlantList[Umax,:PL_EF+1]= PlantList[U,:PL_EF+1]
                UnitID[U, 1] = Umax
                UnitID[U, 0] = PlantList[U, 0]
            StackUIndex[0, PR, Uprmax[PR]+3] = Umax
            if PriceRegions.ExportMonthly[C-1] >= 0:
                UOutputmax += 1
                TempPlantList[Umax, PL_UOutput] = UOutputmax
    PlantList = TempPlantList
    return UOutputmax,PlantList, StackUIndex, UnitID, Uprmax, Umax


def CreatePlantlist(PlantListFilePath, Countries, Tstart, StepSizeHR, nCountries, PriceRegions, AggregationSettingsFilePath):
    RawInputData    = pd.read_csv(PlantListFilePath, delimiter = ';', decimal=',') #reading the values from plantlist.csv   
    StackUIndex     = np.zeros((StepSizeHR,nCountries,701), dtype=np.int16) #np.zeros(192,13,701) Why 701? 701 just to accomodate all the possible plants 
    ActiveCountries = np.flatnonzero(Countries.REGION) + 1 #all the countries.regions having a non zero value is counted. +1 for considering python syntax 
    PlantList       = np.zeros((RawInputData.shape[0], 32), dtype=float) #Why 32? Just some number to accomodate all the columns of the plantlist 
    Uprmax          = np.zeros(len(PriceRegions), dtype=int) #numpy array for specified no. of price regions
    Uprmax         -= 1     #changing the above created numpy zero arrays to -1 arrays
    Umax            = -1    
    UOutputmax      =  0

    #Updating RawInputData dataframe...
    #Taking the dataframe only for plants having decommissioning date greater than Tstart are started
    RawInputData   = RawInputData[RawInputData.DECOMMISSIONING_DATE > Tstart]
    RawInputData   = RawInputData[RawInputData.FUEL_TYPE != 17] # having a dataframe without a the hydro plants alone
    RawInputData   = RawInputData[RawInputData.CAPACITY_MAX != 0] # Remove all plants with capacity of Zero (Mothballed plants)

    for RowId in range(len(RawInputData)): #looping through each row of the dataframe
        C = 0
        for Cindex in range(len(PriceRegions)) : #looping through the priceregions 
            #checking if country id in df is present in ActiveCountries array. .iat is similar to .iloc
            #If present, C is updated. C is C_index + 1 
            if RawInputData.iat[RowId, 1] == ActiveCountries[Cindex]:
                C = Cindex + 1
                break
        
        if C > 0: #If C is updated in the above loop 
            Pr          = PriceRegions.Region[C-1] 
            Umax       += 1 #Umax is added with 1  
            Uprmax[Pr] += 1 #to have a count of plants in the Pr.  #Uprmax a np.zeros arrays is updated with one at the position of the respective PR. 
            
            #Updating the plantlist np array with all the details present in RawDataInput for the country/region 
            #that satisfies all the above mentined IF statements/check.                        
            PlantList[Umax, :len(RawInputData.columns)] = RawInputData.iloc[RowId , :] 
            
            #Updating the second column of the numpy array with the value of C (which is the countryID)
            PlantList[Umax, 1] = C
            StackUIndex[:, Pr, Uprmax[Pr]+3] += Umax #adding the Umax value to the StackUIindex array
            if PriceRegions.ExportMonthly[C-1] >= 0: #checking if the country exports. If yes, plantlist is updated with UOutputmax.
                UOutputmax += 1
                PlantList[Umax, PL_UOutput] = UOutputmax
    UnitID = np.zeros((Umax, 2), dtype=int)
    UnitID[:, 0] = PlantList[:Umax, 0]
    UnitID[:, 1] = np.arange(Umax)

    for C in range(nCountries): #This loop is not activated cause aggregation is always 1 in all countries
        if PriceRegions.Aggregation[C-1] > 1:
                UOutputmax, PlantList, StackUIndex, UnitID, Uprmax, Umax = \
                        PlantAggregation(Umax, UOutputmax, PlantList, PriceRegions, AggregationSettingsFilePath, StepSizeHR, nCountries, Umax, Tstart)
                break
    Umax += 1
    Uprmax += 1
    # Convert PlantList to recarray of correct size and datatypes
    PlantList_ = np.recarray((Umax,),
                            dtype=[('SCFixed', float), ('EMax', float), ('SCEnergy', float), ('EMin', float), ('VOC', float),
                                   ('CO', int), ('FT', int), ('PT', int), ('CHP', int), ('EF', float), ('CD', int), ('DD', int), ('DtS', int),
                                   ('AC', float), ('MC', float), ('CMin', int), ('CMax', int), ('UOutput', int), ('GT', int), ('ID', int), ('RR', int),
                                   ('EGR', int), ('AO',float), ('MUSTRUN', int)])
    PlantList_.SCFixed[:]   = PlantList[:Umax,PL_SCFixed]
    PlantList_.EMax[:]      = PlantList[:Umax,PL_EMax]
    PlantList_.SCEnergy[:]  = PlantList[:Umax,PL_SCEnergy]
    PlantList_.EMin[:]      = PlantList[:Umax,PL_EMin]
    PlantList_.VOC[:]       = PlantList[:Umax,PL_VOC]
    PlantList_.CO[:]        = np.around(PlantList[:Umax,PL_CO])
    PlantList_.FT[:]        = np.around(PlantList[:Umax,PL_FT])
    PlantList_.PT[:]        = np.around(PlantList[:Umax,PL_PT])
    PlantList_.CHP[:]       = np.around(PlantList[:Umax,PL_CHP])
    PlantList_.MUSTRUN[:]   = np.around(PlantList[:Umax,PL_MUSTRUN])
    PlantList_.EF[:]        = PlantList[:Umax,PL_EF]
    PlantList_.CD[:]        = PlantList[:Umax,PL_CD]
    PlantList_.DD[:]        = PlantList[:Umax,PL_DD]
    PlantList_.DtS[:]       = np.around(PlantList[:Umax,PL_DtS])
    PlantList_.AC[:]        = PlantList[:Umax,PL_AC]
    #PlantList_.MC[:]        = PlantList[:Umax,PL_MC]
    PlantList_.MC[:]        = 0
    PlantList_.CMin[:]      = PlantList[:Umax,PL_CMin]
    PlantList_.CMax[:]      = PlantList[:Umax,PL_CMax]
    PlantList_.UOutput[:]   = np.around(PlantList[:Umax,PL_UOutput])
    PlantList_.GT[:]        = np.around(PlantList[:Umax,PL_GT])
    PlantList_.ID[:]        = np.around(PlantList[:Umax,PL_ID])
    PlantList_.RR[:]        = np.around(PlantList[:Umax,PL_RR])

#    ResPlants               = PlantList_.UOutput[PlantList_.FT == 18]
    ResPlants              = np.arange(Umax)+1
    ResPlants              = ResPlants[PlantList_.FT == 18]

    if 'EXPORT_GENERATION' in RawInputData.columns and 'AFRR_OFFERED' in RawInputData.columns:
         PlantList_.EGR[:]        = PlantList[:Umax,PL_EGR]
         PlantList_.AO[:]        = PlantList[:Umax,PL_AO]
    else:
         PlantList_.EGR[:]        = 0
         PlantList_.AO[:]        = 0

    return UOutputmax, PlantList_, StackUIndex, ResPlants, Uprmax, Umax

@numba.jit(nopython=True, cache=True)
def SetOutageList(inputFile, PlantListID, PlantListCap):
    OutageList      = np.zeros((len(inputFile)*2, 3), dtype=float)
    
    rowNr = 0
    for i in range(len(inputFile)):
        PlantID = int(round(inputFile[i,0])) #getting the plantID
        #cross-checking if the same plantid is present in the remit list.        
        for Uindex in range(len(PlantListID)): 
            if PlantID == PlantListID[Uindex]: break #if yes, break out of this loop and proceed.
        
        if Uindex < len(PlantListID)-1: #if the plantID matches, the outagelist is created. 
            OutageList[rowNr:rowNr+2,0]= Uindex
            OutageList[rowNr,1]        = inputFile[i,1]
            OutageList[rowNr,2]        = inputFile[i,3]
            OutageList[rowNr+1,1]      = inputFile[i,2]-0.01
            OutageList[rowNr+1,2]      = PlantListCap[Uindex]
            rowNr                       += 2

    OutageList      = OutageList[:rowNr]
    permutation     = OutageList[:,1].argsort()
    OutageList      = OutageList[permutation]

    return OutageList
    
def CreateManualNewBuild(manualBuildFilePath,PriceRegions, nCountries, NewBuildMethod):
    nNB                 = 15        # this is the number of new build types in the model
    ManualNewBuildTemp  = np.array(pd.read_csv(manualBuildFilePath, delimiter = ';', decimal=',',header=None),np.int32 ,ndmin =2)
    ManualNewBuild      = np.zeros((nCountries *nNB + 1,ManualNewBuildTemp.shape[1]),dtype=np.int32)  
    ManualNewBuild[0,:] = ManualNewBuildTemp[0,:]
    
    if NewBuildMethod == 1 or NewBuildMethod == 4 or NewBuildMethod == 5 or NewBuildMethod == 7:
        for C in range(nCountries):
            startRow = PriceRegions.Country[C] * nNB + 1
            ManualNewBuild[C * nNB + 1:(C+1) * nNB + 1,:] = ManualNewBuildTemp[startRow:startRow+nNB,:]           
    
    return(ManualNewBuild)

def inputNuclearPricing(NuclearPricingFilePath, countries, nCountries):
    inputFile       = pd.read_csv(NuclearPricingFilePath, delimiter = ';', decimal=',') #NuclearPricing.csv
    NuclearPricing  = np.array(inputFile.loc[:][countries],float, ndmin = 2)
    return NuclearPricing