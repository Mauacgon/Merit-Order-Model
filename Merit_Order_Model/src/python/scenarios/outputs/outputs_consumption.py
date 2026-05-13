import pandas as pd

from scenarios.outputs import ScenarioOutputs


class MonthlyConsumption:
    def __init__(self, scenario: ScenarioOutputs):
        self.scenario = scenario

    def get_consumption(self) -> pd.DataFrame:
        """Generates a consumption dataset for Power BI."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "CONSUMPTION" in col]
        # Set index and filter
        df.set_index("VALUEDATETIME", inplace=True)
        df = df[column_list]
        # Add scenario name
        df["Scenario"] = self.scenario.name
        # Pivot dataframe and change consumption column names to country names
        df = df.reset_index().melt(
            id_vars=["VALUEDATETIME", "Scenario"],
            var_name="Country",
            value_name="Consumption",
        )
        df["Country"] = df["Country"].str.split("_").str[0]
        df["Consumption"] = df["Consumption"].round(0)
        return df
