import os, xgboost
import pandas as pd
from datetime import datetime, timedelta, date
from glob import glob
import numpy as np
import multiprocessing
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from numpy import cumsum, log, polyfit, sqrt, std, subtract
from numpy.random import randn
from statsmodels.tsa.stattools import adfuller
import statsmodels.api as sm
import matplotlib.pyplot as plt
from scipy import interpolate as interp
from sklearn.linear_model import LinearRegression
import random


def read_momData(momFName):
    mom_cols = ['VALUEDATETIME','POWERPRICES_NL','POWERPRICES_DE','POWERPRICES_BE','POWERPRICES_FR','NL_CONSUMPTION','NL_SOLAR','NL_ONSHORE_WIND',
                'DE_CONSUMPTION','DE_SOLAR','DE_ONSHORE_WIND', 'FLOW_NLDE', 'FLOW_NLBE', 'NL_COAL', 'NL_GAS', 'DE_COAL', 'DE_LIGNITE','DE_GAS']
    try:
      for fileName in glob(momFName):
        fileNameDaily = fileName.replace('_HourlyOutput','_DailyOutput')
        mom_hourly = pd.read_csv(fileName, usecols=mom_cols, sep=";")
        mom_daily = pd.read_csv(fileNameDaily, sep=";")
    except Exception as e:
      print(f'Exception occured: {e}')

    mom_hourly['VALUEDATETIME'] = pd.to_datetime(mom_hourly['VALUEDATETIME'], format = '%Y-%m-%d %H:%M')
    mom_hourly['VALUEDATE'] = pd.to_datetime(mom_hourly['VALUEDATETIME'].dt.date)
    mom_daily['VALUEDATE'] = pd.to_datetime(mom_daily['VALUEDATETIME'])
    mom_daily.rename(columns={'GAS':'GAS_PRICE'}, inplace=True)

    mom_hourly = pd.merge(left = mom_hourly, right = mom_daily[['VALUEDATE','GAS_PRICE']], left_on=['VALUEDATE'], right_on=['VALUEDATE'])

    mom_hourly['Weekend'] = (mom_hourly['VALUEDATETIME'].dt.dayofweek>=5)*1 #Saturday=5, Sunday=6
    mom_hourly['Hour'] = mom_hourly['VALUEDATETIME'].dt.hour
    mom_hourly['Month'] = mom_hourly['VALUEDATETIME'].dt.month    
    mom_hourly['Quarter'] = mom_hourly['VALUEDATETIME'].dt.quarter
    #mom_hourly['NL_DE_SPREAD'] = mom_hourly['POWERPRICES_NL'] - mom_hourly['POWERPRICES_DE']
    #mom_hourly['DE_FR_SPREAD'] = mom_hourly['POWERPRICES_DE'] - mom_hourly['POWERPRICES_FR']
    mom_hourly['NL_RESLOAD'] = mom_hourly['NL_CONSUMPTION'] - mom_hourly['NL_SOLAR'] - mom_hourly['NL_ONSHORE_WIND']
    mom_hourly['DE_RESLOAD'] = mom_hourly['DE_CONSUMPTION'] - mom_hourly['DE_SOLAR'] - mom_hourly['DE_ONSHORE_WIND']
    mom_hourly['Season'] = mom_hourly['Month'].apply(lambda x: 'Summer' if (x>=4 and x<=9) else 'Winter')

    #dummyCols = ['Weekend','Season']
    #MOMHist['POWERPRICES_NL_Diff'] = MOMHist['SpotPower_NL'] - MOMHist['POWERPRICES_NL']
    mom_hourly['HourQuarter'] = 'Q'+mom_hourly['Quarter'].astype(str) +'_' +mom_hourly['Hour'].astype(str)     
    #dummyDF = pd.get_dummies(MOMHist[dummyCols], columns=dummyCols)*1 # For additive dummies
    dummyDF = pd.get_dummies(mom_hourly['HourQuarter']) * 1
    dummyDF.index = mom_hourly['VALUEDATETIME']
    ordered_cols = [f'Q{q}_{h}' for q in range(1, 5) for h in range(24)]
    dummyDF = dummyDF.reindex(columns=ordered_cols, fill_value=0)

    # dummyCols = ['Hour','Quarter']
    # dummyDF = pd.get_dummies(mom_hourly[dummyCols], columns=dummyCols)*1
    # dummyDF.index = mom_hourly.index
    mom_hourly = pd.merge(left=mom_hourly, right=dummyDF,left_on=['VALUEDATETIME'], right_index=True)


    return mom_hourly, fileName, list(dummyDF.columns)


