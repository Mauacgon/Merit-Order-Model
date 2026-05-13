import argparse
import datetime
import time
import sys
import numpy as np
# Instantiate a new top-level logger
from MOM import Mod1RunModel
from MOM import Mod1MockRunModel
from MOM import compare
from MOM import log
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

inputsFrom = 'LOCAL' #Collect inputs from (1)'LOCAL' (2)'NETWORK' (3)'CLOUD'
settings.add_argument('-z2', '--useLocalFiles', help='', type=str, default = inputsFrom)
rundatetime = ReturnDateTimeNowCET()
if inputsFrom == "CLOUD":     #Select input output direcotry (IODir), Cloud or On-premise
    # Get the location of thet database
    dbutils.widgets.text("nameOfParam1", "") #dummy
    cloudLocation   = dbutils.widgets.get("nameOfParam1") #get param from datafactory
    if cloudLocation == "":cloudLocation = r'/dbfs/mnt/silver/MOM/Prod_Base Case'

    # Get the location of the MOM input files yyyy/mm/dd/rundatetime
    dbutils.widgets.text("ShortFolderString", "") #Algin with datafactory
    fileDir         = dbutils.widgets.get("ShortFolderString") #get param from datafactory
    if fileDir == "":fileDir       = r'/2021/05/27/20210528000812'
    rundatetime = fileDir.split('/')[-1][:-2] #cutoff the seconds to match current filestructure
    
    IODir        = os.path.join(cloudLocation, fileDir)
    IODirSim     = os.path.join(cloudLocation, 'Inputdata')
    settings.add_argument('-tmp', '--tmpFolder', help='local tmp folder)', type=str, default= UpdateFilePath(os.path.join(IODir, 'Model Outputs'),inputsFrom))
else:
    IODir        = r'C:\Merit Order Operational - Python\Python'
    IODirSim     = r'C:\Merit Order Operational - Python\Python\Model Inputs'
    settings.add_argument('-tmp', '--tmpFolder', help='local tmp folder)', type=str, default= UpdateFilePath(os.path.join(IODir,'Temp'), inputsFrom))
    rundatetime = rundatetime.strftime('%Y%m%d%H%M')

settings.add_argument('-i', '--input-dir', help='override input location', default= UpdateFilePath(os.path.join(IODir, 'Model Inputs'),inputsFrom))
settings.add_argument('-o', '--output-dir', help='override output location', default= UpdateFilePath(os.path.join(IODir, 'Model Outputs'),inputsFrom)) 
settings.add_argument('-rt', '--runtype', type = str, default= 'Daily') #Short-Term, Daily, Strategic, Testing   
settings.add_argument('-sn', '--scenarioname', type = str, default= 'Base case') #Base case, EC Op  
settings.add_argument('-c', '--compare-dir', help='set compare location', type=str, default= None)
settings.add_argument('-t', '--num-threads', help='override number of threads', type=int, default=1) #put default = 1 to sequential
settings.add_argument('-e', '--endtime', help='override simulation end time', type=valid_date, default=None)
settings.add_argument('-s', '--num-simulations', help='override number of simulations (identical data will be used)', type=int, default=None)
settings.add_argument('-rd', '--rundatetime', help='rundatetime', type=str, default=rundatetime)

####the following setting changes the simulationsinput folder, make sure in there there is a folder called Simulations!
settings.add_argument('-z', '--simInputFolder', help='', type=str, default= UpdateFilePath(os.path.join(IODirSim,r'Simulations\Sims Q42021'),inputsFrom))
settings.add_argument('-z1', '--fuelInputFolder', help='', type=str, default= UpdateFilePath(os.path.join(IODirSim,r'Fuel'),inputsFrom))
settings.add_argument('-z3', '--availabilityInputFolder', help='', type=str, default= UpdateFilePath(os.path.join(IODirSim, r'Simulations\Availabilities'),inputsFrom))

#################PRODUCTION SETTINGS ONLY###########################
settings.add_argument('-p','--productionRun', help='only put this to true to do the actual prod run (GDM upload etc)', type=str, default=False) #DEFAULT SHOULD BE FALSE!!
####################################################################
      
###The following arguments are only used when you want to change the default paths, otherwise put the to None!!###
settings.add_argument('-r1', '--summariespath', help='dir for the summary reports', type=str, default= os.path.join(IODir, r'Model Outputs\Summary Outputs'))
settings.add_argument('-r2', '--dbuploadpath', help='dir for the database upload reports', type=str, default=r'\\svpzemmatp0001\Merit Order Export Files\ReportUpload') 
settings.add_argument('-r3', '--mlreportfilespath', help='dir for the smoothening+releveling in matlab', type=str, default=r'I:\BU Portfolio Analytics\Market Analysis\Power\Models & Tools\Merit Order\HourlyPowerCurve\Matlab')
settings.add_argument('-r4', '--globalInput_dir', help='file to global input dir for HourlyErrors and Corona', type=str, default= IODirSim)
    
####################################################################
logsettings = parser.add_argument_group('logging')
logsettings.add_argument('-v','--loggerName', help='verbosity level', default=logging.INFO) # Do not set type here, so we can accept both int and str arguments
logsettings.add_argument('-l','--loggerFile', type=str, help='log file to write to', default= UpdateFilePath(os.path.join(IODir, r'src\TestLogFile.txt'),inputsFrom))

if inputsFrom == "CLOUD": 
    args = parser.parse_args(sys.argv[9:])
    print(f'Using python {sys.version.split(" ")[0]}')
    print(f'Using pandas {pd.__version__}')
    print(f'Using numba {numba.__version__}')
    print(f'Using numpy {np.__version__}')
    print(f'BAM: {args}')
    if rundatetime != None: args.rundatetime = rundatetime
else:
    args = parser.parse_args()
    # Set up basic logging
    log.configureLogger(level=args.loggerName, logFile=args.loggerFile)
    logger.info("  Using python version %7s", sys.version.split(" ")[0])
    logger.info("  Using pandas version %7s", pd.__version__)
    logger.info("  Using  numba version %7s", numba.__version__)
    logger.info("  Using  numpy version %7s", np.__version__)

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
        Mod1RunModel.runModel(args) 
    pass
except:
    var = traceback.format_exc()
    print(var)
    print(time.time() -startTime)
    sys.exit(1)

print("total model runtime: " + "\t" + "%.2f" % (time.time() - startTime))

if args.compare_dir:
    print("Comparing output to reference")
    equal = compare.outputEqualsReference(args.output_dir, args.compare_dir, args.num_simulations)
    if equal:
        print("Output is equal to reference")
    else:
        print("Output is not equal to reference")
        sys.exit(1)