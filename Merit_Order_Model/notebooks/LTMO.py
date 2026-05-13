# Databricks notebook source
# MAGIC %pip install /dbfs/FileStore/libs/{Build.Repository.Name}/{Build.SourceBranchName}/merit_order_model-1.0-py3-none-any.whl

# COMMAND ----------

import argparse
import datetime
import time
import sys
#sys.path.insert(0,r'C:\Users\d110150\OneDrive - EP Commodities B.V\Cloud Files\MOM Repos\MOM_Merit_Order_Model\src\python')
import numpy as np
# Instantiate a new top-level logger
from MOM import Mod1RunModel
from MOM import Mod1MockRunModel
from MOM import compare
from MOM import log
from MOM import MOM_Error_Correction_Curve
import os
import numba
import traceback
import multiprocessing
import logging
import pandas as pd
import pytz
amsterdam = pytz.timezone("Europe/Amsterdam")
logger = logging.getLogger("ltmo")

def ReturnDateTimeNowCET():
    return datetime.datetime.now(datetime.timezone.utc).astimezone(amsterdam)

def ReturnDateTimeNowCET_S_M():

    #this is for the file name
    return ReturnDateTimeNowCET().strftime('%Y%m%d%H%M') #NOTE: NO SECONDS!

def valid_date(s):
    try:
        return datetime.datetime.strptime(s, "%Y-%m-%d")
    except ValueError:
        msg = "Not a valid date: '{0}'.".format(s)
        raise argparse.ArgumentTypeError(msg)

def UpdateFilePath(location, whereRun):
    return location.replace('\\','/') if whereRun == 'CLOUD' else location.replace('/','\\')

#freeze_support()
#Parse command line arguments
startTime   = time.time()
parser      = argparse.ArgumentParser(description='Command line wrapper for the LTMO package')
settings    = parser.add_argument_group('settings')
mock        = False

# ---
# Set the output file format
#   'CSV' or 'csv' for comma-separated values
#   'Parquet' or 'parquet' for Parquet format
#   'Pickle' or 'pkl' for pickle format
#   'Matlab' or 'mat' for pickle format
ExportfileType = 'csv'

inputsFrom = 'CLOUD' #Collect inputs from (1)'LOCAL' (2)'NETWORK' (3)'CLOUD'
settings.add_argument('-z2', '--useLocalFiles', help='', type=str, default = inputsFrom)
rundatetime = ReturnDateTimeNowCET()

# Adding the format of output file as an argument
settings.add_argument('--ExportfileType', help='', type=str, default=ExportfileType)

if inputsFrom == "CLOUD":     #Select input output direcotry (IODir), Cloud or On-premise

    if os.getenv('DATABRICKS_RUNTIME_VERSION') is not None:
        #::Get parameters from DataFactory::
        dbutils.widgets.text("RunType", "") #Algin with datafactory
        RunType         = dbutils.widgets.get("RunType") #get param from datafactory
        if RunType == "": RunType = 'Daily'
        print(f'The run type name is: {RunType}')
        
        #cloudlocation--input folder structure in cloud
        dbutils.widgets.text("cloudLocation", "") #dummy
        cloudLocation   = dbutils.widgets.get("cloudLocation") #get param from datafactory
        if cloudLocation == "": cloudLocation = r'/dbfs/mnt/silver/MOM/'
        print(f'Param cloudLocation set to: {cloudLocation}')

        # Get the scenarioName from ADF
        dbutils.widgets.text("scenarioName", "") #Algin with datafactory
        scenarioName         = dbutils.widgets.get("scenarioName") #get param from datafactory
        if scenarioName == "": scenarioName       = 'Base Case' 
        print(f'The scenrio name is: {scenarioName}')

        # Get the location of the MOM input files yyyy/mm/dd/rundatetime
        dbutils.widgets.text("shortFolderString", "") #Algin with datafactory
        fileDir         = dbutils.widgets.get("shortFolderString") #get param from datafactory
        if fileDir == "": fileDir       = r'2022/04/22/20220425173355'
    
    else:
        RunType = 'Short-Term'
        print(f'The run type name is: {RunType}')

        cloudLocation = '/dbfs/mnt/silver/MOM/'
        print(f'Param cloudLocation set to: {cloudLocation}')

        scenarioName = 'EC OP'
        print(f'The scenrio name is: {scenarioName}')

        fileDir = 'Model Inputs'


    rundatetime = fileDir.split('/')[-1][:-2] #cutoff the seconds to match current filestructure 
    if RunType == 'Short-Term': rundatetime = ReturnDateTimeNowCET().strftime('%Y%m%d%H%M')
    print(f'Param fileDir/shortFolderString set to: {fileDir}')
        
    #This conversion is needed cause instead of using Daily we use Prod_Base Case as the folder name in the blob storage.
    if RunType == 'Daily':
        RunTypeConverted = 'Prod_Base Case'
    else: 
        RunTypeConverted = RunType

    IODir        = os.path.join(cloudLocation, RunTypeConverted, fileDir)
    IODirSim     = os.path.join(cloudLocation, 'Inputdata')
    settings.add_argument('-tmp', '--tmpFolder', help='local tmp folder)', type=str, default= UpdateFilePath(os.path.join(IODir, 'Model Outputs', scenarioName),inputsFrom))    

    #Read NonArrayInputs.csv to get the sims folder name. 
    if RunType == 'Short-Term':
        df_NonArray = pd.read_csv(os.path.join(IODir,scenarioName, 'nonArrayInputs.csv'), index_col=0, header=None, delimiter =';').T
    else: df_NonArray = pd.read_csv(os.path.join(IODir,'Model Inputs/Scenario Settings',RunType, scenarioName, 'nonArrayInputs.csv'), index_col=0, header=None, delimiter =';').T    
    
    Sim_folder  = df_NonArray['SimsFolder'].values[0]   

    #TODO: fix this in the code
    if os.path.exists(os.path.join(IODir, 'Model Inputs/Scenario Settings',RunType, scenarioName)):
      os.rename(os.path.join(IODir, 'Model Inputs/Scenario Settings', RunType, scenarioName),os.path.join(IODir, 'Model Inputs/Scenario Settings', RunType, scenarioName.upper()))
