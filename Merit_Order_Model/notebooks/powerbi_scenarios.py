# Databricks notebook source
PAT_TOKEN = dbutils.secrets.get(scope="secret_scope", key="ENVEROUS-GDM-LIB") 
# MAGIC %pip install git+https://$PAT_TOKEN@dev.azure.com/pzemdevops/BICC%20Data%20Science/_git/GDM_python
# MAGIC %pip install /dbfs/FileStore/libs/{Build.Repository.Name}/{Build.SourceBranchName}/merit_order_model-1.0-py3-none-any.whl

# COMMAND ----------

import os
import pandas as pd
import yaml
import sys
from pathlib import Path

# sys.path.insert(0, os.path.abspath("src/python"))

from odsl import ODSLPandasClient
import scenarios.gdm.utils as gdm_utils
import scenarios.gdm.constants as gdm_constants
import scenarios.entsoe.generation as entsoe_generation
import scenarios.inputs as inputs
import scenarios.outputs as outputs


# Set to False if you run this in the cloud and True if you run this locally
RUN_LOCAL = False


def determine_strategic_io(path: Path):
  """Determine the filepath for the latest strategic run."""
  files = os.listdir(path)
  year = sorted(files)[-1]
  month = sorted(os.listdir(path / year))[-1]
  rundate = sorted(os.listdir(path / year / month))[-1]
  strategic_model_outputs_path = path / year / month / rundate
  return strategic_model_outputs_path


def replace_scenario_columns(df: pd.DataFrame, mapping_dict: dict) -> pd.DataFrame:
    """Function to replace scenario column with more meaningful name. i.e. "Scenario 4" to "Reduced Nuclear DE"."""
    df["Scenario"] = df["Scenario"].replace(mapping_dict)
    return df


# Define config filepath based on boolean value RUN_LOCAL
if RUN_LOCAL:
    MODEL_INPUTS_DIR = Path("src/python/scenarios/sample_data/MOM/Prod_Base Case/2022/11/03/20221104010011/Model Inputs/Scenario Settings/Daily")
    MODEL_OUTPUTS_DIR = Path("src/python/scenarios/sample_data/MOM/Prod_Base Case/2022/11/03/20221104010011/Model Outputs")
    MODEL_FORECAST_HISTORY_FILEPATH = Path("src/python/scenarios/sample_data/mom_forecast_history.csv")
    EXPORT_DIR = Path()
    RUNDATE = pd.Timestamp("20221104010011")
    GDM_USER = "akaijser"
    GDM_PASSWORD = ""
