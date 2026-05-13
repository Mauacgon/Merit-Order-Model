import collections
import datetime
import dateutil
import copy
import pickle
import numpy as np
import pandas as pd
import warnings

from MOM import DateTimeHelper
from MOM.fileUtils import ImportFiles
from multiprocessing import Pool

def SliceArray(inputArray,dataranges, countries):
    colToKeep   = [dataranges + C for C in countries]
    colToKeep   = [col if col in inputArray.columns else 'EmptyColumn' for col in colToKeep]
    outputArray = inputArray.loc[:][colToKeep] if isinstance(inputArray, pd.core.frame.DataFrame) else inputArray[:,colToKeep]
    return outputArray

#========================================================================================================================================================

#Input DIRECTORY: Availabilities C:\Python MO\branches\Flow Based\Model Inputs\Simulations\Availabilities\DailySim1.txt
#Input DIRECTORY: FuelLoadFactor C:\Python MO\branches\Flow Based\Model Inputs\Simulations\Fuels\DailySim1.txt
#colToKeep values also changes accordingly for availabilities and Fuels.     

# import polars as pl
# def read2polars(filename, fileType='csv', **kwargs):
#     ''''Reads a file using Polars given the fileType'''
#     if fileType.lower() == 'parquet':
#         if 'sep' in [*kwargs]:
#             getrid = kwargs.pop('sep')
#         if 'delimiter' in [*kwargs]:
#             getrid = kwargs.pop('delimiter')
#         if 'decimal' in [*kwargs]:
#             getrid = kwargs.pop('decimal')
#         data = pl.read_parquet(filename.replace('csv','parquet'), **kwargs)
#     else:
#         cols=[]
#         have2convert_decimal = False
#         if 'usecols' in [*kwargs]:
#             kwargs['columns'] = kwargs.pop('usecols')
#             cols = [] if kwargs['columns'] is None else kwargs['columns']
#         if 'delimiter' in [*kwargs]:
#             kwargs['sep'] = kwargs.pop('delimiter')
#         if 'decimal' in [*kwargs]:
#             have2convert_decimal = kwargs.pop('decimal') != '.'
#         if 'dayfirst' in [*kwargs]:
#             getrid = kwargs.pop('dayfirst')
#
#         if 'header' in [*kwargs]:
#             kwargs['has_header'] = False if kwargs.pop('header') is None else True
#         else:
#             kwargs['has_header'] = True
#
#         data = pl.read_csv(filename, **kwargs)
#         if have2convert_decimal:
#             # Getting the columns to convert to Float
#             skip_column_1 = kwargs['has_header'] and not('columns' in [*kwargs]) and (not(cols))
#             _loop = dict(zip(data.columns[skip_column_1:],data.dtypes[skip_column_1:]))
#             cols2convert = [col for col in _loop if _loop[col] == pl.Utf8]
#
#             # Do not convert the following columns
#             if 'Runname' in cols2convert:
#                 cols2convert.remove('Runname')
#
#             if cols2convert:
#                 data = data.with_columns([pl.when(pl.col(pl.Utf8).str.lengths()==0).then('0').otherwise(pl.col(pl.Utf8)).keep_name()]).fill_null(0.0)
#                 data = data.with_column(pl.col(cols2convert).str.replace_all(r"\.", "").str.replace(",", ".").cast(pl.Float64))
#
#     return data
#
# def read_csv(filename, **kwargs):
#     ''''Reads CSV file. Easy to switch from Pands to Polars'''
#     #--
#     # Reading using Pandas
#     # data = pd.read_csv(filename, **kwargs)
#
#     #--
#     # Reading using Polars
#     data = read2polars(filename, fileType='csv', **kwargs)
#     return data



def CollectDailySimsNEW(FuelSimsInputDir,sim_range,nSimulations,Tend, TstartFuelLF, readSequential,colToKeep, doReleveling, nSimFiles):
    FuelLoadFactor  = np.zeros(((Tend-TstartFuelLF).days + 365,4 , nSimulations),dtype=float)
    # inputFile       = pd.read_csv(FuelSimsInputDir, delimiter = ';', decimal=',')
    inputFile       = ImportFiles(FuelSimsInputDir, sep = ';', decimal=',')

    # firstDateStr        = str(int(inputFile.iloc[0][0])) #Str of the first date in the first column and row of the loaded pickle file. (inputFile)
    firstDateStr        = str(int( inputFile.iloc[0][0] if isinstance(inputFile,pd.core.frame.DataFrame) else inputFile[0,0] ))  #Str of the first date in the first column and row of the loaded pickle file. (inputFile)
    #Changing the above determined date to python datetime format example 20190801 to datetime.datetime(2019, 8, 1, 0, 0)
    firstDate           = datetime.datetime(int(firstDateStr[:4]),int(firstDateStr[4:6]),int(firstDateStr[6:8]))
        
    if firstDate < TstartFuelLF:
        rowIndexInput   = 0
        rowIndexOutput  = (TstartFuelLF -firstDate).days #the last index is TstartFuelLF - firstDate
    else:
        rowIndexInput   = (firstDate-TstartFuelLF).days #the starting index is firstDate - TstartFuelLF
        rowIndexOutput  = 0  
    #Adding the values to the FuelLoadFactor array from the inputFile 
            
    for S in range(nSimulations):#Runs as many times as nSimulations. 
        Sid = S
        while Sid > nSimFiles-1:
            Sid -= nSimFiles
        colToKeep = []
        colToKeep.append("Coal_Sim_%.d" % (Sid+1))
        colToKeep.append("Gas_Sim_%.d" % (Sid+1))
        colToKeep.append("Carbon_Sim_%.d" % (Sid+1))
        nRows2save = min(rowIndexOutput+len(FuelLoadFactor),len(inputFile))-rowIndexOutput+rowIndexInput

        if isinstance(inputFile, pd.core.frame.DataFrame):
            FuelLoadFactor[rowIndexInput:nRows2save,1:,S] = inputFile.loc[rowIndexOutput:min(rowIndexOutput+len(FuelLoadFactor)-rowIndexInput-1,len(inputFile)),colToKeep]
        else:
            nRows2save = min(rowIndexOutput+len(FuelLoadFactor),len(inputFile))-rowIndexOutput+rowIndexInput
            nRows2keep = 1 + min(rowIndexOutput+len(FuelLoadFactor)-rowIndexInput-1,len(inputFile))
            FuelLoadFactor[rowIndexInput:nRows2save, 1:, S] = inputFile[rowIndexOutput:nRows2keep, colToKeep].to_numpy()

    if doReleveling:#Relevel the sims to equal 1    
        FuelLoadFactor[:,0,:]   = 1 #set oil sims to 1 for now
        RelevelFuels            = FuelLoadFactor.mean(axis=2)
        for S in range(nSimulations):
            FuelLoadFactor[:,:,S] = FuelLoadFactor[:,:,S] / RelevelFuels
             
        FuelLoadFactor  = np.where(np.isnan(FuelLoadFactor),1,FuelLoadFactor)
    FuelLoadFactor =  FuelLoadFactor[:,:,min(sim_range)-1:max(sim_range)]
    
    return FuelLoadFactor
    
