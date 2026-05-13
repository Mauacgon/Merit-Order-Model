import numpy as np
import pandas as pd
import datetime
from MOM import DateTimeHelper

#====================================================================================================================================================

def SetPriceRegionInputs(countryFilePath, nCountries): #CountryInputs.csv and nCountries (nCountries is no. of countries read frokm NonArrayInputs)
    
    Countries       = pd.read_csv(countryFilePath, delimiter=';') #The DataFrame of the csv read
    
    #Priceregions is a recarray derived from the above "Countries" DataFrame 
    PriceRegions    = np.recarray((nCountries,), dtype=[('Region', np.int16), ('ExportMonthly', np.int16), ('ExportDaily', np.int16), ('Aggregation', np.int16),('NBMultiplier', np.int16), ('CapMarket',  np.int16),('GasHub',  np.int16), ('Country', np.int16)])
    
    #Initially an empty list of strings to add information regarding the name of each Price region, Eg: RegionName[0] = NL, RegionName[DE] = DE
    RegionName      = np.zeros(nCountries, np.dtype((str, 5)))  
    
    #Np zero arrays with number of countries as its size
    StartHeuristic  = np.zeros(nCountries, np.int16)
    
    #Numpy array of -1 values and having a size equal to the DataFrame Countries length
    CountryID       = np.zeros(len(Countries), np.int16) -1
    
    CTemp           = 0 #Temporary variable
    lastStartStopRegion = 0 #Temporary variable
    
    #The following loop runs as many times as the length of the DataFrame        
    for C in range(len(Countries)):
        if Countries.REGION[C] > 0: #Considering the rows that only has the REGION column value greater than 1
            
            #Just adding the info from the DataFrame into the recarray            
            PriceRegions.Region[CTemp]                  = Countries.REGION[C] - 1           # OFFSETTING so that Netherlands with REGION 1 beceomes 0
            PriceRegions.ExportMonthly[CTemp]           = Countries.EXPORT_MONTHLY[C] - 1   # OFFSETTING so that Netherlands with REGION 1 beceomes 0
            PriceRegions.ExportDaily[CTemp]             = Countries.EXPORT_DAILY[C] - 1     # OFFSETTING so that Netherlands with REGION 1 beceomes 0
            PriceRegions.Aggregation[CTemp]             = Countries.AGGREGATION[C]          # NO OFFSETTING for aggregation and following values.
            PriceRegions.CapMarket[CTemp]               = Countries.CAPACITY_MARKET[C]      # NO OFFSETTING for capacity market
            PriceRegions.GasHub[CTemp]                  = Countries.GAS_HUB[C]              # NO OFFSETTING for GAS HUB
            PriceRegions.NBMultiplier[CTemp]            = Countries.NB_MULTIPLIER[C]        # NO OFFSETTING for NB Multiplier
            PriceRegions.Country[CTemp]                 = C                                 #Assigning the country number. Eg: 0 for NL, 1 for DE, etc.
            
            if Countries.HEURISTIC[C] > 0: #if the heuristic column is more than 1
                StartHeuristic[PriceRegions.Region[CTemp]] = 1                              #setting the heuristic value to 1
                lastStartStopRegion                        = PriceRegions.Region[CTemp]     #setting the laststartstopRegion value to 1      
            RegionName[CTemp]                           = Countries.COUNTRY_NAME[C]         #Assign the country name for each PriceRegion, Eg: NL = 0, DE = 1
            CountryID[C]                                = CTemp                             #CountryID is same as the Ctemp(the numbers). i.e. NL is 0, DE is 1, etc... 
            CTemp                                      += 1                                 #updating the CTemp value to continue the loop
        
    StartHeuristic[lastStartStopRegion] = 3                                                 #keeping the StartHeuristic value to 2 for the last country alone
    return PriceRegions, RegionName, StartHeuristic, CountryID

#====================================================================================================================================================
    
