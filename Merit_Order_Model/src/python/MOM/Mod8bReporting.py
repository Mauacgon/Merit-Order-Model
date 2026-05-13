# -*- coding: utf-8 -*-
import datetime
import os
import glob
import time
import multiprocessing
import pandas as pd
import numpy as np
import json
from pathlib import Path
# import logging
from MOM import Mod8DBExport
# from MOM.fileUtils import ImportFiles, ExportFiles

newline = '\n'
sDel = ";"
inputsFrom = None  # Values "CLOUD"/"LOCAL" being passed from Reporting.py notebook


# logger = logging.getLogger(__name__)

class Logger:
    def info(self, x):
        print(x)


logger = Logger()

stdPool = {'nBatches':1, 'maxPools': 50}

class ExportAsync():
    def __init__(self, outputFileName, oType, sim_range, Tstart, nDays, outputArray, load_by_output, DBExportPath, fileFormat, doRename):
        self.outputFileName = outputFileName
        self.oType = oType
        self.sim_range = sim_range
        self.Tstart = Tstart
        self.nDays = nDays
        self. outputArray = outputArray
        self.load_by_output = load_by_output
        self.DBExportPath = DBExportPath
        self.fileFormat = fileFormat
        self.doRename = doRename
        return

    def __call__(self, exportName):# *args, **kwargs):
        writing = time.time()

        sim_range = self.sim_range
        fileName = "%s_%s.csv" % (self.outputFileName[:len(self.outputFileName) - 18], exportName)
        oArray = self.outputArray[exportName]  # .copy()
        colNames = self.load_by_output[self.oType][exportName]['colNames']
        outputType = self.load_by_output[self.oType][exportName]['outputType']
        rangeDummyExport = eval(self.load_by_output[self.oType][exportName]['rangeDummyExport'])

        if exportName == "Calibration":
            nRows = min(self.nDays, 1 + (datetime.datetime.today() - self.Tstart).days) * 24
        else:
            nRows = len(oArray)

        t0 = time.time()
        output_sCSV = Mod8DBExport.createCSVExport(oArray, nRows, colNames, outputType, rangeDummyExport, self.Tstart)

        Mod8DBExport.ExportFiles(fileName, output_sCSV, self.DBExportPath,self.DBExportPath, doRename=self.doRename,
                                 fileType=self.fileFormat['writeFormat'], sep=';')

        t1 = round(time.time() - t0, 2)
        print(f'Elapsed time in writing {exportName} file: {str(t1)}s')
        return


