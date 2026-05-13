# -*- coding: utf-8 -*-
import datetime, time
import os

import MOM.ModReleveling as ModReleveling
import numpy, pandas, multiprocessing
from dateutil.relativedelta import relativedelta
from MOM.DateTimeHelper import excelEpoch
from MOM.fileUtils import ExportFiles, ImportFiles, _fileFormat
from MOM import log
#import logging
import shutil
import glob

#######################################
# Import for file read/write functions
from io import StringIO
from mat4py import loadmat, savemat

newline = '\n'
sDel=";"
stdFileType = {'o': 'parquet', 'o': 'csv'}

maxPools = 50
nBatches = 1

# try:
#     multiprocessing.set_start_method("spawn")
# except:
#     print('Tried to set_start_method("spawn"), but did not work')
#     pass

# worker process initialization
def init_worker(arg_queue):
    # define global variable for each worker
    global queue
    # store queue in global argument
    queue = arg_queue

#logger = logging.getLogger(__name__)

class Logger:
    def info(self,x):
        print(x)

logger = Logger()


def createReportMonthlyInfo(outputFileName, MOMresult, summariesPath, uploadLoc, fileType='csv'):
    iterator = ['DAILY', 'HOURLY', 'PRICECURVES']
    dailyDF = []
    hourlyDF = []
    priceCurvesDF = []
    dailyDF_Hourly = []
    hourlyDF_Hourly = []
    strategic = 'strategic' in summariesPath.lower()

    for exportName in MOMresult.keys():

        config = MOMresult[exportName]['config']
        index = MOMresult[exportName]['index']
        MOMresultArray = MOMresult[exportName]['data']

        if config['outputType'].lower() != 'pricecurves':
            RunDataAsIs = False
            dateTimeIndexFormat = '%Y-%m-%d %H:%M'

            outputArray, outputArrayHourly = createExportSummaryMonthly(outputFileName, MOMresultArray, index, config,
                                                                        dateTimeIndexFormat=dateTimeIndexFormat,
                                                                        strategic=strategic)
        else:
            print('PRICECURVES READ')
            RunDataAsIs = True
            dateTimeIndexFormat = '%d-%m-%Y'
            dateTimeIndex = pandas.to_datetime(index, format=dateTimeIndexFormat)
            outputArray = pandas.DataFrame(data=MOMresultArray, index=dateTimeIndex, columns=MOMresult[exportName]['config']['colNames'])

        if config['outputType'].upper() == 'DAILY':
            dailyDF = outputArray  # save the daily report
            dailyDF_Hourly = outputArrayHourly

        elif config['outputType'].upper() == 'HOURLY':
            ###Add mth to the desired columns, skip the following:
            for ii in range(2):  # iteratition for monthly, then hourly data info
                if ii == 0:
                    arr = outputArray
                else:
                    arr = outputArrayHourly

                if ii == 0:
                    hourlyDF = arr
                else:
                    hourlyDF_Hourly = arr
        else:
            priceCurvesDF = outputArray
            # print(priceCurvesDF)


    print('Done in building data!')
    _toLoop = set(['MonthlyReport', 'HourlyReport']) & set(MOMresult.keys())
    for exportName in _toLoop:
        fileName = "%s_%s.csv" % (outputFileName, exportName)
        if exportName.lower() == 'monthlyreport':
            ##MONTHLY
            outputArrayAll = pandas.concat([hourlyDF, dailyDF], axis=1)  # outer join
            # outputArrayAll = pandas.concat([outputArrayAll, priceCurvesDF], axis=1, join='outer')  # drop all the prices that are not inside the simulation range
            outputArrayAll = outputArrayAll.merge(priceCurvesDF, left_index=True, right_index=True, how='left')
            dropCols = 'POWER_TO_GAS|NON_Fosil|NON_FOSIL'

            # outputArrayAll.iloc[:,:-1]
        elif exportName.lower() == 'hourlyreport':
            ##HOURLY
            outputArrayAll = pandas.concat([hourlyDF_Hourly, dailyDF_Hourly], axis=1)  # outer join
            dropCols = 'POWER_TO_GAS|NON_Fosil|NON_FOSIL'
        else:
            print('Error in building DB Report. Check inputs!')
            return

        ##Columns not to add _mth to
        arr = outputArrayAll
        columnsList = arr.columns.str.contains(
            'Marginal|POWERPRICES|IDPRICES|CAP|POWERCURVE|CURVE|EXO_FLOWS|NON_FOSIL|POWER_TO_GAS')  # case sensitive
        headers = arr.columns.tolist()
        if exportName.lower() == 'monthlyreport':
            headers = [s + '_Mth' if z else s for s, z in zip(arr.columns, ~columnsList)]
        headers = [s.replace('_SE', '_SW').replace('_ES', '_SP').replace('_PT', '_PR') for s in headers]
        headers = [s.replace('DESE', 'DESW').replace('SEDK', 'SWDK').replace('SEFI', 'SWFI').replace('NOSE', 'NOSW')
                   .replace('FRES', 'FRSP').replace('PLSE', 'PLSW').replace('ESPT', 'SPPR') for s in headers]
        arr.columns = headers

        ##dROP columns from the report to match DB
        colIdx = outputArrayAll.columns.str.contains(dropCols)
        # colNames = outputArrayAll.columns.tolist()
        colNamesToDrop = outputArrayAll.columns[colIdx]
        outputArrayAll.drop(columns=colNamesToDrop, inplace=True)  # drop these columns as they are not fit to be in the db

        # outputArray.drop(columns=['NL_NON_Fosil_Mth','NL_POWER_TO_GAS_Mth'],inplace=True) #drop these columns as they are not fit to be in the db
        fileToCreate = os.path.join(summariesPath, fileName)
        # outputArrayAll.to_csv(fileToCreate, sep=';',decimal=',',index_label='VALUEDATETIME',float_format='%.4f')
        # outputArrayAll.to_csv(fileToCreate, sep=';',decimal=',',index_label='VALUEDATETIME',float_format='%.4f')
        # outputArrayAll = polars.from_pandas(outputArrayAll.reset_index(names='VALUEDATETIME'))

        # Adjusting to PowerBI format
        if exportName.lower() == 'monthlyreport':
            outputArrayAll.index = outputArrayAll.index.strftime('%Y-%m-%d')
        else:
            outputArrayAll.index = outputArrayAll.index.strftime('%Y-%m-%d %H:%M:%S')

        outputArrayAll.index.name = 'VALUEDATETIME'
        outputArrayAll = outputArrayAll.apply(lambda x: x.round(4).astype(str).str.replace('.',','))

        ExportFiles(fileName, outputArrayAll.reset_index(), summariesPath, summariesPath, moveFile=False,
                    fileType=fileType, sep=';')
        # outputArrayAll = outputArrayAll.reset_index(names='VALUEDATETIME')
        # ExportFiles(fileName, outputArrayAll, summariesPath, summariesPath, moveFile=False,
        #             fileType=fileType, sep=';', float_format='%.4f')

        print('---EXPORTED FILE TO: ', fileToCreate)
        if summariesPath != uploadLoc:
            print('Copied to: %s' % uploadLoc)
            shutil.copy(fileToCreate, uploadLoc)  # copy to db upload folder

    return


#%%
def createAveragesAfterRun(outputFileName, sim_range, fileDir, Tstart,DBExportPath, ExportfileType='csv'):
    
    outputType = ['Daily', 'Hourly', 'Monthly']
    standardOutput='Output'
    for i in outputType:
        fileName            = "%s_%s%s%d.csv" % (outputFileName,i, standardOutput, 1)
        fullFileName        = os.path.join(fileDir, fileName)
        # df                  = pandas.read_csv(fullFileName, delimiter = ';', decimal=',')
        df                  = ImportFiles(fullFileName, sep = ';', decimal=',')
        colNames            = list(df.columns)
        nRows               = df.height
        outputArray         = createExportSummary(outputFileName, sim_range, fileDir, i, colNames[1:], nRows,True)            
        fileName            = "%s_%sAverage.csv" % (outputFileName,i)
        output_sCSV         = createCSVExport(outputArray, nRows, colNames[1:], i, range(1, 2), Tstart, False)     
        ExportFiles(fileName,output_sCSV,DBExportPath,fileDir, fileType=ExportfileType, sep=';')
		

#%% 
def addHourlyErrors(outputArray, errorsDir, nSims, Tstart, Tend):
    # hourlyErrors        = pandas.read_csv(errorsDir, delimiter = ';', decimal=',', dayfirst = True)
    hourlyErrors        = ImportFiles(errorsDir, sep= ';', decimal=',').to_pandas()
    hourlyErrors ['VALUEDATETIME'] = pandas.to_datetime(hourlyErrors['VALUEDATETIME'], format='%d-%m-%Y', errors='coerce')
    hourlyErrors        = hourlyErrors.set_index(hourlyErrors['VALUEDATETIME'], drop = False)
    
    if hourlyErrors['VALUEDATETIME'].iloc[0] > Tstart or hourlyErrors['VALUEDATETIME'].iloc[-1] < Tend:
        print('Hourly error dataset has does not has the full range.')
        return outputArray, False
        
    colToKeep           = ['Sim_' + str((S+1)) for S in range(nSims)]
    errors              = numpy.array(hourlyErrors.loc[Tstart:Tend][colToKeep])
    averagePrices       = numpy.zeros(len(outputArray), dtype=numpy.float64)
    for i in range(len(outputArray)):
        averagePrices[i]    =numpy.average(outputArray[i,:])
    outputArray[:,0,:]    *= errors
    for i in range(len(outputArray)):
        averagePrices[i]    =numpy.average(outputArray[i,:])/averagePrices[i]
    for S in range(nSims):
        outputArray[:,0,S]    /= averagePrices
    
    return outputArray, True

