import os
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
import sys
from dateutil.relativedelta import *
from glob import glob

def MOM_Fundamentals(cloudLocation,fileDir,scenarioName):

    ############## Files location start#######################################################
    timeNow = datetime.now().strftime("%Y%m%d%H%M")
    outputFolder = os.path.join(cloudLocation,'Trading Signals')
    outputFolder_BI = os.path.join(cloudLocation,fileDir,'Model Outputs', scenarioName,'BI Outputs')

    #To save in the trading signals folder... 
    LTMOContractFundaSummary = os.path.join(outputFolder, 'LTMOContractFundaSummary.csv')
    LTMOContractMarginalSummary = os.path.join(outputFolder, 'LTMOContractMarginalSummary.csv')
    LTMOContractsFlow = os.path.join(outputFolder, 'LTMOContractsFlow.csv')
    STHourlyOutlook = os.path.join(outputFolder, 'STHourlyPriceFundamentals.csv')

    #To save a daily copy in the MOM folder...
    LTMOContractFundaSummary_BI = os.path.join(outputFolder_BI, 'LTMOContractFundaSummary.csv')
    LTMOContractMarginalSummary_BI = os.path.join(outputFolder_BI, 'LTMOContractMarginalSummary.csv')
    LTMOContractsFlow_BI = os.path.join(outputFolder_BI, 'LTMOContractsFlow.csv')
    STHourlyOutlook_BI = os.path.join(outputFolder_BI, 'STHourlyPriceFundamentals.csv')

    Spath = os.path.join(cloudLocation,fileDir,'Model Outputs', scenarioName,'Summary Outputs')
    dataFilesPath = os.path.join(cloudLocation,fileDir,'Model Inputs/Scenario Settings/Daily', scenarioName.upper())
    ##############################################################################################
    #Number of days to run the report, startDay = 0 to daysBack =1 means, run only for today
    startDay=0
    daysBack=1

    def createContractsDF(settledDate):
        tenureDF = generateStdContractDates()
        tenureDF = tenureDF[tenureDF.index == settledDate]
        tenureDF['SettleDate'] = tenureDF.index
        tenureDF.reset_index(drop=True,inplace=True)

        contracts = ['M-04','M-03','M-02','M-01','M00','M01','M02','M03','M04','M05','M06','Q01','Q02','Q03','Q04','Q05','Q06','Y01','Y02','Y03','Y04','Y05']
        ContractStructure = pd.DataFrame()
        index=0
        for market in ['NL','DE','FR','BE']:    
            for cons in contracts:
                oneContract = pd.DataFrame()
                oneContract.at[index, 'SettleDate'] = tenureDF.at[0,'SettleDate']    
                oneContract.at[index, 'Market'] = market
                oneContract.at[index, 'ContractName'] = cons
                oneContract.at[index, 'ContractStartDate'] =  tenureDF.at[0,cons+'_start_date']
                oneContract.at[index, 'ContractEndDate'] = tenureDF.at[0,cons+'_end_date']
                ContractStructure = ContractStructure.append(oneContract)
                index = index + 1 


        ContractStructure['SettleDate'] = pd.to_datetime(ContractStructure['SettleDate'])
        ContractStructure['ContractStartDate'] = pd.to_datetime(ContractStructure['ContractStartDate'])
        ContractStructure['ContractEndDate'] = pd.to_datetime(ContractStructure['ContractEndDate'])
        return ContractStructure

    #This function calls setContractTenure() method and creates a dataFrame which holds start and end dates for all the standard
    #contracts for given number of days in history
    def generateStdContractDates():
        summaryContractDates = pd.DataFrame()
        for daysBack in range(-60, 1):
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
        contractDateDF.loc[runDate,'M-04_start_date'] = runDate.replace(day=1)+relativedelta(months=-4) 
        contractDateDF.loc[runDate,'M-04_end_date'] =  contractDateDF.loc[runDate,'M-04_start_date']+relativedelta(day=31)

        contractDateDF.loc[runDate,'M-03_start_date'] = runDate.replace(day=1)+relativedelta(months=-3) 
        contractDateDF.loc[runDate,'M-03_end_date'] =  contractDateDF.loc[runDate,'M-03_start_date']+relativedelta(day=31)

        contractDateDF.loc[runDate,'M-02_start_date'] = runDate.replace(day=1)+relativedelta(months=-2) 
        contractDateDF.loc[runDate,'M-02_end_date'] =  contractDateDF.loc[runDate,'M-02_start_date']+relativedelta(day=31)
        
        contractDateDF.loc[runDate,'M-01_start_date'] = runDate.replace(day=1)+relativedelta(months=-1) 
        contractDateDF.loc[runDate,'M-01_end_date'] =  contractDateDF.loc[runDate,'M-01_start_date']+relativedelta(day=31)

        contractDateDF.loc[runDate,'M00_start_date'] = runDate.replace(day=1)+relativedelta(months=0) 
        contractDateDF.loc[runDate,'M00_end_date'] =  contractDateDF.loc[runDate,'M00_start_date']+relativedelta(day=31)
        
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

    ## Create consumtion dataframe
    def createFundamentalDF(monthlyMO_output_raw, variableType):
        Cols=[]
        variableDF = pd.DataFrame()
        for col in monthlyMO_output_raw.columns:
            if col.endswith(variableType) : 
                Cols.append(col)
        variableDF = monthlyMO_output_raw[['SettleDate','VALUEDATETIME'] +Cols]
        variableDF = variableDF.melt(id_vars=['SettleDate','VALUEDATETIME'], var_name='FundamentalVariable', value_name='Value')
        variableDF['Market'] = variableDF['FundamentalVariable'].astype(str).str[:2]        
        variableDF['Value']=variableDF['Value'].astype(float)
        return variableDF

    def getFundamentalData(row,variableDF):
        SettleDate = row['SettleDate']
        Market = row['Market']
        ContractStartDate = row['ContractStartDate']
        ContractEndDate = row['ContractEndDate']
        variableDF = variableDF[variableDF['Market']==Market]
        variableDF = variableDF[variableDF['VALUEDATETIME']>=ContractStartDate]
        variableDF = variableDF[variableDF['VALUEDATETIME']<ContractEndDate]
        Value = variableDF['Value'].mean()
        return Value

    def generateMOFundamentals(ContractStructure_raw, monthlyMO_output_raw):
        ContractStructureFunda = ContractStructure_raw.copy()
        consumptionDF = createFundamentalDF(monthlyMO_output_raw, '_CONSUMPTION_Mth')
        onShoreWindDF = createFundamentalDF(monthlyMO_output_raw, '_ONSHORE_WIND_Mth')
        offShoreWindDF = createFundamentalDF(monthlyMO_output_raw, '_OFFSHORE_WIND_Mth')
        solarDF = createFundamentalDF(monthlyMO_output_raw, '_SOLAR_Mth')
        rorDF = createFundamentalDF(monthlyMO_output_raw, 'ROR_Mth')
        nucDF = createFundamentalDF(monthlyMO_output_raw, '_CAP_NUCLEAR')
        coalDF = createFundamentalDF(monthlyMO_output_raw, '_CAP_COAL')
        gasDF = createFundamentalDF(monthlyMO_output_raw, '_CAP_GAS')
        ligniteDF = createFundamentalDF(monthlyMO_output_raw, '_CAP_LIGNITE')
        wasteBioDF = createFundamentalDF(monthlyMO_output_raw, '_CAP_WASTE_BIOMASS')
        gasOilBioDF = createFundamentalDF(monthlyMO_output_raw, '_CAP_GASOIL')

        #Add consumption data
        for index, row in ContractStructureFunda.iterrows():
            ContractStructureFunda.at[index,'CONSUMPTION'] = getFundamentalData(row,consumptionDF)
            ContractStructureFunda.at[index,'ONSHORE_WIND'] = getFundamentalData(row,onShoreWindDF)
            ContractStructureFunda.at[index,'OFFSHORE_WIND'] = getFundamentalData(row,offShoreWindDF)
            ContractStructureFunda.at[index,'SOLAR_GEN'] = getFundamentalData(row,solarDF)
            ContractStructureFunda.at[index,'ROR'] = getFundamentalData(row,rorDF)
            ContractStructureFunda.at[index,'CAP_NUCLEAR'] = getFundamentalData(row,nucDF)
            ContractStructureFunda.at[index,'CAP_COAL'] = getFundamentalData(row,coalDF)
            ContractStructureFunda.at[index,'CAP_GAS'] = getFundamentalData(row,gasDF)    
            ContractStructureFunda.at[index,'CAP_LIGNITE'] = getFundamentalData(row,ligniteDF)    
            ContractStructureFunda.at[index,'CAP_WASTE_BIOMASS'] = getFundamentalData(row,wasteBioDF)   
            ContractStructureFunda.at[index,'CAP_GASOIL'] = getFundamentalData(row,gasOilBioDF)   

        ContractStructureFunda['WIND_GEN'] = ContractStructureFunda['ONSHORE_WIND'] + ContractStructureFunda['OFFSHORE_WIND']
        ContractStructureFunda['RESIDUAL_LOAD'] = ContractStructureFunda['CONSUMPTION'] - (ContractStructureFunda['WIND_GEN']+
                                                ContractStructureFunda['SOLAR_GEN'] + ContractStructureFunda['ROR'])
        #Read the existing file
        existingFundaSummary = pd.read_csv(LTMOContractFundaSummary, parse_dates=['SettleDate','ContractStartDate','ContractEndDate'])
        #existingFundaSummary.to_csv(FundaSummaryBackupFile,index=False)
        #Merge this run with existing summary
        combinedFundSummary = existingFundaSummary.append(ContractStructureFunda)
        combinedFundSummary = combinedFundSummary.drop_duplicates(['SettleDate','Market','ContractName'],keep= 'last')
        print("Exporting the combined funda summary file")
        combinedFundSummary.dropna(inplace=True)
        combinedFundSummary.to_csv(LTMOContractFundaSummary,index=False)

    # ## Create the Fuel Marginals for contracts
    def getMarginalData(row,variableDF):
        variableDF = variableDF[variableDF['Market']==row['Market']]
        variableDF = variableDF[variableDF['ProductType']==row['ProductType']]    
        variableDF = variableDF[variableDF['VALUEDATETIME']>=row['ContractStartDate']]
        variableDF = variableDF[variableDF['VALUEDATETIME']<row['ContractEndDate']]    
        Value = variableDF['Value'].mean()
        return Value

    def getMarginalDF(monthlyMO_output_raw, variableType):
        variableDF = pd.DataFrame()
        Cols=[]
        for col in monthlyMO_output_raw.columns:
            if col.startswith(variableType) : 
                Cols.append(col)        
        variableDF = monthlyMO_output_raw[['SettleDate','VALUEDATETIME'] +Cols]

        variableDF = variableDF.melt(id_vars=['SettleDate','VALUEDATETIME'], var_name='FundamentalVariable', value_name='Value')
        variableDF['Value']=variableDF['Value'].astype(float)
        variableDF['Market'] = variableDF['FundamentalVariable'].astype(str).str.partition(variableType)[2].str[:2]
        variableDF['ProductType'] = variableDF['FundamentalVariable'].astype(str).str.partition(variableType)[2].str.partition("_")[2]
        return variableDF
    
    def generateMarginals(ContractStructure_raw, monthlyMO_output_raw):
        ContractsMarginalsRaw = ContractStructure_raw.copy()
        ContractsMarginalsDF = pd.DataFrame()
        baseDF = ContractsMarginalsRaw.copy()
        peakDF = ContractsMarginalsRaw.copy()
        offPeakDF = ContractsMarginalsRaw.copy()

        for index, row in ContractsMarginalsRaw.iterrows():
            baseDF.at[index,'ProductType'] = 'Base'
            peakDF.at[index,'ProductType'] = 'Peak'
            offPeakDF.at[index,'ProductType'] = 'OffPeak'

        ContractsMarginalsDF = pd.concat([baseDF,peakDF,offPeakDF],axis=0)
        ContractsMarginalsDF.sort_values(by=['Market','ContractName','ProductType'], inplace=True, ascending=True)
        ContractsMarginalsDF.reset_index(drop=True,inplace=True)

        coalMarginal = getMarginalDF(monthlyMO_output_raw, 'Marginal_Coal_')
        gasMarginal = getMarginalDF(monthlyMO_output_raw, 'Marginal_Gas_')
        nucMarginal = getMarginalDF(monthlyMO_output_raw, 'Marginal_Uranium_')
        bioMarginal = getMarginalDF(monthlyMO_output_raw, 'Marginal_biomass_')
        curtailMarginal = getMarginalDF(monthlyMO_output_raw, 'Marginal_curtailment_')
        ligniteMarginal = getMarginalDF(monthlyMO_output_raw, 'Marginal_Lignite_')
        gasOilMarginal = getMarginalDF(monthlyMO_output_raw, 'Marginal_Gasoil_')

        for index, row in ContractsMarginalsDF.iterrows():
            ContractsMarginalsDF.at[index,'Marginal_Coal'] = getMarginalData(row,coalMarginal)
            ContractsMarginalsDF.at[index,'Marginal_Gas'] = getMarginalData(row,gasMarginal)
            ContractsMarginalsDF.at[index,'Marginal_Nuc'] = getMarginalData(row,nucMarginal)
            ContractsMarginalsDF.at[index,'Marginal_Biomass'] = getMarginalData(row,bioMarginal)
            ContractsMarginalsDF.at[index,'Marginal_Curtailment'] = getMarginalData(row,curtailMarginal)
            ContractsMarginalsDF.at[index,'Marginal_Lignite'] = getMarginalData(row,ligniteMarginal)
            ContractsMarginalsDF.at[index,'Marginal_Gasoil'] = getMarginalData(row,gasOilMarginal)

        ContractsMarginalsDF['Marginal_Others'] = 1- (ContractsMarginalsDF['Marginal_Coal'] + ContractsMarginalsDF['Marginal_Gas']
                                        + ContractsMarginalsDF['Marginal_Nuc'] + ContractsMarginalsDF['Marginal_Biomass']
                                        + ContractsMarginalsDF['Marginal_Curtailment'] + ContractsMarginalsDF['Marginal_Lignite']
                                        + ContractsMarginalsDF['Marginal_Gasoil'])


        #Read the existing file
        existingMSummary = pd.read_csv(LTMOContractMarginalSummary,parse_dates=['SettleDate','ContractStartDate','ContractEndDate'])
        #existingMSummary.to_csv(MarginalSummaryBackupFile,index=False)
        #Merge this run with existing summary
        combinedMarginalSummary = existingMSummary.append(ContractsMarginalsDF)
        combinedMarginalSummary = combinedMarginalSummary.drop_duplicates(['SettleDate','Market','ContractName','ProductType'],keep= 'last')
        print("Exporting the combined Marginal summary file")
        combinedMarginalSummary.dropna(inplace=True)
        combinedMarginalSummary.to_csv(LTMOContractMarginalSummary,index=False)
        combinedMarginalSummary.to_csv(LTMOContractMarginalSummary_BI,index=False)

    # ## Create the cross border flow contracts
    def generateFlowContracts(ContractStructure_raw, monthlyMO_output_raw): 

        # Create the flow data frame
        floCols = [col for col in monthlyMO_output_raw.columns if col.find("FLOW_") !=-1]
        floColsMkt=[]
        for col in floCols:
            if col.find("NL") !=-1 or col.find("DE") !=-1 or col.find("FR") !=-1 or col.find("BE") !=-1 :
                floColsMkt.append(col)
        flowMktDF = monthlyMO_output_raw[['SettleDate','VALUEDATETIME'] +floColsMkt]
        flowMktDFMelt = flowMktDF.melt(id_vars=['SettleDate','VALUEDATETIME'], var_name='FLOW_MARKET', value_name='VALUE')
        flowMktDFMelt['VALUE']=flowMktDFMelt['VALUE'].astype(float)
        flowMktDFMelt['MARKET_FROM'] = flowMktDFMelt['FLOW_MARKET'].astype(str).str[5:7]
        flowMktDFMelt['MARKET_TO'] = flowMktDFMelt['FLOW_MARKET'].astype(str).str[7:9]
        flowMktDFMelt.drop(columns=['FLOW_MARKET'],inplace=True)
        #flowMktDFMelt.to_csv(r'flowMktDFMelt.csv',index=False)
        contractFlow = ContractStructure_raw.copy()
        contractFlow = contractFlow[['SettleDate','ContractName','ContractStartDate','ContractEndDate']].copy()
        contractFlow = contractFlow.drop_duplicates(keep= 'last')
        contractFlow.reset_index(inplace=True,drop=True)

        FlowCombinedDF = pd.DataFrame()
        for index, row in contractFlow.iterrows():
            variableDF = pd.DataFrame()
            SettleDate = row['SettleDate']
            ContractStartDate = row['ContractStartDate']
            ContractEndDate = row['ContractEndDate']
            variableDF = flowMktDFMelt[flowMktDFMelt['SettleDate']==SettleDate]    
            variableDF = variableDF[variableDF['VALUEDATETIME']>=ContractStartDate]
            variableDF = variableDF[variableDF['VALUEDATETIME']<ContractEndDate]
            variableDF = variableDF.groupby(['SettleDate','MARKET_FROM','MARKET_TO']).mean().reset_index()
            variableDF['ContractName'] = row['ContractName']
            variableDF['ContractStartDate'] = row['ContractStartDate']
            variableDF['ContractEndDate'] = row['ContractEndDate']
            FlowCombinedDF = FlowCombinedDF.append(variableDF)

        FlowCombinedDF = FlowCombinedDF[['SettleDate','ContractName','ContractStartDate','ContractEndDate',
                                        'MARKET_FROM','MARKET_TO','VALUE']]
        FlowCombinedDF.reset_index(drop=True,inplace=True)
    #    FlowCombinedDF.to_csv(r'LTMOContractsFlow.csv',index=False)

        #Read the existing file
        existingFlowSummary = pd.read_csv(LTMOContractsFlow,parse_dates=['SettleDate','ContractStartDate','ContractEndDate'])
        #existingFlowSummary.to_csv(ContractsFlowBackupFile,index=False)
        #Merge this run with existing summary
        combinedFlowSummary = existingFlowSummary.append(FlowCombinedDF)
        combinedFlowSummary = combinedFlowSummary.drop_duplicates(['SettleDate','ContractName','MARKET_FROM','MARKET_TO'],keep= 'last')
        print("Exporting the combined Flow Summary File")
        combinedFlowSummary.dropna(inplace=True)
        combinedFlowSummary.to_csv(LTMOContractsFlow,index=False)
        combinedFlowSummary.to_csv(LTMOContractsFlow_BI,index=False)


    # ## Download the monthly file from Summary output folder 
    for dayNo in range(startDay,daysBack):
        reportDate = datetime.date(datetime.now()) + timedelta(days=-dayNo)
        fileName = 'Daily_'+reportDate.strftime('%Y%m%d')+'*_BASE CASE_*_MonthlyReport.csv'    
        monthlyAvgFile = os.path.join(Spath, fileName)
        print('Reading the file: ',fileName)
        try:
            for file in glob(monthlyAvgFile):
                monthlyMO_output_raw = pd.read_csv(file,sep=";",parse_dates=['VALUEDATETIME'])
                print('Finished reading the file: ',fileName)
        except Exception as e:
            print('Exception occured: ',e)

        monthlyMO_output_raw = monthlyMO_output_raw.replace('\,','.',regex=True)
        if reportDate.weekday()==0:
            settledDate = reportDate + timedelta(days=-3)
        elif reportDate.weekday()==6:
            settledDate = reportDate + timedelta(days=-2)    
        else:
            settledDate = reportDate + timedelta(days=-1)   

        monthlyMO_output_raw['SettleDate'] =settledDate 
        monthlyMO_output_raw['VALUEDATETIME'] = pd.to_datetime(monthlyMO_output_raw['VALUEDATETIME'])
        monthlyMO_output_raw['SettleDate'] = pd.to_datetime(monthlyMO_output_raw['SettleDate'])

        ## Generate the contract structure data frame
        ContractStructure_raw = createContractsDF(settledDate)

        generateMOFundamentals(ContractStructure_raw, monthlyMO_output_raw)
        generateMarginals(ContractStructure_raw, monthlyMO_output_raw)
        generateFlowContracts(ContractStructure_raw, monthlyMO_output_raw)


    # ## Read the hourly data for short term outlook
    for dayNo in range(startDay,daysBack):
        reportDate = datetime.date(datetime.now()) + timedelta(days=-dayNo)
        fileName = 'Daily_'+reportDate.strftime('%Y%m%d')+'*_BASE CASE_*_HourlyReport.csv'    
        monthlyAvgFile = os.path.join(Spath, fileName)
        print('Reading the file: ',fileName)
        try:
            for file in glob(monthlyAvgFile):
                hourlyMO_output_raw = pd.read_csv(file,sep=";",parse_dates=['VALUEDATETIME'], decimal=",")
                print('Finished reading the file: ',fileName)
        except Exception as e:
            print('Exception occured: ',e)
            
    hourlyMO_output_raw = hourlyMO_output_raw.round(decimals=2)

    # Read the hourly spot_results
    fileName = os.path.join(dataFilesPath, "PricesAndFlows2.csv")
    pricesSpot =  pd.read_csv(fileName,sep=";", decimal=",")
    pricesSpot['Date'] = pd.to_datetime(pricesSpot['Date'],format="%d-%m-%Y %H:%M:%S")
    pricesSpot
    pricesSpotMelt = pricesSpot.copy()
    pricesSpotMelt= pricesSpotMelt[['Date']+ [ col for col in pricesSpotMelt.columns if 'SpotPower' in col ] ]
    pricesSpotMelt = pricesSpotMelt.melt(id_vars=['Date'], var_name='Price_ID', value_name='SpotPowerPrice')
    pricesSpotMelt['Country'] = pricesSpotMelt['Price_ID'].astype(str).str[10:12]
    pricesSpotMelt.dropna(inplace=True)
    pricesSpotMelt.drop(columns={'Price_ID'},inplace=True)
    pricesSpotMelt.rename(columns={'Date':'VALUEDATETIME'},inplace=True)
    pricesSpotMelt = pricesSpotMelt.round(decimals=2)

    hourlyMO_output = hourlyMO_output_raw.copy()

    priceCols=[]
    for col_name in hourlyMO_output.columns:
        if (('POWERPRICES_' in col_name) or ('VALUEDATETIME' in col_name)): # and ('PCTL' not in col_name):
            priceCols.append(col_name)
    MOHourlyPrices = hourlyMO_output[priceCols]
    MOHourlyPrices

    MOHourlyPrices = MOHourlyPrices.melt(id_vars=['VALUEDATETIME'], var_name='Price_ID', value_name='Value')
    MOHourlyPrices['Country'] = MOHourlyPrices['Price_ID'].astype(str).str[12:14]
    MOHourlyPrices["Country"].replace({"SP": "ES"}, inplace=True)
    MOHourlyPrices['Value']=MOHourlyPrices['Value'].astype(float)

    MeanHourlyPrices = MOHourlyPrices[~MOHourlyPrices['Price_ID'].str.contains("PCTL")].copy()
    MeanHourlyPrices.rename(columns={'Value':'POWERPRICES'},inplace=True)
    MeanHourlyPrices.drop(columns={'Price_ID'}, inplace=True)
    MeanHourlyPrices.reset_index(inplace=True, drop=True)
    MeanHourlyPrices

    def getPctlPriceDF(MOHourlyPrices, pctl):    
        PctlHourlyPrices = MOHourlyPrices[MOHourlyPrices['Price_ID'].str.contains("PCTL"+pctl)].copy()
        PctlHourlyPrices.rename(columns={'Value':'POWERPRICES_PCTL'+pctl},inplace=True)
        PctlHourlyPrices.drop(columns={'Price_ID'}, inplace=True)
        PctlHourlyPrices.reset_index(inplace=True, drop=True)
        return PctlHourlyPrices

    combinedPctlDFs =  pd.merge(left=MeanHourlyPrices, right=getPctlPriceDF(MOHourlyPrices, "10"), how='left',
                            left_on=['VALUEDATETIME','Country'], right_on=['VALUEDATETIME','Country'])

    for pctl in ["25","75","90"]:
        combinedPctlDFs =  pd.merge(left=combinedPctlDFs, right=getPctlPriceDF(MOHourlyPrices, pctl), how='left',
                                left_on=['VALUEDATETIME','Country'], right_on=['VALUEDATETIME','Country'])

    #Retain the spot prices only for the short term duration
    pricesSpotMelt = pricesSpotMelt[pricesSpotMelt['VALUEDATETIME']>=combinedPctlDFs['VALUEDATETIME'].min()]
    pricesSpotMelt.reset_index(inplace=True, drop=True)

    #Merging realized spot with forecasted
    combinedPctlDFs =  pd.merge(left=combinedPctlDFs, right=pricesSpotMelt, how='outer',
                                left_on=['VALUEDATETIME','Country'], right_on=['VALUEDATETIME','Country'])

    combinedPctlDFs

    hourlyFunda = hourlyMO_output_raw.copy()
    colsTokeep =  ['VALUEDATETIME'] + [ col for col in hourlyFunda.columns if ('WIND' in col) or ('SOLAR' in col) or
                                                ('ROR' in col) or ('CONSUMPTION' in col) or ('WASTE_BIOMASS' in col) or
                                                ('NUCLEAR' in col) or ('LIGNITE' in col) or ('_COAL' in col) or 
                                                ('BF/REF_GAS' in col) or ('PEAT' in col) or ('GASOIL' in col) or ('HSFO' in col) or
                                                ('LSFO' in col) or ('DEMAND_RESPONSE' in col) or ('LOSS_OF_LOAD' in col) or ('RESERVOIR' in col) or
                                                ('PUMP_STORAGE' in col) or ('CAES' in col) or ('_STORAGE_' in col) or ('BATTERY_LEVEL' in col)]
    gasCols = []
    for country in ['NL','FR','DE','BE']:
        gasCols.append(country+'_GAS')
        gasCols.append(country+'_CAP_GAS')
            
    colsTokeep = colsTokeep + gasCols    

    hourlyFunda = hourlyFunda[colsTokeep]
    hourlyFunda.columns = hourlyFunda.columns.astype(str).str.replace("BF/REF_GAS", "GAS")
    hourlyFunda.columns = hourlyFunda.columns.astype(str).str.replace("PEAT", "COAL")
    hourlyFunda.columns = hourlyFunda.columns.astype(str).str.replace("GASOIL", "OIL")
    hourlyFunda.columns = hourlyFunda.columns.astype(str).str.replace("HSFO", "OIL")
    hourlyFunda.columns = hourlyFunda.columns.astype(str).str.replace("LSFO", "OIL")
    hourlyFunda.columns = hourlyFunda.columns.astype(str).str.replace("WASTE_BIOMASS", "BIOMASS")
    hourlyFunda.columns = hourlyFunda.columns.astype(str).str.replace("DEMAND_RESPONSE", "DEMAND RESPONSE")
    hourlyFunda.columns = hourlyFunda.columns.astype(str).str.replace("LOSS_OF_LOAD", "DEMAND RESPONSE")
    hourlyFunda.columns = hourlyFunda.columns.astype(str).str.replace("ROR", "HYDRO")
    hourlyFunda.columns = hourlyFunda.columns.astype(str).str.replace("RESERVOIR", "HYDRO")
    hourlyFunda.columns = hourlyFunda.columns.astype(str).str.replace("PUMP_STORAGE", "HYDRO")
    hourlyFunda.columns = hourlyFunda.columns.astype(str).str.replace("CAES", "BATTERY")
    hourlyFunda.columns = hourlyFunda.columns.astype(str).str.replace("_STORAGE_", "_BATTERY_")
    hourlyFunda.columns = hourlyFunda.columns.astype(str).str.replace("BATTERY_LEVEL", "BATTERY")

    temp_hourlyfunda = hourlyFunda.iloc[:,1:]
    temp_hourlyfunda = temp_hourlyfunda.groupby(level = 0, axis = 1).sum()
    temp_hourlyfunda['VALUEDATETIME'] = hourlyFunda['VALUEDATETIME']
    hourlyFunda = temp_hourlyfunda

    hourlyFunda = hourlyFunda.melt(id_vars=['VALUEDATETIME'], var_name='Fundamental_ID', value_name='VALUE_MW')
    hourlyFunda['Country'] = hourlyFunda['Fundamental_ID'].astype(str).str[0:2]
    hourlyFunda['Fundamental_ID'] = hourlyFunda['Fundamental_ID'].astype(str).str[3:]

    hourlyFunda = hourlyFunda.pivot_table(index=['VALUEDATETIME','Country'], columns='Fundamental_ID', values="VALUE_MW")
    hourlyFunda = hourlyFunda.reset_index()
    hourlyFunda.columns.name = None

    hourlyFunda = hourlyFunda.rename(columns={col: col+'_MW' 
                            for col in hourlyFunda.columns if col not in ['VALUEDATETIME','Country']})
    hourlyFunda

    combinedPriceFunda =  pd.merge(left=combinedPctlDFs, right=hourlyFunda, how='left',
                            left_on=['VALUEDATETIME','Country'], right_on=['VALUEDATETIME','Country'])
    combinedPriceFunda.to_csv(STHourlyOutlook,index=False)
    combinedPriceFunda.to_csv(STHourlyOutlook_BI,index=False)
    combinedPriceFunda