def prepareTrainingSet(momFPath, PF_loc):
    trainSampleDays = 365 # Days
    momFName = os.path.join(momFPath, 'Daily_*_BASE CASE_*_HourlyOutput1.csv')
    print(f'Reading file {momFName} for Model Training')
    mom_hourly, fileName, dummyCols = read_momData(momFName)
    runTimeStr = fileName.split('/')[-1].split('_')[1][0:-4]
    runDate = datetime.strptime(runTimeStr,'%Y%m%d')
    trainStartDate = runDate - timedelta(days=trainSampleDays)
    mom_hourly = mom_hourly[(mom_hourly['VALUEDATETIME']>=trainStartDate) & (mom_hourly['VALUEDATETIME']<runDate)].copy()

    # Get the actual (realized) spot prices
    DA_priceData = pd.read_csv(PF_loc, sep=';',usecols=['Date','SpotPower_NL','SpotPower_BE'], decimal=',',thousands='.')
    DA_priceData['Datehour'] = pd.to_datetime(DA_priceData['Date'], dayfirst=True)
    DA_priceData = DA_priceData.drop_duplicates(['Datehour'],keep= 'last')
    DA_priceData.drop(columns=['Date'], inplace=True)
    DA_priceData.set_index('Datehour', inplace=True, drop=True)
    #DA_priceData['Actual_NL_DE_SPREAD']   = DA_priceData['SpotPower_NL'] - DA_priceData['SpotPower_DE']

    # Merge the actual and modeled DFs
    TrainDF = pd.merge(left=mom_hourly, right=DA_priceData, left_on='VALUEDATETIME', right_on='Datehour', how='inner')
    return TrainDF, fileName, DA_priceData, dummyCols


# The Hurst exponent, H, measures the long-term memory of a time series, characterising it as either mean-reverting, 
#trending or a random walk. H is a number between 0 and 1, with H < 0.5 indicating mean reversion, H > 0.5 indicating a 
#trending time series and H = 0.5 indicating a random walk.

## CURRENTLY NOT BEING USED ###################
def MR_Stationarity_Test(residualsSeries):

    def get_hurst_exponent(time_series, max_lag=20):
        """Returns the Hurst Exponent of the time series"""
        lags = range(1, max_lag)
        # variances of the lagged differences
        tau = [np.std(np.subtract(time_series[lag:], time_series[:-lag])) for lag in lags]
        # calculate the slope of the log plot -> the Hurst Exponent
        reg = np.polyfit(np.log(lags), np.log(tau), 1)
        return reg[0]

    #Test for mean reversion using hurst_exponent
    for lag in [3, 5, 10, 24, 2*24, 7*24, 30*24]:
        hurst_exp = get_hurst_exponent(residualsSeries.values, lag)
        print(f"Hurst exponent with {lag} lags: {hurst_exp:.4f}")

    # The residuals time series exhibits a strong Mean-Reversion property
        
    #Test the residuals TS for stationarity using adfuller test
    df_stationarityTest = adfuller(residualsSeries, autolag='AIC')
    print("p-value: ", df_stationarityTest[1])
    print('Length of Sample is:',len(residualsSeries))




#Literature:
#https://advancesindifferenceequations.springeropen.com/articles/10.1186/s13662-017-1234-y
#https://math.nyu.edu/~avellane/Lecture5Quant.pdf, Slide 16
#https://www.statisticshowto.com/wp-content/uploads/2016/01/Calibrating-the-Ornstein.pdf