def SetCHPShape(CHPHourlyFilePath, CHPDailyFilePath, CHPMonthlyFilePath, Countries):
    CHPHourly       = np.array(pd.read_csv(CHPHourlyFilePath, delimiter=';', decimal=',', index_col=0), dtype=float , ndmin=2) #CHPHourly.csv
    CHPDaily        = np.array(pd.read_csv(CHPDailyFilePath, delimiter=';', decimal=',', index_col=0), dtype=float , ndmin=2)  #CHPDaily.csv
    CHPMonthly      = np.array(pd.read_csv(CHPMonthlyFilePath, delimiter=';', decimal=',', index_col=0), dtype=float , ndmin=2)#CHPMonthly.csv
    ActiveCountries = np.flatnonzero(Countries.REGION) # IF countries.region is not zero, then the country is active in the program. 
    CHPShape        = np.zeros((len(ActiveCountries), 12, 7, 25), dtype=float) #Just creating a numpy array to fill in the values. 

    for C, cIndex in enumerate(ActiveCountries): #for loop to fill in the values from the csv to the numpy array

        for M in range(12):               #M stands for month 1-12
            for D in range(7):            #D stands for weekday 1-7
                CHPMonthlyDaily         = CHPMonthly[M, cIndex] * CHPDaily[D, cIndex]
                CHPShape[C, M, D, 0]    = CHPMonthlyDaily
                CHPShape[C, M, D, 1:25] = CHPMonthlyDaily * CHPHourly[0:24, cIndex]

    return CHPShape
#====================================================================================================================================================
    
def SetFuelPrices(FuelPricesFilePath, FuelAddOnFilePath,ESGasPricePath):
    FuelpricesFile  = pd.read_csv(FuelPricesFilePath, delimiter = ';', decimal=',') #FuelPrices.csv 
    AddOnFile       = pd.read_csv(FuelAddOnFilePath, delimiter = ';', decimal=',') #FuelAddon.csv

    #If there is some error in reading this gas price cap file. 
    try:
        esgascap_df     = pd.read_csv(ESGasPricePath, delimiter =';', decimal =',') #ESGasPriceCap.csv
        ES_GCAP         = np.array(esgascap_df, dtype=float) #Creating a numpy array that includes the Spanish gas price cap
    except:
        ES_GCAP         = np.zeros((100000,2))    

    # Columns for the Fuelprices.csv
    coltoUse_FuelPrices  = ["Date","FX", "Brent","Coal","Gas","EUA","Biomass", 'FX Eur/Pound', 'NBP', 'UKA', "TTF","Austria VTP",\
        	"CZ VTP", "MGP","MIB Gas","NBP","NCG","TRF", "PolPX","PSV","SK VTP","TRS","GasPool","Zeebrugge"]
    # Columns for the FuelAddon.csv
    coltoUse_FuelAddon  = ['Fuels','FX', 'Brent','Coal','Gas','EUA','Biomass', 'FX Eur/Pound', 'NBP', 'UKA', 'TTF','Austria VTP',\
         'CZ VTP','MGP','MIB Gas','NBP','NCG','Peg Nord','PolPX','PSV','SK VTP','TRS','GasPool','Zeebrugge']
    
    if 'UKA' in FuelpricesFile: #Checking if UKA is present in the FuelPrices.csv if not assign a dummy variable. 
        UKA = np.array(FuelpricesFile['UKA'], dtype=float, ndmin= 2)
        UKA = np.transpose(UKA) 
    else:
        UKA = np.zeros((len(df_Fuels),1))
        FuelpricesFile['UKA'] = FuelpricesFile['EUA']

    if 'FX Eur/Pound' not in FuelpricesFile:
        FuelpricesFile['FX Eur/Pound'] = 1

    if 'CSP' in FuelpricesFile:#Checking if CSP is present in the FuelPrices.csv if not assign a dummy variable. 
        CSP = np.array(FuelpricesFile['CSP'], dtype=float, ndmin = 2)
        CSP = np.transpose(CSP)
    else:
        CSP = np.zeros((len(df_Fuels),1))

    #df_Fuels        = FuelpricesFile.loc[:, FuelpricesFile.columns.isin(coltoUse_FuelPrices)]       #Choosing the columns for fuel prices 
    #df_FuelAddOn    = AddOnFile.loc[:, AddOnFile.columns.isin(coltoUse_FuelAddon)]                  #Choosing the columns for fueladdon 

    df_Fuels        = FuelpricesFile[coltoUse_FuelPrices]
    df_FuelAddOn    = AddOnFile[coltoUse_FuelAddon]

    Fuels           = np.array(df_Fuels, dtype=float, ndmin =2) #creating Fuels numpy array from the DataFrame
    FuelAddOn       = np.array(df_FuelAddOn, dtype=float, ndmin =1) #creating Addon numpy array from the DataFrame

    if 'UKA' in FuelpricesFile: #Checking if UKA is present in the FuelPrices.csv if not assign a dummy variable. 
        UKA = np.array(FuelpricesFile['UKA'], dtype=float, ndmin= 2)
        UKA = np.transpose(UKA)
    else:
        UKA = np.zeros((len(df_Fuels),1))

    if 'CSP' in FuelpricesFile:#Checking if CSP is present in the FuelPrices.csv if not assign a dummy variable. 
        CSP = np.array(FuelpricesFile['CSP'], dtype=float, ndmin = 2)
        CSP = np.transpose(CSP)
    else:
        CSP = np.zeros((len(df_Fuels),1))

    return Fuels, FuelAddOn, UKA, CSP,ES_GCAP

