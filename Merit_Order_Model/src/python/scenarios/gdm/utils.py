import pandas as pd
from functools import reduce

import scenarios.gdm.constants as gdm_constants

from odsl import ODSLPandasClient
from scenarios.gdm.formatter import ContractGenerator



def create_power_forward_panel_data(
    client: ODSLPandasClient, df: pd.DataFrame
) -> pd.DataFrame:
    """Generate DataFrame with power forward settlements in panel data format.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame with 6 columns: model uri, the contract type, horizon, forward, loadtype and country.

    Returns
    -------
    pd.DataFrame
        DataFrame with forward settlement data.

    Examples
    --------
    >>> model_uri_df = pd.DataFrame(
    ...     {
    ...         "model_uri": [
    ...             "model://DELTA_ENDEXNLFREL/EU.EL.NL.ENDEX.FUT.EOD.B.M01/SETTLE/ALL",
    ...             "model://DELTA_ENDEXNLFREL/EU.EL.NL.ENDEX.FUT.EOD.B.M02/SETTLE/ALL"
    ...         ],
    ...         "contract_type": [
    ...             "M",
    ...             "M"
    ...         ],
    ...         "horizon": [
    ...             1,
    ...             2
    ...         ],
    ...         "forward": [
    ...             "Power",
    ...             "Power"
    ...         ],
    ...         "loadtype": [
    ...             "Baseload",
    ...             "Baseload"
    ...         ],
    ...         "country": [
    ...             "NL",
    ...             "NL"
    ...         ]
    ...     }
    ... )
    >>> client = DataManagerPandasClient(username=GDM_USER, password=GDM_PASS)
    >>> create_power_forward_panel_data(client=client, df=model_uri_df)
        Date Forward Country  Loadtype Contract String Full Contract  Price
    2021-01-01   Power      NL  Baseload             M01        Feb-21    NaN
    2021-01-02   Power      NL  Baseload             M01        Feb-21  56.42
    2021-01-03   Power      NL  Baseload             M01        Feb-21  56.42
    2021-01-04   Power      NL  Baseload             M01        Feb-21  56.42
    2021-01-05   Power      NL  Baseload             M01        Feb-21  52.13
           ...     ...     ...       ...             ...           ...    ...
    2023-08-03   Power      NL  Baseload             M02        Oct-23  94.25
    2023-08-04   Power      NL  Baseload             M02        Oct-23  92.65
    2023-08-05   Power      NL  Baseload             M02        Oct-23  94.92
    2023-08-06   Power      NL  Baseload             M02        Oct-23  94.92
    2023-08-07   Power      NL  Baseload             M02        Oct-23  94.92

    Notes
    -----
    Starting date to fetch data is from 2021 onwards.

    """
    storage_list = []
    for _, row in df.iterrows():
        model_uri = row["model_uri"]
        contract_type = row["contract_type"]
        horizon = row["horizon"]
        forward = row["forward"]
        loadtype = row["loadtype"]
        country = row["country"]
        print(f"Fetching forward data for {forward} ({model_uri}).")
        # Get time series
        try:
            df = client.get_time_series('data', 'private', model_uri)
        except Exception as e:
            print("Failed to fetch data for {model_uri}")
            continue
        # Generate contract time series
        df = ContractGenerator.generate_forward_timeseries(
            df=df, contract_type=contract_type, horizon=horizon
        )
        # Replace first column (0) with meaningful name (is lengthy model uri by default)
        df.rename(columns={df.columns[0]: f"{forward} Forward"}, inplace=True)
        df.reset_index(inplace=True)
        # Add loadtype and name
        df.insert(loc=1, column="Load", value=loadtype)
        df.insert(loc=1, column="Country", value=country)
        # Convert object type to float
        df[f"{forward} Forward"] = df[f"{forward} Forward"].astype(float)
        # Add to empty list
        storage_list.append(df)
    df = pd.concat(storage_list)
    return df