## CURRENTLY NOT BEING USED ###################

def calibrateMeanRevertingModel(residualsSeries):
    Xt = residualsSeries
    XtMinus1 = np.roll(Xt,1)
    XtMinus1 = sm.add_constant(XtMinus1)

    model = sm.OLS(Xt,XtMinus1).fit()

    Beta = model.params[1]
    constant = model.params[0]

    MeanReversionRate = -np.log(Beta)
    #print('Mean Reversion Rate is:',MeanReversionRate)
    halflife = log(2) / MeanReversionRate
    #print('halflife is:',halflife)

    mu = Beta/(1-constant)
    #print('Long run mean is:',mu)

    Error_Term = Xt - model.predict()
    Std_Errors = np.std(Error_Term)
    sigma = Std_Errors*( np.sqrt(2*MeanReversionRate / (1-np.exp(-2*MeanReversionRate) ) ))
    #print('sigma is',sigma)

    #print('\n\n',model.summary())
    return MeanReversionRate, mu, sigma



## CURRENTLY NOT BEING USED ###################

# Although the calibrated long run mean (in previous section) of the residuals is not exactly zero, however, we would force 
# the error simulations to have a long run mean (mu) as Zero so as to not have changed the intrinsic values of the curve. 
# simulate Ornstein-Uhlenbeck Process
def simulateResiduals_OHProcess(MeanReversionRate, mu, sigma, nSims, nSteps):
    t_0 = 0 # define model parameters
    t_end = 1
    length = nSteps
    theta = MeanReversionRate
    mu = 0 #Setting the long run mean of the errors at zero
    sigma = sigma
    t = np.linspace(t_0,t_end,length) # define time axis
    dt = np.mean(np.diff(t))
    y = np.zeros(length)

    def crateSimulation():
        y0 = np.random.normal(loc=0.0,scale=1.0) # initial condition
        drift = lambda y,t: theta*(mu-y) # define drift term
        diffusion = lambda y,t: sigma # define diffusion term
        noise = np.random.normal(loc=0.0,scale=1.0,size=length)*np.sqrt(dt) #define noise process
        # solve SDE

        for i in range(1,length):
            y[i] = y[i-1] + drift(y[i-1],i*dt)*dt + diffusion(y[i-1],i*dt)*noise[i]
        return y
    x = 1
    NonDetErrors=pd.DataFrame()
    plt.figure(figsize=(20,7))
    while x <= nSims:
        NonDetErrors['Error_Sim_'+str(x)] = crateSimulation()
        plt.plot(NonDetErrors['Error_Sim_'+str(x)])
        x += 1

    plt.show()
    return NonDetErrors


def prepareTestSet(momFPath, simNo):
    momFName = os.path.join(momFPath, f'Daily_*_BASE CASE_*_HourlyOutput{simNo}.csv')
    print(f'Reading file {momFName} for Model Prediction')
    mom_hourly, _ , _  = read_momData(momFName)
    return mom_hourly

def run_simulation(simN, model, xCols, pred_mom_path):
    TestSet = prepareTestSet(pred_mom_path, simN)
    #TestSet = TestSet[TestSet['VALUEDATETIME'].dt.year == 2025].copy()
    X_test = TestSet[xCols]
    y_test = model.predict(X_test)
    return simN, y_test, TestSet #TestSet['VALUEDATETIME'], TestSet['POWERPRICES_NL'].values

