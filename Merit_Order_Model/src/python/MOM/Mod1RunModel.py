import numpy as np
import pandas as pd
import datetime
import time
import os
import copy
#import logging
from multiprocessing import Pool
import multiprocessing as mp
from MOM import MeritOrderSettings
from MOM import Mod3ResidualLoad
from MOM import Mod4CreateStack
from MOM import Mod5Optimizer
from MOM import Mod6NewBuildPP
from MOM import Mod8DBExport
from MOM import Mod9Hydro
from MOM import log
from MOM.DateTimeHelper import excelEpoch

#logger = logging.getLogger(__name__)

class Logger:
    def info(self,x):
        print(x)

logger = Logger()
doAdditionalLogging = None

def runModel(args, ContinueNewBuild_FullSim, ManualNewBuild, inputsFrom):
    logger.info("Reading settings:")
    logger.info(args)  
    setOfTimers = {"load_inputs": 0, "create_stack": 0,"create_RL": 0, "run_model": 0,"collect_result": 0,"write_results": 0, "sum_timer": 0}

#=======================================================================================================================
    
    #READ in general settings and determine the simulation range
    scenarioName    = args.scenarioname.upper()

    #this is the set of inputs obtained from the args in the LTMO_Test file
    inputset        = MeritOrderSettings.Settings(args.input_dir, inputsFrom, ContinueNewBuild_FullSim, args.runtype, scenarioName, args.num_simulations, args.endtime, args.output_dir, args.num_threads)

    if ContinueNewBuild_FullSim:
        inputset.nSims = inputset.nFullSimsNewBuild
        Fullsimrun     = True
    else:
        Fullsimrun     = False    
    
    if os.cpu_count() > 14:
        maxBatchSize    = min(args.num_threads, os.cpu_count()-14) # Adjust the batch size to aligne with the # of CPU being used in cloud
    else:
        maxBatchSize    = min(args.num_threads, os.cpu_count()) #To the run the below loop in batches (in this case, it means in batches of 10)    
    if inputset.RunType == "Short-Term": maxBatchSize = 60
    print(f'MaxBatchSize: {maxBatchSize} - {args.num_threads} vs {os.cpu_count()}')

    firstSim        = inputset.FirstSim #Here the value of firstSim is 1

    # SETTING THE FUEL SIMS (FACTORS) PATH before the model starts running...    
    #fileDir        = r'I:\BU Portfolio Analytics\Market Analysis\Power\Models & Tools\Merit Order\Fuel Sims'
    fileDir         = args.fuelInputFolder
    current_date    = datetime.date.today()
    inputPathSims   = ""
    while inputPathSims == "":
        current_date   -= datetime.timedelta(1)
        if inputset.RunType == 'Short-Term': 
            simDir          = os.path.join(fileDir,'FuelSims_' + current_date.strftime('%Y%m%d') + '_Daily.csv')
        else:simDir          = os.path.join(fileDir,'FuelSims_' + current_date.strftime('%Y%m%d') + '_' + inputset.RunType + '.csv')             
        # if os.path.exists(simDir) or current_date < date.today() - datetime.timedelta(10):
        if os.path.exists(simDir) or current_date < datetime.date.today() - datetime.timedelta(60):
            inputPathSims = simDir
        else:
            print("WARNING - Can't find fuel simulation file: %s" % simDir)    
    #if inputset.RunType == "Strategic": inputPathSims = fuelInputFolder

