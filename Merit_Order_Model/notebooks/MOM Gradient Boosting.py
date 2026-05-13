# -*- coding: utf-8 -*-
"""
Created on Mon Jun 17 10:42:52 2024

@author: Niranjan
"""

import xgboost
import pandas as pd
from datetime import datetime
import os
import pytz, time
import shap
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import uniform, randint
from sklearn.model_selection import RandomizedSearchCV

#Countries modelled... 
Countries = ['NL', 'DE', 'FR', 'BE']#, 'GB', 'NO', 'IT','ES', 'DK','SE', 'CZ', 'AT', 'CH']

inputsFrom = 'CLOUD' # CLOUD or LOCAL

########################################################################################################################################################
# Tuning the hyper parameters for the regresion model...

def tune_hyperparameters(X_train,y_train):

    regressor = xgboost.XGBRegressor()
    booster = ['gbtree','gblinear']
    base_score = [0.25,0.5,0.75,1]
    
    # Hyper parameter Optimmization...
    n_estimators = [100, 150, 200, 250, 300]
    max_depth = [2, 3, 5, 10, 15]
    booster = ['gbtree','gblinear']
    learning_rate = [0.05,0.1,0.15,0.20]
    min_child_weight = [1,2,3,4]
    
    # Defining the grid of hyperparameters to search...
    #hyperparameter_grid = {
    #    'n_estimators': n_estimators,
    #    'max_depth':max_depth,
    #    'learning_rate':learning_rate,
    #    'min_child_weight':min_child_weight,
    #    'booster':booster,
    #    'base_score':base_score
    #    }
    
    # Setting up the random search with 4-fold cross validation...    
    random_cv = RandomizedSearchCV(estimator=regressor,
                param_distributions=hyperparameter_grid,
                cv=5, n_iter=50,
                scoring = 'neg_mean_absolute_error',n_jobs = 4,
                verbose = 5, 
                return_train_score = True,
                random_state=42)
    
    random_cv.fit(X_train,y_train)                  #Change the name of train set for each country when you do the tuning... 
    
    random_cv.best_estimator_

def tune_quantile_hyperparameters(X, y, quantile_alpha=0.01):
    # Define the parameter distributions
    
    #param_distributions = {
       #'learning_rate': uniform(0.01, 0.02),  # Narrower range
       #'max_depth': randint(2, 7),  # Slightly narrower range
       #'n_estimators': randint(50, 300),  # Narrower range
       #'subsample': uniform(0.3, 0.8),  # Slightly higher minimum value
       #'colsample_bytree': uniform(0.5, 1.0),  # Slightly higher minimum value
       #'min_child_weight': randint(1, 5),  # Slightly narrower range
      # 'reg_alpha': uniform(0, 5),  # Narrow range
     #  'reg_lambda': uniform(0, 5),  # Narrow range
     #  'colsample_bynode': uniform(0.5, 1.0),  # Slightly higher minimum value
    #   'colsample_bylevel': uniform(0.5, 1.0),  # Slightly higher minimum value
   #}
    
    
    #base_score = [0.25,0.5,0.75,1]
    
    # Hyper parameter Optimmization...
    learning_rate       = [0.01, 0.1, 0.15, 0.20]
    max_depth           = [1, 2]
    n_estimators        = [300, 325, 350, 400, 425, 450, 475, 500, 575, 625]    
    subsample           = [0.6, 0.8, 1]
    colsample_bytree    = [0.6, 0.8, 1]
    min_child_weight    = [1, 2, 3, 4, 5]
    reg_alpha           = [0, 1, 2, 3, 4]
    reg_lambda          = [0, 1, 2, 3, 4]
    colsample_bynode    = [0.6, 0.8, 1]
    colsample_bylevel   = [0.6, 0.8, 1]
    
    
    #hyperparameter_grid = {
    #    'n_estimators': n_estimators,
    #    'max_depth':max_depth,
    #    'learning_rate':learning_rate,
    #   'subsample': subsample,
    #    'colsample_bytree': colsample_bytree,
    #    "reg_lambda": reg_lambda,
    #    'reg_alpha': reg_alpha,
    #    'colsample_bynode': colsample_bynode,
    #    'colsample_bylevel': colsample_bylevel,
    #    'min_child_weight':min_child_weight
        
    #    }
      
    
    # Initialize the XGBoost regressor with quantile objective
    model = xgboost.XGBRegressor(objective='reg:quantileerror', booster ='gbtree', quantile_alpha=0.5)
    
    # Setup the RandomizedSearchCV
    random_search = RandomizedSearchCV(
        estimator=model,
        param_distributions=hyperparameter_grid,
        n_iter=100,  # Number of parameter settings that are sampled
        scoring='neg_mean_absolute_error',  # Scoring metric
        cv=5,  # Number of cross-validation folds
        verbose=5,  # Print progress messages to stdout
        n_jobs=-1,  # Use all available CPUs
        random_state=42,  # For reproducibility
        return_train_score=True,
    )
    
    # Fit the random search model
    random_search.fit(X, y)
    
    # Output the best parameters
    print("Best parameters found: ", random_search.best_params_)
    return random_search.best_estimator_

