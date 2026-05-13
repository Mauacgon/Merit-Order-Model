import pandas as pd
import os
import time
import shutil
import pytz
import datetime

dbutils.widgets.text("STLocation", "") #dummy
STLocation   = dbutils.widgets.get("STLocation") #get param from datafactory
if STLocation == "": STLocation = r'/dbfs/mnt/silver/MOM/Short-Term/Model Outputs/'

dbutils.widgets.text("ArchiveLocation", "") #dummy
ArchiveLocation   = dbutils.widgets.get("ArchiveLocation") #get param from datafactory
if ArchiveLocation == "": ArchiveLocation = r'/dbfs/mnt/silver/MOM/Short-Term/Model Outputs/Archive/'

dbutils.widgets.text("SaveLocation", "") #dummy
SaveLocation   = dbutils.widgets.get("SaveLocation") #get param from datafactory
if SaveLocation == "": SaveLocation = r'/dbfs/mnt/silver/MOM/Short-Term/Model Outputs/LastShortTermForecast/'

dbutils.widgets.text("WeatherModel", "") #dummy
w_model   = dbutils.widgets.get("WeatherModel") #get param from datafactory
if w_model == "": w_model = 'EC OP'
#weather_model = ['EC OP', 'EC ENS', 'GFS OP', 'GFS ENS', 'MAGMA']

dbutils.widgets.text("GateClosureRun", "") #dummy
GateClosureRun   = dbutils.widgets.get("GateClosureRun") #get param from datafactory
# if GateClosureRun == "": 
#     GateClosureRun = False
# else:
#     GateClosureRun = bool(GateClosureRun.lower())
GateClosureRun = GateClosureRun.lower() == 'true'

GateClosureRun_Location = r'/dbfs/mnt/silver/MOM/Short-Term/Model Outputs/GateClosureRuns/'

st_output_files = [f for f in os.listdir(STLocation) if f[-4:] =='.csv']
dataframe_list = []
    
hourly_filename                 = [file for file in st_output_files if w_model in file and '_HourlyOutput.csv' in file]
daily_filename                  = [file for file in st_output_files if w_model in file and '_DailyOutput.csv' in file]
    
hourly_namesplit                = hourly_filename[0].split('_')
RunDate_utc                     = time.strftime("%d-%m-%Y %H:%M:%S",time.localtime(os.path.getctime(STLocation + '/'+ hourly_filename[0])))
utc_dt                          = datetime.datetime.strptime(RunDate_utc, '%d-%m-%Y %H:%M:%S')
utc_dt                          = pytz.utc.localize(utc_dt)

#Convert the UTC to CET now... 
cet_dt                          = utc_dt.astimezone(pytz.timezone('CET'))
RunDate                         = cet_dt.strftime('%d-%m-%Y %H:%M:%S')

df_current_hourly               = pd.read_csv(STLocation + '/'+ hourly_filename[0], delimiter =';', index_col = False)
df_current_daily                = pd.read_csv(STLocation + '/'+ daily_filename[0], delimiter =';')

#if ensemble...     
if 'ENS' in w_model:
    df_ens                                  = df_current_hourly.copy()
    df_current_daily.VALUEDATETIME          = pd.to_datetime(df_current_daily.VALUEDATETIME, format = '%Y-%m-%d %H:%M')
    df_current_daily                        = df_current_daily.groupby(df_current_daily.VALUEDATETIME).mean()
    df_current_daily.reset_index(inplace=True)
    df_ens.VALUEDATETIME                    = pd.to_datetime(df_ens.VALUEDATETIME, format = '%Y-%m-%d %H:%M')
    df_ens                                  = df_ens.groupby(df_ens.VALUEDATETIME).mean()
    df_ens.reset_index(inplace = True)
    POWERPRICES_COUNTRIES_ENS               = [col for col in df_ens.columns if 'POWERPRICES_' in col]
    modelled_countries_ens                  = [col[-2:] for col in POWERPRICES_COUNTRIES_ENS]  
    
    for curr_country_ens in ['NL','DE',"FR","BE"]:
        percentile_10 = df_current_hourly.groupby('VALUEDATETIME')['POWERPRICES_' + f'{curr_country_ens}'].quantile(0.1).reset_index()
        percentile_90 = df_current_hourly.groupby('VALUEDATETIME')['POWERPRICES_' + f'{curr_country_ens}'].quantile(0.9).reset_index()
        df_ens['POWERPRICES_' + f'{curr_country_ens}' + '_PCTL10'] = percentile_10['POWERPRICES_' + f'{curr_country_ens}']
        df_ens['POWERPRICES_' + f'{curr_country_ens}' + '_PCTL90'] = percentile_90['POWERPRICES_' + f'{curr_country_ens}']
    
    df_current_hourly = df_ens

#Columns needed from the daily file...
cols_needed = ['VALUEDATETIME','EURDOL', 'COAL', 'GAS', 'CARBON']
df_current_hourly           = df_current_hourly.set_index('VALUEDATETIME').join(df_current_daily[cols_needed].set_index('VALUEDATETIME')).reset_index()

df_current_hourly.ffill(inplace = True)
    
#Creating the columns... 
df_current_hourly.insert(0,'RunDate', RunDate)
df_current_hourly.insert(1,'Case', w_model)
df_current_hourly.insert(2,'CaseTypeDate', hourly_namesplit[3])
df_current_hourly.insert(3,'RemitFile', hourly_namesplit[4])
df_current_hourly.insert(4,'PriceFile', hourly_namesplit[5])

#Creating percentile columns...
POWERPRICES_COUNTRIES       = [col for col in df_current_hourly.columns if 'POWERPRICES_' in col]
modelled_countries          = [col[-2:] for col in POWERPRICES_COUNTRIES]

for curr_country in ['NL','DE',"FR","BE"]:
    if 'ENS' not in w_model:        
        df_current_hourly['POWERPRICES_' + f'{curr_country}' + '_PCTL10'] = df_current_hourly['POWERPRICES_' + f'{curr_country}']
        df_current_hourly['POWERPRICES_' + f'{curr_country}' + '_PCTL90'] = df_current_hourly['POWERPRICES_' + f'{curr_country}']

df_current_hourly.drop(columns = ['SIMULATIONID', 'ClusterID'], inplace = True)    
dataframe_list.append(df_current_hourly)
          
final_df = pd.concat(dataframe_list, axis =0)
#final_df = final_df[st_cols]

#Read the last updated table...
last_table = pd.read_csv(SaveLocation + 'ST_Cleaned_Data.csv')
last_table = last_table[~last_table['Case'].isin(final_df['Case'])]
last_table = last_table.append(final_df, ignore_index = True)

last_table.to_csv(SaveLocation +'ST_Cleaned_Data.csv',index =False)

#Move all the files to archive after the ST dashboard data is ready...
if GateClosureRun:
    for st_file in st_output_files:
        if w_model in st_file:    
            shutil.move(os.path.join(STLocation,st_file), os.path.join(GateClosureRun_Location, st_file))   
else:
    for st_file in st_output_files:
        if w_model in st_file:
            shutil.move(os.path.join(STLocation,st_file), os.path.join(ArchiveLocation, st_file))

