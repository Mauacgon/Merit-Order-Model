import os
import pandas as pd
import numpy as np
import pickle
import time
import scipy.io

def createPickle(file,fileName):
    out_s = open(fileName,'wb')
    pickle.dump(file, out_s)    
    out_s.close()
    print ("Created: " + fileName)
    
def readMatFile(simDir, file):
    def getStringValue(row):
        return row[0][0]
        
    # read the .mat file
    mat         = scipy.io.loadmat(os.path.join(simDir,file))
    
    # put the datevalues and simulations in df.
    dates       = pd.DataFrame(mat['dates'])
    dates       = dates.apply(getStringValue, axis = 1)
    simData     = pd.DataFrame(mat['sim'])
    headers     = mat['header_sim']
      
    # attach the DataFrames of the dates and simData to get exportSet
    simData     = simData.round(3)
    exportSet   = simData.assign(dates = dates.values)
    
    # Create list for the headers and attach to the df
    headers_list = []
    for colID in range(len(simData.columns)):
        getString       = str(headers[0][colID])
        adjustString    = getString[2:len(getString)-2]
        headers_list.append(adjustString)
    headers_list.append('DATE (CET[247])') 
    exportSet.columns   = headers_list
    
    # re-order the columns to get the date first
    headers_list    = headers_list[len(headers_list)-1:] + headers_list[:len(headers_list)-1]
    exportSet       = exportSet[headers_list]
    
    # re-order the columns to get the date first    
    demandCols      = {}
#    dataType        = {}
    for column in exportSet:
        if column[:6] == "DEMAND": 
            demandCols[column] = 0
#            dataType[column] = "int64"
#        elif column == 'DATE (CET[247])': 
#            dataType[column] = "object"
#        else:
#            dataType[column] = "float64"
    exportSet = exportSet.round(demandCols)
#    exportSet = exportSet.astype(dtype = dataType)
         
    # attach EmptyColumn
    exportSet['EmptyColumn'] = np.nan
    return exportSet
    
#simDir      = r"D:\Merit Order Operational - Python\Python\Model Inputs\Simulations\Sims 80 meter"

simDir      = r"D:\Merit Order Operational - Python\Python\Model Inputs\Simulations"
simRange    = range(1,501)
useMatFiles = True

doDaily     = False
doHourly    = True
doAvail     = False

for S in simRange:
    if doDaily:
        fileData        = pd.read_csv(os.path.join(simDir,"Fuels operational (kyos-fuel-sims-10695)\DailySim%s.csv" % (S)), delimiter = ';', decimal=',', na_values = ' ')
        fileName        = os.path.join(simDir,"Fuels operational (kyos-fuel-sims-10695)\DailySim%s.txt" % (S))
        createPickle(fileData, fileName)
    if doAvail:
        fileData        = pd.read_csv(os.path.join(simDir,"Availabilities\DailySim%s.csv" % (S)), delimiter = ';', decimal=',', na_values = ' ')
        fileName        = os.path.join(simDir,"Availabilities\DailySim%s.txt" % (S))
        createPickle(fileData, fileName)
    if doHourly:
        for Yr in range(2021,2028):
            startTime =  time.time()
            if useMatFiles: 
                fileData        = readMatFile(simDir,"Sims Q12021\HourlySim%s_%s.mat" % (S,Yr))            
                headers = fileData.columns.tolist()
                headers = [s.replace('UK','GB') for s in headers]
                fileData.columns = headers            
            else:
                fileData        = pd.read_csv(os.path.join(simDir,"Sims Q12021\HourlySim%s_%s.csv" % (S,Yr)), delimiter = ';', decimal=',', na_values = ' ')
            fileName        = os.path.join(simDir,"Sims Q12021\HourlySim%s_%s.txt" % (S,Yr))
            createPickle(fileData, fileName)
            print ("Reading simulation inputs: %.2f" % (time.time() - startTime))
            fileData        = fileData.set_index('DATE (CET[247])')   
#            if Yr == 2024:
#                del fileData['EmptyColumn']
#                if S == simRange[0]: 
#                    createAverage  = fileData/len(simRange)
#                else:
#                    createAverage += fileData/len(simRange)    
#        createAverage = createAverage.round(3)
#        createAverage.to_csv(simDir + '\Average.csv', sep = ';')