def UpdateSTPrices(ShortTermFuelPricesFilePath, Fuels) :
    inputFile       = pd.read_csv(ShortTermFuelPricesFilePath, delimiter = ';', decimal=',') #LastSTPriceFile.csv 
    ShortTermFuels  = inputFile.transpose()
    ShortTermFuels.columns=ShortTermFuels.iloc[0] #updating the column name (Now column name and first row are identical)
    ShortTermFuels  = ShortTermFuels.drop(ShortTermFuels.index[0])
    ShortTermFuels  = ShortTermFuels.drop(ShortTermFuels.index[0])
    ShortTermFuels  = ShortTermFuels.drop(ShortTermFuels.index[0]) #dropping the Fuel, Trayport and Manual rows. Only Final row is considered 
    
    # Determine day ahead date and the rows that need adjustments
    excelDate = (datetime.date.today() - datetime.date(1899,12,30)).days + 1
    rownextday=Fuels[:,0]==excelDate
    rowid=Fuels[:,0]>=excelDate 
    
    # Add the price difference of the short term price update and the initial curve to the future curve    
    Fuels[rowid,5]+=float(ShortTermFuels['Carbon'])-Fuels[rownextday, 5]
    Fuels[rowid,3]+=float(ShortTermFuels['Coal'])-Fuels[rownextday, 3]
    Fuels[rowid,1]+=float(ShortTermFuels['USD/EUR'])-Fuels[rownextday, 1]
    Fuels[rowid,7:21]+=float(ShortTermFuels['DA'])-Fuels[rownextday, 4]
    Fuels[rowid,4]+=float(ShortTermFuels['DA'])-Fuels[rownextday, 4]
    fuelUpdate = str(int(ShortTermFuels['Rundate'][0]))    #Update the date 
    return(Fuels, fuelUpdate)


def SetMarkup(MarkupFilePath,countries):
    inputFile = pd.read_csv(MarkupFilePath, delimiter = ';', decimal=',') #read from markup.csv file
    colToKeep = [None] * (len(countries)) #first creating a list of no.of countries 
    for i in range(len(countries)):
        colToKeep[i] = countries[i]  #Now adding the country names to the list created above. 
    Markup = np.zeros((len(countries),5011),dtype=float)
    Markup[:,10:111] = inputFile.loc[:][colToKeep].transpose()
    return(Markup)
 
#====================================================================================================================
  
