# # -*- coding: utf-8 -*-
# """
# Created on Wed Oct 31 13:29:26 2018

# @author: WPA_016_Me_Or_P
# """

# import MOM.Mod10FB as fbMod
# import numpy as np

# def RelevelModule(hourlyCurve, relevelDate, Tstart, locationMLfiles, isProductionRun):
#     matlabEngineName    = 'FBMATLAB2'
#     eng, isStarted      = fbMod.StartMatlabSession(matlabEngineName)
   
#     if not isStarted:
#         print('No use to continue, matlab did not start, no connection established!')
#         raise ConnectionError('matlab connection failed')
        
# #    eng.cd(os.path.join(os.getcwd(),'ltmo'),nargout=0) #cd to the script directory if not there already
#     eng.cd(locationMLfiles) #cd to script directory if not there already
#     eng.clearvars(nargout=0)
        
# #    #don't bother using matlab.int32 or anything to convert first, do the conversion in matlab --> is quicker! 
#     eng.workspace['curve']              = hourlyCurve.tolist()
#     eng.workspace['relevel_date_og']    = relevelDate.strftime('%Y-%m-%d')
#     eng.workspace['Tstart']             = Tstart.strftime('%Y-%m-%d')
#     eng.workspace['isProductionRun_pyth']    = isProductionRun #watch out!! if true, uploads to GDM!!
   
#     eng.relevel_to_fwd(nargout=0)

#     relevelFactorsP      = np.zeros(len(hourlyCurve))
#     relevelFactors       = eng.workspace['factors']
    
#     #convert only the factors to numpy array:
#     for p in range(len(relevelFactors)):   
#         relevelFactorsP[p] = relevelFactors[p][1]
    
#     #replace historc values by ones
#     relevelFactorsP[:max((relevelDate-Tstart).days*24,0)]   = 1
#     return relevelFactorsP