def fitAndPredict(train_mom_path, pred_mom_path, nSimsPred, PF_loc):

    MOMHist, fileName, DA_priceData, dummyCols = prepareTrainingSet(train_mom_path, PF_loc)
    model_variable = 'Price_NL_Diff'

    MOMHist[model_variable] = MOMHist['SpotPower_NL'] - MOMHist['POWERPRICES_NL']
    #xCols = ['GAS_PRICE'] + dummyCols
    xCols = [] + dummyCols
    yCol = model_variable

    TrainTestDF = MOMHist[['VALUEDATETIME'] + xCols + [yCol]]
    TrainTestDF.set_index('VALUEDATETIME', inplace=True)
    TrainDF = TrainTestDF.copy()
    X_train = TrainDF.drop(columns=[yCol])
    xCols = X_train.columns 
    y_train = TrainDF[yCol]
    model = LinearRegression(fit_intercept=False)
    model.fit(X_train, y_train)

    betasDF = pd.DataFrame()
    betasDF['X'] = X_train.columns
    betasDF['Coeficeint'] = model.coef_
    print(betasDF)
    betasDF.to_csv('Stage1_Betas.csv', index=False)

    TrainDF[f'{model_variable}_Fit'] = model.predict(X_train)
    TrainDF[f'{model_variable}_Residual'] = TrainDF[model_variable] - TrainDF[f'{model_variable}_Fit']

    # Get the Test set
    resultNLPrices = pd.DataFrame()

    num_workers =20
    with ThreadPoolExecutor(max_workers=num_workers) as executor:
        futures = [executor.submit(run_simulation, simN, model, xCols, pred_mom_path) for simN in range(1, nSimsPred + 1)]    
        for future in futures:
            simN, y_test, TestSet = future.result() #valuedatetime, POWERPRICES_NL
            resultNLPrices[f'POWERPRICES_NL_Sim_{simN}'] = TestSet['POWERPRICES_NL'].values
            resultNLPrices[f'{model_variable}_Fit_Sim_{simN}'] = y_test
            #resultNLPrices[f'POWERPRICES_BE_Sim_{simN}'] = TestSet['POWERPRICES_BE'].values
            resultNLPrices.index = TestSet['VALUEDATETIME']

    resultNLPrices = resultNLPrices.astype('float64').round(3)
    # The erors are being modeled as mean reverting process.
    #MeanReversionRate, mu, sigma = calibrateMeanRevertingModel(TrainDF['POWERPRICES_NL_Residual'])
    #NonDetErrors = simulateResiduals_OHProcess(MeanReversionRate, mu, sigma, nSimsPred, resultNLPrices.shape[0])
    # Let's see if the errors could be modelled as AR terms.

    # for simN in range(1, nSimsPred + 1):
    #     resultNLPrices[f'POWERPRICES_NL_New_Sim_{simN}'] = resultNLPrices[f'POWERPRICES_NL_Fit_Sim_{simN}'] + NonDetErrors[f'Error_Sim_{simN}'].values

    ActualPrices = DA_priceData[['SpotPower_NL']].copy()
    #ActualPrices.set_index('VALUEDATETIME', inplace=True)
    resultNLPrices = pd.merge(left = resultNLPrices, right = ActualPrices, left_index=True, right_index=True, how='left')
    return resultNLPrices, fileName, TrainDF.round(2), model_variable


def convert_hourly_to_quarter_hourly(df):
    # Create a new DataFrame to store the quarter-hourly prices
    quarter_hourly_df = pd.DataFrame()

    # Iterate over each column except the first one (assuming it's the datetime column)
    for column_name in df.columns[1:]:
        hourly_prices = df[column_name].to_numpy()
        
        # Create an array representing the hourly time points
        hours = np.arange(len(hourly_prices))
        
        # Create an array representing the quarter-hourly time points
        quarter_hours = np.arange(len(hourly_prices) * 4) / 4.0
        
        # Create a spline interpolation of the hourly prices
        tck = interp.splrep(hours, hourly_prices, s=0)
        quarter_hourly_prices = interp.splev(quarter_hours, tck)
        
        # Add the quarter-hourly prices to the DataFrame
        quarter_hourly_df[column_name] = np.round(quarter_hourly_prices, 2)

    # Create a date range for the quarter-hourly timestamps
    min_date = df['VALUEDATETIME'].min()
    date_range = pd.date_range(start=min_date, periods=len(quarter_hourly_df), freq='15T')
    
    # Add the date range to the DataFrame
    quarter_hourly_df['VALUEDATETIME'] = date_range
    quarter_hourly_df.set_index('VALUEDATETIME', inplace=True)

    return quarter_hourly_df