def create_forward_panel_data(
    client: ODSLPandasClient, df: pd.DataFrame
) -> pd.DataFrame:
    """Generate DataFrame with (fuel) forward settlements in panel data format.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame with 4 columns: model uri, the contract type, horizon, forward.

    Returns
    -------
    pd.DataFrame
        DataFrame with forward settlement data.

    Examples
    --------
    >>> client = DataManagerPandasClient(username=GDM_USER, password=GDM_PASS)
    >>> model_uri_df = pd.DataFrame(
    ...     {
    ...         "model_uri": [
    ...             "model://DELTA_ENDEXTTFREL/EU.NG.TTF.ENDEX.FUT.B.M01/SETTLE/ALL",
    ...             "model://DELTA_ENDEXTTFREL/EU.NG.TTF.ENDEX.FUT.B.M02/SETTLE/ALL"
    ...         ],
    ...         "contract_type": [
    ...             "M",
    ...             "M"
    ...         ],
    ...         "horizon": [
    ...             1,
    ...             2
    ...         ],
    ...         "forward": [
    ...             "TTF",
    ...             "TTF"
    ...         ]
    ...     }
    ... )
    >>> create_forward_panel_data(client=client, df=model_uri_df)
        Date Contract String Full Contract     TTF
    2021-01-01             M01        Feb-21     NaN
    2021-01-02             M01        Feb-21  19.844
    2021-01-03             M01        Feb-21  19.844
    2021-01-04             M01        Feb-21  19.844
    2021-01-05             M01        Feb-21  18.007
           ...             ...           ...     ...
    2023-08-03             M02        Oct-23  34.706
    2023-08-04             M02        Oct-23  33.295
    2023-08-05             M02        Oct-23  34.489
    2023-08-06             M02        Oct-23  34.489
    2023-08-07             M02        Oct-23  34.489

    Notes
    -----
    Starting date to fetch data is from 2021 onwards.

    """
    storage_list = []
    for _, row in df.iterrows():
        model_uri = row["model_uri"]
        contract_type = row["contract_type"]
        horizon = row["horizon"]
        forward = row["forward"]
        print(f"Fetching forward data for {forward} ({model_uri}).")
        # Get time series
        try:
            df = client.get_time_series('data', 'private', model_uri)
        except Exception as e:
            print("Failed to fetch data for {model_uri}")
            continue
        # Generate contract time series
        df = ContractGenerator.generate_forward_timeseries(
            df=df, contract_type=contract_type, horizon=horizon
        )
        df.rename(columns={df.columns[0]: f"{forward} Forward"}, inplace=True)
        df.reset_index(inplace=True)
        # Convert object type to float
        df[f"{forward} Forward"] = df[f"{forward} Forward"].astype(float)
        # Add to empty list
        storage_list.append(df)
    df = pd.concat(storage_list)
    return df


def create_power_spot_panel_data(
    client: ODSLPandasClient, df: pd.DataFrame
) -> pd.DataFrame:
    storage_list = []
    for _, row in df.iterrows():
        model_uri = row["model_uri"]
        forward = row["forward"]
        loadtype = row["loadtype"]
        country = row["country"]
        print(f"Fetching spot data for {forward} ({model_uri}).")
        # Get time series
        try:
            df = client.get_time_series('data', 'private', model_uri)
        except Exception as e:
            print("Failed to fetch data for {model_uri}")
            continue
        # Generate contract time series
        df = ContractGenerator.generate_spot_timeseries(df=df)
        df.rename(columns={df.columns[0]: f"{forward} Spot"}, inplace=True)
        df.reset_index(inplace=True)
        # Add loadtype and name
        df.insert(loc=1, column="Load", value=loadtype)
        df.insert(loc=1, column="Country", value=country)
        # Add to empty list
        storage_list.append(df)
    df = pd.concat(storage_list)
    df.rename(columns={"time": "Date"}, inplace=True)
    df.set_index("Date", inplace=True)
    return df


