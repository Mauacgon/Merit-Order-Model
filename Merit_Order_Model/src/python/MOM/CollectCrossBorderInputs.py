# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np
import datetime
from MOM.DateTimeHelper import excelEpoch
from dateutil.relativedelta import relativedelta
from datetime import date, timedelta

#===============================================================================================================================

def SetInterconnectionCapacity(NTCMatrixFilePath, NTCdelimiter, PriceRegions,CountryID):
    data                = pd.read_csv(NTCMatrixFilePath, delimiter=NTCdelimiter)
    NTCInput            = data.drop('NTC Matrix', 1).values
    NTCMatrix           = np.recarray((200,), dtype=[('PRFrom', np.int16), ('PRTo', np.int16), ('CapFrom', np.int32), ('CapTo', np.int32), ('FlowFrom', np.int32), ('FlowTo', np.int32), ('CouTo', np.int32), ('CouFrom', np.int32)])
    NTCMatrix[:]        = 0 #resetting the recarray matrix created above
    nInterconnectors    = 0
               
    for CFrom, CTo in zip(*np.nonzero(NTCInput)): #np.nonzero gives the indicies of the non-zero values, CFrom(row) and CTo(column)
        PRFrom      = PriceRegions.Region[CountryID[CFrom]] #Assigning the from countryID 
        PRTo        = PriceRegions.Region[CountryID[CTo]] #Assigning the to countryID
        #Reading the values from the NTCMatrix.csv and adding them into the NTCMatrix numpy recarray. 
        if CountryID[CFrom] >= 0 and CountryID[CTo] >= 0 and PRFrom != PRTo:
            for i in range(nInterconnectors):
                if NTCMatrix.PRFrom[i] == PRFrom and NTCMatrix.PRTo[i] == PRTo:
                   NTCMatrix.CapFrom[i] += NTCInput[CFrom, CTo]
                   break
                if NTCMatrix.PRFrom[i] == PRTo and NTCMatrix.PRTo[i] == PRFrom:
                   NTCMatrix.CapTo[i] -= NTCInput[CFrom, CTo]
                   break
            else:
                nInterconnectors                       += 1                     #first making the nInterconnector to 1 
                NTCMatrix.PRFrom[nInterconnectors-1]    = PRFrom                #offsetting by 1 because of skipping the above if statement in the first execution
                NTCMatrix.PRTo[nInterconnectors-1]      = PRTo                  #Same reason for offsetting
                NTCMatrix.CapFrom[nInterconnectors-1]   = NTCInput[CFrom, CTo]  #Same reason for offsetting
                NTCMatrix.CouFrom[nInterconnectors-1]   = CountryID[CFrom]      #Same reason for offsetting
                NTCMatrix.CouTo[nInterconnectors-1]     = CountryID[CTo]        #Same reason for offsetting

    return nInterconnectors, NTCMatrix #nInterconnectors gives the no. of interconnectors present b/w the countries listed in NTCMatrix.csv 
  