def CollectDailySims(FuelSimsInputDir,sim_range,nSimulations,Tend, TstartFuelLF, readSequential,colToKeep, doReleveling, nSimFiles):
    
    #creating a numpy arrays of size Tend-TstartFuelLF +365, length of the col to keeo and no. of simulations 
    #Example: FuelLoadFactor is (384,21,1)

    FuelLoadFactor= np.zeros(((Tend-TstartFuelLF).days + 365,len(colToKeep) , nSimulations),dtype=float)
    
    if readSequential: #In this case, readSequential is TRUE
        for S in range(nSimulations):#Runs as many times as nSimulations.
            FuelLoadFactor[:,:,S] = CollectDailySim(FuelSimsInputDir, S, Tend, TstartFuelLF, colToKeep, nSimFiles)
            #Goes to the CollectDailySim function now.     else:
    else:    
        inputs = []
        for S in range(nSimulations):
            inputs.append(copy.deepcopy((FuelSimsInputDir,S,Tend,TstartFuelLF, colToKeep, nSimFiles)))
                
        #Parallel processing of the inputs
        with Pool() as pool:
            infoPerSimAsList = pool.starmap(CollectDailySim, inputs)
    
        for S in range(nSimulations):
            FuelLoadFactor[:,:,S] = infoPerSimAsList[S]
    
    if doReleveling:
        #Relevel the sims to equal 1    
        FuelLoadFactor[:,0,:]   = 1 #set oil sims to 1 for now
        RelevelFuels            = FuelLoadFactor.mean(axis=2)
    
        for S in range(nSimulations):
            FuelLoadFactor[:,:,S] = FuelLoadFactor[:,:,S] / RelevelFuels
         
        FuelLoadFactor  = np.where(np.isnan(FuelLoadFactor),1,FuelLoadFactor)
    FuelLoadFactor =  FuelLoadFactor[:,:,min(sim_range)-1:max(sim_range)]

    return FuelLoadFactor
    
def CollectDailySim(FuelSimsInputDir, S, Tend, TstartFuelLF, colToKeep, nSimFiles):
    
    while S > nSimFiles-1:
        S -= nSimFiles

    nRows = (Tend-TstartFuelLF).days + 365
    nCols = len(colToKeep)
    FuelLoadFactor = np.zeros((nRows,nCols), dtype=float)
    in_s                = open(FuelSimsInputDir+ str(S+1) +'.txt','rb')
    inputFile           = pickle.load(in_s)    #loading the txt using pickle
    in_s.close()        #closing the same file after reading it using pickle.
    # # if change to polars
    # inputFile = read_csv(FuelSimsInputDir+ str(S+1) +'.csv', sep=';')

    # firstDateStr        = str(int(inputFile.iloc[0][0])) #Str of the first date in the first column and row of the loaded pickle file. (inputFile)
    firstDateStr = str(int(inputFile.iloc[0][0] if isinstance(inputFile, pd.core.frame.DataFrame) else inputFile[0,0]))  # Str of the first date in the first column and row of the loaded pickle file. (inputFile)
    #Changing the above determined date to python datetime format example 20190801 to datetime.datetime(2019, 8, 1, 0, 0)
    firstDate           = datetime.datetime(int(firstDateStr[:4]),int(firstDateStr[4:6]),int(firstDateStr[6:8]))
    #firstDate is lesser than the TstartFuelLF
    if firstDate < TstartFuelLF:
        rowIndexInput   = 0
        rowIndexOutput  = (TstartFuelLF -firstDate).days #the last index is TstartFuelLF - firstDate
    else:
        rowIndexInput   = (firstDate-TstartFuelLF).days #the starting index is firstDate - TstartFuelLF
        rowIndexOutput  = 0  
    #Adding the values to the FuelLoadFactor array from the inputFile 
    FuelLoadFactor[rowIndexInput:min(rowIndexOutput+len(FuelLoadFactor),len(inputFile))-rowIndexOutput+rowIndexInput,:]+= inputFile.loc[rowIndexOutput:min(rowIndexOutput+len(FuelLoadFactor)-rowIndexInput-1,len(inputFile)),colToKeep]
    # # if change to polars
    # nRows2save = min(rowIndexOutput + nRows, inputFile.height) - rowIndexOutput + rowIndexInput
    # nRows2keep = 1 + min(rowIndexOutput + len(FuelLoadFactor) - rowIndexInput - 1, len(inputFile))
    # FuelLoadFactor[rowIndexInput:nRows2save,:]+= inputFile[rowIndexOutput:nRows2keep,colToKeep].to_numpy()

    #Finally the FuelLoadFactor numpy array with all the necessary data from the pickle is returned.
       
    return FuelLoadFactor

#========================================================================================================================================================    

#def CollectAVSims(AvailabilityInputDir, S, Tend,TstartFuelLF):
#    AvailabilityFactor  	   =  np.zeros(((Tend-TstartFuelLF).days + 365,4),dtype=float)#+0.0001
#    colToKeep           = ['Nuclear De', 'Coal_DE', 'Lignite_DE', 'Gas_DE', 'Oil_DE',	'Nuclear_FR','Coal_FR', 'Gas_FR', 'Oil_FR','Coal_UK','Gas_UK', 'OCGT_GB' , 'Oil_GB', 'Nuclear_CH', 'Nuclear_BE' , 'Coal_BE', 'Gas_BE', 'Coal_nl', 'Gas_nl', 'Nuclear_nl']
#    in_s                = open(AvailabilityInputDir+ str(S+1) +'.txt','rb')
#    inputFile           = pickle.load(in_s)    
#    in_s.close()
#    firstDateStr        = str(int(inputFile.iloc[0][0]))
#    firstDate           = datetime.datetime(int(firstDateStr[:4]),int(firstDateStr[4:6]),int(firstDateStr[6:8]))
#    if firstDate < TstartFuelLF:
#        rowIndexInput   = 0
#        rowIndexOutput  = (TstartFuelLF -firstDate).days
#    else:
#        rowIndexInput   = (firstDate-TstartFuelLF).days
#        rowIndexOutput  = 0  
#    AvailabilityFactor[rowIndexInput:min(rowIndexOutput+len(AvailabilityFactor),len(inputFile))-rowIndexOutput+rowIndexInput,:]+= inputFile.loc[rowIndexOutput:min(rowIndexOutput+len(AvailabilityFactor)-rowIndexInput-1,len(inputFile)),colToKeep]    
#  
#    return AvailabilityFactor
    
def CollectHydroInputs(HydroInputDir, countries, resInputDir, storageSettingsDir):
    # inputFile       = pd.read_csv(HydroInputDir, delimiter = ';', decimal=',')
    # RORProduction   = np.array(SliceArray(inputFile,'NormalROR_', countries), dtype=np.int32, ndmin =2) #slicing all the columns starting with NormalROR_
    # HydroReservoir  = np.array(SliceArray(inputFile,'NormalResInflow_', countries), dtype=np.int32, ndmin =2) #slicing all the columns starting with NormalResInflow_
    # inputFile       = pd.read_csv(storageSettingsDir, delimiter = ';', decimal=',')
    # StorageInputs   = np.array(inputFile.loc[:][countries],float ,ndmin =2)
    # countries       = np.insert(countries,0,'Step')
    # inputFile       = pd.read_csv(resInputDir, delimiter = ';', decimal=',') #reservoirsettings.csv
    # ResInputs       = np.array(inputFile.loc[:][countries],float ,ndmin =2)

    inputFile       = ImportFiles(HydroInputDir, delimiter = ';', decimal=',')
    RORProduction   = np.array(SliceArray(inputFile,'NormalROR_', countries).to_numpy(), dtype=np.int32, ndmin =2) #slicing all the columns starting with NormalROR_
    HydroReservoir  = np.array(SliceArray(inputFile,'NormalResInflow_', countries).to_numpy(), dtype=np.int32, ndmin =2) #slicing all the columns starting with NormalResInflow_

    inputFile       = ImportFiles(storageSettingsDir, delimiter = ';', decimal=',')
    inputFile       = inputFile.loc[:][countries] if isinstance(inputFile, pd.core.frame.DataFrame) else inputFile[:,countries]
    StorageInputs   = np.array(inputFile.to_numpy(), float, ndmin =2)
    countries       = np.insert(countries, 0, 'Step')

    inputFile       = ImportFiles(resInputDir, delimiter = ';', decimal=',') #reservoirsettings.csv
    inputFile       = inputFile.loc[:][countries] if isinstance(inputFile, pd.core.frame.DataFrame) else inputFile[:,countries]
    ResInputs       = np.array(inputFile.to_numpy(),float ,ndmin =2)


    return(RORProduction,HydroReservoir, ResInputs, StorageInputs)