#%% Create monthly averages
def createMonthlyExport(outputFileName, summaryFileName, sim_range, fileDir, dateTimeIndexFormat='%Y-%m-%d %H:%M'):    
   fileName         =  "%s_%s%s%d.csv" % (outputFileName,'Hourly', 'Output', 1)
   # data             = pandas.read_csv(os.path.join(fileDir, fileName), delimiter = ';', decimal=',', usecols = None)
   data             = ImportFiles(os.path.join(fileDir, fileName), sep = ';', decimal=',', usecols=None)
   data             = data.loc[:,~data.columns.str.contains('_ID')] #drop the ID columns
   data             = data.loc[:,~data.columns.str.contains('LOC_')] #drop the LOC columns 
   colNames         = data.columns[2:] #DROP valuedatetime + simulationid
   dateTimeIndex    = pandas.to_datetime(data.iloc[:,0], format=dateTimeIndexFormat)

# Collect the hourly data
   outputArray = createExportSummary(outputFileName, sim_range, fileDir, "Hourly", colNames,len(data),True) 
   
# Define the year and month of each row   
   Y                = dateTimeIndex.dt.year
   M                = dateTimeIndex.dt.month
   YM               = Y * 100 + M
   uniqueYM         = YM.unique()
   dateTimeIndexM   = pandas.to_datetime(uniqueYM, format='%Y%m')
   
   idxM            = -1
   outputArrayM    = numpy.zeros((len(YM.unique()), len(colNames))) #all values on monthly level
   monthlyData     = pandas.DataFrame(data=outputArrayM,index=dateTimeIndexM,columns=colNames)

   for ym in uniqueYM:
        idx = YM == ym
        idxM += 1
        if idx.any():
            monthlyData.loc[dateTimeIndexM[idxM],colNames.tolist()] = numpy.mean(outputArray[idx, :, :], axis=(0,2)) #average over all the hours in the simulations
            
   fileName         = "%s_%s.csv" % (outputFileName, 'MonthlyAverage')
   fileToCreate     = os.path.join(summaryFileName,fileName)
   monthlyData.to_csv(fileToCreate, sep=';',decimal=',',index_label='VALUEDATETIME',float_format='%.2f')

#%%
def createExportSummaryMonthly(outputFileName, outputArray, index, config, dateTimeIndexFormat='%Y-%m-%d %H:%M', strategic=False):
    t0 = datetime.datetime.now()

    # CURRENT DATETIME:
    tmpDate = outputFileName.split('_')[1]
    d0 = datetime.datetime.strptime(tmpDate, '%Y%m%d%M%S')
    d0 = datetime.datetime(d0.year, d0.month, d0.day)

    dateTimeIndex = pandas.to_datetime([x.strip() for x in index], format=dateTimeIndexFormat)

    Y = dateTimeIndex.year
    M = dateTimeIndex.month
    YM = Y * 100 + M

    colNames = config['colNames']
    doHourly = False
    if 'Hourly' in config['outputType']:
        doHourly = True
        DOW = dateTimeIndex.dayofweek  # 0=Monday, 6 = sunday
        H = dateTimeIndex.hour
        isPeak = DOW.isin(range(5)) & H.isin(range(8, 20))

        marginalFuelList = ['Uranium', 'Coal', 'Lignite', 'Peat', 'Gas', 'BFREFGAS',
                            'Gasoil', 'HSFO', 'LSFO', 'biomass', 'wastebio', 'demandresponse', 'lossofload',
                            'curtailment']
        MAX_MARGINAL_FUELS = len(marginalFuelList)
        base_p_op = ['Base', 'Peak', 'OffPeak']
        percentiles_to_show = [10, 25, 75, 90]
        percentiles_countries = ['NL', 'DE', 'FR', 'BE']  # make sure the order is correct nl,de,fr,be

    outputArrayM = numpy.zeros((len(YM.unique()), len(colNames)))  # all values on monthly level
    ##Summary per value:
    outputArraH = numpy.mean(outputArray, axis=(2))  # over simulations

    hourlyData = pandas.DataFrame(data=[], index=dateTimeIndex, columns=colNames)

    if not strategic:
        indxHourly = (hourlyData.index >= d0 - datetime.timedelta(weeks=2)) & (hourlyData.index <= d0 + datetime.timedelta(weeks=13))
    else:
        indxHourly = (hourlyData.index >= d0 - datetime.timedelta(weeks=2))

    hourlyData = hourlyData[indxHourly]
    outputArraH = outputArraH[indxHourly, :]

    hourlyData = pandas.DataFrame(data=outputArraH, index=hourlyData.index, columns=colNames)  # overwrite
    colNames2 = hourlyData.columns

    if not doHourly:
        hourlyData = hourlyData.resample('H').ffill()
        hourlyData = hourlyData[:-1]  # remove last hour entry, because that one is not ffilled
    else:
        originalColumns = hourlyData.columns
        hourlyData['PEAK'] = isPeak[indxHourly].astype(int)
        outputArrayPowerCols = outputArray[indxHourly, :, :]
        for c in percentiles_countries:
            idxColsPower = originalColumns.str.contains('POWERPRICES_%s' % c)
            prctlCols = ['POWERPRICES_' + c + '_PCTL' + str(s) for s in percentiles_to_show]
            hourlyData = hourlyData.reindex(columns=set(hourlyData.columns.tolist() + prctlCols))
            hourlyData.loc[:, prctlCols] = (numpy.percentile(outputArrayPowerCols[:, idxColsPower, :], percentiles_to_show, axis=2))

        hourlyData = hourlyData[:-1]
        # hourlyData['YEAR'] = hourlyData.index.year
        # hourlyData['MONTH'] = hourlyData.index.month

    ##MONTHLY
    sim_range = len(config['rangeDummy'])
    uniqueYM = YM.unique()
    dateTimeIndexM = pandas.to_datetime(uniqueYM, format='%Y%m')
    idxM = -1
    t1 = datetime.datetime.now()
    monthlyData = pandas.DataFrame(data=outputArrayM, index=dateTimeIndexM, columns=colNames)
    for ym in uniqueYM:
        idx = YM == ym
        idxM += 1

        if idx.any():
            if not doHourly:
                monthlyData.loc[dateTimeIndexM[idxM], colNames] = numpy.mean(outputArray[idx, :, :], axis=(
                0, 2))  # average over all the hours in the simulations
            else:
                monthlyData.loc[dateTimeIndexM[idxM], colNames] = numpy.mean(outputArray[idx, :, :], axis=(
                0, 2))  # average over all the hours in the simulations

                ###Count the marginal fuels:
                for bpop in base_p_op:
                    if bpop in base_p_op[1]:
                        idxUsed = idx & isPeak
                    elif bpop in base_p_op[2]:
                        idxUsed = idx & ~isPeak
                    else:
                        idxUsed = idx

                    ###MARGINAL FUELS
                    colIdx = colNames2.str.contains('MARGINAL')
                    colNamesMarginal = colNames2[colIdx]
                    if ym == uniqueYM[-1]:
                        monthlyData.drop(columns=colNamesMarginal, inplace=True, errors='ignore')
                    workA = outputArray[idxUsed, :, :][:, colIdx, :]  # todo: can be quicker
                    nrSimHours = sim_range*sum(idxUsed) # max(sim_range) * sum(idxUsed)
                    for c in range(len(colNamesMarginal)):
                        for mgf in range(1, 1 + MAX_MARGINAL_FUELS):
                            countryCode = colNamesMarginal[c][:2]
                            colName = 'Marginal_%s_%s_%s' % (marginalFuelList[mgf - 1], countryCode, bpop)
                            monthlyData.loc[dateTimeIndexM[idxM], colName] = numpy.sum(workA[:, c, :] == mgf) / nrSimHours

                    ###PRICES
                    colIdx = colNames2.str.contains('POWERPRICES|IDPRICES')
                    colNamesPower = colNames2[colIdx]
                    if ym == uniqueYM[-1]:
                        monthlyData.drop(columns=colNamesPower, inplace=True, errors='ignore')
                    workA = outputArray[idxUsed, :, :][:, colIdx, :]  # todo: can be quicker
                    for c in range(len(colNamesPower)):
                        headerInfo = colNamesPower[c].split('_')
                        headerTag = headerInfo[0]
                        countryCode = headerInfo[1]

                        colName = '%s_%s_%s' % (headerTag, bpop, countryCode)
                        monthlyData.loc[dateTimeIndexM[idxM], colName] = numpy.mean(workA[:, c, :])

                        if (headerTag != 'IDPRICES') and countryCode in percentiles_countries:
                            prctlCols = [colName + '_PCTL' + str(s) for s in percentiles_to_show]
                            if any(set(prctlCols).difference(set(monthlyData.columns))):
                                monthlyData = monthlyData.reindex(columns=set(monthlyData.columns.tolist() + prctlCols))

                            monthlyData.loc[dateTimeIndexM[idxM], prctlCols] = numpy.percentile(
                                numpy.mean(workA[:, c, :], axis=0), percentiles_to_show)

    outputType = config['outputType']
    print('Report time for %s files: overall: %s, reading: %s, reporting: %s'
          % (outputType, datetime.datetime.now() - t0, t1 - t0, datetime.datetime.now() - t1))

    return monthlyData, hourlyData


# worker process initialization
def init_worker(arg_queue):
    # define global variable for each worker
    global queue
    # store queue in global argument
    queue = arg_queue