else:
    # Strategic path folder in the cloud 
    STRATEGIC_DIR = Path("/dbfs/mnt/silver/MOM/Strategic/")
    # Get cloud location (i.e. "/dbfs/mnt/silver/MOM/Prod_Base Case/")
    dbutils.widgets.text("cloudLocation", "")
    CLOUD_LOCATION = Path(dbutils.widgets.get("cloudLocation"))
    print(f"Cloud location used: {CLOUD_LOCATION}")
    # Get shortfolderstring (i.e. "2022/08/02/20220803010006")
    dbutils.widgets.text("shortFolderString", "")
    SHORT_FOLDER_STRING = dbutils.widgets.get("shortFolderString")
    print(f"Used the following short folder string: {SHORT_FOLDER_STRING}")
    # Get cloud location of Model Outputs (i.e. "/dbfs/mnt/silver/MOM/Prod_Base Case/2022/08/02/20220803010006/Model Outputs")
    model_outputs_path_list = [CLOUD_LOCATION, SHORT_FOLDER_STRING, "Model Outputs"]
    MODEL_OUTPUTS_DIR = Path(CLOUD_LOCATION / SHORT_FOLDER_STRING / "Model Outputs")
    print(f"Identified the following cloud location for the Model Outputs: {MODEL_OUTPUTS_DIR}")
    # Get cloud location of Model Inputs (i.e. "/dbfs/mnt/silver/MOM/Prod_Base Case/2022/08/02/20220803010006/Model Inputs/Scenario Settings/Daily")
    model_inputs_path_list = [CLOUD_LOCATION, SHORT_FOLDER_STRING, "Model Inputs", "Scenario Settings", "Daily"]
    MODEL_INPUTS_DIR = Path(CLOUD_LOCATION / SHORT_FOLDER_STRING / "Model Inputs" / "Scenario Settings" / "Daily")
    print(f"Identified the following cloud location for the Model Inputs: {MODEL_INPUTS_DIR}")
    # Get cloud location of Strategic Model Outputs
    STRATEGIC_MODEL_OUTPUTS_DIR = determine_strategic_io(path=STRATEGIC_DIR) / "Model Outputs"
    print(f"Identified the following cloud location for the Strategic Model Outputs: {STRATEGIC_MODEL_OUTPUTS_DIR}")
    # Get cloud location of Strategic Model Inputs
    STRATEGIC_MODEL_INPUTS_DIR = determine_strategic_io(path=STRATEGIC_DIR) / "Model Inputs" / "Scenario Settings" / "Strategic"
    print(f"Identified the following cloud location for the Strategic Model Inputs: {STRATEGIC_MODEL_INPUTS_DIR}")
    # Get rundate widget (i.e. "20220803010006")
    dbutils.widgets.text("rundate", "")
    RUNDATE = pd.Timestamp(dbutils.widgets.get("rundate")) # generate pandas Timestamp object
    print(f"Used the following rundate string: {RUNDATE}")
    # Get Reuters day-ahead forecast history
    REUTERS_DA_FORECAST_FILEPATH = Path("/dbfs/mnt/silver/DATA_INGESTION/cleaned_data/POINTCONNECT/POWER/price_forecast.csv")
    # Get ENTSOE historical generation
    ENTSOE_GEN_FILEPATH = Path("/dbfs/mnt/silver/DATA_INGESTION/cleaned_data/ENTSOE/AggregatedGenerationPerType/allHistory/Actual_AggregatedGenerationPerType.csv")
    # Get filepath to config YML file
    config_filepath = Path("/dbfs/mnt/silver/MOM/Prod_Base Case/Inputdata/Config_Settings/powerbi_scenarios/config.yml")
    # Open YAML config file and extract variables
    with open(config_filepath) as c:
        config = yaml.load(c, Loader=yaml.BaseLoader)
    EXPORT_DIR = Path(config["EXPORT_PATH"])
    # Generate mom forecast history filepath
    MODEL_FORECAST_HISTORY_FILEPATH = EXPORT_DIR / "mom_forecast_history.csv"
    # Fetch OSL user + password from key vault
    APP_ID = dbutils.secrets.get(scope='secret_scope', key='odsl-app')
    SECRET_ID = dbutils.secrets.get(scope='secret_scope', key='odsl-secret')
    TENANT_ID = dbutils.secrets.get(scope='secret_scope', key='odsl-tenant')



# Creating a list of filepaths for each scenario to the inputs and outputs folder (incl. strategic run)
scenario_inputs_list = os.listdir(MODEL_INPUTS_DIR) # inputs
strategic_scenario_inputs_list = os.listdir(STRATEGIC_MODEL_INPUTS_DIR) # inputs

scenario_outputs_list = os.listdir(MODEL_OUTPUTS_DIR) # outputs
strategic_scenario_outputs_list = os.listdir(STRATEGIC_MODEL_OUTPUTS_DIR) # outputs

# Generate list of filepaths to model inputs/outputs directory for each scenario
scenario_inputs_filepaths_list = [Path(MODEL_INPUTS_DIR / scenario) for scenario in scenario_inputs_list]
strategic_scenario_inputs_filepaths_list = [Path(STRATEGIC_MODEL_INPUTS_DIR / scenario) for scenario in strategic_scenario_inputs_list]

scenario_outputs_filepaths_list = [Path(MODEL_OUTPUTS_DIR / scenario / "Summary Outputs") for scenario in scenario_outputs_list]
strategic_scenario_outputs_filepaths_list = [Path(STRATEGIC_MODEL_OUTPUTS_DIR / scenario / "Summary Outputs") for scenario in strategic_scenario_outputs_list]

# Extend the initial daily run model input/output filepath list with latest strategic run
scenario_inputs_filepaths_list.extend(strategic_scenario_inputs_filepaths_list)
scenario_outputs_filepaths_list.extend(strategic_scenario_outputs_filepaths_list)