def SetAvailability(countries, dataranges,nSims, AvailabilityFactor, Tstart, Tend,UseOfHistoricAvailabillity, PlantList, InputFile,DefaultAvailability, RelevelFuelAvailability,PriceRegions):
    
    Availability        = np.zeros((Tend-Tstart+1,len(countries),10, nSims),dtype=float) #4-D array (No.of days, no. of countries, 10, No. of simulations)
    for S in range(nSims):
        Availability[:,0,0,S] = np.arange(Tstart,Tend+1) #adding the dates to the numpy array.
   
    # colNames = ['Date','Nuclear_DE', 'Coal_DE', 'Lignite_DE', 'Gas_DE', 'Oil_DE', 'Nuclear_FR','Coal_FR', 'Gas_FR', 'Oil_FR','Coal_GB','Gas_GB', 'OCGT_GB' , 'Oil_GB', 'Nuclear_CH', 'Nuclear_BE' , 'Coal_BE', 'Gas_BE', 'Coal_NL', 'Gas_NL', 'Nuclear_NL']
           
    AvailableCapacity     = np.zeros((len(Availability),len(countries),6), dtype=float) # 6 for coal, gas, nuclear, oil, lignite, biomass, etc. 
    daterange             = Availability[:len(AvailableCapacity),0,0]
    FTInd                 = [0,1,2,2,3,3,4,4,4,5,5] #This is the fuel ID found in the plantlist (Eg: for hydro its 11)

    for U in range(len(PlantList)-1): #looping through the plantlist rec_array to get all the plant info 
        Capacity    = PlantList.CMax[U]
        C           = PlantList.CO[U] -1
        FuelType    = PlantList.FT[U] -1
        DecomDate   = PlantList.DD[U]
        ComDate     = PlantList.CD[U]
        if FuelType <11: #  11 is for hydro 
            FINDEX      = FTInd[FuelType]
            dateDummy   = daterange >= ComDate
            dateDummy   = (daterange < DecomDate)* dateDummy
            AvailableCapacity[dateDummy[:,0], C, FINDEX] += Capacity
             
    InputFile                   = pd.read_csv(InputFile, delimiter = ';', decimal=',') #LastAvailabilityUpdate.csv
    InputFile2                  = InputFile.fillna(0) #filling all the na with zero 
    InputFile2                  = np.array(InputFile2, dtype=np.int32 , ndmin =2) #Changing the DataFrame to a numpy array 
        
    DefaultAvailability         = pd.read_csv(DefaultAvailability, delimiter = ';', decimal=',', header=None) #DefaultAvailability.csv

    if 'Nuclear_NL' in DefaultAvailability.iloc[:,0].values:
        country_index           = DefaultAvailability.iloc[:,0].values
        DefaultAvailability     = DefaultAvailability.iloc[:,1:]
    else:
        country_index = []

    DefaultAvailability         = np.array(DefaultAvailability, dtype=float , ndmin =2) #changing DataFrame to np array
        
    RelevelFuelAvailability     = pd.read_csv(RelevelFuelAvailability, delimiter = ';', decimal=',') #RelevelFuelAvailability.csv
    RelevelFuelAvailability     = np.array(RelevelFuelAvailability, dtype=float , ndmin =2) #DataFrame to np array 
    
    UseOfHistoricAvailabillity  = DateTimeHelper.excel_date(UseOfHistoricAvailabillity) #reading the datetime 

    if UseOfHistoricAvailabillity > InputFile2[len(InputFile)-1,0]: #comparing with the last row of the first column(date column)
        UseOfHistoricAvailabillity = InputFile2[len(InputFile)-1,0]

    maandDummy = np.zeros(len(AvailableCapacity), dtype=np.int16)     
    for i in range(len(AvailableCapacity)):
        maand           = DateTimeHelper.from_excel_ordinal(Availability[i,0,0,0])
        maandDummy[i]   = maand.month - 1 + (maand.year - 2017) *12 #getting the dates from availability array and addding it to maandDummy 
    