def create_eua_spot_timeseries(
    client: ODSLPandasClient, df: pd.DataFrame
) -> pd.DataFrame:
    """Get EUA spot data.

    Uses settlement prices of year-ahead contract whenever December contract closes 20th of December.
    Also shifts the values forward by 1 day such that the settlement date matches the day-ahead date.
    It makes use of the function to generate forward panel data.

    Parameters
    ----------
    client : DataManagerPandasClient
        Enverus client.
    df : pd.DataFrame
        DataFrame as shown in the examples below; 4 columns (model_uri, contract_type, horizon, forward).

    Returns
    -------
    pd.DataFrame
        DataFrame with date range as index and EUA day-ahead spot settlement prices.

    Examples
    --------
    >>> client = DataManagerPandasClient(username=GDM_USER, password=GDM_PASS)
    >>> spot_model_df = pd.DataFrame(
    ...     {
    ...         "model_uri": [
    ...             "model://DELTA_ICE_EUA/EU.EMI.ECX.ICE.EUA.FUT.Y00",
    ...             "model://DELTA_ICE_EUA/EU.EMI.ECX.ICE.EUA.FUT.Y01"
    ...         ],
    ...         "contract_type": [
    ...             "Y",
    ...             "Y"
    ...         ],
    ...         "horizon": [
    ...             0,
    ...             1
    ...         ],
    ...         "forward": [
    ...             "EUA",
    ...             "EUA"
    ...         ]
    ...     }
    ... )
    >>> create_eua_spot_timeseries(client=client, df=spot_model_df)
                EUA Spot
    Date
    2021-01-01     33.69
    2021-01-02     33.69
    2021-01-03     33.69
    2021-01-04     33.69
    2021-01-05     33.69
    ...              ...
    2023-08-06     83.65
    2023-08-07     83.65
    2023-08-08     82.68
    2023-08-09     84.34
    2023-08-10     83.95

    """
    df = create_forward_panel_data(client, df)
    df = df.pivot(
        index=["Date"], columns="Contract String", values="EUA Forward"
    )  # this says forward because we use the create_forward_panel_data() function, ignore!
    df["Y00"] = df["Y00"].fillna(df["Y01"])
    df = df.reset_index()[["Date", "Y00"]]
    # Remove annoying index name (due to pivoting)
    df = df.rename_axis(None, axis=1)
    df.rename(columns={"Y00": "EUA Spot"}, inplace=True)
    df["Date"] = pd.to_datetime(df["Date"])
    df.set_index("Date", inplace=True)
    # Remove values from weekends and replace them by friday's values
    weekend_mask = (df.index.weekday == 5) | (df.index.weekday == 6)
    df["EUA Spot"] = (
        df["EUA Spot"].where(~weekend_mask).fillna(method="ffill")
    )  # note that this also forward fills other missing values
    # Make a copy with old timestamps
    extended_df = df.copy()
    extended_df.reset_index(inplace=True)
    # Shift timestamps by 1 day such that settlement date moves and is equal to the day-ahead date.
    df.index = df.index.shift(1, freq="D")
    df.reset_index(inplace=True)
    # Concat and drop duplicates
    df = pd.concat([df, extended_df])
    df.drop_duplicates(subset="Date", inplace=True)
    df.sort_values(by="Date", inplace=True)
    df["EUA Spot"] = df["EUA Spot"].fillna(method="bfill")
    df.reset_index(drop=True, inplace=True)
    df.set_index(
        "Date", inplace=True
    )  # resets the messed up index due to concatenation
    return df