# Empty lists to store scenario data
scenario_description_list = []
last_availability_list = []
forward_prices_list = []
forward_prices_spreads_list = []
forward_css_list = []
fuel_inputs_list = []
yearly_renewable_capacities_list = []
yearly_inputs_list = []
monthly_capacities_list = []
monthly_consumption_list = []
monthly_flows_list = []
hourly_flows_list = []
monthly_generation_list = []
monthly_prices_list = []
monthly_css_list = []
hourly_prices_list = []
hourly_average_prices_list = []
contract_prices_list = []
contract_prices_spreads_list = []
model_vs_forward_list = []
model_vs_forward_spreads_list = []
capture_prices_list = []
hourly_generation_list = []

# Loop over the input/export files of each scenarios
for input_path in scenario_inputs_filepaths_list:
    # Inputs
    scenario_inputs = inputs.ScenarioInputs(input_path)
    # Get descriptions
    scenario_description_list.append(inputs.ScenarioDescriptions(scenario_inputs).get_scenario_descriptions())
    # Get fuels 
    fuel_inputs_list.append(inputs.FuelPricesInputs(scenario_inputs).get_fuel_prices())
    # Get yearly inputs (PZEM renewable estimates NL)
    yearly_renewable_capacities_list.append(inputs.YearlyInputs(scenario_inputs).get_renewable_capacities())
    # Get yearly inputs of MOM
    yearly_inputs_list.append(inputs.YearlyInputs(scenario_inputs).get_yearly_inputs())

for output_path in scenario_outputs_filepaths_list:
    # Outputs
    scenario_outputs = outputs.ScenarioOutputs(output_path)
    # Get monthly capacity
    monthly_capacities_list.append(outputs.MonthlyCapacity(scenario_outputs).get_all_capacities())
    # Get monthly consumption
    monthly_consumption_list.append(outputs.MonthlyConsumption(scenario_outputs).get_consumption())
    # Get monthly flows
    monthly_flows_list.append(outputs.MonthlyFlows(scenario_outputs).get_flows())
    # Get hourly flows
    hourly_flows_list.append(outputs.HourlyFlows(scenario_outputs).get_flows())
    # Get monthly generation
    monthly_generation_list.append(outputs.MonthlyGeneration(scenario_outputs).get_all_generation())
    # Get hourly generation from first sims
    hourly_generation_list.append(outputs.HourlySimGeneration(scenario_outputs).get_all_generation())
    # Get monthly prices
    monthly_prices_list.append(outputs.MonthlyPrices(scenario_outputs).get_baseload_prices())
    # Get hourly prices
    hourly_prices_list.append(outputs.HourlyPrices(scenario_outputs).get_hourly_prices())
    # Get hourly average prices across all the sims
    hourly_average_prices_list.append(outputs.HourlyPrices(scenario_outputs).get_hourly_average_prices())
    # Contracts
    contract_prices_list.append(outputs.ContractOutputs(scenario_outputs, rundate=RUNDATE).get_all_contracts())
    contract_prices_spreads_list.append(outputs.ContractOutputs(scenario_outputs, rundate=RUNDATE).get_all_contracts(location_spread=True))
    # Get yearly capture prices
    capture_prices_list.append(outputs.YearlyCapturePrices(scenario_outputs).get_profile_discounts())

# Concatenating dataframes
scenario_description = pd.concat(scenario_description_list).drop_duplicates(subset='Scenario', keep='first') # Im dropping this to avoid crashing due to the fact that we import scenario descriptions from the strategic run as well
scenario_description_dict = scenario_description[["Scenario","Name"]].set_index("Scenario")["Name"].to_dict()

# Creating dataframes for inputs/outputs
fuel_inputs = pd.concat(fuel_inputs_list)
yearly_renewable_capacities = pd.concat(yearly_renewable_capacities_list)
yearly_inputs = pd.concat(yearly_inputs_list)
monthly_capacities = pd.concat(monthly_capacities_list)
monthly_consumption = pd.concat(monthly_consumption_list)
monthly_flows = pd.concat(monthly_flows_list)
hourly_flows = pd.concat(hourly_flows_list)
monthly_generation = pd.concat(monthly_generation_list)
monthly_prices = pd.concat(monthly_prices_list)
hourly_prices = pd.concat(hourly_prices_list)
hourly_average_prices = pd.concat(hourly_average_prices_list)
contract_prices = pd.concat(contract_prices_list)
contract_prices_spreads = pd.concat(contract_prices_spreads_list)
capture_prices = pd.concat(capture_prices_list)
hourly_generation = pd.concat(hourly_generation_list)

