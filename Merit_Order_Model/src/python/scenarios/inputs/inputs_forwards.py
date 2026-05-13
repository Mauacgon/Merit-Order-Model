import pandas as pd
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

from scenarios.inputs import ScenarioInputs


class ForwardPrices:
    """Class to extract last settlement forward prices."""

    def __init__(self, scenario: ScenarioInputs):
        self.scenario = scenario

    def _get_forward_data(self):
        """Private function that extracts historical forward prices."""
        df = self.scenario.collect_dg_curves["HistoricForwards"].copy()
        df.rename(columns={"Unnamed: 0": "Settlement Date"}, inplace=True)
        df = df[df["Settlement Date"].notna()]
        df["Settlement Date"] = df["Settlement Date"].apply(
            lambda x: datetime.date(datetime(1900, 1, 1)) + timedelta(days=x - 2)
        )
        df["Scenario"] = self.scenario.name
        df.set_index(["Settlement Date", "Scenario"], inplace=True)
        # Drop rows that are completely NA (which should drop the last row with empty values, then select last row)
        df = df.dropna(how="all")
        return df

    def get_last_settlement_date(self):
        """Extract last settlement date in datetime format."""
        df = self._get_forward_data()
        date = df.tail(1).reset_index()["Settlement Date"].loc[0]
        return date

    def get_forward_prices(self):
        """Get latest settlement forward prices per country."""
        df = self._get_forward_data()
        # Only keep last settlement date
        df = df.tail(1)
        # Only keep base and peakload forward prices
        column_list = [col for col in df.columns if "Base" in col or "Peak" in col]
        df = df[column_list]
        # Get a list of all unique countries
        countries = list(set([col.split(" ")[0] for col in column_list]))
        temp_list = []
        for country in countries:
            baseload_columns = [
                col for col in df.columns if country in col and "Base" in col
            ]
            peakload_columns = [
                col for col in df.columns if country in col and "Peak" in col
            ]
            base, peak = df[baseload_columns], df[peakload_columns]
            # Pivoting and merge
            base = base.reset_index().melt(
                id_vars=["Settlement Date", "Scenario"],
                var_name="Contract String",
                value_name="Baseload",
            )
            peak = peak.reset_index().melt(
                id_vars=["Settlement Date", "Scenario"],
                var_name="Contract String",
                value_name="Peakload",
            )
            # Change country column (i.e. "NL Base M01" to "NL")
            base["Contract String"], peak["Contract String"] = (
                base["Contract String"].str.split(" ").str[-1],
                peak["Contract String"].str.split(" ").str[-1],
            )
            # Merge
            temp = pd.merge(
                base,
                peak,
                how="left",
                on=["Settlement Date", "Scenario", "Contract String"],
            )
            temp["Country"] = country
            temp_list.append(temp)
        # Concat
        df = pd.concat(temp_list)
        df = df[["Scenario", "Country", "Contract String", "Baseload", "Peakload"]]
        df = pd.melt(
            df,
            id_vars=["Scenario", "Country", "Contract String"],
            var_name="Load",
            value_name="Forward",
        )
        df = df.round(2)
        return df

    def get_location_spread_forward_prices(self):
        """Get latest settlement location spread forward prices."""
        df = self.get_forward_prices()
        df = df.pivot(
            index=["Scenario", "Contract String", "Load"],
            columns="Country",
            values="Forward",
        )
        df["NL-DE"] = df["NL"] - df["DE"]
        df["NL-FR"] = df["NL"] - df["FR"]
        df["NL-BE"] = df["NL"] - df["BE"]
        df["DE-BE"] = df["DE"] - df["BE"]
        df["DE-FR"] = df["DE"] - df["FR"]
        df["BE-FR"] = df["BE"] - df["FR"]
        df = df[["NL-DE", "NL-FR", "NL-BE", "DE-BE", "DE-FR", "BE-FR"]]
        df = df.reset_index().melt(
            id_vars=["Scenario", "Contract String", "Load"],
            var_name="Country",
            value_name="Forward",
        )
        return df

    def get_gas_prices(self):
        """Extract gas contract forward prices.

        Example
        -------
        >>> ttf = ForwardPrices(scenario).get_gas_prices()
        >>> ttf
        Scenario Contract String Full Contract  Contract Year      TTF
        0   Scenario 7             M01        Dec-22           2022  124.700
        1   Scenario 7             M02        Jan-23           2023  132.010
        2   Scenario 7             M03        Feb-23           2023  133.930
        3   Scenario 7             M04        Mar-23           2023  133.060
        4   Scenario 7             M05        Apr-23           2023  129.570
        5   Scenario 7             M06        May-23           2023  128.490
        6   Scenario 7             Q01         Q1-23           2023  133.000
        7   Scenario 7             Q02         Q2-23           2023  129.130
        8   Scenario 7             Q03         Q3-23           2023  129.240
        9   Scenario 7             Q04         Q4-23           2023  129.545
        10  Scenario 7             Q05         Q1-24           2024  122.455
        11  Scenario 7             Q06         Q2-24           2024   96.150
        12  Scenario 7             Y01        Cal-23           2023  130.230
        13  Scenario 7             Y02        Cal-24           2024  100.665
        14  Scenario 7             Y03        Cal-25           2025   71.550
        15  Scenario 7             Y04        Cal-26           2026   40.723
        16  Scenario 7             Y05        Cal-27           2027   34.995

        """
        settlement_date = pd.Timestamp(
            self.get_last_settlement_date()
        )  # Get last settlement date and turn into pd.Timestamp to check whether it is latest day of the month, quarter or year
        df = self._get_forward_data()
        # Only keep last settlement date
        df = df.tail(1)
        # Only keep base and peakload forward prices
        column_list = [col for col in df.columns if "TTF" in col]
        df = df[column_list]
        df = df.reset_index().melt(
            id_vars=["Settlement Date", "Scenario"],
            var_name="Contract String",
            value_name="TTF",
        )
        # Change country column (i.e. "NL Base M01" to "NL")
        df["Contract String"] = df["Contract String"].str.split(" ").str[-1]
        df = df[["Scenario", "Contract String", "TTF", "Settlement Date"]]
        # Seperate, M, Q, Y from forward names (e.g. "M01" to "M" + "1)
        df["Granularity"] = df["Contract String"].str[0]
        df["PeriodsAhead"] = df["Contract String"].str[-2:].astype(int)

        # Create function to apply conditional generation of end date of contracts
        def settlement_date_conversion(s):
            """Based on the settlement date, extract the year of each contract."""
            if s["Granularity"] == "M":
                if settlement_date.is_month_end:
                    return settlement_date + (
                        pd.tseries.offsets.MonthEnd() * (s["PeriodsAhead"])
                    )
                else:
                    return settlement_date + (
                        pd.tseries.offsets.MonthEnd() * (s["PeriodsAhead"] + 1)
                    )
            elif s["Granularity"] == "Q":
                if settlement_date.is_quarter_end:
                    return settlement_date + (
                        pd.tseries.offsets.QuarterEnd() * (s["PeriodsAhead"])
                    )
                else:
                    return settlement_date + (
                        pd.tseries.offsets.QuarterEnd() * (s["PeriodsAhead"] + 1)
                    )
            elif s["Granularity"] == "Y":
                if settlement_date.is_year_end:
                    return settlement_date + (
                        pd.tseries.offsets.YearEnd() * (s["PeriodsAhead"])
                    )
                else:
                    return settlement_date + (
                        pd.tseries.offsets.YearEnd() * (s["PeriodsAhead"] + 1)
                    )

        df["Contract Year"] = df.apply(settlement_date_conversion, axis=1)

        # Apply function to generate contract strings, e.g. M1 to Aug-23
        def convert_contract_names(s):
            if s["Granularity"] == "M":
                return (
                    s["Contract Year"].strftime("%b")
                    + "-"
                    + s["Contract Year"].strftime("%y")
                )
            elif s["Granularity"] == "Q":
                return (
                    s["Granularity"]
                    + str(s["Contract Year"].quarter)
                    + "-"
                    + s["Contract Year"].strftime("%y")
                )
            elif s["Granularity"] == "Y":
                return "Cal-" + s["Contract Year"].strftime("%y")

        df["Full Contract"] = df.apply(convert_contract_names, axis=1)
        # Change contract year to year to merge with EUA prices
        df["Contract Year"] = df["Contract Year"].dt.year
        df = df[
            ["Scenario", "Contract String", "Full Contract", "Contract Year", "TTF"]
        ]
        return df

    def get_co2_prices(self):
        """Extract CO2 prices.

        Examples
        --------
        >>> eua = ForwardPrices(scenario).get_co2_prices()
        >>> eua
            EUA  Contract Year
        0   76.13           2022
        1   77.06           2023
        2   82.85           2024
        3   89.84           2025
        4   96.34           2026
        5  102.84           2027

        """
        df = self._get_forward_data()
        # Only keep last settlement date
        df = df.tail(1)
        # Only keep base and peakload forward prices
        column_list = [col for col in df.columns if "EUA" in col]
        df = df[column_list]
        df = df.reset_index().melt(
            id_vars=["Settlement Date", "Scenario"],
            var_name="Contract String",
            value_name="EUA",
        )
        # Split M01 string to 01 and use that to determine the
        df["Contract String"] = df["Contract String"].str.split(" ").str[-1]
        df["PeriodsAhead"] = df["Contract String"].str[-2:].astype(int)
        df["Contract Year"] = (
            self.get_last_settlement_date()
            + (pd.tseries.offsets.YearEnd() * (df["PeriodsAhead"] + 1))
        ).dt.year
        df = df[["EUA", "Contract Year"]]
        return df

    def get_forward_css(self):
        """Combine TTF, EUA and Baseload/Peakload power prices to calculate CSS.

        Examples
        --------

        >>> css = ForwardPrices(scenario).get_forward_css()
        >>> css
            Scenario Country Contract String      Load  Forward Full Contract      TTF     EUA        CSS
        0    Scenario 7      DE             M01  Baseload   295.85        Dec-22  124.700   76.13   25.27820
        1    Scenario 7      DE             M02  Baseload   398.15        Jan-23  132.010   77.06  112.98890
        2    Scenario 7      DE             M03  Baseload   427.11        Feb-23  133.930   77.06  138.20490
        3    Scenario 7      DE             M04  Baseload   367.90        Mar-23  133.060   77.06   80.69140
        4    Scenario 7      DE             M05  Baseload   354.22        Apr-23  129.570   77.06   73.81690
        ..          ...     ...             ...       ...      ...           ...      ...     ...        ...
        119  Scenario 7      NL             Y01  Peakload   411.22        Cal-23  130.230   77.06  129.52990
        120  Scenario 7      NL             Y02  Peakload   276.86        Cal-24  100.665   82.85   50.73725
        121  Scenario 7      NL             Y03  Peakload   219.06        Cal-25   71.550   89.84   47.19510
        122  Scenario 7      NL             Y04  Peakload   180.81        Cal-26   40.723   96.34   66.71775
        123  Scenario 7      NL             Y05  Peakload      NaN        Cal-27   34.995  102.84        NaN

        """
        ttf = self.get_gas_prices()
        eua = self.get_co2_prices()
        power = self.get_forward_prices()
        # Merge ttf, eua and power
        df = pd.merge(ttf, eua, how="left", on="Contract Year")[
            ["Scenario", "Contract String", "Full Contract", "TTF", "EUA"]
        ]
        df = pd.merge(power, df, how="left", on=["Scenario", "Contract String"])
        # Calculate CSS
        df["CSS"] = df["Forward"] - (df["TTF"] * 1.95) - (df["EUA"] * 0.36)
        return df

    def get_location_spread_css(self):
        """Extract forward CSS location spreads."""
        df = self.get_forward_css()
        df = df.pivot(
            index=["Scenario", "Contract String", "Full Contract", "Load"],
            columns="Country",
            values="CSS",
        )
        df["NL-DE"] = df["NL"] - df["DE"]
        df["NL-FR"] = df["NL"] - df["FR"]
        df["NL-BE"] = df["NL"] - df["BE"]
        df["DE-BE"] = df["DE"] - df["BE"]
        df["DE-FR"] = df["DE"] - df["FR"]
        df["BE-FR"] = df["BE"] - df["FR"]
        df = df[["NL-DE", "NL-FR", "NL-BE", "DE-BE", "DE-FR", "BE-FR"]]
        df = df.reset_index().melt(
            id_vars=["Scenario", "Contract String", "Full Contract", "Load"],
            var_name="Country",
            value_name="CSS",
        )
        return df

    def get_monthly_css(self):
        """Get monthly baseload spot CSS.

        Examples
        --------

        >>> ForwardPrices(scenario_inputs).get_daily_settlement_css()
            Scenario Country Settlement Date    CSS     TTF    EUA  Baseload Settlement Full Contract
        0    Scenario 7      BE      2010-01-31  14.38   14.21  13.27                46.86        Jan-10
        1    Scenario 7      BE      2010-02-28  13.60   13.85  13.01                45.30        Feb-10
        2    Scenario 7      BE      2010-03-31  11.79   11.86  13.05                39.61        Mar-10
        3    Scenario 7      BE      2010-04-30  10.71   13.22  14.22                41.60        Apr-10
        4    Scenario 7      BE      2010-05-31   4.38   16.38  15.46                41.89        May-10
        ..          ...     ...             ...    ...     ...    ...                  ...           ...
        615  Scenario 7      NL      2022-07-31 -52.64  169.20  81.39               306.60        Jul-22
        616  Scenario 7      NL      2022-08-31 -43.77  235.43  88.15               447.06        Aug-22
        617  Scenario 7      NL      2022-09-30 -53.53  189.78  70.39               341.88        Sep-22
        618  Scenario 7      NL      2022-10-31 -26.64   80.37  70.51               155.46        Oct-22
        619  Scenario 7      NL      2022-11-30 -10.51   45.38  76.34               105.45        Nov-22

        """
        df = self.scenario.collect_dg_curves["DGDailySpot"].copy()
        df.rename(columns={"Unnamed: 0": "Settlement Date"}, inplace=True)
        df = df[df["Settlement Date"].notna()]
        df["Settlement Date"] = df["Settlement Date"].apply(
            lambda x: datetime.date(datetime(1900, 1, 1)) + timedelta(days=x - 2)
        )
        df["Scenario"] = self.scenario.name
        df.set_index(["Settlement Date", "Scenario", "TTF", "EUA"], inplace=True)
        # Power cols
        base_col_list = [
            col for col in df.columns if "BPowerSpot" in col and "2" not in col
        ]  # 2 because of DEPowerSpot2
        # Countries
        countries = list(set([col[0:2] for col in base_col_list]))
        temp_list = []
        for country in countries:
            baseload_columns = [
                col
                for col in df.columns
                if "BPowerSpot" in col and country in col and "2" not in col
            ]
            base = df[baseload_columns]
            base["Country"] = country
            base.rename(
                columns={baseload_columns[0]: "Baseload Settlement"}, inplace=True
            )
            base.reset_index(inplace=True)
            base["CSS"] = (
                base["Baseload Settlement"]
                - (base["TTF"] * 1.95)
                - (base["EUA"] * 0.36)
            )
            temp_list.append(base)
        df = pd.concat(temp_list)
        df["Settlement Date"] = pd.to_datetime(df["Settlement Date"])
        df = (
            df.set_index("Settlement Date")
            .groupby(["Scenario", "Country"])[
                ["CSS", "TTF", "EUA", "Baseload Settlement"]
            ]
            .resample("M")
            .mean()
            .round(2)
        )
        df.reset_index(inplace=True)
        df["Full Contract"] = (
            df["Settlement Date"].dt.strftime("%b")
            + "-"
            + df["Settlement Date"].dt.strftime("%y")
        )
        return df