class summaryClass():
    '''The summaryClass is used to collect data from Merit Order Model (MOM) outputs. It should be instantiated with basic
    parameters that are used in "loop" function to load and process de MOM outputs.'''
    index = None
    def __init__(self, config: dict, sim_range, range_to_go, fileType, fileDir, outputFileName, outputType, standardOutput):
        self.fileDir = fileDir
        self.outputFileName = outputFileName
        self.outputType = outputType
        self.standardOutput = standardOutput
        self.range_to_go = range_to_go
        self.config = config
        self.fileType = fileType

        colNames = list()
        # initializes the config file, used in the loop
        for exportName in self.config.keys():
            self.config[exportName]['calculateAverage'] = eval(self.config[exportName]['calculateAverage'])
            if type(self.config[exportName]['colNames']).__name__ == 'list':
                self.config[exportName]['colNames'] = self.config[exportName]['colNames']
                self.config[exportName]['nCols'] = len(self.config[exportName]['colNames'])
            else:
                self.config[exportName]['colNames'] = eval( self.config[exportName]['colNames'])
                self.config[exportName]['nCols'] = None

            if (self.config[exportName]['nCols'] is None) or (colNames is None):
                colNames = None
            else:
                colNames += self.config[exportName]['colNames']

            # self.config[exportName]['rangeDummy'] = len(eval(self.config[exportName]['rangeDummy']))
            self.config[exportName]['rangeDummy'] = eval(self.config[exportName]['rangeDummy'])
            if self.config[exportName]['calculateAverage']:
                self.config[exportName]['nSims'] = len(self.config[exportName]['rangeDummy'])
            else:
                self.config[exportName]['nSims'] = 1

        self.colName2fetch = colNames if colNames is None else ['VALUEDATETIME'] + numpy.unique(colNames).tolist()

        return

    def loop(self, S):
        ''''The function loop loads the simulation S and creates a dictionary outputArray with all reports in
        config.keys(). With this function, the outputType resuled from MOM is loaded and processed only once.'''
        if S == 0:
            fileName = "%s_%s%s.csv" % (self.outputFileName, self.outputType, self.standardOutput)
        else:
            fileName = "%s_%s%s%d.csv" % (self.outputFileName, self.outputType, self.standardOutput, S)
        fullFileName = os.path.join(self.fileDir, fileName)

        dataS = ImportFiles(fullFileName, fileType=self.fileType, sep=';', decimal=',', columns=self.colName2fetch)
        dataS = dataS.drop([x for x in dataS.columns if x.lower().__contains__('simulation')]) #, axis=1)
        if S == self.range_to_go[0]:
            self.index = dataS['VALUEDATETIME'].to_list()

        outputArray = dict.fromkeys(self.config.keys(), None)

        # initialize the variables when passing in the loop for the very fist time
        for exportName in self.config.keys():
            mask = exportName in ('DailyMonthlyReport', 'MonthlyReport', 'HourlyReport') and (self.config[exportName]['colNames'] is None) and (S == self.range_to_go[0])
            if mask:
                self.config[exportName]['colNames'] = [x for x in dataS.columns[1:] if not(x.__contains__('_ID'))]
                self.config[exportName]['nCols'] = len(self.config[exportName]['colNames'])

            cols = self.config[exportName]['colNames']
            nSims = self.config[exportName]['nSims']
            if isinstance(cols, str):
                outputArray[exportName] = numpy.array(dataS[:,1:].to_numpy(), dtype=numpy.float32) / nSims
                # outputArray[exportName] = numpy.array(dataS.iloc[:,1:].to_numpy(), dtype=numpy.float32) / nSims
            else:
                outputArray[exportName] = numpy.array(dataS.select(cols).to_numpy(), dtype=numpy.float32) / nSims
                # outputArray[exportName] = numpy.array(dataS.loc[:, cols].to_numpy(), dtype=numpy.float32) / nSims

        print(fileName.replace('csv', _fileFormat[self.fileType.lower()]))

        return outputArray

    def ploop(self, S):
        # queue.put((S, self.loop(S))
        # return
        return (S, self.loop(S))


def getPriceCurves(outputFileName, fileDir, config, standardOutput='Output', fileType='csv'):
    outputType = 'PriceCurves'
    sim_range = eval(config['HourlyReport']['rangeDummy'])
    c = summaryClass(config, sim_range, sim_range, fileType, fileDir, outputFileName, outputType, standardOutput)
    outputArray = c.loop(0)
    return outputArray, c.index

def createExportSummaryByResult(outputFileName, fileDir, outputType, config, sim_range,
                                readSequential=True, standardOutput='Output', fileType='csv'):

    # set the base name of the file to be read
    if outputType != 'PriceCurves':
        range_to_go = sim_range
    else:
        range_to_go = eval(config['HourlyReport']['rangeDummy'])

    # instantiating the summaryClass to use in the loop
    c = summaryClass(config, sim_range, range_to_go, fileType, fileDir, outputFileName, outputType, standardOutput)

    # initializing variables
    outputArray = dict.fromkeys(config.keys(), None)

    def joinSim(S, infoPerSim):
        for exportName in config.keys():
            data = infoPerSim[exportName]

            # In the first loop, the outputArray must be defined
            if S == range_to_go[0]:
                if config[exportName]['calculateAverage']:
                    outputArray[exportName] = numpy.zeros(data.shape + (1,), dtype=numpy.float32)
                else:
                    outputArray[exportName] = numpy.zeros(data.shape + (len(sim_range),), dtype=numpy.float32)

            layer = (S - range_to_go[0]) * (1 - config[exportName]['calculateAverage'])
            outputArray[exportName][:, :, layer] += data

    t0 = time.time()
    if readSequential:
        for S in range_to_go:
            infoPerSim =  c.loop(S) # Get data for simulation S
            joinSim(S, infoPerSim)  # Join in the master dict

    else:
        #parralel function call to load the files
        cpuCount = os.cpu_count()
        print("Total Number of CPUs:", cpuCount)
        numOfProcesses = min(maxPools, cpuCount-1)
        print("Number of CPUs being used :", numOfProcesses)
        range_to_go2 = range(min(range_to_go) + 1, max(range_to_go) + 1)

        S = range_to_go[0] # run the first file to allocate the memory
        infoPerSim = c.loop(S)
        joinSim(S, infoPerSim)

        # run parallel loop in chunks to manage memory
        if range_to_go2:
            # Defining number/size of the batches
            # b, e = divmod(len(range_to_go2), numOfProcesses * 4)
            # if e: b += 1
            b = nBatches # use 1 to run only one batch
            batches = numpy.array_split(range_to_go2, b) if b>1 else [range_to_go2]

            print(f'Reading the {c.outputType}{c.standardOutput} remaining files in parallel processes.')
            print(f'Batches to loop: {b}')

            # getting the results in batches
            with multiprocessing.get_context('spawn').Pool(processes=numOfProcesses) as pool:
                j = 0
                for batch in batches:
                    infoPerSimAsList = pool.map(c.loop, batch)  # Get data for simulation S in parallel loop
                    for k in range(len(batch)):
                        joinSim(batch[k], infoPerSimAsList[k])  # Join simulation S in the master dict
                    # b, e = divmod(len(batch), numOfProcesses*4)
                    # if e: b += 1
                    # infoPerSimAsList = pool.imap_unordered(c.ploop, batch, chunksize=max(b,1))
                    # for _ in batch:
                    #     S, infoPerSim = infoPerSimAsList.__next__()
                    #     joinSim(S, infoPerSim)

                    j+=1
                    print(f'Batch {str(j)} of {c.outputType}{c.standardOutput} done.')

        # if range_to_go2:
        #     queue = multiprocessing.Queue(len(range_to_go2))
        #     # queue = multiprocessing.SimpleQueue()
        #     with multiprocessing.get_context('spawn').Pool(processes=numOfProcesses, initializer=init_worker, initargs=(queue,)) as pool:
        #         b, e = divmod(len(range_to_go2), numOfProcesses)
        #         if e: b += 1
        #         _ = pool.imap_unordered(c.ploop, range_to_go2, chunksize=max(b,1))  # Get data for simulation S in parallel loop
        #         # _ = pool.map_async(c.ploop, range_to_go2)  # Get data for simulation S in parallel loop
        #         Smax = 0
        #         while Smax < range_to_go2[-1]:
        #             S, infoPerSim = queue.get()
        #             joinSim(S, infoPerSim)
        #             print(f'{c.outputType}{c.standardOutput}{str(S)} done.')
        #             if S>Smax:
        #                 Smax = S

    t1 = round(time.time() - t0, 2)
    print(f'Elapsed time in reading {c.outputType}{c.standardOutput} files: {str(t1)}s')

    return outputArray, c.index


#%%
def createExportSummary(outputFileName, sim_range, fileDir, outputType, colNames,nRows,calculateAverage, readSequential = True, standardOutput='Output', fileType='csv'):
    
    if outputType == "AuctionResult": 
        standardOutput = ""
    if sim_range[0] == 0:  fileName = "%s_%s%s.csv" % (outputFileName,outputType, standardOutput)
    else:                  fileName = "%s_%s%s%d.csv" % (outputFileName,outputType, standardOutput, sim_range[0])

    data = ImportFiles(os.path.join(fileDir, fileName), fileType=fileType, sep=';', columns=colNames)
    nRows = data.shape[0]

    if calculateAverage:
        nSims               = len(sim_range)
        outputArray         = numpy.zeros((nRows,len(colNames),1), dtype=numpy.float64)
    else:
        nSims               = 1
        outputArray         = numpy.zeros((nRows,len(colNames),len(sim_range)), dtype=numpy.float64)

    if readSequential:
        for S in sim_range:
            if S == 0:
                fileName            = "%s_%s%s.csv" % (outputFileName,outputType, standardOutput)
            else:
                fileName            = "%s_%s%s%d.csv" % (outputFileName,outputType, standardOutput, S)
            fullFileName        = os.path.join(fileDir, fileName)

            dataS = ImportFiles(fullFileName, fileType=fileType, sep=';', decimal=',', columns=colNames).to_numpy()
            outputArray[:, :, (S - sim_range[0]) * (1 - calculateAverage)] += numpy.array(dataS, dtype=numpy.float32)/nSims

            print(fileName)

    else:
        #Prepare the input
        inputs = []   
        for S in sim_range:
            if S == 0:
                fileName            = "%s_%s%s.csv" % (outputFileName,outputType, standardOutput)
            else:
                fileName            = "%s_%s%s%d.csv" % (outputFileName,outputType, standardOutput, S)
            fullFileName        = os.path.join(fileDir, fileName)
            inputs.append((fullFileName, colNames, fileType))
        #parralel function call to load the files
        cpuCount = os.cpu_count()
        print("Total Number of CPUs:",cpuCount)
        numOfProcesses = min(maxPools, cpuCount-1)
        print("Number of CPUs being used :",numOfProcesses)
        with multiprocessing.Pool(processes=numOfProcesses) as pool:
            infoPerSimAsList = pool.starmap(simResults, inputs)

        # exe = ProcessPoolExecutor(max_workers=numOfProcesses)
        # # items  = [executor.submit(simResults, *j) for j in inputs]
        # # infoPerSimAsList = [item.result() for item in items]
        # infoPerSimAsList = [exe.submit(simResults, *j).result(timeout=None) for j in inputs]

        for S in sim_range:
            outputArray[:,:,(S-sim_range[0])*(1-calculateAverage)] += infoPerSimAsList[S-sim_range[0]]/nSims

    return outputArray