########################################################################################################################################################
# Tuned regressors for the modelled countries...
def Tuned_XGB_QuantileRegressors(alpha, country = 'NL'):
    
    # Tuned models...    
    if country == 'NL':
        if alpha == 0.01:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=0.6, 
                                                      colsample_bynode=0.6, colsample_bytree=1, learning_rate=0.3,                 
                                                      max_depth=2, min_child_weight=3,
                                                      n_estimators=650, objective='reg:quantileerror',quantile_alpha=alpha)    
        if alpha == 0.26:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=0.6, 
                                                      colsample_bynode=0.8, colsample_bytree=1, learning_rate=0.2,                 
                                                      max_depth=2, min_child_weight=2,
                                                      n_estimators=650, objective='reg:quantileerror',quantile_alpha=alpha)      
        if alpha == 0.5:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=0.6, 
                                                      colsample_bynode=0.8, colsample_bytree=0.8, learning_rate=0.1,                 
                                                      max_depth=2, min_child_weight=3,
                                                      n_estimators=650, objective='reg:quantileerror',quantile_alpha=alpha)      
        if alpha == 0.74:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=0.6, 
                                                      colsample_bynode=0.8, colsample_bytree=0.8, learning_rate=0.1,                 
                                                      max_depth=2, min_child_weight=3,
                                                      n_estimators=650, objective='reg:quantileerror',quantile_alpha=alpha)      
        if alpha == 0.99:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=0.6, 
                                                      colsample_bynode=0.6, colsample_bytree=1, learning_rate=0.3,                 
                                                      max_depth=2, min_child_weight=3,
                                                      n_estimators=650, objective='reg:quantileerror',quantile_alpha=alpha)     
         
    if country == 'DE':
        if alpha == 0.01:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=0.6, 
                                                      colsample_bynode=0.6, colsample_bytree=1, learning_rate=0.2,                 
                                                      max_depth=2, min_child_weight=2,
                                                      n_estimators=475, objective='reg:quantileerror',quantile_alpha=alpha)    
        if alpha == 0.26:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=0.6, 
                                                      colsample_bynode=1, colsample_bytree=0.8, learning_rate=0.2,                 
                                                      max_depth=2, min_child_weight=5,
                                                      n_estimators=450, objective='reg:quantileerror',quantile_alpha=alpha)      
        if alpha == 0.5:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=1, 
                                                      colsample_bynode=0.8, colsample_bytree=0.6, learning_rate=0.1,                 
                                                      max_depth=2, min_child_weight=4,
                                                      n_estimators=575, objective='reg:quantileerror',quantile_alpha=alpha)      
        if alpha == 0.74:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=0.8, 
                                                      colsample_bynode=1, colsample_bytree=1, learning_rate=0.1,                 
                                                      max_depth=2, min_child_weight=1,
                                                      n_estimators=350, objective='reg:quantileerror',quantile_alpha=alpha)      
        if alpha == 0.99:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=1, 
                                                      colsample_bynode=0.8, colsample_bytree=1, learning_rate=0.2,                 
                                                      max_depth=2, min_child_weight=3,
                                                      n_estimators=500, objective='reg:quantileerror',quantile_alpha=alpha)
        
        
    if country == 'FR':     
        if alpha == 0.01:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=0.6, 
                                                      colsample_bynode=0.6, colsample_bytree=1, learning_rate=0.2,                 
                                                      max_depth=2, min_child_weight=2,
                                                      n_estimators=475, objective='reg:quantileerror',quantile_alpha=alpha)    
        if alpha == 0.26:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=1, 
                                                      colsample_bynode=1, colsample_bytree=1, learning_rate=0.1,                 
                                                      max_depth=2, min_child_weight=1,
                                                      n_estimators=475, objective='reg:quantileerror',quantile_alpha=alpha)      
        if alpha == 0.5:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=1, 
                                                      colsample_bynode=1, colsample_bytree=0.8, learning_rate=0.1,                 
                                                      max_depth=2, min_child_weight=5,
                                                      n_estimators=350, objective='reg:quantileerror',quantile_alpha=alpha)      
        if alpha == 0.74:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=0.8, 
                                                      colsample_bynode=0.8, colsample_bytree=0.8, learning_rate=0.2,                 
                                                      max_depth=2, min_child_weight=2,
                                                      n_estimators=325, objective='reg:quantileerror',quantile_alpha=alpha)      
        if alpha == 0.99:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=1, 
                                                      colsample_bynode=0.8, colsample_bytree=1, learning_rate=0.2,                 
                                                      max_depth=2, min_child_weight=3,
                                                      n_estimators=500, objective='reg:quantileerror',quantile_alpha=alpha)
        
    if country == 'BE':
        if alpha == 0.01:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=0.6, 
                                                      colsample_bynode=0.6, colsample_bytree=1, learning_rate=0.2,                 
                                                      max_depth=2, min_child_weight=2,
                                                      n_estimators=475, objective='reg:quantileerror',quantile_alpha=alpha)    
        if alpha == 0.26:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=0.6, 
                                                      colsample_bynode=1, colsample_bytree=0.8, learning_rate=0.2,                 
                                                      max_depth=2, min_child_weight=5,
                                                      n_estimators=450, objective='reg:quantileerror',quantile_alpha=alpha)      
        if alpha == 0.5:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=1, 
                                                      colsample_bynode=0.8, colsample_bytree=0.6, learning_rate=0.1,                 
                                                      max_depth=2, min_child_weight=4,
                                                      n_estimators=575, objective='reg:quantileerror',quantile_alpha=alpha)      
        if alpha == 0.74:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=0.8, 
                                                      colsample_bynode=1, colsample_bytree=1, learning_rate=0.1,                 
                                                      max_depth=2, min_child_weight=1,
                                                      n_estimators=350, objective='reg:quantileerror',quantile_alpha=alpha)      
        if alpha == 0.99:
            quantile_regressor = xgboost.XGBRegressor(booster='gbtree', colsample_bylevel=1, 
                                                      colsample_bynode=0.8, colsample_bytree=1, learning_rate=0.2,                 
                                                      max_depth=2, min_child_weight=3,
                                                      n_estimators=500, objective='reg:quantileerror',quantile_alpha=alpha)       
    return quantile_regressor

