import pandas as pd
from pandas.tseries.offsets import MonthEnd
import numpy as np
from datetime import datetime, timedelta
import os
import math

def MOM_ForecastEvaluations(cloudLocation, fileDir, scenarioName):

    #Fixing the summary outputs location...
    forecastDir             = os.path.join(cloudLocation,fileDir,'Model Outputs', scenarioName,'Summary Outputs')
    forecastDataList        = [file for file in os.listdir(forecastDir) if 'HourlyAverage' in file and 'HourlyAverageReleveld' not in file]

    # Imports latest file with 'HourlyAverage' in filename
    latestForecastDataStr = max(forecastDataList) # takes the maximum (latest) of all filenames
    forecastData            = pd.read_csv(forecastDir + '/' + latestForecastDataStr, delimiter =';')

    #Assigning the priceDir location...
    priceDir                = os.path.join(cloudLocation,fileDir,'Model Inputs/Scenario Settings/Daily', scenarioName.upper())
    priceData               = pd.read_csv(priceDir + '/' + 'PricesAndFlows2.csv', delimiter =';', decimal = ',')

    #Assigning the output location... 
    outputFolder            = os.path.join(cloudLocation,'Trading Signals')

    #Moving the Fuel prices file to the trading signals folder... 
    df_Fprices              = pd.read_csv(priceDir + '/' + 'FuelPrices.csv', delimiter = ';')
    df_Fprices.to_csv(outputFolder + '/' + 'FuelPrices.csv')

    #Reading the gate closure file...
    gateClosure = pd.read_excel(priceDir + '/' + 'GateClosureRuns.xlsb', engine='pyxlsb')

    #BI Output folder address for each mom run...
    outputFolder_BI = os.path.join(cloudLocation,fileDir,'Model Outputs', scenarioName,'BI Outputs')


    def mergeSpotAndForecast(forecastData, priceData):
        # Selecting columns
        forecastData = forecastData[['VALUEDATETIME', 'POWERPRICES_NL_Sim_1', 'POWERPRICES_DE_Sim_1', 'POWERPRICES_FR_Sim_1', 'POWERPRICES_BE_Sim_1']]
        # Renaming columns and assigning values to new dataframe
        forecastData = forecastData.rename(columns=
                            {
                                'VALUEDATETIME': 'Date',
                                'POWERPRICES_NL_Sim_1': 'NL',
                                'POWERPRICES_DE_Sim_1': 'DE',
                                'POWERPRICES_FR_Sim_1': 'FR',
                                'POWERPRICES_BE_Sim_1': 'BE'
                            }
        )
        # Adding date columns
        forecastData['Date'] = pd.to_datetime(forecastData['Date'], format='%Y-%m-%d %H:%M')
        # Transposing columns 
        forecastData = pd.melt(forecastData, 
                            id_vars='Date',
                            var_name = 'Country',
                            value_vars=['NL', 'DE', 'FR', 'BE'], 
                            value_name='Forecast')
        
        #Transforming prices dataframe
        
        priceData = priceData[['Date', 'SpotPower_DE', 'SpotPower_FR', 'SpotPower_NL', 'SpotPower_BE']].copy() # dropping columns
        priceData['Date'] = pd.to_datetime(priceData['Date'], format='%d-%m-%Y %H:%M:%S') # Changing date to datetime format
        priceData = priceData[priceData['Date'] >= '2021-01-01 00:00:00'] # Only keep spot/forecasts from 01/01/2021 onwards
        # Renaming columns and assigning values to new dataframe
        priceData = priceData.rename(columns=
                            {
                                'SpotPower_NL': 'NL',
                                'SpotPower_DE': 'DE',
                                'SpotPower_FR': 'FR',
                                'SpotPower_BE': 'BE'
                            }
        )
        # Transposing columns 
        priceData = pd.melt(priceData, 
                            id_vars='Date',
                            var_name = 'Country',
                            value_vars=['NL', 'DE', 'FR', 'BE'], 
                            value_name='Spot')
        
        #Merging spot and forecasts
        
        tmp = pd.merge(priceData, forecastData, how='left', on=['Date', 'Country'])
        print('Created dataframe with spot prices and forecasts for BE/DE/FR/NL')
        return tmp

    df = mergeSpotAndForecast(forecastData, priceData)



    #Generating Gate Closure dataframe with ECOp and more predictions 
    def createGateClosureData(dataframe):
        tmp = dataframe.copy()
        tmp = tmp.iloc[:,0:31] # only select first 32 columns
        tmp = tmp.iloc[1:] # Drop first row (partially contains (sub)-headers)
        # Formatting the right column names
        colNames = ['Date', 'ECOp_Time', 'ECEns_Time', 'ECOpFB_Time', 'Magma_Time', 'ECOpCor_Time', 'Reuters_Time',
                    'NL_ECOp', 'NL_ECEns', 'NL_ECOpFB', 'NL_Magma', 'NL_ECOpCor', 'NL_Reuters',
                    'DE_ECOp', 'DE_ECEns', 'DE_ECOpFB', 'DE_Magma', 'DE_ECOpCor', 'DE_Reuters',
                    'FR_ECOp', 'FR_ECEns', 'FR_ECOpFB', 'FR_Magma', 'FR_ECOpCor', 'FR_Reuters',
                    'BE_ECOp', 'BE_ECEns', 'BE_ECOpFB', 'BE_Magma', 'BE_ECOpCor', 'BE_Reuters',]
        tmp.columns = colNames
        # Setting dates (reading dates from excel files gives errors)
        tmp['Date'] = pd.to_numeric(tmp['Date'], errors='coerce')
        tmp = tmp.dropna(subset=['Date'])
        tmp['Date'] = tmp['Date'].apply(lambda x: timedelta(x) + datetime(1899,12,30))
        # Dropping couple of columns
        columnsToKeep = ['Date', 'NL_ECOp', 'NL_ECEns', 'NL_ECOpFB', 'NL_Magma', 'NL_ECOpCor', 'NL_Reuters',
                        'DE_ECOp', 'DE_ECEns', 'DE_ECOpFB', 'DE_Magma', 'DE_ECOpCor', 'DE_Reuters',
                        'FR_ECOp', 'FR_ECEns', 'FR_ECOpFB', 'FR_Magma', 'FR_ECOpCor', 'FR_Reuters',
                        'BE_ECOp', 'BE_ECEns', 'BE_ECOpFB', 'BE_Magma', 'BE_ECOpCor', 'BE_Reuters']
        tmp = tmp[columnsToKeep]
        # Changing all columns to numeric values (except 'Date')
        tmp[columnsToKeep[1:]] = tmp[columnsToKeep[1:]].apply(pd.to_numeric, errors='coerce')
        tmp[columnsToKeep[1:]] = round(tmp[columnsToKeep[1:]], 2)

        # =============================================================================
        # Changing to panel data
        # =============================================================================
        # Hardcoded lists with column names
        colsNL = ['Date', 'NL_ECOp', 'NL_ECEns', 'NL_ECOpFB', 'NL_Magma', 'NL_ECOpCor', 'NL_Reuters']
        colsDE = ['Date', 'DE_ECOp', 'DE_ECEns', 'DE_ECOpFB', 'DE_Magma', 'DE_ECOpCor', 'DE_Reuters']
        colsFR = ['Date', 'FR_ECOp', 'FR_ECEns', 'FR_ECOpFB', 'FR_Magma', 'FR_ECOpCor', 'FR_Reuters']
        colsBE = ['Date', 'BE_ECOp', 'BE_ECEns', 'BE_ECOpFB', 'BE_Magma', 'BE_ECOpCor', 'BE_Reuters']
        # Lists containing country abbreviations + list of column names
        countryList = ['NL', 'DE', 'FR', 'BE']
        columnsList = [colsNL, colsDE, colsFR, colsBE]
        emptyList = []
        # For loop that subsets the data per country and appends it to a list
        for country, column in zip(countryList, columnsList):
            tmp2 = tmp[column]
            # Inserts country column
            tmp2.insert(loc=0, column='Country', value=country)
            # Sets new general column names
            tmp2.columns = ['Country', 'Date', 'ECOp', 'ECEns', 'ECOpFB', 'Magma', 'ECOpCor', 'Reuters']
            # Only select data from 2021 onwards
            tmp2 = tmp2[tmp2['Date'] >= '2021-01-01 00:00:00']
            # Appends to list
            tmp2.reset_index(drop=True, inplace=True)
            emptyList.append(tmp2)
        # Generating 1 large df
        tmp = pd.concat(emptyList, ignore_index=True)
        print('Created dataframe with snapshots of predictions for BE/DE/FR/NL')
        return tmp

    gateClosure = createGateClosureData(dataframe=gateClosure)

    def mergeSpotAndGateClosure(dataframe, gateclosure):
        # Merges EC Op, EC Ens, Reuters forecasts etc. with spot prices
        
                #dataframe = dataframe with spot prices
                #gateClosure = gateclosure pandas dataframe w/ Country, Date and Forecasts series
        
        tmp = gateclosure.copy()
        spotPrices = df[['Country', 'Date', 'Spot']]
        # Merging
        tmp = pd.merge(spotPrices, tmp, how='left', on=['Country', 'Date'])
        # Transpose to panel data
        tmp = pd.melt(tmp,
                    id_vars=['Date', 'Country'],
                    value_vars=['Spot', 'ECOp', 'ECEns', 'ECOpFB', 'Magma', 'ECOpCor', 'Reuters'],
                    var_name = 'Model',
                    value_name = 'Forecast')
        # Sorting by Country and model
        tmp.sort_values(by=['Country', 'Model', 'Date'], inplace=True)
        print('Created dataframe with snapshots of predictions and spot prices for BE/DE/FR/NL')
        return tmp

    gateClosure = mergeSpotAndGateClosure(dataframe=df, gateclosure=gateClosure)

    # =============================================================================
    # Calculating daily baseload and daily forecast
    # =============================================================================

    def calculateDailySpotAndForecast(dataframe):
        tmp = dataframe.copy()
        # Create date variable to group by day
        tmp['Day'] = tmp['Date'].dt.date
        # Calculate average baseload price and average baseload forecast
        tmp['Spot'] = tmp.groupby(['Country', 'Day'])['Spot'].transform('mean').round(2)
        tmp['Forecast'] = tmp.groupby(['Country', 'Day'])['Forecast'].transform('mean').round(2)
        # Select columns
        tmp = tmp[['Day', 'Country', 'Spot', 'Forecast']]
        # Only keep unique values
        tmp = tmp.drop_duplicates()
        # Set index
        tmp.set_index(['Country', 'Day'], inplace=True)
        print('Created dataframe with baseload price prediction and spot for BE/DE/FR/NL')
        return tmp
        
    # =============================================================================
    # Calculating errors (these are the error metrics that were already in the LTMO Excel)
    # =============================================================================

    def calculateDailyBias(dataframe):
        tmp = dataframe.copy()
        # Calculating error
        tmp['DailyBias'] = tmp['Spot'] - tmp['Forecast']
        # Creating day date to groupby day
        tmp['Day'] = tmp['Date'].dt.date
        # Calculate daily error
        tmp['DailyBias'] = tmp.groupby(['Country', 'Day'])['DailyBias'].transform('mean')
        # Selecting columns
        tmp = tmp[['Day', 'Country', 'DailyBias']]
        tmp = tmp.drop_duplicates()
        # Calculating 30-day rolling average
        tmp = tmp.set_index('Day').groupby('Country').rolling(30).mean().round(2)
        print('Calculated daily bias dataframe')
        return tmp

    def calculateAbsDailyError(dataframe):
        tmp = dataframe.copy()
        # Calculating error
        tmp['AbsDailyError'] = tmp['Spot'] - tmp['Forecast']
        # Creating day date to groupby day
        tmp['Day'] = tmp['Date'].dt.date
        # Calculate daily absolute error
        tmp['AbsDailyError'] = tmp.groupby(['Country', 'Day'])['AbsDailyError'].transform('mean')
        tmp['AbsDailyError'] = abs(tmp['AbsDailyError'])
        # Selecting columns
        tmp = tmp[['Day', 'Country', 'AbsDailyError']]
        tmp = tmp.drop_duplicates()
        # Calculating 30-day rolling average
        tmp = tmp.set_index('Day').groupby('Country').rolling(30).mean().round(2)
        print('Calculated absolute daily error dataframe')
        return tmp

    def calculateAbsHourlyError(dataframe):
        tmp = dataframe.copy()
        # Calculating error
        tmp['HourlyAbsError30MA'] = tmp['Spot'] - tmp['Forecast']
        # Creating day date to groupby day
        tmp['Day'] = tmp['Date'].dt.date
        # Calculate hourly absolute error
        tmp['HourlyAbsError30MA'] = abs(tmp['HourlyAbsError30MA'])
        # Calculating daily mean error
        tmp['HourlyAbsError30MA'] = tmp.groupby(['Country', 'Day'])['HourlyAbsError30MA'].transform('mean')
        # Selecting columns
        tmp = tmp[['Day', 'Country', 'HourlyAbsError30MA']]
        tmp = tmp.drop_duplicates()
        # Calculating 30-day rolling mean
        tmp = tmp.set_index('Day').groupby('Country').rolling(30).mean().round(2)
        print('Calculated absolute hourly error dataframe')
        return tmp

    def calculate30And365DailyBias(dataframe):
        tmp = dataframe.copy()
        # Calculating error
        tmp['DailyBias'] = tmp['Spot'] - tmp['Forecast']
        # Creating day date to groupby day
        tmp['Day'] = tmp['Date'].dt.date
        # Calculate daily error
        tmp['DailyBias'] = tmp.groupby(['Country', 'Day'])['DailyBias'].transform('mean')
        # Selecting columns
        tmp = tmp[['Day', 'Country', 'DailyBias']]
        tmp = tmp.drop_duplicates()
        # Calculating 30-day rolling average
        tmp2 = tmp.set_index('Day').groupby('Country').rolling(30).mean().round(2)
        tmp2 = tmp2.groupby('Country').tail(1)
        tmp2.rename(columns={'DailyBias': 'DailyBias30MA'}, inplace=True)
        # Calculating 365-day rolling average
        tmp3 = tmp.set_index('Day').groupby('Country').rolling(365).mean().round(2)
        tmp3 = tmp3.groupby('Country').tail(1)
        tmp3.rename(columns={'DailyBias': 'DailyBias365MA'}, inplace=True)
        # Merging
        tmp = pd.merge(tmp2, tmp3, how='left', on=['Country', 'Day'])
        print('Calculated 30-day and 365-day moving average values of absolute daily bias')
        return tmp

    def calculate30And365AbsDailyError(dataframe):
        tmp = dataframe.copy()
        # Calculating error
        tmp['AbsDailyError'] = tmp['Spot'] - tmp['Forecast']
        # Creating day date to groupby day
        tmp['Day'] = tmp['Date'].dt.date
        # Calculate daily absolute error
        tmp['AbsDailyError'] = tmp.groupby(['Country', 'Day'])['AbsDailyError'].transform('mean')
        tmp['AbsDailyError'] = abs(tmp['AbsDailyError'])
        # Selecting columns
        tmp = tmp[['Day', 'Country', 'AbsDailyError']]
        tmp = tmp.drop_duplicates()
        # Calculating 30-day rolling average
        tmp2 = tmp.set_index('Day').groupby('Country').rolling(30).mean().round(2)
        tmp2 = tmp2.groupby('Country').tail(1)
        tmp2.rename(columns={'AbsDailyError': 'AbsDailyError30MA'}, inplace=True)
        # Calculating 365-day rolling average
        tmp3 = tmp.set_index('Day').groupby('Country').rolling(365).mean().round(2)
        tmp3 = tmp3.groupby('Country').tail(1)
        tmp3.rename(columns={'AbsDailyError': 'AbsDailyError365MA'}, inplace=True)
        # Merging
        tmp = pd.merge(tmp2, tmp3, how='left', on=['Country', 'Day'])
        print('Calculated 30-day and 365-day moving average values of absolute daily error')
        return tmp

    def calculate30And365AbsHourlyError(dataframe):
        tmp = df.copy()
        # Calculating error
        tmp['HourlyAbsError30MA'] = tmp['Spot'] - tmp['Forecast']
        # Creating day date to groupby day
        tmp['Day'] = tmp['Date'].dt.date
        # Calculate hourly absolute error
        tmp['HourlyAbsError30MA'] = abs(tmp['HourlyAbsError30MA'])
        # Calculating daily mean error
        tmp['HourlyAbsError30MA'] = tmp.groupby(['Country', 'Day'])['HourlyAbsError30MA'].transform('mean')
        # Selecting columns
        tmp = tmp[['Day', 'Country', 'HourlyAbsError30MA']]
        tmp = tmp.drop_duplicates()
        # Calculating 30-day rolling average
        tmp2 = tmp.set_index('Day').groupby('Country').rolling(30).mean().round(2)
        tmp2 = tmp2.groupby('Country').tail(1)
        tmp2.rename(columns={'HourlyAbsError30MA': 'AbsHourlyError30MA'}, inplace=True)
        # Calculating 365-day rolling average
        tmp3 = tmp.set_index('Day').groupby('Country').rolling(365).mean().round(2)
        tmp3 = tmp3.groupby('Country').tail(1)
        tmp3.rename(columns={'HourlyAbsError30MA': 'AbsHourlyError365MA'}, inplace=True)
        # Merging
        tmp = pd.merge(tmp2, tmp3, how='left', on=['Country', 'Day'])
        print('Calculated 30-day and 365-day moving average values of absolute hourly error')
        return tmp


    # =============================================================================
    # Calculate full out-of-sample evaluation metrics
    # =============================================================================

    def calculateRMAE(dataframe, naive2=False, naive3=False):
        tmp = dataframe.copy()
        
        if naive3 == True: # naive forecast that uses different spot prices depending on day of the week
            # Calculating weekday
            tmp['Weekday'] = tmp['Date'].dt.strftime('%A')
            # Naive absolute forecasts (tue, wed, thu, fr = d-1 and sat, sun, mon = d-7)
            tmp['SpotLagged7or1'] = np.where((tmp['Weekday'] == 'Tuesday') |
                                            (tmp['Weekday'] == 'Wednesday') |
                                            (tmp['Weekday'] == 'Thursday') |
                                            (tmp['Weekday'] == 'Friday'),
                                            tmp.groupby('Country')['Spot'].shift(24),
                                            tmp.groupby('Country')['Spot'].shift(7*24))
            # Calculating MAE 
            tmp['AbsError'] = abs(tmp['Spot'] - tmp['Forecast'])
            tmp['MAE'] = tmp.groupby('Country')['AbsError'].transform('mean')
            # Calculating naive MAE
            tmp['NaiveAbsError'] = abs(tmp['Spot'] - tmp['SpotLagged7or1'])
            tmp['MAE_Naive'] = tmp.groupby('Country')['NaiveAbsError'].transform('mean')
            # Calculating rMAE
            tmp['rMAE_3'] = round(tmp['MAE'] / tmp['MAE_Naive'], 2)
            # Selecting subset
            tmp = tmp[['Country', 'rMAE_3']].drop_duplicates()
            return tmp
            
        else: # naive forecast that uses spot price of current day - 7
            # Calculating lagged spot
            tmp['SpotLagged7'] = tmp.groupby('Country')['Spot'].shift(7*24)
            # Calculating MAE 
            tmp['AbsError'] = abs(tmp['Spot'] - tmp['Forecast'])
            tmp['MAE'] = tmp.groupby('Country')['AbsError'].transform('mean')
            # Calculating naive MAE
            tmp['NaiveAbsError'] = abs(tmp['Spot'] - tmp['SpotLagged7'])
            tmp['MAE_Naive'] = tmp.groupby('Country')['NaiveAbsError'].transform('mean')
            # Calculating rMAE
            tmp['rMAE_2'] = round(tmp['MAE'] / tmp['MAE_Naive'], 2)
            # Selecting subset
            tmp = tmp[['Country', 'rMAE_2']].drop_duplicates()
            return tmp
        print('Calculated RMAE value')

    annualRMAE2 = calculateRMAE(dataframe=df).reset_index(drop=True)
    annualRMAE3 = calculateRMAE(dataframe=df, naive3=True).reset_index(drop=True)
    annualRMAE = pd.merge(annualRMAE2, annualRMAE3, how='left', on='Country')

    # =============================================================================
    # Calculate monthly metrics
    # =============================================================================

    def calculateMonthlyRMAE(dataframe, naive2=False, naive3=False):
        tmp = df.copy()
        if naive3 == True: # naive forecast that uses different spot prices depending on day of the week
            # Calculating month, year and weekdate
            tmp['Month'] = tmp['Date'].dt.month_name()
            tmp['Year'] = tmp['Date'].dt.year
            tmp['Weekday'] = tmp['Date'].dt.strftime('%A')
            # Naive absolute forecasts (tue, wed, thu, fr = d-1 and sat, sun, mon = d-7)
            tmp['SpotLagged7or1'] = np.where((tmp['Weekday'] == 'Tuesday') |
                                            (tmp['Weekday'] == 'Wednesday') |
                                            (tmp['Weekday'] == 'Thursday') |
                                            (tmp['Weekday'] == 'Friday'),
                                            tmp.groupby('Country')['Spot'].shift(24),
                                            tmp.groupby('Country')['Spot'].shift(7*24))
            # Calculating MAE 
            tmp['AbsError'] = abs(tmp['Spot'] - tmp['Forecast'])
            tmp['MAE'] = tmp.groupby(['Country', 'Year', 'Month'])['AbsError'].transform('mean')
            # Calculating naive MAE
            tmp['NaiveAbsError'] = abs(tmp['Spot'] - tmp['SpotLagged7or1'])
            tmp['MAE_Naive'] = tmp.groupby(['Country', 'Year', 'Month'])['NaiveAbsError'].transform('mean')
            # Calculating rMAE
            tmp['rMAE_3'] = round(tmp['MAE'] / tmp['MAE_Naive'], 2)
            # Selecting subset
            tmp['YearMon'] = tmp['Month'].astype(str) + '-' + tmp['Year'].astype(str)
            tmp = tmp[['Country', 'YearMon', 'rMAE_3']].drop_duplicates()
            print('Calculated monthly RMAE values')
            return tmp
        
        else: # naive forecast that uses spot price of current day - 7
            # Calculating month and year
            tmp['Month'] = tmp['Date'].dt.month_name()
            tmp['Year'] = tmp['Date'].dt.year
            # Calculating lagged spot
            tmp['SpotLagged7'] = tmp.groupby('Country')['Spot'].shift(7*24)
            # Calculating MAE 
            tmp['AbsError'] = abs(tmp['Spot'] - tmp['Forecast'])
            tmp['MAE'] = tmp.groupby(['Country', 'Year', 'Month'])['AbsError'].transform('mean')
            # Calculating naive MAE
            tmp['NaiveAbsError'] = abs(tmp['Spot'] - tmp['SpotLagged7'])
            tmp['MAE_Naive'] = tmp.groupby(['Country', 'Year', 'Month'])['NaiveAbsError'].transform('mean')
            # Calculating rMAE
            tmp['rMAE_2'] = round(tmp['MAE'] / tmp['MAE_Naive'], 2)
            # Selecting subset
            tmp['YearMon'] = tmp['Month'].astype(str) + '-' + tmp['Year'].astype(str)
            tmp = tmp[['Country', 'YearMon', 'rMAE_2']].drop_duplicates()
            print('Calculated monthly RMAE values')
            return tmp

    def calculateMonthlyMAE(dataframe):
        tmp = dataframe.copy()
        # Calculating month, year and weekdate
        tmp['Month'] = tmp['Date'].dt.month_name()
        tmp['Year'] = tmp['Date'].dt.year
        # Calculating absolute error
        tmp['AbsError'] = abs(tmp['Spot'] - tmp['Forecast'])
        # Calculating mean absolute error
        tmp['MAE'] = tmp.groupby(['Country', 'Year', 'Month'])['AbsError'].transform('mean').round(2)
        # Selecting subset
        tmp['YearMon'] = tmp['Month'].astype(str) + '-' + tmp['Year'].astype(str)
        # Selecting columns
        tmp = tmp[['Country', 'YearMon', 'MAE']].drop_duplicates()
        print('Calculated monthly MAE values')
        return tmp

    def calculateMonthlyRMSE(dataframe):
        tmp = dataframe.copy()
        # Calculating month, year and weekdate
        tmp['Month'] = tmp['Date'].dt.month_name()
        tmp['Year'] = tmp['Date'].dt.year
        # Calculating root mean squared error
        tmp['AbsErrorSquared'] = (tmp['Spot'] - tmp['Forecast'])**2
        tmp['RMSE'] = tmp.groupby(['Country', 'Year', 'Month'])['AbsErrorSquared'].transform('mean')
        tmp['RMSE'] = tmp.groupby(['Country', 'Year', 'Month'])['RMSE'].apply(np.sqrt).round(2)
        # Selecting subset
        tmp['YearMon'] = tmp['Month'].astype(str) + '-' + tmp['Year'].astype(str)
        # Selecting columns
        tmp = tmp[['Country', 'YearMon', 'RMSE']].drop_duplicates()
        print('Calculated monthly RMSE values')
        return tmp

    def calculateAvgHourlyShape():
        tmp = forecastData[['VALUEDATETIME', 'POWERPRICES_NL_Sim_1', 'POWERPRICES_DE_Sim_1', 'POWERPRICES_FR_Sim_1', 'POWERPRICES_BE_Sim_1']].copy()
        # Renaming columns and assigning values to new dataframe
        tmp = tmp.rename(columns=
                            {
                                'VALUEDATETIME': 'Date',
                                'POWERPRICES_NL_Sim_1': 'NL',
                                'POWERPRICES_DE_Sim_1': 'DE',
                                'POWERPRICES_FR_Sim_1': 'FR',
                                'POWERPRICES_BE_Sim_1': 'BE'
                            }
        )
        # Adding date columns
        tmp['Date'] = pd.to_datetime(tmp['Date'], format='%Y-%m-%d %H:%M')
        # Transposing columns 
        tmp = pd.melt(tmp, 
                    id_vars='Date',
                    var_name = 'Country',
                    value_vars=['NL', 'DE', 'FR', 'BE'], 
                    value_name='Forecast')
        # Merging spot prices
        tmp = pd.merge(tmp, df[['Date', 'Country', 'Spot']], how='left', on=['Date', 'Country'])
        # Hourly column
        tmp['Hour'] = tmp['Date'].dt.hour
        tmp['Month'] = tmp['Date'].dt.to_period('M')
        tmp['Weekday'] = tmp['Date'].dt.weekday + 1 # +1 since monday = 0 using this function
        # Calculate hourly average per month-year per country
        tmp['Forecast'] = tmp.groupby(['Country', 'Month', 'Weekday', 'Hour'])['Forecast'].transform('mean').round(2)
        tmp['Spot'] = tmp.groupby(['Country', 'Month', 'Weekday', 'Hour'])['Spot'].transform('mean').round(2)
        # Unique values
        tmp = tmp.drop_duplicates(subset=['Country', 'Forecast', 'Spot', 'Hour', 'Month', 'Weekday'])
        # Sorting dataframe
        tmp = tmp.sort_values(by=['Country', 'Month', 'Weekday', 'Hour'])
        print('Calculated average hourly shape values')
        return tmp

    # =============================================================================
    # Generating data using functions above
    # =============================================================================
    # Calculating daily forecast and daily spot
    baseloadPriceAndForecast = calculateDailySpotAndForecast(dataframe=df).reset_index()

    # Creating dataframe with the daily bias, abs. daily error and abs. hourly 
    dailyErrors = pd.concat([#calculateDailySpotAndForecast(dataframe=df),
                            calculateDailyBias(dataframe=df),
                            calculateAbsDailyError(dataframe=df),
                            calculateAbsHourlyError(dataframe=df)],
                            axis=1,
                            sort=False).reset_index()

    # Create dataframe with 30-day and 365-day averages
    average30And365DailyErrors = pd.concat([calculate30And365DailyBias(dataframe=df),
                                            calculate30And365AbsDailyError(dataframe=df),
                                            calculate30And365AbsHourlyError(dataframe=df)],
                                        axis=1,
                                        sort=False).reset_index()

    # Monthly metrics
    monthlyRMAE = calculateMonthlyRMAE(dataframe=df, naive3=True)
    monthlyMAE = calculateMonthlyMAE(dataframe=df)
    monthlyRMSE = calculateMonthlyRMSE(dataframe=df)
    # Concatenating
    monthlyMetrics = pd.merge(monthlyRMAE, monthlyMAE, how='left', on=['Country', 'YearMon'])
    monthlyMetrics = pd.merge(monthlyMetrics, monthlyRMSE, how='left', on=['Country', 'YearMon'])

    # Creating dataframe with average hourly shape (Jorim's request)
    avgHourlyShape = calculateAvgHourlyShape()

    # =============================================================================
    # Saving files - they replace the latest files 
    # =============================================================================
    print('Saving files to output folder and archive folder...')
    # Saving files and overwriting existing ones
    baseloadPriceAndForecast.to_csv(os.path.join(outputFolder, 'baseLoadPricesAndForecast.csv'), index=False)
    baseloadPriceAndForecast.to_csv(os.path.join(outputFolder_BI, 'baseLoadPricesAndForecast.csv'), index=False)

    dailyErrors.to_csv(os.path.join(outputFolder, 'dailyErrors.csv'), index=False)
    dailyErrors.to_csv(os.path.join(outputFolder_BI, 'dailyErrors.csv'), index=False)

    gateClosure.to_csv(os.path.join(outputFolder, 'gateClosure.csv'), index=False)
    gateClosure.to_csv(os.path.join(outputFolder_BI, 'gateClosure.csv'), index=False)

    monthlyMetrics.to_csv(os.path.join(outputFolder, 'monthlyMetrics.csv'), index=False)
    monthlyMetrics.to_csv(os.path.join(outputFolder_BI, 'monthlyMetrics.csv'), index=False)

    average30And365DailyErrors.to_csv(os.path.join(outputFolder, 'avg30and365Errors.csv'), index=False)
    average30And365DailyErrors.to_csv(os.path.join(outputFolder_BI, 'avg30and365Errors.csv'), index=False)

    avgHourlyShape.to_csv(os.path.join(outputFolder, 'avgHourlyShape.csv'), index=False)
    avgHourlyShape.to_csv(os.path.join(outputFolder_BI, 'avgHourlyShape.csv'), index=False)

    # =============================================================================
    # Calculating additional error metrics for all models
    # VERY POOR CODING BUT IT SUCKS TO DO THIS
    # =============================================================================
    # MAE
    tmp = gateClosure.copy()
    tmp = tmp.pivot_table(index=['Date', 'Country'], columns='Model', values='Forecast').reset_index()
    tmp = tmp.sort_values(by=['Country', 'Date'])
    # Belgium
    BE = tmp[tmp['Country'] == 'BE'].copy()
    BE.drop(columns={'ECOpCor'}, axis=1, inplace=True)
    BE = BE.dropna(subset=['ECEns', 'ECOp', 'ECOpFB', 'Reuters'])
    # Calculating MAE
    modelList = ['ECEns', 'ECOp', 'ECOpFB', 'Reuters']
    emptyList = []
    for model in modelList:
        MAE = abs(BE[model] - BE['Spot'])
        MAE = round(MAE.mean(), 2)
        emptyList.append({'Country': 'BE',
                        'Model': model, 
                        'MAE': MAE})
    BE = pd.DataFrame(emptyList)
    # Netherlands
    NL = tmp[tmp['Country'] == 'NL'].copy()
    NL = NL.dropna(subset=['ECEns', 'ECOp', 'ECOpCor', 'ECOpFB', 'Reuters'])
    # Calculating MAE
    modelList = ['ECEns', 'ECOp', 'ECOpCor', 'ECOpFB', 'Reuters']
    emptyList = []
    for model in modelList:
        MAE = abs(NL[model] - NL['Spot'])
        MAE = round(MAE.mean(), 2)
        emptyList.append({'Country': 'NL',
                        'Model': model, 
                        'MAE': MAE})
    NL = pd.DataFrame(emptyList)
    # Germany
    DE = tmp[tmp['Country'] == 'DE'].copy()
    DE.drop(columns={'ECOpCor', 'Reuters'}, axis=1, inplace=True)
    DE = DE.dropna(subset=['ECEns', 'ECOp', 'ECOpFB'])
    # Calculating MAE
    modelList = ['ECEns', 'ECOp', 'ECOpFB']
    emptyList = []
    for model in modelList:
        MAE = abs(DE[model] - DE['Spot'])
        MAE = round(MAE.mean(), 2)
        emptyList.append({'Country': 'DE',
                        'Model': model, 
                        'MAE': MAE})
    DE = pd.DataFrame(emptyList)
    # France
    FR = tmp[tmp['Country'] == 'FR'].copy()
    FR.drop(columns={'ECOpCor'}, axis=1, inplace=True)
    FR = FR.dropna(subset=['ECEns', 'ECOp', 'ECOpFB', 'Reuters'])
    # Calculating MAE
    modelList = ['ECEns', 'ECOp', 'ECOpFB', 'Reuters']
    emptyList = []
    for model in modelList:
        MAE = abs(FR[model] - FR['Spot'])
        MAE = round(MAE.mean(), 2)
        emptyList.append({'Country': 'FR',
                        'Model': model, 
                        'MAE': MAE})
    FR = pd.DataFrame(emptyList)
    # Combining data
    MAEList = [BE, DE, FR, NL]
    MAEList = pd.concat(MAEList)
    MAEList = MAEList.pivot_table(index='Country', columns='Model', values='MAE')
    MAEList.insert(loc=0, column='Metric', value='MAE')

    # ----------------------------------------------------------------------------------
    # RMSE
    # Belgium
    BE = tmp[tmp['Country'] == 'BE'].copy()
    BE.drop(columns={'ECOpCor'}, axis=1, inplace=True)
    BE = BE.dropna(subset=['ECEns', 'ECOp', 'ECOpFB', 'Reuters'])
    # Calculating RMSE
    modelList = ['ECEns', 'ECOp', 'ECOpFB', 'Reuters']
    emptyList = []
    for model in modelList:
        RMSE = (BE[model] - BE['Spot'])**2
        RMSE = RMSE.mean()
        RMSE = round(math.sqrt(RMSE), 2)
        emptyList.append({'Country': 'BE',
                        'Model': model, 
                        'RMSE': RMSE})
    BE = pd.DataFrame(emptyList)
    # Netherlands
    NL = tmp[tmp['Country'] == 'NL'].copy()
    NL = NL.dropna(subset=['ECEns', 'ECOp', 'ECOpCor', 'ECOpFB', 'Reuters'])
    # Calculating RMSE
    modelList = ['ECEns', 'ECOp', 'ECOpCor', 'ECOpFB', 'Reuters']
    emptyList = []
    for model in modelList:
        RMSE = (NL[model] - NL['Spot'])**2
        RMSE = RMSE.mean()
        RMSE = round(math.sqrt(RMSE), 2)
        emptyList.append({'Country': 'NL',
                        'Model': model, 
                        'RMSE': RMSE})
    NL = pd.DataFrame(emptyList)
    # Germany
    DE = tmp[tmp['Country'] == 'DE'].copy()
    DE.drop(columns={'ECOpCor', 'Reuters'}, axis=1, inplace=True)
    DE = DE.dropna(subset=['ECEns', 'ECOp', 'ECOpFB'])
    # Calculating RMSE
    modelList = ['ECEns', 'ECOp', 'ECOpFB']
    emptyList = []
    for model in modelList:
        RMSE = (DE[model] - DE['Spot'])**2
        RMSE = RMSE.mean()
        RMSE = round(math.sqrt(RMSE), 2)
        emptyList.append({'Country': 'DE',
                        'Model': model, 
                        'RMSE': RMSE})
    DE = pd.DataFrame(emptyList)
    # France
    FR = tmp[tmp['Country'] == 'FR'].copy()
    FR.drop(columns={'ECOpCor'}, axis=1, inplace=True)
    FR = FR.dropna(subset=['ECEns', 'ECOp', 'ECOpFB', 'Reuters'])
    # Calculating RMSE
    modelList = ['ECEns', 'ECOp', 'ECOpFB', 'Reuters']
    emptyList = []
    for model in modelList:
        RMSE = (FR[model] - FR['Spot'])**2
        RMSE = RMSE.mean()
        RMSE = round(math.sqrt(RMSE), 2)
        emptyList.append({'Country': 'FR',
                        'Model': model, 
                        'RMSE': RMSE})
    FR = pd.DataFrame(emptyList)
    # Combining data
    RMSEList = [BE, DE, FR, NL]
    RMSEList = pd.concat(RMSEList)
    RMSEList = RMSEList.pivot_table(index='Country', columns='Model', values='RMSE')
    RMSEList.insert(loc=0, column='Metric', value='RMSE')

    # ----------------------------------------------------------------------------------
    # RMAE
    # Belgium
    BE = tmp[tmp['Country'] == 'BE'].copy()
    BE.drop(columns={'ECOpCor'}, axis=1, inplace=True)
    BE = BE.dropna(subset=['ECEns', 'ECOp', 'ECOpFB', 'Reuters'])
    # Calculating weekday
    BE['Weekday'] = BE['Date'].dt.strftime('%A')
    # Naive absolute forecasts (tue, wed, thu, fr = d-1 and sat, sun, mon = d-7)
    BE['SpotLagged7or1'] = np.where((BE['Weekday'] == 'Tuesday') |
                                    (BE['Weekday'] == 'Wednesday') |
                                    (BE['Weekday'] == 'Thursday') |
                                    (BE['Weekday'] == 'Friday'),
                                    BE.groupby('Country')['Spot'].shift(24),
                                    BE.groupby('Country')['Spot'].shift(7*24))
    # Calculating RMAE 
    modelList = ['ECEns', 'ECOp', 'ECOpFB', 'Reuters']
    emptyList = []
    for model in modelList:
        MAE = abs(BE['Spot'] - BE[model])
        MAE = MAE.mean()
        naiveMAE = abs(BE['Spot'] - BE['SpotLagged7or1'])
        naiveMAE = naiveMAE.mean()
        RMAE = round(MAE / naiveMAE, 2)
        emptyList.append({'Country': 'BE',
                        'Model': model, 
                        'RMAE': RMAE})
    BE = pd.DataFrame(emptyList)
    # Netherlands
    NL = tmp[tmp['Country'] == 'NL'].copy()
    NL = NL.dropna(subset=['ECEns', 'ECOp', 'ECOpCor', 'ECOpFB', 'Reuters'])
    # Calculating weekday
    NL['Weekday'] = NL['Date'].dt.strftime('%A')
    # Naive absolute forecasts (tue, wed, thu, fr = d-1 and sat, sun, mon = d-7)
    NL['SpotLagged7or1'] = np.where((NL['Weekday'] == 'Tuesday') |
                                    (NL['Weekday'] == 'Wednesday') |
                                    (NL['Weekday'] == 'Thursday') |
                                    (NL['Weekday'] == 'Friday'),
                                    NL.groupby('Country')['Spot'].shift(24),
                                    NL.groupby('Country')['Spot'].shift(7*24))
    # Calculating RMAE 
    modelList = ['ECEns', 'ECOp', 'ECOpCor', 'ECOpFB', 'Reuters']
    emptyList = []
    for model in modelList:
        MAE = abs(NL['Spot'] - NL[model])
        MAE = MAE.mean()
        naiveMAE = abs(NL['Spot'] - NL['SpotLagged7or1'])
        naiveMAE = naiveMAE.mean()
        RMAE = round(MAE / naiveMAE, 2)
        emptyList.append({'Country': 'NL',
                        'Model': model, 
                        'RMAE': RMAE})
    NL = pd.DataFrame(emptyList)
    # Germany
    DE = tmp[tmp['Country'] == 'DE'].copy()
    DE.drop(columns={'ECOpCor', 'Reuters'}, axis=1, inplace=True)
    DE = DE.dropna(subset=['ECEns', 'ECOp', 'ECOpFB'])
    # Calculating weekday
    DE['Weekday'] = DE['Date'].dt.strftime('%A')
    # Naive absolute forecasts (tue, wed, thu, fr = d-1 and sat, sun, mon = d-7)
    DE['SpotLagged7or1'] = np.where((DE['Weekday'] == 'Tuesday') |
                                    (DE['Weekday'] == 'Wednesday') |
                                    (DE['Weekday'] == 'Thursday') |
                                    (DE['Weekday'] == 'Friday'),
                                    DE.groupby('Country')['Spot'].shift(24),
                                    DE.groupby('Country')['Spot'].shift(7*24))
    # Calculating RMAE 
    modelList = ['ECEns', 'ECOp', 'ECOpFB']
    emptyList = []
    for model in modelList:
        MAE = abs(DE['Spot'] - DE[model])
        MAE = MAE.mean()
        naiveMAE = abs(DE['Spot'] - DE['SpotLagged7or1'])
        naiveMAE = naiveMAE.mean()
        RMAE = round(MAE / naiveMAE, 2)
        emptyList.append({'Country': 'DE',
                        'Model': model, 
                        'RMAE': RMAE})
    DE = pd.DataFrame(emptyList)
    # France
    FR = tmp[tmp['Country'] == 'FR'].copy()
    FR.drop(columns={'ECOpCor'}, axis=1, inplace=True)
    FR = FR.dropna(subset=['ECEns', 'ECOp', 'ECOpFB', 'Reuters'])
    # Calculating weekday
    FR['Weekday'] = FR['Date'].dt.strftime('%A')
    # Naive absolute forecasts (tue, wed, thu, fr = d-1 and sat, sun, mon = d-7)
    FR['SpotLagged7or1'] = np.where((FR['Weekday'] == 'Tuesday') |
                                    (FR['Weekday'] == 'Wednesday') |
                                    (FR['Weekday'] == 'Thursday') |
                                    (FR['Weekday'] == 'Friday'),
                                    FR.groupby('Country')['Spot'].shift(24),
                                    FR.groupby('Country')['Spot'].shift(7*24))
    # Calculating RMAE 
    modelList = ['ECEns', 'ECOp', 'ECOpFB', 'Reuters']
    emptyList = []
    for model in modelList:
        MAE = abs(FR['Spot'] - FR[model])
        MAE = MAE.mean()
        naiveMAE = abs(FR['Spot'] - FR['SpotLagged7or1'])
        naiveMAE = naiveMAE.mean()
        RMAE = round(MAE / naiveMAE, 2)
        emptyList.append({'Country': 'FR',
                        'Model': model, 
                        'RMAE': RMAE})
    FR = pd.DataFrame(emptyList)
    # Combining data
    RMAEList = [BE, DE, FR, NL]
    RMAEList = pd.concat(RMAEList)
    RMAEList = RMAEList.pivot_table(index='Country', columns='Model', values='RMAE')
    RMAEList.insert(loc=0, column='Metric', value='RMAE')

    # ----------------------------------------------------------------------------------
    # Conatenating MAE, RMSE, rMAE into 1 table
    modelList = [MAEList, RMSEList, RMAEList]
    modelErrors = pd.concat(modelList)
    modelErrors = modelErrors.sort_values(by='Country').reset_index()
    # Saving
    modelErrors.to_csv(os.path.join(outputFolder, 'modelErrors.csv'), index=False)