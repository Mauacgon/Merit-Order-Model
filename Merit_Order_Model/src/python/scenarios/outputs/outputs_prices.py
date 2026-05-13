import pandas as pd
import pytz
from functools import reduce

from scenarios.outputs import ScenarioOutputs

pd.options.mode.chained_assignment = None  # supresses SettingWithCopyWarning of pandas


class MonthlyPrices:
    def __init__(self, scenario: ScenarioOutputs):
        self.scenario = scenario

    def _extract_power_prices(
        self, df: pd.DataFrame, column_list: list, value_name: str
    ):
        """Extracts baseload/peakload prices and pivots dataframe.

        Parameters
        ----------
        df : pd.DataFrame
            Monthly report dataframe.
        column_list : list
            List of columns to extract.
        scenario : str
            Scenario name string.
        value_name : str
            What the price column should be named (i.e. "Baseload" or "Peakload").

        Returns:
        --------
        pd.DataFrame
            DataFrame w/ scenario name, baseload/peakload prices.

        """
        # Set index and filter
        df.set_index("VALUEDATETIME", inplace=True)
        df = df[column_list]
        # Add scenario name
        df["Scenario"] = self.scenario.name
        # Pivot dataframe and change baseload column names to country names
        df = df.reset_index().melt(
            id_vars=["VALUEDATETIME", "Scenario"],
            var_name="Country",
            value_name=value_name,
        )
        df["Country"] = df["Country"].str.split("_").str[-1]
        df[value_name] = df[value_name].round(2)
        df["VALUEDATETIME"] = pd.to_datetime(df["VALUEDATETIME"], format="%Y-%m-%d")
        return df

    def get_baseload_prices(self):
        """Generates monthly baseload price dataset for Power BI."""
        # Get price columns and filter
        df = self.scenario.monthly_report.copy()
        column_list = [
            col
            for col in df.columns
            if "POWERPRICES" in col
            if "Base" in col and not "PCTL" in col
        ]
        df = self._extract_power_prices(
            df=df, column_list=column_list, value_name="Baseload"
        )
        return df

    def get_peakload_prices(self):
        """Generates monthly baseload price dataset for Power BI."""
        # Get price columns and filter
        df = self.scenario.monthly_report.copy()
        column_list = [
            col
            for col in df.columns
            if "POWERPRICES" in col
            if "Peak" in col and not "PCTL" in col and not "OffPeak" in col
        ]
        df = self._extract_power_prices(
            df=df, column_list=column_list, value_name="Peakload"
        )
        return df

    def get_baseload_location_spreads(self):
        """Calculate hardcoded baseload location spreads (NLDE, NLFR, NLBE, DEBE, BEFR, DEFR)."""
        df = self.get_baseload_prices()
        # Pivot dataframe and calculate spreads
        df = df.pivot(
            index=["VALUEDATETIME", "Scenario"], columns="Country", values="Baseload"
        )
        df = df[["NL", "BE", "FR", "DE"]]
        df["NL-DE"] = df["NL"] - df["DE"]
        df["NL-FR"] = df["NL"] - df["FR"]
        df["NL-BE"] = df["NL"] - df["BE"]
        df["DE-BE"] = df["DE"] - df["BE"]
        df["DE-FR"] = df["DE"] - df["FR"]
        df["BE-FR"] = df["BE"] - df["FR"]
        df = df[["NL-DE", "NL-FR", "NL-BE", "DE-BE", "DE-FR", "BE-FR"]]
        # Melt dataframe and create panel data
        df = df.reset_index().melt(
            id_vars=["VALUEDATETIME", "Scenario"],
            var_name="Country",
            value_name="Baseload",
        )
        return df

    def get_peakload_location_spreads(self):
        """Calculate hardcoded peakload location spreads (NLDE, NLFR, NLBE, DEBE, BEFR, DEFR)."""
        df = self.get_peakload_prices()
        # Pivot dataframe and calculate spreads
        df = df.pivot(
            index=["VALUEDATETIME", "Scenario"], columns="Country", values="Peakload"
        )
        df = df[["NL", "BE", "FR", "DE"]]
        df["NL-DE"] = df["NL"] - df["DE"]
        df["NL-FR"] = df["NL"] - df["FR"]
        df["NL-BE"] = df["NL"] - df["BE"]
        df["DE-BE"] = df["DE"] - df["BE"]
        df["DE-FR"] = df["DE"] - df["FR"]
        df["BE-FR"] = df["BE"] - df["FR"]
        df = df[["NL-DE", "NL-FR", "NL-BE", "DE-BE", "DE-FR", "BE-FR"]]
        # Melt dataframe and create panel data
        df = df.reset_index().melt(
            id_vars=["VALUEDATETIME", "Scenario"],
            var_name="Country",
            value_name="Peakload",
        )
        return df


