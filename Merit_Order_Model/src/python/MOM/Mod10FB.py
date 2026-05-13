# try:
#     import matlab
#     import matlab.engine
# except:
#     print('WARNING!! matlab not installed properly')
# import numpy as np
# import os
# import time
# from subprocess import Popen

# def FirstFBInput(T, FBStartDate, FBToDate, StepSizeD, nInterconnectors, NTCMatrix, FBDateIndex, Umax, nPriceRegions):
#     FBStartDate_excel = FBDateIndex[0]
#     FBDateIndex = FBDateIndex[1:]
#     nrDaysFromStartOfFBData = FBStartDate - FBStartDate_excel
#     assert FBStartDate >= FBStartDate_excel, "There is not enough data in the FB input matrix"
    
#     FBHour = -1
#     FBStart = T   
#     if FBStartDate > T: FBStart = FBStartDate
#     FBEnd = FBStart + StepSizeD - 1
#     if FBToDate < FBEnd: FBEnd = FBToDate
#     nFBHours = (FBEnd - FBStart + 1) * 24
    
#     nNTCConstrains = 0
#     for i in range(nInterconnectors):
#         if NTCMatrix[i].CouFrom > 3 or NTCMatrix[i].CouTo > 3:
#             nNTCConstrains += 1
    
#     if nNTCConstrains > 0:
#         NTCConstrains = np.zeros((nNTCConstrains * nFBHours,5), dtype=np.int32) 
#     else:
#         NTCConstrains = np.zeros((nFBHours, 5), dtype= np.int32)

#     Tindex = (FBStart - FBStartDate + nrDaysFromStartOfFBData)*24

#     if Tindex + nFBHours > len(FBDateIndex):
#         if Tindex > len(FBDateIndex):
#             nPTDFConstrains = FBDateIndex[len(FBDateIndex)-1] - FBDateIndex[len(FBDateIndex)-26]
#         else:
#             nPTDFConstrains = FBDateIndex[len(FBDateIndex)-1] - FBDateIndex[Tindex]
#     else:
#        nPTDFConstrains = FBDateIndex[Tindex + nFBHours] - FBDateIndex[Tindex]
    
#     nPTDFConstrains = nPTDFConstrains #+ (FBDateIndex[-1] - FBDateIndex[-24])*7
#     StackInput = np.zeros((nFBHours * Umax ,2), dtype = np.int32) 
#     ResLoadFB = np.zeros((nFBHours, nPriceRegions), dtype = np.int32)  
#     FBMatrix= np.zeros((nPTDFConstrains, nPriceRegions+2), dtype = float)
#     plantIndex      = np.zeros((nFBHours,nPriceRegions), dtype = np.int32)
    
#     return FBHour, nFBHours, nNTCConstrains, NTCConstrains, nPTDFConstrains, StackInput, ResLoadFB, FBMatrix, plantIndex
    
# def CreateFBInput(FBMatrix,FBMatrixInput, NTCConstrains, nNTCConstrains, FBHour, NTCMatrix, ResLoadFB,ResLoad, 
#                   StackInput, StackCumCapacity, StackPrice, nInterconnectors,Umax, Uprmax, nPriceRegions, Sth, 
#                   T,FBStartDate,FBDateIndex, H, D, plantIndex):
    
#     #TODO: CHECK if the module still works with multiple steps of 8 days!
#     FBStartDate_excel = FBDateIndex[0]
#     FBDateIndex = FBDateIndex[1:]
#     nrDaysPast = T - FBStartDate #T changes with every block of 8, FBStartDate doesn't
#     #print(nrDaysPast)
    
#     nrDaysFromStartOfFBData = FBStartDate - FBStartDate_excel
#     assert FBStartDate >= FBStartDate_excel, "There is not enough data in the FB input matrix"
    

#     #FBMatrixInput = FBMatrixInputUpd
#     #(FBStartDate - T) * 24 + H
#     #print(nrDaysFromStartOfFBData)
#     Tindex =  (nrDaysPast+nrDaysFromStartOfFBData)*24+H #(T-FBStartDate)* 24 + H
# #    if (T + D - FBStartDate) *24+1 > len(FBDateIndex):
# #        Tindex = len(FBDateIndex) -26*2 + H
# #    
    
#     CBStartRow = FBDateIndex[Tindex]
    
#     if FBStartDate > T:
#         FBHourindex = FBDateIndex[Tindex] - FBDateIndex[0]
#     else:
#         FBHourindex = FBDateIndex[Tindex] - FBDateIndex[nrDaysFromStartOfFBData*24]

#     for CB in range(FBDateIndex[Tindex + 1] - FBDateIndex[Tindex]):
#         FBMatrix[CB + FBHourindex, 0] = FBHour+1
#         FBMatrix[CB + FBHourindex, 1:5] = FBMatrixInput[CB + CBStartRow, 0:4]
#         FBMatrix[CB + FBHourindex, len(FBMatrix[1])-1] = FBMatrixInput[CB + CBStartRow, 4]
        