def create_spot_timeseries(
    client: ODSLPandasClient, df: pd.DataFrame
) -> pd.DataFrame:
    """Create time series w/ spot prices.

    Examples
    --------
    >>> client = DataManagerPandasClient(username=GDM_USER, password=GDM_PASS)
    >>> spot_model_df = pd.DataFrame(
    ...     {
    ...         "model_uri": [
    ...             "model://LEBA_TTF/EU.NG.TTF.LEBA.INDEX.DAILY/INDEX/ALL"
    ...         ],
    ...         "forward": [
    ...             "TTF"
    ...         ]
    ...     }
    ... )
    >>>
    >>> create_spot_timeseries(client=client, df=spot_model_df)
                TTF Spot
    Date
    2021-01-01    19.214
    2021-01-02    19.214
    2021-01-03    19.214
    2021-01-04    19.337
    2021-01-05    19.901
    ...              ...
    2023-08-06    28.176
    2023-08-07    28.167
    2023-08-08    29.344
    2023-08-09    29.380
    2023-08-10    34.241

    """
    storage_list = []
    for _, row in df.iterrows():
        model_uri = row["model_uri"]
        forward = row["forward"]
        print(f"Fetching spot data for {forward} ({model_uri}).")
        # Get time series
        try:
            df = client.get_time_series('data', 'private', model_uri)
        except Exception as e:
            print("Failed to fetch data for {model_uri}")
            continue
        # Generate contract time series
        df = ContractGenerator.generate_spot_timeseries(df=df)
        df.rename(columns={df.columns[0]: f"{forward} Spot"}, inplace=True)
        df.reset_index(inplace=True)
        # Add to empty list
        storage_list.append(df)
    df = pd.concat(storage_list)
    df.rename(columns={"time": "Date"}, inplace=True)
    df.set_index("Date", inplace=True)
    return df


def create_css_forward_panel_data(
    client: ODSLPandasClient,
    forward_power_df: pd.DataFrame,
    forward_ttf_df: pd.DataFrame,
    forward_eua_df: pd.DataFrame,
) -> pd.DataFrame:
    """Calculate CSS forward history."""
    pwr_fwd_df = create_power_forward_panel_data(client=client, df=forward_power_df)
    eua_fwd_df = create_forward_panel_data(client=client, df=forward_eua_df)
    ttf_fwd_df = create_forward_panel_data(client=client, df=forward_ttf_df)
    # Change EUA dataframe (replace December missing values w/ year ahead contract values etc.)
    eua_fwd_df["Year"] = pd.to_datetime(
        eua_fwd_df["Full Contract"].str[-2:], format="%y"
    ).dt.year
    # Create separate dataframe to merge later w/ the year of each contract string
    contract_year_df = eua_fwd_df[["Date", "Contract String", "Year"]].copy()
    contract_year_df = contract_year_df.drop_duplicates()
    # Pivot original df
    eua_fwd_df = eua_fwd_df.pivot(
        index="Date", columns="Contract String", values="EUA Forward"
    )  # this says forward because we use the create_forward_panel_data() function, ignore!
    eua_fwd_df["Y00"] = eua_fwd_df["Y00"].fillna(eua_fwd_df["Y01"])
    eua_fwd_df = eua_fwd_df.reset_index()
    # Transpose again and merge contract/year combination
    eua_fwd_df = pd.melt(
        eua_fwd_df,
        id_vars=["Date"],
        var_name="Contract String",
        value_name="EUA Forward",
    )
    eua_fwd_df = pd.merge(
        eua_fwd_df, contract_year_df, how="left", on=["Date", "Contract String"]
    )
    # Merge power, TTF and EUA
    pwr_fwd_df["Year"] = pd.to_datetime(
        pwr_fwd_df["Full Contract"].str[-2:], format="%y"
    ).dt.year  # create year column to merge EUA dataframe on
    df = pd.merge(
        pwr_fwd_df,
        eua_fwd_df[["Date", "EUA Forward", "Year"]],
        how="left",
        on=["Date", "Year"],
    )
    df = pd.merge(
        df, ttf_fwd_df, how="left", on=["Date", "Contract String", "Full Contract"]
    )
    df["CSS Forward"] = (
        df["Power Forward"] - (df["TTF Forward"] * 1.95) - (df["EUA Forward"] * 0.36)
    )
    return df


