import pandas as pd
from functools import reduce

from scenarios.outputs import ScenarioOutputs

pd.options.mode.chained_assignment = None  # supresses SettingWithCopyWarning of pandas


class MonthlyCapacity:
    """Class to parse monthly capacities from monthly report file."""

    def __init__(self, scenario: ScenarioOutputs) -> None:
        self.scenario = scenario

    def _extract_capacity(
        self, df: pd.DataFrame, column_list: list, value_name: str
    ) -> pd.DataFrame:
        """Private method to extract capacity per fuel type.

        Args:
            df (DataFrame): monthly report dataframe.
            column_list (list): list of columns to extract.
            scenario (str): scenario name string.
            value_name (str): what the pivoted column should be named (i.e. "Offshore Wind" or "Solar").

        Returns:
            pandas DataFrame

        """
        # Set index and filter
        df.set_index("VALUEDATETIME", inplace=True)
        df = df[column_list]
        # Add scenario name
        df["Scenario"] = self.scenario.name
        # Pivot dataframe and change column names to country names
        df = df.reset_index().melt(
            id_vars=["VALUEDATETIME", "Scenario"],
            var_name="Country",
            value_name=value_name,
        )
        df["Country"] = df["Country"].str.split("_").str[0]
        df[value_name] = df[value_name].round(0)
        return df

    def get_nuclear_capacity(self) -> pd.DataFrame:
        """Extract nuclear capacities."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "CAP_NUCLEAR" in col]
        df = self._extract_capacity(
            df=df, column_list=column_list, value_name="Nuclear"
        )
        return df

    def get_coal_capacity(self) -> pd.DataFrame:
        """Extract coal capacities."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "CAP_COAL" in col]
        df = self._extract_capacity(df=df, column_list=column_list, value_name="Coal")
        return df

    def get_gas_capacity(self) -> pd.DataFrame:
        """Extract gas capacities."""
        df = self.scenario.monthly_report.copy()
        column_list = [
            col for col in df.columns if "CAP_GAS" in col and not "CAP_GASOIL" in col
        ]
        df = self._extract_capacity(df=df, column_list=column_list, value_name="Gas")
        return df

    def get_lignite_capacity(self) -> pd.DataFrame:
        """Extract lignite capacities."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "CAP_LIGNITE" in col]
        df = self._extract_capacity(
            df=df, column_list=column_list, value_name="Lignite"
        )
        return df

    def get_peat_capacity(self) -> pd.DataFrame:
        """Extract peat capacities."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "CAP_PEAT" in col]
        df = self._extract_capacity(
            df=df, column_list=column_list, value_name="Lignite"
        )
        return df

    def get_bfrefgas_capacity(self) -> pd.DataFrame:
        """Extract BF/REF gas capacities."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "CAP_BF/REF_GAS" in col]
        df = self._extract_capacity(df=df, column_list=column_list, value_name="Gas")
        return df

    def get_gasoil_capacity(self) -> pd.DataFrame:
        """Extract gasoil capacities."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "CAP_GASOIL" in col]
        df = self._extract_capacity(df=df, column_list=column_list, value_name="Oil")
        return df

    def get_hsfo_capacity(self) -> pd.DataFrame:
        """Extract HSFO capacities."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "CAP_HSFO" in col]
        df = self._extract_capacity(df=df, column_list=column_list, value_name="Oil")
        return df

    def get_lsfo_capacity(self) -> pd.DataFrame:
        """Extract LSFO capacities."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "CAP_LSFO" in col]
        df = self._extract_capacity(df=df, column_list=column_list, value_name="Oil")
        return df

    def get_biomass_capacity(self) -> pd.DataFrame:
        """Extract biomass capacities."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "CAP_BIOMASS" in col]
        df = self._extract_capacity(
            df=df, column_list=column_list, value_name="Biomass"
        )
        return df

    def get_waste_biomass_capacity(self) -> pd.DataFrame:
        """Extract biomass waste capacities."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "CAP_WASTE_BIOMASS" in col]
        df = self._extract_capacity(
            df=df, column_list=column_list, value_name="Biomass"
        )
        return df

    def get_demand_response_capacity(self) -> pd.DataFrame:
        """Extract demand response capacities."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "CAP_DEMAND_RESPONSE" in col]
        df = self._extract_capacity(
            df=df, column_list=column_list, value_name="Demand Response"
        )
        return df

    def _concatenate_fuel_categories(self, df_list: list, value_column: str):
        """Quick function to concatenate fuel categories.

        For example, "HSFO", "LSFO" and "Gasoil" should be summed and categorized as "Oil".

        """
        df = pd.concat(df_list)
        df[value_column] = df.groupby(["Scenario", "Country", "VALUEDATETIME"])[
            value_column
        ].transform("sum")
        df = df.drop_duplicates()
        return df

    def get_all_capacities(self) -> pd.DataFrame:
        """Extract all capacities."""
        nuclear = self.get_nuclear_capacity()
        coal = self.get_coal_capacity()
        gas = self.get_gas_capacity()
        lignite = self.get_lignite_capacity()
        peat = self.get_peat_capacity()
        bfrefgas = self.get_bfrefgas_capacity()
        gasoil = self.get_gasoil_capacity()
        hsfo = self.get_hsfo_capacity()
        lsfo = self.get_lsfo_capacity()
        biomass = self.get_biomass_capacity()
        biomass_waste = self.get_waste_biomass_capacity()
        demand_response = self.get_demand_response_capacity()

        # Concatenate same categories
        biomass = self._concatenate_fuel_categories(
            df_list=[biomass, biomass_waste], value_column="Biomass"
        )
        lignite = self._concatenate_fuel_categories(
            df_list=[lignite, peat], value_column="Lignite"
        )
        gas = self._concatenate_fuel_categories(
            df_list=[gas, bfrefgas], value_column="Gas"
        )
        oil = self._concatenate_fuel_categories(
            df_list=[gasoil, hsfo, lsfo], value_column="Oil"
        )

        df = reduce(
            lambda left, right: pd.merge(
                left, right, on=["Country", "VALUEDATETIME", "Scenario"], how="left"
            ),
            [nuclear, coal, gas, lignite, oil, biomass, demand_response],
        )
        df = df.melt(
            id_vars=["VALUEDATETIME", "Scenario", "Country"],
            var_name="Fuel",
            value_name="Capacity",
        )
        return df
