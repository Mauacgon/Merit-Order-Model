import pandas as pd
import os
import time

from pathlib import Path


class ScenarioInputs:
    """Class that reads files in Summary Inputs folder per scenario."""

    YEARLY_INPUTS = "YearlyInputs.csv"
    LAST_AVAILABILITY_UPDATE = "LastAvailabilityUpdate.csv"
    FUEL_PRICES = "FuelPrices.csv"
    SCENARIO_DESCRIPTION = "ScenarioDescription.csv"
    COLLECT_DG_CURVES = "CollectDGCurves.xlsb"

    def __init__(self, filepath: Path):
        self.filepath = filepath
        self.name = self.filepath.as_posix().split("/")[-1].title()
        self.summary_inputs_files = os.listdir(self.filepath)

        # Read data
        # self.collect_dg_curves = self._read_data(search_str=self.COLLECT_DG_CURVES)
        self.fuel_prices = self._read_data(search_str=self.FUEL_PRICES)
        self.scenario_description = self._read_data(
            search_str=self.SCENARIO_DESCRIPTION
        )
        self.yearly_inputs = self._read_data(search_str=self.YEARLY_INPUTS)
        self.last_availability_update = self._read_data(
            search_str=self.LAST_AVAILABILITY_UPDATE
        )

    def _read_data(self, search_str: str):
        """Private function that looks for filename in summary outputs and reads data."""
        start = time.perf_counter()
        filename = None  # set to none, if file is missing it won't error out
        try:
            filename = [
                file for file in self.summary_inputs_files if search_str in file
            ][0]
            full_filepath = Path(self.filepath / filename)
            if ".xlsb" in filename:
                df = pd.read_excel(full_filepath, sheet_name=None, engine="pyxlsb")
            else:
                df = pd.read_csv(full_filepath, sep=";", decimal=",")
            return df
        except Exception as e:
            print(e)
        finally:
            end = time.perf_counter()
            print(
                f"[{self.name}]: read file for {search_str} in {end - start:0.4f} seconds"
            )
