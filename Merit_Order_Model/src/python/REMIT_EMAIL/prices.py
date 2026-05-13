from datetime import datetime
import pandas as pd

from REMIT_EMAIL import config


class DailyDelta:
    def __init__(self, filepath: str):
        self.filepath = filepath

    def read_daily_delta(self):
        """Reads daily_delta dataframe stored in REMIT scenario folder"""
        daily_delta = pd.read_csv(self.filepath, sep=";")
        return daily_delta

    def extract_base_prices(self):
        """Extract base prices from price simulations in Daily Delta csv file"""
        base_prices = self.read_daily_delta()
        # Change date to datetime object and set as index
        base_prices["VALUEDATETIME"] = pd.to_datetime(
            base_prices["VALUEDATETIME"], format="%Y-%m-%d %H:%M"
        )
        base_prices.set_index("VALUEDATETIME", inplace=True)
        # Extract columns
        columns = base_prices.columns
        # Extract base prices columns
        base_columns = [col for col in columns if "BASEPOWERPRICES" in col]
        # Create filtered dataframe
        base_prices = base_prices[base_columns]
        # Reset date index
        base_prices.reset_index(inplace=True)
        return base_prices

    def extract_peak_prices(self):
        """Extract peak prices from price simulations in Daily Delta csv file"""
        peak_prices = self.read_daily_delta()
        # Change date to datetime object and set as index
        peak_prices["VALUEDATETIME"] = pd.to_datetime(
            peak_prices["VALUEDATETIME"], format="%Y-%m-%d %H:%M"
        )
        peak_prices.set_index("VALUEDATETIME", inplace=True)
        # Extract columns
        columns = peak_prices.columns
        # Extract base prices columns
        peak_columns = [col for col in columns if "PEAKPOWERPRICES" in col]
        # Create filtered dataframe
        peak_prices = peak_prices[peak_columns]
        # Reset date index
        peak_prices.reset_index(inplace=True)
        return peak_prices