else:
    IODir        = r'C:\Merit Order Operational - Python\Python'
    IODirSim     = r'C:\Merit Order Operational - Python\Python\Model Inputs'
    settings.add_argument('-tmp', '--tmpFolder', help='local tmp folder', type=str, default= UpdateFilePath(os.path.join(IODir,'Temp'), inputsFrom))
    scenarioName = 'Base Case'
    RunType      = 'Daily'
    df_NonArray = pd.read_csv(os.path.join(IODirSim,'Scenario Settings/Daily/Base Case/nonArrayInputs.csv'), index_col=0, header=None, delimiter =';').T
    Sim_folder  = df_NonArray['SimsFolder'].values[0]
    rundatetime = rundatetime.strftime('%Y%m%d%H%M')

# Setting the output directory based on run type... 
if RunType =='Short-Term' and inputsFrom == 'CLOUD': 
    outputdir = '/dbfs/mnt/silver/MOM/Short-Term/Model Outputs/'
    inputdir =  os.path.join(IODir)

else: 
    inputdir =  UpdateFilePath(os.path.join(IODir, 'Model Inputs'),inputsFrom)
    outputdir = UpdateFilePath(os.path.join(IODir, 'Model Outputs', scenarioName),inputsFrom)

settings.add_argument('-i', '--input-dir', help='override input location', default = inputdir)
settings.add_argument('-o', '--output-dir', help='override output location', default = outputdir) 
settings.add_argument('-rt', '--runtype', type = str, default= RunType) #Short-Term, Daily, Strategic, Testing   
settings.add_argument('-sn', '--scenarioname', type = str, default= scenarioName) #Base case, EC Op  
settings.add_argument('-c', '--compare-dir', help='set compare location', type=str, default= None)
settings.add_argument('-t', '--num-threads', help='override number of threads', type=int, default=100) #put default = 1 to sequential
settings.add_argument('-e', '--endtime', help='override simulation end time', type=valid_date, default=None) #"%Y-%m-%d eg:'2023-12-31'"
settings.add_argument('-s', '--num-simulations', help='override number of simulations (identical data will be used)', type=int, default=None)
settings.add_argument('-rd', '--rundatetime', help='rundatetime', type=str, default=rundatetime)

####the following setting changes the simulationsinput folder, make sure in there there is a folder called Simulations!
settings.add_argument('-z', '--simInputFolder', help='', type=str, default= UpdateFilePath(os.path.join(IODirSim,'Simulations',Sim_folder),inputsFrom))
settings.add_argument('-z1', '--fuelInputFolder', help='', type=str, default= UpdateFilePath(os.path.join(IODirSim,r'Fuel_Sims\Fuel_Factors'),inputsFrom))
settings.add_argument('-z3', '--availabilityInputFolder', help='', type=str, default= UpdateFilePath(os.path.join(IODirSim, r'Simulations\Availabilities'),inputsFrom))

#################PRODUCTION SETTINGS ONLY###########################
settings.add_argument('-p','--productionRun', help='only put this to true to do the actual prod run (GDM upload etc)', type=str, default=False) #DEFAULT SHOULD BE FALSE!!
####################################################################