def get_day_of_year(date):
    return date.timetuple().tm_yday

def is_doy_in_range(doy, lower, upper, max_day):
    if lower <= upper:
        return lower <= doy <= upper
    else:
        # wrap-around case (e.g. Dec 20 ± 45 --> days in Dec + days in Jan)
        return doy >= lower or doy <= upper

def getResampledErrors_45_2(TrainDF, resultNLPrices, nSimsPred, model_variable):
    TrainDF = TrainDF.copy()
    TrainDF['DATE'] = pd.to_datetime(TrainDF.index.date)
    TrainDF['DOY'] = TrainDF['DATE'].apply(get_day_of_year)

    # Group into daily blocks with exactly 24 entries
    daily_blocks = (
        TrainDF.groupby(['DATE', 'DOY'])[f'{model_variable}_Residual']
        .apply(list).reset_index()
    )
    daily_blocks = daily_blocks[daily_blocks[f'{model_variable}_Residual'].apply(len) == 24]

    # Build a mapping from DoY → list of residual blocks
    doy_to_blocks = {}
    for _, row in daily_blocks.iterrows():
        doy = row['DOY']
        doy_to_blocks.setdefault(doy, []).append(row[f'{model_variable}_Residual'])

    max_doy = 366  # Handle leap years safely

    # Prepare future dates
    dt_index = resultNLPrices['VALUEDATETIME']
    futureSeasons = pd.DataFrame(index=dt_index)
    futureSeasons['DATE'] = pd.to_datetime(futureSeasons.index.date)
    futureSeasons['DOY'] = futureSeasons['DATE'].apply(get_day_of_year)
    unique_days = futureSeasons[['DATE', 'DOY']].drop_duplicates()

    # Prepare sim matrix
    n_hours = len(futureSeasons)
    sim_matrix = np.empty((n_hours, nSimsPred))
    random.seed(42)

    # Map future DATE to row indices
    date_vals = np.array(futureSeasons['DATE'])
    hour_vals = futureSeasons.index.hour
    date_to_indices = {}
    for i, d in enumerate(date_vals):
        date_to_indices.setdefault(pd.Timestamp(d).date(), []).append(i)

    # Run simulations
    for sim in range(nSimsPred):
        date_to_sample = {}

        for _, row in unique_days.iterrows():
            target_date = row['DATE']
            target_doy = row['DOY']
            # Compute ±45-day window (wrap around 1–366)
            window = [(target_doy + offset - 1) % max_doy + 1 for offset in range(-45, 46)]
            # Collect residuals from DoY window
            pool = []
            for doy in window:
                pool.extend(doy_to_blocks.get(doy, []))

            if pool:
                date_to_sample[target_date.date()] = random.choice(pool)

        # Fill in simulation
        sim_col = np.zeros(n_hours)
        for date, indices in date_to_indices.items():
            if date in date_to_sample:
                block = date_to_sample[date]
                for i in indices:
                    sim_col[i] = block[hour_vals[i]]
        sim_matrix[:, sim] = sim_col

    # Attach to DataFrame
    for sim in range(nSimsPred):
        futureSeasons[f'ResampledErrors_Sim_{sim+1}'] = sim_matrix[:, sim]

    return futureSeasons


