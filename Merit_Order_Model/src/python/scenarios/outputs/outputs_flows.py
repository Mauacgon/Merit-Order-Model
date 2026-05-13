import pandas as pd
import numpy as np

from scenarios.outputs import ScenarioOutputs

pd.options.mode.chained_assignment = None


class MonthlyFlows:
    """Class to extract the flows from the monthly report file."""

    def __init__(self, scenario: ScenarioOutputs):
        self.scenario = scenario

    def get_flows(self) -> pd.DataFrame:
        """Extract monthly flows per country."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "FLOW" in col and "Mth" in col]
        # Set index and filter
        df.set_index("VALUEDATETIME", inplace=True)
        df = df[column_list]
        # Add scenario name
        df["Scenario"] = self.scenario.name
        # Pivot dataframe and change create separate columns
        df = df.reset_index().melt(
            id_vars=["VALUEDATETIME", "Scenario"], var_name="Country", value_name="Flow"
        )
        df["Country"] = df["Country"].str.split("_").str[1]
        df["Country From"] = df["Country"].str[:-2].str.strip()
        df["Country To"] = df["Country"].str[-2:].str.strip()
        # Get all unique countries in dataset
        countries = np.unique(df[["Country From", "Country To"]].values).tolist()
        # Extract net export values for all countries in dataset
        flows_df_list = []
        for country in countries:
            temp = df[(df["Country From"] == country) | (df["Country To"] == country)]
            # Multiply rows where country is the importing country by -1
            temp.loc[temp["Country From"] != country, "Flow"] = temp["Flow"] * -1
            temp.loc[temp["Country From"] != country, "Country To"] = temp[
                "Country From"
            ]
            temp.loc[temp["Country From"] != country, "Country From"] = country
            # Remove rows where country from and to are the same (i.e. from NL to NL)
            temp = temp[
                ~((temp["Country From"] == country) & (temp["Country To"] == country))
            ]
            # Remove UK values (non existent)
            temp = temp[
                ~((temp["Country From"] == "UK") | (temp["Country To"] == "UK"))
            ]
            flows_df_list.append(temp)
        # Create final dataframe
        df = pd.concat(flows_df_list)
        df["VALUEDATETIME"] = pd.to_datetime(df["VALUEDATETIME"], format="%Y-%m-%d")
        return df


class HourlyFlows:
    """Class to extract the flows from the hourly report file."""

    def __init__(self, scenario: ScenarioOutputs) -> None:
        self.scenario = scenario

    def get_flows(self) -> pd.DataFrame:
        """Extract hourly flows per country."""
        df = self.scenario.hourly_report.copy()
        column_list = [col for col in df.columns if "FLOW" in col and not "EXO_" in col]
        # Set index and filter
        df.set_index("VALUEDATETIME", inplace=True)
        df = df[column_list]
        # Add scenario name
        df["Scenario"] = self.scenario.name
        # Pivot dataframe and change create separate columns
        df = df.reset_index().melt(
            id_vars=["VALUEDATETIME", "Scenario"], var_name="Country", value_name="Flow"
        )
        df["Country"] = df["Country"].str.split("_").str[1]
        df["Country From"] = df["Country"].str[:-2].str.strip()
        df["Country To"] = df["Country"].str[-2:].str.strip()
        # Get all unique countries in dataset
        countries = np.unique(df[["Country From", "Country To"]].values).tolist()
        # Extract net export values for all countries in dataset
        flows_df_list = []
        for country in countries:
            temp = df[(df["Country From"] == country) | (df["Country To"] == country)]
            # Multiply rows where country is the importing country by -1
            temp.loc[temp["Country From"] != country, "Flow"] = temp["Flow"] * -1
            temp.loc[temp["Country From"] != country, "Country To"] = temp[
                "Country From"
            ]
            temp.loc[temp["Country From"] != country, "Country From"] = country
            # Remove rows where country from and to are the same (i.e. from NL to NL)
            temp = temp[
                ~((temp["Country From"] == country) & (temp["Country To"] == country))
            ]
            # Remove UK values (non existent)
            temp = temp[
                ~((temp["Country From"] == "UK") | (temp["Country To"] == "UK"))
            ]
            flows_df_list.append(temp)
        # Create final dataframe
        df = pd.concat(flows_df_list)
        df["VALUEDATETIME"] = pd.to_datetime(
            df["VALUEDATETIME"], format="%Y-%m-%d %H:%M:%S"
        )
        return df