#===============================================================================================================================
def SetNTCFactors(NTCMatrix, NTCFactorFilePath, NTCForecastFilePath, PriceRegions, maxInterconnectors, Countries, TStart, TEnd, THist):
    NTCValues1  = pd.read_csv(NTCFactorFilePath, delimiter = ';', decimal=',', header = 0) #NTCValues.csv
    NTCValues   = np.array(NTCValues1, dtype=float , ndmin =2) #creating a numpy array from the above DataFrame
    
    def from_excel_ordinal(ordinal, _epoch=date(1900, 1, 1)):
        if ordinal > 59:
            ordinal -= 1  # Excel leap year bug, 1900 is not a leap year!
        return _epoch + timedelta(days=ordinal - 1)  # epoch is day 1
        
    def excel_date(date1):
        temp = datetime.datetime(1899, 12, 30)    # Note, not 31st Dec but 30th!
        delta = date1 - temp
        return float(delta.days) + (float(delta.seconds) / 86400)
    
    Tstart_excel = (TStart - excelEpoch).days   #Tstart_excel is the equivalent of the VBA Tstart variable
    THist_excel = (THist - excelEpoch).days     #excelEpcoh is no. of days from 1899-12-30 (for excel)
    TEnd_excel = (TEnd - excelEpoch).days
    
    # now a is calculated to account for the no. of days in between the above mentioned dates    
    if THist_excel > Tstart_excel:
        a = ((THist_excel-Tstart_excel)+3)* 24 + TEnd.month- THist.month +(TEnd.year - TStart.year)*12 
    else:
        a = TEnd.month-TStart.month + (TEnd.year - TStart.year)*12 +3
    #creating a numpy array for each day and no. of interconnectors    
    NTCFactor         = np.zeros((a, maxInterconnectors+1, 2),dtype=float) 
    NTCFactor[:,1:,:] = 0.85 #adding 0.85 to all
        
    RowId = -1
    T= Tstart_excel -1/24
    while T <= TEnd_excel:
        T= T + (1/24)
        RowId += 1
        if T>THist_excel:
            T1 = from_excel_ordinal(T)
            T2 = datetime.datetime(T1.year,T1.month,1)+ relativedelta(months=1)
            T = excel_date(T2)
        NTCFactor[RowId, 0, 0] = T #Adding all the dates till Tend to the NTCFactor array
    
    NTCFactor[RowId + 1, 0, 0] = TEnd_excel + 100
     
    ### Adding short-term NTC forecast
    NTCForecast1    = pd.read_csv(NTCForecastFilePath, delimiter = ';', decimal=',', header = 0) #NTCForecast.csv
    NTCForecast     = np.array(NTCForecast1, dtype=float , ndmin =2) #changing the dataframe to numpy array 
    StartRow        = int(round((Tstart_excel - NTCForecast[1,0]) * 24 + 1,0))
    EndRow          = len(NTCForecast)
    for i in range(maxInterconnectors):
        flowNameTo      = Countries[NTCMatrix.CouTo[i]] + Countries[NTCMatrix.CouFrom[i]] #Getting the ToName 
        flowNameFrom    = Countries[NTCMatrix.CouFrom[i]] + Countries[NTCMatrix.CouTo[i]] #Getting the FromName
        if flowNameTo in NTCForecast1.columns:
            ColIDImport = NTCForecast1.columns.get_loc(flowNameTo) #Getting the location(ID) of the column name
            ColIDExport = NTCForecast1.columns.get_loc(flowNameFrom) #Getting the location(ID) of the column name
            for RowId in range(len(NTCFactor)):
                if StartRow + RowId >= 0 and StartRow + RowId < EndRow and NTCFactor[RowId, 0, 0]<= THist_excel:
                    if np.isnan(NTCForecast[RowId + StartRow, ColIDImport]) == False:
                        NTCFactor[RowId, i+1, 1] = NTCForecast[RowId + StartRow, ColIDImport] #Addding the forecast value to the NTCFactor array.
                    if np.isnan(NTCForecast[RowId + StartRow, ColIDExport]) == False: 
                        NTCFactor[RowId, i+1, 0] = -NTCForecast[RowId + StartRow, ColIDExport] #Same value is added but as a negative to indicate the flow direction.
    
    StartRow = int(round((Tstart_excel - NTCValues[1,0]) * 24 + 1,0))
    EndRow = len(NTCValues)

    for i in range(maxInterconnectors):        
        x = Countries[NTCMatrix.CouFrom[i]]
        y = Countries[NTCMatrix.CouTo[i]]    
        z1 = y+x #joining the strings here in order to read the column names Eg: NO + NL = NONL 
        z2 = x+y #joining the strings here in order to read the column names  
        if z1 in NTCValues1.columns:       
            ColIDImport = NTCValues1.columns.get_loc(z1) #getting the location of the identified column names
            ColIDExport = NTCValues1.columns.get_loc(z2) #same as above line 
            
            #Adding the values to the NTCFactor array similar to how its done in above for loop. Line 114
            for RowId in range(len(NTCFactor)):
                if StartRow + RowId >= 0 and StartRow + RowId < EndRow and NTCFactor[RowId, 0, 0]<= THist_excel:
                    if np.isnan(NTCValues[RowId + StartRow, ColIDImport]) == False:
                        NTCFactor[RowId, i+1, 1] = NTCValues[RowId + StartRow, ColIDImport]
                    if np.isnan(NTCValues[RowId + StartRow, ColIDExport]) == False: 
                        NTCFactor[RowId, i+1, 0] = -NTCValues[RowId + StartRow, ColIDExport]
                        
    return(NTCFactor)
  