#=======================================================================================================================
    while firstSim < inputset.nSims+1: #The loops runs according to the nSims value in the nonArrayInputs.csv i.e from inputset
        startTime       = time.time()
        sim_range       = range(firstSim, min(inputset.nSims+1,firstSim + maxBatchSize))
        maxSim          = len(sim_range) # Maximum no. of simulation is the length of the range determined above.  
       
        #=======================================================================================================================     
        # Settings grabs the information regarding the FUELS, AVAILABILITIES AND SIMS inside the modelInputs/Simulations folder.  
        settings        = MeritOrderSettings.MeritOrderSettings(args.rundatetime, inputsFrom, Fullsimrun, ManualNewBuild, inputset,sim_range,maxSim, args.input_dir, args.globalInput_dir, scenarioName,args.runtype,args.tmpFolder, args.useLocalFiles, args.simInputFolder, simDir, args.availabilityInputFolder, args.num_simulations, args.productionRun)
        #=======================================================================================================================        
        #The below IF statement is to create the headers
        #(This is executed only during the first step, that is why the IF statement firstSim == input.FirstSim)
        #FirstSim is updated at the end of the loop. 
        if firstSim == inputset.FirstSim:
            Yearly_sCSV     = Mod8DBExport.headersYearly(settings.RegionName, True)
            Monthly_sCSV    = Mod8DBExport.headersMonthly(settings.PlantList,settings.PriceRegions, settings.maxInterconnectors,settings.RegionName, settings.NTCMatrix,inputset.nFuels, inputset.nRenewables, inputset.CalculateIntraday, settings.flowNames)
            outputFileName  = settings.outputFileName
        #=======================================================================================================================      
        
        #Time taken for getting the settings and creating the headers for the monthly and yearly CSVs 
        setOfTimers["load_inputs"] += time.time() - startTime

        #All the information obtained so far is given as input to the StartModelScenarioLoop function.                                                             
        setOfTimers,Yearly_sCSV,Monthly_sCSV, ManualNewBuild, ContinueNewBuild_FullSim = StartModelScenarioLoop(Fullsimrun,ContinueNewBuild_FullSim, setOfTimers,Yearly_sCSV, Monthly_sCSV, settings.auctionVolumes, settings.IDForecastErrors , settings.resPlants,settings.Country_LF,settings.Location_LF,settings.Demand_LF, settings.Country_LF_temp, settings.Location_LF_temp, settings.Demand_LF_temp, inputset.RunDateTime,\
                settings.yearlyInfo, settings.DataCenterDemand, scenarioName,sim_range, firstSim, inputset.NewBuildMethod, inputset.Tstart, inputset.Tend, inputset.relevelDate, settings.NewBuildInterconnectors, \
                inputset.HydroDummy, inputset.UseFlowBased, inputset.StepSize, inputset.FBStartDate, inputset.FBToDate, inputset.ScenarioName, inputset.nMonthlyExport, inputset.nFuels, \
                inputset.nRenewables, inputset.nCountries,settings.ElectrificationProfiles, \
                settings.rorProduction, settings.CHPShape, settings.ExoImports,settings.exoFlowNameHist,settings.exoFlowName, settings.flowNames, inputset.THist, settings.HistoricRL,\
                inputset.UseWeatherRuns, settings.PriceRegions, settings.HistoricRLID, settings.exoFlowsHist, inputset.CalculateIntraday, inputset.ASModule, settings.OutageList, settings.PlantList, \
                settings.Fuels, settings.FuelAddOn,settings.UKA, settings.CSP, settings.ES_GCAP, inputset.UseFuelLoadFactor, inputset.TstartFuelLF, settings.FuelLoadFactor, settings.Availability, settings.Umax, \
                inputset.nPriceRegions, settings.StackUIndex, settings.Uprmax, \
                settings.Markup, inputset.MarkupDummy, settings.nInterconnectors, settings.NTCFactor, settings.FBDateIndex, settings.FBMatrixInput, settings.FBImports, settings.FBPrices, settings.maxInterconnectors, \
                settings.NTCMatrix, inputset.IDRampShare, settings.StartHeuristic, inputset.IDPremium,
                inputset.nStartStopIterations, maxSim, inputset.ExportPlantGeneration, inputset.StartStop, \
                settings.RegionName, settings.resInputs, settings.storageInputs,settings.rorProduction, settings.hydroReservoir, settings.WeatherRuns, settings.ClusterID, \
                inputset.RunType, inputset.DBExportPath,inputset.Max_Threads, settings.inputPaths, \
                settings.NewBuildSpecs, settings.ManualNewBuild, settings.NuclearPricing, settings.UOutputmax, inputset.ExpRenAtLoc, inputset.firstSimYr, inputset.lastSimYr, inputset.CurtailmentPrice, outputFileName, report_summariesPath = args.summariespath,logLevel = args.loggerName, logFile = args.loggerFile, \
                isProductionRun = settings.isProductionRun, startCostAllocation=inputset.startCostAllocation, ExportfileType=args.ExportfileType)
        
        firstSim    += maxSim #the value of first sim is now updated. 
             
    startTime   = time.time()
    print('Collect Files')

    # setting file types to be exported
    fileType = {'i': args.ExportfileType, 'o': args.ExportfileType}

    report_summariesPath = args.summariespath 
 #   if report_summariesPath == None: report_summariesPath = "//svpzemnasp0001.pzem.local.int/app_data/BU Portfolio Analytics/Market Analysis/Power/Models & Tools/Merit Order/Summary Outputs/"
       
    # if inputset.RunType == "Daily":
    #     if inputset.ScenarioName == "Base Case": fullExport = True
    #     else: fullExport = False
    #     Mod8DBExport.collectFiles(outputFileName, inputset.Tstart, inputset.Tend, range(inputset.FirstSim, inputset.nSims + 1), settings.inputPaths.TmpFolder, inputset.relevelDate, report_summariesPath, args.dbuploadpath, \
    #                               args.mlreportfilespath, args.hourlyerrorspath, doStandardReports=fullExport, doDBReports=False)
    args.hourlyerrorspath = os.path.join(settings.inputPaths.globalPath, 'HourlyErrors.csv')
    if inputset.RunType == "Daily" and args.useLocalFiles != "CLOUD":
        if inputset.ScenarioName == "Base Case": 
            fullExport = True
            Mod8DBExport.collectFiles(outputFileName, inputset.Tstart, inputset.Tend, range(inputset.FirstSim, inputset.nSims + 1), settings.inputPaths.TmpFolder, 
                                  inputset.relevelDate, report_summariesPath, args.dbuploadpath, \
                                  args.mlreportfilespath, args.hourlyerrorspath, doStandardReports=fullExport, 
                                  doDBReports=settings.isProductionRun, isProductionRun=settings.isProductionRun)
                                  
        elif inputset.ScenarioName == "Coal +1" and sim_range[-1] == 500: #REMIT
            fullExport = True
            Mod8DBExport.collectFiles(outputFileName, inputset.Tstart, inputset.Tend, range(inputset.FirstSim, inputset.nSims + 1), settings.inputPaths.TmpFolder, 
                                      inputset.relevelDate, report_summariesPath, args.dbuploadpath, \
                                      args.mlreportfilespath, args.hourlyerrorspath, doStandardReports=fullExport, 
                                      doDBReports=False, doRename=['COAL +1','REMIT'])
        else: 
            fullExport = False
            Mod8DBExport.collectFiles(outputFileName, inputset.Tstart, inputset.Tend, range(inputset.FirstSim, inputset.nSims + 1), settings.inputPaths.TmpFolder, 
                                      inputset.relevelDate, report_summariesPath, args.dbuploadpath, \
                                      args.mlreportfilespath, args.hourlyerrorspath, doStandardReports=fullExport,
                                      doDBReports=True) #(args.dbuploadpath is not None)
                         
    if inputset.RunType != "Short-Term":
        if Fullsimrun:
            exportFileName1 = "FullSim%s_YearlyOutput.csv" % (outputFileName[:len(outputFileName) - 18])
            exportFileName2 = "FullSim%s_MonthlyOutput.csv" % (outputFileName[:len(outputFileName) - 18])
        else:
            exportFileName1 = "%s_YearlyOutput.csv" % (outputFileName[:len(outputFileName) - 18])
            exportFileName2 = "%s_MonthlyOutput.csv" % (outputFileName[:len(outputFileName) - 18])
        Mod8DBExport.ExportFiles(exportFileName1,Yearly_sCSV, report_summariesPath,settings.inputPaths.TmpFolder, fileType=args.ExportfileType, sep=';')
        Mod8DBExport.ExportFiles(exportFileName2,Monthly_sCSV, report_summariesPath,settings.inputPaths.TmpFolder, fileType=args.ExportfileType, sep=';')
    
    setOfTimers["write_results"] += time.time() - startTime
      
    timerLabels = ["load_inputs", "create_stack", "create_RL", "run_model","collect_result", "write_results", "sum_timer"]
    for label in timerLabels: 
#        print("%s time: " % (label) +"\t"+  "%.2f" % (setOfTimers[label]))
        logger.info("%s time: " % (label) +"\t"+  "%.2f" % (setOfTimers[label]))
        setOfTimers["sum_timer"] += setOfTimers[label]
            
    logger.info("Finished all simulations for scenario '%s'" % scenarioName)

    return ManualNewBuild, ContinueNewBuild_FullSim, inputset.nSims, inputset.nFullSimsNewBuild

#==========================================================================================================================================================================
  
