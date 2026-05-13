import pandas as pd 
import datetime
import os
import xlrd
import datetime as dt

def read_date(date):
    return xlrd.xldate.xldate_as_datetime(date, 0)

inputsFrom = 'CLOUD' #Specify whether working in the CLOUD or LOCAL

#Accepting the parameters from the cloud...
if inputsFrom == 'CLOUD':

    if os.getenv('DATABRICKS_RUNTIME_VERSION') is not None:
        dbutils.widgets.text("cloudLocation", "") #dummy
        cloudLocation   = dbutils.widgets.get("cloudLocation") #get param from datafactory
        if cloudLocation == "": cloudLocation = r'/dbfs/mnt/silver/MOM/Prod_Base Case/'

        dbutils.widgets.text("shortFolderString", "") #Algin with datafactory
        fileDir         = dbutils.widgets.get("shortFolderString") #get param from datafactory
        if fileDir == "": fileDir       = r'2025/04/25/20250428002025'
        rundatetime = fileDir.split('/')[-1][:-2] #cutoff the seconds to match current filestructure

        dbutils.widgets.text("scenarioName", "") #Algin with datafactory
        scenarioName         = dbutils.widgets.get("scenarioName") #get param from datafactory
        if scenarioName == "": scenarioName       = 'Base Case' 
        print(f'The scenrio name is: {scenarioName}')  

        dbutils.widgets.text("TrainingSize", "") #Algin with datafactory
        TrainingSize         = dbutils.widgets.get("TrainingSize") #get param from datafactory
        if TrainingSize == "": TrainingSize       = 90 

    else:
        cloudLocation = r'/dbfs/mnt/silver/MOM/Prod_Base Case/'
        fileDir = r'2025/04/25/20250428002025'
        rundatetime = fileDir.split('/')[-1][:-2]
        scenarioName = 'Base Case'
        TrainingSize = 90

    #Assigning the locations for the files...
    res_loc = cloudLocation + fileDir + '/Model Inputs/Scenario Settings/Daily/BASE CASE/ResLoadData.csv'
    PF_loc = "/dbfs/mnt/silver/DATA_INGESTION/cleaned_data/ENTSOE/Prices_and_Flows/Prices.csv"
    DG_fuels = cloudLocation + fileDir + '/Model Inputs/Scenario Settings/Daily/BASE CASE/FuelPrices.csv'
    MOExport = cloudLocation + fileDir + '/Model Outputs/' + scenarioName
    new_train_loc = cloudLocation + fileDir + '/Model Outputs/' + scenarioName + '/Summary Outputs/XGBoost_Training_Set_AllCountries.csv'

else:
    #Assigning the locations for the files...
    TrainingSize       = 600
    res_loc = 'C:/Merit Order Operational - Python/Python/Model Inputs/Local/ResLoadData.csv'
    PF_loc = 'C:/Merit Order Operational - Python/Python/Model Inputs/Local/PricesAndFlows2.csv'
    DG_fuels = 'C:/Merit Order Operational - Python/Python//Model Inputs/Scenario Settings/Daily/Base Case/FuelPrices.csv'
    MOExport = 'C:/Merit Order Operational - Python/Python/Model Outputs/Base Case'
    new_train_loc = 'C:/Merit Order Operational - Python/Python/Model Outputs/Base Case/XGBoost_Training_Set_AllCountries.csv'

#Choosing the dates for the training set... 
# What is today's date? 
today = datetime.date.today()    
start_date = today - datetime.timedelta(days = int(TrainingSize)) #Just change the 'days = ' to change the size of the training set. 
start =  str(start_date) + ' 23:00:00'

# Last day of the training set...
end_date = today# - datetime.timedelta(days = 1)
end = str(end_date) + ' 23:00:00' 

#Reading one of the hourly output files to get the past days and update the training set for the model... 
Output_filename = [file for file in os.listdir(MOExport) if '_HourlyOutput' in file and 'BASE CASE' in file]
Output_filename = max(Output_filename)
df_train = pd.read_csv(MOExport + '/' + Output_filename, delimiter = ';') 
df_train['VALUEDATETIME'] = pd.to_datetime(df_train['VALUEDATETIME'], format = '%Y-%m-%d %H:%M:%S')
df_train = df_train.loc[df_train['VALUEDATETIME'] > start]       
df_train = df_train.loc[df_train['VALUEDATETIME'] < end]

#Changing the dates into features for the model... 
column_1 = df_train.iloc[:,0]
df_dates = pd.DataFrame({"year": column_1.dt.year,
              "month": column_1.dt.month,
              "day": column_1.dt.day,
              "hour": column_1.dt.hour,
              "dayofyear": column_1.dt.dayofyear,
              "dayofweek": column_1.dt.dayofweek,
             })
