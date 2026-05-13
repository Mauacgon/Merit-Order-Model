# -*- coding: utf-8 -*-
import numpy as np
import pandas as pd
from MOM import CollectCrossBorderInputs
from MOM import CollectResLoadInputs
from MOM import CollectCountryInputs
from MOM import CollectPlantInputs
import os
from datetime import date, timedelta, datetime     
import time
#import logging
import pickle
from MOM.DateTimeHelper import excelEpoch
#logger = logging.getLogger("ltmo")

class Logger:
    def info(self,x):
        print(x)

logger = Logger()

printTimer = True

class MeritOrderInputPaths: #Assigning the path for all the input files necessary. 

    def __init__(self, location, inputsFrom, scenarioPath,runTypePath, useLocalFiles, tmpFolder, weatherDir, globalPath):

        if useLocalFiles == 'LOCAL':
            sharedLocation      = os.path.join(location,'Local')
            analyticsLocation   = os.path.join(location,'Local')
            if runTypePath == '/Strategic' :
                sharedLocation      = os.path.join(location,'Scenario Settings' + '/' + runTypePath + '/General')
                analyticsLocation   = os.path.join(location,'Scenario Settings' + '/' + runTypePath + '/General')
        elif useLocalFiles == 'NETWORK' :
            sharedLocation      = '//svpzemnasp0001.pzem.local.int/app_data/BU Portfolio Analytics/Shared/Merit Order Data/'
            analyticsLocation   = '//svpzemnasp0001.pzem.local.int/app_data/BU Portfolio Analytics/Market Analysis/Power/Models & Tools/Merit Order/Data Files'
        elif useLocalFiles == 'CLOUD':            
            if runTypePath == '/Short-Term':
                analyticsLocation   = '/dbfs/mnt/silver/MOM/Short-Term/Model Inputs/'
                sharedLocation      = '/dbfs/mnt/silver/MOM/Short-Term/Model Inputs/'
            else: 
                analyticsLocation   = os.path.join(location, 'Scenario Settings' + '/' + runTypePath + '/' + scenarioPath)
                sharedLocation      = os.path.join(location, 'Scenario Settings' + '/' + runTypePath + '/' + scenarioPath)
        
        self.WeatherRunDirPathFormat        = os.path.join(analyticsLocation,weatherDir)

        if useLocalFiles == 'NETWORK': 
            self.WeatherRunDirPathFormat    = os.path.join(analyticsLocation,'CSV Inputs', weatherDir)
        self.HistoricResLoadDataFilePath    = os.path.join(analyticsLocation,'ResLoadData.csv')
        self.NTCFactorFilePath              = os.path.join(analyticsLocation,'NTCValues.csv')
        self.OutageListFilePath             = os.path.join(analyticsLocation,'LastRemit.csv')
        self.LastPTDFFilePath               = os.path.join(analyticsLocation,'LastPTDFs.csv')
        self.flowsFilePath                  = os.path.join(analyticsLocation,'PricesAndFlows2.csv')   
        self.STFuelsFilePath                = os.path.join(sharedLocation, 'LastSTPriceFile','LastSTPriceFile.csv')
        self.NTCForecastFilePath            = os.path.join(sharedLocation,'NTCForecast.csv')
        self.AvailabilityFilePathNEW        = os.path.join(sharedLocation,'LastAvailabilityUpdate.csv')

        self.globalPath                             = globalPath 

        if runTypePath == '/Short-Term' and inputsFrom == 'CLOUD': location = location + '/' + scenarioPath
        else:location    = os.path.join(location, 'Scenario Settings' + '/' + runTypePath + '/' + scenarioPath)

        self.filesDelimiter                     = ';'  #general delimiter for all files
        self.NTCMatrixFilePath                  = os.path.join(location,'NTCMatrix.csv')
        self.countryFilePath                    = os.path.join(location,'CountryInputs.csv')
        self.scalarSettingsFilePath             = os.path.join(location,'nonArrayInputs.csv')
        self.yearlyInputs                       = os.path.join(location,'YearlyInputs.csv')
        self.newInterconnectionsFilePath        = os.path.join(location,'NewInterconnections.csv')
        self.dailyHydroShapeFilePath            = os.path.join(location,'DailyHydroShape.csv')
        self.reservoirInputFilePath             = os.path.join(location,'ReservoirSettings.csv')
        self.storageSettingsFilePath            = os.path.join(location,'StorageSettings.csv')
        self.storageCapacityFilePath            = os.path.join(location,'StorageCapacity.csv')
        self.EVandHeatProfileFilePath           = os.path.join(location,'EVandHPProfiles.csv')
        self.CHPHourlyFilePath                  = os.path.join(location,'CHPHourly.csv')
        self.CHPDailyFilePath                   = os.path.join(location,'CHPDaily.csv')
        self.CHPMonthlyFilePath                 = os.path.join(location,'CHPMonthly.csv')
        self.MonthDemCorFilePath                = os.path.join(location,'MonthlyDemandCor.csv')
        self.WeeklyDemCorFilePath               = os.path.join(location,'WeeklyDemandCor.csv')
        self.HourlyDemCorFilePath               = os.path.join(location,'HourlyDemandCor.csv')
        self.NuclearPricingFilePath             = os.path.join(location,'NuclearPricing.csv')
        self.ExoImportsFilePath                 = os.path.join(location,'ExoImports.csv')
        self.FuelPricesFilePath                 = os.path.join(location,'FuelPrices.csv')
        self.CostForCoalTransportFilePath       = os.path.join(location,'CostForCoalTransport.csv')
        self.MarkupFilePath                     = os.path.join(location,'Markup.csv')
        self.AggregationSettingsFilePath        = os.path.join(location,'AggregationSettings.csv')
        self.PlantListFilePath                  = os.path.join(location,'PlantList.csv')
        self.ForwardCurve                       = os.path.join(location,'InputForward.csv')
        self.RelevelFactorFuels	                = os.path.join(location,'RelevelFuelAvailability.csv')
        self.DefaultAvailability                = os.path.join(location,'DefaultAvailability.csv')
        self.NewBuildSpecs                      = os.path.join(location,'NewBuildSpecs.csv')
        self.NewBuildManual                     = os.path.join(location,'NewBuildManual.csv')
        self.FuelAddOnFilePath                  = os.path.join(location,'FuelAddOn.csv')
        self.ESGasPricePath                     = os.path.join(location,'ESGasPriceCap.csv')
        self.AvailabilityPercentages            = os.path.join(location,'Availability_Percentages.csv')
        self.DataCenterDemand                   = os.path.join(location,'DataCenterDemand.csv')
        self.DataCenterAIshare                  = os.path.join(location,'DataCenterAIshare.csv')
        self.DataCenterShape                    = os.path.join(location,'DataCenterShape.csv')

        #this can be a bit nicer but ok, lets just make it exists
        self.TmpFolder = tmpFolder
        if not os.path.exists(tmpFolder):
            os.makedirs(tmpFolder)    
     