def StartModelScenarioLoop(Fullsimrun, ContinueNewBuild_FullSim, setOfTimers,Yearly_sCSV, Monthly_sCSV,auctionVolumes, IDForecastErrors,resPlants, Country_LF,Location_LF,Demand_LF, Country_LF_temp, Location_LF_temp, Demand_LF_temp, RunDateTime,  yearlyInfo, DataCenterDemand, scenarioName, sim_range, FirstSim, NewBuildMethod, Tstart, Tend, relevelDate, NewBuildInterconnectors, \
        HydroDummy, UseFlowBased, StepSize, FBStartDate, FBToDate, ScenarioName, nMonthlyExport, nFuels, nRenewables, nCountries, ElectrificationProfiles, \
        RORProduction, CHPShape, ExoImports, exoFlowNameHist,exoFlowName, flowNames, THist, HistoricRL, UseWeatherRuns, \
        PriceRegions, HistoricRLID,exoFlowsHist,CalculateIntraday,ASModule, \
        OutageList, PlantList, Fuels, FuelAddOn,UKA, CSP,ES_GCAP, UseFuelLoadFactor, TstartFuelLF, FuelLoadFactor, \
        AvailabilitySims, Umax, nPriceRegions, StackUIndex, Uprmax, \
        Markup, MarkupDummy, nInterconnectors, NTCFactor,FBDateIndex, FBMatrixInput, FBImports, FBPrices, maxInterconnectors, NTCMatrix, \
        IDRampShare, StartHeuristic, IDPremium, nStartStopIterations, Simulations, ExportPlantGeneration, \
        StartStop, RegionName, resInputs, storageInputs, rorProduction, hydroReservoir, WeatherRuns, ClusterID, RunType, DBExportPath, \
        max_threads, inputPaths, NewBuildSpecs, ManualNewBuild, NuclearPricing, UOutputmax, ExpRenAtLoc,firstSimYr, lastSimYr, CurtailmentPrice, outputFileName,report_summariesPath, logLevel, logFile, \
        isProductionRun, startCostAllocation: int, ExportfileType='csv', ):

    startTime           = time.time()
    FBStartDate         = (FBStartDate - excelEpoch).days   #FBStartDate is the equivalent of the VBA T variable
    FBToDate            = (FBToDate - excelEpoch).days   #FBToDate is the equivalent of the VBA T variable
    TstartFuelLF        = (TstartFuelLF - excelEpoch).days
    TstartOriginal      = Tstart
    TendOriginal        = Tend
    
    # new build settings
    ForwardLookingPeriod    = 0
    finalRun                = True
    #If NewBuildMethod is used, the Net Present Value(NPV) matrix is defined.
    if NewBuildMethod > 0:
        NPVResults          = np.zeros((ManualNewBuild.shape[0], ManualNewBuild.shape[1]))
        if NewBuildMethod > 1: finalRun = False
               
    #======================================================================================================================
    #The headers for the hourly and daily CSVs is created in this step.  
    if RunType ==  "Short-Term":
        Hourly_sCSV, Daily_sCSV = Mod8DBExport.CreateExportForDB(RegionName, UseFlowBased, PriceRegions, maxInterconnectors, NTCMatrix, CalculateIntraday, ExpRenAtLoc, RunType, ExportPlantGeneration, PlantList, flowNames)
    
    #====================================================================================================================== 

    inputs = [] #list created to append the results obtained.
    setOfTimers["load_inputs"] += time.time() - startTime #amount of time taken so far in this function.
    
    #The following loop runs for each day b/w the start and stop date given in the inputset.
    while Tstart < TendOriginal: #because Tstart is updated at each step. 
        startTime           = time.time()
        for ActiveSim in sim_range:
            
            S = ActiveSim - FirstSim
            
            #==============================================================================================================
            #if this is not the finalRun and also the start date + 1 year is lesser than TendOriginal, 
            #then Tend is further increased by one year.

            if finalRun == False and datetime.datetime(Tstart.year + ForwardLookingPeriod, 12, 31) <= TendOriginal:
                Tend = datetime.datetime(Tstart.year + ForwardLookingPeriod, 12, 31) 
            else:
                Tend = TendOriginal

            #==============================================================================================================            
            
            #Creating a numpy array to account for newbuildspecs np.zeros(ncountries, len of first row of newbuildspeacs array, 100)
            CumSpreadRevenues       = np.zeros((nCountries, len(NewBuildSpecs[1]), 100), dtype=float)            
            
            #LOSS OF LOAD EXPECTATION (An array for each year and each country.)
            LOLE                    = np.zeros((Tend.year - TstartOriginal.year +1 , nCountries), dtype=float)
            
            # Slice input arrays such that each thread only receives relevant information.
            FuelLoadFactorS         = FuelLoadFactor[:, :, S]
            Availability            = AvailabilitySims[:,:,:,S]
            sTemp                   = S
            while WeatherRuns.shape[3] <= sTemp: # Eg: shape = (0,13,3,1) therefore, .shape[3] = 1
                sTemp = sTemp - WeatherRuns.shape[3] #reducing the sTemp value until it gets lower than WeatherRuns.shape[3]
            WeatherRunsS            = WeatherRuns[:, :, :, sTemp] #Slicing the relevant weatherrun info using sTemp
            ClusterIDS              = ClusterID[:,sTemp]
            nYears                  = Tend.year - TstartOriginal.year + 1 #Total no. of years from TstartOriginal to current Tend (Usually a year + 1)
            
            #The following array's size depends on the CalculateIntraday boolean. 
            Country_LFS             = np.zeros((4 + 3 * CalculateIntraday, 8784, nCountries, nYears), dtype = np.int32)
            Location_LFS            = np.zeros((2 + 2 * CalculateIntraday, 8784, 30, nYears), dtype = np.int32)
            Demand_LFS              = np.zeros((53,7,24, nCountries + nCountries * CalculateIntraday, nYears), dtype = np.int32)

            # Temporary variables...
            #The following array's size depends on the CalculateIntraday boolean. 
            Country_LFS_temp        = np.zeros((4 + 3 * CalculateIntraday, 8784, nCountries, nYears), dtype = np.int32)
            Location_LFS_temp       = np.zeros((2 + 2 * CalculateIntraday, 8784, 30, nYears), dtype = np.int32)
            Demand_LFS_temp         = np.zeros((53,7,24, nCountries + nCountries * CalculateIntraday, nYears), dtype = np.int32)

            #The below for loop runs for each year between the Tstart and Tend     
            nSimfiles = 500
            for simYear in range(nYears) : #considers 0 and 1 i.e. start and then end.   
                yrID                    = min(max(TstartOriginal.year + simYear,firstSimYr),lastSimYr)-min(max(TstartOriginal.year,firstSimYr),lastSimYr)
                simId                   = max(TstartOriginal.year + simYear - lastSimYr,0)+S
                if simId > nSimfiles-1: simId -= nSimfiles
                
                #Adding the actual data for all relevant years into the array created above.
                Country_LFS[:,:,:,simYear]      = Country_LF [:,:,:,yrID, simId]  
                Location_LFS[:,:,:,simYear]     = Location_LF [:,:,:,yrID, simId]  
                Demand_LFS[:,:,:,:,simYear]     = Demand_LF[:, :, :, :, yrID, simId]

                #Temporary arrays just export the replaced values...
                Country_LFS_temp[:,:,:,simYear]      = Country_LF_temp [:,:,:,yrID, simId]  
                Location_LFS_temp[:,:,:,simYear]     = Location_LF_temp [:,:,:,yrID, simId]  
                Demand_LFS_temp[:,:,:,:,simYear]     = Demand_LF_temp[:, :, :, :, yrID, simId]
   
            #Appending the above calculated values to the input list.     
            inputs.append(copy.deepcopy( (
                yearlyInfo, DataCenterDemand, Country_LFS, Location_LFS, Demand_LFS, Country_LFS_temp, Location_LFS_temp, Demand_LFS_temp,auctionVolumes,IDForecastErrors, resPlants, RunDateTime,Simulations, ActiveSim, scenarioName, finalRun, NewBuildMethod, Tstart,TstartOriginal, Tend, NewBuildInterconnectors, \
                HydroDummy, UseFlowBased, StepSize, FBStartDate, FBToDate, nMonthlyExport, nFuels, nRenewables, \
                nCountries, ElectrificationProfiles, RORProduction, CHPShape, ExoImports,exoFlowNameHist,exoFlowName, flowNames, THist, HistoricRL, UseWeatherRuns, \
                PriceRegions, HistoricRLID, exoFlowsHist, CalculateIntraday, ASModule,  OutageList, PlantList, Fuels, FuelAddOn, \
                UseFuelLoadFactor, TstartFuelLF, FuelLoadFactorS, Availability, Umax, \
                nPriceRegions, StackUIndex, Uprmax, Markup, MarkupDummy, nInterconnectors, NTCFactor, \
                FBDateIndex, FBMatrixInput, FBImports, FBPrices, maxInterconnectors, NTCMatrix, IDRampShare, StartHeuristic, \
                IDPremium, nStartStopIterations, ExportPlantGeneration, \
                StartStop, RegionName, resInputs, storageInputs, rorProduction, \
                hydroReservoir, WeatherRunsS,ClusterIDS, RunType, DBExportPath, \
                inputPaths, NewBuildSpecs, ManualNewBuild, NuclearPricing, UOutputmax, ExpRenAtLoc, CurtailmentPrice, outputFileName, logLevel, logFile, UKA, CSP, ES_GCAP, Fullsimrun, \
                startCostAllocation, ExportfileType
                ) ) )
        
        setOfTimers["load_inputs"] += time.time() - startTime

        if max(sim_range) == 1:
            print('Changing sim to sequential 1')
            max_threads = 0
        else:
            max_threads = min(max_threads, max(sim_range))
            
        if max_threads > 0:
            if os.cpu_count() > 14:
                processes = min(max_threads, os.cpu_count()-14) # In cloud we use 50 CPU instead of 64 CPUs
            else:
                processes = min(max_threads, os.cpu_count())
            print("Starting %d simulation(s) in %d thread(s)", len(sim_range), processes) # remove after logger is fixed
            logger.info("Starting %d simulation(s) in %d thread(s)" % (len(sim_range), processes))
            with mp.get_context('spawn').Pool(processes=processes) as pool:
                lisftOfOutputs = pool.starmap(StartModelSimulationLoopBody, inputs)
            if RunType != "Short-Term": 
                for i in lisftOfOutputs:
                    CumSpreadRevenues       += i[0] / Simulations
                    LOLE                    += i[1] / Simulations
                    Yearly_sCSV             += i[2]
                    Monthly_sCSV            += i[3]
            else:
                for i in lisftOfOutputs:
                    Hourly_sCSV             += i[0]
                    Daily_sCSV              += i[1]
        else:
            print("Starting %d simulation(s) in serial mode", len(sim_range)) # remove after logger is fixed
            logger.info("Starting %d simulation(s) in serial mode" % len(sim_range))
            for ActiveSim in sim_range: # - FirstSim + 1  #ActiveSim is NOT offset corrected
                S                               = ActiveSim - FirstSim
                if RunType != "Short-Term":                 
                    CumSpreadRevenuesTemp, LOLETemp, Yearly_sCSVTemp, Monthly_sCSVTemp, timerSet = StartModelSimulationLoopBody(*inputs[S])
                    CumSpreadRevenues               += CumSpreadRevenuesTemp / Simulations #Simulations is the sim_range value
                    LOLE                            += LOLETemp / Simulations
                    Yearly_sCSV                     += Yearly_sCSVTemp
                    Monthly_sCSV                    += Monthly_sCSVTemp
                    for label in setOfTimers: setOfTimers[label] += timerSet[label]
                else:
                    Hourly_sCSVTemp, Daily_sCSVTemp, setOfTimers = StartModelSimulationLoopBody(*inputs[S])
                    Hourly_sCSV                    += Hourly_sCSVTemp
                    Daily_sCSV                     += Daily_sCSVTemp
                
        #NewBuildMethod
        if NewBuildMethod > 0:
            inflation       = yearlyInfo[14]
            inflation       = inflation[Tstart.year -TstartOriginal.year,:]
            ManualNewBuild, NPVResults, Tstart = Mod6NewBuildPP.NewBuild(NPVResults,NewBuildSpecs, ManualNewBuild, nCountries,Tstart.year, Tend.year, NewBuildMethod, CumSpreadRevenues, PriceRegions, LOLE, finalRun, inflation)                
            if Fullsimrun: 
                exportFileName      = "FullSim%s_NewBuildExport.csv" % (outputFileName[:len(outputFileName) -18])
            else:
                exportFileName      = "%s_NewBuildExport.csv" % (outputFileName[:len(outputFileName) -18])           
            Mod8DBExport.ExportNewBuild(ManualNewBuild,NPVResults,report_summariesPath, inputPaths, nCountries,RegionName, TstartOriginal.year, exportFileName)
            
            if finalRun == False:
                if Tstart >= TendOriginal:
                    finalRun    = True
                    Tstart      = TstartOriginal
            else:
                break
        else:
            break
        
        del inputs[:]
        
    if NewBuildMethod > 0:
        if Fullsimrun:
            exportFileName      = "FullSim%s_NewBuildExport.csv" % (outputFileName[:len(outputFileName) -18])
        else:
            exportFileName      = "%s_NewBuildExport.csv" % (outputFileName[:len(outputFileName) -18])
                    
        Mod8DBExport.ExportNewBuild(ManualNewBuild,NPVResults,report_summariesPath, inputPaths, nCountries,RegionName, TstartOriginal.year, exportFileName)
    
    if NewBuildMethod > 1:
        ContinueNewBuild_FullSim = True
    else: ContinueNewBuild_FullSim = False
    
    #if the runtype is short term, the hourly and daily csvs are exported. 
    if RunType == "Short-Term":    
        Mod8DBExport.SaveExportForDB(Fullsimrun, outputFileName, Hourly_sCSV, Daily_sCSV, 1, RunType, ScenarioName, DBExportPath, inputPaths)
    
    return setOfTimers,Yearly_sCSV,Monthly_sCSV, ManualNewBuild, ContinueNewBuild_FullSim