# Replace 
fuel_inputs = replace_scenario_columns(fuel_inputs, scenario_description_dict)
yearly_renewable_capacities = replace_scenario_columns(yearly_renewable_capacities, scenario_description_dict)
yearly_inputs = replace_scenario_columns(yearly_inputs, scenario_description_dict)
monthly_capacities = replace_scenario_columns(monthly_capacities, scenario_description_dict)
monthly_consumption = replace_scenario_columns(monthly_consumption, scenario_description_dict)
monthly_flows = replace_scenario_columns(monthly_flows, scenario_description_dict)
hourly_flows = replace_scenario_columns(hourly_flows, scenario_description_dict)
monthly_generation = replace_scenario_columns(monthly_generation, scenario_description_dict)
monthly_prices = replace_scenario_columns(monthly_prices, scenario_description_dict)
hourly_prices = replace_scenario_columns(hourly_prices, scenario_description_dict)
hourly_average_prices = replace_scenario_columns(hourly_average_prices, scenario_description_dict)
contract_prices = replace_scenario_columns(contract_prices, scenario_description_dict)
contract_prices_spreads = replace_scenario_columns(contract_prices_spreads, scenario_description_dict)
capture_prices = replace_scenario_columns(capture_prices, scenario_description_dict)
hourly_generation = replace_scenario_columns(hourly_generation, scenario_description_dict)


# COMMAND ----------

client = ODSLPandasClient(tenant_id=TENANT_ID, app_id=APP_ID, secret_id=SECRET_ID)

# DataFrames w/ forward model URIs for GDM
power_forward_model_uri_df = pd.DataFrame(gdm_constants.FORWARD_POWER_MODEL_URI_LIST, columns=["model_uri","contract_type","horizon","forward","loadtype","country"])
ttf_forward_model_uri_df = pd.DataFrame(gdm_constants.FORWARD_TTF_MODEL_URI_LIST, columns=["model_uri","contract_type","horizon","forward"])
eua_forward_model_uri_df = pd.DataFrame(gdm_constants.FORWARD_EUA_MODEL_URI_LIST, columns=["model_uri","contract_type","horizon","forward"])
# DataFrames w/ spot model URIs for GDM
power_spot_model_uri_df = pd.DataFrame(gdm_constants.SPOT_POWER_MODEL_URI_LIST, columns=["model_uri","forward","loadtype","country"])
ttf_spot_model_uri_df = pd.DataFrame(gdm_constants.SPOT_TTF_MODEL_URI_LIST, columns=["model_uri","forward"])
eua_spot_model_uri_df = pd.DataFrame(gdm_constants.SPOT_EUA_MODEL_URI_LIST, columns=["model_uri","contract_type","horizon","forward"])

# Get forwards
fwd_css_history_df = gdm_utils.create_css_forward_panel_data(client=client, forward_power_df=power_forward_model_uri_df, forward_ttf_df=ttf_forward_model_uri_df, forward_eua_df=eua_forward_model_uri_df)
latest_css_fwd_df = fwd_css_history_df[fwd_css_history_df["Date"]==fwd_css_history_df["Date"].sort_values().iloc[-1]].copy()

# Get dataframe w/ latest forwards vs latest MOM forecast
model_vs_forward = pd.merge(contract_prices, latest_css_fwd_df.drop("Contract String", axis=1), how="left", on=["Country","Full Contract","Load"])
model_vs_forward["CSS MOM"] = model_vs_forward["Power Forecast"] - (model_vs_forward["TTF Forward"]*1.95) - (model_vs_forward["EUA Forward"]*0.36)
model_vs_forward["Power Difference"] = model_vs_forward["Power Forecast"] - model_vs_forward["Power Forward"]
model_vs_forward["CSS Difference"] = model_vs_forward["CSS MOM"] - model_vs_forward["CSS Forward"]
# Only keep NL, DE, FR and BE
model_vs_forward = model_vs_forward[model_vs_forward["Country"].isin(["NL","DE","FR","BE"])]

