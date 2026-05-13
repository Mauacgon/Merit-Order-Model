import pandas as pd
from functools import reduce
from datetime import datetime

from scenarios.outputs import ScenarioOutputs

pd.options.mode.chained_assignment = None  # supresses SettingWithCopyWarning of pandas


class MonthlyGeneration:
    """Class to parse monthly generation from monthly report file."""

    def __init__(self, scenario: ScenarioOutputs):
        self.scenario = scenario

    def _extract_generation(
        self, df: pd.DataFrame, column_list: list, value_name: str
    ) -> pd.DataFrame:
        """Private method to extract generation per fuel type.

        Args:
            df (DataFrame): monthly report dataframe.
            column_list (list): list of columns to extract.
            scenario (str): scenario name string.
            value_name (str): what the price column should be named (i.e. "Offshore Wind" or "Solar").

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

    def get_onshore_generation(self) -> pd.DataFrame:
        """Extracts monthly onshore generation."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "ONSHORE_WIND_Mth" in col]
        df = self._extract_generation(
            df=df, column_list=column_list, value_name="Onshore Wind"
        )
        return df

    def get_offshore_generation(self) -> pd.DataFrame:
        """Extracts monthly onshore generation."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "OFFSHORE_WIND_Mth" in col]
        df = self._extract_generation(
            df=df, column_list=column_list, value_name="Offshore Wind"
        )
        return df

    def get_solar_generation(self) -> pd.DataFrame:
        """Extracts monthly solar generation."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "SOLAR_Mth" in col]
        df = self._extract_generation(
            df=df, column_list=column_list, value_name="Solar"
        )
        return df

    def get_ror_generation(self) -> pd.DataFrame:
        """Extracts monthly run of river generation."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "ROR_Mth" in col]
        df = self._extract_generation(
            df=df, column_list=column_list, value_name="Hydro"
        )
        return df

    def get_reservoir_generation(self) -> pd.DataFrame:
        """Extracts monthly water reservoir generation."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "RESERVOIR_Mth" in col]
        df = self._extract_generation(
            df=df, column_list=column_list, value_name="Hydro"
        )
        return df

    def get_pump_storage_generation(self) -> pd.DataFrame:
        """Extracts monthly pumped storage generation."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "PUMP_STORAGE_Mth" in col]
        df = self._extract_generation(
            df=df, column_list=column_list, value_name="Hydro"
        )
        return df

    def get_nuclear_generation(self) -> pd.DataFrame:
        """Extracts monthly nuclear generation."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "NUCLEAR_Mth" in col]
        df = self._extract_generation(
            df=df, column_list=column_list, value_name="Nuclear"
        )
        return df

    def get_coal_generation(self) -> pd.DataFrame:
        """Extracts monthly coal generation."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "_COAL_Mth" in col]
        df = self._extract_generation(df=df, column_list=column_list, value_name="Coal")
        return df

    def get_gas_generation(self) -> pd.DataFrame:
        """Extracts monthly gas generation (excludes BF/REF_GAS)."""
        df = self.scenario.monthly_report.copy()
        column_list = [
            col
            for col in df.columns
            if "_GAS_Mth" in col and not "BF/REF_GAS_Mth" in col
        ]
        df = self._extract_generation(df=df, column_list=column_list, value_name="Gas")
        return df

    def get_gasoil_generation(self) -> pd.DataFrame:
        """Extracts monthly gasoil generation."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "GASOIL_Mth" in col]
        df = self._extract_generation(df=df, column_list=column_list, value_name="Oil")
        return df

    def get_bfrefgas_generation(self) -> pd.DataFrame:
        """Extracts monthly BF/REF gas generation."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "BF/REF_GAS_Mth" in col]
        df = self._extract_generation(df=df, column_list=column_list, value_name="Gas")
        return df

    def get_peat_generation(self) -> pd.DataFrame:
        """Extracts monthly peat generation."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "PEAT_Mth" in col]
        df = self._extract_generation(
            df=df, column_list=column_list, value_name="Lignite"
        )
        return df

    def get_lignite_generation(self) -> pd.DataFrame:
        """Extracts monthly lignite generation."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "LIGNITE_Mth" in col]
        df = self._extract_generation(
            df=df, column_list=column_list, value_name="Lignite"
        )
        return df

    def get_waste_biomass_generation(self) -> pd.DataFrame:
        """Extracts monthly biomass waste generation (biomass is separate!)."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "WASTE_BIOMASS_Mth" in col]
        df = self._extract_generation(
            df=df, column_list=column_list, value_name="Biomass"
        )
        return df

    def get_biomass_generation(self) -> pd.DataFrame:
        """Extracts monthly biomass generation."""
        df = self.scenario.monthly_report.copy()
        column_list = [
            col
            for col in df.columns
            if "_BIOMASS_Mth" in col and not "WASTE_BIOMASS" in col
        ]
        df = self._extract_generation(
            df=df, column_list=column_list, value_name="Biomass"
        )
        return df

    def get_hsfo_generation(self) -> pd.DataFrame:
        """Extracts monthly HSFO generation."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "HSFO_Mth" in col]
        df = self._extract_generation(df=df, column_list=column_list, value_name="Oil")
        return df

    def get_lsfo_generation(self) -> pd.DataFrame:
        """Extracts monthly LSFO generation."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "LSFO_Mth" in col]
        df = self._extract_generation(df=df, column_list=column_list, value_name="Oil")
        return df

    def get_demand_response_generation(self) -> pd.DataFrame:
        """Extracts monthly demand response"""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "DEMAND_RESPONSE_Mth" in col]
        df = self._extract_generation(
            df=df, column_list=column_list, value_name="Demand Response"
        )
        return df

    def get_loss_of_load_generation(self) -> pd.DataFrame:
        """Extracts monthly LOL generation."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "LOSS_OF_LOAD_Mth" in col]
        df = self._extract_generation(
            df=df, column_list=column_list, value_name="Loss of Load"
        )
        return df

    def get_caes_generation(self) -> pd.DataFrame:
        """Extracts monthly compressed air generation."""
        df = self.scenario.monthly_report.copy()
        column_list = [col for col in df.columns if "CAES_Mth" in col]
        df = self._extract_generation(
            df=df, column_list=column_list, value_name="Storage"
        )
        return df

    def get_storage_generation(self) -> pd.DataFrame:
        """Extracts monthly storage generation."""
        df = self.scenario.monthly_report.copy()
        column_list = [
            col
            for col in df.columns
            if "_STORAGE_" in col and not "PUMP_STORAGE" in col
        ]
        df = self._extract_generation(
            df=df, column_list=column_list, value_name="Storage"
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

    def get_all_generation(self) -> pd.DataFrame:
        """Extract all generation."""
        onshore = self.get_onshore_generation()
        offshore = self.get_offshore_generation()
        solar = self.get_solar_generation()
        ror = self.get_ror_generation()
        reservoir = self.get_reservoir_generation()
        pump_storage = self.get_pump_storage_generation()
        nuclear = self.get_nuclear_generation()
        coal = self.get_coal_generation()
        gas = self.get_gas_generation()
        gasoil = self.get_gasoil_generation()
        bfrefgas = self.get_bfrefgas_generation()
        peat = self.get_peat_generation()
        lignite = self.get_lignite_generation()
        biomass = self.get_biomass_generation()
        biomass_waste = self.get_waste_biomass_generation()
        hsfo = self.get_hsfo_generation()
        lsfo = self.get_lsfo_generation()
        demand_response = self.get_demand_response_generation()
        loss_of_load = self.get_loss_of_load_generation()
        caes = self.get_caes_generation()
        storage = self.get_storage_generation()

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
        hydro = self._concatenate_fuel_categories(
            df_list=[ror, reservoir, pump_storage], value_column="Hydro"
        )
        storage = self._concatenate_fuel_categories(
            df_list=[storage, caes], value_column="Storage"
        )

        # Drop duplicates and sum
        df = reduce(
            lambda left, right: pd.merge(
                left, right, on=["Country", "VALUEDATETIME", "Scenario"], how="left"
            ),
            [
                onshore,
                offshore,
                solar,
                hydro,
                oil,
                nuclear,
                coal,
                gas,
                lignite,
                biomass,
                demand_response,
                loss_of_load,
                storage,
            ],
        )
        df = df.melt(
            id_vars=["VALUEDATETIME", "Scenario", "Country"],
            var_name="Fuel",
            value_name="Generation",
        )
        return df


class HourlySimGeneration:
    """Extracts generation from hourly sim."""

    def __init__(self, scenario: ScenarioOutputs) -> None:
        self.hourly_output_sim = self._format_hourly_output_data(scenario.first_sim)
        self.scenario_name = scenario.name

    def _format_hourly_output_data(self, df: pd.DataFrame) -> pd.DataFrame:
        df.columns = map(str.lower, df.columns)
        df = df.rename(columns={'valuedatetime': 'date'})
        df['date'] = pd.to_datetime(df['date'], format='%Y-%m-%d %H:%M')
        df = df[df['date'] < pd.Timestamp(datetime.now().date())]
        df['date'] = df['date'].dt.strftime('%Y-%m-%d %H:%M:%S')
        df = df.set_index('date')
        df = df.drop(columns='simulationid', axis=0)
        return df

    def _extract_generation(self, column_list: list, fuel_type_str: str) -> pd.DataFrame:
        # Set index and filter
        df = self.hourly_output_sim.copy()
        df = df[column_list]
        # Pivot dataframe and change column names to country names
        df = df.reset_index().melt(
            id_vars='date',
            var_name="country",
            value_name='model_generation',
        )
        df['country'] = df['country'].str.split("_").str[0].str.upper()
        df.insert(loc=1, column='fuel_type', value=fuel_type_str)
        return df 

    def _get_biomass_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.hourly_output_sim.columns if '_biomass' in col and not '_waste_biomass' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Biomass')
        return df  

    def _get_lignite_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.hourly_output_sim.columns if '_lignite' in col] 
        df = self._extract_generation(column_list=column_list, fuel_type_str='Lignite')
        return df

    def _get_peat_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.hourly_output_sim.columns if '_peat' in col] 
        df = self._extract_generation(column_list=column_list, fuel_type_str='Peat')
        return df

    def _get_coal_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.hourly_output_sim.columns if '_coal' in col]  
        df = self._extract_generation(column_list=column_list, fuel_type_str='Coal')
        return df

    def _get_gas_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.hourly_output_sim.columns if '_gas' in col and not "_bf/ref_gas" in col and not '_gasoil' in col and not '_power_to_gas' in col]  
        df = self._extract_generation(column_list=column_list, fuel_type_str='Gas')
        return df 
    
    def _get_bfrefgas_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.hourly_output_sim.columns if '_bf/ref_gas' in col]  
        df = self._extract_generation(column_list=column_list, fuel_type_str='BF/REF Gas')
        return df 

    def _get_nuclear_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.hourly_output_sim.columns if '_nuclear' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Nuclear')
        return df  

    def _get_gasoil_generation(self) -> pd.DataFrame: 
        column_list = [col for col in self.hourly_output_sim.columns if '_gasoil' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Gasoil')
        return df

    def _get_pump_storage_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.hourly_output_sim.columns if '_pump_storage' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Pump Storage')
        return df

    def _get_reservoir_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.hourly_output_sim.columns if '_reservoir' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Reservoir')
        return df 

    def _get_ror_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.hourly_output_sim.columns if '_ror' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Run of River')
        return df 

    def _get_offshore_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.hourly_output_sim.columns if '_offshore' in col and not '_offshore_wind_id' in col and not '_offshore_wind_wsm' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Offshore Wind')
        return df
    
    def _get_onshore_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.hourly_output_sim.columns if '_onshore' in col and not '_onshore_wind_id' in col and not '_onshore_wind_wsm' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Onshore Wind')
        return df 

    def _get_solar_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.hourly_output_sim.columns if '_solar' in col and not '_solar_id' in col and not '_solar_wsm' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Solar')
        return df

    def _get_biomass_waste_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.hourly_output_sim.columns if '_waste_biomass' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Biomass Waste')
        return df

    def _get_hsfo_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.hourly_output_sim.columns if '_hsfo' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='HSFO')
        return df

    def _get_lsfo_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.hourly_output_sim.columns if '_lsfo' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='LSFO')
        return df

    def _concatenate_fuel_categories(self, df_list: list, fuel_type_str: str) -> pd.DataFrame:
        df = pd.concat(df_list)
        df['model_generation'] = df.groupby(['country','date'])['model_generation'].transform('sum')
        df = df.drop_duplicates(['date','country'])
        df['fuel_type'] = fuel_type_str
        return df

    def get_all_generation(self) -> pd.DataFrame:
        print(f"Parsing model generation data for all fuel types.")
        onshore = self._get_onshore_generation()
        offshore = self._get_offshore_generation()
        solar = self._get_solar_generation()
        ror = self._get_ror_generation()
        reservoir = self._get_reservoir_generation()
        pump_storage = self._get_pump_storage_generation()
        nuclear = self._get_nuclear_generation()
        coal = self._get_coal_generation()
        gas = self._get_gas_generation()
        gasoil = self._get_gasoil_generation()
        bfrefgas = self._get_bfrefgas_generation()
        peat = self._get_peat_generation()
        lignite = self._get_lignite_generation()
        biomass = self._get_biomass_generation()
        biomass_waste = self._get_biomass_waste_generation()
        gasoil = self._get_gasoil_generation()
        hsfo = self._get_hsfo_generation()
        lsfo = self._get_lsfo_generation()

        # Concatenate same categories
        biomass = self._concatenate_fuel_categories(df_list=[biomass, biomass_waste], fuel_type_str='Biomass')
        hydro = self._concatenate_fuel_categories(df_list=[ror, reservoir, pump_storage], fuel_type_str='Hydro')
        wind = self._concatenate_fuel_categories(df_list=[onshore, offshore], fuel_type_str='Wind')
        gas = self._concatenate_fuel_categories(df_list=[gas, bfrefgas], fuel_type_str='Gas')
        oil = self._concatenate_fuel_categories(df_list=[gasoil, lsfo, hsfo], fuel_type_str='Oil')
        lignite = self._concatenate_fuel_categories(df_list=[lignite, peat], fuel_type_str='Lignite')

        df = reduce(lambda left, right: pd.concat([left, right], axis=0, ignore_index=True), [wind, solar, hydro, oil, nuclear, coal, gas, lignite, biomass])
        df.insert(loc=1, column='Scenario', value=self.scenario_name)
        return df