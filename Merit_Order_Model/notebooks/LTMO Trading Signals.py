# Databricks notebook source
# MAGIC %pip install /dbfs/FileStore/libs/{Build.Repository.Name}/{Build.SourceBranchName}/merit_order_model-1.0-py3-none-any.whl

# COMMAND ----------

# ## Importing the required Python libraries, shared Paths and global variables

#importing the required libraries
import os
import numpy as np
import pandas as pd
from datetime import datetime, timedelta, date
#pip install python-dateutil
from dateutil.relativedelta import *
import numpy as np
from glob import glob
# Import the Time Series library
import statsmodels.tsa.stattools as ts

#Importing the other functions..
from MOM_BI import MOM_Forecast_Evaluations
from MOM_BI import MOM_Fundamentals
from MOM_BI import MOM_vs_ENTSOE


inputsFrom = 'CLOUD' #Collect inputs from (1)'LOCAL' (2)'NETWORK' (3)'CLOUD'
if inputsFrom == "CLOUD":     #Select input output direcotry (IODir), Cloud or On-premise
    #::Get parameters from DataFactory::
    #cloudlocation--input folder structure in cloud
    dbutils.widgets.text("cloudLocation", "") #dummy
    cloudLocation   = dbutils.widgets.get("cloudLocation") #get param from datafactory
    if cloudLocation == "": cloudLocation = r'/dbfs/mnt/silver/MOM/Prod_Base Case'
    print(f'Param cloudLocation set to: {cloudLocation}')

    # Get the location of the MOM input files yyyy/mm/dd/rundatetime
    dbutils.widgets.text("shortFolderString", "") #Algin with datafactory
    fileDir         = dbutils.widgets.get("shortFolderString") #get param from datafactory
    if fileDir == "": fileDir       = r'2022/06/17/20220620151049' 
    print(f'Param fileDir/shortFolderString set to: {fileDir}')
    rundatetime = fileDir.split('/')[-1][:-2] #cutoff the seconds to match current filestructure

    #Get the scenario Name... 
    dbutils.widgets.text("scenarioName", "") #Algin with datafactory
    scenarioName    = dbutils.widgets.get("scenarioName") #get param from datafactory
    if scenarioName == "": scenarioName       = 'Base Case' 
    print(f'scenarioName is: {scenarioName}')

    #Get the number of Sims... 
    dbutils.widgets.text("Itemcount", "") #Algin with datafactory
    Itemcount    = dbutils.widgets.get("Itemcount") #get param from datafactory
    if Itemcount == "": Itemcount       = "500" 
    print(f'No. of Sims: {Itemcount}')
    col_ref = "Sim_" + str(Itemcount)

else: 
    cloudLocation           = r'C:\Merit Order Operational - Python\Python'
    fileDir                 = r'\Model Inputs'

#Fixing the summary outputs location...
MOSummaryPath           = os.path.join(cloudLocation,fileDir,'Model Outputs', scenarioName,'Summary Outputs')

#Assigning the dgcurves location...
dgCurvesFileName        = os.path.join(cloudLocation,fileDir,'Model Inputs/Scenario Settings/Daily', scenarioName.upper(),'CollectDGCurves.xlsb')

#Assigning the output location... 
TradingSignalPath       = os.path.join(cloudLocation,'Trading Signals')
BI_daily_path           = os.path.join(cloudLocation,fileDir,'Model Outputs', scenarioName, 'BI Outputs')

#Path to shared Drive
CurrentSimFileName = TradingSignalPath + "/" + "LTMOContractsCurrentSim.csv"
CurrentSimFileName_BI_Daily = BI_daily_path + "/" + "LTMOContractsCurrentSim.csv"

correlationFileName = TradingSignalPath+ "/" + "MOContractCorrelations.csv"
correlationFileName_BI_Daily = BI_daily_path + "/" + "MOContractCorrelations.csv"

summaryFileName = TradingSignalPath+ "/" + "LTMOContractsSummary.csv"
summaryFileName_BI_Daily = BI_daily_path+ "/" + "LTMOContractsSummary.csv"

timeNow = datetime.now().strftime("%Y%m%d%H%M")
#backupFolder = r'I:\BU Portfolio Analytics\Market Analysis\Power\Models & Tools\Merit Order\Trading Signals\Backup Files'
#LTMOSummaryBackupFile = os.path.join(backupFolder, 'LTMOContractSummary_'+timeNow+'.csv')

#Number of days to run the report, startDay = 0 to daysBack =1 means, run only for today
startDay=0
daysBack=1

## Defining the functions
### 1. Functions for setting up the contracts' tenure

#This function calls setContractTenure() method and creates a dataFrame which holds start and end dates for all the standard
#contracts for given number of days in history
def generateStdContractDates():
    summaryContractDates = pd.DataFrame()
    #Setting up tenures for last 1 years
    for daysBack in range(-365, 1):
        runDate = datetime.date(datetime.now()) + timedelta(days=daysBack)
        contractDateDF = pd.DataFrame(columns=['reportDate'])
        contractDateDF.set_index('reportDate', inplace=True)
        contractReportDate = setContractTenure(contractDateDF, runDate)
        summaryContractDates = summaryContractDates.append(contractReportDate)
    return summaryContractDates


###############################################################################################################################
# For a given runDate, this function creates the absolute start and end dates for monthly, Quarterly and annual contract. 
#All the start/end and run dates are stored in contractDateDF