#         FBMatrix[CB +FBHourindex, 5:len(FBMatrix[1])-1] = np.nan
        
    
# #    Define the StackInput curve which consists of (Region, Marginal Price, Min Production, Max Production)
#     FBHourindex = FBHour * Umax
#     plantID= -1
#     for PR in range(nPriceRegions): 
#         SthTo = Sth[PR]
#         plantIndex[FBHour, PR] = FBHourindex + plantID + 1
        
# #        if PR == 0:
# #            print('Hour %d, Unit PR MAX: [%s]' % (FBHour, ', '.join(map(str, Uprmax))))
# #            
#         for U in range(Uprmax[PR]):
#             plantID += 1
#             #StackInput[FBHourindex + plantID, 0] = FBHour +1
#             #StackInput[FBHourindex + plantID, 1] = PR +1
#             #StackInput[FBHourindex + plantID, 1] = round(StackPrice[SthTo, PR, U+3])*100
#             #StackInput[FBHourindex + plantID, 3] = 0
#             #StackInput[FBHourindex + plantID, 2] = StackCumCapacity[SthTo, PR, U+3] - StackCumCapacity[SthTo, PR, U +2]
    
#             StackInput[FBHourindex + plantID, 0] = round(StackPrice[SthTo, PR, U+3]*100)
#             StackInput[FBHourindex + plantID, 1] = StackCumCapacity[SthTo, PR, U+3] - StackCumCapacity[SthTo, PR, U +2]
    
#     ResLoadFB[FBHour,:] = ResLoad[:]
      
#     if nNTCConstrains > 0:
#         FBHourindex = FBHour * nNTCConstrains
#         j = -1 
#         for i in range(nInterconnectors):
#             if NTCMatrix.PRFrom[i] >3 or NTCMatrix.PRTo[i] > 3:
#                 j = j + 1
#                 NTCConstrains[FBHourindex + j, 0] = FBHour + 1
#                 NTCConstrains[FBHourindex + j, 1] = NTCMatrix.PRFrom[i] +1
#                 NTCConstrains[FBHourindex + j, 2] = NTCMatrix.PRTo[i] +1
#                 NTCConstrains[FBHourindex + j, 3] = NTCMatrix.CapFrom[i]
#                 NTCConstrains[FBHourindex + j, 4] = NTCMatrix.CapTo[i]
    
#     return NTCConstrains, StackInput, ResLoadFB, FBMatrix, plantIndex

# def FlowBasedModule(ResLoadFB, StackInput, FBMatrix, nFBHours, nPriceRegions, StepSizeHR, T, FBToDate, FBStartDate, NTCConstrains, plantIndex):

# #    UnitProduction = np.zeros((nFBHours,Umax))
# #   ActCon= np.zeros((nFBHours, 100))
#     FBPrices            = np.zeros(((FBToDate - FBStartDate + 1) * 24, nPriceRegions+1))
#     FBImports           = np.zeros(((FBToDate - FBStartDate + 1) * 24, nPriceRegions))
#     CountryPosition_fb  = np.zeros((nFBHours, nPriceRegions))
#     CountryPosition_ntc = np.zeros((nFBHours, len(NTCConstrains[1])))
#     TempEPrice          = np.zeros((nFBHours, nPriceRegions))
    
    
#     tic = time.clock()
#     matlabEngineName = 'FBMATLAB2'
#     eng, isStarted = StartMatlabSession(matlabEngineName)
#     if not isStarted:
#         print('No use to continue, matlab did not start, no connection established!')
#         raise ConnectionError('matlab connection failed')
#     eng.cd(os.path.join(os.getcwd(),'ltmo'),nargout=0) #cd to the script directory if not there already
#     eng.clearvars(nargout=0)
    
#     print('CONNECT TIME: ' + str(time.clock() - tic))

#     print('Stackinput size: ', StackInput.shape)
#     print('FBMatrix size: ', FBMatrix.shape)
#     print('ResLoadFB size: ', ResLoadFB.shape)
#     print('NTCConstrains size: ', NTCConstrains.shape)
#     print('plantIndex size: ', plantIndex.shape)
    
    
#     FBMatrix_ML            = FBMatrix.tolist()
#     ResLoadFB_ML           = ResLoadFB.tolist()
#     NTCConstraints_ML      = NTCConstrains.tolist()
#     plantIndex_ML          = plantIndex.tolist();
#     StackInput_ML          = StackInput.tolist()
    
#     #don't bother using matlab.int32 or anything to convert first, do the conversion in matlab --> is quicker!
    
#     eng.workspace['StackInput_i'] = StackInput_ML
#     eng.workspace['FBMatrix_i'] = FBMatrix_ML
#     eng.workspace['ResLoadFB_i'] = ResLoadFB_ML
#     eng.workspace['NTCConstraints_i'] = NTCConstraints_ML
#     eng.workspace['plantIndex_i'] = plantIndex_ML
#     print('TOTAL TIME SENDING DATA: ' + str(time.clock() - tic))
   
#     eng.ComputeFB(nargout=0)
#     print('TOTAL CALC TIME: ' + str(time.clock() - tic))
    