def create_css_spot_panel_data(
    client: ODSLPandasClient,
    spot_power_df: pd.DataFrame,
    spot_ttf_df: pd.DataFrame,
    spot_eua_df: pd.DataFrame,
) -> pd.DataFrame:
    """Calculate spot CSS (power - (1.95*gas) - (0.36*eua)).

    Parameters
    ----------
    client : DataManagerPandasClient
        Enverus client.
    spot_power_df : pd.DataFrame
        DataFrame with 6 columns: model uri, the contract type, horizon, forward name (power), loadtype and country.
    ttf_power_df : pd.DataFrame
        DataFrame with 4 columns: model uri, the contract type, horizon, forward name(ttf).
    eua_power_df : pd.DataFrame
        DataFrame with 4 columns: model uri, the contract type, horizon, forward name (eua).

    Returns
    -------
    pd.DataFrame
        DataFrame with css spot data.

    Examples
    --------
    >>> client = DataManagerPandasClient(username=GDM_USER, password=GDM_PASS)
    >>> spot_power_df = pd.DataFrame(
    ...     {
    ...         "model_uri": [
    ...             "model://APX_EL_NL/EU.EL.NL.APX.DA.BASE/PRICE/ALL",
    ...             "model://APX_EL_NL/EU.EL.NL.APX.DA.PEAK/PRICE/ALL",
    ...             "model://EEX_AUC/EU.EL.DE_LU.EEX.DA.BLK07D/PRICE/ALL",
    ...             "model://EEX_AUC/EU.EL.DE_LU.EEX.DA.BLK08D/PRICE/ALL"
    ...         ],
    ...         "forward": [
    ...             "Power",
    ...             "Power",
    ...             "Power",
    ...             "Power"
    ...         ],
    ...         "loadtype": [
    ...             "Baseload",
    ...             "Peakload",
    ...             "Baseload",
    ...             "Peakload"
    ...         ],
    ...         "country": [
    ...             "NL",
    ...             "NL",
    ...             "DE",
    ...             "DE"
    ...         ]
    ...     }
    ... )
    >>>
    >>> spot_ttf_df = pd.DataFrame(
    ...     {
    ...         "model_uri": [
    ...             "model://LEBA_TTF/EU.NG.TTF.LEBA.INDEX.DAILY/INDEX/ALL"
    ...         ],
    ...         "forward": [
    ...             "TTF"
    ...         ]
    ...     }
    ... )
    >>>
    >>> spot_eua_df = pd.DataFrame(
    ...     {
    ...         "model_uri": [
    ...             "model://DELTA_ICE_EUA/EU.EMI.ECX.ICE.EUA.FUT.Y00",
    ...             "model://DELTA_ICE_EUA/EU.EMI.ECX.ICE.EUA.FUT.Y01"
    ...         ],
    ...         "contract_type": [
    ...             "Y",
    ...             "Y"
    ...         ],
    ...         "horizon": [
    ...             0,
    ...             1
    ...         ],
    ...         "forward": [
    ...             "EUA",
    ...             "EUA"
    ...         ]
    ...     }
    ... )
    >>>
    >>> create_css_spot_panel_data(client=client, spot_power_df=spot_power_df, spot_ttf_df=spot_ttf_df, spot_eua_df=spot_eua_df)
                TTF Spot Country  Loadtype  Power Spot  EUA Spot  CSS Spot
    Date
    2021-01-01    19.214      NL  Baseload       48.40     33.69  -1.19570
    2021-01-01    19.214      NL  Peakload       50.01     33.69   0.41430
    2021-01-01    19.214      DE  Baseload       48.40     33.69  -1.19570
    2021-01-01    19.214      DE  Peakload       50.01     33.69   0.41430
    2021-01-02    19.214      NL  Baseload       50.56     33.69   0.96430
    ...              ...     ...       ...         ...       ...       ...
    2023-08-09    29.380      DE  Peakload       81.20     84.34  -6.45340
    2023-08-10    34.241      NL  Baseload       83.65     83.95 -13.34195
    2023-08-10    34.241      NL  Peakload       62.70     83.95 -34.29195
    2023-08-10    34.241      DE  Baseload      102.17     83.95   5.17805
    2023-08-10    34.241      DE  Peakload       85.08     83.95 -11.91195

    """
    ttf_spot = create_spot_timeseries(client=client, df=spot_ttf_df)
    power_spot = create_power_spot_panel_data(client=client, df=spot_power_df)
    eua_spot = create_eua_spot_timeseries(client=client, df=spot_eua_df)
    # Merge power, ttf and eua
    df = reduce(
        lambda left, right: pd.merge(left, right, on="Date", how="inner"),
        [ttf_spot, power_spot, eua_spot],
    )
    df["CSS Spot"] = (
        df["Power Spot"] - (1.95 * df["TTF Spot"]) - (0.36 * df["EUA Spot"])
    )
    df.reset_index(inplace=True)
    return df