def setContractTenure(contractDateDF, runDate):
    #print('Run date is', runDate)
    quarter = relativedelta(months=3)  
    current_quarter = pd.Timestamp(datetime.date(datetime.now())).quarter
    
    #Creating start and end dates for monthly contracts
    contractDateDF.loc[runDate,'M01_start_date'] = runDate.replace(day=1)+relativedelta(months=+1) 
    contractDateDF.loc[runDate,'M01_end_date'] =  contractDateDF.loc[runDate,'M01_start_date']+relativedelta(day=31)

    contractDateDF.loc[runDate,'M02_start_date'] = contractDateDF.loc[runDate,'M01_end_date'] + timedelta(days=1) 
    contractDateDF.loc[runDate,'M02_end_date'] =  contractDateDF.loc[runDate,'M02_start_date']+relativedelta(day=31)

    contractDateDF.loc[runDate,'M03_start_date'] = contractDateDF.loc[runDate,'M02_end_date'] + timedelta(days=1) 
    contractDateDF.loc[runDate,'M03_end_date'] =  contractDateDF.loc[runDate,'M03_start_date']+relativedelta(day=31)

    contractDateDF.loc[runDate,'M04_start_date'] = contractDateDF.loc[runDate,'M03_end_date'] + timedelta(days=1) 
    contractDateDF.loc[runDate,'M04_end_date'] =  contractDateDF.loc[runDate,'M04_start_date']+relativedelta(day=31)

    contractDateDF.loc[runDate,'M05_start_date'] = contractDateDF.loc[runDate,'M04_end_date'] + timedelta(days=1) 
    contractDateDF.loc[runDate,'M05_end_date'] =  contractDateDF.loc[runDate,'M05_start_date']+relativedelta(day=31)

    contractDateDF.loc[runDate,'M06_start_date'] = contractDateDF.loc[runDate,'M05_end_date'] + timedelta(days=1) 
    contractDateDF.loc[runDate,'M06_end_date'] =  contractDateDF.loc[runDate,'M06_start_date']+relativedelta(day=31)
    
    #Creating start and end dates for quartely contracts
    Qtr_start = pd.to_datetime(runDate - pd.tseries.offsets.QuarterBegin(startingMonth=1)).date()
    contractDateDF.loc[runDate,'Q01_start_date'] = Qtr_start + relativedelta(months=3) 
    contractDateDF.loc[runDate,'Q01_end_date'] = contractDateDF.loc[runDate,'Q01_start_date'] + quarter +  timedelta(days=-1)

    contractDateDF.loc[runDate,'Q02_start_date'] = contractDateDF.loc[runDate,'Q01_start_date'] + quarter
    contractDateDF.loc[runDate,'Q02_end_date'] = contractDateDF.loc[runDate,'Q02_start_date'] + quarter +  timedelta(days=-1)

    contractDateDF.loc[runDate,'Q03_start_date'] = contractDateDF.loc[runDate,'Q02_start_date'] + quarter
    contractDateDF.loc[runDate,'Q03_end_date'] = contractDateDF.loc[runDate,'Q03_start_date'] + quarter +  timedelta(days=-1)

    contractDateDF.loc[runDate,'Q04_start_date'] = contractDateDF.loc[runDate,'Q03_start_date'] + quarter
    contractDateDF.loc[runDate,'Q04_end_date'] = contractDateDF.loc[runDate,'Q04_start_date'] + quarter +  timedelta(days=-1)

    contractDateDF.loc[runDate,'Q05_start_date'] = contractDateDF.loc[runDate,'Q04_start_date'] + quarter
    contractDateDF.loc[runDate,'Q05_end_date'] = contractDateDF.loc[runDate,'Q05_start_date'] + quarter +  timedelta(days=-1)

    contractDateDF.loc[runDate,'Q06_start_date'] = contractDateDF.loc[runDate,'Q05_start_date'] + quarter
    contractDateDF.loc[runDate,'Q06_end_date'] = contractDateDF.loc[runDate,'Q06_start_date'] + quarter +  timedelta(days=-1)

    #Creating start and end dates for yearly contracts
    contractDateDF.loc[runDate,'Y01_start_date'] = datetime.date(datetime(runDate.year +1,1,1))
    contractDateDF.loc[runDate,'Y01_end_date'] = contractDateDF.loc[runDate,'Y01_start_date'] + relativedelta(months=12) + timedelta(days=-1)

    contractDateDF.loc[runDate,'Y02_start_date'] = contractDateDF.loc[runDate,'Y01_start_date'] + relativedelta(months=12)
    contractDateDF.loc[runDate,'Y02_end_date'] = contractDateDF.loc[runDate,'Y02_start_date'] + relativedelta(months=12) + timedelta(days=-1)

    contractDateDF.loc[runDate,'Y03_start_date'] = contractDateDF.loc[runDate,'Y02_start_date'] + relativedelta(months=12)
    contractDateDF.loc[runDate,'Y03_end_date'] = contractDateDF.loc[runDate,'Y03_start_date'] + relativedelta(months=12) + timedelta(days=-1)

    contractDateDF.loc[runDate,'Y04_start_date'] = contractDateDF.loc[runDate,'Y03_start_date'] + relativedelta(months=12)
    contractDateDF.loc[runDate,'Y04_end_date'] = contractDateDF.loc[runDate,'Y04_start_date'] + relativedelta(months=12) + timedelta(days=-1)

    contractDateDF.loc[runDate,'Y05_start_date'] = contractDateDF.loc[runDate,'Y04_start_date'] + relativedelta(months=12)
    contractDateDF.loc[runDate,'Y05_end_date'] = contractDateDF.loc[runDate,'Y05_start_date'] + relativedelta(months=12) + timedelta(days=-1)
    
    return contractDateDF
 


# ## 2. Functions for generating contract simulation summaries for Power, Gas, Carbon and Coal respectively
###############################################################################################################################
# This function creates the contract simulation summary for standard power contract, the code current works only for NL Power 
def generatePowerSimSummary(hourlySimDataInput, contractDateDF, reportDate, market):
    
    hourlySimData = hourlySimDataInput.copy()
    hourlySimData['Date'] =  hourlySimData['VALUEDATETIME'].dt.date
    hourlySimData['Month'] = hourlySimData['VALUEDATETIME'].dt.month
    hourlySimData['Quarter'] = hourlySimData['VALUEDATETIME'].dt.quarter
    hourlySimData['Year'] = hourlySimData['VALUEDATETIME'].dt.year
    hourlySimData['HourBeg'] = hourlySimData['VALUEDATETIME'].dt.hour

    dailyAgg = hourlySimData.groupby(['Year','Quarter','Month','Date']).mean().drop(columns = ['HourBeg']).reset_index()
    
    #This dataframe has Peakload hourly data
    hourlySimPeak = hourlySimData.copy()
    hourlySimPeak = hourlySimPeak[(hourlySimPeak['HourBeg']>=8) & (hourlySimPeak['HourBeg']<=19)]
    hourlySimPeak['DayNumber'] = hourlySimPeak['VALUEDATETIME'].dt.weekday
    #DayNumber 0 to 6, Monday is 0 to Sunday is 
    hourlySimPeak = hourlySimPeak[hourlySimPeak['DayNumber']<=4]    
    dailyAggPeak = hourlySimPeak.groupby(['Year','Quarter','Month','Date']).mean().drop(columns = ['HourBeg','DayNumber']).reset_index()

    monthlyAgg = hourlySimData.groupby(['Year','Quarter','Month']).mean().reset_index()
    qarterlyAgg = hourlySimData.groupby(['Year','Quarter']).mean().drop(columns=['Month']).reset_index()
    yearlyAgg = hourlySimData.groupby(['Year']).mean().drop(columns=['Month','Quarter']).reset_index()

    #This DataFrame holds all contracts for a given report Date
    PowerContractDF= pd.DataFrame()

    #Creating monthly contracts and add them into MasterContractDF
    PowerContractDF = PowerContractDF.append(createMonthlyContract(dailyAgg, market+' Baseload', reportDate, contractDateDF))
    PowerContractDF = PowerContractDF.append(createMonthlyContract(dailyAggPeak, market+' Peakload', reportDate, contractDateDF))


    #Creating Quartely contracts and add them into MasterContractDF
    PowerContractDF = PowerContractDF.append(createQartelyContract(dailyAgg, market+' Baseload', reportDate, contractDateDF))
    PowerContractDF = PowerContractDF.append(createQartelyContract(dailyAggPeak, market+' Peakload', reportDate, contractDateDF))


    #Creating annual contracts and add them into MasterContractDF
    PowerContractDF = PowerContractDF.append(createYearlyContract(dailyAgg, market+' Baseload', reportDate, contractDateDF))
    PowerContractDF = PowerContractDF.append(createYearlyContract(dailyAggPeak, market+' Peakload', reportDate, contractDateDF))

    return PowerContractDF