def Tuned_XGB_Regressors(country = 'NL'):    
    # Tuned models...    
    if country == 'NL':
        regressor = xgboost.XGBRegressor(base_score=0.75, booster='gbtree', colsample_bylevel=1,
                     colsample_bynode=1, colsample_bytree=1, enable_categorical=False,
                     gamma=0, gpu_id=-1, importance_type=None,
                     interaction_constraints='', learning_rate=0.1, max_delta_step=0,
                     max_depth=5, min_child_weight=2, missing=0,
                     monotone_constraints='()', n_estimators=250, n_jobs=8,
                     num_parallel_tree=1, predictor='auto', random_state=0, reg_alpha=0,
                     reg_lambda=1, scale_pos_weight=1, subsample=1, tree_method='exact',
                     validate_parameters=1, verbosity=None)
        
    if country == 'DE':      
        regressor = xgboost.XGBRegressor(base_score=0.5, booster='gbtree', colsample_bylevel=1,
                     colsample_bynode=1, colsample_bytree=1, enable_categorical=False,
                     gamma=0, gpu_id=-1, importance_type=None,
                     interaction_constraints='', learning_rate=0.1, max_delta_step=0,
                     max_depth=2, min_child_weight=1, missing=0,
                     monotone_constraints='()', n_estimators=100, n_jobs=8,
                     num_parallel_tree=1, predictor='auto', random_state=0, reg_alpha=0,
                     reg_lambda=1, scale_pos_weight=1, subsample=1, tree_method='exact',
                     validate_parameters=1, verbosity=None)
        
    if country == 'FR':     
        regressor = xgboost.XGBRegressor(base_score=0.75, booster='gbtree', colsample_bylevel=1,
                     colsample_bynode=1, colsample_bytree=1, enable_categorical=False,
                     gamma=0, gpu_id=-1, importance_type=None,
                     interaction_constraints='', learning_rate=0.15, max_delta_step=0,
                     max_depth=2, min_child_weight=3, missing=0,
                     monotone_constraints='()', n_estimators=200, n_jobs=96,
                     num_parallel_tree=1, predictor='auto', random_state=0, reg_alpha=0,
                     reg_lambda=1, scale_pos_weight=1, subsample=1, tree_method='exact',
                     validate_parameters=1, verbosity=None)
        
    if country == 'BE':
        regressor = xgboost.XGBRegressor(base_score=0.5, booster='gbtree', colsample_bylevel=1,
                     colsample_bynode=1, colsample_bytree=1, gamma=0, gpu_id=-1,
                     importance_type='gain', interaction_constraints='',
                     learning_rate=0.1, max_delta_step=0, max_depth=2,
                     min_child_weight=1, missing=0, monotone_constraints='()',
                     n_estimators=150, n_jobs=8, num_parallel_tree=1, random_state=0,
                     reg_alpha=0, reg_lambda=1, scale_pos_weight=1, subsample=1,
                     tree_method='exact', validate_parameters=1, verbosity=None)
        
    return regressor