#%%
def simResults(filePath, colNames, fileType='csv'):
    print(filePath)
    inputData = numpy.array(ImportFiles(filePath, fileType=fileType, sep=';', columns=colNames).to_numpy(), dtype=numpy.float32)
    print(os.path.basename(filePath))
#    inputData       = numpy.array(inputData, dtype=numpy.float32)
    return inputData

#%% This code creates list which in the desired CSV format
def createCSVExport(outputArray, nRows, colNames, outputType, sim_range, Tstart, useSimID = True):
    # Define Headers of export
    output_sCSV         = ["VALUEDATETIME"]
    sDel                =";"
    for colId in range(len(colNames)):
        varName     = colNames[colId]
        if useSimID:
            for S in sim_range:
                output_sCSV.append(varName + "_Sim_%d" % S)
        else:
            output_sCSV.append(varName)
    output_sCSV = [sDel.join(output_sCSV)]

    # def generateRowValues(rowId):
    #     if outputType == "Hourly":
    #         T_now = Tstart + datetime.timedelta(hours=rowId)
    #     elif outputType == "Daily":
    #         T_now = Tstart + datetime.timedelta(days=rowId)
    #     else:
    #         T_now = Tstart + datetime.timedelta(days=rowId)
    #     yield T_now.strftime('%Y-%m-%d %H:%M')
    #     for colId in range(len(colNames)):
    #         for S in sim_range:
    #             if outputArray[rowId,colId, S-sim_range[0]]%1 == 0:
    #                 yield '%d' % outputArray[rowId,colId, S-sim_range[0]]
    #             else:
    #                 yield '%.2f' % outputArray[rowId,colId, S-sim_range[0]]
    #
    # def CollectRV():
    #     for rowId in range(nRows):
    #         yield sDel.join(generateRowValues(rowId))
    #
    # output_sCSV    += CollectRV()

    reshapedArray = outputArray.reshape(outputArray.shape[0],-1).astype(str)
    rows = list()
    for rowId in range(len(reshapedArray)):
        if outputType == "Hourly":
            T_now = Tstart + datetime.timedelta(hours=rowId)
        elif outputType == "Daily":
            T_now = Tstart + datetime.timedelta(days=rowId)
        else:
            T_now = Tstart + datetime.timedelta(days=rowId)

        rows += [f'{T_now}{sDel}{sDel.join(reshapedArray[rowId])}']

    output_sCSV += rows

    return(output_sCSV)    

 #%%
def CreateExportForDB(RegionName, UseFlowBased, PriceRegions, maxInterconnectors, NTCMatrix, CalculateIntraday, ExpRenAtLoc, runType, ExportPlantGeneration, PlantList, flowNames):
    
    ExportMonthly       = PriceRegions.ExportMonthly
    Regions             = PriceRegions.Region
    ExportedCountries   = numpy.flatnonzero(ExportMonthly > -1)
    ExportedRegions     = Regions[(ExportMonthly > -1) & (ExportMonthly < 4)]

    # Defining Headers of the hourly output file
    sCSV = ["VALUEDATETIME", "SIMULATIONID"]
    if runType == "Short-Term": sCSV.append("ClusterID")

    for C in range(len(RegionName)):
        sCSV.append("POWERPRICES_%s" % RegionName[C])
    if UseFlowBased:
        sCSV.extend("FBPRICES_%s" % RegionName[C] for C in ExportedCountries)

    if CalculateIntraday:
        sCSV.extend("IDPRICES_%s" % RegionName[C] for C in ExportedRegions)

    for i in range(maxInterconnectors):
        sCSV.append("FLOW_%s%s" % (RegionName[NTCMatrix.CouFrom[i]], RegionName[NTCMatrix.CouTo[i]]))
        
    sCSV.extend(flow for flow in flowNames)
        
    sCSV.extend("EXO_FLOWS_%s" % RegionName[C] for C in ExportedCountries)
    sCSV.extend("GAS_DEMAND_%s" % RegionName[C] for C in ExportedCountries)
    sCSV.extend("%s_MARGINAL_FUEL" % RegionName[C] for C in ExportedRegions)

    FuelNames           = ["CONSUMPTION","NUCLEAR","COAL","LIGNITE","PEAT","GAS","BF/REF_GAS","GASOIL","HSFO","LSFO", "BIOMASS","WASTE_BIOMASS", \
                           "DEMAND_RESPONSE","LOSS_OF_LOAD", "CURTAILMENT", "POWER_TO_GAS","NON_Fosil", "ROR", "RESERVOIR", "PUMP_STORAGE", "ONSHORE_WIND", \
                           "OFFSHORE_WIND", "SOLAR", "STORAGE","CAES", "CHP", "COMMITED", "EV_Demand", "HP_Demand", "CAES_LEVEL", "DC_Demand", "CONSUMPTION_REPLACED", "ONSHORE_WIND_REPLACED", "OFFSHORE_WIND_REPLACED", "SOLAR_REPLACED"]
                           
    FuelNamesID = ["CONSUMPTION","ONSHORE_WIND","OFFSHORE_WIND", "SOLAR", "CONSUMPTION_REPLACED", "ONSHORE_WIND_REPLACED","OFFSHORE_WIND_REPLACED", "SOLAR_REPLACED"]
    WSMHeaders  = ["ONSHORE_WIND_WSM", "OFFSHORE_WIND_WSM", "SOLAR_WSM","ONSHORE_WIND_ID_WSM", "OFFSHORE_WIND_ID_WSM", "SOLAR_ID_WSM"]
    for C in ExportedCountries:
        for FuelType in range(len(FuelNames)):  # Remove -2 if you want to export EV_Demand and HP_Demand
            sCSV.append("%s_%s" % (RegionName[C], FuelNames[FuelType]))
        if C == 0:
            for FuelType in range(len(WSMHeaders)):
                sCSV.append("%s_%s" % (RegionName[C], WSMHeaders[FuelType]))

        if CalculateIntraday:
            for FuelType in range(len(FuelNamesID)):
                sCSV.append("%s_%s_ID" % (RegionName[C], FuelNamesID[FuelType]))        

    if ExpRenAtLoc: 
        for location in range(1,31):
#            sCSV.append("OFFSHORE_DA_LOC_%s" % location)
            sCSV.append("ONSHORE_DA_LOC_%s" % location)
            sCSV.append("SOLAR_DA_LOC_%s" % location)
            if CalculateIntraday: 
#                sCSV.append("OFFSHORE_ID_LOC_%s" % location)
                sCSV.append("ONSHORE_ID_LOC_%s" % location)
                sCSV.append("SOLAR_ID_LOC_%s" % location)
                
    if ExportPlantGeneration:
        for U in range(len(PlantList)):
            if PlantList.UOutput[U] > 0:
                sCSV.append("Pro_%s" % PlantList.ID[U])
            
    MOOutputHourly_sCSV = [sDel.join(sCSV)]

    # Defining Headers of the daily output file
    sCSV = ["VALUEDATETIME", "SIMULATIONID", "EURDOL", "BRENT", "COAL", "GAS", "CARBON", "BIOMASS", "EURGBP", "NBP", "UKA"]

    for C in ExportedCountries:
         for FuelType in range(1, 13):
             sCSV.append("%s_CAP_%s" % (RegionName[C], FuelNames[FuelType]))
    MOOutputDaily_sCSV = [sDel.join(sCSV)]

    return MOOutputHourly_sCSV, MOOutputDaily_sCSV

 #%% This code writes a local export file before exporting to location