#========================================================================================================================================================
# function creates a dataframe that is based on the variables countries, data, Tstart,Tend and dataranges
def CreateYearlyInputs(data: pd.DataFrame, Tstart: int, Tend: int, dataRangeName: str):
    """Takes YearlyInputs data and filters it based on dataRangeName."""
    colToKeep       = [col for col in data.columns if col.split('_')[0] == dataRangeName]
    Tstart          = datetime.date(Tstart.year,1,1)
    Tend            = datetime.date(Tend.year,1,1)
    data            = data.loc[Tstart:Tend][colToKeep]
    return data

def create_negative_price_shares(data: pd.DataFrame, t_start: pd.Timestamp, t_end: pd.Timestamp, search_str: str, country_names: np.ndarray) -> np.ndarray:
    """Creates 3D-arrays for each bin, country and year for a renewable type."""
    column_list = [col for col in data.columns if col.split('_')[0] == search_str]
    # Count number of bins (should be 5 but may change later)
    max_bin_count = max([int(col.split("_")[-1]) for col in column_list])

    # Create array with zeros to store results
    n = (t_end.year - t_start.year) + 1 # add 1 to make it inclusive (e.g. 2023-2021 is 2 but 2021, 2022, 2023 has a length of 3)
    k = len(country_names)
    shape = (max_bin_count, n, k)
    negative_share_arr = np.zeros(shape, dtype=float) # i set to float16 instead of float32/64 for less precision, e.g. 0.3 in some cases is 0.29999998 w/ float32/64 which means that the total shares do not add up to 1

    # Loop over each bin
    for i in range(0, max_bin_count):
        # Creates a list with string of each bin (e.g. ['NegativeOnshoreShare_NL_1', 'NegativeOnshoreShare_DE_1', ...])
        column_list_bin = [col for col in column_list if str(i+1) in col]
        t_start_dt = datetime.date(year=t_start.year, month=1, day=1)
        t_end_dt = datetime.date(year=t_end.year, month=1, day=1)
        df = data.loc[t_start_dt:t_end_dt][column_list_bin]
        arr = np.array(df, dtype=float, ndmin=2)
        # replace dimension i of 3d array negative_share_arr with zeros with array of bin i
        negative_share_arr[i] = arr

    # here we check whether the N bins of each country (i.e. NegOnshoreShare_NL_1 to NegOnshoreShare_NL_5 for 2022 adds up to 1)
    # if this is not the case, an error will be thrown since this will mess up the curtailment
    for year in range(shape[1]): # loop over each year (hence shape[1])
        for country in range(shape[-1]): # loop over each country
            if np.sum(negative_share_arr[:, year, country]) != 1: 
                warnings.warn(
                    f"For {search_str} year {data.loc[t_start_dt:t_end_dt].index[year].year} for country {country_names[country]} the total sum of shares does not equal 1 but is {np.sum(negative_share_arr[:, year, country])}!"
                )
    
    return negative_share_arr

#========================================================================================================================================================

def SetYearlyCountryInfo(countryYearlyFactorsFilePath, csvDelimiter, countriesNames, Tstart, Tend):
    # data            = pd.read_csv(countryYearlyFactorsFilePath, delimiter=csvDelimiter, decimal=',') #read from yearlyinfo.csv
    data            = ImportFiles(countryYearlyFactorsFilePath, delimiter=csvDelimiter, decimal=',') #read from yearlyinfo.csv
    if not isinstance(data, pd.core.frame.DataFrame): # The above ImportFiles function reads data as polars df, this converts it to a pandas df
        data = data.to_pandas()
    data['YEAR']    = pd.to_datetime(data['YEAR']) #converting the year column to python datetime
    data            = data.set_index(['YEAR'], drop=True) #setting the year column as the index
    colToKeep       = ['DSR_Up', 'DSR_Down', 'HP_Optimization', 'EV_Optimization', 'EV_Battery']
    #creating a numpy array according to the scenario
    Electrification = np.array((data.loc[datetime.date(Tstart.year,1,1):datetime.date(Tend.year,1,1)][colToKeep]), dtype=float, ndmin=2)
    colToKeep       = ['Cum_Inflation', 'EU_Inflation'] 
    Inflation       = np.array((data.loc[datetime.date(Tstart.year,1,1):datetime.date(Tend.year,1,1)][colToKeep]), dtype=float, ndmin=2)
    colToKeep       = ['Auction_Volume', 'Auction_Step'] 
    AuctionSpecs    = np.array((data.loc[datetime.date(Tstart.year,1,1):datetime.date(Tend.year,1,1)][colToKeep]), dtype=float, ndmin=2)
    
    #lambda function to check for countries, if present, then the relevant values are stored in data. 
    data            = data[[col for col in data.columns if col.split('_')[1] in countriesNames]]
    storageCapacity             = np.zeros((6,Tend.year-Tstart.year +1, len(countriesNames)), dtype=np.int32)

    #Getting all of the column information from the data (having the info of all countries considered) found in the previous step.  
    demandGrowthFactor          = np.array(CreateYearlyInputs(data, Tstart, Tend, 'DemandGrowthFactor'), dtype=float, ndmin=2)
    WindLocationCapacityOn      = np.array(CreateYearlyInputs(data, Tstart - dateutil.relativedelta.relativedelta(years=1), Tend, 'WindLoc'), dtype=np.int32, ndmin=2)
    WindLocationCapacityOff     = np.array(CreateYearlyInputs(data, Tstart - dateutil.relativedelta.relativedelta(years=1), Tend, 'WindLocOff'), dtype=np.int32, ndmin=2)
    SolarLocationCapacity       = np.array(CreateYearlyInputs(data, Tstart - dateutil.relativedelta.relativedelta(years=1), Tend, 'SolarLoc'), dtype=np.int32, ndmin=2)
    onshoreWindCapacity         = np.array(CreateYearlyInputs(data, Tstart - dateutil.relativedelta.relativedelta(years=1), Tend, 'OnshoreWindCapacity'), dtype=np.int32, ndmin=2)
    offshoreWindCapacity        = np.array(CreateYearlyInputs(data, Tstart - dateutil.relativedelta.relativedelta(years=1), Tend, 'OffshoreWindCapacity'), dtype=np.int32, ndmin=2)
    solarCapacity               = np.array(CreateYearlyInputs(data, Tstart - dateutil.relativedelta.relativedelta(years=1), Tend, 'SolarCapacity'), dtype=np.int32, ndmin=2)
    heatPumps                   = np.array(CreateYearlyInputs(data, Tstart - dateutil.relativedelta.relativedelta(years=1), Tend, 'HeatPump'), dtype=np.int32, ndmin=2)
    EVDemand                    = np.array(CreateYearlyInputs(data, Tstart - dateutil.relativedelta.relativedelta(years=1), Tend, 'EV'), dtype=np.int32, ndmin=2)
    storageCapacity[0,:,:]      = CreateYearlyInputs(data, Tstart, Tend, 'StorageCapacity2HR')
    storageCapacity[1,:,:]      = CreateYearlyInputs(data, Tstart, Tend, 'StorageCapacity4HR')
    storageCapacity[2,:,:]      = CreateYearlyInputs(data, Tstart, Tend, 'StorageCapacity6HR') 
    storageCapacity[3,:,:]      = CreateYearlyInputs(data, Tstart, Tend, 'CAESCapacity')
    CHPProduction               = np.array(round(CreateYearlyInputs(data, Tstart, Tend, 'CHPProduction')), dtype=np.int32, ndmin=2)
    carbonFloor                 = np.array(CreateYearlyInputs(data, Tstart, Tend, 'CarbonFloor'), float, ndmin=2)
    coalTax                     = np.array(CreateYearlyInputs(data, Tstart, Tend, 'CoalTax'), dtype=np.int32, ndmin=2)

    # Create arrays with negative renewables shares referring to the share of each renewable source that curtails at particular price
    negativeOnshoreShare = create_negative_price_shares(data=data, t_start=Tstart - dateutil.relativedelta.relativedelta(years=1), t_end=Tend, search_str="NegativeOnshoreShare", country_names=countriesNames)
    negativeOffshoreShare = create_negative_price_shares(data=data, t_start=Tstart - dateutil.relativedelta.relativedelta(years=1), t_end=Tend, search_str="NegativeOffshoreShare", country_names=countriesNames)
    negativeSolarShare = create_negative_price_shares(data=data, t_start=Tstart - dateutil.relativedelta.relativedelta(years=1), t_end=Tend, search_str="NegativeSolarShare", country_names=countriesNames)

    return (
        demandGrowthFactor, onshoreWindCapacity, offshoreWindCapacity, solarCapacity, storageCapacity, CHPProduction, carbonFloor,\
        coalTax, WindLocationCapacityOn, WindLocationCapacityOff, SolarLocationCapacity, heatPumps, EVDemand, Electrification, Inflation, AuctionSpecs, \
        negativeOnshoreShare, negativeOffshoreShare, negativeSolarShare
    )