########################################################################################################################################################
def DateTime_Processing(dates_in_csv):    
    week_end = []
    peak_offpeak = []    
    
    dlabel = ["year", "month", "day", "hour", "dayofyear", "dayofweek",]
    dvalues = [dates_in_csv.dt.year, dates_in_csv.dt.month, dates_in_csv.dt.day, dates_in_csv.dt.hour, dates_in_csv.dt.dayofyear, dates_in_csv.dt.dayofweek,]
    df_dates = pd.DataFrame(dict(zip(dlabel, dvalues)))
    
    for item in df_dates['dayofweek']:
        if item == 5 or item == 6:
            week_end.append(1)
        else:
            week_end.append(0)
            
    for hour in df_dates['hour']:
        if hour < 7 or hour > 19:
            peak_offpeak.append(0)
        else:
            peak_offpeak.append(1)
            
    return df_dates, week_end, peak_offpeak          

########################################################################################################################################################

#def CWE_Region(inputsFrom, GateClosureRun): 
start_time = time.time()

# Set the location of the files, based on the LOCAL or CLOUD...
if inputsFrom == 'CLOUD':
    
    if os.getenv('DATABRICKS_RUNTIME_VERSION') is not None:
        # Gate Closure run or not... 
        try:
            dbutils.widgets.text("GateClosureRun", "") #dummy
            GateClosureRun   = dbutils.widgets.get("GateClosureRun") #get param from datafactory
        except:
            GateClosureRun   = ''
    else:
        GateClosureRun = ''

    # if GateClosureRun == "": GateClosureRun = False
    # else: GateClosureRun = bool(GateClosureRun.lower())
    GateClosureRun = GateClosureRun.lower() == 'true'
    
    res_loc             = '/dbfs/mnt/silver/MOM/Short-Term/Model Inputs/ResLoadData.csv'
    new_train_loc       = '/dbfs/mnt/silver/MOM/Short-Term/Model Inputs/XGBoost_Training_Set_AllCountries.csv'
    last_export_dir     = '/dbfs/mnt/silver/MOM/Short-Term/Model Outputs/LastShortTermForecast/'
    
    if GateClosureRun: short_term_loc = '/dbfs/mnt/silver/MOM/Short-Term/Model Outputs/GateClosureRuns'
    else: short_term_loc = '/dbfs/mnt/silver/MOM/Short-Term/Model Outputs/Archive'
    
    SHAP_loc            = '/dbfs/mnt/silver/MOM/Short-Term/Model Outputs/SHAPvalues/'
    
if inputsFrom == 'LOCAL':
    res_loc             = 'C:/Merit Order Operational - Python/Python/Model Inputs/Local/ResLoadData.csv'
    new_train_loc       = 'C:/Merit Order Operational - Python/Python/Model Inputs/Local/XGBoost_Training_Set_AllCountries.csv'
    short_term_loc      = 'C:/Merit Order Operational - Python/Python/Model Outputs/EC OP/'
    last_export_dir     = short_term_loc
    SHAP_loc            = short_term_loc
    GateClosureRun      = False

#Get the latest short term files...
files_in_archive        = os.listdir(short_term_loc)[::-1]

# Features for modelled countries...