###############################################################################################################################
# This function creates the contract simulation summary for standard Gas contract 
def generateGasSimSummary(dailySimData, contractDateDF, reportDate):
            
    #Get all the columns and create a list for all the Gas cols, then create a DF for only Gas cols.
    gasCols=[]
    for col_name in dailySimData.columns:
        if ('GAS_Sim_' in col_name) or ('VALUEDATETIME' in col_name) :
            gasCols.append(col_name)

    gasDailySimData = dailySimData[gasCols].copy()
    gasDailySimData['Date'] =  gasDailySimData['VALUEDATETIME'].dt.date
    gasDailySimData['Month'] = gasDailySimData['VALUEDATETIME'].dt.month
    gasDailySimData['Quarter'] = gasDailySimData['VALUEDATETIME'].dt.quarter
    gasDailySimData['Year'] = gasDailySimData['VALUEDATETIME'].dt.year
    gasDailySimData = gasDailySimData.drop(columns=['VALUEDATETIME'])

    GasContractDF = pd.DataFrame()
    GasContractDF = GasContractDF.append(createMonthlyContract(gasDailySimData, 'Gas', reportDate, contractDateDF))
    GasContractDF = GasContractDF.append(createQartelyContract(gasDailySimData, 'Gas', reportDate, contractDateDF))
    GasContractDF = GasContractDF.append(createYearlyContract(gasDailySimData, 'Gas', reportDate, contractDateDF))

    return GasContractDF

################################################################################################################################
# This function creates the contract simulation summary for standard Carbon contract 
def generateCarbonSimSummary(dailySimData, contractDateDF, reportDate):
    #Get all the columns and create a list for all the Carbon cols, then create a DF for only Carbon cols.
    carbonCols=[]
    for col_name in dailySimData.columns:
        if ('CARBON_Sim_' in col_name) or ('VALUEDATETIME' in col_name) :
            carbonCols.append(col_name)

    carbonDailySimData = dailySimData[carbonCols].copy()
    carbonDailySimData['Date'] =  carbonDailySimData['VALUEDATETIME'].dt.date
    carbonDailySimData['Month'] = carbonDailySimData['VALUEDATETIME'].dt.month
    carbonDailySimData['Quarter'] = carbonDailySimData['VALUEDATETIME'].dt.quarter
    carbonDailySimData['Year'] = carbonDailySimData['VALUEDATETIME'].dt.year
    carbonDailySimData = carbonDailySimData.drop(columns=['VALUEDATETIME'])

    carbonContractDF = pd.DataFrame()
#    carbonContractDF = carbonContractDF.append(createNLMonthlyContract(carbonDailySimData, 'EUA', reportDate, contractDateDF))
#    carbonContractDF = carbonContractDF.append(createNLQartelyContract(carbonDailySimData, 'EUA', reportDate, contractDateDF))
    carbonContractDF = carbonContractDF.append(createYearlyContract(carbonDailySimData, 'EUA', reportDate, contractDateDF))

    return carbonContractDF
###############################################################################################################################

# This function creates the contract simulation summary for standard Coal contract 
def generateCoalSimSummary(dailySimData, contractDateDF, reportDate):
    #Get all the columns and create a list for all the Coal cols, then create a DF for only Coal cols.
    coalCols=[]
    for col_name in dailySimData.columns:
        if ('COAL_Sim_' in col_name) or ('VALUEDATETIME' in col_name) :
            coalCols.append(col_name)

    coalDailySimData = dailySimData[coalCols].copy()
    coalDailySimData['Date'] =  coalDailySimData['VALUEDATETIME'].dt.date
    coalDailySimData['Month'] = coalDailySimData['VALUEDATETIME'].dt.month
    coalDailySimData['Quarter'] = coalDailySimData['VALUEDATETIME'].dt.quarter
    coalDailySimData['Year'] = coalDailySimData['VALUEDATETIME'].dt.year
    coalDailySimData = coalDailySimData.drop(columns=['VALUEDATETIME'])

    coalContractDF = pd.DataFrame()
    coalContractDF = coalContractDF.append(createMonthlyContract(coalDailySimData, 'Coal', reportDate, contractDateDF))
    coalContractDF = coalContractDF.append(createQartelyContract(coalDailySimData, 'Coal', reportDate, contractDateDF))
    coalContractDF = coalContractDF.append(createYearlyContract(coalDailySimData, 'Coal', reportDate, contractDateDF))

    return coalContractDF
###############################################################################################################################
# ## 3. Functions for creating monthly, Quarterly, annual contract simulations along with various functions for calculating location spread, spark spread and correlations 

#This function add the information about one contract in the MasterContractDF
def addContractInfo(MasterContractDF, Sim_Contract_DF, contractStartDate,contractEndDate, contractName,reportDate):
    Sim_Contract_DF['ReportDate'] = reportDate
    Sim_Contract_DF['ContractName'] = contractName
    Sim_Contract_DF['ContractStartDate'] = contractStartDate
    Sim_Contract_DF['ContractEndDate'] = contractEndDate
    MasterContractDF = MasterContractDF.append(Sim_Contract_DF, ignore_index = True)
    cols = ['ReportDate', 'ContractName', 'ContractStartDate', 'ContractEndDate']
    MasterContractDF= MasterContractDF[ cols + [ col for col in MasterContractDF.columns if col not in cols ] ]
    return MasterContractDF

#This function creates monthly contracts, Takes dailyAgg as an input DataFrame for daily aggreated data
def createMonthlyContract(dailyAgg, contractType, reportDate, contractDateDF):
    
    if contractType=='DE Baseload':
        Cont = 'DE Base '
    elif contractType=='DE Peakload':
        Cont = 'DE Peak '
    elif contractType=='NL Baseload':
        Cont = 'NL Base '
    elif contractType=='NL Peakload':
        Cont = 'NL Peak '
    elif contractType=='BE Baseload':
        Cont = 'BE Base '
    elif contractType=='BE Peakload':
        Cont = 'BE Peak '
    elif contractType=='FR Baseload':
        Cont = 'FR Base '
    elif contractType=='FR Peakload':
        Cont = 'FR Peak '    
    elif contractType == 'Gas':
        Cont = 'TTF '
    elif contractType == 'EUA':
        Cont = 'EUA '        
    elif contractType == 'Coal':
        Cont = 'Coal '            
    else:
        Cont = 'Contract type not defined'
        
    MonthlyContractDF = pd.DataFrame()
    #Here we are adding the Baseload monthly contracts to the masterDataFrame
    M01_start_date = contractDateDF.loc[reportDate,'M01_start_date']
    M01_end_date = contractDateDF.loc[reportDate,'M01_end_date']    
    M01_DF = dailyAgg[(dailyAgg['Date']>=M01_start_date) & (dailyAgg['Date']<=M01_end_date)].groupby(['Year','Quarter','Month']).mean().reset_index().drop(columns=['Year','Quarter','Month'])
    MonthlyContractDF = addContractInfo(MonthlyContractDF, M01_DF,M01_start_date,M01_end_date, Cont+'M01',reportDate)

    M02_start_date = contractDateDF.loc[reportDate,'M02_start_date']
    M02_end_date = contractDateDF.loc[reportDate,'M02_end_date']    
    M02_DF = dailyAgg[(dailyAgg['Date']>=M02_start_date) & (dailyAgg['Date']<=M02_end_date)].groupby(['Year','Quarter','Month']).mean().reset_index().drop(columns=['Year','Quarter','Month'])
    MonthlyContractDF = addContractInfo(MonthlyContractDF, M02_DF,M02_start_date,M02_end_date, Cont+'M02',reportDate)

    M03_start_date = contractDateDF.loc[reportDate,'M03_start_date']
    M03_end_date = contractDateDF.loc[reportDate,'M03_end_date']    
    M03_DF = dailyAgg[(dailyAgg['Date']>=M03_start_date) & (dailyAgg['Date']<=M03_end_date)].groupby(['Year','Quarter','Month']).mean().reset_index().drop(columns=['Year','Quarter','Month'])
    MonthlyContractDF = addContractInfo(MonthlyContractDF, M03_DF, M03_start_date,M03_end_date, Cont+'M03',reportDate)

    M04_start_date = contractDateDF.loc[reportDate,'M04_start_date']
    M04_end_date = contractDateDF.loc[reportDate,'M04_end_date']    
    M04_DF = dailyAgg[(dailyAgg['Date']>=M04_start_date) & (dailyAgg['Date']<=M04_end_date)].groupby(['Year','Quarter','Month']).mean().reset_index().drop(columns=['Year','Quarter','Month'])
    MonthlyContractDF = addContractInfo(MonthlyContractDF, M04_DF, M04_start_date,M04_end_date, Cont+'M04',reportDate)

    M05_start_date = contractDateDF.loc[reportDate,'M05_start_date']
    M05_end_date = contractDateDF.loc[reportDate,'M05_end_date']    
    M05_DF = dailyAgg[(dailyAgg['Date']>=M05_start_date) & (dailyAgg['Date']<=M05_end_date)].groupby(['Year','Quarter','Month']).mean().reset_index().drop(columns=['Year','Quarter','Month'])
    MonthlyContractDF = addContractInfo(MonthlyContractDF, M05_DF, M05_start_date,M05_end_date, Cont+'M05',reportDate)

    M06_start_date = contractDateDF.loc[reportDate,'M06_start_date']
    M06_end_date = contractDateDF.loc[reportDate,'M06_end_date']    
    M06_DF = dailyAgg[(dailyAgg['Date']>=M06_start_date) & (dailyAgg['Date']<=M06_end_date)].groupby(['Year','Quarter','Month']).mean().reset_index().drop(columns=['Year','Quarter','Month'])
    MonthlyContractDF = addContractInfo(MonthlyContractDF, M06_DF, M06_start_date,M06_end_date, Cont+'M06',reportDate)
    
    return MonthlyContractDF

