import pandas as pd 
import datetime
import os 
from datetime import date, timedelta
from pytz import timezone

def MOM_ENTSOE(cloudLocation,fileDir,scenarioName):

    # Locations of the files #
    PF_loc =  os.path.join(cloudLocation,fileDir,'Model Inputs/Scenario Settings/Daily', scenarioName.upper(), 'PricesAndFlows2.csv')
    GEN_loc = os.path.join(cloudLocation,fileDir,'Model Inputs/Scenario Settings/Daily', scenarioName.upper(), 'Actual_AggregatedGenerationPerType_PBI.csv')
    MOExport = os.path.join(cloudLocation,fileDir,'Model Outputs', scenarioName,'Summary Outputs')
    outputFolder = os.path.join(cloudLocation,'Trading Signals')
    outputFolder_BI = os.path.join(cloudLocation,fileDir,'Model Outputs', scenarioName, 'BI Outputs')

    ############################################## Cleaning the column names of the MOM output for Generation ################################################################### 

    # Reading the Individual sim file output of the MOM... 
    Output_filename = [file for file in os.listdir(MOExport) if '_HourlyReport' in file]
    Output_filename = max(Output_filename)

    ##########################################################################################################################################################################
    #nCountries = 4*34 #Change the number 4 according to the number countries in the exports...      

    #nFlows_Start = 19 #Change these values according number outputs exported in the MOM... 
    #nFlows_End = 68 
    ##########################################################################################################################################################################

    df_MOM = pd.read_csv(MOExport + '/' + Output_filename, delimiter = ';',decimal =',', thousands ='.') 
    df_MOM['VALUEDATETIME'] = pd.to_datetime(df_MOM['VALUEDATETIME'], format = '%Y-%m-%d %H:%M:%S')

    df_MOM = df_MOM.add_suffix('_MOM')
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("BF/REF_GAS", "GAS")
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("PEAT", "COAL")
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("GASOIL", "OIL")
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("HSFO", "OIL")
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("LSFO", "OIL")
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("BIOMASS", "BIOMASS")
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("WASTE_BIOMASS", "BIOMASS")
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("DEMAND_RESPONSE", "DEMAND RESPONSE")
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("LOSS_OF_LOAD", "DEMAND RESPONSE")
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("POWER_TO_GAS", "P2G")
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("NON_Fosil", "OTHER")
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("ROR", "HYDRO")
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("RESERVOIR", "HYDRO")
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("PUMP_STORAGE", "HYDRO")
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("ONSHORE_WIND", "ONSHORE WIND")
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("OFFSHORE_WIND", "OFFSHORE WIND")
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("CAES", "BATTERY")
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("_STORAGE_", "_BATTERY_")
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("BATTERY_LEVEL", "BATTERY")
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("VALUEDATETIME_MOM", "VALUEDATETIME_cet")

    df_MOM_temp = df_MOM.iloc[:,1:]
    df_MOM_temp = df_MOM_temp.groupby(level = 0, axis = 1).sum()
    df_MOM_temp['VALUEDATETIME_cet'] = df_MOM['VALUEDATETIME_cet']
    df_MOM = df_MOM_temp

    #Dropping Intraday and other irrelevant columns... 
    df_MOM = df_MOM[df_MOM.columns.drop(list(df_MOM.filter(regex='_CHP')))]
    df_MOM = df_MOM[df_MOM.columns.drop(list(df_MOM.filter(regex='COMMITED')))]
    df_MOM = df_MOM[df_MOM.columns.drop(list(df_MOM.filter(regex='EV_Demand')))]
    df_MOM = df_MOM[df_MOM.columns.drop(list(df_MOM.filter(regex='HP_Demand')))]
    df_MOM = df_MOM[df_MOM.columns.drop(list(df_MOM.filter(regex='IDPRICES')))]
    df_MOM = df_MOM[df_MOM.columns.drop(list(df_MOM.filter(regex='_CAP_')))]

    #Recopying the Flows columns... 
    cols_to_copy = []
    cols_rename = []
    for cols in df_MOM.columns:    
        if ('FLOW_' in cols) and ('_MOM' in cols):        
            cols_to_copy.append(cols)
            cols_rename.append('FLOW_' + cols[7:9] + cols[5:7] + '_MOM')
            
    #Adding a copy of the flows...
    df_flows_temp = df_MOM[cols_to_copy]
    df_flows_temp = df_flows_temp.iloc[:,:]*-1
    df_flows_temp.columns = cols_rename

    #Joining the duplicate flows i.e. the flows in the opposite direction to the main dataframe... 
    df_MOM = df_MOM.join(df_flows_temp, lsuffix='_caller', rsuffix='_other')

    #Formatting the Generation data from ENTSOE.... 
    df_ENTSOE = pd.read_csv(GEN_loc, delimiter=',')
    df_ENTSOE['VALUEDATETIME'] = pd.to_datetime(df_ENTSOE['VALUEDATETIME'], format = '%Y-%m-%d %H:%M:%S')
    df_ENTSOE['VALUEDATETIME'] = pd.to_datetime(df_ENTSOE['VALUEDATETIME']).dt.tz_localize('utc')
    df_ENTSOE['VALUEDATETIME_cet'] = df_ENTSOE.apply(lambda x: x['VALUEDATETIME'].tz_convert('cet'), axis = 1)

    df_ENTSOE = df_ENTSOE.add_suffix('_ENTSOE')
    df_ENTSOE.columns = df_ENTSOE.columns.astype(str).str.replace("OFFSHORE_WIND", "OFFSHORE WIND")
    df_ENTSOE.columns = df_ENTSOE.columns.astype(str).str.replace("ONSHORE_WIND", "ONSHORE WIND")
    df_ENTSOE.columns = df_ENTSOE.columns.astype(str).str.replace("PUMP_STORAGE", "HYDRO")
    df_ENTSOE.columns = df_ENTSOE.columns.astype(str).str.replace("ROR", "HYDRO")
    df_ENTSOE.columns = df_ENTSOE.columns.astype(str).str.replace("RESERVOIR", "HYDRO")
    df_ENTSOE.columns = df_ENTSOE.columns.astype(str).str.replace("WASTE_BIOMASS", "BIOMASS")
    df_ENTSOE.columns = df_ENTSOE.columns.astype(str).str.replace("OTHER RES", "OTHER")
    df_ENTSOE.columns = df_ENTSOE.columns.astype(str).str.replace("VALUEDATETIME_ENTSOE", "VALUEDATETIME")
    df_ENTSOE.columns = df_ENTSOE.columns.astype(str).str.replace("VALUEDATETIME_cet_ENTSOE", "VALUEDATETIME_cet")

    df_ENTSOE['VALUEDATETIME_cet'] = df_ENTSOE['VALUEDATETIME_cet'].apply(lambda d: d.replace(tzinfo=None))
    df_ENTSOE['VALUEDATETIME'] = df_ENTSOE['VALUEDATETIME'].apply(lambda d: d.replace(tzinfo=None))
    df_ENTSOE.drop(columns =['VALUEDATETIME'],axis = 1, inplace = True)
    df_ENTSOE['VALUEDATETIME_cet'] = pd.to_datetime(df_ENTSOE['VALUEDATETIME_cet'], format = '%Y-%m-%d %H:%M:%S')

    df_ENTSOE_temp = df_ENTSOE.iloc[:,:-1]
    df_ENTSOE_temp = df_ENTSOE_temp.groupby(level = 0, axis = 1).sum()

    df_ENTSOE_temp['VALUEDATETIME_cet'] = df_ENTSOE['VALUEDATETIME_cet']
    df_ENTSOE = df_ENTSOE_temp

    df_merged_gen = pd.merge(df_MOM, df_ENTSOE, how = 'left', on = ['VALUEDATETIME_cet'])

    cols_to_save = []
    for cols in df_merged_gen.columns:
        if cols[2] == '_' and '_CAP_' not in cols:
            cols_to_save.append(cols)
    cols_to_save.append('VALUEDATETIME_cet')
    df_merged_gen = df_merged_gen[cols_to_save]

    df_merged_gen.columns = df_merged_gen.columns.astype(str).str.replace("VALUEDATETIME_cet", "VALUEDATETIME")
    df_merged_gen.to_csv(outputFolder + '\ENTSOE_vs_MOM_Generation_PBI.csv')
    df_merged_gen.to_csv(outputFolder_BI + '\ENTSOE_vs_MOM_Generation_PBI.csv')

    ############################################## End of Generation data ################################################################### 

    # reading the actual flows from prices and flows csv #
    df_PF = pd.read_csv(PF_loc, delimiter = ';', decimal = ',') 

    #Dropping the spot prices... 
    df_PF = df_PF[df_PF.columns.drop(list(df_PF.filter(regex='SpotPower')))]

    #Changing the column names...
    df_PF = df_PF.add_suffix('_ACTUAL')
    df_PF.columns = df_PF.columns.astype(str).str.replace("Date_ACTUAL", "VALUEDATETIME_cet")
    df_PF.columns = df_PF.columns.astype(str).str.replace("Import_", "Export_")
    df_PF.index = pd.to_datetime(df_PF['VALUEDATETIME_cet'], format = '%d-%m-%Y %H:%M:%S')
    df_PF = df_PF.iloc[:,1:]*-1
    df_PF = df_PF.fillna(0)
    df_PF['VALUEDATETIME_cet'] = df_PF.index
    df_PF.reset_index(drop=True, inplace=True)

    #Recopying the Flows columns... 
    cols_to_copy = []
    cols_rename = []

    for cols in df_PF.columns:    
        if ('Export_' in cols):   
            cols_to_copy.append(cols)
            cols_rename.append('Export_' + cols[9:11] + cols[7:9] + '_ACTUAL')

    #Adding a copy of the flows...
    df_flows_temp = df_PF[cols_to_copy]
    df_flows_temp = df_flows_temp.iloc[:,:]*-1
    df_flows_temp.columns = cols_rename

    #Joining the duplicate flows i.e. the flows in the opposite direction to the main dataframe... 
    df_PF = df_PF.join(df_flows_temp, lsuffix='_caller', rsuffix='_other')

    #Changing the column names in PF_MOM dataframe....
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("FLOW_", "Export_")
    df_MOM = df_MOM.fillna(0)
    df_MOM['VALUEDATETIME_cet'] = pd.to_datetime(df_MOM['VALUEDATETIME_cet'], format = '%Y-%m-%d %H:%M:%S')
    df_MOM.columns = df_MOM.columns.astype(str).str.replace("VALUEDATETIME_MOM", "VALUEDATETIME_cet")

    df_merged_PF = df_PF.merge(df_MOM, how = 'outer', on = ['VALUEDATETIME_cet'])
    #df_merged_PF = df_merged_PF.fillna(0)

    today = date.today() - timedelta(days =14)
    end =  str(today) + ' 23:00:00'     
    df_merged_PF = df_merged_PF.loc[df_merged_PF['VALUEDATETIME_cet'] > end]

    cols_to_save = []
    for cols in df_merged_PF.columns:
        if 'Export_' in cols or 'EXO' in cols:
            cols_to_save.append(cols)
    cols_to_save.append('VALUEDATETIME_cet')
    df_merged_PF = df_merged_PF[cols_to_save]

    df_merged_PF.columns = df_merged_PF.columns.astype(str).str.replace("VALUEDATETIME_cet", "VALUEDATETIME")
    df_merged_PF.to_csv(outputFolder + '\Actual_vs_MOM_Flows_PBI.csv')
    df_merged_PF.to_csv(outputFolder_BI + '\Actual_vs_MOM_Flows_PBI.csv')