dlabel = ['NL', 'DE', 'FR', 'BE']
dvalues = [
    ['GAS', 'CARBON', 'Weekday_Weekend', 'hour', 'Temp_NL', 'POWERPRICES_NL', 'POWERPRICES_FR', 'FLOW_NLDE', 'FLOW_NLBE', 'FLOW_NLGB','FLOW_NLDK', 'NL_CONSUMPTION', 'NL_COAL', 'dayofweek', 'DE_RESLOAD',
    'NL_GAS', 'NL_ONSHORE_WIND', 'NL_SOLAR', 'NL_CHP', 'SpotPower_NL'],
    ['GAS', 'CARBON', 'Weekday_Weekend', 'peak_offpeak', 'hour', 'POWERPRICES_DE', 'POWERPRICES_FR', 'FLOW_DEAT', 'FLOW_DECZ', 'FLOW_DESE', 'DE_CONSUMPTION',
    'DE_LIGNITE', 'DE_GAS', 'DE_DEMAND_RESPONSE', 'DE_CURTAILMENT', 'DE_ONSHORE_WIND', 'DE_SOLAR', 'DE_CHP', 'DE_HP_Demand', 'SpotPower_DE'] ,
    ['GAS', 'CARBON', 'Weekday_Weekend', 'hour', 'BE_NL_SPREAD', 'DE_NL_SPREAD', 'POWERPRICES_NL', 'POWERPRICES_FR', 'POWERPRICES_BE', 'POWERPRICES_DE', 'FLOW_DEFR', 'FLOW_FRBE', 'FLOW_FRCH', 'FLOW_FRES', 'FLOW_FRGB', 
    'FR_CONSUMPTION', 'FR_NUCLEAR', 'FR_GAS', 'FR_RESERVOIR', 'FR_ONSHORE_WIND', 'FR_SOLAR', 'FR_CHP', 'FR_HP_Demand', 'SpotPower_FR'],
    ['GAS', 'CARBON', 'hour', 'dayofweek', 'Weekday_Weekend', 'POWERPRICES_NL', 'POWERPRICES_BE', 'FLOW_FRBE', 'FLOW_BEGB', 'GAS_DEMAND_BE', 'BE_CONSUMPTION', 
    'BE_NUCLEAR', 'BE_GAS','BE_BIOMASS', 'BE_DEMAND_RESPONSE', 'BE_PUMP_STORAGE','BE_ONSHORE_WIND', 'BE_SOLAR', 'BE_CHP',
    'BE_COMMITED', 'BE_HP_Demand', 'SpotPower_BE']
]

country_features = dict(zip(dlabel, dvalues))

df_temp                                 = pd.read_csv (res_loc, delimiter = ';', usecols = ['Date', 'Temp_NL'], decimal = ',')
df_datesplit                            = df_temp['Date'].str.split(" ", expand = True)
df_datesplit[1]                         = df_datesplit[1].map(str)
df_datesplit.replace(to_replace         = 'None', value='00:00:00', inplace = True)
df_temp.insert(0, 'forecast_dtg', df_datesplit[0] + ' ' + df_datesplit[1], allow_duplicates = False)
df_temp.drop(columns = ['Date'], inplace = True)
df_temp.index                           = pd.to_datetime(df_temp.forecast_dtg, format = '%d-%m-%Y %H:%M:%S')
#df_temp                                 = df_temp[~df_temp.index.duplicated(keep='first')]

# PREPARE THE OUTPUT DATA...
###########################
print('Preparing the fuel prices from the output data.')
# Preparing the fuel prices from the output data... 
DAILY_name                              = [file for file in files_in_archive if ('_DailyOutput.csv' in file) and ('EC OP' in file)]    
try:    
    DAILY_name                          = max(DAILY_name)
except:
    DAILY_name                          = DAILY_name[0]
df_daily                                = pd.read_csv(short_term_loc + '/' + DAILY_name, delimiter = ';', usecols = ['VALUEDATETIME', 'GAS', 'CARBON'])
df_daily.index                          = pd.to_datetime(df_daily['VALUEDATETIME'], format = '%Y-%m-%d %H:%M')
del df_daily['VALUEDATETIME']

##########################
print('\nPreparing the EcOp output data.')
# Preparing the EcOp output data... 
ECOP_name                               = [file for file in files_in_archive if '_HourlyOutput.csv' in file and 'EC OP' in file]
ECOP_name                               = max(ECOP_name)
print("Ec Op files used for xgboost forecast: ", ECOP_name, "\n")
MO_forecast_EcOP                        = pd.read_csv(short_term_loc + '/' + ECOP_name, delimiter = ';', index_col = False)   
MO_forecast_EcOP['VALUEDATETIME']       = pd.to_datetime(MO_forecast_EcOP['VALUEDATETIME'], format = '%Y-%m-%d %H:%M')
MO_forecast_EcOP.index                  = MO_forecast_EcOP.VALUEDATETIME    

df_dates, week_end, peak_offpeak        = DateTime_Processing(MO_forecast_EcOP.iloc[:,0])