#========================================================================================================================================================

def setProfiles(EVandHeatProfileFilePath):
    # inputFile                     = np.array(pd.read_csv(EVandHeatProfileFilePath, delimiter=';', decimal=',', header=None), dtype=float , ndmin=2)
    inputFile                     = np.array(ImportFiles(EVandHeatProfileFilePath, delimiter=';', decimal=',', header=None).to_numpy(), dtype=float , ndmin=2)
    ElectrificationProfiles       = np.zeros((3,24,24),dtype=float)
    for i in range(3):
        ElectrificationProfiles[i,:,:]    = inputFile[:,i*24:i*24+24]

    return ElectrificationProfiles

def readInputFile(fileDir, dateFormat):
    inputFile           = pd.read_csv(fileDir, delimiter = ';', decimal=',',dayfirst=True)
    inputFile           = inputFile.fillna(0)
    # inputFile           = ImportFiles(fileDir, delimiter = ';', decimal=',',dayfirst=True, infer_schema_length=0).fill_nan(0.0)
    # if not isinstance(inputFile,pd.core.frame.DataFrame):
    #     inputFile = inputFile.to_pandas()

    inputFile['Date']   = np.where(inputFile['Date'].str.contains(' '),
                            pd.to_datetime(inputFile['Date'], format=dateFormat, errors='coerce'),
                            pd.to_datetime(inputFile['Date'], format='%d-%m-%Y', errors='coerce'))
    inputFile           = inputFile.set_index(inputFile['Date'], drop = False) #making the date column as the index of the DataFrame.
    return inputFile

def CollectAuctionVolumes (inputPath,Tstart, Tend):
    fileName        = inputPath #r'C:\Merit Order Operational - Python\Python\Model Inputs\Simulations\Auction Inputs\AuctionInputsSim1.csv'
    inputFile       = readInputFile(fileName, '%d-%m-%Y')
    colToKeep       = ['aFRR_step','aFRR_vol']
#    for S in range(nSims):
    auctionVolumes  = np.array((inputFile.loc[Tstart:Tend][colToKeep]), dtype=np.int32, ndmin =2)
    return auctionVolumes
    
def SetExoImports(flowsFilePath, nCountries, regionName, Tstart):
    regionName      = regionName.tolist()
    inputFile       = readInputFile(flowsFilePath, '%d-%m-%Y %H:%M:%S')
    nHisDays        = 365
    lastDate        = inputFile.Date[-1] #subtracting 1 hours from the time the input file was created
    lastDate        = lastDate.to_pydatetime() #converting them to pydatetime 
    firstDate       = lastDate - datetime.timedelta(days = nHisDays, hours = -1) #first date is exactly 365 days behind lastdate
    exoFlows        = np.zeros((12,7,24, nCountries), dtype=np.int32)
    #A 4-D array to hold all the values for one full year    exoFlows        = np.zeros((12,7,24, nCountries), dtype=np.int32)
    
    #Considering the historical flows
    if Tstart < lastDate: # and Tstart > firstDate: # and Tstart > firstDate:  # In the present case it is not TRUE
        exoFlowsHist    = np.zeros(((((lastDate - Tstart).days +1)*24), nCountries), dtype=np.int32)   
    else:
        exoFlowsHist    = np.zeros((0, nCountries), dtype=np.int32)
    colNames        = inputFile.columns.values #Numpy array of all the column names
 
    nExoFlows = 0 #Initially setting up the no. of exo flows to 0
    for i in range(len(colNames)):
        if colNames[i][:6] == "Import": #checking if the first 6 characters of a column name is 'Import'
            try:
                cFromIndex  = regionName.index(colNames[i][-4:-2] ) #Checking if same country name exists in regionName list as well 
            except ValueError:
                cFromIndex  = -1            #or else set the cFromIndex to -1
            try:
                cToIndex    = regionName.index(colNames[i][-2:]) #checking if the TO country name exists in regionName list as well 
            except ValueError:
                cToIndex    = -1            #or else set the cFromIndex to -1
            
            # The below if statement explains the following. 
            # If the sum of cFromIndex and cToIndex is greater than -2, it means that at least one country name is present in both the colNames and regionName list.
            # If so, it means that there is a ExoFlow present and then +1 is made on the nExoFlows variable.                
            
            if cFromIndex + cToIndex > -2 and (cFromIndex ==-1 or cToIndex ==-1):
                nExoFlows +=1
    
    exoFlowName        = np.zeros((12,7,24, nExoFlows), dtype=np.int32) #creating an array based on the nExoFlows determined above. 
    flowNames          = []
    if Tstart < lastDate: # and Tstart > firstDate: #same as above. In the present case it is not TRUE
        exoFlowNameHist    = np.zeros(((((lastDate - Tstart).days +1)*24), nExoFlows), dtype=np.int32)   
    else:
        exoFlowNameHist    = np.zeros((0, nExoFlows), dtype=np.int32)

