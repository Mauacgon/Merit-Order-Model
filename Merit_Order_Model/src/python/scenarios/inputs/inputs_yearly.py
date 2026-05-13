import pandas as pd
from functools import reduce

from scenarios.inputs import ScenarioInputs


class YearlyInputs(ScenarioInputs):
    """Class to parse the yearly inputs file."""

    def __init__(self, scenario: ScenarioInputs) -> None:
        self.scenario = scenario

    def _extract_data(self, search_str: str, value_name: str):
        """Private function to extract data per category."""
        df = self.scenario.yearly_inputs.copy()
        df.set_index("YEAR", inplace=True)
        cols = [col for col in df.columns if search_str in col]
        df = df[cols]
        df["Scenario"] = self.scenario.name
        df = df.reset_index().melt(
            id_vars=["YEAR", "Scenario"], var_name="Country", value_name=value_name
        )
        df.Country = df.Country.str.split("_").str[-1]
        return df

    def get_onshore_capacities(self):
        """Get annual onshore capacities per country."""
        df = self._extract_data(
            search_str="OnshoreWindCapacity_", value_name="Onshore Wind Capacity"
        )
        return df

    def get_offshore_capacities(self):
        """Get annual offshore capacities per country."""
        df = self._extract_data(
            search_str="OffshoreWindCapacity_", value_name="Offshore Wind Capacity"
        )
        return df

    def get_solar_capacities(self):
        """Get annual solar capacities per country."""
        df = self._extract_data(
            search_str="SolarCapacity_", value_name="Solar Capacity"
        )
        return df

    def get_caes_capacities(self):
        """Get annual CAES capacities per country."""
        df = self._extract_data(search_str="CAESCapacity_", value_name="CAES Capacity")
        return df

    def get_demand_growth_factors(self):
        """Get annual demand growth factors per country."""
        df = self._extract_data(
            search_str="DemandGrowthFactor_", value_name="Demand Growth Factor"
        )
        return df

    def get_chp_production(self):
        """Get annual CHP production per country."""
        df = self._extract_data(
            search_str="CHPProduction_", value_name="CHP Production"
        )
        return df

    def get_carbon_floor(self):
        """Get annual carbon floor per country."""
        df = self._extract_data(search_str="CarbonFloor_", value_name="Carbon Floor")
        return df

    def get_coal_tax(self):
        """Get coal tax per country."""
        df = self._extract_data(search_str="CoalTax_", value_name="Coal Tax")
        return df

    def get_cofiring_share(self):
        """Get co-firing share per country."""
        df = self._extract_data(
            search_str="CoFiringShare_", value_name="Co-firing Share"
        )
        return df

    def get_heatpump_data(self):
        """Extract heatpump data per country."""
        df = self._extract_data(search_str="HeatPump_", value_name="Heatpump")
        return df

    def get_ev_data(self):
        """Get EV data per country."""
        df = self._extract_data(search_str="EV_", value_name="Electric Vehicles")
        return df

    def get_windloc_capacities(self):
        """Get PZEM WindLoc capacity estimates."""
        df = self._extract_data(
            search_str="WindLoc_", value_name="Wind Location NL Capacity"
        )
        df.rename(columns={"Country": "Location"}, inplace=True)
        return df

    def get_solarloc_capacities(self):
        """Get PZEM SolarLoc capacity estimates."""
        df = self._extract_data(
            search_str="SolarLoc_", value_name="Solar Location NL Capacity"
        )
        df.rename(columns={"Country": "Location"}, inplace=True)
        return df

    def get_renewable_capacities(self):
        """Get all PZEM yearly renewable capacity estimates."""
        wind = self.get_windloc_capacities()
        solar = self.get_solarloc_capacities()

        df = reduce(
            lambda left, right: pd.merge(
                left, right, on=["Location", "YEAR", "Scenario"], how="left"
            ),
            [wind, solar],
        )
        df = pd.melt(
            df,
            id_vars=["Scenario", "Location", "YEAR"],
            var_name="Renewable",
            value_name="Capacity",
        )
        return df

    def get_yearly_inputs(self):
        """Get all yearly inputs except WindLoc and SolarLoc capacities."""
        onshore_cap = self.get_onshore_capacities()
        offshore_cap = self.get_offshore_capacities()
        solar_cap = self.get_solar_capacities()
        caes_cap = self.get_caes_capacities()
        demand_growth_factors = self.get_demand_growth_factors()
        chp_production = self.get_chp_production()
        carbon_floor = self.get_carbon_floor()
        coal_tax = self.get_coal_tax()
        cofiring_share = self.get_cofiring_share()
        heatpump = self.get_heatpump_data()
        ev = self.get_ev_data()

        df = reduce(
            lambda left, right: pd.merge(
                left, right, on=["Country", "YEAR", "Scenario"], how="left"
            ),
            [
                onshore_cap,
                offshore_cap,
                solar_cap,
                caes_cap,
                demand_growth_factors,
                chp_production,
                carbon_floor,
                coal_tax,
                cofiring_share,
                heatpump,
                ev,
            ],
        )
        df = pd.melt(
            df,
            id_vars=["Scenario", "Country", "YEAR"],
            var_name="Yearly Inputs",
            value_name="Value",
        )
        return df