class ContractOutputs(MonthlyPrices):
    def __init__(self, scenario: ScenarioOutputs, rundate: pd.Timestamp):
        self.scenario = scenario
        self.rundate = rundate

    def get_monthly_contracts(self, loadtype: str):
        """Get the monthly prices and contract strings."""
        if loadtype == "baseload":
            df = self.get_baseload_prices()
            price_column = "Baseload"
        if loadtype == "peakload":
            df = self.get_peakload_prices()
            price_column = "Peakload"
        # Create datetime column
        df["VALUEDATETIME"] = pd.to_datetime(df["VALUEDATETIME"], format="%Y-%m-%d")
        # Generate monthly prices (mean per quarter)
        df = (
            df.set_index("VALUEDATETIME")
            .groupby(["Scenario", "Country"])[price_column]
            .resample("M")
            .mean()
            .round(2)
        )
        df = df.to_frame().reset_index()
        # Add year and month column
        df["Year"] = df["VALUEDATETIME"].dt.year
        df["Month"] = df["VALUEDATETIME"].dt.month
        # Filter dataframe based on starting date and end date (1 month ahead to 6 months ahead (7-1))
        if (
            self.rundate.is_month_end
        ):  # if 31-7 (month end), then it will give 31-8 as "next" month hence we set it to "* 0" to get the right date
            start = self.rundate + (pd.tseries.offsets.MonthEnd() * 0)
            end = self.rundate + (pd.tseries.offsets.MonthEnd() * 6)
        else:
            start = self.rundate + (pd.tseries.offsets.MonthEnd() * 1)
            end = self.rundate + (pd.tseries.offsets.MonthEnd() * 7)
        # Filter based on start and end date
        df = df[(df["VALUEDATETIME"] > start) & (df["VALUEDATETIME"] < end)]
        df["Contract"] = (
            "M" + df["Month"].astype("str") + " " + df["Year"].astype("str")
        )
        # Create contract mapping
        unique_contracts = df.Contract.unique().tolist()
        sequence_list = list(range(1, len(unique_contracts) + 1))
        contract_mapping_dict = dict(zip(unique_contracts, sequence_list))
        # Map contracts
        df["Contract String"] = "M0" + df["Contract"].map(contract_mapping_dict).astype(
            "str"
        )
        # Generate monthly contract string like Dec-22
        df["Full Contract"] = (
            df["VALUEDATETIME"].dt.strftime("%b")
            + "-"
            + df["VALUEDATETIME"].dt.strftime("%y")
        )
        # Drop redundant columns
        df = df[
            ["Scenario", "Country", price_column, "Full Contract", "Contract String"]
        ]
        return df

    def get_quarterly_contracts(self, loadtype: str):
        """Get the quarterly prices and contract strings."""
        if loadtype == "baseload":
            df = self.get_baseload_prices()
            price_column = "Baseload"
        if loadtype == "peakload":
            df = self.get_peakload_prices()
            price_column = "Peakload"
        # Create datetime column
        df["VALUEDATETIME"] = pd.to_datetime(df["VALUEDATETIME"], format="%Y-%m-%d")
        # Generate quarterly prices (mean per quarter)
        df = (
            df.set_index("VALUEDATETIME")
            .groupby(["Scenario", "Country"])[price_column]
            .resample("Q")
            .mean()
            .round(2)
        )
        df = df.to_frame().reset_index()
        # Add year and quarter column
        df["Year"] = df["VALUEDATETIME"].dt.year
        df["Quarter"] = df["VALUEDATETIME"].dt.quarter
        # Filter dataframe based on starting date and end date (1 quarter ahead to 6 quarters ahead (7-1))
        if (
            self.rundate.is_quarter_end
        ):  # if 30-6 (quarter end), then it will give 30-9 as "next" quarter hence we set it to "* 0" to get the right date (returns 30-6)
            start = self.rundate + (pd.tseries.offsets.QuarterEnd() * 0)
            end = self.rundate + (pd.tseries.offsets.QuarterEnd() * 6)
        else:
            start = self.rundate + (pd.tseries.offsets.QuarterEnd() * 1)
            end = self.rundate + (pd.tseries.offsets.QuarterEnd() * 7)
        df = df[(df["VALUEDATETIME"] > start) & (df["VALUEDATETIME"] < end)]
        df["Contract"] = (
            "Q" + df["Quarter"].astype("str") + " " + df["Year"].astype("str")
        )
        # Create contract mapping
        unique_contracts = df.Contract.unique().tolist()
        sequence_list = list(range(1, len(unique_contracts) + 1))
        contract_mapping_dict = dict(zip(unique_contracts, sequence_list))
        # Map contracts
        df["Contract String"] = "Q0" + df["Contract"].map(contract_mapping_dict).astype(
            "str"
        )
        # Generate quarterly contract string like Q1-23
        df["Full Contract"] = (
            "Q"
            + df["Quarter"].astype("str")
            + "-"
            + pd.to_datetime(df["Year"], format="%Y").dt.strftime("%y")
        )
        # Drop redundant columns
        df = df[
            ["Scenario", "Country", price_column, "Full Contract", "Contract String"]
        ]
        return df

    def get_yearly_contracts(self, loadtype: str):
        """Get the quarterly prices and contract strings."""
        if loadtype == "baseload":
            df = self.get_baseload_prices()
            price_column = "Baseload"
        if loadtype == "peakload":
            df = self.get_peakload_prices()
            price_column = "Peakload"
        # Create datetime column
        df["VALUEDATETIME"] = pd.to_datetime(df["VALUEDATETIME"], format="%Y-%m-%d")
        # Generate yearly prices (mean per year)
        df = (
            df.set_index("VALUEDATETIME")
            .groupby(["Scenario", "Country"])[price_column]
            .resample("Y")
            .mean()
            .round(2)
        )
        df = df.to_frame().reset_index()
        df["Contract"] = df["VALUEDATETIME"].dt.year
        # Filter dataframe based on starting date and end date (1 year ahead to 4 years ahead (5-1))
        if (
            self.rundate.is_year_end
        ):  # if 30-6 (quarter end), then it will give 30-9 as "next" quarter hence we set it to "* 0" to get the right date (returns 30-6)
            start = self.rundate + (pd.tseries.offsets.YearEnd() * 0)
            end = self.rundate + (pd.tseries.offsets.YearEnd() * 4)
        else:
            start = self.rundate + (pd.tseries.offsets.YearEnd() * 1)
            end = self.rundate + (pd.tseries.offsets.YearEnd() * 5)
        df = df[(df["VALUEDATETIME"] > start) & (df["VALUEDATETIME"] < end)]
        # Create contract mapping
        unique_contracts = df["Contract"].unique().tolist()
        sequence_list = list(range(1, len(unique_contracts) + 1))
        contract_mapping_dict = dict(zip(unique_contracts, sequence_list))
        # Map contracts
        df["Contract String"] = "Y0" + df["Contract"].map(contract_mapping_dict).astype(
            "str"
        )
        # Generate quarterly contract string like Q1-23
        df["Full Contract"] = "Cal-" + pd.to_datetime(
            df["Contract"], format="%Y"
        ).dt.strftime("%y")
        # Drop redundant columns
        df = df[
            ["Scenario", "Country", price_column, "Full Contract", "Contract String"]
        ]
        return df

    def get_monthly_spread_contracts(self, loadtype: str) -> pd.DataFrame:
        """Get the monthly country spreads and contract strings."""
        if loadtype == "baseload":
            df = self.get_baseload_location_spreads()
            price_column = "Baseload"
        if loadtype == "peakload":
            df = self.get_peakload_location_spreads()
            price_column = "Peakload"
        # Create datetime column
        df["VALUEDATETIME"] = pd.to_datetime(df["VALUEDATETIME"], format="%Y-%m-%d")
        # Generate monthly prices (mean per quarter)
        df = (
            df.set_index("VALUEDATETIME")
            .groupby(["Scenario", "Country"])[price_column]
            .resample("M")
            .mean()
            .round(2)
        )
        df = df.to_frame().reset_index()
        # Add year and month column
        df["Year"] = df["VALUEDATETIME"].dt.year
        df["Month"] = df["VALUEDATETIME"].dt.month
        # Filter dataframe based on starting date and end date (1 month ahead to 6 months ahead (7-1))
        if (
            self.rundate.is_month_end
        ):  # if 31-7 (month end), then it will give 31-8 as "next" month hence we set it to "* 0" to get the right date
            start = self.rundate + (pd.tseries.offsets.MonthEnd() * 0)
            end = self.rundate + (pd.tseries.offsets.MonthEnd() * 6)
        else:
            start = self.rundate + (pd.tseries.offsets.MonthEnd() * 1)
            end = self.rundate + (pd.tseries.offsets.MonthEnd() * 7)
        df = df[(df["VALUEDATETIME"] > start) & (df["VALUEDATETIME"] < end)]
        df["Contract"] = (
            "M" + df["Month"].astype("str") + " " + df["Year"].astype("str")
        )
        # Create contract mapping
        unique_contracts = df.Contract.unique().tolist()
        sequence_list = list(range(1, len(unique_contracts) + 1))
        contract_mapping_dict = dict(zip(unique_contracts, sequence_list))
        # Map contracts
        df["Contract String"] = "M0" + df["Contract"].map(contract_mapping_dict).astype(
            "str"
        )
        # Generate monthly contract string like Dec-22
        df["Full Contract"] = (
            df["VALUEDATETIME"].dt.strftime("%b")
            + "-"
            + df["VALUEDATETIME"].dt.strftime("%y")
        )
        # Drop redundant columns
        df = df[
            ["Scenario", "Country", price_column, "Full Contract", "Contract String"]
        ]
        return df

    def get_quarterly_spread_contracts(self, loadtype: str):
        """Get the quarterly country spreads and contract strings."""
        if loadtype == "baseload":
            df = self.get_baseload_location_spreads()
            price_column = "Baseload"
        if loadtype == "peakload":
            df = self.get_peakload_location_spreads()
            price_column = "Peakload"
        # Create datetime column
        df["VALUEDATETIME"] = pd.to_datetime(df["VALUEDATETIME"], format="%Y-%m-%d")
        # Generate quarterly prices (mean per quarter)
        df = (
            df.set_index("VALUEDATETIME")
            .groupby(["Scenario", "Country"])[price_column]
            .resample("Q")
            .mean()
            .round(2)
        )
        df = df.to_frame().reset_index()
        # Add year and quarter column
        df["Year"] = df["VALUEDATETIME"].dt.year
        df["Quarter"] = df["VALUEDATETIME"].dt.quarter
        # Filter dataframe based on starting date and end date (1 quarter ahead to 7 quarters ahead (8-1))
        if (
            self.rundate.is_quarter_end
        ):  # if 30-6 (quarter end), then it will give 30-9 as "next" quarter hence we set it to "* 0" to get the right date (returns 30-6)
            start = self.rundate + (pd.tseries.offsets.QuarterEnd() * 0)
            end = self.rundate + (pd.tseries.offsets.QuarterEnd() * 6)
        else:
            start = self.rundate + (pd.tseries.offsets.QuarterEnd() * 1)
            end = self.rundate + (pd.tseries.offsets.QuarterEnd() * 7)
        df = df[(df["VALUEDATETIME"] > start) & (df["VALUEDATETIME"] < end)]
        df["Contract"] = (
            "Q" + df["Quarter"].astype("str") + " " + df["Year"].astype("str")
        )
        # Create contract mapping
        unique_contracts = df.Contract.unique().tolist()
        sequence_list = list(range(1, len(unique_contracts) + 1))
        contract_mapping_dict = dict(zip(unique_contracts, sequence_list))
        # Map contracts
        df["Contract String"] = "Q0" + df["Contract"].map(contract_mapping_dict).astype(
            "str"
        )
        # Generate quarterly contract string like Q1-23
        df["Full Contract"] = (
            "Q"
            + df["Quarter"].astype("str")
            + "-"
            + pd.to_datetime(df["Year"], format="%Y").dt.strftime("%y")
        )
        # Drop redundant columns
        df = df[
            ["Scenario", "Country", price_column, "Full Contract", "Contract String"]
        ]
        return df

    def get_yearly_spread_contracts(self, loadtype: str):
        """Get the yearly country spreads and contract strings."""
        if loadtype == "baseload":
            df = self.get_baseload_location_spreads()
            price_column = "Baseload"
        if loadtype == "peakload":
            df = self.get_peakload_location_spreads()
            price_column = "Peakload"
        # Create datetime column
        df["VALUEDATETIME"] = pd.to_datetime(df["VALUEDATETIME"], format="%Y-%m-%d")
        # Generate yearly prices (mean per year)
        df = (
            df.set_index("VALUEDATETIME")
            .groupby(["Scenario", "Country"])[price_column]
            .resample("Y")
            .mean()
            .round(2)
        )
        df = df.to_frame().reset_index()
        df["Contract"] = df["VALUEDATETIME"].dt.year
        # Filter dataframe based on starting date and end date (1 year ahead to 4 years ahead (5-1))
        if (
            self.rundate.is_year_end
        ):  # if 30-6 (quarter end), then it will give 30-9 as "next" quarter hence we set it to "* 0" to get the right date (returns 30-6)
            start = self.rundate + (pd.tseries.offsets.YearEnd() * 0)
            end = self.rundate + (pd.tseries.offsets.YearEnd() * 4)
        else:
            start = self.rundate + (pd.tseries.offsets.YearEnd() * 1)
            end = self.rundate + (pd.tseries.offsets.YearEnd() * 5)
        df = df[(df["VALUEDATETIME"] > start) & (df["VALUEDATETIME"] < end)]
        # Create contract mapping
        unique_contracts = df["Contract"].unique().tolist()
        sequence_list = list(range(1, len(unique_contracts) + 1))
        contract_mapping_dict = dict(zip(unique_contracts, sequence_list))
        # Map contracts
        df["Contract String"] = "Y0" + df["Contract"].map(contract_mapping_dict).astype(
            "str"
        )
        # Generate quarterly contract string like Q1-23
        df["Full Contract"] = "Cal-" + pd.to_datetime(
            df["Contract"], format="%Y"
        ).dt.strftime("%y")
        # Drop redundant columns
        df = df[
            ["Scenario", "Country", price_column, "Full Contract", "Contract String"]
        ]
        return df

    def get_all_contracts(self, location_spread: bool = False):
        """Get dataframe with all contracts (both base and peaks)."""
        if location_spread == True:
            monthly_base, quarterly_base, yearly_base = (
                self.get_monthly_spread_contracts(loadtype="baseload"),
                self.get_quarterly_spread_contracts(loadtype="baseload"),
                self.get_yearly_spread_contracts(loadtype="baseload"),
            )
            monthly_peaks, quarterly_peaks, yearly_peaks = (
                self.get_monthly_spread_contracts(loadtype="peakload"),
                self.get_quarterly_spread_contracts(loadtype="peakload"),
                self.get_yearly_spread_contracts(loadtype="peakload"),
            )
        else:
            monthly_base, quarterly_base, yearly_base = (
                self.get_monthly_contracts(loadtype="baseload"),
                self.get_quarterly_contracts(loadtype="baseload"),
                self.get_yearly_contracts(loadtype="baseload"),
            )
            monthly_peaks, quarterly_peaks, yearly_peaks = (
                self.get_monthly_contracts(loadtype="peakload"),
                self.get_quarterly_contracts(loadtype="peakload"),
                self.get_yearly_contracts(loadtype="peakload"),
            )
        # Generate monthly contracts
        monthly = reduce(
            lambda left, right: pd.merge(
                left,
                right,
                on=["Scenario", "Country", "Full Contract", "Contract String"],
                how="left",
            ),
            [monthly_base, monthly_peaks],
        )
        # Generate quarterly contracts
        quarterly = reduce(
            lambda left, right: pd.merge(
                left,
                right,
                on=["Scenario", "Country", "Full Contract", "Contract String"],
                how="left",
            ),
            [quarterly_base, quarterly_peaks],
        )
        # Generate yearly contracts
        yearly = reduce(
            lambda left, right: pd.merge(
                left,
                right,
                on=["Scenario", "Country", "Full Contract", "Contract String"],
                how="left",
            ),
            [yearly_base, yearly_peaks],
        )
        # Concatenate and pivot
        df = pd.concat([monthly, quarterly, yearly])
        df = df.melt(
            id_vars=["Scenario", "Country", "Full Contract", "Contract String"],
            value_vars=["Baseload", "Peakload"],
            var_name="Load",
            value_name="Power Forecast",
        )
        # Add rundate
        df.insert(loc=0, column="Rundate", value=self.rundate.strftime("%Y-%m-%d"))
        # Add a rank
        return df