# The loop present above is used to find out the number of exoflows present. 
# The loop present below is used to find out the names of the exoflows that is present. ## (flowNames.append) ## Also to find nExoFlows 
 
    nExoFlows = 0       
    for i in range(len(colNames)):
        if colNames[i][:6] == "Import":
            try:
                cFromIndex  = regionName.index(colNames[i][-4:-2])
            except ValueError:
                cFromIndex  = -1
            try:
                cToIndex    = regionName.index(colNames[i][-2:])
            except ValueError:
                cToIndex    = -1
            if cFromIndex + cToIndex > -2 and (cFromIndex ==-1 or cToIndex ==-1): #Same IF statement as used in the above loop
                flowNames.append("FLOW_%s%s" % (colNames[i][-4:-2], colNames[i][-2:])) #But updating flowNames instead of nExoFlows
                if colNames[i][-4:-2] != "UK" and colNames[i][-2:] != "UK":
                    if Tstart < lastDate: # and Tstart > firstDate:
                        #flowDummy: Taking in the values only b/w the Tstart and lastDate with column names that is taken into in the above IF statements. 
                        #flowDummy is the variable that actually contains the info regarding the amount of flows
                        flowDummy                   = inputFile.loc[Tstart:][colNames[i]].values
                        exoFlowNameHist[:,nExoFlows] = -flowDummy.astype(int) #updating this array which was all zero (In the present case)                      
                        if cFromIndex > -1:
                            exoFlowsHist[:,cFromIndex]  += flowDummy.astype(int) #updating the cFrom value from the csv
                        else:
                            exoFlowsHist[:,cToIndex]    -= flowDummy.astype(int) #updating the cTo value from the csv
                          
                    exoFlowsInput   = inputFile[firstDate:lastDate][colNames[i]].values #updating the amount of flows
                    exoFlowsInput   = exoFlowsInput.astype(int)
                    counter         = np.zeros((12,7), dtype=np.int32) #Numpy array for 12 months and 7 days in a week 
    
                    for D in range(nHisDays): #for 1 year (365 days)
                         Tvalue_date     = firstDate + datetime.timedelta(days = D) #adding a day to the firstDate for each execution
                         M               = Tvalue_date.month -1 #reducing a month 
                         DoW             = Tvalue_date.weekday() #finding out the weekday
                         counter[M,DoW] += 1 #filling up the counter for each day of a month 
                         if cFromIndex > -1:#if there is actually a flow present
                             #updating the flownames and the flow for that particular day
                             exoFlows[M,DoW,:,cFromIndex]   += exoFlowsInput[D*24:(D+1)*24]
                             exoFlowName[M,DoW,:,nExoFlows] -= exoFlowsInput[D*24:(D+1)*24]
                         else: #removing it
                             exoFlows[M,DoW,:,cToIndex]     -= exoFlowsInput[D*24:(D+1)*24]
                             exoFlowName[M,DoW,:,nExoFlows] += exoFlowsInput[D*24:(D+1)*24]
                         
                nExoFlows +=1           
    
    for M in range(12):
        for DoW in range(7):
            exoFlows[M,DoW,:,:]     = exoFlows[M,DoW,:,:]/ int(counter[M,DoW])
            exoFlowName[M,DoW,:,:]  = exoFlowName[M,DoW,:,:] / int(counter[M,DoW])
                
    return exoFlowsHist, exoFlows,exoFlowNameHist,exoFlowName, flowNames

#==============================================================================================================================================

def CollectWeatherRuns(WeatherRunDir, nSims, countries):
    if WeatherRunDir[-5:] == "MAGMA": # Magma has no consumption data, instead use Reuters consumption of ECENS run
        tempWeatherDir      = WeatherRunDir[:len(WeatherRunDir)-5] + "EC ENS"
        inputReuters        = readInputFile(tempWeatherDir + "\\" +'Latest Forecast.csv', '%d-%m-%Y %H:%M:%S')
    else:
        inputReuters        = readInputFile(WeatherRunDir + "\\" +'Latest Forecast.csv', '%d-%m-%Y %H:%M:%S')
    
    #readInputFile is a function that reads the csv and makes date as the index of the dataframe
    inputMetdesk        = readInputFile(WeatherRunDir + "\\" +'Latest Forecast.csv', '%d-%m-%Y %H:%M:%S')

    WeatherRun          = str(inputMetdesk['Runname'][0]) #The date at which the weatherRun was made
    nSims               = int(min(nSims, inputMetdesk['nSims'][0])) #Taking nSims value from the dataframe
    lastDate            = min(max(inputReuters['Date']),max(inputMetdesk['Date'])) #Taking the last date from both the dataframes
    inputReuters        = inputReuters.loc[datetime.date.today()+datetime.timedelta(days=1):lastDate][:]
    inputMetdesk        = inputMetdesk.loc[datetime.date.today()+datetime.timedelta(days=1):lastDate][:]                                       
    WeatherRuns         = np.zeros((len(inputMetdesk),len(countries) ,3, nSims),dtype=np.int32) #creating a numpy array to add in all the values from the DataFrame
    Cluster             = np.zeros((len(inputMetdesk), nSims), dtype = np.int32)
    
    for S in range(nSims):
        WeatherRuns[:,:,0,S] = SliceArray(inputReuters,'Con'+str(S+1),countries) #Example: Con + 1 + NL = Con1NL
        WeatherRuns[:,:,1,S] = SliceArray(inputMetdesk,'Wind'+str(S+1),countries)
        WeatherRuns[:,:,2,S] = SliceArray(inputMetdesk,'Solar'+str(S+1),countries)
        Cluster[:,S]         = inputMetdesk['ClusterSim_'+str(S+1)]

    return WeatherRuns, Cluster, WeatherRun, nSims

def SetIDFE(inputpath, countries, Thist,Tstart):
    inputFile           = readInputFile(inputpath, '%d-%m-%Y %H:%M')
    Thist               = datetime.datetime(Thist.year,Thist.month,Thist.day, 23)
    IDForecastErrors    = np.zeros(((((Thist - Tstart).days +1)*24), len(countries)), dtype=np.int32)
    colToKeep           = ['IDFE_' + C for C in countries]
    colToKeep           = [col if col in inputFile.columns else 'EmptyColumn' for col in colToKeep]
    IDForecastErrors    = inputFile.loc[Tstart:Thist][colToKeep].values
    
    return IDForecastErrors
    
def CreateHistoricRL(ResidualloadFilePath, ResidualLoadDelimiter, dataranges, countries, Tstart, Thist):
    inputFile       = readInputFile(ResidualloadFilePath, '%d-%m-%Y %H:%M:%S')
    Thist           = datetime.datetime(Thist.year,Thist.month,Thist.day, 23)
    HistoricRL      = np.zeros(((((Thist - Tstart).days +1)*24), len(countries),5), dtype=np.int32) #5 here stands for 'Consumption_', 'Wind_', 'Solar_', 'Hydro_', 'Temperature_'
    HistoricRLID    = np.zeros(((((Thist - Tstart).days +1)*24), len(countries),5), dtype=np.int32) #5 here stands for 'Consumption_', 'Wind_', 'Solar_', 'Hydro_', 'Temperature_'
    HistoricRL[:,:,4] = -100 # Set default value to -100 to later check if value is filled, 0 degree celcius is a realistic value 
    
    for i in range(5):
        colToKeep           = [dataranges[i] + C for C in countries]
        HistoricRL[:,:,i]   = inputFile.loc[Tstart:Thist][colToKeep].values

    HistoricRLID = HistoricRL     
    return HistoricRL, HistoricRLID

def RelevelReutersDemand(MonthDemCorFilePath, WeeklyDemCorFilePath, HourlyDemCorFilePath, Countries, HistoricRL, HistoricRLID, WeatherRuns, UseWeatherRuns, THistExcel, TstartExel, nWeatherSims):
    #reading the CSVs and making a numpy array 
    # inputFile       = pd.read_csv(MonthDemCorFilePath, delimiter=';', decimal=',') #MonthlyDemandCor.csv
    # MonthlyDemCor   = inputFile.loc[:,Countries].values
    # inputFile       = pd.read_csv(WeeklyDemCorFilePath, delimiter=';', decimal=',')
    # WeeklyDemCor    = inputFile.loc[:,Countries].values
    # inputFile       = pd.read_csv(HourlyDemCorFilePath, delimiter=';', decimal=',')
    # HourlyDemCor    = inputFile.loc[:,Countries].values
    MonthlyDemCor   = ImportFiles(MonthDemCorFilePath, delimiter=';', decimal=',', usecols=list(Countries)).to_numpy() #MonthlyDemandCor.csv
    WeeklyDemCor    = ImportFiles(WeeklyDemCorFilePath, delimiter=';', decimal=',', usecols=list(Countries)).to_numpy()
    HourlyDemCor    = ImportFiles(HourlyDemCorFilePath, delimiter=';', decimal=',', usecols=list(Countries)).to_numpy()

    for Tvalue_date in range(TstartExel, THistExcel+1):
        rowID = (Tvalue_date - TstartExel)*24
        _, M, _ = DateTimeHelper.getYearMonthDayExcelDay(Tvalue_date) #Calculating the Month
        M -= 1      # when month number is used as an index, it should be zero-based
        DoW = DateTimeHelper.getIsoWeekdayExcelDay(Tvalue_date) - 1 #Calculating the day of the week 
        
        #Rounding and adding the values for the respective date to the HistoricRL numpy array
        HistoricRL[rowID:rowID+24,:,0] = np.around(HistoricRL[rowID:rowID+24,:,0] * MonthlyDemCor[M,:] * WeeklyDemCor[DoW,:] * HourlyDemCor[:])
    
    if UseWeatherRuns:
        excelDate = (datetime.date.today() - datetime.date(1899,12,30)).days + 1
        rowID = -24
        for Tvalue_date in range(excelDate, excelDate +13):
            lengthRowId = min(24,len(WeatherRuns)-(rowID+24))
            if lengthRowId <= 0:
                break
            
            rowID+= lengthRowId
            _, M, _ = DateTimeHelper.getYearMonthDayExcelDay(Tvalue_date)
            M -= 1      # when month number is used as an index, it should be zero-based
            DoW = DateTimeHelper.getIsoWeekdayExcelDay(Tvalue_date) - 1
            for S in range(nWeatherSims):
                WeatherRuns[rowID:rowID+lengthRowId,:,0,S] = np.around(WeatherRuns[rowID:rowID+lengthRowId,:,0,S] * MonthlyDemCor[M,:] * WeeklyDemCor[DoW,:] * HourlyDemCor[0:lengthRowId,:])
            
    return HistoricRL,HistoricRLID,WeatherRuns