###The following arguments are only used when you want to change the default paths, otherwise put the to None!!###
settings.add_argument('-r1', '--summariespath', help='dir for the summary reports', type=str, default= outputdir if RunType =='Short-Term' else os.path.join(outputdir,"Summary Outputs"))
settings.add_argument('-r2', '--dbuploadpath', help='dir for the database upload reports', type=str, default=r'\\svpzemmatp0001\Merit Order Export Files\ReportUpload') 
settings.add_argument('-r3', '--mlreportfilespath', help='dir for the smoothening+releveling in matlab', type=str, default=r'I:\BU Portfolio Analytics\Market Analysis\Power\Models & Tools\Merit Order\HourlyPowerCurve\Matlab')
settings.add_argument('-r4', '--globalInput_dir', help='file to global input dir for HourlyErrors and Corona', type=str, default= IODirSim)

####################################################################
logsettings = parser.add_argument_group('logging')
logsettings.add_argument('-v','--loggerName', help='verbosity level', default=logging.INFO) # Do not set type here, so we can accept both int and str arguments
logsettings.add_argument('-l','--loggerFile', type=str, help='log file to write to', default= UpdateFilePath(os.path.join(IODir, r'LogFile.log'),inputsFrom))

if inputsFrom == "CLOUD": 
    args = parser.parse_args(sys.argv[9:])
    print(f'Using python {sys.version.split(" ")[0]}')
    print(f'Using pandas {pd.__version__}')
    print(f'Using numba {numba.__version__}')
    print(f'Using numpy {np.__version__}')
    print(f'BAM: {args}')
    if rundatetime != None: args.rundatetime = rundatetime
    #logger = logging.getLogger("ltmo")
    #log.configureLogger(level=args.loggerName, logFile=args.loggerFile)
    #logger.info(f"{args.loggerFile}")

    ##Default logging to error to prevent ugly logging
    #logger = spark._jvm.org.apache.log4j
    #logging.getLogger("py4j.java_gateway").setLevel(logging.ERROR)
else:
    args = parser.parse_args()
    # Set up basic logging
    log.configureLogger(level=args.loggerName, logFile=args.loggerFile)
    logger.info("  Using python version %7s", sys.version.split(" ")[0])
    logger.info("  Using pandas version %7s", pd.__version__)
    logger.info("  Using  numba version %7s", numba.__version__)
    logger.info("  Using  numpy version %7s", np.__version__)

#if __name__=="__main__":

if args.runtype[0] != '/':
    args.runtype = '/'+ args.runtype

#if num-threaqds is -1 -> get the max
if args.num_threads == -1:
    args.num_threads = multiprocessing.cpu_count()

try:
    print(f'------RUNDATETIME: {args.rundatetime} - started at: {ReturnDateTimeNowCET()}')
    if mock == True: 
        Mod1MockRunModel.runModel(args)
    else:
        Mod1RunModel.doAdditionalLogging = False #Values True/False, for enabling/disabling detailed logging in startStopHeuristic Module
        ContinueNewBuild_FullSim = False
        ManualNewBuild = np.zeros((0,0), dtype = float)
        ManualNewBuild, ContinueNewBuild_FullSim, nSims, nFullSimsNewBuild = Mod1RunModel.runModel(args, ContinueNewBuild_FullSim,ManualNewBuild, inputsFrom) 
        if ContinueNewBuild_FullSim and nFullSimsNewBuild > nSims: 
            logger.info("Success!!! The intial run of the MOM is complete now")
            logger.info("Rerunning the MOM with the new power plants and more simulations...")
            ManualNewBuild, ContinueNewBuild_FullSim, simnSims, nFullSimsNewBuild = Mod1RunModel.runModel(args,ContinueNewBuild_FullSim,ManualNewBuild, inputsFrom)
    pass
except:
    var = traceback.format_exc()
    print(var)
    print(time.time() -startTime)
    sys.exit(1)

if args.runtype == '/Short-Term' and args.scenarioname == 'EC ENS':
    print('Running MOM error correction...')
    try:
        MOM_Error_Correction_Curve.Correction()
    except:
        print('FAIL!!! MOM error corrected output failed...')

print("MOM DONE - total model runtime: " + "\t" + "%.2f" % (time.time() - startTime))

if args.compare_dir:
    print("Comparing output to reference")
    equal = compare.outputEqualsReference(args.output_dir, args.compare_dir, args.num_simulations)
    if equal:
        print("Output is equal to reference")
    else:
        print("Output is not equal to reference")
        sys.exit(1)