# Get dataframe w/ latest location spreads
fwd_loc_spread_css_history_df = gdm_utils.extract_power_loc_spread_forward_panel_data(fwd_css_history_df)
latest_spread_css_fwd_df = fwd_loc_spread_css_history_df[fwd_loc_spread_css_history_df["Date"]==fwd_loc_spread_css_history_df["Date"].sort_values().iloc[-1]].copy()
css_spreads = pd.merge(contract_prices_spreads, latest_spread_css_fwd_df.drop("Contract String", axis=1), how="left", on=["Country","Full Contract","Load"])
css_spreads["Power Difference"] = css_spreads["Power Forecast"] - css_spreads["Power Forward"]

# Get historical prices
spot_css = gdm_utils.create_css_spot_panel_data(client, power_spot_model_uri_df, ttf_spot_model_uri_df, eua_spot_model_uri_df)
spot_css["Full Contract"] = spot_css["Date"].dt.strftime("%b") + "-" + spot_css["Date"].dt.strftime("%y")
spot_css = spot_css[~(spot_css["Load"]=="Peakload")]  # drop peakload since I don't need it
monthly_prices["Full Contract"] = monthly_prices["VALUEDATETIME"].dt.strftime("%b") + "-" + monthly_prices["VALUEDATETIME"].dt.strftime("%y")
model_vs_forward_historical_css = pd.merge(spot_css, monthly_prices, how="left", on=["Country","Full Contract"])
model_vs_forward_historical_css["MOM CSS"] = model_vs_forward_historical_css["Baseload"] - (model_vs_forward_historical_css["TTF Spot"]*1.95) - (model_vs_forward_historical_css["EUA Spot"]*0.36)

# Combine full MOM history and full CSS history
mom_history_df = pd.read_csv(MODEL_FORECAST_HISTORY_FILEPATH)
# Append latest forecast to mom history and delete duplicates
contract_prices_latest_base_case = contract_prices[contract_prices["Scenario"]=="Base Case"].copy()
contract_prices_latest_base_case.rename(columns={"Power Forecast":"Price"}, inplace=True)
mom_history_df = pd.concat([mom_history_df, contract_prices_latest_base_case])
mom_history_df.drop_duplicates(subset=["Rundate","Country","Contract String","Load"], keep="last", inplace=True)
mom_history_df.sort_values(by=["Rundate","Country","Contract String","Load"], inplace=True)
# Change dtype of forward history to string
fwd_css_history_df["Date"] = fwd_css_history_df["Date"].dt.strftime("%Y-%m-%d")
# Now we shift the EUA, TTF and Power forward settlement prices. Why? 
# Because the model is ran on 14/8/2023 at midnight and hence merging the 
# settlement prices on the same date doesn't make sense. The MOM after all
# did not know these settlement prices.
fwd_css_history_df["EUA Forward"] = fwd_css_history_df.sort_values("Date").groupby(["Country","Load","Full Contract"])["EUA Forward"].shift()
fwd_css_history_df["TTF Forward"] = fwd_css_history_df.sort_values("Date").groupby(["Country","Load","Full Contract"])["TTF Forward"].shift()
fwd_css_history_df["Power Forward"] = fwd_css_history_df.sort_values("Date").groupby(["Country","Load","Full Contract"])["Power Forward"].shift()
fwd_css_history_df["CSS Forward"] = fwd_css_history_df.sort_values("Date").groupby(["Country","Load","Full Contract"])["CSS Forward"].shift()
# Merge historical forward settlement prices w/ MOM history of forecasts
mom_vs_forward_history_df = pd.merge(fwd_css_history_df, mom_history_df, how="left", left_on=["Date","Country","Contract String","Full Contract","Load"], right_on=["Rundate","Country","Contract String","Full Contract","Load"])
mom_vs_forward_history_df["MOM CSS"] = mom_vs_forward_history_df["Price"] - (mom_vs_forward_history_df["TTF Forward"]*1.95) - (mom_vs_forward_history_df["EUA Forward"]*0.36)

# COMMAND ----------
entsoe_gen = pd.read_csv(ENTSOE_GEN_FILEPATH, sep=',')
entsoe_gen = entsoe_generation.HistoricalGeneration(entsoe_gen).get_all_generation()
model_vs_entsoe_gen = pd.merge(hourly_generation, entsoe_gen, how='inner', on=['date','country','fuel_type'])