#====================================================================================================================================================
  
    
def CollectResidualLoadInputNEW(SimInputDir,sim_range, nCountries, CalculateIntraday, countries, Tstart, Tend, readSequential, firstSimYr, lastSimYr, nSimFiles, TestNewSims):
    
    #SiminputDir is C:\Python MO\branches\Flow Based\Model Inputs\Simulations\Sims\HourlySim + _ + year + .txt
    #nCountries is the number of countries
    #CalculateIntraday is TRUE
    #countries is (13,0) numpy str array with countries names as NL, DE, FR, ... etc 
    #Tstart and Tend are the values read from NonArrayInputs.csv
    #readSequential is TRUE
    #firstSimYr, lastSimYr, nSimFiles are all read from inputset i.e. from NonArrayInputs.csv  
    #sim_range = range(1,2) range(firstSim, min(inputset.nSims+1,firstSim + maxBatchSize)) firstSim is 1 and nSims is also 1
    
    nWeatherSims            = len(sim_range) + max(Tend.year - lastSimYr,0)
    nWeatherYears           = max(min(Tend.year - max(Tstart.year, firstSimYr) + 1, lastSimYr-firstSimYr+1),1) #Tend is 2019 and lastSimYr is 2024. Basically its len(sim_range) which is 1
    nLocations              = 30      #No. of locations in the Netherlands
    #Country_LF is the capacity factor for the renewable in each country 
    Country_LF              = np.zeros((4 + 3 * CalculateIntraday, 8784,nCountries,nWeatherYears, nWeatherSims), dtype=np.int16) #Numpy array to store the values
    Country_LF_temp         = np.zeros((4 + 3 * CalculateIntraday, 8784,nCountries,nWeatherYears, nWeatherSims), dtype=np.int16) # Temp
    
    #Location_LF is similar to the Country_LF but it applies only to the Netherlands 
    Location_LF             = np.zeros((2 + 2 * CalculateIntraday, 8784,nLocations,nWeatherYears, nWeatherSims), dtype=np.int16) #Numpy array to store the values
    Location_LF_temp        = np.zeros((2 + 2 * CalculateIntraday, 8784,nLocations,nWeatherYears, nWeatherSims), dtype=np.int16) # Temp
    
    #It is the Residual demand at each country.    
    Demand                  = np.zeros((53,7,24,nCountries + nCountries * CalculateIntraday,nWeatherYears, nWeatherSims), dtype=np.int32) #Numpy array to store the values
    Demand_temp             = np.zeros((53,7,24,nCountries + nCountries * CalculateIntraday,nWeatherYears, nWeatherSims), dtype=np.int32) # Temp 

    if len(sim_range) ==1: readSequential = True
#    readSequential = True

    def simFileString(S, Yr, firstYear):
        YrId    = min(max(firstYear,firstSimYr)+Yr,lastSimYr)
#         SimId   = max(firstYear - 2023 + 1,1) + S + min((firstYear + Yr) - 2018,0)
        SimId   = max(firstYear - lastSimYr + 1,1) + S #+ min(firstYear-2018,0) 
        if SimId < 1:   SimId += nSimFiles
        while SimId > nSimFiles:
            SimId -= nSimFiles       
        return str(SimId) + '_' + str(YrId)

    if readSequential:
        for S in range(nWeatherSims):
            for Yr in range(nWeatherYears):
                #This is to create a text to indicate simID and the year. Eg: 1_2019 and then this is used to read the input, eg: HourlySim + '1_2019' + '.txt'
                simString = simFileString(S+min(sim_range)-1,Yr,Tstart.year)
                Country_LF[:,:,:,Yr,S],Location_LF[:,:,:,Yr,S],Demand[:,:,:,:,Yr,S], Country_LF_temp[:,:,:,Yr,S],Location_LF_temp[:,:,:,Yr,S], Demand_temp[:,:,:,:,Yr,S] \
                    =  CollectSingleSimNEW(SimInputDir, nCountries,CalculateIntraday,countries, nLocations,simString, TestNewSims)              
                
    else:
        inputs = []
        for S in range(nWeatherSims):
            for Yr in range(nWeatherYears):
                simString = simFileString(S +min(sim_range)-1,Yr,Tstart.year)
                inputs.append((SimInputDir,nCountries,CalculateIntraday,countries, nLocations, simString, TestNewSims))
            
        with Pool() as pool:
            infoPerSimAsList = pool.starmap(CollectSingleSimNEW, inputs)

        for S in range(nWeatherSims):
            for Yr in range(nWeatherYears):
                Country_LF[:,:,:,Yr,S]          = infoPerSimAsList[S * nWeatherYears + Yr][0]
                Location_LF[:,:,:,Yr,S]         = infoPerSimAsList[S * nWeatherYears + Yr][1]
                Demand[:,:,:,:,Yr,S]            = infoPerSimAsList[S * nWeatherYears + Yr][2]

                # Temp arrays
                Country_LF_temp[:,:,:,Yr,S]          = infoPerSimAsList[S * nWeatherYears + Yr][3]
                Location_LF_temp[:,:,:,Yr,S]         = infoPerSimAsList[S * nWeatherYears + Yr][4]
                Demand_temp[:,:,:,:,Yr,S]            = infoPerSimAsList[S * nWeatherYears + Yr][5]

    return Country_LF, Location_LF, Demand, Country_LF_temp, Location_LF_temp, Demand_temp

#=============================================================================================================================================

