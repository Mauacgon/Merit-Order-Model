import pandas as pd
from datetime import datetime

from scenarios.inputs import ScenarioInputs


class FuelPricesInputs:
    """Class that extracts fuel prices inputs."""

    def __init__(self, scenario: ScenarioInputs):
        self.scenario = scenario

    def get_fuel_prices(self):
        """Extract fuel prices."""
        df = self.scenario.fuel_prices.copy()[:2500]
        print(
            "Note: only keeping the first 3000 rows, this file is too long. See the actual csv!"
        )
        df.Date = pd.TimedeltaIndex(df.Date, unit="D") + datetime(1899, 12, 30)
        df = df.melt(id_vars="Date", var_name="Fuel", value_name="Price")
        df["Scenario"] = self.scenario.name
        df["Price"] = df["Price"].round(2)
        return df