def extract_power_loc_spread_forward_panel_data(
    css_forward_df: pd.DataFrame,
) -> pd.DataFrame:
    """Calculate forward location spread for power between NL, DE, FR and BE for the CSS."""
    df = css_forward_df[
        ["Date", "Country", "Load", "Contract String", "Full Contract", "Power Forward"]
    ].copy()
    df = pd.pivot(
        data=df,
        index=["Date", "Load", "Contract String", "Full Contract"],
        columns="Country",
        values="Power Forward",
    )
    df["NL-DE"] = df["NL"] - df["DE"]
    df["NL-FR"] = df["NL"] - df["FR"]
    df["NL-BE"] = df["NL"] - df["BE"]
    df["DE-BE"] = df["DE"] - df["BE"]
    df["DE-FR"] = df["DE"] - df["FR"]
    df["BE-FR"] = df["BE"] - df["FR"]
    df = df[["NL-DE", "NL-FR", "NL-BE", "DE-BE", "DE-FR", "BE-FR"]]
    df.reset_index(inplace=True)
    df = pd.melt(
        df,
        id_vars=["Date", "Load", "Contract String", "Full Contract"],
        value_name="Power Forward",
    )
    return df


def extract_css_loc_spread_spot_panel_data(css_spot_df: pd.DataFrame) -> pd.DataFrame:
    """Calculate spot location spread for the CSS between NL, DE, FR and BE for the CSS."""
    df = css_spot_df[["Date", "Country", "Load", "CSS Spot"]].copy()
    df = pd.pivot(data=df, index=["Date", "Load"], columns="Country", values="CSS Spot")
    df["NL-DE"] = df["NL"] - df["DE"]
    df["NL-FR"] = df["NL"] - df["FR"]
    df["NL-BE"] = df["NL"] - df["BE"]
    df["DE-BE"] = df["DE"] - df["BE"]
    df["DE-FR"] = df["DE"] - df["FR"]
    df["BE-FR"] = df["BE"] - df["FR"]
    df = df[["NL-DE", "NL-FR", "NL-BE", "DE-BE", "DE-FR", "BE-FR"]]
    df.reset_index(inplace=True)
    df = pd.melt(df, id_vars=["Date", "Load"], value_name="CSS Spot")
    return df


def get_hourly_spot_timeseries(client: ODSLPandasClient):
    """Get panel data of hourly spot for each country in gdm_constants.SPOT_POWER_HOURLY_MODEL_URI_LIST."""
    ts_list = []
    for spot_model_uri in gdm_constants.SPOT_POWER_HOURLY_MODEL_URI_LIST:
        print(f'Fetching hourly spot data for {spot_model_uri[-1]}: {spot_model_uri[0]}')
        ts = client.get_time_series('data', 'private', spot_model_uri[0], {'_scaling': '0'})
        # Rename column to NL or DE etc.
        ts.rename(columns={
            ts.columns[0]: spot_model_uri[-1]
        }, inplace=True)
        ts_list.append(ts)
        # Concat and melt
    df = reduce(lambda left, right: pd.merge(left, right, left_index=True, right_index=True), ts_list)
    df.index = pd.to_datetime(df.index)
    df.index = df.index.tz_localize("UTC").tz_convert("Europe/Amsterdam").tz_localize(None) # localize to None such that we get rid of utc offset designation (+01:00/+02:00)
    df.reset_index(inplace=True)
    df.rename(columns={"time":"Date"}, inplace=True)
    df = pd.melt(df, id_vars="Date", var_name="country", value_name="power_spot")
    return df