import pandas as pd
from functools import reduce

from scenarios.outputs import ScenarioOutputs


class YearlyCapturePrices:
    def __init__(self, scenario: ScenarioOutputs):
        self.scenario = scenario

    def extract_onshore_premia(self):
        """Extract onshore premia in panel data format."""
        df = self.scenario.yearly_output.copy()
        df.sort_values(by=["VALUEDATETIME","SIMULATIONID"], inplace=True)
        df.set_index(["VALUEDATETIME","SIMULATIONID"], inplace=True)
        cols = df.columns.to_list()
        ons_premia_cols = [col for col in cols if "OnshorePremia" in col]
        df = df[ons_premia_cols]
        df = pd.melt(df.reset_index(), id_vars=["VALUEDATETIME","SIMULATIONID"], var_name="Country", value_name="Premia")
        df["Country"] = df["Country"].str[-2:]
        df["Premia"] = df.groupby(["VALUEDATETIME","Country"])["Premia"].transform('mean')
        df.drop_duplicates(subset=["VALUEDATETIME","Country"], inplace=True)
        df = df[["VALUEDATETIME","Country","Premia"]]
        df.rename(columns={"VALUEDATETIME":"Year"}, inplace=True)
        df.insert(loc=0, column="Scenario", value=self.scenario.name)
        return df

    def extract_onshore_prod(self):
        """Extract total onshore production in panel data format."""
        df = self.scenario.yearly_output.copy()
        df.sort_values(by=["VALUEDATETIME","SIMULATIONID"], inplace=True)
        df.set_index(["VALUEDATETIME","SIMULATIONID"], inplace=True)
        cols = df.columns.to_list()
        ons_prod_cols = [col for col in cols if "OnshoreProd" in col]
        df = df[ons_prod_cols]
        df = pd.melt(df.reset_index(), id_vars=["VALUEDATETIME","SIMULATIONID"], var_name="Country", value_name="Prod")
        df["Country"] = df["Country"].str[-2:]
        df["Prod"] = df.groupby(["VALUEDATETIME","Country"])["Prod"].transform('mean')
        df.drop_duplicates(subset=["VALUEDATETIME","Country"], inplace=True)
        df = df[["VALUEDATETIME","Country","Prod"]]
        df.rename(columns={"VALUEDATETIME":"Year"}, inplace=True)
        df.insert(loc=0, column="Scenario", value=self.scenario.name)
        return df

    def get_onshore_capture_price(self):
        """Extract onshore wind capture prices in panel data format."""
        onshore_premia_df = self.extract_onshore_premia()
        onshore_prod_df = self.extract_onshore_prod()
        df = reduce(
            lambda left, right: pd.merge(
                left,
                right,
                on=["Scenario", "Country", "Year"],
                how="inner",
            ),
            [onshore_premia_df, onshore_prod_df],
        )
        df["Capture Price"] = df["Premia"] / df["Prod"]
        df["Renewable Type"] = "Onshore Wind"
        df = df[["Scenario","Year","Country","Renewable Type","Premia","Prod","Capture Price"]]
        return df

    def extract_offshore_premia(self):
        """Extract offshore premia in panel data format."""
        df = self.scenario.yearly_output.copy()
        df.sort_values(by=["VALUEDATETIME","SIMULATIONID"], inplace=True)
        df.set_index(["VALUEDATETIME","SIMULATIONID"], inplace=True)
        cols = df.columns.to_list()
        off_premia_cols = [col for col in cols if "OffshorePremia" in col]
        df = df[off_premia_cols]
        df = pd.melt(df.reset_index(), id_vars=["VALUEDATETIME","SIMULATIONID"], var_name="Country", value_name="Premia")
        df["Country"] = df["Country"].str[-2:]
        df["Premia"] = df.groupby(["VALUEDATETIME","Country"])["Premia"].transform('mean')
        df.drop_duplicates(subset=["VALUEDATETIME","Country"], inplace=True)
        df = df[["VALUEDATETIME","Country","Premia"]]
        df.rename(columns={"VALUEDATETIME":"Year"}, inplace=True)
        df.insert(loc=0, column="Scenario", value=self.scenario.name)
        return df

    def extract_offshore_prod(self):
        """Extract total offshore production in panel data format."""
        df = self.scenario.yearly_output.copy()
        df.sort_values(by=["VALUEDATETIME","SIMULATIONID"], inplace=True)
        df.set_index(["VALUEDATETIME","SIMULATIONID"], inplace=True)
        cols = df.columns.to_list()
        off_prod_cols = [col for col in cols if "OffshoreProd" in col]
        df = df[off_prod_cols]
        df = pd.melt(df.reset_index(), id_vars=["VALUEDATETIME","SIMULATIONID"], var_name="Country", value_name="Prod")
        df["Country"] = df["Country"].str[-2:]
        df["Prod"] = df.groupby(["VALUEDATETIME","Country"])["Prod"].transform('mean')
        df.drop_duplicates(subset=["VALUEDATETIME","Country"], inplace=True)
        df = df[["VALUEDATETIME","Country","Prod"]]
        df.rename(columns={"VALUEDATETIME":"Year"}, inplace=True)
        df.insert(loc=0, column="Scenario", value=self.scenario.name)
        return df

    def get_offshore_capture_price(self):
        """Extract offshore wind capture prices in panel data format."""
        offshore_premia_df = self.extract_offshore_premia()
        offshore_prod_df = self.extract_offshore_prod()
        df = reduce(
            lambda left, right: pd.merge(
                left,
                right,
                on=["Scenario", "Country", "Year"],
                how="inner",
            ),
            [offshore_premia_df, offshore_prod_df],
        )
        df["Capture Price"] = df["Premia"] / df["Prod"]
        df["Renewable Type"] = "Offshore Wind"
        df = df[["Scenario","Year","Country","Renewable Type","Premia","Prod","Capture Price"]]
        return df

    def extract_solar_premia(self):
        """Extract solar premia in panel data format."""
        df = self.scenario.yearly_output.copy()
        df.sort_values(by=["VALUEDATETIME","SIMULATIONID"], inplace=True)
        df.set_index(["VALUEDATETIME","SIMULATIONID"], inplace=True)
        cols = df.columns.to_list()
        solar_premia_cols = [col for col in cols if "SolarPremia" in col and not "SolarPremiaLoc_" in col]
        df = df[solar_premia_cols]
        df = pd.melt(df.reset_index(), id_vars=["VALUEDATETIME","SIMULATIONID"], var_name="Country", value_name="Premia")
        df["Country"] = df["Country"].str[-2:]
        df["Premia"] = df.groupby(["VALUEDATETIME","Country"])["Premia"].transform('mean')
        df.drop_duplicates(subset=["VALUEDATETIME","Country"], inplace=True)
        df = df[["VALUEDATETIME","Country","Premia"]]
        df.rename(columns={"VALUEDATETIME":"Year"}, inplace=True)
        df.insert(loc=0, column="Scenario", value=self.scenario.name)
        return df

    def extract_solar_prod(self):
        """Extract total solar production in panel data format."""
        df = self.scenario.yearly_output.copy()
        df.sort_values(by=["VALUEDATETIME","SIMULATIONID"], inplace=True)
        df.set_index(["VALUEDATETIME","SIMULATIONID"], inplace=True)
        cols = df.columns.to_list()
        solar_prod_cols = [col for col in cols if "SolarProd" in col and not "SolarProdLoc_" in col]
        df = df[solar_prod_cols]
        df = pd.melt(df.reset_index(), id_vars=["VALUEDATETIME","SIMULATIONID"], var_name="Country", value_name="Prod")
        df["Country"] = df["Country"].str[-2:]
        df["Prod"] = df.groupby(["VALUEDATETIME","Country"])["Prod"].transform('mean')
        df.drop_duplicates(subset=["VALUEDATETIME","Country"], inplace=True)
        df = df[["VALUEDATETIME","Country","Prod"]]
        df.rename(columns={"VALUEDATETIME":"Year"}, inplace=True)
        df.insert(loc=0, column="Scenario", value=self.scenario.name)
        return df

    def get_solar_capture_price(self):
        """Extract offshore wind capture prices in panel data format."""
        solar_premia_df = self.extract_solar_premia()
        solar_prod_df = self.extract_solar_prod()
        df = reduce(
            lambda left, right: pd.merge(
                left,
                right,
                on=["Scenario", "Country", "Year"],
                how="inner",
            ),
            [solar_premia_df, solar_prod_df],
        )
        df["Capture Price"] = df["Premia"] / df["Prod"]
        df["Renewable Type"] = "Solar"
        df = df[["Scenario","Year","Country","Renewable Type","Premia","Prod","Capture Price"]]
        return df

    def get_renewable_capture_prices(self):
        """Combine renewable capture prices."""
        onshore = self.get_onshore_capture_price()
        offshore = self.get_offshore_capture_price()
        solar = self.get_solar_capture_price()
        df = pd.concat([onshore, offshore, solar])
        return df

    def get_yearly_prices(self):
        """Get average annual baseload prices."""
        df = self.scenario.yearly_output.copy()
        df.sort_values(by=["VALUEDATETIME","SIMULATIONID"], inplace=True)
        df.set_index(["VALUEDATETIME","SIMULATIONID"], inplace=True)
        cols = df.columns.to_list()
        price_cols = [col for col in cols if "AveragePrice" in col]
        df = df[price_cols]
        df = pd.melt(df.reset_index(), id_vars=["VALUEDATETIME","SIMULATIONID"], var_name="Country", value_name="Price")
        df["Country"] = df["Country"].str[-2:]
        df["Price"] = df["Price"].astype(float)
        df["Price"] = df.groupby(["VALUEDATETIME","Country"])["Price"].transform('mean')
        df.drop_duplicates(subset=["VALUEDATETIME","Country"], inplace=True)
        df = df[["VALUEDATETIME","Country","Price"]]
        df.rename(columns={"VALUEDATETIME":"Year"}, inplace=True)
        return df

    def get_profile_discounts(self):
        """Get profile discounts.
        
        Calculated by taking the share of capture prices of annual baseload price.
        """
        capture_prices = self.get_renewable_capture_prices()
        yearly_prices = self.get_yearly_prices()
        df = pd.merge(capture_prices, yearly_prices, how="inner", on=["Country","Year"])
        df["Profile Discount"] = 100-((df["Capture Price"]/df["Price"])*100)
        return df