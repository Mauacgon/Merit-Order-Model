# Databricks notebook source
# MAGIC %pip install /dbfs/FileStore/libs/{Build.Repository.Name}/{Build.SourceBranchName}/merit_order_model-1.0-py3-none-any.whl

# COMMAND ----------
import pandas as pd
import os, re
import numpy as np
from glob import glob
from MOM import utils_mom_errors


# COMMAND ----------
# MAGIC %md 
# COMMAND ----------

BASE_PATH = '/dbfs/mnt/silver' 

try:
    dbutils.widgets.text("MOM_Location","/dbfs/mnt/silver/MOM/Prod_Base Case/") #location MOM run path
    MOM_Location   = os.path.join(dbutils.widgets.get("MOM_Location"))
    dbutils.widgets.text("MOM_FolderString","") #location MOM run path
    MOM_FolderString   = os.path.join(dbutils.widgets.get("MOM_FolderString"))
    dbutils.widgets.text("simulationRange","") 
    nSimsPred = int(dbutils.widgets.get("simulationRange"))
except:    
    MOM_Location = "/dbfs/mnt/silver/MOM/Prod_Base Case/"
    #MOM_FolderString = '2025/04/15/20250416002037_PRODRUN'
    MOM_FolderString = '2025/07/15/20250716002043_PROD'
    nSimsPred = 2

# Read a run of MOM
train_mom_path = os.path.join(MOM_Location, MOM_FolderString,'Model Outputs/Base Case')
pred_mom_path = os.path.join(MOM_Location, MOM_FolderString,'Model Outputs/Base Case')
PF_loc = os.path.join(MOM_Location, MOM_FolderString, 'Model Inputs/Scenario Settings/Daily/BASE CASE/PricesAndFlows2.csv')
print(train_mom_path, nSimsPred) 



# COMMAND ----------
# MAGIC %md 
# MAGIC ### Correct MOM prices for Errors 
# COMMAND ----------
# Fit the last 1 year and get determistic errors
resultNLPrices, fileExt, TrainDF, model_variable = utils_mom_errors.fitAndPredict(train_mom_path, pred_mom_path, nSimsPred, PF_loc)
resultNLPrices.reset_index(inplace=True)
# For now we are not adding the resampled error part
# Create non-dterminstic errors by resampling
#print('Getting the errors by resampling')
#resampledResiduals = utils_mom_errors.getResampledErrors_45_2(TrainDF, resultNLPrices, nSimsPred, model_variable)
# Adding non-determistic errors to the fitting values
for sim in range(1, nSimsPred+1):
  #resultNLPrices[f'{model_variable}_Error_Sim_{sim}'] = resampledResiduals[f'ResampledErrors_Sim_{sim}'].values
  resultNLPrices[f'POWERPRICES_NL_New_Sim_{sim}'] = resultNLPrices[f'POWERPRICES_NL_Sim_{sim}'] + resultNLPrices[f'{model_variable}_Fit_Sim_{sim}'] #+ resultNLPrices[f'{model_variable}_Error_Sim_{sim}']

#%%
#exportNL_Detailed = resultNLPrices[['VALUEDATETIME']+[col for col in resultNLPrices.columns if 'POWERPRICES_NL_' in col]].round(2).copy()

#prepare the files (error corrected) for export
fileExt = re.sub(r'Base Case/Daily_', 'Base Case/Summary Outputs/Daily_', fileExt)
NL_export_File = re.sub(r'BASE CASE_.*_.*_HourlyOutput1', 'BASE CASE_Hourly_WithErrors', fileExt)
BE_export_File = re.sub(r'Daily_', r'BE_Daily_', fileExt)
BE_export_File = re.sub(r'BASE CASE_.*_.*_HourlyOutput1', 'BASE CASE_Hourly_WithErrors', BE_export_File)

# COMMAND ----------
# MAGIC %md 
# MAGIC ### Export the results
# COMMAND ----------

# Export NL prices
NL_Cols = ['VALUEDATETIME'] + [col for col in resultNLPrices.columns if 'POWERPRICES_NL_New_Sim' in col]
NL_PricesWErrors = resultNLPrices[NL_Cols].copy()
NL_PricesWErrors.columns = NL_PricesWErrors.columns.str.replace('_New', '')
NL_PricesWErrors.round(2).to_csv(NL_export_File, index=False, sep=';')
print(f'Error corrected prices exported {NL_export_File}')

NL_Avg_Curve = NL_PricesWErrors.copy()
NL_Avg_Curve['POWERPRICES_NL_Sim_1'] = NL_Avg_Curve[[col for col in NL_Avg_Curve.columns if col.startswith('POWERPRICES_NL_Sim_')]].mean(axis=1)
NL_Avg_Curve[['VALUEDATETIME','POWERPRICES_NL_Sim_1']]
# Create the file for average curves based on error corrected sims
avgFName = re.sub(r'_Hourly', '_HourlyAverage', NL_export_File)
NL_Avg_Curve[['VALUEDATETIME','POWERPRICES_NL_Sim_1']].round(2).to_csv(avgFName, sep=';', index=False)

# Read the Belgian prices
# BE_Prices = resultNLPrices[['VALUEDATETIME'] + [col for col in resultNLPrices.columns if 'POWERPRICES_BE' in col]].copy()
# BE_PricesWErrors = pd.merge(left=BE_Prices, right=resampledResiduals, left_on=['VALUEDATETIME'], right_index=True)
# # Add NL errors in BE prices
# for sim in range(1, nSimsPred+1):
#   BE_PricesWErrors['POWERPRICES_BE_Sim_'+str(sim)] = BE_PricesWErrors['POWERPRICES_BE_Sim_'+str(sim)] + BE_PricesWErrors['ResampledErrors_Sim_'+str(sim)]

# exportCols = ['VALUEDATETIME'] + [col for col in BE_PricesWErrors.columns if 'POWERPRICES_BE' in col]
# BE_PricesExports = BE_PricesWErrors[exportCols].copy().round(2)
# #Export Belgian prices
# BE_PricesExports.to_csv(BE_export_File, index=False)
# print(f'Error corrected prices exported {BE_export_File}')
