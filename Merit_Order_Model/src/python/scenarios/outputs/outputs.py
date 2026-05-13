import pandas as pd
import os
import time

from pathlib import Path


class ScenarioOutputs:
    """Class to extract output files per scenario."""

    MONTHLY_REPORT_SEARCH_STR = "_MonthlyReport.csv"
    HOURLY_REPORT_SEARCH_STR = "_HourlyReport.csv"
    # by default the strategic run exports two files I think:
    # FullSimStrategic..._YearlyOutput and Strategic..._YearlyOutput.csv
    # the FullSimStrategic contains all sims
    HOURLY_AVG_PRICES_SEARCH_STR = "_HourlyAverage.csv" # contains the average hourly price of all simulations
    YEARLY_REPORT_SEARCH_STR = "_YearlyOutput.csv"
    FIRST_HOURLY_SIM_SEARCH_STR = "_HourlyOutput1.csv"

    def __init__(self, filepath: Path):
        self.filepath = filepath
        self.name = (
            self.filepath.as_posix().split("/")[-2].title()
        )  # get 2nd to last element to extract string
        self.summary_outputs_files = os.listdir(self.filepath)
        self.first_sim_dir = self.filepath.parent # this removed 'Summary Outputs' from the filepath provided so we can scan the directory where the HourlyOutput files reside (individual sims)

        # Generate filepaths
        self.yearly_output = self._read_data(search_str=self.YEARLY_REPORT_SEARCH_STR)
        self.monthly_report = self._read_data(search_str=self.MONTHLY_REPORT_SEARCH_STR)
        self.hourly_report = self._read_data(search_str=self.HOURLY_REPORT_SEARCH_STR)
        self.hourly_avg_prices = self._read_data(search_str=self.HOURLY_AVG_PRICES_SEARCH_STR)
        self.first_sim = self._get_first_sim(search_str=self.FIRST_HOURLY_SIM_SEARCH_STR)

    def _read_data(self, search_str: str):
        """Searches for filename in summary outputs and reads data."""
        start = time.perf_counter()
        filename = None  # set to none, if file is missing it won't error out
        try:
            filename = [
                file for file in self.summary_outputs_files if search_str in file
            ][0]
            full_filepath = Path(self.filepath / filename)
            df = pd.read_csv(full_filepath, sep=";", decimal=",")
            end = time.perf_counter()
            print(
                f"[{self.name}]: read file for {search_str} in {end - start:0.4f} seconds"
            )
            return df
        except Exception as e:
            print(f"Failed to read file using {search_str}: {e}")

    def _get_first_sim(self, search_str: str):
        """Fetch first hourly output simulation 1 so we can check historical modelled generation."""
        start = time.perf_counter()
        try:
            filename = [file for file in os.listdir(self.first_sim_dir) if search_str in file][0]
            full_filepath = Path(self.first_sim_dir / filename)
            df = pd.read_csv(full_filepath, sep=";", decimal=",")
            end = time.perf_counter()
            print(f"[{self.name}]: read file for {search_str} in {end - start:0.4f} seconds")
            return df
        except Exception as e:
            print(f"Failed to read first sim using {search_str}: {e}")