def SaveExportForDB(Fullsimrun, outputFileName, MOOutputHourly_sCSV, MOOutputDaily_sCSV, LastSim, RunType, ScenarioName, DBExportPath, inputPaths, fileType='csv'):
    # Create CSV to export hourly and daily model results
    print('Export to dbexportpath: %s' % DBExportPath)
    if RunType == "Short-Term":
        strMOOutputHourly = "%s_HourlyOutput.csv" % (outputFileName)
    elif RunType == 'Strategic' and Fullsimrun:
        strMOOutputHourly = "FullSim%s_HourlyOutput%d.csv" % (outputFileName, LastSim)
    else:
        strMOOutputHourly = "%s_HourlyOutput%d.csv" % (outputFileName, LastSim)
       
    if RunType == "Daily": # and ScenarioName == "BASE CASE":
        moveFile = False
    else:
        moveFile = True

    strMOOutputDailyTmp = strMOOutputHourly.replace("HourlyOutput", "DailyOutput")
    if fileType.lower() == 'parquet':
        strMOOutputHourly = strMOOutputHourly.replace('csv','parquet')
        strMOOutputDailyTmp = strMOOutputDailyTmp.replace('csv', 'parquet')

    ExportFiles(strMOOutputHourly,MOOutputHourly_sCSV,DBExportPath,inputPaths.TmpFolder, moveFile, fileType=fileType, sep=';')
    ExportFiles(strMOOutputDailyTmp,MOOutputDaily_sCSV,DBExportPath,inputPaths.TmpFolder, moveFile, fileType=fileType, sep=';')

    if RunType == "Short-Term":
        strLastFile = "Last_%s_HourlyOutput.csv" % (ScenarioName)
        try:
            exportDir   = '/dbfs/mnt/silver/MOM/Short-Term/Model Outputs/LastShortTermForecast/'
            ExportFiles(strLastFile,MOOutputHourly_sCSV,exportDir,inputPaths.TmpFolder, moveFile, fileType=fileType, sep=';')
        except:
            print("Outputs not saved in the LastShortTermForecast location")

    # Create and fill CSV to export spot and forward prices
    if LastSim == 1:
        # fPriceCurves_sCSV = []
        # ForInputs = pandas.read_csv(inputPaths.ForwardCurve, delimiter=';', decimal=',', header=None)
        # for ColId in range(len(ForInputs.axes[1])):
        #     sCSV = [ForInputs.iloc[0][ColId]]
        #     for RowId in range(1, len(ForInputs)):
        #         sCSV.append(ForInputs.iloc[RowId][ColId])
        #     fPriceCurves_sCSV.append(sDel.join(sCSV))

        ForInputs = ImportFiles(inputPaths.ForwardCurve, sep=';', decimal=',', header=True)
        ForInputs = ForInputs.transpose(include_header=True, header_name=ForInputs.columns[0], column_names=ForInputs['VALUEDATETIME'])[1:]
        # ForInputs = ForInputs.with_column(polars.col(ForInputs.columns[1:]).str.replace_all(r"\.", "").str.replace(",", ".").cast(polars.Float64))

        if RunType == "Short-Term":
            strPriceCurves = strMOOutputHourly.replace("HourlyOutput", "PriceCurves")    
        else:
            strPriceCurves = strMOOutputHourly.replace("HourlyOutput1", "PriceCurves")

        # ExportFiles(strPriceCurves,fPriceCurves_sCSV,DBExportPath,inputPaths.TmpFolder, moveFile, fileType=fileType, sep=';')
        ExportFiles(strPriceCurves,ForInputs,DBExportPath,inputPaths.TmpFolder, moveFile, fileType=fileType, sep=';')


#%% Generates a text string SId hourly ancillary service data
def ExportBidPriceLadders(SId, StepSizeHR, T, EPrices, EPricesAS, bidPriceLadders,IntraDayPrices):
    
    def generateRowValues(H):                
        T_now = T + datetime.timedelta(hours=H)
        yield T_now.strftime('%Y-%m-%d %H:%M')
        yield '%d' % SId
        yield '%.2f' % EPricesAS[H, 0]
        yield '%.2f' % EPrices[H, 0]
        yield '%.2f' % IntraDayPrices[H, 0]
#        yield from ('%d' % AuctionVolume[H, i] for i in range(4))
        yield from ('%.2f' % bidPriceLadders[H, i] for i in range(bidPriceLadders.shape[1]))

    for H in range(StepSizeHR):
        yield sDel.join(generateRowValues(H))
  
#%% Generates a text string SId hourly ancillary service data    

def ExportASResult(SId, T, auctionResult,uPRMax, AuctionStep):

    def generateRowValues(Auction):                
        T_now = T + datetime.timedelta(days=Auction*AuctionStep)
        yield T_now.strftime('%Y-%m-%d %H:%M')
        yield '%d' % SId
        yield from ('%.2f' % auctionResult[Auction,0,i] for i in range(3)) # export auction price Symetric/Up/Down
        yield from ('%d' % auctionResult[Auction,1,i] for i in range (2)) # export acution volume Up/Down
#        yield from ('%.2f' % auctionResult[Auction, 2,U] for U in range(uPRMax))
#        yield from ('%.2f' % auctionResult[Auction, 3,U] for U in range(uPRMax))
#        yield from ('%.2f' % auctionResult[Auction, 4,U] for U in range(uPRMax))

    for Auction in range(len(auctionResult)):
        yield sDel.join(generateRowValues(Auction))
        

#%% Generates a text string containing hourly export data
def ExportHourlyResultsToDB(SId, StepSizeHR, T, EPrices, PriceRegions, UseFlowBased, FBStartDate,
                            FBToDate, FBPrices, IntraDayPrices, Flows, MFuel, GenTemp, GenTempId, CalculateIntraday,
                            maxInterconnectors, ExoFlows, exoFlowName,nFuels, nRenewables, renAtLoc, ExpRenAtLoc, Cluster, runType,ExportPlantGeneration, PlantGeneration, HourlyGasDemand, WSMCap):
    T_excel             = (T - excelEpoch).days   # FBStartDate is the equivalent of the VBA T variable
    ExportMonthly       = PriceRegions.ExportMonthly
    ExportedCountries   = numpy.flatnonzero(ExportMonthly > -1) #todo find nicer solution for removing the rest of the countries
    Regions             = PriceRegions.Region
    ExportedRegions     = Regions[(ExportMonthly > -1) & (ExportMonthly < 4)]
                                  
    def generateRowValues(H):                
        T_now = T + datetime.timedelta(hours=H)
        yield T_now.strftime('%Y-%m-%d %H:%M')
        yield '%d' % SId
        if runType == "Short-Term": yield '%d' % Cluster[H] 
        yield from ('%.2f' % EPrices[H, PR] for PR in Regions)
        if UseFlowBased:
            D = H // 24
            if FBStartDate <= T_excel + D - 1 and T_excel + D - 1 <= FBToDate:
                yield from ('%.2f' % FBPrices((T_excel - FBStartDate) * 24 + H, PR) for PR in ExportedRegions)
            else:
                yield from ('' for C in ExportedCountries)
        if CalculateIntraday:
            yield from ('%.2f' % IntraDayPrices[H, PR] for PR in ExportedRegions)
        yield from ('%d' % Flows[H, i] for i in range(maxInterconnectors))
        yield from ('%d' % exoFlowName[H, i] for i in range(exoFlowName.shape[1]))
        yield from ('%d' % ExoFlows[H, C] for C in ExportedCountries)
        yield from ('%d' % HourlyGasDemand[H, C] for C in ExportedCountries)
        yield from ('%d' % MFuel[PR, H] for PR in ExportedRegions)
        nFT = nFuels + nRenewables + 8 + 4 #(+4 to also export the possible replaced values)
        for C in ExportedCountries:
            CIMonthly = ExportMonthly[C]
            yield from ('%d' % GenTemp[H, CIMonthly, FuelType] for FuelType in range(nFT)) 
            if C == 0: yield from ('%d' % WSMCap[H, FuelType] for FuelType in range(6))
            if CalculateIntraday:
                yield from ('%d' % GenTempId[H, CIMonthly, FuelType] for FuelType in range(4+4)) # (+4 to also export the possible replaced values)

        if ExpRenAtLoc:
            for location in range(30):
                for i in range(2):
                    yield '%d'% renAtLoc[H,i,location]
                if CalculateIntraday:
                    for i in range(2):
                        yield '%d'% renAtLoc[H,i+2,location]

        if ExportPlantGeneration:
            for U in range(PlantGeneration.shape[1]):
                yield '%.d' % PlantGeneration[H,U]
                
    # Export hourly values for all hours of the last step
    for H in range(StepSizeHR):
        yield sDel.join(generateRowValues(H))

#%% Generates a text string containing daily export data        
def ExportDailyResultsToDB(SId, T, nCountries, PriceRegions, StepSizeD, TstartFuelLF, Fuels, FuelAddOn, FuelLoadFactor,
                           UseFuelLoadFactor, AVCapTemp):
    T_excel = (T - excelEpoch).days

    FuelLF = numpy.ones(9, dtype=numpy.float64)

    ExportedCountries = [C for C in range(nCountries) if PriceRegions.ExportMonthly[C] > -1]
  #  ExportedCountries =  [index for index in ExportedCountries if index < 4]                

    def generateRowValues(D, Ifp):
        if UseFuelLoadFactor and (T_excel + D) >= TstartFuelLF:
            Iflf = T_excel + D - TstartFuelLF
            FuelLF[1:5] = FuelLoadFactor[Iflf, 0:4]
            FuelLF[-2:] = FuelLoadFactor[Iflf, -2:]

        T_now = T + datetime.timedelta(days=D)
        yield T_now.strftime('%Y-%m-%d %H:%M')
        yield '%d' % SId
        for FuelType in range(9):#range(Fuels.shape[1]-1):
            yield '%.2f' % ((Fuels[Ifp, FuelType+1] * FuelLF[FuelType]) + FuelAddOn[0,FuelType+1])
        for C in ExportedCountries:
            yield from ('%d' % AVCapTemp[D, C, FuelType] for FuelType in range(12))

    # Export daily fuel prices and availabilities for all days of the last step
    Ifp = 0
    for D in range(StepSizeD):
        while T_excel + D >= Fuels[Ifp + 1, 0]:
            Ifp += 1
        yield sDel.join(generateRowValues(D, Ifp))
          
#def ExportMonthlyToCSV(exportFileName, GenerationMonthly,GrossRevenues,GrossRevenuesID,CarbonEmissions,PlantList, RunningHours, PriceRegions, RegionName, \
#                       DBExportPath, inputPaths, nFuels, nRenewables, Tstart, DARampUp, DARampDown, IDRampUp, IDRampDown, CalculateIntraday,TotalFlows,NTCMatrix,maxInterconnectors, SId):      
    