def getResampledErrors_45Days(TrainDF, resultNLPrices, nSimsPred):
    # Ensure copy to prevent mutation
    TrainDF = TrainDF.copy()
    TrainDF['DATE'] = TrainDF.index.date
    
    # Group into daily residual blocks and filter to 24-hour only
    daily_blocks = (
        TrainDF.groupby('DATE')['POWERPRICES_NL_Residual']
        .apply(list).reset_index()
    )
    # Filter to keep only 24-hour days
    daily_blocks = daily_blocks[daily_blocks['POWERPRICES_NL_Residual'].apply(len) == 24]
    daily_blocks['MonthDay'] = daily_blocks['DATE'].apply(lambda d: datetime(2000, d.month, d.day))

    daily_blocks['DATE'] = pd.to_datetime(daily_blocks['DATE'])

    # Precompute future dates
    dt_index = resultNLPrices['VALUEDATETIME']
    futureSeasons = pd.DataFrame(index=dt_index)
    futureSeasons['DATE'] = pd.to_datetime(futureSeasons.index.date)
    unique_days = futureSeasons['DATE'].drop_duplicates()

    # Pre-allocate result array
    n_hours = len(futureSeasons)
    sim_matrix = np.empty((n_hours, nSimsPred))

    # Fix random seed for reproducibility
    random.seed(42)

    # Precompute: mapping from date to index positions
    date_vals = np.array(futureSeasons['DATE'])
    hour_vals = futureSeasons.index.hour
    date_to_indices = {}
    for i, d in enumerate(date_vals):
        date_to_indices.setdefault(d, []).append(i)

    # Map historical month-day for efficient filtering
    all_md = daily_blocks[['DATE', 'MonthDay', 'POWERPRICES_NL_Residual']]
    
    # Run simulations
    for sim in range(nSimsPred):
        date_to_sample = {}

        for target_date in unique_days:
            # Create dummy year date and compute ±45-day window
            target_md = datetime(2000, target_date.month, target_date.day)

            lower_bound = target_md - timedelta(days=45)
            upper_bound = target_md + timedelta(days=45)
            lower_bound = datetime(2000, lower_bound.month, lower_bound.day)
            upper_bound = datetime(2000, upper_bound.month, upper_bound.day)
            # Filter pool within ±45 days
            pool = all_md[
                (all_md['MonthDay'] >= lower_bound) &
                (all_md['MonthDay'] <= upper_bound)
            ]['POWERPRICES_NL_Residual'].tolist()

            # Handle edge case: if no pool found (e.g., near training boundary)
            if not pool:
                continue  # or fallback to global pool, or raise error

            date_to_sample[target_date] = random.choice(pool)

        # Fill simulation column using mapping
        sim_col = np.zeros(n_hours)
        for date, indices in date_to_indices.items():
            if date in date_to_sample:
                block = date_to_sample[date]
                for i in indices:
                    sim_col[i] = block[hour_vals[i]]
        sim_matrix[:, sim] = sim_col

    # Add simulations to output DataFrame
    for sim in range(nSimsPred):
        futureSeasons[f'ResampledErrors_Sim_{sim+1}'] = sim_matrix[:, sim]

    return futureSeasons