#This function creates quarterly contracts, takes dailyAgg as an input DataFrame for daily aggreated data
def createQartelyContract(dailyAgg, contractType, reportDate, contractDateDF):
    
    if contractType=='DE Baseload':
        Cont = 'DE Base '
    elif contractType=='DE Peakload':
        Cont = 'DE Peak '
    elif contractType=='NL Baseload':
        Cont = 'NL Base '
    elif contractType=='NL Peakload':
        Cont = 'NL Peak '
    elif contractType=='BE Baseload':
        Cont = 'BE Base '
    elif contractType=='BE Peakload':
        Cont = 'BE Peak '
    elif contractType=='FR Baseload':
        Cont = 'FR Base '
    elif contractType=='FR Peakload':
        Cont = 'FR Peak '    
    elif contractType == 'Gas':
        Cont = 'TTF '    
    elif contractType == 'EUA':
        Cont = 'EUA '
    elif contractType == 'Coal':
        Cont = 'Coal '                
    else:
        Cont = 'Contract type not defined'

    QtrContractDF = pd.DataFrame()
    Q01_start_date = contractDateDF.loc[reportDate,'Q01_start_date']
    Q01_end_date = contractDateDF.loc[reportDate,'Q01_end_date']            
    Q01_DF = dailyAgg[(dailyAgg['Date']>=Q01_start_date) & (dailyAgg['Date']<=Q01_end_date)].groupby(['Year','Quarter']).mean().drop(columns=['Month']).reset_index().drop(columns=['Year','Quarter'])
    QtrContractDF = addContractInfo(QtrContractDF, Q01_DF, Q01_start_date,Q01_end_date,Cont+'Q01',reportDate)

    Q02_start_date = contractDateDF.loc[reportDate,'Q02_start_date']
    Q02_end_date = contractDateDF.loc[reportDate,'Q02_end_date']            
    Q02_DF = dailyAgg[(dailyAgg['Date']>=Q02_start_date) & (dailyAgg['Date']<=Q02_end_date)].groupby(['Year','Quarter']).mean().drop(columns=['Month']).reset_index().drop(columns=['Year','Quarter'])
    QtrContractDF = addContractInfo(QtrContractDF, Q02_DF, Q02_start_date,Q02_end_date,Cont+'Q02',reportDate)

    Q03_start_date = contractDateDF.loc[reportDate,'Q03_start_date']
    Q03_end_date = contractDateDF.loc[reportDate,'Q03_end_date']            
    Q03_DF = dailyAgg[(dailyAgg['Date']>=Q03_start_date) & (dailyAgg['Date']<=Q03_end_date)].groupby(['Year','Quarter']).mean().drop(columns=['Month']).reset_index().drop(columns=['Year','Quarter'])
    QtrContractDF = addContractInfo(QtrContractDF, Q03_DF, Q03_start_date,Q03_end_date,Cont+'Q03',reportDate)

    Q04_start_date = contractDateDF.loc[reportDate,'Q04_start_date']
    Q04_end_date = contractDateDF.loc[reportDate,'Q04_end_date']            
    Q04_DF = dailyAgg[(dailyAgg['Date']>=Q04_start_date) & (dailyAgg['Date']<=Q04_end_date)].groupby(['Year','Quarter']).mean().drop(columns=['Month']).reset_index().drop(columns=['Year','Quarter'])
    QtrContractDF = addContractInfo(QtrContractDF, Q04_DF, Q04_start_date,Q04_end_date,Cont+'Q04',reportDate)

    Q05_start_date = contractDateDF.loc[reportDate,'Q05_start_date']
    Q05_end_date = contractDateDF.loc[reportDate,'Q05_end_date']            
    Q05_DF = dailyAgg[(dailyAgg['Date']>=Q05_start_date) & (dailyAgg['Date']<=Q05_end_date)].groupby(['Year','Quarter']).mean().drop(columns=['Month']).reset_index().drop(columns=['Year','Quarter'])
    QtrContractDF = addContractInfo(QtrContractDF, Q05_DF, Q05_start_date,Q05_end_date,Cont+'Q05',reportDate)

    Q06_start_date = contractDateDF.loc[reportDate,'Q06_start_date']
    Q06_end_date = contractDateDF.loc[reportDate,'Q06_end_date']            
    Q06_DF = dailyAgg[(dailyAgg['Date']>=Q06_start_date) & (dailyAgg['Date']<=Q06_end_date)].groupby(['Year','Quarter']).mean().drop(columns=['Month']).reset_index().drop(columns=['Year','Quarter'])
    QtrContractDF = addContractInfo(QtrContractDF, Q06_DF, Q06_start_date,Q06_end_date,Cont+'Q06',reportDate)
    return QtrContractDF