def exportMonthly(PlantList,GenerationMonthly,GrossRevenues,GrossRevenuesID,CarbonEmissions,FuelConsumption, RunningHours, PriceRegions, \
                       nFuels, Tstart, DARampUp, DARampDown, IDRampUp, IDRampDown, CalculateIntraday,TotalFlows,MonthlyPrices, SId):      
    
    output              = []
    ExportMonthly       = PriceRegions.ExportMonthly
    ExportedCountries   = numpy.flatnonzero(ExportMonthly > -1)

    def generateRowValues(M, GenerationMonthly,CarbonEmissions,RunningHours,GrossRevenues,GrossRevenuesID,DARampUp, DARampDown, IDRampUp, IDRampDown, Tstart):
        T_now = Tstart + relativedelta(months=M)
        yield T_now.strftime('%Y-%m-%d %H:%M')
        yield '%d' % SId
        yield from ('%.2f' % (MonthlyPrices[M, i+1,0]/MonthlyPrices[M,0,0]) for i in range(MonthlyPrices.shape[1]-1))
        yield from ('%.2f' % (MonthlyPrices[M, i+1,1]/MonthlyPrices[M,0,1]) for i in range(MonthlyPrices.shape[1]-1))        
        yield from ('%d' % (TotalFlows[M, i]/1000) for i in range(len(TotalFlows[0])))
        for C in range(GenerationMonthly.shape[1]):
            for Fueltype in range(GenerationMonthly.shape[2]):
                yield '%.2d' % (GenerationMonthly[M,C,Fueltype]*1000)
        for C in range(CarbonEmissions.shape[1]):
            yield '%.2d' % (CarbonEmissions[M,C]*1000)
            for Fueltype in range(9):
                yield '%.2d' % (FuelConsumption[M,C,Fueltype])
        if CalculateIntraday:
            for C in ExportedCountries:
                for Fueltype in range(nFuels +4):
                    yield '%.2d' % (DARampUp[M,C,Fueltype])
                    yield '%.2d' % (DARampDown[M,C,Fueltype])
                    yield '%.2d' % (IDRampUp[M,C,Fueltype])
                    yield '%.2d' % (IDRampDown[M,C,Fueltype])

        for U in range(len(PlantList)):
            if PlantList.EGR[U] > 0:
                #for U in range(RunningHours.shape[1]):
                yield '%.d' % (RunningHours[M,PlantList.UOutput[U]-1])
                yield '%.d' % (GrossRevenues[M,PlantList.UOutput[U]-1])
                if CalculateIntraday:
                    yield '%.d' % (GrossRevenuesID[M,PlantList.UOutput[U]-1])

    def collectRV(GenerationMonthly,CarbonEmissions,RunningHours,GrossRevenues,GrossRevenuesID,DARampUp, DARampDown, IDRampUp, IDRampDown, Tstart):                
        for M in range(GenerationMonthly.shape[0]):
            yield sDel.join(generateRowValues(M, GenerationMonthly,CarbonEmissions,RunningHours,GrossRevenues,GrossRevenuesID,DARampUp, DARampDown, IDRampUp, IDRampDown, Tstart))
    
    output += collectRV(GenerationMonthly,CarbonEmissions,RunningHours,GrossRevenues,GrossRevenuesID,DARampUp, DARampDown, IDRampUp, IDRampDown, Tstart)

    return output

#%% Defines the headers for the yearly export file    
def headersMonthly(PlantList,PriceRegions,maxInterconnectors,RegionName, NTCMatrix,nFuels, nRenewables, CalculateIntraday, flowNames):

    ExportMonthly       = PriceRegions.ExportMonthly
    ExportedCountries   = numpy.flatnonzero(ExportMonthly > -1)
    FuelNamesRamping    = ['Hydro', 'RenCurtailment', 'Import', 'Demand']
    sCSV                = ["VALUEDATETIME", "SIMULATIONID"]
    FuelNames           = ["CONSUMPTION","NUCLEAR","COAL","LIGNITE","PEAT","GAS","BF/REF_GAS","GASOIL","HSFO","LSFO", "BIOMASS","WASTE_BIOMASS", \
                           "DEMAND_RESPONSE","LOSS_OF_LOAD", "CURTAILMENT", "POWER_TO_GAS","NON_FOSIL", "ROR", "RESERVOIR", "PUMP_STORAGE", "ONSHORE_WIND", \
                           "OFFSHORE_WIND", "SOLAR", "STORAGE","CAES", "CHP", "COMMITED", "EV_Demand", "HP_Demand", "DC_Demand"]
    
    for country in RegionName:
        sCSV.append("Price_Base_%s" % (country))
    for country in RegionName:
        sCSV.append("Price_Peak_%s" % (country))
    for i in range(maxInterconnectors):
        sCSV.append("FLOW_%s%s" % (RegionName[NTCMatrix.CouFrom[i]], RegionName[NTCMatrix.CouTo[i]]))
    sCSV.extend(flow for flow in flowNames)
    for C in ExportedCountries:
        for FuelType in range(nFuels + nRenewables+7):
            sCSV.append("%s_%s" % (RegionName[C], FuelNames[FuelType]))
    for C in ExportedCountries:
        sCSV.append("Carbon_%s" % (RegionName[C]))
        for FuelType in range(1,10):
            sCSV.append("FUEL_USE_%s%s" % (RegionName[C], FuelNames[FuelType]))
    if CalculateIntraday:
        for C in ExportedCountries:
            for FuelType in range(1, nFuels+1):
                sCSV.append("DARampUp_%s%s" % (RegionName[C], FuelNames[FuelType]))
                sCSV.append("DARampDown_%s%s" % (RegionName[C], FuelNames[FuelType]))
                sCSV.append("IDRampUp_%s%s" % (RegionName[C], FuelNames[FuelType]))
                sCSV.append("IDRampDown_%s%s" % (RegionName[C], FuelNames[FuelType]))
            for FuelType in range(4):
                sCSV.append("DARampUp_%s%s" % (RegionName[C], FuelNamesRamping[FuelType]))
                sCSV.append("DARampDown_%s%s" % (RegionName[C],  FuelNamesRamping[FuelType]))
                sCSV.append("IDRampUp_%s%s" % (RegionName[C],  FuelNamesRamping[FuelType]))
                sCSV.append("IDRampDown_%s%s" % (RegionName[C],  FuelNamesRamping[FuelType]))
            
    for U in range(len(PlantList)):
        if PlantList.EGR[U] > 0:
            sCSV.append("RH_%s" % PlantList.ID[U])
            sCSV.append("GR_%s" % PlantList.ID[U])
            if CalculateIntraday:
                sCSV.append("GRID_%s" % PlantList.ID[U])

    return [sDel.join(sCSV)]

def headersYearly(RegionName, ExpRenAtLoc):
    sCSV = ["VALUEDATETIME", "SIMULATIONID", "CarbonTaxNL", "CAESRevNL", "CAESGenNL","CAESRevOptNL","CAESGenOptNL","CAESRevVolNL", "CAESGenVolNL","CAESRevStepNL","CAESGenStepNL","CAESASRevNL","xNL","BatteryRevNL", "xxNL","BatteryASRevNL","xxxNL"]
    exports = ['LOLE_','PeakDemand','PeakDemandElec','PeakResLoad','AveragePrice', 'OnshorePremia','OnshoreProd','OffshorePremia','OffshoreProd','SolarPremia','SolarProd']

    for country in RegionName:
        for export in exports:
            sCSV.append("%s%s" % (export, country))
    
    if ExpRenAtLoc:
        exports = ['WindPremiaLoc_','WindProdLoc_','SolarPremiaLoc_','SolarProdLoc_']
        for location in range(1,31):
            for export in exports:
                sCSV.append("%s%s" % (export, location))
                
    return [sDel.join(sCSV)]
 
#%% Fills the yearly export   
def exportYearly(PeakDemand, AveragePrice, nCountries, startYear, SId, CumProdCountry, SpotPremiaCountry, CumProdLocation, SpotPremiaLocation, ExpRenAtLoc, taxPerSim, CAESRev): 
    
    output = []

    def generateRowValues(rowNr, PeakDemand, AveragePrice, nCountries, startYear, SId, CumProdCountry, SpotPremiaCountry, CumProdLocation, SpotPremiaLocation, ExpRenAtLoc, taxPerSim):
        yield'%.d' % (startYear + rowNr)
        yield'%d' % SId
        yield'%.2f' % (taxPerSim[rowNr])
        for colId in range(CAESRev.shape[1]):
            yield'%.2f' % (CAESRev[rowNr,colId])
                                
        nHours = AveragePrice[rowNr,nCountries]
        for C in range(nCountries):
            for i in range(4):
                yield'%.d' % (PeakDemand[rowNr,C,i])
            yield'%.2f' % (AveragePrice[rowNr,C]/nHours)
            for i in range(3):
                yield'%d' % (SpotPremiaCountry[rowNr,C,i])
                yield'%d' % (CumProdCountry[rowNr,C,i])
            
        if ExpRenAtLoc:
            for location in range(30):
                for i in range(2):
                    yield'%d' % (SpotPremiaLocation[rowNr,location,i])
                    yield'%d' % (CumProdLocation[rowNr,location,i])
              
    def CollectRV(PeakDemand, AveragePrice, nCountries, startYear, SId, CumProdCountry, SpotPremiaCountry, CumProdLocation, SpotPremiaLocation, ExpRenAtLoc, taxPerSim):
        for rowNr in range(len(PeakDemand)):
            yield sDel.join(generateRowValues(rowNr, PeakDemand, AveragePrice, nCountries, startYear, SId, CumProdCountry, SpotPremiaCountry, CumProdLocation, SpotPremiaLocation, ExpRenAtLoc, taxPerSim))
        
    output += CollectRV(PeakDemand, AveragePrice, nCountries, startYear, SId, CumProdCountry, SpotPremiaCountry, CumProdLocation, SpotPremiaLocation, ExpRenAtLoc, taxPerSim)
    
    return output
  