def getResampledErrors(TrainDF, resultNLPrices, nSimsPred):
    # Precompute daily residual pools
    TrainDF = TrainDF.copy()
    TrainDF['DATE'] = TrainDF.index.date
    TrainDF['Season'] = np.where(TrainDF['Season_Summer'] == 1, 'summer', 'winter')
    
    # Group into daily residual blocks and filter to 24-hour only
    daily_blocks = (
        TrainDF.groupby(['DATE', 'Season'])['POWERPRICES_NL_Residual']
        .apply(list).reset_index()
    )
    summer_pool = [x for x in daily_blocks[daily_blocks['Season'] == 'summer']['POWERPRICES_NL_Residual'] if len(x) == 24]
    winter_pool = [x for x in daily_blocks[daily_blocks['Season'] == 'winter']['POWERPRICES_NL_Residual'] if len(x) == 24]

    # Precompute future seasons
    dt_index = resultNLPrices['VALUEDATETIME']
    futureSeasons = pd.DataFrame(index=dt_index)
    futureSeasons['DATE'] = futureSeasons.index.date
    months = dt_index.dt.month
    seasons = np.where((months >= 4) & (months <= 9), 'summer', 'winter')
    futureSeasons['Season'] = seasons
    unique_days = futureSeasons[['DATE', 'Season']].drop_duplicates()

    # Pre-allocate result array
    n_hours = len(futureSeasons)
    sim_matrix = np.empty((n_hours, nSimsPred))

    # Map from DATE to position mask (to avoid DataFrame.apply)
    date_idx = futureSeasons.index
    date_vals = np.array(futureSeasons['DATE'])
    hour_vals = date_idx.hour

    # Fix random seed for reproducibility
    random.seed(42)

    # Precompute: mapping from date to index positions
    date_to_indices = {}
    for i, d in enumerate(date_vals):
        date_to_indices.setdefault(d, []).append(i)

    # Run simulations
    for sim in range(nSimsPred):
        date_to_sample = {}
        for _, row in unique_days.iterrows():
            season = row['Season']
            pool = summer_pool if season == 'summer' else winter_pool
            date_to_sample[row['DATE']] = random.choice(pool)

        # Fill sim column vector using vectorized assignment
        sim_col = np.zeros(n_hours)
        for date, indices in date_to_indices.items():
            block = date_to_sample[date]
            for i in indices:
                sim_col[i] = block[hour_vals[i]]
        sim_matrix[:, sim] = sim_col

    # Add to DataFrame
    for sim in range(nSimsPred):
        futureSeasons[f'ResampledErrors_Sim_{sim+1}'] = sim_matrix[:, sim]

    return futureSeasons



## CURRENTLY NOT BEING USED ###################
def modelGarchProcess():
    resFileName = r'/workspaces/MOM_Merit_Order_Model/NL_Residuals.csv'
    resFile = pd.read_csv(resFileName)
    residuals = pd.Series(resFile['POWERPRICES_NL_Residual']) 
    residuals.name = 'Residuals'
    from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
    # Plot ACF and PACF
    fig, ax = plt.subplots(2, 1, figsize=(10, 8))
    plot_acf(residuals, ax=ax[0], lags=20)
    plot_pacf(residuals, ax=ax[1], lags=20)
    plt.show()
    Ar_lags=[1,2]

    # Perform ARCH LM Test
    test_stat, p_value, _, _ = het_arch(residuals)
    print(f"ARCH Test Statistic: {test_stat:.4f}, P-value: {p_value:.4f}")

    heteroscedastic = p_value < 0.05
    print("✅ Heteroscedasticity detected." if heteroscedastic else "❌ No significant heteroscedasticity.")

    if heteroscedastic:
        # Fit AR + GARCH model
        garch_model = arch_model(residuals, vol='Garch', p=1, q=1, mean='AR', lags=Ar_lags, rescale=False)
        garch_result = garch_model.fit(disp='off')
        print(garch_result.summary())


        params = garch_result.params

        #sim_mod = arch_model(None, p=1, o=1, q=1, dist="skewt")
        #sim_data = garch_model.simulate(params, 100)
        n_sim = 10   # Number of simulation paths
        n_hours = 1000  # Number of observations to simulate
        # Extract parameters
        omega = params['omega']
        alpha = params['alpha[1]']
        beta = params['beta[1]']
        ar1 = params['Residuals[1]']
        ar2 = params['Residuals[2]']



        # Initialize arrays
        simulated_values = np.zeros((n_sim, n_hours))
        conditional_variances = np.zeros((n_sim, n_hours))

        # Initial values (use the last known values from your data)
        last_value = residuals.iloc[-1]
        second_last_value = residuals.iloc[-2]
        last_variance = garch_result.conditional_volatility.values[-1]**2

        # Initial values (you can set these based on your data)
        # simulated_values[0] = np.random.normal()
        # conditional_variances[0] = omega / (1 - alpha - beta)

        # Simulate the series
        for sim in range(n_sim):
            for t in range(n_hours):
                # Calculate the conditional variance
                if t == 0:
                    conditional_variances[sim, t] = omega + alpha * last_value**2 + beta * last_variance
                else:
                    conditional_variances[sim, t] = omega + alpha * simulated_values[sim, t-1]**2 + beta * conditional_variances[sim, t-1]

                # Generate the next value using the AR(2) model
                if t == 0:
                    ar_term = ar1 * last_value + ar2 * second_last_value
                elif t == 1:
                    ar_term = ar1 * simulated_values[sim, t-1] + ar2 * last_value
                else:
                    ar_term = ar1 * simulated_values[sim, t-1] + ar2 * simulated_values[sim, t-2]
                
                # Generate the next value using the AR term and the GARCH variance
                simulated_values[sim, t] = ar_term + np.random.normal(scale=np.sqrt(conditional_variances[sim, t]))


        print("✅ Simulated residuals using AR + GARCH")
        # `simulated_values` now contains the simulated future path
        print("Simulated Future Values:")
        simulated_residuals = pd.DataFrame(simulated_values.T)
        simulated_residuals.columns = [f"Sim_{i+1}" for i in range(simulated_residuals.shape[1])]
        simulated_residuals.round(2)
        print(simulated_values)


