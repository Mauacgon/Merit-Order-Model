import pandas as pd
import numpy as np
from functools import reduce


class HistoricalGeneration:

    def __init__(self, raw_entsoe_data: pd.DataFrame) -> None:
        self.entsoe_data = self._format_raw_entsoe_data(raw_entsoe_data)

    def _format_raw_entsoe_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Formats dataframe such that all values are integers and everything is lowercase for ease of use."""
        df.columns = map(str.lower, df.columns)
        df = df.rename(columns={'valuedatetime': 'date'})
        df['date'] = pd.to_datetime(df['date'], format='%d-%m-%Y %H:%M:%S', utc=True)
        df['date'] = df['date'].dt.tz_convert('CET')
        df['date'] = df['date'].dt.strftime('%Y-%m-%d %H:%M:%S')
        df = df.set_index('date')
        df = np.floor(df.apply(pd.to_numeric, errors='coerce')).astype('Int64')
        return df

    def _extract_generation(self, column_list: list, fuel_type_str: str) -> pd.DataFrame:
        # Set index and filter
        df = self.entsoe_data.copy()
        df = df[column_list]
        # Pivot dataframe and change column names to country names
        df = df.reset_index().melt(
            id_vars='date',
            var_name="country",
            value_name='actual_generation',
        )
        df['country'] = df['country'].str.split("_").str[-1].str.upper()
        df.insert(loc=1, column='fuel_type', value=fuel_type_str)
        return df        

    def _get_biomass_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.entsoe_data.columns if 'biomass_' in col and not 'waste_biomass_' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Biomass')
        return df

    def _get_lignite_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.entsoe_data.columns if 'lignite_' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Lignite')
        return df

    def _get_coal_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.entsoe_data.columns if 'coal_' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Coal')
        return df

    def _get_gas_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.entsoe_data.columns if 'gas_' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Gas')
        return df

    def _get_nuclear_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.entsoe_data.columns if 'nuclear_' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Nuclear')
        return df

    def _get_oil_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.entsoe_data.columns if 'oil_' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Oil')
        return df

    def _get_pump_storage_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.entsoe_data.columns if 'pump_storage_' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Pump Storage')
        return df

    def _get_reservoir_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.entsoe_data.columns if 'reservoir_' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Reservoir')
        return df 

    def _get_ror_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.entsoe_data.columns if 'ror_' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Run of River')
        return df       

    def _get_offshore_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.entsoe_data.columns if 'offshore_' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Offshore Wind')
        return df
    
    def _get_onshore_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.entsoe_data.columns if 'onshore_' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Onshore Wind')
        return df  

    def _get_solar_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.entsoe_data.columns if 'solar_' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Solar')
        return df 

    def _get_other_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.entsoe_data.columns if 'other_' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Other')
        return df

    def _get_biomass_waste_generation(self) -> pd.DataFrame:
        column_list = [col for col in self.entsoe_data.columns if 'waste_biomass_' in col]
        df = self._extract_generation(column_list=column_list, fuel_type_str='Biomass Waste')
        return df

    def _concatenate_fuel_categories(self, df_list: list, fuel_type_str: str) -> pd.DataFrame:
        df = pd.concat(df_list)
        df['actual_generation'] = df.groupby(['country','date'])['actual_generation'].transform('sum')
        df = df.drop_duplicates(['date','country'])
        df['fuel_type'] = fuel_type_str
        return df

    def get_all_generation(self) -> pd.DataFrame:
        print(f"Parsing ENTSOE generation data for all fuel types.")
        onshore = self._get_onshore_generation()
        offshore = self._get_offshore_generation()
        solar = self._get_solar_generation()
        ror = self._get_ror_generation()
        reservoir = self._get_reservoir_generation()
        pump_storage = self._get_pump_storage_generation()
        nuclear = self._get_nuclear_generation()
        coal = self._get_coal_generation()
        gas = self._get_gas_generation()
        lignite = self._get_lignite_generation()
        biomass = self._get_biomass_generation()
        biomass_waste = self._get_biomass_waste_generation()
        oil = self._get_oil_generation()
        # other = self._get_other_generation() 

        # Concatenate same categories
        biomass = self._concatenate_fuel_categories(df_list=[biomass, biomass_waste], fuel_type_str='Biomass')
        hydro = self._concatenate_fuel_categories(df_list=[ror, reservoir, pump_storage], fuel_type_str='Hydro')
        wind = self._concatenate_fuel_categories(df_list=[onshore, offshore], fuel_type_str='Wind')

        df = reduce(lambda left, right: pd.concat([left, right], axis=0, ignore_index=True), [wind, solar, hydro, oil, nuclear, coal, gas, lignite, biomass])
        return df