def ExportOppLossToCSV(exportFileName, ExportOppLoss, DBExportPath, exportPathTemp, ExportfileType='csv'):
    
    fOutput_sCSV    = []

    def generateRowValues(rowNr, ExportOppLoss):
        for colNr in range(ExportOppLoss.shape[1]):
            yield'%.2f' % (ExportOppLoss[rowNr,colNr])

    def CollectRV(ExportOppLoss):
        for rowNr in range(len(ExportOppLoss)):
            yield sDel.join(generateRowValues(rowNr, ExportOppLoss))
            
    fOutput_sCSV    += CollectRV(ExportOppLoss)
    ExportFiles(exportFileName,fOutput_sCSV,DBExportPath,exportPathTemp, fileType=ExportfileType, sep=';')

def ExportNewBuild(ManualNewBuild,NPVResults,DBExportPath, inputPaths, nCountries,RegionName,StartYear, exportFileName, fileType='csv'):
    
    NBNames         = ['CCGT', 'OCGT', 'Coal', 'CCS Coal', 'CCS Gas', 'Nuclear', 'Storage_2HR','Storage_4HR','Storage_6HR', 'CAES', 'Duel Fired Boiler', 'Power to Gas', 'Onshore Wind', 'Offshore Wind', 'Solar']
    fNBOutput_sCSV  = []
    sCSV            = ['Year']
         
    for C in range(nCountries):
        for NBType in range(len(NBNames)):
            sCSV.append("NB_%s%s" % (RegionName[C], NBNames[NBType]))
            sCSV.append("NPV_%s%s" % (RegionName[C], NBNames[NBType]))
    fNBOutput_sCSV = [sDel.join(sCSV)]
    
    def generateRowValues(colNr,rowNr, ManualNewBuild, NPVResults):
        yield'%.d' % (ManualNewBuild[0,colNr])
        for rowNr in range(1,ManualNewBuild.shape[0]):
            yield'%.d' % (ManualNewBuild[rowNr,colNr])
            yield'%.d' % (NPVResults[rowNr,colNr])
            
    def CollectRV(ManualNewBuild):
        for colNr in range(ManualNewBuild.shape[1]):
            rowNr = ManualNewBuild[0,colNr] - StartYear
            yield sDel.join(generateRowValues(colNr,rowNr, ManualNewBuild, NPVResults))
        
    fNBOutput_sCSV+= CollectRV(ManualNewBuild)
    ExportFiles(exportFileName,fNBOutput_sCSV,DBExportPath,inputPaths.TmpFolder, fileType=fileType, sep=';')

if __name__ == '__main__':
    d0              = datetime.datetime.now()
    fileList        = glob.glob(r'D:\Merit Order Operational - Python\Python\Model Outputs\daily*')
    fileListNames   = ["_".join(os.path.basename(s).upper().split('_')[:5]) for s in fileList]
    fileListNames   = list(set(fileListNames))
    
    fileListNames = ['Daily_202104130012_BASE CASE_20201101_20251231']

    print('NR scenarios: %d' % len(fileListNames))
    for f in fileListNames:
        outputFileName = f
        #outputFileName = 
        Tstart  = pandas.Timestamp('2020-11-01')
        Tend    = pandas.Timestamp('2025-12-31')
        if 'BASE' in f:
            sim_range = range(1,501)
        else:
            sim_range = range(1,501)
   
#        fileDir = r'D:\Merit Order Operational - Python\Python\Model Outputs' #Simulation export files
        fileDir = r'\\svpzemmatp0001\Merit Order Export Files'
        fileDir = r'D:\Python MO\branches\Flow Based\Model Outputs'
        locToPutSummaryFiles = r'D:\Python MO\branches\Flow Based\Model Outputs\Summary Outputs'
        fileDir = r'D:\Merit Order Operational - Python\Python\Model Outputs'
        locToPutSummaryFiles = r'D:\Merit Order Operational - Python\Python\Model Outputs\Summary Outputs'
#        locToPutSummaryFiles = r'I:\BU Portfolio Analytics\Market Analysis\Power\Models & Tools\Merit Order\Summary Outputs'
        report_hourlyErrorspath = r'D:\Python MO\branches\Flow Based\Model Inputs\HourlyErrors.csv'
        
        relevelDate = pandas.Timestamp('2005-12-19')
        collectFiles(outputFileName, Tstart, Tend, sim_range, fileDir, relevelDate,locToPutSummaryFiles, None, None, report_hourlyErrorspath, True, False, False, False, False, None )
        
    print('OVERALL TIME ALL REPORTS (%d): %s' % (len(fileListNames), datetime.datetime.now() - d0) )

##################################################################################
# The below function (old function) is used only when running the model locally... 
##################################################################################

def collectFiles(outputFileName, Tstart, Tend, sim_range, fileDir, relevelDate, 
                 report_summariesPath, report_DBuploadPath, report_MLfilespath, report_hourlyErrorspath,
                 doStandardReports=True, doDBReports=True, isProductionRun=False, doRelevelFilesOnly=False,
                 doRemoveAfterCopy=True, doRename=None):
    
    def CheckIfInputExists(arg, defaultarg):
        return defaultarg if arg is None else arg
    
    DBExportPath        = CheckIfInputExists(report_summariesPath, defaultarg=r"I:\BU Portfolio Analytics\Market Analysis\Power\Models & Tools\Merit Order\Summary Outputs Parallel")
   