#===============================================================================================================================

def SetNewInterconnectors(NewInterconnectionsFilePath, NewInterconnectionsDelimiter, \
                            PriceRegions, CountryID , nInterconnectors, NTCMatrix, Tend_epoch):

    data                            = pd.read_csv(NewInterconnectionsFilePath, delimiter=NewInterconnectionsDelimiter)
    NewInt                          = data.iloc[:,0:5].values #numpy arary of the first 5 columns
    NewBuildInterconnectors         = np.zeros((len(NewInt[:,0])+1, 7))  #To include 6 values. Capacity value, PRFrom, PRTo, cap_PRFrom, cap_PRTo, from countryID, to countryID.
    NewBuildInterconnectors[:,1:3]  = -1 #Column 1 and 2 are -1 to offset and match the country_IDs   
    MaxInterconnectors              = nInterconnectors #already accounts for the nInterconnectors. 

    for RowId in range(NewInt.shape[0]): #for RowId in range(no.of rows in first column) 

        if NewInt[RowId, 0] > 0 and NewInt[RowId, 0] < Tend_epoch: #if the date is greater than zero but lesser than Tend
            CFrom   = int(NewInt[RowId, 1])-1
            CTo     = int(NewInt[RowId, 2])-1
            PRFrom  = PriceRegions.Region[CountryID[CFrom]]
            PRTo    = PriceRegions.Region[CountryID[CTo]]
            if CountryID[CFrom] >= 0 and CountryID[CTo] >= 0 and PRFrom != PRTo:
                NewBuildInterconnectors[RowId, 0] = NewInt[RowId, 0] #adding in the new capacity
                NewBuildInterconnectors[RowId, 1] = PRFrom  #adding in the Price region from 
                NewBuildInterconnectors[RowId, 2] = PRTo    #adding in the to Price region
                NewBuildInterconnectors[RowId, 3] = NewInt[RowId, 3] #adding in the Capacity of PRfrom  
                NewBuildInterconnectors[RowId, 4] = NewInt[RowId, 4] #adding in the capacity of PRto
                NewBuildInterconnectors[RowId, 5] = CountryID[CFrom] # adding the country ID of from country 
                NewBuildInterconnectors[RowId, 6] = CountryID[CTo]   #adding the country ID of to country 
                
                for i in range(MaxInterconnectors): #checking if PRFrom and PRTo is not the same exsisting ones, if so it breaks out. 
                    if NTCMatrix.PRFrom[i] == PRFrom and NTCMatrix.PRTo[i] == PRTo:
                        break
                    if NTCMatrix.PRFrom[i] == PRTo and NTCMatrix.PRTo[i] == PRFrom:
                        break
                else:
                    MaxInterconnectors += 1 #if it is indeed a new interconnector, then MaxInterconnector value is added by 1

    NewBuildInterconnectors[len(NewInt[:,0]), 0] = 99999 #figure out why this is done
    
    #rearranging the NewBuildInterconnectors, thus the values in the top gets to the bottom..
    NewBuildInterconnectors = NewBuildInterconnectors[np.argsort(NewBuildInterconnectors[:,0])] 

    nInterconnectorsTemp = nInterconnectors
    for i in range(len(NewBuildInterconnectors)-1):
        if NewBuildInterconnectors[i, 0] > 0:
            PRFrom = int(NewBuildInterconnectors[i, 1])
            PRTo = int(NewBuildInterconnectors[i, 2])
            for itemp in range (nInterconnectors):
                if NTCMatrix.PRFrom[itemp] == PRFrom and NTCMatrix.PRTo[itemp] == PRTo:
                    if itemp > nInterconnectorsTemp:
                        MaxInterconnectors -= 1
                    break
                if NTCMatrix.PRFrom[itemp] == PRTo and NTCMatrix.PRTo[itemp] == PRFrom:
                    if itemp > nInterconnectorsTemp:
                        MaxInterconnectors -= 1
                    break
            else:
                nInterconnectors += 1
                NTCMatrix.PRFrom[nInterconnectors-1] = PRFrom
                NTCMatrix.PRTo[nInterconnectors-1] = PRTo
                NTCMatrix.CouFrom[nInterconnectors-1] =int(NewBuildInterconnectors[i, 5])
                NTCMatrix.CouTo[nInterconnectors-1] = int(NewBuildInterconnectors[i, 6])

    return NTCMatrix, NewBuildInterconnectors, MaxInterconnectors
    #NTCMatrix with updated PRFrom, PRTo, CFrom, CTo, etc...
    #NewBuildInterconnectors having information regarding the PRs and its related capacities for the NewBuild interconnectors
    #MaxInterconnectors = nInterconnectors + new builds Eg: 22 + 2 = 24 