#    if len(AvailabilityFactor) > 1:     
#        firstDateStr        = str(int(AvailabilityFactor[0,0,0]))
#        firstDate           = datetime.datetime(int(firstDateStr[:4]),int(firstDateStr[4:6]),int(firstDateStr[6:8]))
#        firstSimDate        = (firstDate - excelEpoch).days
#        useAVSims           = True
#    else:
#        useAVSims           = False

    for C in range(len(countries)):
        
        if 'Nuclear_' + countries[C] in country_index:
            Cindex = round(np.where(country_index == 'Nuclear_' + countries[C])[0][0] / 6)
        else:
            Cindex = PriceRegions.Country[C]
            if Cindex > len(DefaultAvailability) / 6: Cindex = (len(DefaultAvailability) - 6) / 6
        
        for FuelType in range(1,7):  #considering the column names and location                 
            ColID           = 0
            StringToFind    = dataranges[FuelType] + countries[C] #Eg: Nuclear_+NL = Nuclear_NL
            
            if StringToFind in InputFile.columns: #checking if the above formed column name exists in inputfile
                ColID       = InputFile.columns.get_loc(StringToFind) #if so, get the loc and update ColID       
            # ColIDSims       = 0
            # if StringToFind in colNames:
            #     ColIDSims   = colNames.index(StringToFind)     
                
            RelevelFactor = RelevelFuelAvailability[FuelType-1, Cindex+1] #Taking in the releveling factor now.
            for i in range(len(AvailableCapacity)):
                if Availability[i,0,0,0] > UseOfHistoricAvailabillity or ColID == 0:
                    Availability[i,C, FuelType,:] = DefaultAvailability[(Cindex)*6+FuelType-1,maandDummy[i]]
                else:
                    RowId = int(Availability[i, 0, 0,0] - InputFile2[0, 0])                                     
                    if AvailableCapacity[i, C, FuelType-1] > 0 and InputFile2[RowId, ColID] > 0 :
                        Availability[i, C, FuelType,:] = InputFile2[RowId, ColID]/ AvailableCapacity[i, C, FuelType-1] / RelevelFactor
                    else:
                        Availability[i,C, FuelType,:] = DefaultAvailability[(Cindex)*6+FuelType-1, maandDummy[i]]
#                if useAVSims:
#                    if Availability[i,0,0,0] > firstSimDate and ColIDSims != 0:
#                        RowId = int(Availability[i, 0, 0,0] - firstSimDate)         
#                        Availability[i,C, FuelType,:] = AvailabilityFactor[RowId,ColIDSims,:]
                            
    Availability[:,:,7,:] = Availability[:,:,2,:]
    Availability[:,:,8,:] = Availability[:,:,4,:]
    Availability[:,:,9,:] = float(1)

    return(Availability)


def read_and_format_availability_percentages(filepath: str, historical_threshold_date: pd.Timestamp):
    """Reads and formats the availability percentages file that Niranjan created from ENTSOE UMMs per fuel type."""
    df = pd.read_csv(filepath, sep=";", decimal=",")
    df["VALUEDATETIME"] = pd.to_datetime(df["VALUEDATETIME"])
    df = df[df["VALUEDATETIME"] <= historical_threshold_date]
    df["VALUEDATETIME"] = df["VALUEDATETIME"].apply(DateTimeHelper.excel_date)
    return df


def read_and_format_default_availability(filepath: str):
    """Read and format the default availability csv that is exported by the MOM LTMO."""
    df = pd.read_csv(filepath, sep=";", decimal=",", header=None) # this export doesn't have any headers
    # Create monthly date range to set as index
    total_months = df.shape[-1] - 1 # the length of the columns of the def availability file are equal to the total no of months (subtract 1 because the first column are the dates)
    start_date_def_av = pd.Timestamp("2017-01-01") # this timestamp is the beginning of the default avail. 
    end_date_def_av = start_date_def_av + pd.DateOffset(years=total_months/12) - pd.Timedelta(days=1) # subtract 1 day because otherwise it will end at 2041-01-01 for example instead of 2040-12-31
    monthly_date_range = pd.date_range(start=start_date_def_av, end=end_date_def_av, freq="MS") # for monthly datetimes with start of the month as timestamp
    # More formatting
    df = df.rename(columns={0: "fuel_types"})
    df = df.set_index("fuel_types")
    df.columns = monthly_date_range
    df = df.T
    df = df.resample("D").ffill()
    full_daily_index = pd.date_range(start=start_date_def_av, end=end_date_def_av, freq='D') # extending the date range since resampling stops at the last date
    df = df.reindex(full_daily_index, method='ffill')
    df.index.name = "VALUEDATETIME"
    df = df.reset_index()
    df["VALUEDATETIME"] = df["VALUEDATETIME"].apply(DateTimeHelper.excel_date)
    return df