#single simulation:      
def CollectSingleSimNEW(SimInputDir,nCountries,CalculateIntraday,countries, nLocations, simString, TestNewSims):

    cols_to_create = ['TEMP_DA', 'TEMP_ID', 'DEMAND_DA', 'DEMAND_ID']
    
    core_countries = ['SI', 'HU', 'HR', 'RO', 'SK']

      
    #Numpy array to store the values
    Country_LFSim           = np.zeros((4 + 3 * CalculateIntraday, 8784, nCountries), dtype=np.int32)
    Location_LFSim          = np.zeros((2 + 2 * CalculateIntraday, 8784, nLocations), dtype=np.int32)
    Demand                  = np.zeros((53,7,24,nCountries + nCountries * CalculateIntraday), dtype=np.int32)
    loadFactors             = ['TEMP_DA_','SOLAR_DA_', 'WIND_DA_', 'WINDOFF_DA_','SOLAR_ID_', 'WIND_ID_', 'WINDOFF_ID_']
    locations = []

    #The following arrays are just temproray arrays. These are just used to export the replaced value (sims testing) in the output files...
    Country_LFSim_temp      = np.zeros((4 + 3 * CalculateIntraday, 8784, nCountries), dtype=np.int32)
    Location_LFSim_temp     = np.zeros((2 + 2 * CalculateIntraday, 8784, nLocations), dtype=np.int32)
    Demand_temp             = np.zeros((53,7,24,nCountries + nCountries * CalculateIntraday), dtype=np.int32)

    for i in range(1, nLocations +1): #Runs 30 times cause there are 30 locations in the Netherlands
        if i < 10:
            locations.append("NL-LOC-0%.d" % i)
        else:
            locations.append("NL-LOC-%.d" % i)

    in_s                    = open(SimInputDir + simString + '.txt','rb') #Opening the input file
    inputFile               = pickle.load(in_s)     #using pickle to read the .txt file
    in_s.close()  

    # =========================================================================================================================
    # new simulations   
    new_s = pd.DataFrame(np.zeros(inputFile.shape), index=inputFile.index, columns=inputFile.columns)

    # The following if conditions are used to select and test the new simulations... 
    # Based on the the following values of the TestNewSims, the different simulations are selected in the model. 

    # 0 for only using old (default) weather sims
    # 1 for just using new demand sims for the available countries. For other countries use old sims 
    # 2 for using new weather sims for the available countries. For other countries use old sims 
    # 3 for using new weather/demand sims for available countries. For other countries use old sims. 

    if TestNewSims > 0:

        if TestNewSims == 1: # Here we only read the demand sims and replace the old sims for the available columns. 
            new_sim_data                    = pd.read_csv(SimInputDir[:-9] + "/TestDemandSims/HourlySim" + simString + '.csv')            
            common_columns                  = inputFile.columns.intersection(new_sim_data.columns)
            new_s.loc[:, common_columns]    = inputFile.loc[:, common_columns].copy() # have only the replaced data and set other data to zeros (keep old data for replaced ones)...           
            inputFile.loc[:, common_columns]= new_sim_data.loc[:, common_columns] # replace old data by new data

        if TestNewSims == 2: # Here we only read the weather sims and replace the old sims for the available columns.
            new_sim_data                    = pd.read_csv(SimInputDir[:-9] + "/TestWeatherSims/HourlySim" + simString + '.csv')            
            common_columns                  = inputFile.columns.intersection(new_sim_data.columns)
            new_s.loc[:, common_columns]    = inputFile.loc[:, common_columns].copy()
            inputFile.loc[:, common_columns]= new_sim_data.loc[:, common_columns]

        if TestNewSims == 3: # Here we read both weather and demand sims, combine them and replace the old sims for the available columns.
            demand_sims                     = pd.read_csv(SimInputDir[:-9] + "/TestDemandSims/HourlySim" + simString + '.csv')
            weather_sims                    = pd.read_csv(SimInputDir[:-9] + "/TestWeatherSims/HourlySim" + simString + '.csv')
            
            # concatenate to combine both the demand and weather sims.
            new_sim_data                    = pd.concat([demand_sims, weather_sims], axis = 1)            
            common_columns                  = inputFile.columns.intersection(new_sim_data.columns)
            new_s.loc[:, common_columns]    = inputFile.loc[:, common_columns].copy()
            inputFile.loc[:, common_columns]= new_sim_data.loc[:, common_columns]

    # =========================================================================================================================

    for region in core_countries:        
        for col in cols_to_create:
            inputFile[col+'_'+region] = inputFile[col+'_PT']


    for index, factor in enumerate(loadFactors):
        if index < len(Country_LFSim): #the value of index should be lesser than the length of Country_LFSim
            #adding the Country_LF values to the numpy arrays created above
            Country_LFSim[index,:len(inputFile),:] = np.round(SliceArray(inputFile, factor, countries) * (1 + 99 *(min(index,1))))
            Country_LFSim_temp[index,:len(new_s),:] = np.round(SliceArray(new_s, factor, countries) * (1 + 99 *(min(index,1)))) # Temp export data
            
            if index > 0 and index <3:
                Location_LFSim[index-1,:len(inputFile),:]   = np.round(SliceArray(inputFile,factor,locations) * 100)
                Location_LFSim_temp[index-1,:len(new_s),:]  = np.round(SliceArray(new_s,factor,locations) * 100) #--------> Temp file

            if index > 3 and  index < 6:         
                Location_LFSim[index-2,:len(inputFile),:]   = np.round(SliceArray(inputFile,factor,locations) * 100)
                Location_LFSim_temp[index-2,:len(new_s),:]  = np.round(SliceArray(new_s,factor,locations) * 100) #--------> Temp file

            
            if len(inputFile) < 8784:
                Country_LFSim[index,len(inputFile):,:]      = Country_LFSim[index,len(inputFile)-24:8760,:]
                Country_LFSim_temp[index,len(new_s):,:]     = Country_LFSim_temp[index,len(new_s)-24:8760,:] #--------> Temp file

                if index > 0 and index <3:       
                    Location_LFSim[index-1,len(inputFile):,:]       = Location_LFSim[index-1,len(inputFile)-24:8760,:]
                    Location_LFSim_temp[index-1,len(new_s):,:]      = Location_LFSim_temp[index-1,len(new_s)-24:8760,:] #--------> Temp file

                if index > 3 and index < 6:      
                    Location_LFSim[index-2,len(inputFile):,:]       = Location_LFSim[index-2,len(inputFile)-24:8760,:]
                    Location_LFSim_temp[index-2,len(new_s):,:]      = Location_LFSim_temp[index-2,len(new_s)-24:8760,:] #--------> Temp file

        
    demandInput             = np.array(SliceArray(inputFile,'DEMAND_DA_',countries), dtype=np.int32) #Creating a np array for each country
    demandInput_temp        = np.array(SliceArray(new_s,'DEMAND_DA_',countries), dtype=np.int32) # --------------> Temporary array

    if CalculateIntraday: 
        demandInputID =  np.array(SliceArray(inputFile,'DEMAND_ID_',countries), dtype=np.int32)
        demandInputID_temp  =  np.array(SliceArray(new_s,'DEMAND_ID_',countries), dtype=np.int32) # --------------> Temporary array

    for rowNr in range(0,len(inputFile),24):
        Tvalue_date             = datetime.datetime.strptime(inputFile['DATE (CET[247])'][rowNr], '%Y-%m-%d %H:%M') # + datetime.timedelta(hours = rowNr)
        WeekNr                  = DateTimeHelper.weekNumberFromDatetime(Tvalue_date)-1 #taking the week number form the date grabbed in the above line. 
        DoW                     = Tvalue_date.weekday()

        if Demand[WeekNr,DoW,1,0] == 0:
            Demand[WeekNr,DoW,:,:nCountries]  = demandInput[rowNr:rowNr + 24, :]
            Demand_temp[WeekNr,DoW,:,:nCountries]   = demandInput_temp[rowNr:rowNr + 24, :] # --------------> Temporary array

            if CalculateIntraday: 
                Demand[WeekNr,DoW,:,nCountries:]  = demandInputID[rowNr:rowNr + 24, :]
                Demand_temp[WeekNr,DoW,:,nCountries:]   = demandInputID_temp[rowNr:rowNr + 24, :] # --------------> Temporary array
            
    for DoW in range(7):
        if Demand[51,DoW,1,0] == 0: Demand[51,DoW,:,:] =Demand[50,DoW,:,:]
        if Demand[52,DoW,1,0] == 0: Demand[52,DoW,:,:] = Demand[51,DoW,:,:]
        if Demand[0,DoW,1,0] == 0: Demand[0,DoW,:,:] = Demand[1,DoW,:,:]

        # Temporarily storing the possible replaced simulation values...
        if Demand_temp[51,DoW,1,0] == 0: Demand_temp[51,DoW,:,:]    = Demand_temp[50,DoW,:,:]
        if Demand_temp[52,DoW,1,0] == 0: Demand_temp[52,DoW,:,:]    = Demand_temp[51,DoW,:,:]
        if Demand_temp[0,DoW,1,0] == 0: Demand_temp[0,DoW,:,:]      = Demand_temp[1,DoW,:,:]
    
    return Country_LFSim, Location_LFSim, Demand, Country_LFSim_temp, Location_LFSim_temp, Demand_temp