# COMMAND ----------

# Import reuters DA forecast

def get_reuters_da_forecast(filepath: Path) -> pd.DataFrame:
    df = pd.read_csv(filepath)
    df.rename(columns={'ValueDate':'VALUEDATETIME'}, inplace=True)
    df['VALUEDATETIME'] = pd.to_datetime(df['VALUEDATETIME'], utc=True)
    # Convert UTC to CET (Central European Time)
    df['VALUEDATETIME'] = df['VALUEDATETIME'].dt.tz_convert('CET')
    df['VALUEDATETIME'] = df['VALUEDATETIME'].dt.strftime('%Y-%m-%d %H:%M:%S')
    df = df.melt(id_vars='VALUEDATETIME', value_name='power_forecast', var_name='country')
    df['country'] = df['country'].str.split('_').str[-1]
    # Add scenario name
    df.insert(loc=1, column='Scenario', value='Reuters EC OP')
    return df

# COMMAND ----------

def calculate_rmae(df: pd.DataFrame):
    df.sort_values(['Scenario','country','VALUEDATETIME'], inplace=True)
    df['power_spot'] = df['power_spot'].astype(float)
    df['power_forecast'] = df['power_forecast'].astype(float)

    empty_list = []
    unique_countries_list = pd.unique(df['country']).tolist() # get list of all countries available
    for country in unique_countries_list:
        tmp = df[df['country']==country].copy()
        unique_scenarios_list = pd.unique(tmp['Scenario']).tolist()

        for scenario in unique_scenarios_list:
            scen = tmp[tmp['Scenario']==scenario]
            scen['VALUEDATETIME'] = pd.to_datetime(scen['VALUEDATETIME'])
            scen['hour'] = scen['VALUEDATETIME'].dt.hour
            scen['month'] = scen['VALUEDATETIME'].dt.to_period('M')
            # Add a column for the day of the week (0=Monday, 1=Tuesday, ..., 6=Sunday)
            scen['day_of_week'] = scen['VALUEDATETIME'].dt.dayofweek
            # Create a new column 'shifted_value' based on the conditions you specified
            scen['power_spot_lagged'] = scen['power_spot']
            # For Tuesday, Wednesday, Thursday, and Friday (1, 2, 3, 4), shift by 24 hours
            scen.loc[scen['day_of_week'].isin([1, 2, 3, 4]), 'power_spot_lagged'] = scen['power_spot'].shift(24)
            # For Saturday and Sunday (5, 6), shift by 24*7 hours (1 week)
            scen.loc[scen['day_of_week'].isin([5, 6]), 'power_spot_lagged'] = scen['power_spot'].shift(24*7)
            # For Monday (0), shift by 24*3 hours
            scen.loc[scen['day_of_week'] == 0, 'power_spot_lagged'] = scen['power_spot'].shift(24*3)

            # Calculating rolling 30 RMAE 
            scen['abs_error'] = abs(scen['power_spot'] - scen['power_forecast'])
            scen['mae'] = scen['abs_error'].rolling(30*24).mean()
            # Calculating naive MAE
            scen['naive_abs_error'] = abs(scen['power_spot'] - scen['power_spot_lagged'])
            scen['mae_naive'] = scen['naive_abs_error'].rolling(30*24).mean()
            # Calculate relative mean abs error
            scen['rmae'] = round(scen['mae'] / scen['mae_naive'], 2)

            # Calculate monthly RMAE
            scen['monthly_mae'] = scen.groupby(['country','month'])['abs_error'].transform('mean')
            scen['monthly_mae_naive'] = scen.groupby(['country','month'])['naive_abs_error'].transform('mean')
            scen['monthly_rmae'] = round(scen['monthly_mae'] / scen['monthly_mae_naive'], 2)

            empty_list.append(scen)

    df = pd.concat(empty_list)
    df = df[['VALUEDATETIME','Scenario','country','power_forecast','power_spot','rmae','monthly_rmae']]
    return df

# COMMAND ----------

