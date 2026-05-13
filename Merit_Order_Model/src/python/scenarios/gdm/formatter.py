import pandas as pd

from typing import Union


class ContractGenerator:
    @staticmethod
    def generate_forward_timeseries(
        df: pd.DataFrame, contract_type: Union[str, "M", "Q", "Y"], horizon: int
    ) -> pd.DataFrame:
        """Generate contract by supplying the forecast horizon."""
        df.index = pd.to_datetime(df.index)
        # Generate contract names based on timestamp (e.g. "2023-07-31" for the 1 month-ahead contract becomes "Aug-23")
        if contract_type == "M":
            date_ahead = df.index + pd.DateOffset(months=horizon)
            contract_name = date_ahead.strftime("%b") + "-" + date_ahead.strftime("%y")
            df["Full Contract"] = contract_name
            df["Contract String"] = "M" + str(horizon).zfill(2)
        elif contract_type == "Q":
            date_ahead = df.index + pd.DateOffset(months=3 * horizon)
            contract_name = (
                "Q" + date_ahead.quarter.astype(str) + "-" + date_ahead.strftime("%y")
            )
            df["Full Contract"] = contract_name
            df["Contract String"] = "Q" + str(horizon).zfill(2)
        elif contract_type == "Y":
            date_ahead = df.index + pd.DateOffset(years=horizon)
            contract_name = "Cal" + "-" + date_ahead.strftime("%y")
            df["Full Contract"] = contract_name
            df["Contract String"] = "Y" + str(horizon).zfill(2)
        # Shuffle columns
        df.reset_index(inplace=True)
        df.rename(columns={"time":"Date"}, inplace=True)
        df.set_index(["Date", "Contract String", "Full Contract"], inplace=True)
        return df

    @staticmethod
    def generate_spot_timeseries(df: pd.DataFrame) -> pd.DataFrame:
        """Slightly alter the output of spot data retrieved from GDM."""
        df = df.copy()
        df.index = pd.to_datetime(df.index)
        df.rename(columns={"Date": "Settlement Date"}, inplace=True)
        return df
