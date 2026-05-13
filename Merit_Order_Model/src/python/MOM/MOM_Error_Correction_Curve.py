# -*- coding: utf-8 -*-
"""
Created on Tue Aug 15 15:18:33 2023

@author: Niranjan
"""

import pandas as pd
import os
import numpy as np
import datetime
from datetime import date

#Directory of daily output...
daily_loc                       = '/dbfs/mnt/silver/MOM/Prod_Base Case'
PF_loc                          = '/dbfs/mnt/silver/MOM/Short-Term/Model Inputs/PricesAndFlows2.csv'
Loc                             = '/dbfs/mnt/silver/MOM/Short-Term/Model Outputs/LastShortTermForecast/'

def Correction():
    #Reading the latest short term file...
    df_STmom                    = pd.read_csv(Loc+'Last_EC Op_HourlyOutput.csv', delimiter = ';', usecols = ['VALUEDATETIME', 'POWERPRICES_NL'])
    df_STmom.VALUEDATETIME      = pd.to_datetime(df_STmom.VALUEDATETIME)
    df_STmom['dayofweek']       = df_STmom.VALUEDATETIME.dt.dayofweek
    df_STmom['hour']            = df_STmom.VALUEDATETIME.dt.hour
    
    #Reading the latest daily run file...
    years_folders               = os.listdir(os.path.join(daily_loc, str(date.today().year)))
    current_month_folder        = max(years_folders)
    daily_folder                = os.listdir(os.path.join(daily_loc, str(date.today().year),current_month_folder))
    current_daily_folder        = max(daily_folder)
    run_folder                  = os.listdir(os.path.join(daily_loc, str(date.today().year),current_month_folder,current_daily_folder))
    current_run_folder          = max(run_folder)
    final_daily_loc             = os.listdir(os.path.join(daily_loc, str(date.today().year),current_month_folder, current_daily_folder, current_run_folder, 'Model Outputs','Base Case','Summary Outputs'))
    final_loc_                  = os.path.join(daily_loc, str(date.today().year),current_month_folder, current_daily_folder, current_run_folder, 'Model Outputs','Base Case','Summary Outputs')
    daily_file                  = max([file for file in final_daily_loc if '_HourlyAverage.csv' in file and 'BASE CASE' in file])
    df_daily                    = pd.read_csv(os.path.join(final_loc_,daily_file), delimiter = ';', usecols = ['VALUEDATETIME', 'POWERPRICES_NL_Sim_1'])
    df_daily.index              = pd.to_datetime(df_daily.VALUEDATETIME)
    
    #Reading the latest xgboost file...
    df_FC_xgb                   = pd.read_csv(Loc+'Last_XGBoost_ECOP_NL.csv', delimiter =';')
    df_FC_xgb.VALUEDATETIME     = pd.to_datetime(df_FC_xgb.VALUEDATETIME)
    df_FC_xgb['dayofweek']      = df_FC_xgb.VALUEDATETIME.dt.dayofweek
    df_FC_xgb['hour']           = df_FC_xgb.VALUEDATETIME.dt.hour
    
    #Getting the spot prices...
    df_PF                       = pd.read_csv(PF_loc, delimiter =';', usecols = ['Date', 'SpotPower_NL'], decimal =',')
    df_PF.index                 = pd.to_datetime(df_PF.Date, format = '%d-%m-%Y %H:%M:%S')
    
    #Combining everything and forming the main dataframe to work on... 
    df                          = pd.merge(df_daily, df_PF, left_index = True, right_index = True, how = "inner")
    df.reset_index(drop         = True, inplace = True)
    df.drop(columns             = ['Date'], inplace = True)
    df.VALUEDATETIME            = pd.to_datetime(df.VALUEDATETIME)
    
    #Addding hour and weekday columns...
    df['Hour']                  = df.VALUEDATETIME.dt.hour
    df['Weekday']               = df.VALUEDATETIME.dt.dayofweek
    df['Avg_Last_30']           = df['SpotPower_NL'].rolling(window=720).mean()
    df['ErrorPercentage']       = (df.POWERPRICES_NL_Sim_1 - df.SpotPower_NL) / df['Avg_Last_30'] 
    
    avg_price_last30days        = df.iloc[-1,5]
    
    #Calculating the errors of MOM in the last days...
    today = datetime.date.today()
    
    #Empty array to store all the errors... 
    Errors       = np.zeros((7,24,50), dtype=float)
    
    for i in range(0,50):
        
        a = today - datetime.timedelta(days=today.weekday(), weeks=i+1)
        
        #Get the index of the starting hour.. 
        startindex = df[df['VALUEDATETIME'] == a.strftime("%Y-%m-%d 00:00:00")].index[0]
        
        Errors[0,:,i]       = df.iloc[startindex:startindex+24,6]        * avg_price_last30days
        Errors[1,:,i]       = df.iloc[startindex+24:startindex+48,6]     * avg_price_last30days
        Errors[2,:,i]       = df.iloc[startindex+48:startindex+72,6]     * avg_price_last30days
        Errors[3,:,i]       = df.iloc[startindex+72:startindex+96,6]     * avg_price_last30days
        Errors[4,:,i]       = df.iloc[startindex+96:startindex+120,6]    * avg_price_last30days
        Errors[5,:,i]       = df.iloc[startindex+120:startindex+144,6]   * avg_price_last30days
        Errors[6,:,i]       = df.iloc[startindex+144:startindex+168,6]   * avg_price_last30days
        
    for sim in range(0,50):
        col_name = 'Sim_' + str(sim+1)
        
        df_FC_xgb[col_name] = df_FC_xgb['NL_XGBoost_EcOP'] - Errors[df_FC_xgb['dayofweek'],df_FC_xgb['hour'],sim]
        df_STmom[col_name]  = df_STmom['POWERPRICES_NL'] - Errors[df_STmom['dayofweek'],df_STmom['hour'],sim]
    
    df_FC_xgb.to_csv(Loc + 'EcOp_XGB_NL_ErrorCorrected.csv',index = False)     
    df_STmom.to_csv(Loc + 'EcOp_MOM_NL_ErrorCorrected.csv',index = False)




















