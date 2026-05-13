import pandas as pd
from datetime import datetime, timedelta

from REMIT_EMAIL import prices


def rundate_to_datetime(rundate: str) -> datetime:
    '''
    Converts rundate string widget in Databricks to datetime object in yyyy-mm-dd format (i.e. '20220711013015' to '20220711')

            Parameters:
                    rundate (str): Merit Order Model rundate (supplied via Databricks widget or using sample rundate in config.py)

            Returns:
                    rundate_datetime (datetime): datetime object
    '''
    # Create datetime object (note the hardcoded :-6! rundatetime supplied by data factory is in ymdhms format!)
    rundate_ymd = rundate[:-6]
    rundate_datetime = datetime.strptime(rundate_ymd, '%Y%m%d')
    return rundate_datetime


def calculate_significance(
    data: pd.DataFrame, loadtype: str, rundate: str, horizon_and_threshold_dict: dict
) -> pd.DataFrame:
    """Function to calculate whether the difference in the price simulations of the Base Case and REMIT scenarios exceed a particular threshold.
    If the 75th percentile exceeds the defined thresholds in config.py then it will sent out an email to the mailing list in config.py

    Parameters:
    data (DataFrame): pandas DataFrame output by the extract_base_prices() or extract_base_prices() method in read_data.py
    loadtype (str): set to "Base" or "Peak" depending on which dataframe you supply as 'data' argument
    horizon_and_threshold_dict (dict[str, list]): dictionary in config.py that consists of a key string ('D','W','M','Q','Y') and a value list consisting of the forecast horizon (str) and a list of thresholds

    Returns:
    DataFrame: pandas DataFrame with the contract dates, average spread, 75th and 95th percentiles and whether the thresholds have been exceeded

    """
    # Get run date
    run_date = rundate_to_datetime(rundate)

    # Filter the dataframe -> only keep prices from the run date of the MOM onwards
    data = data[data["VALUEDATETIME"] >= run_date]
    data.set_index("VALUEDATETIME", inplace=True)

    # This loops over the base and peak forecast horizons and thresholds and calculate the percentiles and whether it has been exceeded or not
    data_list = []
    for contract, forecast_horizon in horizon_and_threshold_dict.items():
        # this extracts the forecast horizon supplied in config.py (i.e. if 1 for D, then it will take 1, if 3 for Y then it will take 3)
        forecast_horizon_int = forecast_horizon[0]
        # this will extract the thresholds supplied in config.py (i.e. if Y = 3, then it should have 3 thresholds)
        forecast_horizon_thresholds = forecast_horizon[1]
        try:
            for i in range(1, forecast_horizon_int + 1):
                if "D" in contract:
                    # Get the average values per contract
                    tmp = data.resample("D").mean().iloc[[i]]
                    # Get forecast horizon threshold
                    forecast_horizon_threshold_int = forecast_horizon_thresholds[i - 1]
                    # Get 75th and 95th percentile and average
                    tmp_75 = tmp.quantile(0.75, axis=1)[0]
                    tmp_95 = tmp.quantile(0.95, axis=1)[0]
                    avg = tmp.mean(axis=1)[0]
                    # Get start and end date of daily period
                    date_index_str = tmp.index.format()[0]
                    end = datetime.strptime(date_index_str, "%Y-%m-%d")
                    start = end
                elif "W" in contract:
                    # Get the average values per contract
                    tmp = data.resample("W").mean().iloc[[i]]
                    # Get forecast horizon threshold
                    forecast_horizon_threshold_int = forecast_horizon_thresholds[i - 1]
                    # Get 75th and 95th percentile and average
                    tmp_75 = tmp.quantile(0.75, axis=1)[0]
                    tmp_95 = tmp.quantile(0.95, axis=1)[0]
                    avg = tmp.mean(axis=1)[0]
                    # Get start and end date of daily period
                    date_index_str = tmp.index.format()[0]
                    end = datetime.strptime(date_index_str, "%Y-%m-%d")
                    start = end - timedelta(days=end.weekday())
                elif "M" in contract:
                    # Get the average values per contract
                    tmp = data.resample("M").mean().iloc[[i]]
                    # Get forecast horizon threshold
                    forecast_horizon_threshold_int = forecast_horizon_thresholds[i - 1]
                    # Get 75th and 95th percentile and average
                    tmp_75 = tmp.quantile(0.75, axis=1)[0]
                    tmp_95 = tmp.quantile(0.95, axis=1)[0]
                    avg = tmp.mean(axis=1)[0]
                    # Get start and end date of daily period
                    date_index_str = tmp.index.format()[0]
                    end = datetime.strptime(date_index_str, "%Y-%m-%d")
                    start = end.replace(day=1)
                elif "Q" in contract:
                    # Get the average values per contract
                    tmp = data.resample("Q").mean().iloc[[i]]
                    # Get forecast horizon threshold
                    forecast_horizon_threshold_int = forecast_horizon_thresholds[i - 1]
                    # Get 75th and 95th percentile and average
                    tmp_75 = tmp.quantile(0.75, axis=1)[0]
                    tmp_95 = tmp.quantile(0.95, axis=1)[0]
                    avg = tmp.mean(axis=1)[0]
                    # Get start and end date of daily period
                    date_index_str = tmp.index.format()[0]
                    end = datetime.strptime(date_index_str, "%Y-%m-%d")
                    start = (
                        end - pd.tseries.offsets.QuarterBegin(startingMonth=1)
                    ).to_pydatetime()
                elif "Y" in contract:
                    # Get the average values per contract
                    tmp = data.resample("Y").mean().iloc[[i]]
                    # Get forecast horizon threshold
                    forecast_horizon_threshold_int = forecast_horizon_thresholds[i - 1]
                    # Get 75th and 95th percentile and average
                    tmp_75 = tmp.quantile(0.75, axis=1)[0]
                    tmp_95 = tmp.quantile(0.95, axis=1)[0]
                    avg = tmp.mean(axis=1)[0]
                    # Get start and end date of daily period
                    date_index_str = tmp.index.format()[0]
                    end = datetime.strptime(date_index_str, "%Y-%m-%d")
                    start = end.replace(month=1, day=1)
                # Append all variables to list
                data_list.append(
                    [
                        loadtype,
                        contract + str(i),
                        run_date,
                        start,
                        end,
                        avg,
                        tmp_75,
                        tmp_95,
                        forecast_horizon_threshold_int,
                    ]
                )
        except Exception as e:
            print(
                f"Failed to extract prices for this date range for {contract} and forecast horizon {i}. Most likely due to the forecast series ending earlier."
            )
    # Create dataframe from list
    df = pd.DataFrame(
        data_list,
        columns=[
            "Loadtype",
            "Contract",
            "MOM Run Date",
            "Start Date",
            "End Date",
            "Average Spread",
            "75th Pctl",
            "95th Pctl",
            "Threshold",
        ],
    )
    # Create boolean column that indicates whether threshold has been exceeded
    df["Exceeded"] = df["75th Pctl"] > df["Threshold"]
    # Round
    df = df.round(2)

    return df