#This function creates annual contracts, takes dailyAgg as an input DataFrame for daily aggreated data
def createYearlyContract(dailyAgg, contractType, reportDate, contractDateDF):
    if contractType=='DE Baseload':
        Cont = 'DE Base '
    elif contractType=='DE Peakload':
        Cont = 'DE Peak '
    elif contractType=='NL Baseload':
        Cont = 'NL Base '
    elif contractType=='NL Peakload':
        Cont = 'NL Peak '
    elif contractType=='BE Baseload':
        Cont = 'BE Base '
    elif contractType=='BE Peakload':
        Cont = 'BE Peak '
    elif contractType=='FR Baseload':
        Cont = 'FR Base '
    elif contractType=='FR Peakload':
        Cont = 'FR Peak '    
    elif contractType == 'Gas':
        Cont = 'TTF '    
    elif contractType == 'EUA':
        Cont = 'EUA '        
    elif contractType == 'Coal':
        Cont = 'Coal '            
    else:
        Cont = 'Contract type not defined'
        
    YearlyContractDF = pd.DataFrame()    
    #For EUA we also have Y00 contract.   
    if contractType == 'EUA':
        Y00_start_date = contractDateDF.loc[reportDate,'M01_start_date']
        Y00_end_date = contractDateDF.loc[reportDate,'Y01_start_date'] + timedelta(days=-1)
        Y00_DF = dailyAgg[(dailyAgg['Date']>=Y00_start_date) & (dailyAgg['Date']<=Y00_end_date)].groupby(['Year']).mean().drop(columns=['Quarter','Month']).reset_index().drop(columns=['Year'])
        YearlyContractDF = addContractInfo(YearlyContractDF, Y00_DF, Y00_start_date,Y00_end_date,Cont+'Y00',reportDate)

    Y01_start_date = contractDateDF.loc[reportDate,'Y01_start_date']
    Y01_end_date = contractDateDF.loc[reportDate,'Y01_end_date']            
    Y01_DF = dailyAgg[(dailyAgg['Date']>=Y01_start_date) & (dailyAgg['Date']<=Y01_end_date)].groupby(['Year']).mean().drop(columns=['Quarter','Month']).reset_index().drop(columns=['Year'])
    YearlyContractDF = addContractInfo(YearlyContractDF, Y01_DF, Y01_start_date,Y01_end_date,Cont+'Y01',reportDate)

    Y02_start_date = contractDateDF.loc[reportDate,'Y02_start_date']
    Y02_end_date = contractDateDF.loc[reportDate,'Y02_end_date']            
    Y02_DF = dailyAgg[(dailyAgg['Date']>=Y02_start_date) & (dailyAgg['Date']<=Y02_end_date)].groupby(['Year']).mean().drop(columns=['Quarter','Month']).reset_index().drop(columns=['Year'])
    YearlyContractDF = addContractInfo(YearlyContractDF, Y02_DF, Y02_start_date,Y02_end_date,Cont+'Y02',reportDate)

    Y03_start_date = contractDateDF.loc[reportDate,'Y03_start_date']
    Y03_end_date = contractDateDF.loc[reportDate,'Y03_end_date']            
    Y03_DF = dailyAgg[(dailyAgg['Date']>=Y03_start_date) & (dailyAgg['Date']<=Y03_end_date)].groupby(['Year']).mean().drop(columns=['Quarter','Month']).reset_index().drop(columns=['Year'])
    YearlyContractDF = addContractInfo(YearlyContractDF, Y03_DF, Y03_start_date,Y03_end_date,Cont+'Y03',reportDate)

    Y04_start_date = contractDateDF.loc[reportDate,'Y04_start_date']
    Y04_end_date = contractDateDF.loc[reportDate,'Y04_end_date']            
    Y04_DF = dailyAgg[(dailyAgg['Date']>=Y04_start_date) & (dailyAgg['Date']<=Y04_end_date)].groupby(['Year']).mean().drop(columns=['Quarter','Month']).reset_index().drop(columns=['Year'])
    YearlyContractDF = addContractInfo(YearlyContractDF, Y04_DF, Y04_start_date,Y04_end_date,Cont+'Y04',reportDate)

    return YearlyContractDF

#This function is used to get the previous year realized Spot price for a given contract
def getPreviousYearContractRealizedPrice(dgDailySPotPrices,ContractStartDate,ContractEndDate,ContractName):
    ContractStartDate = ContractStartDate - relativedelta(years=1)
    ContractEndDate = ContractEndDate - relativedelta(years=1)

    contractRealized = dgDailySPotPrices[(dgDailySPotPrices["MarketDate"]>=ContractStartDate) & (dgDailySPotPrices["MarketDate"]<=ContractEndDate)] 
    contractRealized = contractRealized.mean()
    if "NL Base" in ContractName:
        realizedSpot = contractRealized["NLBPowerSpot"]
    elif "NL Peak" in ContractName:
        realizedSpot = contractRealized["NLPPowerSpot"]
    elif "DE Base" in ContractName:
        realizedSpot = contractRealized["DEBPowerSpot"]
    elif "DE Peak" in ContractName:
        realizedSpot = contractRealized["DEPPowerSpot"]
    elif "BE Base" in ContractName:
        realizedSpot = contractRealized["BEBPowerSpot"]
    elif "BE Peak" in ContractName:
        realizedSpot = contractRealized["BEPPowerSpot"]    
    elif "FR Base" in ContractName:
        realizedSpot = contractRealized["FRBPowerSpot"]
    elif "FR Peak" in ContractName:
        realizedSpot = contractRealized["FRPPowerSpot"]        
    elif "TTF " in ContractName:
        realizedSpot = contractRealized["TTF"]
    elif "EUA " in ContractName:
        realizedSpot = contractRealized["EUA"]
    elif "Coal " in ContractName:
        realizedSpot = contractRealized["Coal"]
    else: 
        realizedSpot = NA    

    return realizedSpot    

#This function is used to add CSS contracts for all the power contracts
def getCleanSparkSpreads(simWithFwdRealized):
    combinedContractsDF = simWithFwdRealized.copy()
    ccsCombinedDF = pd.DataFrame()
    for reportDate in combinedContractsDF['ReportDate'].unique():  
        dailyContractDF = combinedContractsDF[combinedContractsDF['ReportDate'] == reportDate]
        print("Adding CSS for ",reportDate)
        for cName in dailyContractDF['ContractName'].unique():
            if cName.find("TTF ") == -1 and cName.find("EUA ") == -1 and cName.find("Coal ") == -1:
                powerContract = dailyContractDF[dailyContractDF['ContractName'] == cName]
                powerContract.reset_index(inplace=True)
                gasContract = dailyContractDF[dailyContractDF['ContractName'] == "TTF"+ cName[-4:]]
                gasContract.reset_index(inplace=True)
                allCarbonContracts = dailyContractDF[dailyContractDF['ContractName'].str.startswith("EUA")]
                carbonContract= allCarbonContracts[pd.to_datetime(allCarbonContracts['ContractEndDate']).dt.year == powerContract['ContractEndDate'][0].year]
                carbonContract.reset_index(inplace=True)
                dailyCCS = pd.DataFrame()
                dailyCCS['ReportDate'] = powerContract['ReportDate']
                dailyCCS['ContractName'] = cName[0:len(cName)-4]+" CSS"+cName[-4:]
                dailyCCS['ContractStartDate'] = powerContract['ContractStartDate']
                dailyCCS['ContractEndDate'] = powerContract['ContractEndDate']
                slicePower = powerContract.iloc[:,powerContract.columns.get_loc('ForwardPrice'):powerContract.columns.get_loc(col_ref)+1]
                sliceGas = gasContract.iloc[:,gasContract.columns.get_loc('ForwardPrice'):gasContract.columns.get_loc(col_ref)+1]
                sliceCarbon = carbonContract.iloc[:,carbonContract.columns.get_loc('ForwardPrice'):carbonContract.columns.get_loc(col_ref)+1]
                sliceCCS = slicePower - ((sliceGas + 0.18*sliceCarbon)/0.52)
                dailyCCS = pd.concat([dailyCCS, sliceCCS],axis=1)
                ccsCombinedDF = ccsCombinedDF.append(dailyCCS)

    ccsCombinedDF1=ccsCombinedDF.loc[:,'Sim_1':col_ref]#.rank(axis=1,pct = True)
    ccsCombinedDF1['ForwardPrice'] = ccsCombinedDF['ForwardPrice']
    ccsCombinedDF['FwdPricePctlRank'] = ccsCombinedDF1.rank(axis=1,pct = True)['ForwardPrice']
    ccsCombinedDF = ccsCombinedDF.round(decimals=2)
    ccsCombinedDF.reset_index(inplace=True,drop=True)
    return ccsCombinedDF