# Combine hourly forecasts with hourly spot
hourly_spot = gdm_utils.get_hourly_spot_timeseries(client=client)
# Add reuters forecasts as a seperate scenario
reuters = get_reuters_da_forecast(REUTERS_DA_FORECAST_FILEPATH)
hourly_average_prices = pd.concat([hourly_average_prices, reuters])
hourly_average_prices['VALUEDATETIME'] = pd.to_datetime(hourly_average_prices['VALUEDATETIME'])
# Merge scenarios (including reuters DA forecasts) with hourly spot results and calculate RMAE
avg_hourly_df = pd.merge(hourly_average_prices, hourly_spot, how="inner", left_on=["VALUEDATETIME","country"], right_on=["Date","country"])
avg_hourly_df = calculate_rmae(avg_hourly_df)

# COMMAND ----------

# Adding fuel category ranks to generation and capacity dataframe for Power BI use in charts
gen_dict_map = {
    "Nuclear": 1,
    "Biomass": 2,
    "Lignite": 3,
    "Coal": 4,
    "Gas": 5,
    "Oil": 6,
    "Hydro": 7,
    "Onshore Wind": 8,
    "Offshore Wind": 9,
    "Solar": 10,
    "Storage": 11,
    "Demand Response": 12,
    "Loss of Load": 13
}
monthly_generation["Rank"] = monthly_generation["Fuel"].map(gen_dict_map)

cap_dict_map = {
    "Nuclear": 1,
    "Biomass": 2,
    "Lignite": 3,
    "Coal": 4,
    "Gas": 5,
    "Oil": 6,
    "Demand Response": 7
}
monthly_capacities["Rank"] = monthly_capacities["Fuel"].map(cap_dict_map)

hourly_gen_dict_map = {
    "Nuclear": 1,
    "Biomass": 2,
    "Lignite": 3,
    "Coal": 4,
    "Gas": 5,
    "Oil": 6,
    "Hydro": 7,
    "Wind": 8,
    "Solar": 9,
}
model_vs_entsoe_gen['Rank'] = model_vs_entsoe_gen['fuel_type'].map(hourly_gen_dict_map)

# COMMAND ----------

# Add demand (consumption) to generation and capacity graphs
monthly_generation = pd.merge(monthly_generation, monthly_consumption, how="left", on=["Scenario","VALUEDATETIME","Country"])
monthly_capacities = pd.merge(monthly_capacities, monthly_consumption, how="left", on=["Scenario","VALUEDATETIME","Country"])

# COMMAND ----------

# Saving data
scenario_description.to_csv(EXPORT_DIR / "scenario_description.csv", index=False)
fuel_inputs.to_csv(EXPORT_DIR / "fuel_inputs.csv", index=False)
yearly_renewable_capacities.to_csv(EXPORT_DIR / "yearly_renewable_capacities.csv", index=False)
yearly_inputs.to_csv(EXPORT_DIR / "yearly_inputs.csv", index=False)
monthly_capacities.to_csv(EXPORT_DIR / "monthly_capacities.csv", index=False)
monthly_consumption.to_csv(EXPORT_DIR / "monthly_consumption.csv", index=False)
monthly_flows.to_csv(EXPORT_DIR  / "monthly_flows.csv", index=False)
hourly_flows.to_csv(EXPORT_DIR / "hourly_flows.csv", index=False)
monthly_generation.to_csv(EXPORT_DIR / "monthly_generation.csv", index=False)
monthly_prices.to_csv(EXPORT_DIR / "monthly_prices.csv", index=False)
hourly_prices.to_csv(EXPORT_DIR / "hourly_prices.csv", index=False)
model_vs_forward.to_csv(EXPORT_DIR / "model_vs_forward.csv", index=False)
mom_history_df.to_csv(EXPORT_DIR / "mom_forecast_history.csv", index=False)
mom_vs_forward_history_df.to_csv(EXPORT_DIR / "mom_vs_forward_forecast_history.csv", index=False)
model_vs_forward_historical_css.to_csv(EXPORT_DIR / "mom_vs_spot_css.csv", index=False)
avg_hourly_df.to_csv(EXPORT_DIR / "hourly_forecast_vs_spot.csv", index=False)
css_spreads.to_csv(EXPORT_DIR / "css_spreads.csv", index=False)
capture_prices.to_csv(EXPORT_DIR / "capture_prices.csv", index=False)
model_vs_entsoe_gen.to_csv(EXPORT_DIR / "model_vs_entsoe_gen.csv", index=False)