MO_forecast_EcOP                        = pd.concat([df_dates,MO_forecast_EcOP], axis = 1)            
MO_forecast_EcOP                        = pd.concat([MO_forecast_EcOP, df_temp], axis = 1)
MO_forecast_EcOP.drop(columns = ['forecast_dtg'], inplace = True)
MO_forecast_EcOP.dropna(inplace = True)
MO_forecast_EcOP.insert(6, 'Weekday_Weekend', week_end)
MO_forecast_EcOP.insert(7,'peak_offpeak', peak_offpeak)
MO_forecast_EcOP.insert(8, 'DE_FR_SPREAD', MO_forecast_EcOP['POWERPRICES_DE'] - MO_forecast_EcOP['POWERPRICES_FR'], allow_duplicates = False)
MO_forecast_EcOP.insert(9, 'BE_NL_SPREAD', MO_forecast_EcOP['POWERPRICES_BE'] - MO_forecast_EcOP['POWERPRICES_NL'], allow_duplicates = False)
MO_forecast_EcOP.insert(10, 'DE_NL_SPREAD', MO_forecast_EcOP['POWERPRICES_DE'] - MO_forecast_EcOP['POWERPRICES_NL'], allow_duplicates = False)
MO_forecast_EcOP.insert(11, 'DE_RESLOAD', MO_forecast_EcOP['DE_CONSUMPTION'] - MO_forecast_EcOP['DE_SOLAR'] - MO_forecast_EcOP['DE_ONSHORE_WIND'], allow_duplicates = False)
MO_forecast_EcOP.insert(12, 'DK_RESLOAD', MO_forecast_EcOP['DK_CONSUMPTION'] - MO_forecast_EcOP['DK_SOLAR'] - MO_forecast_EcOP['DK_ONSHORE_WIND'], allow_duplicates = False)

forecasting_date_EcOP = MO_forecast_EcOP['VALUEDATETIME']
MO_forecast_EcOP.drop(columns = ['VALUEDATETIME'], inplace = True)
MO_forecast_EcOP = pd.merge(MO_forecast_EcOP,df_daily, left_on=MO_forecast_EcOP.index , right_on=df_daily.index, how='left')
MO_forecast_EcOP.fillna(method='ffill', inplace = True)

##########################
print('Preparing the EcEns output data.\n')
# Preparing the EcEns output data...
ECENS_name                              = [file for file in files_in_archive if '_HourlyOutput.csv' in file and 'EC ENS' in file]
try:
    ECENS_name                          = max(ECENS_name)
except:
    ECENS_name                          = ECENS_name[0]

#Reading the EcENS data...
print("Ec Ens file used for xgboost forecast:", ECENS_name, "\n")     
MO_forecast_EcENS_raw = pd.read_csv(short_term_loc + '/' + ECENS_name, delimiter = ';')
MO_forecast_EcENS_raw['VALUEDATETIME'] = pd.to_datetime(MO_forecast_EcENS_raw['VALUEDATETIME'], format = '%Y-%m-%d %H:%M')
MO_forecast_EcENS_raw.index = MO_forecast_EcENS_raw.VALUEDATETIME

##########################
# Fit the model and forecast the prices...
Train_set           = pd.read_csv(new_train_loc ,delimiter = ',')
EcOp_Forecast       = dict()
EcEns_Forecast      = dict()