#This function created location spread contracts for NL-DE and NL-BE
def getLocationSpreads(simWithFwdRealized):
    combinedContractsDF = simWithFwdRealized.copy()
    LSCombinedDF = pd.DataFrame()
    for reportDate in combinedContractsDF['ReportDate'].unique():  
        dailyContractDF = combinedContractsDF[combinedContractsDF['ReportDate'] == reportDate]
        print("Adding locational spreads for ",reportDate)
        for cName in dailyContractDF['ContractName'].unique():
            if cName.find("NL ") != -1 :
                NLContract = dailyContractDF[dailyContractDF['ContractName'] == cName]
                NLContract.reset_index(inplace=True)
                DEContract = dailyContractDF[dailyContractDF['ContractName'] == "DE"+ cName[2:]]            
                DEContract.reset_index(inplace=True)
                BEContract = dailyContractDF[dailyContractDF['ContractName'] == "BE"+ cName[2:]]            
                BEContract.reset_index(inplace=True)
                FRContract = dailyContractDF[dailyContractDF['ContractName'] == "FR"+ cName[2:]]            
                FRContract.reset_index(inplace=True)            

                dailyNL_DE = pd.DataFrame()
                dailyNL_BE = pd.DataFrame()
                dailyNL_FR = pd.DataFrame()
                dailyNL_DE['ReportDate'] = NLContract['ReportDate']
                dailyNL_DE['ContractName'] = "NL-DE"+cName[2:]
                dailyNL_DE['ContractStartDate'] = NLContract['ContractStartDate']
                dailyNL_DE['ContractEndDate'] = NLContract['ContractEndDate']
                dailyNL_BE['ReportDate'] = NLContract['ReportDate']
                dailyNL_BE['ContractName'] = "NL-BE"+cName[2:]
                dailyNL_BE['ContractStartDate'] = NLContract['ContractStartDate']
                dailyNL_BE['ContractEndDate'] = NLContract['ContractEndDate']
                dailyNL_FR['ReportDate'] = NLContract['ReportDate']
                dailyNL_FR['ContractName'] = "NL-FR"+cName[2:]
                dailyNL_FR['ContractStartDate'] = NLContract['ContractStartDate']
                dailyNL_FR['ContractEndDate'] = NLContract['ContractEndDate']

                sliceNL = NLContract.iloc[:,NLContract.columns.get_loc('ForwardPrice'):NLContract.columns.get_loc(col_ref)+1]
                sliceDE = DEContract.iloc[:,DEContract.columns.get_loc('ForwardPrice'):DEContract.columns.get_loc(col_ref)+1]
                sliceBE = BEContract.iloc[:,BEContract.columns.get_loc('ForwardPrice'):BEContract.columns.get_loc(col_ref)+1]
                sliceFR = FRContract.iloc[:,FRContract.columns.get_loc('ForwardPrice'):FRContract.columns.get_loc(col_ref)+1]

                sliceNL_DE = sliceNL - sliceDE
                sliceNL_BE = sliceNL - sliceBE
                sliceNL_FR = sliceNL - sliceFR

                dailyNL_DE = pd.concat([dailyNL_DE, sliceNL_DE],axis=1)
                dailyNL_BE = pd.concat([dailyNL_BE, sliceNL_BE],axis=1)
                dailyNL_FR = pd.concat([dailyNL_FR, sliceNL_FR],axis=1)

                LSCombinedDF = LSCombinedDF.append(dailyNL_DE)
                LSCombinedDF = LSCombinedDF.append(dailyNL_BE)
                LSCombinedDF = LSCombinedDF.append(dailyNL_FR)

    LSCombinedDF
    LSCombinedDF1=LSCombinedDF.loc[:,'Sim_1':col_ref]
    LSCombinedDF1['ForwardPrice'] = LSCombinedDF['ForwardPrice']
    LSCombinedDF['FwdPricePctlRank'] = LSCombinedDF1.rank(axis=1,pct = True)['ForwardPrice']
    LSCombinedDF = LSCombinedDF.round(decimals=2)
    LSCombinedDF.reset_index(inplace=True,drop=True)
    return LSCombinedDF

# This function is used to create correlations among contracts
def createCorrelation(allContracts):
    max_report_date = max(allContracts['ReportDate'])
    dailyContracts = allContracts[allContracts['ReportDate']==max_report_date]
    dailyContracts1 = dailyContracts.drop(columns=['ReportDate','ContractStartDate','ContractEndDate','ForwardPrice','FwdPricePctlRank','PrevYearRealized','Avg_Sim']) 
    dailyContracts1 = dailyContracts1.T
    headers = dailyContracts1.iloc[0]
    dailyContracts1  = pd.DataFrame(dailyContracts1.values[1:], columns=headers)
    dailyContracts1 = dailyContracts1.rename_axis(None, axis=1)
    dailyContracts1 = dailyContracts1.astype(float)
    corrMatrix = dailyContracts1.corr()
    corrMatrix = corrMatrix.rename_axis(None).rename_axis(None, axis=1)
    corrDF = corrMatrix.stack().reset_index()
    corrDF.columns = ['contract1','contract2','Correlation']
    corrDF['ReportDate'] = max_report_date
    corrDF = corrDF[['ReportDate','contract1','contract2','Correlation']]
    corrDF['Keep'] = corrDF['contract1'].str[0:3] == corrDF['contract2'].str[0:3]
    corrDF = corrDF[corrDF['Keep']==False]
    corrDF = corrDF[['ReportDate','contract1','contract2','Correlation']] 
    # Removing the duplicates
#    corrDF['ordered-cols'] = corrDF.apply(lambda x: '-'.join(sorted([x['contract1'],x['contract2']])),axis=1)
#    corrDF = corrDF.drop_duplicates(['ordered-cols'])
#    corrDF.drop(['ordered-cols'], axis=1, inplace=True)
    corrDF.reset_index(inplace=True,drop=True)    
    return  corrDF


# # The code trigger starts from here

# In[5]:


# Step 1: Create dataframes for power, gas, carbon, coal data and a combinedSummary Data Frame which will combine data for commodities

combinedSummary = pd.DataFrame()
NLpowerCombinedSummary = pd.DataFrame()
spreadPowerCombinedSummary = pd.DataFrame()
gasCombinedSummary = pd.DataFrame()
carbonCombinedSummary = pd.DataFrame()
coalCombinedSummary = pd.DataFrame()

#step 2: setup start and end dates for all the standard contracts 
print('Creating the Contract Tenure Dataframe')
summaryContractDates = generateStdContractDates()

###########################################################################################################################
#step 3: creating contract simulation data for NL power and run it for days between startDay and daysBack number of days
for dayNo in range(startDay,daysBack):
    reportDate = datetime.date(datetime.now()) + timedelta(days=-dayNo)
    print('Working on NL power simulation summary for date: ',reportDate)
    #fileName = 'Daily_'+reportDate.strftime('%Y%m%d')+'0012_BASE CASE_Hourly.csv'
    fileName = 'Daily_'+reportDate.strftime('%Y%m%d')+'*_BASE CASE_Hourly.csv'    
    fileName = MOSummaryPath + "/" +fileName
    try:
        for file in glob(fileName):
            hourlySimData = pd.read_csv(file,sep=";",parse_dates=['VALUEDATETIME'])
            print('Finished reading the file: ',fileName)
            #Adding the power baseload and peakload contracts' data
            powerContractSimDF = generatePowerSimSummary(hourlySimData, summaryContractDates, reportDate,'NL')
            NLpowerCombinedSummary = NLpowerCombinedSummary.append(powerContractSimDF)
    except Exception as e:
        print('Exception occured: ',e)
        continue

