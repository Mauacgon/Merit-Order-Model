# -*- coding: utf-8 -*-
import pandas as pd
import glob
import os
import logging

logger = logging.getLogger(__name__)
#logger.addHandler(logging.NullHandler())

def findSingleFile(searchDir, fileGlob):
    files = glob.glob(os.path.join(searchDir, fileGlob))
    assert len(files) == 1
    return files[0]

def compareSingleFile(outputFile, referenceFile, simulationId=None, delimiter=';', decimal='.'):
    outputData = pd.read_csv(outputFile, delimiter=delimiter, decimal=decimal)
    referenceData = pd.read_csv(referenceFile, delimiter=delimiter, decimal=decimal)

    simIdCol = 'SIMULATIONID'

    if simIdCol in outputData.columns:
        if simulationId:
            assert outputData[simIdCol][0] == simulationId, "%s column is not equal to %d" % (simIdCol, simulationId)
        outputData.drop(simIdCol, axis=1, inplace=True)
        assert simIdCol in referenceData.columns
        referenceData.drop(simIdCol, axis=1, inplace=True)

    equal = outputData.equals(referenceData)

    if equal:
        logger.info("Compared %s and %s: equal", outputFile, referenceFile)
    else:
        logger.error("Compared %s and %s: not equal", outputFile, referenceFile)

    return equal

def compareFiles(outputDir, referenceDir, fileGlob, nSimulations=None):

    equals = []

    if '%d' in fileGlob:
        if nSimulations:
            ids = range(nSimulations)
        else:
            ids = [0]

        for id in ids:
            outputFile = findSingleFile(outputDir, fileGlob % (id+1))
            referenceFile = findSingleFile(referenceDir, fileGlob % 1)
            equals.append(compareSingleFile(outputFile, referenceFile, id+1))
    else:
        outputFile = findSingleFile(outputDir, fileGlob)
        referenceFile = findSingleFile(referenceDir, fileGlob)
        equals.append(compareSingleFile(outputFile, referenceFile))

    return equals

def outputEqualsReference(outputDir, referenceDir, nSimulations=None):

    equal = []
    for g in [ "*HourlyOutput%d.csv", "*DailyOutput%d.csv", "*PriceCurves.csv" ]:
        equal.extend(compareFiles(outputDir, referenceDir, g, nSimulations))

    return all(equal)