# %%
def collectFiles(outputFileName, sim_range, fileDir, cloudLocation, DBExportPath, locReportUploaderDB, readSequential,
                 doStandardReports=True, doDBReports=True, doRename=None, poolSetup=stdPool, reportConfigPath=None):
    read_time = 0.0
    write_time = 0.0

    Mod8DBExport.maxPools = poolSetup.pop('maxPools', 50)
    Mod8DBExport.nBatches = poolSetup.pop('nBatches', 1)

    startDateString = outputFileName[len(outputFileName) - 17:len(outputFileName) - 9]
    endDateString = outputFileName[len(outputFileName) - 8:]
    Tstart = pd.Timestamp(startDateString)
    Tend = pd.Timestamp(endDateString)

    logger.info(
        'Collectfiles uses the following settings: \n>DBExportPath = %s\n>locReportUploaderDB = %s\n>reports = %s\n>dbReports = %s'
        % (DBExportPath, locReportUploaderDB, doStandardReports, doDBReports))

    nDays = (Tend - Tstart).days + 1
    if inputsFrom == "CLOUD" and (reportConfigPath is None):
        configJsonFile = open(os.path.join(cloudLocation, 'Inputdata/Config_Settings/MOM_REPORTING//ReportingConfig.json'))
            # r'/dbfs/mnt/silver/MOM/Prod_Base Case/Inputdata/Config_Settings/MOM_REPORTING/ReportingConfig.json')
    elif inputsFrom == "LOCAL" and (reportConfigPath is None):
        configJsonFile = open(os.path.join(os.path.dirname(__file__), 'Config', 'ReportingConfig.json'))
    else:
        configJsonFile = open(reportConfigPath)

    print('Loading json file: ' + configJsonFile.name)
    configJsonObject = json.load(configJsonFile)
    fileFormat = configJsonObject.pop('fileFormat', {'readFormat': 'csv', 'writeFormat': 'csv'})

    DBReports = ("DailyMonthlyReport", "MonthlyReport", "HourlyReport")
    DBtodo = dict()
    load_by_output = dict()

    # Building the dictionary that will drive the file loads, so we can avoid to read same file multiple times
    for exportName in configJsonObject.keys():
        mask1 = not (exportName in DBReports) and doStandardReports  # test for doStandardReports
        mask2 = (exportName in DBReports) and doDBReports  # test for doDBReports
        if mask1 or mask2:
            if configJsonObject[exportName]['outputType'] in load_by_output.keys():
                load_by_output[configJsonObject[exportName]['outputType']] = {
                    **load_by_output[configJsonObject[exportName]['outputType']],
                    **{exportName: configJsonObject[exportName]}}
            else:
                load_by_output[configJsonObject[exportName]['outputType']] = {exportName: configJsonObject[exportName]}

    pool = multiprocessing.get_context('spawn').Pool(processes=10)
    handler = lambda error: print(f'\n***********\nERRORin apply_async: {error}\nCHECK THE FUNCTION INPUTS WHEN USING apply_async\n***********\n', flush=True)
    _2loop = ('Hourly', 'Daily', 'AuctionResult', 'PriceCurves')
    for oType in _2loop:
        if oType in load_by_output.keys():

            sOutput = 'Output' if oType in ('Daily', 'Hourly') else ''
            goSequential = readSequential  # if oType == 'Hourly' else True

            reading = time.time()
            # Reading the source files
            if oType != "PriceCurves":
                outputArray, index = Mod8DBExport.createExportSummaryByResult(outputFileName, fileDir, oType,
                                                                              load_by_output[oType], sim_range,
                                                                              readSequential=goSequential,
                                                                              standardOutput=sOutput,
                                                                              fileType=fileFormat['readFormat'])
            else:
                outputArray, index = Mod8DBExport.getPriceCurves(outputFileName, fileDir, load_by_output[oType],
                                                                 standardOutput=sOutput,
                                                                 fileType=fileFormat['readFormat'])

            # Fixing the WindModelInputs colNames if necessary
            if 'WindModelInputs' in outputArray.keys():
                load_by_output[oType]['WindModelInputs']['colNames'] = [w.replace('_WSM', '') for w in load_by_output[oType]['WindModelInputs']['colNames']]

            # Poping the doDBReports if they are in outputArray for further use
            DBcheck = list(set(outputArray.keys()) & set(DBReports))
            DBcheck = DBcheck.pop() if DBcheck else False
            if DBcheck:
                DBtodo[DBcheck] = {'config': load_by_output[oType][DBcheck], 'index': index, 'data': outputArray.pop(DBcheck)}

            read_time += time.time() - reading

            writing = time.time()
            # Do standards here using apply_async
            STDRep = ExportAsync(outputFileName, oType, sim_range, Tstart, nDays, outputArray, load_by_output, DBExportPath, fileFormat, doRename)
            for exportName in outputArray.keys():
                pool.apply_async(STDRep, args=(exportName,), error_callback=handler)
                # STDRep(exportName)
                write_time += time.time() - writing

    # Do DBReport if set to True; Uses apply_async
    if DBReports:
        writing = time.time()
        # Mod8DBExport.createReportMonthlyInfo(outputFileName, DBtodo, DBExportPath, locReportUploaderDB, fileFormat['writeFormat'])
        args = (outputFileName, DBtodo, DBExportPath, locReportUploaderDB, fileFormat['writeFormat'])
        pool.apply_async(Mod8DBExport.createReportMonthlyInfo, args=args, error_callback=handler)
        write_time += time.time() - writing

    configJsonFile.close()

    pool.close()    # close the thread pool
    pool.join()     # wait for all tasks to finish

    return dict(zip(['read_time', 'write_time'], [read_time, write_time]))