class Settings:
    def __init__(self, inputPath, inputsFrom, ContinueNewBuild_FullSim, runTypePath, scenarioName, numSims=None, TendInp=None, outputPath = None, threads = None):     
       #Read and transpose the matrix because we want to index with the headers names
        if runTypePath == '/Short-Term' and inputsFrom == 'CLOUD':
            location = inputPath + '/' +scenarioName
        else:
            location            = os.path.join(inputPath, 'Scenario Settings' + '/' + runTypePath + '/' + scenarioName)

        tmpScalars          = pd.read_csv(os.path.join(location, 'nonArrayInputs.csv'), ';')
        tmpScalars          = tmpScalars.transpose()
        tmpScalars.columns  = tmpScalars.iloc[0]
        tmpScalars          = tmpScalars.drop(tmpScalars.index[0])
        
        def ConvertDutchText2bool(s):
            if s == True or s == "WAAR" or s == "Waar" or s == "True" or s == "TRUE":
                return True
            return False
    
        #start indexing the data and put it in a structure
        self.RunDateTime         = pd.to_datetime(tmpScalars['RunDateTime'][0], format="%Y-%m-%d %H:%M:%S")
        self.Tstart              = pd.to_datetime(tmpScalars['Tstart'][0], format="%d-%m-%Y")
        self.relevelDate         = pd.to_datetime(tmpScalars['relevelDate'][0], format="%d-%m-%Y")
        self.THist               = pd.to_datetime(tmpScalars['THist'][0], format="%d-%m-%Y")
        self.FBStartDate         = pd.to_datetime(tmpScalars['FBStartDate'][0], format="%d-%m-%Y")
        self.FBToDate            = pd.to_datetime(tmpScalars['FBToDate'][0], format="%d-%m-%Y")
        self.UseOfHistoricAvailability = pd.to_datetime(tmpScalars['UseOfHistoricAvailability'][0], format="%d-%m-%Y")
        self.TstartFuelLF        = pd.to_datetime(tmpScalars['TstartFuelLF'][0], format="%d-%m-%Y")    
        self.TstartExcel         = (self.Tstart - excelEpoch).days

        self.THistExcel          = (self.THist - excelEpoch).days
        self.ScenarioName        = str(tmpScalars['ScenarioName'][0])
        self.RunType             = str(tmpScalars['RunType'][0])
        self.WeatherModel        = str(tmpScalars['WeatherModel'][0])
        self.FirstSim            = int(tmpScalars['FirstSim'])
        if ContinueNewBuild_FullSim: self.NewBuildMethod = 1
        else: self.NewBuildMethod = int(tmpScalars['NewBuildMethod'])
        self.StepSize            = int(tmpScalars['StepSize'])
        self.nMonthlyExport      = int(tmpScalars['nMonthlyExport'])
        self.nHourlyExport       = int(tmpScalars['nHourlyExport'])
        self.nFuels              = int(tmpScalars['nFuels'])
        self.nRenewables         = int(tmpScalars['nRenewables'])
        self.nCountries          = int(tmpScalars['nCountries'])
        self.nPriceRegions       = int(tmpScalars['nPriceRegions']) 
        self.IDPremium           = int(tmpScalars['IDPremium'])
        self.nStartStopIterations= int(tmpScalars['nStartStopIterations'])
        self.firstSimYr          = int(tmpScalars['firstSimYr'])
        self.lastSimYr           = int(tmpScalars['lastSimYr'])
        self.IDRampShare         = float(tmpScalars['IDRampShare'])/100
        self.TestNewSims         = int(tmpScalars['TestNewSims'][0])
        self.startCostAllocation = int(tmpScalars['StartCostAllocation'])
        try:
            self.CurtailmentPrice = int(tmpScalars['CurtailmentPrice'])
        except:
            self.CurtailmentPrice = -10
        #text to boolean
        self.StartStop           = ConvertDutchText2bool(tmpScalars['StartStop'][0])
        self.HydroDummy          = ConvertDutchText2bool(tmpScalars['HydroDummy'][0])
        self.StorageDummy        = ConvertDutchText2bool(tmpScalars['StorageDummy'][0])    
        self.UseFlowBased        = ConvertDutchText2bool(tmpScalars['UseFlowBased'][0])
        self.UseWeatherRuns      = ConvertDutchText2bool(tmpScalars['UseWeatherRuns'][0])
        self.CalculateIntraday   = ConvertDutchText2bool(tmpScalars['CalculateIntraday'][0])
        self.ASModule            = ConvertDutchText2bool(tmpScalars['AncillaryService'][0])
        self.UseFuelLoadFactor   = ConvertDutchText2bool(tmpScalars['UseFuelLoadFactor'][0])
        self.MarkupDummy         = ConvertDutchText2bool(tmpScalars['MarkupDummy'][0])
        self.ExpRenAtLoc         = ConvertDutchText2bool(tmpScalars['ExpRenAtLoc'][0])
        self.ExportPlantGeneration = ConvertDutchText2bool(tmpScalars['ExportPlantGeneration'][0])
        self.UseNewAvailability  = ConvertDutchText2bool(tmpScalars['UseNewAvailability'][0])

        if numSims is None:
            try:
                self.nFullSimsNewBuild = int(tmpScalars['ContinueNewBuildnSims'])
            except:
                self.nFullSimsNewBuild = int(tmpScalars['nSims'])
            
            self.nSims = int(tmpScalars['nSims'])
            self.nSimsFuelRelevel = int(tmpScalars['nSims'])
            if ContinueNewBuild_FullSim:
                self.nSims = self.nFullSimsNewBuild
                self.nSimsFuelRelevel = self.nFullSimsNewBuild
        else:
            try:
                self.nFullSimsNewBuild = int(tmpScalars['ContinueNewBuildnSims'])
            except:
                self.nFullSimsNewBuild = numSims

            self.nSims = numSims
            self.nSimsFuelRelevel = numSims

        if TendInp is None: self.Tend = pd.to_datetime(tmpScalars['Tend'][0], format="%d-%m-%Y") 
        else: self.Tend =  pd.to_datetime(TendInp.strftime("%Y-%m-%d"))
        if outputPath is None: self.DBExportPath =str(tmpScalars['DBExportPath'][0])
        else: self.DBExportPath = outputPath
        if threads is None: self.Max_Threads = int(tmpScalars['Max_Threads'])
        else: self.Max_Threads = threads
        self.TendExcel           = (self.Tend - excelEpoch).days
        
        logger.info("#SIMS: %d" % self.nSims)  
        