df_train = pd.concat([df_dates,df_train], axis = 1)
week_end = []
peak_offpeak = []
for item in df_train['dayofweek']:
    if item == 5 or item == 6:
        week_end.append(1)
    else:
        week_end.append(0)
  
for hour in df_train['hour']:
    if hour < 7 or hour > 19:
        peak_offpeak.append(0)
    else:
        peak_offpeak.append(1)
  
df_train.insert(6, 'Weekday_Weekend', week_end)
df_train.insert(7,'peak_offpeak', peak_offpeak)
del df_train['VALUEDATETIME']

# Collecting the temperature data from Resload.csv for the relevant dates...  
df_temp = pd.read_csv (res_loc, delimiter = ';', usecols = ['Date', 'Temp_NL', 'Temp_DE', 'Temp_FR', 'Temp_BE'], decimal = ',')
df_datesplit = df_temp['Date'].str.split(" ", expand = True)
df_datesplit[1] = df_datesplit[1].map(str)
df_datesplit.replace(to_replace = 'None', value='00:00:00', inplace = True)
df_temp.insert(0, 'VALUEDATETIME', df_datesplit[0] + ' ' + df_datesplit[1], allow_duplicates = False)
df_temp['VALUEDATETIME'] = pd.to_datetime(df_temp['VALUEDATETIME'], format = '%d-%m-%Y %H:%M:%S') 
df_temp = df_temp.loc[df_temp['VALUEDATETIME'] > start]       
df_temp = df_temp.loc[df_temp['VALUEDATETIME'] < end]

# Collecting the powerprices from PricesandFlows2.csv for the relevant dates...
df_prices = pd.read_csv(PF_loc, delimiter = ';', usecols = ['DateTime', 'SpotPower_NL', 'SpotPower_DE','SpotPower_FR', 'SpotPower_BE'], decimal = ',')
df_prices.index = pd.to_datetime(df_prices.DateTime, format = '%d-%m-%Y %H:%M:%S')   
df_prices = df_prices[df_prices.index > start]
df_prices = df_prices[df_prices.index < end]

#Calculating the necessary spreads to use it as a feature for forecasting the prices...
df_train.insert(8, 'DE_FR_SPREAD', df_train['POWERPRICES_DE'] - df_train['POWERPRICES_FR'], allow_duplicates = False)
df_train.insert(9, 'BE_NL_SPREAD', df_train['POWERPRICES_BE'] - df_train['POWERPRICES_NL'], allow_duplicates = False)
df_train.insert(10, 'DE_NL_SPREAD', df_train['POWERPRICES_DE'] - df_train['POWERPRICES_NL'], allow_duplicates = False)
df_train.insert(11, 'DE_RESLOAD', df_train['DE_CONSUMPTION'] - df_train['DE_SOLAR'] - df_train['DE_ONSHORE_WIND'], allow_duplicates = False)
#df_train.insert(12, 'DK_RESLOAD', df_train['DK_CONSUMPTION'] - df_train['DK_SOLAR'] - df_train['DK_ONSHORE_WIND'], allow_duplicates = False)

#Concatinating the temperature and prices to the training set...
df_train = pd.concat([df_temp.reset_index(drop = True),df_train.reset_index(drop = True),df_prices.reset_index(drop = True)], axis = 1)
df_train = df_train.loc[:,~df_train.columns.duplicated()]

#Collecting the Gas and CO2 prices from the FuelPrices.csv... 
df_DG = pd.read_csv(DG_fuels, delimiter = ';', usecols = ['Date', 'TTF', 'EUA'], decimal = ',')
df_DG['Date'] = pd.to_datetime(df_DG['Date'].apply(read_date), errors = 'coerce')

df_train.dropna(inplace = True, axis =0)

#Save the training set only if the dataframe doesn't contain any NAN values... 
if df_train.isnull().sum().sum() == 0:
  
  print("Update done without any NANs !!!")
  
  df_train.Date = df_train.Date.astype('datetime64[ns]')
  df_DG.Date = df_DG.Date.astype('datetime64[ns]')
  df_train = pd.merge(df_train, df_DG, left_on='Date' , right_on='Date', how='left')
  df_train.fillna(method='ffill', inplace = True)

  df_train.insert(0, 'GAS', df_train['TTF'], allow_duplicates = False)
  df_train.insert(0, 'CARBON', df_train['EUA'], allow_duplicates = False)
  df_train = df_train.iloc[:,:-2]

  # Remove the date where the prices are missing...   
  df_train = df_train[df_train['VALUEDATETIME'].dt.strftime('%Y-%m-%d') != "2025-04-19"]
  df_train = df_train[df_train['VALUEDATETIME'].dt.strftime('%Y-%m-%d') != "2025-04-20"]  
    

  df_train.to_csv(new_train_loc)
  df_train.to_csv('/dbfs/mnt/silver/MOM/Short-Term/Model Inputs/XGBoost_Training_Set_AllCountries.csv')