#     TempEPrice          = eng.workspace['TempEPrice']
#     CountryPosition_fb  = eng.workspace['CountryPosition_fb']
#     #CountryPosition_ntc = eng.workspace['CountryPosition_ntc']    
#     print('TOTAL TIME SENDING BACK DATA: ' + str(time.clock() - tic))
   
#     Tfb         = 0
#     Hindex      = -1
#     for H in range(StepSizeHR):                                                     #Initial Model Run
#         D = H // 24
#         if T + D- 1 <= FBToDate and T + D - 1 >= FBStartDate:
#             Hindex             += 1
#             Tfb                 = (T - FBStartDate) * 24 + H 
#             FBPrices[Tfb, 0]    = T + (H / 24)
#             FBImports[Tfb, 0]   = T + (H / 24)
#             FBPrices[Tfb, 1:]   = TempEPrice[Hindex][:nPriceRegions]
#             FBImports[Tfb, 1:5]  = CountryPosition_fb[Hindex][:4]
    
#     print('TOTAL FB TIME: ' + str(time.clock() - tic))
#     print('\n')
#     return FBPrices, FBImports

# #Very ugly function with a lot of try/excepts to catch the matlab engine
# def StartMatlabSession(engineName):
#     isStarted = False
#     try:
#         try:
#             eng.workspace['xTestVar1'] = 9 #test if the connection is up and running already - this is for debugging if ENG exists
#             isStarted = True
#         except:
#             eng = matlab.engine.connect_matlab(engineName)
#             isStarted = True
#     except matlab.engine.EngineError:
#         print('WARNING: MATLAB IS NOT AVAILABLE AT THE MOMENT PLEASE START A MATLAB AND SHARE IT WITH: matlab.engine.shareEngine(\'FBMATLAB2\')')  
#         #Kill all matlab processes
#         os.system("taskkill /f /im matlab.exe")
#         cmd = "matlab.engine.shareEngine('%s');" % engineName
#         p = Popen(['matlab'] + ['-r'] + [cmd])
#         maxTries = 10
#         nTries = 0
#         while(True):
#             nTries += 1
#             time.sleep(2)
#             try:
#                 eng = matlab.engine.connect_matlab(engineName)
#                 time.sleep(15)
#                 isStarted = True
#                 break
#             except:
#                 print('Wait another second')            
#             if nTries+1 > maxTries: #check if the next try is above the ntries
#                 print('Tried %d times to startup a matlab session but failed' % maxTries)
                
#     return eng, isStarted
                    
# if __name__ == "__main__":
#     #Test FB module on its own
    
#     ## DEBUG -----
#     #https://nl.mathworks.com/help/matlab/matlab_external/matlab-arrays-as-python-variables.html
#     #Installation:
#         #        cd "matlabroot\extern\engines\python"
#         #python setup.py install
#     #Share current matlab session: 
#     #Command in matlab: matlab.engine.shareEngine, matlab.engine.engineName, matlab.engine.isEngineShared
#     #==> SO type in ML:  matlab.engine.shareEngine('FBMATLAB')
#     #eng = matlab.engine.connect_matlab() #connect python to this matlab session
#     # newEngine = matlab.engine.connect_matlab('MATLAB_13232') #or use connection by name
    
#     #Startup matlab
#     #eng                 = matlab.engine.start_matlab()  
#     #eng = matlab.engine.start_matlab("-desktop")
    
#     #Usage: script -
# #    eng.triarea(nargout=0) #triaarea is a script
# #    ret = eng.triarea(1.0,5.0, nargout=3) #triaarea is a function, ret is a tuple
# #    
# #    matlab.double(StackInput.tolist()) #convert python variable to matlab variable
# #    
# #    #use workspace:
# #    eng.workspace['y'] = x
# #    a = eng.eval('sqrt(y)')
#     import time
#     tic = time.clock()
#     eng                 = matlab.engine.start_matlab() 
#     toc = time.clock()
#     print('load ML engine ' + str(toc - tic))
    
#     nCols = 10
#     a = np.zeros((1000,nCols))
#     b = np.zeros((1000,nCols))
#     c = np.zeros((1000,nCols))
#     d = np.zeros((1000,nCols))
#     toc = time.clock()
#     print('Create python matrices ' + str(toc - tic))
    
#     eng.workspace['a'] = matlab.double(a.tolist())
#     eng.workspace['b'] = matlab.double(b.tolist())
#     eng.workspace['c'] = matlab.double(c.tolist())
#     eng.workspace['d'] = matlab.double(d.tolist())
#     toc = time.clock()
    
#     z = eng.eval('a + b + c + d;')
#     toc = time.clock()
#     print('Eval in matlab +return: ' + str(toc - tic))
    
#     toc = time.clock()
#     aa = matlab.double(a.tolist())
#     bb = matlab.double(b.tolist())
#     cc = matlab.double(c.tolist())
#     dd = matlab.double(d.tolist())
#     print('Sent to ML 2 ' + str(toc - tic))
    
#     eng.TestFunction(aa,bb,cc,dd)
#     toc = time.clock()
#     print('Eval in matlab +return: ' + str(toc - tic))
    
    

    