## CURRENTLY NOT BEING USED ###################
def modelErrors_usingAR():
    resFileName = r'/workspaces/MOM_Merit_Order_Model/TrainDF_Residuals.csv'
    resFile = pd.read_csv(resFileName)
    target_Series = pd.Series(resFile['POWERPRICES_NL_Residual']) 
    target_Series.name = 'MO_Residuals'

    #%%
    from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
    # Plot ACF and PACF
    fig, ax = plt.subplots(2, 1, figsize=(10, 8))
    plot_acf(target_Series, ax=ax[0], lags=20)
    plot_pacf(target_Series, ax=ax[1], lags=20)
    plt.show()

    #%%
    # Fit AR(2) model
    Ar_lags=[1,2]
    model = AutoReg(target_Series, lags=Ar_lags, trend='n', old_names=False)
    model_fit = model.fit()

    #%%
    # Print summary
    print(model_fit.summary())
    target_residuals = model_fit.resid

    #%%
    # Plot residuals
    plt.figure(figsize=(10, 4))
    plt.subplot(1, 2, 1)
    target_residuals.plot(title="Residuals")

    #%%
    plt.subplot(1, 2, 2)
    sns.histplot(target_residuals, kde=True)
    plt.title("Residual Distribution")
    plt.tight_layout()
    plt.show()

    #%%
    # # ACF plot of residuals
    sm.graphics.tsa.plot_acf(target_residuals, lags=20)
    plt.title("ACF of Residuals")
    plt.show()

    #%%
    mu, sigma = target_residuals.mean(), target_residuals.std()
    print(f"Estimated residual distribution: N({mu:.4f}, {sigma:.4f}²)")
    # Simulate residuals from normal distribution
    n_sim = 500   # Number of simulation paths
    n_year = 16
    n_hours = n_year*8760  # Number of observations to simulate
    # Extract parameters
    ar1, ar2 = model_fit.params[0], model_fit.params[1]
    last_value = 0.0
    second_last_value = 0.0
    simulated_values = np.zeros((n_sim, n_hours))

    for sim in range(n_sim):
        for t in range(n_hours):
            if t == 0:
                ar_term = ar1 * last_value + ar2 * second_last_value
            elif t == 1:
                ar_term = ar1 * simulated_values[sim, t-1] + ar2 * last_value
            else:
                ar_term = (ar1 * simulated_values[sim, t-1] +
                        ar2 * simulated_values[sim, t-2])
            
            # Draw random noise
            noise = np.random.normal(loc=0, scale=sigma)
            # Use AR term + noise
            simulated_values[sim, t] = ar_term + noise


    #%%
    simulated_values_df = pd.DataFrame(simulated_values).T.round(2)
    simulated_values_df.columns = ['Sim_'+str(col+1) for col in simulated_values_df.columns]
    simulated_values_df.index  = simulated_values_df.index+1
    simulated_values_df.index.name = 'Hour'
    simulated_values_df.to_csv('Res_residuals.csv')