#===============================================================================================================================

def CollectFBMatrixInput(LastPTDFFilePath):
    InputFile = pd.read_csv(LastPTDFFilePath,  delimiter = ',', decimal=',', header=-1)
#   unable to convert to np.array because the date formatting is currently inconsistend

    FBMatrixInput = np.zeros((len(InputFile), 5))
#    enddate = datetime.datetime.strptime(InputFile.ix[len(InputFile)-1, 0], "%m/%d/%Y %H:%M")
#    startdate = datetime.datetime.strptime(InputFile.ix[0, 0], "%m/%d/%Y")
    FBDateIndex = np.zeros((len(InputFile)),dtype=np.int32)
    
    FBInputStartDate = datetime.datetime.strptime(InputFile.ix[0,0],'%m/%d/%Y')
    FBInputStartDate_excel = (FBInputStartDate - datetime.datetime(1899, 12, 30)).days
    
    TValue = 0
    i = 0 
    for Rownr in range(len(InputFile)):
        if TValue != InputFile.ix[Rownr, 0]:
            TValue = InputFile.ix[Rownr, 0]
            FBDateIndex[i] = Rownr
            i = i + 1   
    for ColNr in range(5):
        FBMatrixInput[:, ColNr] = InputFile.ix[:, ColNr + 1]
    FBDateIndex = FBDateIndex[:i]
    
    ##Add another week of info just because we can:
    startIndexToCopyLastDay = FBDateIndex[-24]
    addDays = 8
    
    nRowsPerHour = np.diff(FBDateIndex)
    nRowsPerHour = np.append([len(FBMatrixInput) - FBDateIndex[-1]],nRowsPerHour[-23:])
    FBMatrixInputUpd = FBMatrixInput
    for d in range(addDays):
        FBMatrixInputUpd = np.append(FBMatrixInputUpd,FBMatrixInput[startIndexToCopyLastDay:], axis=0)
        FBDateIndex = np.append(FBDateIndex, FBDateIndex[-1] + np.cumsum(nRowsPerHour), axis=0)
    FBMatrixInput = FBMatrixInputUpd

    FBDateIndex = np.append(FBInputStartDate_excel, FBDateIndex)
    return FBDateIndex, FBMatrixInput
