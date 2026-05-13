import pandas as pd
from datetime import datetime

from scenarios.inputs import ScenarioInputs


class LastAvailabilityUpdate:
    """Class to parse last availability update csv."""

    def __init__(self, scenario: ScenarioInputs) -> None:
        self.scenario = scenario

    def get_availability_data(self) -> pd.DataFrame:
        """Get all availability data per country."""
        df = self.scenario.last_availability_update.copy()
        df.Date = pd.TimedeltaIndex(df.Date, unit="D") + datetime(1899, 12, 30)
        df = df.melt(id_vars="Date", var_name="Fuel", value_name="Value")
        df["Country"] = df["Fuel"].str.split("_").str[-1]
        df["Fuel"] = df["Fuel"].str.split("_").str[0]
        df["Scenario"] = self.scenario.name
        return df