class HourlyPrices:
    """Extract hourly prices from hourly report and hourly average file file."""

    def __init__(self, scenario: ScenarioOutputs):
        self.scenario = scenario

    def get_hourly_prices(self):
        """Extract hourly price forecast per country"""
        df = self.scenario.hourly_report.copy()
        # Set index and only keep price columns
        df.set_index("VALUEDATETIME", inplace=True)
        cols = df.columns
        cols = [col for col in cols if "POWERPRICES" in col and not "PCTL" in col]
        df = df[cols]
        # Add scenario and pivot dataframe
        df["Scenario"] = self.scenario.name
        df = df.reset_index().melt(
            id_vars=["VALUEDATETIME", "Scenario"],
            var_name="Country",
            value_name="Price",
        )
        df["Country"] = df["Country"].str.split("_").str[-1]
        df = df.round(2)
        df["VALUEDATETIME"] = pd.to_datetime(
            df["VALUEDATETIME"], format="%Y-%m-%d %H:%M:%S"
        )
        return df
    
    def get_hourly_average_prices(self):
        """Get the hourly average prices of all simulations (HourlyAverage file)."""
        df = self.scenario.hourly_avg_prices.copy()
        df["VALUEDATETIME"] = pd.to_datetime(
            df["VALUEDATETIME"], format="%Y-%m-%d %H:%M:%S"
        )
        df["Scenario"] = self.scenario.name
        df.set_index(["VALUEDATETIME", "Scenario"], inplace=True)
        power_cols = [col for col in df.columns if "POWERPRICES_" in col]
        df = df[power_cols]
        df.columns = [col.split("_")[1] for col in power_cols] # change col names to NL, DE etc.
        df = df.reset_index().melt(id_vars=["VALUEDATETIME",'Scenario'], var_name='country', value_name='power_forecast')
        return df