#    if scenarioName == 'BASE CASE':
#        locReportUploaderDB = CheckIfInputExists(report_DBuploadPath, defaultarg=r'\\svpzemmatp0001\Merit Order Export Files2\ReportUpload')
#    else:
    locReportUploaderDB = CheckIfInputExists(report_DBuploadPath, defaultarg=r'\\svpzemmatp0001\Merit Order Export Files\ReportUpload')   
    
    locationMLFiles     = CheckIfInputExists(report_MLfilespath, defaultarg=r'I:\BU Portfolio Analytics\Market Analysis\Power\Models & Tools\Merit Order\HourlyPowerCurve\Matlab')
    errorsDir           = CheckIfInputExists(report_hourlyErrorspath, defaultarg=r"D:\Merit Order Operational - Python\Python\Model Inputs\HourlyErrors.csv")
   
   
    logger.info('Collectfiles uses the following settings: \n>DBExportPath = %s\n>locReportUploaderDB = %s\n>locationMLFiles = %s\n>errorsDir = %s\n>reports = %s\n>dbReports = %s\n>isProductionRun = %s' 
                % (DBExportPath,locReportUploaderDB,locationMLFiles,errorsDir,doStandardReports,doDBReports,isProductionRun))

    exportName          = ["Daily", "Hourly","WindModelInputs", "Calibration","DailyAverage", "HourlyAverage","AuctionResults","Location Spreads", "DailyMonthlyReport","MonthlyReport","HourlyReport"]
    outputType          = ["Daily", "Hourly","Hourly", "Hourly", "Daily", "Hourly","AuctionResult","Hourly", "Daily","Hourly","PriceCurves"]
    colNames            = [["COAL", "GAS","CARBON"],
                           ["POWERPRICES_NL"],
 #                          ["NL_SOLAR"],
#                           ["POWERPRICES_NL", "NL_ONSHORE_WIND", "DE_ONSHORE_WIND"],
                           ["NL_CONSUMPTION", "NL_ONSHORE_WIND","NL_OFFSHORE_WIND","NL_SOLAR", "NL_CONSUMPTION_ID", "NL_ONSHORE_WIND_ID", "NL_OFFSHORE_WIND_ID", "NL_SOLAR_ID", "DE_ONSHORE_WIND","DE_SOLAR", "DE_ONSHORE_WIND_ID", "DE_SOLAR_ID"],
#                           ["POWERPRICES_NL", "ONSHORE_DA_LOC_1"],    
                           ["POWERPRICES_NL", "NL_GAS", "NL_ONSHORE_WIND"],
                           ["EURDOL", "COAL", "GAS", "CARBON", "NL_CAP_NUCLEAR", "NL_CAP_COAL", "NL_CAP_GAS"],
#                           ["POWERPRICES_NL", "POWERPRICES_DE", "POWERPRICES_FR", "POWERPRICES_BE", "FLOW_NLDE", "FLOW_NLBE", "FLOW_NLGB", "FLOW_NLNO","FLOW_NLDK", "NL_CONSUMPTION", "NL_NUCLEAR", "NL_COAL", "NL_GAS", "NL_ONSHORE_WIND", "NL_OFFSHORE_WIND", "NL_SOLAR", "NL_CHP"],
                           ['POWERPRICES_NL','POWERPRICES_DE','POWERPRICES_FR','POWERPRICES_BE','FLOW_NLDE','FLOW_NLBE','FLOW_NLGB','FLOW_NLNO','FLOW_DEFR','FLOW_DEAT','FLOW_DECH','FLOW_DECZ','FLOW_DESE','FLOW_DEDK','FLOW_FRBE','FLOW_FRGB','FLOW_FRCH','FLOW_FRIT','FLOW_FRES','FLOW_BEGB','FLOW_NLDK','FLOW_NODE','FLOW_BEDE','FLOW_DEPL','FLOW_DELU','EXO_FLOWS_NL','EXO_FLOWS_DE','EXO_FLOWS_FR','EXO_FLOWS_BE','GAS_DEMAND_NL','GAS_DEMAND_DE','GAS_DEMAND_FR','GAS_DEMAND_BE','NL_MARGINAL_FUEL','DE_MARGINAL_FUEL','FR_MARGINAL_FUEL','BE_MARGINAL_FUEL','NL_CONSUMPTION','NL_NUCLEAR','NL_COAL','NL_LIGNITE','NL_PEAT','NL_GAS','NL_BF/REF_GAS','NL_GASOIL','NL_HSFO','NL_LSFO','NL_BIOMASS','NL_WASTE_BIOMASS','NL_DEMAND_RESPONSE','NL_LOSS_OF_LOAD','NL_CURTAILMENT','NL_POWER_TO_GAS','NL_NON_Fosil','NL_ROR','NL_RESERVOIR','NL_PUMP_STORAGE','NL_ONSHORE_WIND','NL_OFFSHORE_WIND','NL_SOLAR','NL_STORAGE','NL_CAES','NL_CHP','NL_COMMITED','NL_EV_Demand','NL_HP_Demand', 'NL_CAES_LEVEL', 'NL_DC_Demand', 'NL_CONSUMPTION_ID','NL_ONSHORE_WIND_ID','NL_OFFSHORE_WIND_ID','NL_SOLAR_ID','DE_CONSUMPTION','DE_NUCLEAR','DE_COAL','DE_LIGNITE','DE_PEAT','DE_GAS','DE_BF/REF_GAS','DE_GASOIL','DE_HSFO','DE_LSFO','DE_BIOMASS','DE_WASTE_BIOMASS','DE_DEMAND_RESPONSE','DE_LOSS_OF_LOAD','DE_CURTAILMENT','DE_POWER_TO_GAS','DE_NON_Fosil','DE_ROR','DE_RESERVOIR','DE_PUMP_STORAGE','DE_ONSHORE_WIND','DE_OFFSHORE_WIND','DE_SOLAR','DE_STORAGE','DE_CAES','DE_CHP','DE_COMMITED','DE_EV_Demand','DE_HP_Demand', 'DE_CAES_LEVEL', 'DE_DC_Demand', 'DE_CONSUMPTION_ID','DE_ONSHORE_WIND_ID','DE_OFFSHORE_WIND_ID','DE_SOLAR_ID','FR_CONSUMPTION','FR_NUCLEAR','FR_COAL','FR_LIGNITE','FR_PEAT','FR_GAS','FR_BF/REF_GAS','FR_GASOIL','FR_HSFO','FR_LSFO','FR_BIOMASS','FR_WASTE_BIOMASS','FR_DEMAND_RESPONSE','FR_LOSS_OF_LOAD','FR_CURTAILMENT','FR_POWER_TO_GAS','FR_NON_Fosil','FR_ROR','FR_RESERVOIR','FR_PUMP_STORAGE','FR_ONSHORE_WIND','FR_OFFSHORE_WIND','FR_SOLAR','FR_STORAGE','FR_CAES','FR_CHP','FR_COMMITED','FR_EV_Demand','FR_HP_Demand', 'FR_CAES_LEVEL', 'FR_DC_Demand', 'FR_CONSUMPTION_ID','FR_ONSHORE_WIND_ID','FR_OFFSHORE_WIND_ID','FR_SOLAR_ID','BE_CONSUMPTION','BE_NUCLEAR','BE_COAL','BE_LIGNITE','BE_PEAT','BE_GAS','BE_BF/REF_GAS','BE_GASOIL','BE_HSFO','BE_LSFO','BE_BIOMASS','BE_WASTE_BIOMASS','BE_DEMAND_RESPONSE','BE_LOSS_OF_LOAD','BE_CURTAILMENT','BE_POWER_TO_GAS','BE_NON_Fosil','BE_ROR','BE_RESERVOIR','BE_PUMP_STORAGE','BE_ONSHORE_WIND','BE_OFFSHORE_WIND','BE_SOLAR','BE_STORAGE','BE_CAES','BE_CHP','BE_COMMITED','BE_EV_Demand','BE_HP_Demand','BE_CAES_LEVEL', 'BE_DC_Demand', 'BE_CONSUMPTION_ID','BE_ONSHORE_WIND_ID','BE_OFFSHORE_WIND_ID','BE_SOLAR_ID'],
                           ["AUCTRES_SYM","AUC_VOL_DOWN"],
                           ["POWERPRICES_DE","POWERPRICES_FR","POWERPRICES_BE","POWERPRICES_GB", "POWERPRICES_NO", "POWERPRICES_DK"],
                           None,
                           None,
                           None]
    nDays               = (Tend-Tstart).days + 1
#    nMonths             = (Tend.year - Tstart.year) * 12 + Tend.month - Tstart.month + 1
    nRows_list               = [nDays,nDays*24,nDays*24, nDays*24, nDays, nDays*24,nDays*24,nDays*24, nDays, nDays*24, None]
#    nExportRows         = [nDays,nDays*24,nDays*24, min(nDays,1+(datetime.datetime.today()-Tstart).days)*24, nDays, nDays*24,nDays*24, nDays, nDays*24, None]
    rangeDummy          = [sim_range, sim_range,sim_range, range(1, 2), sim_range, sim_range,sim_range,sim_range, sim_range, sim_range, range(1)] #range(1) = no numbers
    rangeDummyExport    = [sim_range, sim_range,sim_range, range(1, 2), range(1, 2), range(1, 2),sim_range,sim_range, sim_range,  sim_range, range(1, 2)]
    calculateAverage    = [False, False,False, False, True, True,False,False, False, False, False]
    addErrors           = False
    
    if doStandardReports:
        for i in range(8):
            try:
                fileName            = "%s_%s.csv" % (outputFileName[:len(outputFileName) -18], exportName[i])
                print('i = ', i)
                logger.info(f'i = {i}::: {fileName}')
                #Create _relevelFiles only:
                if doRelevelFilesOnly and i != 1:
                    print('Skip %d' % i)
                    continue
                
#                if (i > 1) and ('BASE CASE' not in outputFileName.upper()): 
#                    logger.info(f'i = {i}::: {fileName} :: skip')
#                    continue
                
                outputArray         = createExportSummary(outputFileName, rangeDummy[i], fileDir, outputType[i], colNames[i], False, calculateAverage[i])
                
                if exportName[i] == "Calibration":
                    nRows = min(nDays,1+(datetime.datetime.today()-Tstart).days)*24
                else:
                    nRows = len(outputArray)            
                output_sCSV         = createCSVExport(outputArray, nRows, colNames[i], outputType[i], rangeDummyExport[i], Tstart)            
                ExportFiles(fileName,DBExportPath,fileDir,output_sCSV, doRename=doRename)
                
                if i == 1 and 'BASE CASE' in outputFileName.upper():   
                    logger.info(f'i = {i}::: {fileName} :: RELEVELDATE 1 - {relevelDate}')
                    if relevelDate > datetime.datetime(2010,1,1):
                        try:
                            logger.info(f'i = {i}::: {fileName} :: RELEVEL')
                            averagePrices       = np.zeros(len(outputArray), dtype=float)
                            tempDummy           = outputArray.mean(axis=2)
                            averagePrices       = tempDummy[:,0]
                            relevelFactors      = ModReleveling.RelevelModule(averagePrices, relevelDate, Tstart, locationMLFiles, isProductionRun)
                            
                            for S in range(len(sim_range)):
                                outputArray[:,0,S]    *= relevelFactors
            
                            outputArray         = np.where(np.isnan(outputArray),0,outputArray)
                            output_sCSV         = createCSVExport(outputArray, nRows, colNames[i], outputType[i], rangeDummyExport[i], Tstart)
                            fileName            = "%s_%sreleveld.csv" % (outputFileName[:len(outputFileName) -18], exportName[i])
                            ExportFiles(fileName,DBExportPath,fileDir,output_sCSV)
                            
                            outputArray2        = np.zeros((len(outputArray),1,1), dtype=float)
                            outputArray2[:,:,0] = outputArray.mean(axis=2)
                            outputArray2        = np.where(np.isnan(outputArray2),0,outputArray2)
                            output_sCSV         = createCSVExport(outputArray2, nRows, colNames[i], outputType[i], range(1, 2), Tstart)
                            fileName            = "%s_%sAverageReleveld.csv" % (outputFileName[:len(outputFileName) -18], exportName[i])
                            ExportFiles(fileName,DBExportPath,fileDir,output_sCSV)
                            
                        except Exception as ex:
                            logger.info(f'Relevel error {i} - {ex}')
                            print(f'Error in releveling, skipping for now: {ex}')
           
                    if addErrors:
                        outputArray, errorsComplete = addHourlyErrors(outputArray, errorsDir, len(sim_range), Tstart, Tend)
                        if errorsComplete:
                            output_sCSV         = createCSVExport(outputArray, nRows, colNames[i], outputType[i], rangeDummyExport[i], Tstart)
                            fileName            = "%s_%sinclerrors.csv" % (outputFileName[:len(outputFileName) -18], exportName[i])
                            ExportFiles(fileName,DBExportPath,fileDir,output_sCSV)
            
            except Exception as ex:
                logger.info(f'Error on creating report - continue to next: errored on report id {i} - {ex}')
                print(f'Error on creating report - continue to next: errored on report id {i}')
                print(ex)
    
    ##
    if doDBReports:
        i = 8
        logger.info(f'DB reports monthly + hourly {i}')
        print('Create monthly+hourly reports for the db')
        monthlyReport = createReportMonthlyInfo(outputFileName, rangeDummy[i:i+3], fileDir, 
                                                        outputType[i:i+3], colNames[i:i+3], nRows_list[i:i+3], calculateAverage[i:i+3], exportName[i:i+3], DBExportPath, locReportUploaderDB )
    
    if doRemoveAfterCopy:
        logger.info('Local dir to remove files from: %s - with tag: %s' % (fileDir,outputFileName))
        filesToDelete = glob.glob(os.path.join(fileDir,outputFileName + '*'))
        for f in filesToDelete:
            try:
                os.remove(f)
            except:
                logger.info('Could not remove file: %s' % f)