class MeritOrderSettings: 
    def __init__(self, rundateTimeS, inputsFrom, Fullsimrun, ManualNewBuild, inputset,sim_range,maxSim, inputPath, globalPath, scenarioName, runTypePath, tmpFolder, useLocalFiles = False, simInputFolder=None, inputPathSims = None, availabilityInputFolder = None, numSims=None, isProductionRun=False):
        readSequential          = False #local setting, only use (False) in the outside spyder world
        usePickle               = False
        storePickle             = False
        startTime               = time.time()

        if runTypePath == '/Short-Term' and inputsFrom == 'CLOUD':
            location = inputPath + '/' + scenarioName
        else:
            location = os.path.join(inputPath, 'Scenario Settings/' + runTypePath + '/' + scenarioName)
        
        #=======================================================================================================================
        # PriceRegions is a complete recarray of the CountryInputs.csv
        # RegionName is a list of country codes ['NL', 'DE', 'FR',......]
        # StartHeuristic is 1 for all countries, except for the last country which is 2. Its a list looking like [1,1,1,1,1,1....,2]       
        
        self.isProductionRun    = isProductionRun           #isProductionRun is False
        self.PriceRegions, self.RegionName, self.StartHeuristic, self.CountryID = CollectCountryInputs.SetPriceRegionInputs(os.path.join(location, 'CountryInputs.csv'), inputset.nCountries)
                     
        #=======================================================================================================================
        ########## COLLECTING THE FUEL LOAD FACTOR #########        
        # The IF statment means that if Tend is greater than TstartFuelLF, the DailySim values are used or else
        # The load factor is just a zero numpy array
        # If UseFuelLoadFactor is True and Tend > TstartFuelLF
        if inputset.UseFuelLoadFactor and inputset.Tend > inputset.TstartFuelLF:
            colToKeep           = ['Oil_eur', 'Coal_eur', 'Gas', 'Carbon']            
            logger.info("Start - Reading daily simulations from CSV: %s" % inputPathSims)
            nSimFiles           = 500
            self.FuelLoadFactor = CollectResLoadInputs.CollectDailySimsNEW(inputPathSims,\
                                sim_range, inputset.nSimsFuelRelevel, inputset.Tend, inputset.TstartFuelLF, readSequential, colToKeep, True,  nSimFiles)
        #    self.FuelLoadFactor = CollectResLoadInputs.CollectDailySims(os.path.join(fuelInputFolder,'DailySim'),\
        #                        sim_range, inputset.nSimsFuelRelevel, inputset.Tend, inputset.TstartFuelLF, readSequential, colToKeep, True,  nSimFiles)
        #else its just np.zeros(1,1,1)
        else:
            inputset.UseFuelLoadFactor = False
            self.FuelLoadFactor = np.zeros((1, 1, len(sim_range)), dtype=np.int32)
        #=======================================================================================================================

        ########## COLLECTING THE AVAILABILITIES INFORMATION#########
        #Similar to FuelLoadFactor. If Tend > TstartFuelLf, the values in DailySim1.txt is used or else np array with zeros    
        #Read in the availability simulations 
        if inputset.Tend > inputset.TstartFuelLF:     
            colToKeep           = ['Date' ,'Nuclear_DE', 'Coal_DE', 'Lignite_DE', 'Gas_DE', 'Oil_DE', 'Nuclear_FR','Coal_FR', 'Gas_FR', 'Oil_FR','Coal_GB','Gas_GB', 'OCGT_GB' , 'Oil_GB', 'Nuclear_CH', 'Nuclear_BE' , 'Coal_BE', 'Gas_BE', 'Coal_NL', 'Gas_NL', 'Nuclear_NL']
            nSimFiles           = 100
            self.AvailabilityFactor = CollectResLoadInputs.CollectDailySims(os.path.join(availabilityInputFolder,'DailySim'),\
                                sim_range, inputset.nSimsFuelRelevel, inputset.Tend, inputset.TstartFuelLF, readSequential, colToKeep, False, nSimFiles)
        else:
            self.AvailabilityFactor = np.zeros((1, 1, len(sim_range)), dtype=np.int32)     
    
        #=======================================================================================================================
       
        ########### READING THE Weather SIMULATIONS ###########    
        #Assigining the directory
        #if number of simulations are greater than 100 then the input path changes and goes to XXLSimSet folder           
        logger.info("Start - Reading hourly simulations from CSV: %s" % simInputFolder)

        if usePickle: # usePickle is set to FALSE in the current settings
            fileName    = simInputFolder + "/" + scenarioName + ".txt."
            in_s        = open(fileName,'rb')
            self.Country_LF, self.Location_LF, self.Demand_LF = pickle.load(in_s) 
            in_s.close()
        #If Pickle is not used to read the simulations then, CollectResLoadInputs.CollectResidualLoadInputNEW is used.        
        else:
            nSimFiles           = 500
            self.Country_LF, self.Location_LF, self.Demand_LF, self.Country_LF_temp, self.Location_LF_temp, self.Demand_LF_temp = CollectResLoadInputs.CollectResidualLoadInputNEW(os.path.join(simInputFolder,'HourlySim'), \
                        sim_range,inputset.nCountries, inputset.CalculateIntraday, self.RegionName, inputset.Tstart, inputset.Tend, readSequential, inputset.firstSimYr, inputset.lastSimYr,nSimFiles, inputset.TestNewSims)
            
            if storePickle: # storePickle is also set to FALSE in the settings at the beginning
                fileName    = simInputFolder + "/" + scenarioName + ".txt."
                out_s       = open(fileName,'wb')
                pickle.dump((self.Country_LF, self.Location_LF, self.Demand_LF), out_s)    
                out_s.close()        
        
        useIDFE = True
        if inputset.CalculateIntraday and useIDFE and inputset.THist > inputset.Tstart:
            inputPathIDFE = os.path.join(globalPath,'IDForecastErrors.csv')
            self.IDForecastErrors =  CollectResLoadInputs.SetIDFE(inputPathIDFE, self.RegionName,inputset.THist,inputset.Tstart )
        else:
            self.IDForecastErrors  = np.zeros((1,1), dtype=np.int32)
            
        logger.info("Finished reading simulations in: %.2f" % (time.time() - startTime))
            
        #=======================================================================================================================       
        ####### READING DIRECOTRY PATHS #######        
        startTime   =  time.time()
        inputPaths  = MeritOrderInputPaths(inputPath, inputsFrom, scenarioName,runTypePath, useLocalFiles, tmpFolder, inputset.WeatherModel, globalPath) 
        # Weather Run Directory path is updated
        # inputPaths.WeatherRunDirPathFormat = os.path.join(inputPaths.WeatherRunDirPathFormat,inputset.WeatherModel)
        self.inputPaths = inputPaths
   
        ########## NTC MATRIX AND nINTERCONNECTORS ##########      
        # First creating the NTCMatrix and nInterconnectors by reading the data from NTCMatrix.csv
        self.nInterconnectors, \
        self.NTCMatrix = CollectCrossBorderInputs.SetInterconnectionCapacity(inputPaths.NTCMatrixFilePath, inputPaths.filesDelimiter, self.PriceRegions, self.CountryID)

        #Update the NTCMatrix by considering any newly build interconnectors in the future.  
        self.NTCMatrix, \
        self.NewBuildInterconnectors, \
        self.maxInterconnectors = CollectCrossBorderInputs.SetNewInterconnectors(inputPaths.newInterconnectionsFilePath, inputPaths.filesDelimiter, self.PriceRegions, self.CountryID,
                                    self.nInterconnectors, self.NTCMatrix, inputset.TendExcel)

        ########### MARKUP DUMMY ##########        
        if inputset.MarkupDummy:
            self.Markup = CollectCountryInputs.SetMarkup(inputPaths.MarkupFilePath, self.RegionName)
        else:
            self.Markup = np.zeros((1,1), dtype=np.int32)       
            
        ########### EXOGENEOUS FLOWS ##########  
        # Exogeneous flows are the flows to/from a country which would directly impact the prices of the country under study. 
        self.exoFlowsHist, self.ExoImports,self.exoFlowNameHist,self.exoFlowName, self.flowNames = CollectResLoadInputs.SetExoImports(inputPaths.flowsFilePath, inputset.nCountries, self.RegionName, inputset.Tstart)
        if printTimer: print ("Reading model parameters: %.2f" % (time.time() - startTime))
        
        #=======================================================================================================================    
                       
        ########### COLLECTING THE HISTORIC RESIDUAL LOAD ##########
        startTime =  time.time()
        if inputset.THist >= inputset.Tstart:
            dataranges = ['Consumption_', 'Wind_', 'Solar_', 'Hydro_','Temp_', 'ConsumptionID_', 'WindID_', 'SolarID_']
            self.HistoricRL, \
            self.HistoricRLID = CollectResLoadInputs.CreateHistoricRL(inputPaths.HistoricResLoadDataFilePath, inputPaths.filesDelimiter, dataranges,self.RegionName,\
                                            inputset.Tstart, inputset.THist)
        else:
            self.HistoricRL     = np.zeros((1,1,1), dtype=np.int32)
            self.HistoricRLID   = np.zeros((1,1,1), dtype=np.int32)
        if printTimer: print ("Reading historic RL: %.2f" % (time.time() - startTime))

        #=======================================================================================================================

        ########### COLLECTING HYDRO INFORMATION ##########
        startTime =  time.time()
        self.rorProduction, \
        self.hydroReservoir, \
        self.resInputs, \
        self.storageInputs  = CollectResLoadInputs.CollectHydroInputs(inputPaths.dailyHydroShapeFilePath, self.RegionName, inputPaths.reservoirInputFilePath,inputPaths.storageSettingsFilePath)
        if printTimer: print ("Reading Hydro inputs: %.2f" % (time.time() - startTime))

        #=======================================================================================================================
        
        ########### COLLECTING CHP INFORMATION ##########
        startTime     =  time.time()
        Countries     = pd.read_csv(inputPaths.countryFilePath, inputPaths.filesDelimiter)
        self.CHPShape = CollectCountryInputs.SetCHPShape(inputPaths.CHPHourlyFilePath, inputPaths.CHPDailyFilePath, inputPaths.CHPMonthlyFilePath, Countries)
        if printTimer: print ("Reading CHP inputs: %.2f" % (time.time() - startTime))

        #=======================================================================================================================
 
        ########### COLLECTING YEARLING INFORMATION ##########       
        #yearlyInfo.DemandGrowthFactor, etc
        startTime           =  time.time()    
        yearlyInputFileTmp  = inputPaths.yearlyInputs 
        self.yearlyInfo     = CollectResLoadInputs.SetYearlyCountryInfo(yearlyInputFileTmp, inputPaths.filesDelimiter, self.RegionName, inputset.Tstart, inputset.Tend) #use Tend: datetime object                   

        # Get the demand data for the demand centers...
        startTime           =  time.time()
        DataCenterDemandFile    = inputPaths.DataCenterDemand
        DataCenterAIshareFile   = inputPaths.DataCenterAIshare
        DataCenterShapeFile     = inputPaths.DataCenterShape

        self.DataCenterDemand   = CollectResLoadInputs.Demand_Data_Centers(DataCenterDemandFile, DataCenterAIshareFile, DataCenterShapeFile, inputPaths.filesDelimiter, self.RegionName, inputset.Tstart, inputset.Tend, inputset.CalculateIntraday) #use Tend: datetime object

        if printTimer: print ("Reading yearly inputs: %.2f" % (time.time() - startTime))

        #=======================================================================================================================

        ########### COLLECTING ALL THE INFORMATION FROM PLANTLIST.CSV ############     
        #Collecting the plant list and all other realted information of the plants 
        startTime =  time.time()
        self.UOutputmax, \
        self.PlantList, \
        self.StackUIndex, \
        self.resPlants, \
        self.Uprmax, \
        self.Umax = CollectPlantInputs.CreatePlantlist(inputPaths.PlantListFilePath, Countries, inputset.TstartExcel, \
                            inputset.StepSize * 24, inputset.nCountries, self.PriceRegions, inputPaths.AggregationSettingsFilePath)
        if printTimer: print ("Reading PlantList: %.2f" % (time.time() - startTime))

        #=======================================================================================================================
        
        ########### COLLECTING FUEL PRICES ############
        #Fuel prices such as Brent, Coal, Gas EUA, Biomass, etc.            
        startTime =  time.time()
        self.Fuels, \
        self.FuelAddOn, self.UKA, self.CSP, self.ES_GCAP      = CollectCountryInputs.SetFuelPrices(inputPaths.FuelPricesFilePath, inputPaths.FuelAddOnFilePath, inputPaths.ESGasPricePath)
                  
        # Adding the price difference of the short-term price update and the initial curve to the future curve
        if inputset.RunType == "Short-Term":
            self.Fuels, \
            FuelUpdate  = CollectCountryInputs.UpdateSTPrices(inputPaths.STFuelsFilePath, self.Fuels)
        if printTimer: print ("Reading Fuels: %.2f" % (time.time() - startTime))   
    
        #=======================================================================================================================
        
        ########### OUTAGELIST / REMIT ############
        #Reading the latest remit messages and creating a outagelist       
        startTime        = time.time()
        inputFile        = np.array(pd.read_csv(inputPaths.OutageListFilePath, delimiter = ';', decimal=','), dtype=float , ndmin =2)
        #The time/date at which the latest remit messages were created. 
        RemitUpdate      = str(int(inputFile[0,4]))
        self.OutageList  = CollectPlantInputs.SetOutageList(inputFile,np.array(self.PlantList.ID), np.array(self.PlantList.CMax))
        if printTimer: print ("Reading Remit: %.2f" % (time.time() - startTime))   

        #=======================================================================================================================
        
        ############ NTC VALUES ############
        #Collecting the Net Transfer Capacity between the countries        
        startTime           =  time.time()
        self.NTCFactor      = CollectCrossBorderInputs.SetNTCFactors(self.NTCMatrix, inputPaths.NTCFactorFilePath, inputPaths.NTCForecastFilePath,  self.PriceRegions, self.maxInterconnectors, self.RegionName, inputset.Tstart, inputset.Tend,inputset.THist)
        
        ############ FLOWBASED - NOT YET IMPLEMENTED IN THE MODEL ############
        self.FBImports = np.zeros((((inputset.FBToDate - inputset.FBStartDate).days+1) * 24,  5))
        if inputset.UseFlowBased:
            self.FBDateIndex, self.FBMatrixInput = CollectCrossBorderInputs.CollectFBMatrixInput(inputPaths.LastPTDFFilePath)
            self.FBPrices = np.zeros((((inputset.FBToDate - inputset.FBStartDate).days + 1) * 24, inputset.nPriceRegions * maxSim))
        else:
            self.FBDateIndex        = np.zeros((1,1))
            self.FBMatrixInput      = np.zeros((1,1))
            self.FBPrices           = np.zeros((1,1))
        
        if printTimer: print ("Reading NTC and FB: %.2f" % (time.time() - startTime))  
        
        #=======================================================================================================================
        
        ############ COLLECTING THE WEATHER RUNS ############
        startTime =  time.time()
        if inputset.UseWeatherRuns:
            self.WeatherRuns, \
            self.ClusterID, \
            WeatherRun, nSimsWeatherRuns  = CollectResLoadInputs.CollectWeatherRuns(inputPaths.WeatherRunDirPathFormat, maxSim, self.RegionName)
        else:
            self.WeatherRuns    = np.zeros((1, 1, 1, 1), dtype=np.int32)
            self.ClusterID      = np.zeros((1, 1), dtype=np.int32)
            WeatherRun          = '00 On jjjjmmdd'
            nSimsWeatherRuns    =0
        if printTimer: print ("Weather Runs: %.2f" % (time.time() - startTime))   

        fnAuction   =  os.path.join(globalPath,'Simulations/Auction Inputs/AuctionInputsSim1.csv')
        self.auctionVolumes = CollectResLoadInputs.CollectAuctionVolumes(fnAuction,inputset.Tstart, inputset.Tend)
        
        #=======================================================================================================================     
        
        ############ RELEVELING FACTORS ############    
        #Collecting the releveling factors for the Historic Residual load, RLID and WeatherRuns             
        startTime =  time.time()
        self.HistoricRL, \
        self.HistoricRLID, \
        self.WeatherRuns        = CollectResLoadInputs.RelevelReutersDemand(inputPaths.MonthDemCorFilePath, inputPaths.WeeklyDemCorFilePath, inputPaths.HourlyDemCorFilePath, 
                                                                            self.RegionName, self.HistoricRL, self.HistoricRLID, self.WeatherRuns, inputset.UseWeatherRuns, 
                                                                            inputset.THistExcel, inputset.TstartExcel, nSimsWeatherRuns)
            
        ############ ELECTRIC VEHICLE AND HEAT PUMPS INFORMATION ############
        #Collecting info regaring Electric vehicles and heat pumps
        self.ElectrificationProfiles = CollectResLoadInputs.setProfiles(inputPaths.EVandHeatProfileFilePath)
          
        ############ NEW BUILD METHOD ############        
        if inputset.NewBuildMethod > 0:
            self.NewBuildSpecs       = np.array(pd.read_csv(inputPaths.NewBuildSpecs, delimiter = ';', decimal=',',index_col=0),float ,ndmin =2)
            if Fullsimrun: 
                self.ManualNewBuild = ManualNewBuild
            else:           
                self.ManualNewBuild      = CollectPlantInputs.CreateManualNewBuild(inputPaths.NewBuildManual,self.PriceRegions, inputset.nCountries, inputset.NewBuildMethod )
        else:
            # Width of NewBuildSpecs is manualy set as 12 for the creation of NewBuildSpecs
            self.NewBuildSpecs  = np.zeros((12,12), dtype=float)
            self.ManualNewBuild = np.zeros((1,1), dtype=np.int32)
             
        ############ AVAILABILITY FACTORS ############              
        dataranges          = ['Date','Nuclear_', 'Coal_', 'Lignite_', 'Gas_', 'Oil_', 'Biomass_']
        if inputset.UseNewAvailability:
            self.Availability   = CollectCountryInputs.setNewAvailability(
                countries=self.RegionName,
                nSims=len(sim_range),
                Tstart=inputset.TstartExcel,
                Tend=inputset.TendExcel,
                UseOfHistoricAvailabillity=inputset.UseOfHistoricAvailability,
                AvailabilityPercentagePath=inputPaths.AvailabilityPercentages,
                DefaultAvailabilityPath=inputPaths.DefaultAvailability,
            )
        else:
            self.Availability   = CollectCountryInputs.SetAvailability(self.RegionName, dataranges,len(sim_range),self.AvailabilityFactor, inputset.TstartExcel, inputset.TendExcel, inputset.UseOfHistoricAvailability, self.PlantList, inputPaths.AvailabilityFilePathNEW, inputPaths.DefaultAvailability, inputPaths.RelevelFactorFuels, self.PriceRegions)
        
        ############ NUCLEAR PRICING ############    
        #Getting nuclearpricing info. Simple function to collect data. Just reading csv and making a numpy array.       
        self.NuclearPricing = CollectPlantInputs.inputNuclearPricing(inputPaths.NuclearPricingFilePath,self.RegionName, inputset.nCountries)
        if printTimer: print ("Reading other: %.2f" % (time.time() - startTime))

        #=======================================================================================================================
        
        ############ OUTPUT FILENAME ############
        # Just the output file name based on the run type i.e. short-term or long-term
        RunDateTime         = rundateTimeS #.strftime('%Y%m%d%H%M')
        RunType             = inputset.RunType
        Tstart_str          = inputset.Tstart.strftime('%Y%m%d')
        Tend_str            = inputset.Tend.strftime('%Y%m%d')
        
        if RunType == "Short-Term":
            self.outputFileName = "%s_%s_%s_%s_%s_%s_%s_%s" % (RunType, RunDateTime, scenarioName, WeatherRun, RemitUpdate, FuelUpdate, Tstart_str, Tend_str)
        else:
            self.outputFileName = "%s_%s_%s_%s_%s" %  (RunType, RunDateTime, scenarioName, Tstart_str, Tend_str)