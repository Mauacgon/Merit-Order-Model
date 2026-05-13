# Databricks notebook source
# MAGIC %pip install /dbfs/FileStore/libs/MOM_Merit_Order_Model/main/merit_order_model-1.0-py3-none-any.whl

# COMMAND ----------

import pandas as pd
import os

from REMIT_EMAIL import config
from REMIT_EMAIL import prices
from REMIT_EMAIL import calculations
from REMIT_EMAIL.email_pzem import PZEMEmail

# COMMAND ----------

# Set to True if you are doing local development, set to False if you are running this on the cloud
# NOTE: you may have to rename the imports!
RUN_LOCAL = False


if RUN_LOCAL:
    # Retrieve filepath to sample csv from config file
    filepath = config.sample_filepath
    # Retrieve filepath to sample yml from config file
    filepath_yml = config.sample_yml_filepath
    # Retrieve sample rundate from config file
    rundate = config.sample_rundate
    # Get password and user
    USER = config._O365_USER
    PASS = config._O365_PASS
    print(f"RUN_LOCAL is set to True. Using sample data in: {filepath}\nUsing sample run date: {rundate}. Using configuration settings from {filepath_yml}.")
else:
    # Retrieve filepath to sample yml from config file
    filepath_yml = r'/dbfs/mnt/silver/MOM/Prod_Base Case/Inputdata/Config_Settings/REMIT_EMAIL/config.yml'
    # Get environment variable (i.e. production = "p", dev = "d")
    dbutils.widgets.text("environment", "")
    environment_string = dbutils.widgets.get("environment")
    # Get cloud location (i.e. "/dbfs/mnt/silver/MOM/Prod_Base Case/")
    dbutils.widgets.text("cloudLocation", "")
    cloud_location = dbutils.widgets.get("cloudLocation")
    # Get shortfolderstring (i.e. "2022/10/28/20221031010012")
    dbutils.widgets.text("shortFolderString", "")
    short_folder_string = dbutils.widgets.get("shortFolderString")
    # Get scenario name (i.e. "Scenario Remit")
    dbutils.widgets.text("scenarioName", "")
    scenario_name = dbutils.widgets.get("scenarioName")
    # Create full cloud location
    path_list = [cloud_location, short_folder_string, 'Model Outputs', scenario_name, 'Summary Outputs']
    cloud_loc = os.path.join(*path_list)
    # Retrieve full cloud address
    files_list = os.listdir(cloud_loc)
    daily_delta_string = [file for file in files_list if 'REMIT_Delta_Daily' in file][0]
    filepath = os.path.join(cloud_loc, daily_delta_string)
    # Get rundate widget
    dbutils.widgets.text("rundate", "")
    rundate = dbutils.widgets.get("rundate")
    # Get No-Reply Email password
    USER = dbutils.secrets.get(scope='secret_scope', key ='ds-e-mail-username')
    PASS = dbutils.secrets.get(scope='secret_scope', key ='ds-e-mail-password')
    print(f"RUN_LOCAL is set to False, using cloud inputs.\nEnvironment is {environment_string}.\nUsing filepath {filepath}\nand rundate {rundate}.\nUsing configuration settings from {filepath_yml}.")

# COMMAND ----------

def main():
    # Get configuration variables
    BASE_HORIZON_AND_THRESHOLDS, PEAK_HORIZON_AND_THRESHOLDS, EMAIL_LIST = config.read_config(filepath=filepath_yml)

    # Get baseload and peakload price deltas
    BASE_PRICES = prices.DailyDelta(filepath=filepath).extract_base_prices()
    PEAK_PRICES = prices.DailyDelta(filepath=filepath).extract_peak_prices()

    # Get baseload delta significance dataframe
    BASE_SIGNIFICANCE = calculations.calculate_significance(
        data=BASE_PRICES,
        loadtype="Base",
        rundate=rundate,
        horizon_and_threshold_dict=BASE_HORIZON_AND_THRESHOLDS,
    )
    # Get peakload price delta significance dataframe
    PEAK_SIGNIFICANCE = calculations.calculate_significance(
        data=PEAK_PRICES,
        loadtype="Peak",
        rundate=rundate,
        horizon_and_threshold_dict=PEAK_HORIZON_AND_THRESHOLDS,
    )
    
    # Determine environment (dev or prod) to add to email title
    environment = "PROD" if environment_string == "p" else "DEV"
    
    # Concatenate baseload and peakload prices into 1 dataframe
    df = pd.concat([BASE_SIGNIFICANCE, PEAK_SIGNIFICANCE], ignore_index=True)
    # Get count of scenarios that have exceeded thresholds
    COUNT_EXCEEDANCES = df.loc[df["Exceeded"] == True].count()["Exceeded"]

    # If there any threshold exceedence, send out an email
    if df["Exceeded"].any():
        # Only keep rows where threshold has been exceeded
        df = df.loc[df["Exceeded"] == True]
        # Send Email
        SUBJECT = f"({environment}) WARNING: REMIT price scenario difference exceeds thresholds in {COUNT_EXCEEDANCES} instances! (MOM run date: {rundate})"
        HTMLBODY = f"""
            <p style="font-size:16px;">
            Dear sir/madam,
            <br>
            <br>
            The price spread between the REMIT scenario and the Base Case scenario with rundate {rundate} exceeds the defined thresholds in {COUNT_EXCEEDANCES} instances. See the table below:
            <br>
            <br>
            </p>
            <body>{df.to_html(index=False)}</body>
            <p style="font-size:12px;">What is this check? The Merit Order Model forecasts power prices up to multiple years ahead for different scenarios, 
            one of which is the REMIT scenario in which the availability of the BS30 is decreased by 50 MW. If the REMIT scenario price simulations hint that 
            there there may be a significant price impact, this email is sent as a warning. For additional information or suggestions you can contact the Market Analysis team.</p> 
        """
    else:
        SUBJECT = f"({environment}) No thresholds were exceeded in the REMIT scenario (MOM run date: {rundate})"
        HTMLBODY = f"""
            <p style="font-size:16px;">
            Dear sir/madam,
            <br>
            <br>
            The differences between the Base Case and REMIT scenario prices did not exceed any thresholds. No further action is required.
            <br>
            <br>
            </p>
            <body>{df.to_html(index=False)}</body>
            <p style="font-size:12px;">What is this check? The Merit Order Model forecasts power prices up to multiple years ahead for different scenarios, 
            one of which is the REMIT scenario in which the availability of the BS30 is decreased by 50 MW. If the REMIT scenario price simulations hint that 
            there there may be a significant price impact, this email is sent as a warning. For additional information or suggestions you can contact the Market Analysis team.</p> 
        """
        
    # Send email
    em = PZEMEmail(
        config._O365_HOST, config._O365_PORT, USER, PASS
    )
    em.set_details(EMAIL_LIST, SUBJECT)
    em.set_htmlbody(HTMLBODY)
    em.send_message()
    del em

# COMMAND ----------

if __name__ == "__main__":
    main()