#=============================================================================================================================================
####  Function to get the data centers' demand in the modelled countires...
def Demand_Data_Centers(DataCenterDemandFile, DataCenterAIshareFile, DataCenterShapeFile, filesDelimiter, RegionName, Tstart, Tend, CalculateIntraday):

    # How many years are being modelled?
    modelled_years = Tend.year - Tstart.year + 1

    # Initialize the numpy arrays to hold the hourly data center demand
    # Dimensions: [year, 53, 7, 24, region]
    data_center_demand = np.zeros((modelled_years, 54, 7, 24, len(RegionName) + len(RegionName)*CalculateIntraday), dtype=np.float32)
    
    # Read the data center yearly demand for the modelled countries
    yearly_dc_demand = pd.read_csv(DataCenterDemandFile, delimiter=filesDelimiter, decimal=',')
    # Filter out rows where Region = 0
    yearly_dc_demand = yearly_dc_demand[yearly_dc_demand['Region'] != 0]
    yearly_dc_demand.reset_index(drop=True, inplace=True)
    
    # Read the temperature-dependent demand shape
    dc_shape            = pd.read_csv(DataCenterShapeFile, delimiter=filesDelimiter, decimal=',')
    dc_shape            = dc_shape.loc[dc_shape.Country.isin(RegionName)]
    dc_shape.index      = dc_shape.Country
    dc_shape            = dc_shape.reindex(RegionName)

    # Read the heating share & inference share
    Demand_Share        = pd.read_csv(DataCenterAIshareFile, delimiter=filesDelimiter, decimal=',')
    heating_share       = Demand_Share.iloc[1, :]  # row #1
    inference_share     = Demand_Share.iloc[0, :]  # row #0

    # Basic AI usage assumptions
    working_hours       = np.arange(8, 18)  # 8 AM to 5:00 PM
    weekend_factor      = 0.5

    # Pre-extract numeric monthly shape array for each region...
    # dc_shape.iloc[region] is a row of shape [Jan, Feb, ... Dec]
    # We'll store each row as a 12-element numpy array
    monthly_shapes = []
    for region_idx in range(len(RegionName)):
        # dc_shape columns should be the 12 months in order
        # If your columns are named differently, adjust as needed
        monthly_shapes.append(dc_shape.iloc[region_idx][1:].values)  # shape = (12,)
    monthly_shapes = np.array(monthly_shapes)  # shape = (n_regions, 12)

    # Loop over the regions...
    for region_idx in range(len(RegionName)):

        # For each model year in [Tstart, Tend]
        for y_idx in range(modelled_years):

            # Determine the actual year
            year = Tstart.year + y_idx  # corrected logic for multi-year runs

            # Yearly demand in MWh (original was TWh * 1e6)
            yearly_demand_mwh = yearly_dc_demand.loc[region_idx, str(year)] * 1e6

            # Fraction that is seasonal vs fraction from AI, etc.
            baseload_seasonal_fraction = heating_share[str(year)]
            ai_demand_fraction         = inference_share[str(year)]

            # Create date range for the entire year (hourly)
            hourly_index  = pd.date_range(start=f'{year}-01-01 00:00', end=f'{year}-12-31 23:00', freq='H')

            # Number of hours this year
            n_hours = len(hourly_index)

            # Vectorized creation of needed columns...           
            hours    = hourly_index.hour.to_numpy()
            months   = hourly_index.month.to_numpy()
            weekdays = hourly_index.weekday.to_numpy()

            # Week number: 'strftime("%U")' => Monday-based, 0–52
            weeks = hourly_index.strftime("%U").astype(int)

            # Seasonal shape for the baseload fraction
            baseload_seasonal_profile       = monthly_shapes[region_idx][months - 1]

            # Normalize
            baseload_seasonal_profile_norm  = baseload_seasonal_profile / baseload_seasonal_profile.sum()

            # Seasonal baseload demand
            total_seasonal_baseload         = yearly_demand_mwh * (1 - ai_demand_fraction) * baseload_seasonal_fraction
            hourly_seasonal_baseload        = total_seasonal_baseload * baseload_seasonal_profile_norm

            # -------------------------------------
            # AI demand / demand which picks up during office hours
            # -------------------------------------
            # 1.5 during working hours, 0.5 otherwise
            daily_ai_peak_profile = np.where(np.isin(hours, working_hours), 1.5, 0.5)

            # Seasonal factor for AI
            ai_seasonal = monthly_shapes[region_idx][months - 1]

            ai_profile_seasonal             = daily_ai_peak_profile * ai_seasonal
            ai_profile_seasonal_norm        = ai_profile_seasonal / ai_profile_seasonal.sum()

            ai_profile_non_seasonal_norm    = daily_ai_peak_profile / daily_ai_peak_profile.sum()

            # Total AI demand: splitted into a "seasonal" portion and a "non-seasonal" portion
            total_ai_seasonal_part          = yearly_demand_mwh * ai_demand_fraction * heating_share[str(year)]
            total_ai_non_seasonal_part      = yearly_demand_mwh * ai_demand_fraction * (1 - heating_share[str(year)])

            # Weekend adjustment
            # is_weekend = 1 if Saturday(5) or Sunday(6)
            is_weekend = (weekdays >= 5).astype(np.int32)

            # Scale factor for weekends
            # (1 - is_weekend*(1 - weekend_factor)) => 1 on weekdays, weekend_factor on weekends
            weekend_scale = 1.0 - is_weekend * (1.0 - weekend_factor)

            # Adjust AI profiles by weekend scaling
            ai_seasonal_adjusted        = ai_profile_seasonal_norm     * weekend_scale
            ai_non_seasonal_adjusted    = ai_profile_non_seasonal_norm * weekend_scale

            # Re-normalize so that total still matches the planned AI MWh
            ai_seasonal_adjusted        = (ai_seasonal_adjusted  / ai_seasonal_adjusted.sum())   * total_ai_seasonal_part
            ai_non_seasonal_adjusted    = (ai_non_seasonal_adjusted / ai_non_seasonal_adjusted.sum()) * total_ai_non_seasonal_part

            # -------------------------------------
            # Combine baseload + AI
            # -------------------------------------
            # Baseload non-seasonal fraction
            baseload_non_seasonal = (yearly_demand_mwh * (1 - baseload_seasonal_fraction) * (1 - ai_demand_fraction)) / n_hours

            # Summation
            total_demand = (baseload_non_seasonal + hourly_seasonal_baseload + ai_seasonal_adjusted + ai_non_seasonal_adjusted)

            # Validate total
            # The sum should be ~ yearly_demand_mwh
            if not np.isclose(total_demand.sum(), yearly_demand_mwh, rtol=1e-3):
                raise ValueError(f"Data demand mismatch in {RegionName[region_idx]}, {year}")

            data_center_demand[y_idx, weeks, weekdays, hours, region_idx] = total_demand

    # The following loop makes sure that we don't miss out few days at the start and end of the year... 
    for y_idx in range(modelled_years):
        # Copy all days/hours/regions for week 1 → week 0
        data_center_demand[y_idx, 0, :, :, :] = data_center_demand[y_idx, 1, :, :, :]

        # Copy all days/hours/regions for week 52 → week 51
        data_center_demand[y_idx, 52, :, :, :] = data_center_demand[y_idx, 51, :, :, :]

        # Copy all days/hours/regions for week 53 → week 52
        #data_center_demand[y_idx, 53, :, :, :] = data_center_demand[y_idx, 52, :, :, :]

    return data_center_demand