#==========================================================================================================================================================================
                         
def StartModelSimulationLoopBody(yearlyInfo, DataCenterDemand, Country_LFS, Location_LFS, Demand_LFS, Country_LFS_temp, Location_LFS_temp, Demand_LFS_temp,auctionVolumes,IDForecastErrors,resPlants, RunDateTime, Simulations, ActiveSim, scenarioName, ExportToDB, NewBuildMethod, Tstart,TstartOriginal, Tend, \
        NewBuildInterconnectors, HydroDummy, UseFlowBased, StepSize, FBStartDate, FBToDate, nMonthlyExport, nFuels, \
        nRenewables, nCountries, ElectrificationProfiles, RORProduction, CHPShape, ExoImports,exoFlowNameHist,exoFlowName, flowNames, THist, HistoricRL, UseWeatherRuns, \
        PriceRegions, HistoricRLID, exoFlowsHist, CalculateIntraday, ASModule, OutageList, PlantList, Fuels, FuelAddOn, UseFuelLoadFactor, \
        TstartFuelLF, FuelLoadFactor, Availability, Umax, nPriceRegions, \
        StackUIndex, Uprmax, Markup, MarkupDummy, nInterconnectors, NTCFactor,\
        FBDateIndex, FBMatrixInput, FBImports, FBPrices ,maxInterconnectors, NTCMatrix, IDRampShare, StartHeuristic, IDPremium, \
        nStartStopIterations, ExportPlantGeneration, StartStop, RegionName, \
        resInputs, storageInputs, rorProduction, hydroReservoir,WeatherRuns,ClusterID, RunType, \
        DBExportPath, inputPaths, NewBuildSpecs, ManualNewBuild, NuclearPricing, UOutputmax, ExpRenAtLoc, CurtailmentPrice, outputFileName, logLevel, logFile, UKA, CSP, ES_GCAP, Fullsimrun, \
        startCostAllocation: int, ExportfileType='csv'):
    
    #====================================================================================================================
    #Copying the relevant data from the yearlyInfo Tuple.    
    demandGrowthFactor, onshoreWindCapacity, offshoreWindCapacity, solarCapacity, storageCapacity, CHPProduction,\
    carbonFloor, coalTax, WindLocationCapacityOn,WindLocationCapacityOff, SolarLocationCapacity, heatPumps, EVDemand, \
    Electrification, Inflation, AuctionSpecs, negativeOnshoreShare, negativeOffshoreShare, negativeSolarShare = yearlyInfo
 
    #====================================================================================================================
    #Re-configure logging so that it will still work with multiprocessing threads
    #log.configureLogger(logLevel, logFile)
    logger.info("Starting thread for scenario '%s', simulation %d as PID %d" % (scenarioName, ActiveSim, os.getpid()))
    timerSet = {"load_inputs": 0,"create_RL": 0, "create_stack": 0, "run_model": 0,"collect_result": 0,"write_results": 0,"sum_timer": 0}
    
    #====================================================================================================================
    #Applying corona demand reduction factors...
    corona_path     = os.path.join(inputPaths.globalPath,'inputdemandreductions.csv') #'CoronaDemandfactors_april2021.csv'
    corona_df       = pd.read_csv(corona_path, delimiter = ';')
    countries       = []
    for country in RegionName:
        countries.append(country)
    corona_df     = np.array(corona_df.loc[:][countries])
    ApplyCorona = True
    #====================================================================================================================
 
    averageFactor = 0
    for S in range(1,Simulations+1):
        np.random.seed(S)
        averageFactor   += np.random.normal(1,0.03)
    
    np.random.seed(ActiveSim)   
    outageFactor        = np.random.normal(1,0.03) / (averageFactor/Simulations)
    outageMultiplier    = outageFactor
    
    if RunType ==  "Short-Term": outageMultiplier = 1  

