import datetime
import glob
import os
import pandas as pd
from MOM import Mod8DBExport
    
if __name__ == '__main__':
    d0 = datetime.datetime.now() #RUNDATETIME
    
    ##SETTINGS:::::
    nrDaysAgoFromNow = 0 #rundate! not treportdate, reportdate will be derived from this
    fileDir = r'\\svpzemmatp0001\Merit Order Export Files' #where are the simulation files situated
    locToPutSummaryFiles = r'I:\BU Portfolio Analytics\Market Analysis\Power\Models & Tools\Merit Order\Summary Outputs' 
    #locToPutSummaryFiles = r'I:\BU Portfolio Analytics\Market Analysis\Power\Models & Tools\Merit Order\Summary Outputs Parallel'
    reportUploadPath = r'\\svpzemmatp0001\Merit Order Export Files\ReportUpload'
    #r'D:\Merit Order Operational - Python\Python\Model Outputs\Summaries' #exports to this location, overwrite
    doRelevelFilesOnly = False #put to false if you want the whole base case range to be created, not just the relevel files (except for DB files)
    doDBFiles = False
    
    ##SETTINGS:::::
    
    ##Start::
    d0 = d0 + datetime.timedelta(days=-nrDaysAgoFromNow)
    checkDateLatest = d0.strftime('%Y%m%d')
    
    ##DETERMINE REPORTDATE::monday 3 days ago, other days= previous day    
    reportDate = (d0 + datetime.timedelta(days=-3)).strftime('%Y-%m-%d') if d0.weekday() == 0 else (d0 + datetime.timedelta(days=-1)).strftime('%Y-%m-%d')
    print('PRINT PRICE DATE: ' + reportDate)
    
    ##BASE CASE ONLY!! change this if you want the rest also to be rerun
    fileList = glob.glob(os.path.join(fileDir,'Daily_' + checkDateLatest + '*BASE CASE*'))
    startEnd = os.path.basename(fileList[0]).split("_")[3:5]
    formatFilesSims = "_".join(os.path.basename(fileList[0]).split("_")[:5])
    
    fileListNames = [formatFilesSims]
    print('NR scenarios: %d' % len(fileListNames))
    for f in fileListNames:
        outputFileName = f
        #outputFileName = 
        Tstart  = pd.Timestamp(startEnd[0])
        Tend    = pd.Timestamp(startEnd[1])
        if 'BASE' in f:
            sim_range = range(1,501)
        else:
            sim_range = range(1,9)
            continue
        fileDir2 = fileDir #r'\\svpzemmatp0001\Merit Order Export Files'
        
        relevelDate = pd.Timestamp(reportDate)
        Mod8DBExport.collectFiles(outputFileName, Tstart, Tend, sim_range, fileDir2, relevelDate,locToPutSummaryFiles, 
                     reportUploadPath, None, None, doStandardReports=True, doDBReports=doDBFiles, isProductionRun=False, 
                     doRelevelFilesOnly=doRelevelFilesOnly, doRemoveAfterCopy=False) 

    print('OVERALL TIME ALL REPORTS (%d): %s' % (len(fileListNames), datetime.datetime.now() - d0) )
    