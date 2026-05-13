# Databricks notebook source
# MAGIC %pip install /dbfs/FileStore/libs/{Build.Repository.Name}/{Build.SourceBranchName}/merit_order_model-1.0-py3-none-any.whl

# COMMAND ----------
import sys
sys.path.insert(0,r'C:\Dev\MOM_Merit_Order_Model\src\python')

from MOM import Mod8bReporting
import os
import pandas as pd

def UpdateFilePath(location, whereRun):
    return location.replace('\\','/') if whereRun == 'CLOUD' else location.replace('/','\\')

g_outputFileName          = 'FullSimStrategic_202303010827_BUSINESS AS USUAL_20230101_20351231'
g_sim_range               = range(1,5)
inputsFrom              = "CLOUD"
PoolSetup = {'nBatches':1, 'maxPools': 21}

if inputsFrom == "CLOUD":     #Select input output direcotry (IODir), Cloud or On-premise

    # Get the scenarioName from ADF    
    dbutils.widgets.text("scenarioName", "") #Algin with datafactory
    scenarioName         = dbutils.widgets.get("scenarioName") #get param from datafactory
    if scenarioName == "": scenarioName       = 'Base Case' 
    print(f'The scenrio name is: {scenarioName}')   
       
    dbutils.widgets.text("rundate", "")
    print(f'Rundate: {dbutils.widgets.get("rundate")}')
    
    dbutils.widgets.text("cloudLocation", "") #dummy
    cloudLocation   = dbutils.widgets.get("cloudLocation") #get param from datafactory
    if cloudLocation == "": cloudLocation = r'/dbfs/mnt/silver/MOM/Prod_Base Case'
    print(f'Param cloudLocation set to: {cloudLocation}')
    
    dbutils.widgets.text("outputFileName", "") #dummy
    outputFileName   = dbutils.widgets.get("outputFileName") #get param from datafactory
    if outputFileName == "": outputFileName = g_outputFileName
    print(f'Param outputFileName (lookup) set to: {outputFileName}')

    dbutils.widgets.text("doStandardReports", "") #dummy
    doStandardReports   = dbutils.widgets.get("doStandardReports") #get param from datafactory
    if doStandardReports == "YES":
        doStandardReports = True
    else:
        doStandardReports = False
    print(f'Param doStandardReports (lookup) set to: {doStandardReports}')

    dbutils.widgets.text("doDBReports", "") #dummy
    doDBReports   = dbutils.widgets.get("doDBReports") #get param from datafactory
    if doDBReports == "YES":
        doDBReports = True
    else:
        doDBReports = False
    print(f'Param doDBReports (lookup) set to: {doDBReports}')
    
    dbutils.widgets.text("simulationRange", "") #dummy
    print(f'Simrange incoming: {dbutils.widgets.get("simulationRange")}')
    simulationRange   = dbutils.widgets.get("simulationRange") #get param from datafactory
    if simulationRange == "":
        nSims = 8
        simulationRange = g_sim_range 
    else:
        nSims = int(simulationRange)
        simulationRange = range(1,int(simulationRange)+1)
    print(f'Param simulationRange set to: {simulationRange}')
    
    # Get the location of the MOM input files yyyy/mm/dd/rundatetime
    dbutils.widgets.text("shortFolderString", "") #Algin with datafactory
    fileDir         = dbutils.widgets.get("shortFolderString") #get param from datafactory
    if fileDir == "": fileDir       = r'2021/06/04/20210607071051' 
    print(f'Param fileDir/shortFolderString set to: {fileDir}')
    rundatetime = fileDir.split('/')[-1][:-2] #cutoff the seconds to match current filestructure      
    IODir        = os.path.join(cloudLocation, fileDir)

    # Get the location of the MOM input files yyyy/mm/dd/rundatetime
    dbutils.widgets.text("reportConfigFile", "")  # Algin with datafactory
    reportConfigFile = dbutils.widgets.get("reportConfigFile")  # get param from datafactory
    if reportConfigFile == '':
        reportConfigFile = None
    print(f'Param reportConfigFile set to: {reportConfigFile}')
    rundatetime = fileDir.split('/')[-1][:-2]  # cutoff the seconds to match current filestructure
    IODir = os.path.join(cloudLocation, fileDir)

else:
    # IODir                   = r'C:\Merit Order Operational - Python\Python'
    IODir                   = r'C:\Merit Order Operational - Python\20230301082720_strategic'
    simulationRange         = g_sim_range
    outputFileName          = g_outputFileName
    # scenarioName = 'Base Case'
    scenarioName = 'Business as Usual'
    doStandardReports       = False
    doDBReports             = True
    cloudLocation = ""

fileDir                 = UpdateFilePath(os.path.join(IODir, 'Model Outputs', scenarioName), inputsFrom)
DBExportPath            = UpdateFilePath(os.path.join(IODir, 'Model Outputs', scenarioName, 'Summary Outputs'),inputsFrom)
locReportUploaderDB     = UpdateFilePath(os.path.join(IODir, 'Model Outputs', scenarioName, 'Summary Outputs'), inputsFrom) #'\\svpzemmatp0001\Merit Order Export Files\ReportUpload' 
doRename                = None

if scenarioName == 'Base Case': 
    readSequential = False
else: 
    readSequential = False

print(f'INPUTS before function call: [range,filen] {simulationRange} - {outputFileName} || [fileLoc, outputpath, DBoutputpath] {fileDir} - {DBExportPath} - {locReportUploaderDB} || [stndrdreports, dbreports, rename] {doStandardReports} - {doDBReports} - {doRename}')

Mod8bReporting.inputsFrom = inputsFrom
Mod8bReporting.collectFiles(outputFileName, simulationRange, fileDir, cloudLocation, DBExportPath, locReportUploaderDB, readSequential, doStandardReports, doDBReports, doRename, PoolSetup, reportConfigFile)

if scenarioName == 'Scenario Remit':
  print("Creating REMIT_Delta_Daily.csv")
  Mod8bReporting.CallRemit(nSims,cloudLocation,fileDir, scenarioName)
  print("Finished creating REMIT files !!!")

if scenarioName == 'Base Case':
    Mod8bReporting.Create_Coal_Monthly(cloudLocation,fileDir, scenarioName)