for country in Countries:
    print('Forecasting prices for:',country)
    X_train                                                                     = Train_set[country_features[country]].iloc[:,:-1].values
    y_train                                                                     = Train_set[country_features[country]].iloc[:,-1].values
    
    # Tuning the model... comment it if you don't want to tune
    #print("Tuning the hyper parameters for: ", country)
    #tune_hyperparameters(X_train, y_train)    
       
    regressor                                                                   = Tuned_XGB_Regressors(country)
    regressor.fit(X_train,y_train) 

    EcOp_Forecast[str(country)]                                         = pd.DataFrame(forecasting_date_EcOP)
    EcOp_Forecast[str(country)]['%s_XGBoost_EcOP' % country]          = regressor.predict(MO_forecast_EcOP[country_features[country][:-1]].iloc[:,:].values)

    # Create the shap values...
    X_test_Features     = pd.DataFrame(MO_forecast_EcOP[country_features[country][:-1]].iloc[:,:].values, columns = country_features[country][:-1])
    explainer           = shap.Explainer(regressor)
    shap_values         = explainer(X_test_Features)
    
    #Clear the previous Plt...
    plt.clf()
    
    # Plot the Shap values and save them...
    shap.summary_plot(shap_values, X_test_Features, show=False)
    plt.savefig(SHAP_loc + 'MOMxgb_SHAPvalues_' + country + '.jpg')
        
    print('Finished the ecop forecast for:', country)
    print('Starting the EcEns forecast for:', country, '\n')
    
    for currentsim in range(1,51):
        MO_forecast_EcENS                                                       = pd.DataFrame()        
        MO_forecast_EcENS                                                       = MO_forecast_EcENS_raw[MO_forecast_EcENS_raw['SIMULATIONID'] == currentsim]
        
        df_dates, week_end, peak_offpeak                                        = DateTime_Processing(MO_forecast_EcENS.iloc[:,0])
    
        MO_forecast_EcENS = pd.concat([df_dates,MO_forecast_EcENS], axis = 1)        
        MO_forecast_EcENS = pd.concat([MO_forecast_EcENS, df_temp], axis = 1)
        MO_forecast_EcENS.drop(columns = ['forecast_dtg'], inplace = True)
        MO_forecast_EcENS.dropna(inplace = True)
    
        MO_forecast_EcENS.insert(6, 'Weekday_Weekend', week_end)
        MO_forecast_EcENS.insert(7,'peak_offpeak', peak_offpeak)        
        MO_forecast_EcENS.insert(8, 'DE_FR_SPREAD', MO_forecast_EcENS['POWERPRICES_DE'] - MO_forecast_EcENS['POWERPRICES_FR'], allow_duplicates = False)
        MO_forecast_EcENS.insert(9, 'BE_NL_SPREAD', MO_forecast_EcENS['POWERPRICES_BE'] - MO_forecast_EcENS['POWERPRICES_NL'], allow_duplicates = False)
        MO_forecast_EcENS.insert(10, 'DE_NL_SPREAD', MO_forecast_EcENS['POWERPRICES_DE'] - MO_forecast_EcENS['POWERPRICES_NL'], allow_duplicates = False)
        MO_forecast_EcENS.insert(11, 'DE_RESLOAD', MO_forecast_EcENS['DE_CONSUMPTION'] - MO_forecast_EcENS['DE_SOLAR'] - MO_forecast_EcENS['DE_ONSHORE_WIND'], allow_duplicates = False)
        MO_forecast_EcENS.insert(12, 'DK_RESLOAD', MO_forecast_EcENS['DK_CONSUMPTION'] - MO_forecast_EcENS['DK_SOLAR'] - MO_forecast_EcENS['DK_ONSHORE_WIND'], allow_duplicates = False)
        
        forecasting_date_EcENS = MO_forecast_EcENS['VALUEDATETIME']
        MO_forecast_EcENS.drop(columns = ['VALUEDATETIME']    , inplace = True)
        MO_forecast_EcENS = pd.merge(MO_forecast_EcENS, df_daily, left_on=MO_forecast_EcENS.index , right_on=df_daily.index, how='left')
        MO_forecast_EcENS.fillna(method='ffill', inplace = True) 
        
        if currentsim == 1:
            EcEns_Forecast[str(country)]                                  = pd.DataFrame(forecasting_date_EcENS)
        
        EcEns_Forecast[str(country)]['%s_XGBoost_EcENS_%s' % (country, currentsim)]   = regressor.predict(MO_forecast_EcENS[country_features[country][:-1]].iloc[:,:].values)
        
    #Save the EcOp forecast...
    EcOp_Forecast[str(country)].to_csv(short_term_loc + '/XGBoost_ECOP_%s.csv' % country, index = False)
    
    
    Ens_mean            = EcEns_Forecast[str(country)].iloc[:,1:].mean(axis =1).tolist()
    Ens_90_percentile   = EcEns_Forecast[str(country)].iloc[:,1:].quantile(0.9, axis =1).tolist()
    Ens_10_percentile   = EcEns_Forecast[str(country)].iloc[:,1:].quantile(0.1, axis =1).tolist()
    
    EcEns_Forecast[str(country)]['%s_xgbENS_Mean' % country]         = Ens_mean
    EcEns_Forecast[str(country)]['%s_xgbENS_90per' % country]        = Ens_90_percentile
    EcEns_Forecast[str(country)]['%s_xgbENS_10per' % country]        = Ens_10_percentile
    
    EcEns_Forecast[str(country)].to_csv(short_term_loc + '/' + 'XGBoost_ECENS_'+ country + '_EnsAll.csv', index = False)   
    EcEns_Forecast[str(country)][['VALUEDATETIME', '%s_xgbENS_Mean' % country]].to_csv(short_term_loc + '/' + 'XGBoost_ECENS_'+ country + '.csv', index = False)

    if country == 'NL':
        EcOp_Forecast[str(country)].to_csv(last_export_dir + '/' + 'Last_XGBoost_ECOP_' + country +'.csv', index = False, sep =';')     
        EcEns_Forecast[str(country)].to_csv(last_export_dir + '/' + 'Last_XGBoost_ECENS_'+ country + '_EnsAll.csv', index = False, sep =';') 
    