# Add power data to combinedSummary DF     
combinedSummary = NLpowerCombinedSummary.copy()    
combinedSummary.columns = combinedSummary.columns.str.replace(r'POWERPRICES_NL_', '') 
#########################################################################################################################

##########################################################################################################################
#step 4: creating contract simulation data for DE/BE/FR powers and run it for days between startDay and daysBack number of days
for dayNo in range(startDay,daysBack):
    reportDate = datetime.date(datetime.now()) + timedelta(days=-dayNo)
    print('Working on DE/BE/FR power simulation summary for date: ',reportDate)    
    fileName = 'Daily_'+reportDate.strftime('%Y%m%d')+'*_BASE CASE_Location Spreads.csv'
    fileName = MOSummaryPath+ "/" +fileName
    try:
        for file in glob(fileName):
            spreadHourlySimData = pd.read_csv(file,sep=";",parse_dates=['VALUEDATETIME'])
            print("Finished reading the Locational Spread Price file: ",fileName)
            #Adding the power baseload and peakload contracts' data
            for market in ['DE','BE','FR']:
                print("Working on power market: ",market)
                marketCols = [col for col in spreadHourlySimData.columns if col.find("POWERPRICES_"+market) !=-1]
                marketHourlySimData= spreadHourlySimData[['VALUEDATETIME']+marketCols]                
                marketPowerContractSimDF = generatePowerSimSummary(marketHourlySimData, summaryContractDates, reportDate, market)
                #replace the column name
                marketPowerContractSimDF.columns = marketPowerContractSimDF.columns.str.replace(r'POWERPRICES_'+market+'_', '') 
                spreadPowerCombinedSummary = spreadPowerCombinedSummary.append(marketPowerContractSimDF)
    except Exception as e:
        print('Exception occured: ',e)
        continue

if spreadPowerCombinedSummary.empty:
    print('DE and BE power DataFrame is Empty!')
    DE_BE_Empty=True
else:
    DE_BE_Empty=False
combinedSummary =  combinedSummary.append(spreadPowerCombinedSummary)
##########################################################################################################################


#########################################################################################################################
#step 5: creating contract simulation data for Gas/Carbon/coal contracts and run it for "daysBack" number of days
for dayNo in range(startDay,daysBack):
    reportDate = datetime.date(datetime.now()) + timedelta(days=-dayNo)
    print('Working on Gas/Coal/Carbon simulation summary for date: ',reportDate)
    fileName = 'Daily_'+reportDate.strftime('%Y%m%d')+'*_BASE CASE_Daily.csv'    
    fileName = MOSummaryPath + "/" + fileName
    try:
        for file in glob(fileName):
            dailySimData = pd.read_csv(file,sep=";",parse_dates=['VALUEDATETIME'])
            print("Finished reading the the file: ",fileName)
            gasContractSimDF = generateGasSimSummary(dailySimData, summaryContractDates, reportDate)
            gasCombinedSummary = gasCombinedSummary.append(gasContractSimDF)
            carbonContractSimDF = generateCarbonSimSummary(dailySimData, summaryContractDates, reportDate)
            carbonCombinedSummary = carbonCombinedSummary.append(carbonContractSimDF)
            coalContractSimDF = generateCoalSimSummary(dailySimData, summaryContractDates, reportDate)
            coalCombinedSummary = coalCombinedSummary.append(coalContractSimDF)
    except Exception as e:
        print('Exception occured: ',e)
        continue
    
# Add Gas data to combinedSummary DF     
gasCombinedSummary.columns = gasCombinedSummary.columns.str.replace(r'GAS_', '')    
combinedSummary =  combinedSummary.append(gasCombinedSummary)
# Add Carbon data to combinedSummary DF     
carbonCombinedSummary.columns = carbonCombinedSummary.columns.str.replace(r'CARBON_', '')    
combinedSummary =  combinedSummary.append(carbonCombinedSummary)
# Add Coal data to combinedSummary DF     
coalCombinedSummary.columns = coalCombinedSummary.columns.str.replace(r'COAL_', '')    
combinedSummary =  combinedSummary.append(coalCombinedSummary)
#########################################################################################################################


LTMOSimSummaryByContracts = combinedSummary.copy()
LTMOSimSummaryByContracts.insert(4, 'Avg_Sim', LTMOSimSummaryByContracts.mean(axis=1))
LTMOSimSummaryByContracts = LTMOSimSummaryByContracts.round(decimals=2)
LTMOSimSummaryByContracts


# ## Add Forward prices, previous year realized and CSS with the MO simulated prices 

#Add Forward prices to the simulated DataFram
#Read FOrward Price
dgCurvesPrices = pd.read_excel(dgCurvesFileName, sheet_name=None, engine='pyxlsb')

forwardsPrices = dgCurvesPrices['HistoricForwards']
forwardsPrices.rename(columns={ forwardsPrices.columns[0]: "ReportDate" },inplace=True)
forwardsPrices = forwardsPrices[forwardsPrices['ReportDate'].notna()].copy()
forwardsPrices['ReportDate']=forwardsPrices['ReportDate'].apply(lambda x: datetime.date(datetime(1900, 1, 1)) + timedelta(days=x-2))
forwardsPrices = forwardsPrices.melt(id_vars=['ReportDate'], var_name='ContractName', value_name='FwdPrice')
forwardsPrices.rename(columns={ 'ReportDate': 'SettleDate' },inplace=True)
forwardsPrices['ReportDate'] = forwardsPrices['SettleDate'].apply(lambda x: x + timedelta(days=+3) if x.weekday()==4 else
                                                                 x + timedelta(days=+1))
#forwardsPrices.drop(columns=['SettleDate'],inplace=True)

simPrices = LTMOSimSummaryByContracts.copy()

#Join the Forward prices with the simulated prices
simWithFwdPrice =  pd.merge(left=simPrices, right=forwardsPrices, how='inner',
                        left_on=['ReportDate','ContractName'], right_on=['ReportDate','ContractName'])
simWithFwdPrice['ReportDate'] = simWithFwdPrice['SettleDate']
simWithFwdPrice.drop(columns=['SettleDate'],inplace=True)

simWithFwdPrice.insert(4, 'ForwardPrice', simWithFwdPrice['FwdPrice'])
simWithFwdPrice.drop(columns=['FwdPrice'],inplace=True)
simWithFwdPrice['ForwardPrice']=simWithFwdPrice['ForwardPrice'].round(decimals=2)

#Calculate forward price as a percentile of the 500 simulation
simWithFwdPrice["Rank"]=simWithFwdPrice.iloc[:,4:].rank(axis=1,pct = True)['ForwardPrice'].round(decimals=2)
simWithFwdPrice.insert(5,'FwdPricePctlRank',simWithFwdPrice["Rank"])
simWithFwdPrice.drop(columns=['Rank'],inplace=True)

dgDailySPotPrices = dgCurvesPrices['DGDailySpot']
dgDailySPotPrices.rename(columns={ dgDailySPotPrices.columns[0]: "MarketDate" },inplace=True)
dgDailySPotPrices = dgDailySPotPrices[dgDailySPotPrices['MarketDate'].notna()]
dgDailySPotPrices = dgDailySPotPrices.copy()
dgDailySPotPrices['MarketDate']=dgDailySPotPrices['MarketDate'].apply(lambda x: datetime.date(datetime(1900, 1, 1)) + timedelta(days=int(x)-2))