#    outageMultiplier = 1 
    #====================================================================================================================    
    if NewBuildMethod > 0:
        PlantList, Umax, UOutputmax, Uprmax, solarCapacity, offshoreWindCapacity, onshoreWindCapacity,WindLocationCapacityOn, storageCapacity, StackUIndex = Mod6NewBuildPP.NewBuildManual(PlantList,NewBuildSpecs,ManualNewBuild, nCountries, PriceRegions, Umax, Uprmax,  solarCapacity, Tend.year, offshoreWindCapacity, onshoreWindCapacity,WindLocationCapacityOn, StackUIndex, UOutputmax, storageCapacity,TstartOriginal.year)
     
    #====================================================================================================================
    #Creating the headers for the hourly and daily CSVs
    if ExportToDB and RunType !=  "Short-Term":
        MOOutputHourly_sCSV, MOOutputDaily_sCSV = Mod8DBExport.CreateExportForDB(RegionName, UseFlowBased, PriceRegions, maxInterconnectors, NTCMatrix, CalculateIntraday, ExpRenAtLoc, RunType, ExportPlantGeneration, PlantList, flowNames)
    else:
        MOOutputHourly_sCSV, MOOutputDaily_sCSV, MOOutputYearly_sCSV, MOOutputMonthly_sCSV = ([],[],[],[])

    sDel = ";"
    if CalculateIntraday:
        MOOutputAS_sCSV      = ["VALUEDATETIME", "SIMULATIONID","INITIALRUN","FINALRUN", "IDRUN"]
        stepsInLadder   = (np.arange(121) * 50)-3000 # steps of 50 MW starting at -1000 MW
        MOOutputAS_sCSV.extend("STEP_%s" % bidStep for bidStep in stepsInLadder)
        MOOutputAS_sCSV = [sDel.join(MOOutputAS_sCSV)]
    if ASModule:
        MOOutputAuction_sCSV = ["VALUEDATETIME", "SIMULATIONID","AUCTRES_SYM","AUCTRES_UP", "AUCTRES_DOWN", "AUC_ VOl_UP", "AUC_VOL_DOWN" ]
#        MOOutputAuction_sCSV.extend("CumCap_%s" % U for U in range(1, Uprmax[0]+1))
#        MOOutputAuction_sCSV.extend("Price_%s" % U for U in range(1, Uprmax[0]+1))  
#        MOOutputAuction_sCSV.extend("ID_%s" % U for U in range(1,Uprmax[0]+1))              
        MOOutputAuction_sCSV = [sDel.join(MOOutputAuction_sCSV)]
        
    #====================================================================================================================
    
    #Defining the variables
    T, Tstart_excel, TstartOriginal_exel, THist_excel, today, sumResLoad, Iint, Ipo, Ifp, Intc, Iav, LastOppLoss, CarbonEmissions, FuelConsumption, GenerationMonthly, PowerToGasDemand, \
        PeakDemand, AveragePrice, MonthlyPrice, TotalFlows, CumSpreadRevenues, StepSizeHR, Flows, EPrices, ResidualLoad, Lastupdates, remit, UnitPrice, \
        ExportOppLoss, DaysInMonth, IntraDayPrices, ResidualLoadID, DARampUp, DARampDown, IDRampUp, IDRampDown, CurProdDA, CurProdIDUP, GrossRevenues, \
        GrossRevenuesID, RunningHours, StartStatus, HoursOffline, CumProdCountry, SpotPremiaCountry, CumProdLocation, SpotPremiaLocation, StackPrice, StackCumCapacity, taxPerSim, waterValue, CAESRev = \
            DefineVariables(Tend,Tstart,THist, TstartOriginal, nMonthlyExport, nFuels, nCountries, len(NewBuildSpecs[1]), maxInterconnectors, \
                nPriceRegions, StepSize, RegionName, CalculateIntraday, UOutputmax, Umax, nRenewables, exoFlowNameHist, CurtailmentPrice)

    carbonTax      = 0

    #====================================================================================================================    
   
    #Run the model from Tstart untill Tend
    logger.info(':::::::::::sim=%d | stepT %s of max step %s' % (ActiveSim, T,Tend))
    print(':::::::::::sim=%d | stepT %s of max step %s' % (ActiveSim, T,Tend))
    while T <= Tend:
        print(':::::::::::sim=%d | stepT %s of max step %s' % (ActiveSim, T,Tend))
        startTime = time.time()
        StepSizeD, StepSizeHR, Mindex2, T_excel, yrIndex, YearOfRun, season = StartOfTimeStep(T, Tstart, Tend, StepSize, TstartOriginal)
        outageDays          = (T - RunDateTime).days
        if outageDays > 1:
            OutageFactor     = 1 + (outageMultiplier-1) * (outageDays/(365+outageDays)*2) 