def fill_availabilities_array(countries: np.ndarray, availability_array: np.ndarray, availability_percentage_df: pd.DataFrame, full_date_range: np.ndarray):
    """Loop over default availability percentages and UMM availability percentages and fill the ``availability`` availabilities array."""
    fueltype_conversion_dict = {
        "nuclear": 1,
        "coal": 2,
        "lignite": 3,
        "gas": 4,
        "oil": 5,
        "biomass": 6
    }

    availability_df_dates = np.array(availability_percentage_df["VALUEDATETIME"], dtype=float)
    # Find the indices of matching elements between the full date range of the ``availability`` array and the input availability array
    match_index_av, match_index_av_pct = np.where(availability_df_dates == full_date_range)

    availability_pct_cols = availability_percentage_df.columns

    for country_index in range(0, len(countries)):
        country_str = countries[country_index]

        fuel_category_cols = [col for col in availability_pct_cols if f"_{country_str}" in col] # fetch list of fuel types that are in the ``availability_percentage_df``, if empty then skip

        if fuel_category_cols is None:
            continue
        
        for fuel_category in fuel_category_cols:
            fuel_type_str = fuel_category.split("_")[0].lower() # make it lowercase to match with fuel conversion dict

            try:
                fuel_type = fueltype_conversion_dict[fuel_type_str] # if there are fuel types in the percentage df that Niranjan made that we are not after, just skip
            except KeyError:
                continue
            
            values = np.array(availability_percentage_df[fuel_category], dtype=float)
            values = values[match_index_av_pct] # extract the values of each fuel type

            availability_array[:,country_index,fuel_type,0][match_index_av] = values # no need to return anything as the values are edited in place


def setNewAvailability(countries, nSims, Tstart, Tend, UseOfHistoricAvailabillity, AvailabilityPercentagePath, DefaultAvailabilityPath):
    """This function was added in Feb 25 to replicate the array returned by ``SetAvailability()`` above, whilst using daily availabilities per fuel type derived from ENTSOE"""
    av_pct_df = read_and_format_availability_percentages(filepath=AvailabilityPercentagePath, historical_threshold_date=UseOfHistoricAvailabillity)
    def_av_df = read_and_format_default_availability(filepath=DefaultAvailabilityPath)

    # initialize the availability 4-dim array (timestamps, countries, 10 (9 fuels + redundant dat col), number of sims
    availability = np.zeros((Tend-Tstart+1, len(countries), 10, nSims), dtype=float)

    for simulation in range(nSims):
        availability[:,0,0,simulation] = np.arange(Tstart, Tend+1)

    available_capacity = np.zeros((len(availability), len(countries), 6), dtype=float) # 6 for coal, gas, nuclear, oil, lignite, biomass, etc. 
    total_date_range = availability[:len(available_capacity),0,0][:,0].reshape(-1, 1) # this is ridiculous but I need a (daily_length, 1) numpy array shape

    fill_availabilities_array(
        countries=countries,
        availability_array=availability,
        availability_percentage_df=def_av_df, # replace zeros by default availability 
        full_date_range=total_date_range
    )

    fill_availabilities_array(
        countries=countries,
        availability_array=availability,
        availability_percentage_df=av_pct_df, # replace default availability by avail. percentages if possible
        full_date_range=total_date_range
    )

    availability[:,:,7,:] = availability[:,:,2,:]
    availability[:,:,8,:] = availability[:,:,4,:]
    availability[:,:,9,:] = float(1)
    availability[:,:,:,1:] = availability[:,:,:,0:1] # this guarantees that every "sim" has the same daily availability

    return availability