#For each row in sim results, get start and end date for the previous year, then get the contract name and pass these these 
#to a function, the funtion returns the realised price number
simWithFwdRealized = simWithFwdPrice.copy()
for index, row in simWithFwdRealized.iterrows(): 
    realizedPrice = getPreviousYearContractRealizedPrice(dgDailySPotPrices, row["ContractStartDate"],row["ContractEndDate"],row["ContractName"])
    simWithFwdRealized.at[index, 'realizedPrice'] = realizedPrice.round(decimals=2)
simWithFwdRealized.insert(6,'PrevYearRealized',simWithFwdRealized["realizedPrice"])
simWithFwdRealized.drop(columns=['realizedPrice'],inplace=True)
simWithFwdRealized['ReportDate'] = simWithFwdRealized['ReportDate'].astype('datetime64')

simWithFwdRealized = simWithFwdRealized.drop_duplicates(['ReportDate','ContractName'],keep= 'last')

#Adding the Clean Spark spreads
cleanSparkSpreads = getCleanSparkSpreads(simWithFwdRealized)
simWithFwdRealizedSS = simWithFwdRealized.append(cleanSparkSpreads)

#Adding the Locational spreads
if DE_BE_Empty==False:
    locationSpreads = getLocationSpreads(simWithFwdRealized)
    simWithFwdRealizedSS = simWithFwdRealizedSS.append(locationSpreads)

simWithFwdRealizedSS.reset_index(inplace=True, drop=True)
simWithFwdRealizedSS

#Appending Daily file with the historical runs
currentSim = simWithFwdRealizedSS.copy()
currentSim = currentSim.drop_duplicates(['ReportDate','ContractName'],keep= 'last')
currentSim.sort_values(by=['ReportDate','ContractName'], inplace=True, ascending=False)
currentSim = currentSim[currentSim['ForwardPrice'].notna()]
print("Exporting the simulation file")
currentSim.to_csv(CurrentSimFileName,sep=";",index=False)
currentSim.to_csv(CurrentSimFileName_BI_Daily,sep=";",index=False)
print("Finished exporting the simulation file")

#Creating the correlations for the max date ( usually the current date)
print("Now creating the correlations")
contractCorrel = createCorrelation(currentSim)
contractCorrel.to_csv(correlationFileName,sep=";",index=False)
contractCorrel.to_csv(correlationFileName_BI_Daily,sep=";",index=False)
print("Finished exporting the correlation file")

# ## Creating the summary csv file
historicalSummary = pd.read_csv(summaryFileName,sep=";",parse_dates=['ReportDate','ContractStartDate','ContractEndDate'])
#historicalSummary.to_csv(LTMOSummaryBackupFile,index=False)
currentSummary = currentSim.copy()
currentSummary = currentSummary[['ReportDate','ContractName','ContractStartDate','ContractEndDate','ForwardPrice','FwdPricePctlRank','PrevYearRealized','Avg_Sim']] 
currentSummary.rename(columns={ "Avg_Sim": "ModelPrice" },inplace=True)

historicalSummary['ContractStartDate'] = pd.to_datetime(historicalSummary['ContractStartDate'])
currentSummary['ContractStartDate'] = pd.to_datetime(currentSummary['ContractStartDate'])
historicalSummary['ContractEndDate'] = pd.to_datetime(historicalSummary['ContractEndDate'])
currentSummary['ContractEndDate'] = pd.to_datetime(currentSummary['ContractEndDate'])

allSummary = historicalSummary.append(currentSummary)
#Drop all rows where forward price is not available
allSummary = allSummary[allSummary['ForwardPrice'].notna()]

allSummary = allSummary.reset_index(drop=True)
allSummary = allSummary.drop_duplicates(['ReportDate','ContractName'],keep= 'last')
allSummary.sort_values(by=['ReportDate','ContractName'], inplace=True, ascending=False)

allSummary["MYQ"] = allSummary['ContractName'].apply(lambda x: "M" if x.find(" M0") != -1 else ("Q" if x.find(" Q0") != -1 else ("Y" if x.find(" Y0") != -1 else ""))) 
allSummary['Quarter'] = allSummary['ContractStartDate'].dt.quarter
allSummary['ContractID'] = allSummary[['ContractStartDate','MYQ','Quarter']]                                .apply(lambda x: x['ContractStartDate'].strftime("%b-%Y") if x['MYQ']=='M'                                       else (x['ContractStartDate'].strftime("Year-%Y") if x['MYQ']=='Y'                                        else ("Q"+str(x['Quarter'])+x['ContractStartDate'].strftime("-%Y") if x['MYQ']=='Q' else "")),axis=1)
allSummary["product"] = allSummary["ContractName"].str[:-4]
allSummary['ContractStartDate'] = pd.to_datetime(allSummary['ContractStartDate']).dt.date
allSummary['ContractEndDate'] = pd.to_datetime(allSummary['ContractEndDate']).dt.date
allSummary.drop(columns=['Quarter','MYQ'],inplace=True)

allSummary['Cont_Prod'] = allSummary["product"] + ':'+allSummary['ContractID']

newCombinedSum = pd.DataFrame()
for Contract_Prod in allSummary['Cont_Prod'].unique():
    oneContract = allSummary[allSummary['Cont_Prod']==Contract_Prod].copy()
    #print(Contract_Prod)
    if oneContract['ModelPrice'].std() !=0:
        oneContract['StdDev Fwd/Model'] = oneContract['ForwardPrice'].std()/oneContract['ModelPrice'].std()
    oneContract['FwdPriceMean'] = oneContract['ForwardPrice'].mean()
    spreadSeries = oneContract['ForwardPrice'] - oneContract['ModelPrice']
    spreadSeries = spreadSeries.dropna(axis=0)        
    if spreadSeries.size>=100:
        #Null hypothesis for ADF is that the series is a random walk. For the series to be mean reverting,
        #we need to reject NULL hypothesis. The value of the test statistic must be smaller than the critical values(say 1%).
        adf_result = ts.adfuller(spreadSeries, 1)
        test_stats, p_value, no_data_point,criticalVal1  = adf_result[0], adf_result[1],adf_result[3],adf_result[4]['1%']
        if(test_stats<=criticalVal1 and p_value<=0.01):
            oneContract['Fwd-Model MeanReverting?'] ='Y'
        else:
            oneContract['Fwd-Model MeanReverting?'] ='N'

    newCombinedSum = newCombinedSum.append(oneContract)

newCombinedSum.drop(columns=['Cont_Prod'],inplace=True)
newCombinedSum = newCombinedSum.drop_duplicates(['ReportDate','ContractName'],keep= 'last')
newCombinedSum.sort_values(by=['ReportDate','ContractName'], inplace=True, ascending=False)
print("Exporting the contract summary file file")
newCombinedSum.to_csv(summaryFileName,sep=";",index=False)
newCombinedSum.to_csv(summaryFileName_BI_Daily,sep=";",index=False)

#newCombinedSum

MOM_Fundamentals.MOM_Fundamentals(cloudLocation,fileDir,scenarioName)
MOM_vs_ENTSOE.MOM_ENTSOE(cloudLocation,fileDir,scenarioName)
MOM_Forecast_Evaluations.MOM_ForecastEvaluations(cloudLocation,fileDir,scenarioName)