# %%
def CallRemit(nSims, cloudLocation, fileDir, scenarioName):
    # specifying the location of the hourly and daily files of the Scenario REMIT and Scenario BC..
    RemitSummaryloc = os.path.join(cloudLocation, fileDir, 'Summary Outputs')
    BCSummaryloc = RemitSummaryloc.replace(scenarioName, 'Scenario BC')

    nrunDaysAgo = 0  # positive number for past!
    runDate = (datetime.datetime.now() + datetime.timedelta(days=-nrunDaysAgo))
    rundateS = runDate.strftime('%Y%m%d')
    startDate = datetime.datetime(runDate.year, runDate.month, 1)
    startDateS = startDate.strftime('%Y-%m-%d')

    # Appending the location of the hourly file into the listOfFiles list...
    listOfFiles = []
    Hourly_Remit = [file for file in os.listdir(RemitSummaryloc) if 'Hourly.csv' in file]
    Hourly_BC = [file for file in os.listdir(BCSummaryloc) if 'Hourly.csv' in file]
    listOfFiles.append(RemitSummaryloc + '/' + Hourly_Remit[0])
    listOfFiles.append(BCSummaryloc + '/' + Hourly_BC[0])

    for f in listOfFiles:
        colNames = ['VALUEDATETIME']
        for S in range(1, nSims + 1):
            colNames += ["POWERPRICES_NL_Sim_%d" % S]
        # data = pd.read_csv(f, sep=';', usecols=colNames)
        data = Mod8DBExport.ImportFiles(f, sep=';', usecols=colNames).to_pandas()
        dataN = data.loc[data['VALUEDATETIME'] > startDateS, :]
        dataN.pop('VALUEDATETIME')
        if f[-22:] == 'SCENARIO BC_Hourly.csv': refferenceData = np.array(dataN.values, dtype=float)
        if f[-25:] == 'SCENARIO REMIT_Hourly.csv': remitData = np.array(dataN.values, dtype=float)

        try:
            remitExport = np.zeros((remitData.shape[0], remitData.shape[1], 1), dtype=float)
            remitExport[:, :, 0] = remitData - refferenceData

            colNames = []
            basePeak = ["BASE", "PEAK"]
            for bp in basePeak:
                for S in range(1, nSims + 1):
                    colNames += ["%sPOWERPRICES_NL_Sim_%d" % (bp, S)]

            nDays = int(round(len(remitData) / 24, 0))
            remitExportDaily = np.zeros((nDays, len(colNames), 1), dtype=float)
            for D in range(nDays):
                for S in range(nSims):
                    remitExportDaily[D, S, 0] = np.average(remitExport[D * 24:(D + 1) * 24, S, 0])
                    remitExportDaily[D, S + nSims, 0] = np.average(remitExport[D * 24 + 8:(D + 1) * 24 - 4, S, 0])

            output_sCSV = Mod8DBExport.createCSVExport(remitExportDaily, len(remitExportDaily), colNames, "Daily",
                                                       range(1, 2), startDate, useSimID=False)

            fbase = os.path.basename(f)
            fbase = fbase[:14] + '_REMIT_Delta_Daily.csv'
            Mod8DBExport.ExportFiles(fbase, output_sCSV, RemitSummaryloc, RemitSummaryloc, None, fileType='csv', sep=';')
            '''
            ## CLEAN UP FOLDERS:    
            for root, dirs, files in os.walk(fileDir):
                for file in files:
                    os.remove(os.path.join(root, file))
            '''
        except:
            print('No remit export created')

    return


def Create_Coal_Monthly(cloudLocation, fileDir, scenarioName):
    import polars as pl  # this is the only function to explicitly use Polars in this file

    # Getting the output file format
    if inputsFrom == "CLOUD":
        configJsonFile = open(os.path.join(cloudLocation, 'Inputdata/Config_Settings/MOM_REPORTING/ReportingConfig.json'))
    elif inputsFrom == "LOCAL":
        configJsonFile = open(os.path.join(os.path.dirname(__file__), 'Config', 'ReportingConfig.json'))
    print('Loading json file: ' + configJsonFile.name)
    configJsonObject = json.load(configJsonFile)
    fileFormat = configJsonObject.pop('fileFormat', {'readFormat': 'csv', 'writeFormat': 'csv'})

    summary_outputs = os.path.join(cloudLocation, fileDir, 'Summary Outputs')
    files_summaryoutput = [file for file in os.listdir(summary_outputs) if '_BASE CASE_MonthlyOutput' in file]
    try:
        # df_monthly = pd.read_csv(summary_outputs + '/' + files_summaryoutput[0], delimiter = ';')
        # df_monthly.VALUEDATETIME = pd.to_datetime(df_monthly.VALUEDATETIME, format = '%Y-%m-%d %H:%M')
        df_monthly = Mod8DBExport.ImportFiles(summary_outputs + '/' + files_summaryoutput[0], sep=';').select(
            ['VALUEDATETIME', 'FUEL_USE_NLCOAL'])
        df_monthly = df_monthly.with_columns(pl.col('VALUEDATETIME').str.strptime(pl.Date, '%Y-%m-%d %H:%M'))

        # df_monthly.index = df_monthly.VALUEDATETIME
        df_monthly = df_monthly.groupby('VALUEDATETIME').mean()
        # df_monthly.reset_index(drop = True)

        # df_monthly.to_csv(summary_outputs + '/Average_monthlyoutput.csv', columns = ['FUEL_USE_NLCOAL'])
        Mod8DBExport.ExportFiles(summary_outputs + '/Average_monthlyoutput.csv', df_monthly,
                                 fileType=fileFormat['writeFormat'])

    except:
        print('No coal generation file created')

    return