#            OutageFactor     = outageMultiplier
        else:
            OutageFactor     =  1
        
        #====================================================================================================================
            
        auctionVol = np.zeros((StepSizeD,2), dtype=np.int32)
        for D in range(StepSizeD):
            auctionVol[D,:] = auctionVolumes [(T-TstartOriginal).days + D,:]

        #Checking for new Interconenctors, If present, then the NTCMatrix is updated.   
                     
        if T_excel >= NewBuildInterconnectors[Iint, 0]:
            NTCMatrix, nInterconnectors, Iint = Mod6NewBuildPP.BuildNewConnection(NTCMatrix, NewBuildInterconnectors, T_excel, Iint, nPriceRegions, nInterconnectors)
        
        #====================================================================================================================
        #Calculating the Residual load and collecting other info.       
        
        WSMCap, temperature, FlexDemand, importConDE, GenTemp, GenTempId, CHPGeneration, ResidualLoad, ExoFlows,NameExoFlow, \
        ResidualLoadID, DARampUp, DARampDown, IDRampUp, IDRampDown, Yr, renAtLoc, Cluster, DemandHR, PeakDummy, ResGeneration = \
            Mod3ResidualLoad.CreateResidualLoad(
            DataCenterDemand,corona_df,ApplyCorona, IDForecastErrors, Electrification, demandGrowthFactor,onshoreWindCapacity,offshoreWindCapacity,solarCapacity, heatPumps, 
            EVDemand,WindLocationCapacityOn,WindLocationCapacityOff,SolarLocationCapacity, Country_LFS[:,:,:,yrIndex], Location_LFS[:,:,:,yrIndex], Demand_LFS[:,:,:,:,yrIndex], Country_LFS_temp[:,:,:,yrIndex], Location_LFS_temp[:,:,:,yrIndex], Demand_LFS_temp[:,:,:,:,yrIndex], ElectrificationProfiles, 
            nMonthlyExport, StepSizeHR, nFuels, nRenewables, nCountries, T_excel, today,  TstartOriginal_exel, ResidualLoad, DaysInMonth, 
            RORProduction, CHPShape, ExoImports, exoFlowNameHist,exoFlowName,THist_excel, HistoricRL, UseWeatherRuns, PriceRegions, HistoricRLID, exoFlowsHist,ResidualLoadID, 
            Mindex2, DARampUp, DARampDown, IDRampUp, IDRampDown, CalculateIntraday, StepSizeD, WeatherRuns, ClusterID, True, storageCapacity,
            negative_onshore_share=negativeOnshoreShare, negative_offshore_share=negativeOffshoreShare, negative_solar_share=negativeSolarShare
        )
  
        if T.month ==1 and T.day == 1: # Calculate the carbon tax if at the start of the year
            logger.info(':::::::::::sim=%d | stepT %s of max step %s' % (ActiveSim, T,Tend))
            carbonTax       = setTax(Fuels, T, Tend, FuelLoadFactor, UseFuelLoadFactor, TstartFuelLF, carbonFloor, Yr)     
            taxPerSim[Yr]   = carbonTax
            HoursOffline    = np.zeros(Umax, dtype=np.int32)
            StartStatus     = np.zeros(Umax, dtype=np.int32)
            waterValue      = np.ones((nCountries), dtype=float) * 30 
                       
            
        #====================================================================================================================
        #Changing the residual load further by considering the heatpumps and Electric Vehicles..

        # This is some quick fix to prevent the ResLoad, GenTemp etc from being polluted with EV and HP charging in the past (before THist) 
        current_timestamp_range = pd.date_range(T, T+pd.Timedelta(days=StepSizeD), freq="h")[:-1]
        mask = current_timestamp_range < THist
        daily_ev_hp_zero_indices = np.where(mask)[0] # indices within the StepSizeD * 24 length array where EV and HP charging should be set to 0
        daily_ev_hp_zero_indices = np.unique((daily_ev_hp_zero_indices // 24))

        if HydroDummy:
            ResidualLoad, ResidualLoadID, GenTemp = Mod9Hydro.smartCharging(FlexDemand, nCountries, StepSizeD, PriceRegions, CalculateIntraday, ResidualLoad, ResidualLoadID, GenTemp, ResGeneration, daily_ev_hp_zero_indices)
            
        #The Hydro Generation is optimized and subsequently the residual load is changed..            
            ResidualLoad, ResidualLoadID, CurProdDA, GenTemp, resAvailability, sumResLoad = \
                Mod9Hydro.storage(nCountries,sumResLoad,StartHeuristic, nFuels, resInputs, storageInputs, T_excel, StepSizeD, PriceRegions, Yr, \
                    CalculateIntraday, nMonthlyExport, hydroReservoir, ResidualLoad, ResidualLoadID, CurProdDA, GenTemp, storageCapacity, ResGeneration)
        timerSet["create_RL"] += time.time() - startTime
        #====================================================================================================================
        #Flow Based - Not applicable as of now        
        
        nRuns =1         
        if UseFlowBased and T_excel + StepSize - 1 >= FBStartDate and T_excel <= FBToDate: nRuns = 2# and scenarioName == "BASE CASE":  
        FBDummy = False
        
        #====================================================================================================================
        #Getting all the cost info to create the merit order
        
        for NormalOrFBRun in range(nRuns):
            if NormalOrFBRun == 1: FBDummy = True   

            startTime = time.time()
            
            remit, Lastupdates, Ipo, Ifp, F, Iav, AvailabilityTemp, Cap_Max, Cap_Min, Act_Gen, \
            VC_Max, VC_Min, MC_Min, MSGShare, StartCost, AVCapTemp, PlantList, UnitPrice, StackUIndex, StackPrice, \
            StackCumCapacity, MarkupFactor, Intc, HourlyNTC, UnitAddOn, PowerToGasDemand, DSRDemand, gasPrice, CHPProd, caesFuel, CommitedProduction = Mod4CreateStack.CreateMeritOrder(
                temperature, DemandHR, Electrification,Lastupdates, remit, StepSizeD, T_excel, OutageList, Ipo, PlantList, 
                Fuels, FuelAddOn, Ifp, UseFuelLoadFactor, TstartFuelLF, FuelLoadFactor, nCountries, nFuels, coalTax, Yr, carbonFloor, 
                Availability, Umax, StepSizeHR, CHPProduction, CHPGeneration, UnitPrice, nPriceRegions, 
                StackUIndex, Uprmax, StackPrice, StackCumCapacity, Markup, MarkupDummy, nInterconnectors, NTCFactor, Intc,NuclearPricing, RegionName, 
                Iav, season, OutageFactor, carbonTax, waterValue, Inflation[yrIndex,0], PriceRegions, UKA, CSP, ES_GCAP, res_generation=ResGeneration
            )
            timerSet["create_stack"] += time.time() - startTime
            
        #Determining the electricity prices and flows.. 

            timerSet, NTCMatrix, MFuel, EPrices, IntraDayPrices, Flows, Cap_Min, Cap_Max, \
                Act_Gen, MSGShare, ExportOppLoss, CommitedProduction, StackPrice, StackCumCapacity, StackUIndex, \
                UnitPrice, StartStatus, HoursOffline, PlantList, LastOppLoss, GenTemp, PlantGeneration, CurProdDA, CurProdIDUP, \
                DARampUp, DARampDown, IDRampUp, IDRampDown, ExoFlows, FBPrices, FBImports, GrossRevenues, GrossRevenuesID, CarbonEmissions,FuelConsumption,HourlyGasDemand, GenerationMonthly,RunningHours, TotalFlows, MonthlyPrice, EPricesAS, auctionResult, bidPriceLadder, waterValue = \
                    Mod5Optimizer.DeterminePricesAndFlows(importConDE,timerSet, AuctionSpecs[Yr,:],auctionVol, ASModule, PeakDummy,resPlants,waterValue,resAvailability, DSRDemand, FBDummy, NTCMatrix, EPrices, \
                        IntraDayPrices, Flows, StepSizeHR, nPriceRegions, nCountries, PriceRegions, ResidualLoad, CHPProduction, \
                        CHPGeneration, ExoFlows, PowerToGasDemand, ResidualLoadID, IDRampShare, StartHeuristic, \
                        StepSizeD, T_excel, FBToDate, FBStartDate, nInterconnectors, HourlyNTC, Uprmax, StackCumCapacity, StackPrice, \
                        PlantList, StackUIndex, IDPremium, MC_Min, VC_Min, VC_Max, Cap_Min, Cap_Max, Act_Gen, MarkupFactor, \
                        MSGShare, StartStatus, ExportOppLoss, UnitPrice, StartCost, HoursOffline, \
                        nStartStopIterations, LastOppLoss, Umax, Tstart_excel, StepSize, Yr, \
                        nFuels, Mindex2, GenTemp, ExportPlantGeneration, CalculateIntraday, CurProdDA, CurProdIDUP, \
                        DARampUp, DARampDown, IDRampUp, IDRampDown, StartStop, UnitAddOn, FBDateIndex, FBMatrixInput, FBPrices, FBImports, GrossRevenues, GrossRevenuesID, CarbonEmissions, FuelConsumption, GenerationMonthly,RunningHours, ExportToDB, TotalFlows, MonthlyPrice,season, CHPProd, storageCapacity, caesFuel, CommitedProduction, startCostAllocation)

        startTime = time.time()
        
        #====================================================================================================================
        PeakDemand, AveragePrice, CumProdCountry, SpotPremiaCountry, CumProdLocation, SpotPremiaLocation, CAESRev = \
            Mod6NewBuildPP.CalculateLOLE(DemandHR,YearOfRun, nCountries, PriceRegions, EPrices, PeakDemand, GenTemp, AveragePrice ,\
                                         CumProdCountry, SpotPremiaCountry, CumProdLocation, SpotPremiaLocation, True, renAtLoc, CAESRev, caesFuel, storageCapacity[:,Yr,:], ASModule, auctionResult)
    
        for H in range(StepSizeHR):
            TotalFlows[Mindex2[H],len(Flows[0]):]  += NameExoFlow[H,:]
        

        if NewBuildMethod > 0:
            CumSpreadRevenues = Mod6NewBuildPP.CalculateMarginNewBuilds(StepSizeHR, StepSizeD, PriceRegions, nCountries, NewBuildSpecs, EPrices, F, CumSpreadRevenues, T, Country_LFS[:,:,:,yrIndex], Location_LFS[:,:,:,yrIndex], \
                    YearOfRun, CHPProduction[Yr,:], PowerToGasDemand, gasPrice, carbonFloor, Inflation[yrIndex,0], caesFuel, auctionVol, auctionResult, ASModule, Yr,carbonTax)

        timerSet["collect_result"] += time.time() - startTime
        
        startTime = time.time()
        
        #====================================================================================================================
        
        if ExportToDB:
            #Exporting the hourly results.. 
            MOOutputHourly_sCSV += Mod8DBExport.ExportHourlyResultsToDB(ActiveSim, StepSizeHR, T, EPrices, PriceRegions, UseFlowBased, FBStartDate, FBToDate, FBPrices, \
                    IntraDayPrices, Flows, MFuel, GenTemp, GenTempId, CalculateIntraday, maxInterconnectors, ExoFlows, NameExoFlow, nFuels, nRenewables, renAtLoc, ExpRenAtLoc, Cluster,\
                    RunType, ExportPlantGeneration, PlantGeneration, HourlyGasDemand, WSMCap)
                
            #Exporting the Daily results     
            MOOutputDaily_sCSV += Mod8DBExport.ExportDailyResultsToDB(ActiveSim, T, nCountries, PriceRegions, StepSizeD, TstartFuelLF, \
                    Fuels,FuelAddOn, FuelLoadFactor, UseFuelLoadFactor, AVCapTemp)

        if CalculateIntraday:
            MOOutputAS_sCSV         += Mod8DBExport.ExportBidPriceLadders(ActiveSim, StepSizeHR, T, EPrices, EPricesAS, bidPriceLadder,IntraDayPrices)
        if ASModule:
            MOOutputAuction_sCSV    += Mod8DBExport.ExportASResult(ActiveSim, T, auctionResult, Uprmax[0], AuctionSpecs[Yr,1])
        timerSet["write_results"] += time.time() - startTime
        
        #====================================================================================================================        
        # If we're crossing a year boundary, step to January 1st, and continue with the normal step size on the next iteration
        if StepSizeD < StepSize:
            T = datetime.datetime(T.year + 1, 1, 1)
        else:
            T += datetime.timedelta(days=StepSizeD)
           
    startTime = time.time()
    
    ####### END OF THE WHILE LOOP #######
    
    #==========================================================================================================================================================================
    #Saving the obtained results in csv format
    
    if ExportToDB and RunType !=  "Short-Term":     
        
        Mod8DBExport.SaveExportForDB(Fullsimrun,outputFileName, MOOutputHourly_sCSV, MOOutputDaily_sCSV, ActiveSim, RunType, scenarioName, DBExportPath, inputPaths, fileType=ExportfileType)
        MOOutputYearly_sCSV     = Mod8DBExport.exportYearly(PeakDemand, AveragePrice, nCountries, TstartOriginal.year, ActiveSim, CumProdCountry, SpotPremiaCountry, CumProdLocation, SpotPremiaLocation, True,taxPerSim,CAESRev)   
        MOOutputMonthly_sCSV    = Mod8DBExport.exportMonthly(PlantList,GenerationMonthly,GrossRevenues,GrossRevenuesID,CarbonEmissions,FuelConsumption, RunningHours, PriceRegions, \
                                                             nFuels, Tstart, DARampUp, DARampDown, IDRampUp, IDRampDown, CalculateIntraday,TotalFlows, MonthlyPrice, ActiveSim)

    if CalculateIntraday and ExportToDB:
        # exportFileName       = "%s_BidPriceLadders%d.csv" % (outputFileName, ActiveSim)
        if ExportfileType.lower() == 'parquet':
            if Fullsimrun:
                exportFileName       = "FullSim%s_BidPriceLadders%d.parquet" % (outputFileName, ActiveSim)
            else: exportFileName       = "%s_BidPriceLadders%d.parquet" % (outputFileName, ActiveSim) 
        else:
            if Fullsimrun:
                exportFileName = "FullSim%s_BidPriceLadders%d.csv" % (outputFileName, ActiveSim)
            else:
                exportFileName = "%s_BidPriceLadders%d.csv" % (outputFileName, ActiveSim)

        Mod8DBExport.ExportFiles(exportFileName, MOOutputAS_sCSV, DBExportPath, inputPaths.TmpFolder, fileType=ExportfileType, sep=';')

    if ASModule and ExportToDB:
        # exportFileName       = "%s_AuctionResult%d.csv" % (outputFileName, ActiveSim)
        if ExportfileType.lower() == 'parquet':
            if Fullsimrun:
                exportFileName = "FullSim%s_AuctionResult%d.parquet" % (outputFileName, ActiveSim)
            else: exportFileName = "%s_AuctionResult%d.parquet" % (outputFileName, ActiveSim)
        else:
            if Fullsimrun:
                exportFileName = "FullSim%s_AuctionResult%d.csv" % (outputFileName, ActiveSim)
            else:
                exportFileName = "%s_AuctionResult%d.csv" % (outputFileName, ActiveSim)
                
        Mod8DBExport.ExportFiles(exportFileName, MOOutputAuction_sCSV,DBExportPath,inputPaths.TmpFolder, False, fileType=ExportfileType, sep=';')

#    exportFileName = "%s_OppLoss%d.csv" % (outputFileName, ActiveSim)
#    Mod8DBExport.ExportOppLossToCSV(exportFileName, ExportOppLoss, DBExportPath, inputPaths.TmpFolder)
    timerSet["write_results"] += time.time() - startTime
        
    #==========================================================================================================================================================================
       
    logger.info("Finished thread for scenario '%s', simulation %d as PID %d" % (scenarioName, ActiveSim, os.getpid()))
    
    if RunType !=  "Short-Term":
        return CumSpreadRevenues, PeakDemand[:,:,0], MOOutputYearly_sCSV, MOOutputMonthly_sCSV, timerSet
    else:
        return MOOutputHourly_sCSV, MOOutputDaily_sCSV, timerSet
        
def setTax(Fuels, T, Tend, FuelLoadFactor, UseFuelLoadFactor, TstartFuelLF, carbonFloor, Yr):
    T_excel     = (datetime.datetime(year=T.year -1, month =9, day =1) - excelEpoch).days
    cumPrice    = 0
    Ifp         = 0

    for D in range(61): #61 for the number days in September and October 
        while T_excel + D >=  Fuels[Ifp + 1, 0]:
            Ifp += 1
        PCarbon     = Fuels[Ifp, 5] * 1.01 # the 1,01 is used to consider the inflation for the upcoming year.

        if UseFuelLoadFactor and T_excel + D >= TstartFuelLF:
            Iflf        = T_excel + D - TstartFuelLF
            PCarbon    *= FuelLoadFactor[Iflf, 3]
        cumPrice += PCarbon
    carbonTax = max(carbonFloor[Yr,0]-cumPrice/61,0) #taking average of the carbontax for those two months
    return carbonTax

def StartOfTimeStep(T, Tstart, Tend, StepSize, TstartOriginal):
    #VBA Date variables T, Tstart, and Tend are converted to Python datetime.datetime objects
    #StepSize (an integer indicating a number of days) is transformed to a timedelta object   
    one_day     = datetime.timedelta(days=1)
    StepSizeD   = datetime.timedelta(days = StepSize)
    if (T + StepSizeD) > Tend:
        StepSizeD = (Tend - T) + one_day
    if (T + StepSizeD).year > T.year:
        StepSizeD = datetime.datetime(year=T.year, month=12, day=31) - T + one_day

    #StepSizeD is a datetime.timedelta object, convert to integer number of days
    StepSizeD   = StepSizeD.days
    StepSizeHR  = StepSizeD * 24
    Mindex2     = np.zeros(StepSizeHR, dtype = np.int16)
    T_excel     = (T - excelEpoch).days
    YearOfRun   = (T.year - Tstart.year)
    yrIndex     = T.year - TstartOriginal.year
#    yrIndex     = 0 #enable if you want to use the same weather year each year    
    if T.month > 3 and T.month < 10:
        season      = 1
    else:
        season      = 0
    
    for H in range(StepSizeHR):   # H is offset corrected (-1)
        dayT        = T + datetime.timedelta(days=(H // 24))
        delta_year  = dayT.year - Tstart.year
        delta_month = dayT.month - Tstart.month
        Mindex2[H]  = delta_year*12 + delta_month

    return StepSizeD, StepSizeHR, Mindex2, T_excel, yrIndex, YearOfRun, season

def DefineVariables(Tend,Tstart,THist, TstartOriginal, nMonthlyExport, nFuels, nCountries, nNewBuilds, maxInterconnectors, nPriceRegions, StepSize, RegionName, CalculateIntraday, UOutputmax, Umax, nRenewables, exoFlowNameHist, CurtailmentPrice):
    nMonths             = (Tend.year - Tstart.year) * 12 + Tend.month - Tstart.month + 1
    nYears              = Tend.year - TstartOriginal.year +1
    nDays               = (Tend-Tstart).days
    T                   = Tstart
    Tstart_excel        = (Tstart - excelEpoch).days
    TstartOriginal_exel = (TstartOriginal - excelEpoch).days
    THist_excel         = (THist - excelEpoch).days
    today               = (datetime.datetime.today() - excelEpoch).days
    Iint                = 0
    Ipo                 = 0
    Ifp                 = -1
    Intc                = 0
    Iav                 = 0
    LastOppLoss         = 0
    StepSizeHR          = StepSize * 24
    taxPerSim           = np.zeros(nYears, dtype=float)
    CarbonEmissions     = np.zeros((nMonths, nMonthlyExport), dtype=float)
    FuelConsumption     = np.zeros((nMonths, nMonthlyExport, nFuels +2), dtype=float)
    GenerationMonthly   = np.zeros((nMonths, nMonthlyExport, nFuels + nRenewables +7), dtype=float)
    PowerToGasDemand    = np.zeros((StepSize, nCountries), dtype=np.int32)  
    PeakDemand          = np.zeros((nYears, nCountries,4), dtype=np.int32)
    CAESRev             = np.zeros((nYears,14), dtype=float)
    AveragePrice        = np.zeros((nYears, nCountries + 1), dtype=float)
    MonthlyPrice        = np.zeros((nMonths, nCountries +1,2), dtype = float)
    CumProdCountry      = np.zeros((nYears, nCountries, 3), dtype=float)
    SpotPremiaCountry   = np.zeros((nYears, nCountries, 3), dtype=float)
    CumProdLocation     = np.zeros((nYears,30, 2), dtype=float)
    SpotPremiaLocation  = np.zeros((nYears,30, 2), dtype=float)
    TotalFlows          = np.zeros((nMonths, maxInterconnectors + exoFlowNameHist.shape[1]), dtype=np.int32 )
    CumSpreadRevenues   = np.zeros((nCountries, nNewBuilds, 100), dtype=float)
    waterValue          = np.ones((nCountries), dtype=float) * 30   
    sumResLoad          = np.zeros(nCountries, dtype=float)

    Flows               = np.zeros((StepSizeHR+1, maxInterconnectors), dtype=np.int32 )
    EPrices             = np.zeros((StepSizeHR, nPriceRegions), dtype=float)
    ResidualLoad        = np.zeros((StepSizeHR+1, nCountries), dtype=np.int32)
    Lastupdates         = np.zeros(10000, dtype=np.int32)
    remit               = np.ones((10000, StepSizeHR), dtype=float)
    UnitPrice           = np.zeros((10000, StepSizeHR), dtype=float)
    ExportOppLoss       = np.zeros((int(round(nDays/StepSize)) + 1, 30), dtype=float)
    DaysInMonth     	   = np.array([[31,0],[29,31], [31,59], [30,90], [31,120], [30,151],[31,181], [31,212], [30,243], [31,273],[30,304],[31,334]])
        
    StackPrice          = np.zeros((StepSizeHR*2,nPriceRegions,703), dtype=float)
    StackCumCapacity    = np.zeros((StepSizeHR,nPriceRegions,703), dtype=np.int32)
    # For all countries and hours add negative supply to deal with negative resiudual load
    StackCumCapacity[:,:,0]        = -200001
    StackCumCapacity[:,:,1]        = -200000
    StackPrice[:StepSizeHR,:,1]    = CurtailmentPrice - 10
    StackPrice[:StepSizeHR,:,2]    = CurtailmentPrice
       
    if CalculateIntraday:
        IntraDayPrices  = np.zeros((StepSizeHR, nPriceRegions), dtype=float)
        ResidualLoadID  = np.zeros((StepSizeHR+1, nCountries), dtype=np.int32)
    else:
        IntraDayPrices  = np.zeros((1, 1), dtype=float)
        ResidualLoadID  = np.zeros((1, 1), dtype=np.int32)
        
    if CalculateIntraday and nMonthlyExport > 0:
        DARampUp        = np.zeros((nMonths, nMonthlyExport, nFuels + 4), dtype=float)
        DARampDown      = np.zeros((nMonths, nMonthlyExport, nFuels + 4), dtype=float)
        IDRampUp        = np.zeros((nMonths, nMonthlyExport, nFuels + 4), dtype=float)
        IDRampDown      = np.zeros((nMonths, nMonthlyExport, nFuels + 4), dtype=float)
        CurProdDA       = np.zeros((nCountries, nFuels + 3, StepSizeHR +1), dtype=np.int32)
        CurProdIDUP     = np.zeros((nCountries, nFuels + 3, StepSizeHR +1), dtype=np.int32)
    else:
        DARampUp        = np.zeros((1,1,1), dtype=float)
        DARampDown      = np.zeros((1,1,1), dtype=float)
        IDRampUp        = np.zeros((1,1,1), dtype=float)
        IDRampDown      = np.zeros((1,1,1), dtype=float)
        CurProdDA       = np.zeros((1,1,1), dtype=np.int32)
        CurProdIDUP     = np.zeros((1,1,1), dtype=np.int32)
    GrossRevenues       = np.zeros((nMonths, UOutputmax), dtype=float)
    GrossRevenuesID     = np.zeros((nMonths, UOutputmax), dtype=float)
    RunningHours        = np.zeros((nMonths, UOutputmax), dtype=np.int32) 
    StartStatus         = np.zeros(Umax, dtype=np.int32)
    HoursOffline        = np.zeros(Umax, dtype=np.int32)
    
    return T, Tstart_excel, TstartOriginal_exel, THist_excel, today,sumResLoad, Iint, Ipo, Ifp, Intc, Iav, LastOppLoss,  CarbonEmissions, FuelConsumption, GenerationMonthly, PowerToGasDemand, PeakDemand, AveragePrice, MonthlyPrice,\
        TotalFlows, CumSpreadRevenues, StepSizeHR, Flows, EPrices, ResidualLoad, Lastupdates, remit, UnitPrice, ExportOppLoss,DaysInMonth, \
        IntraDayPrices, ResidualLoadID, DARampUp, DARampDown, IDRampUp, IDRampDown, CurProdDA, CurProdIDUP, GrossRevenues, GrossRevenuesID, RunningHours, \
        StartStatus, HoursOffline, CumProdCountry, SpotPremiaCountry, CumProdLocation, SpotPremiaLocation, StackPrice, StackCumCapacity, taxPerSim, waterValue, CAESRev