all_forecast = []
all_forecast.append(pd.DataFrame(forecasting_date_EcOP))

for country in Countries:    
    
    all_forecast.append(EcOp_Forecast[str(country)]['%s_XGBoost_EcOP' % country])
    all_forecast.append(EcEns_Forecast[str(country)]['%s_xgbENS_Mean' % country])
    all_forecast.append(EcEns_Forecast[str(country)]['%s_xgbENS_90per' % country])
    all_forecast.append(EcEns_Forecast[str(country)]['%s_xgbENS_10per' % country])
    
all_forecasts = pd.concat(all_forecast, axis = 1)

if GateClosureRun:
    all_forecasts.to_csv(short_term_loc + '/' + 'XGBoost_AllForecasts_' + datetime.now().strftime('%d_%m_%Y_%H_%M')  + '.csv', sep = ";")

all_forecasts.to_csv(short_term_loc + '/' + 'XGBoost_AllForecasts.csv')    
all_forecasts.to_csv(last_export_dir + '/' + 'Last_XGBoost_AllForecasts.csv', sep=';')
    
print('\nRunning xgb quantile regression model now...')

EcOp_QuantileForecast       = dict()

quantiles = np.round(np.linspace(0.01, 0.99, 5), 2)

print('\n The Ecop file used for quantile forecast is: ', ECOP_name)

for country in Countries: 

    print('Forecasting prices for:',country)
    X_train                                                           = Train_set[country_features[country]].iloc[:,:-1].values
    y_train                                                           = Train_set[country_features[country]].iloc[:,-1].values
    
    #Uncomment the below to tune the parameters...
    #best_params = tune_quantile_hyperparameters(X_train, y_train)
    
    Sim = 0

    for alpha in quantiles:
        Sim += 1
        regressor                                                     = Tuned_XGB_QuantileRegressors(round(alpha,2), country)
        regressor.fit(X_train,y_train) 
        
        if Sim == 1:EcOp_QuantileForecast[str(country)]       = pd.DataFrame(forecasting_date_EcOP)
        EcOp_QuantileForecast[str(country)]['%s_Sim_%s' %(country,Sim)]   = regressor.predict(MO_forecast_EcOP[country_features[country][:-1]].iloc[:,:].values)
        
        print('Quantile ->', alpha, ' forecasted.')
    print('Finished the ecop quantile forecast for:', country, '\n')
       
all_quantile_forecast = []
all_quantile_forecast.append(pd.DataFrame(forecasting_date_EcOP))

for country in Countries:    
    all_quantile_forecast.append(EcOp_QuantileForecast[str(country)][:].iloc[:,1:])

all_quantile_forecast = pd.concat(all_quantile_forecast, axis = 1)

if GateClosureRun:
    all_quantile_forecast.to_csv(short_term_loc + '/' + 'XGB_PercentileForecasts_' + datetime.now().strftime('%d_%m_%Y_%H_%M')  + '.csv', sep = ";", index = False)
    
all_quantile_forecast.to_csv(short_term_loc + '/' + 'XGB_PercentileForecasts.csv', sep =';', index = False)  

print('\nTotal xgb model runtime:', time.time() - start_time)

#Get the modified date of xgboost...
RunDate_utc                     = time.strftime("%d-%m-%Y %H:%M:%S",time.localtime(os.path.getctime(short_term_loc + '/'+ 'XGBoost_AllForecasts.csv')))
utc_dt                          = datetime.strptime(RunDate_utc, '%d-%m-%Y %H:%M:%S')
utc_dt                          = pytz.utc.localize(utc_dt)
#Convert the UTC to CET now... 
cet_dt                          = utc_dt.astimezone(pytz.timezone('CET'))
RunDate                         = cet_dt.strftime('%d-%m-%Y %H:%M:%S')

df_mod_xgb = pd.DataFrame([RunDate], columns= ['XGB_UpdateTime'])
df_mod_xgb.to_csv(last_export_dir +'Xgb_DateModified.csv', index =False)