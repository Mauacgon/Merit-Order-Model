"""
Created on Tue Nov 19 12:30:17 2024

@author: Niranjan
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta
import matplotlib.pyplot as plt

import base64
import xlrd


# Settings...
isRunningInDatabricks = os.getenv('DATABRICKS_RUNTIME_VERSION') is not None
countries               = ['NL', 'DE', 'FR', 'BE']
countries_spotprices    = ['netherlands', "germany", "france", "belgium"]


# ==================================================================================================================
# Locations...

if isRunningInDatabricks:
    
    from REMIT_EMAIL import config
    from REMIT_EMAIL.email_pzem import PZEMEmail
        
    short_term_loc          = '/dbfs/mnt/silver/MOM/Short-Term/Model Outputs/GateClosureRuns/'
    epex_loc                = '/dbfs/mnt/silver/DATA_INGESTION/EPEX/'    
    real_time_prices_loc    = '/dbfs/mnt/silver/DATA_INGESTION/LIVE_PRICES/RealTimePrices.csv'    
    auto_trades_loc         = '/dbfs/mnt/silver/MOM/Short-Term/Model Outputs/GateClosureRuns/gate_closure_trades.csv'
    
    filepath_yml            = '/dbfs/mnt/silver/MOM/Inputdata/Config_Settings/MOM_PERFORMANCE_EMAIL/config.yml'   
    USER = dbutils.secrets.get(scope='secret_scope', key ='ds-e-mail-username')
    PASS = dbutils.secrets.get(scope='secret_scope', key ='ds-e-mail-password')
    
    
else:
    
    # short_term_loc          = 'C:/Merit Order Operational - Python/Systematic Trading/GateClosureRuns/'
    # epex_loc                = 'C:/Merit Order Operational - Python/Systematic Trading/EPEX/'    
    # real_time_prices_loc    = r'\\svpzemnasp0001.pzem.local.int\app_data\BU Portfolio Analytics\Shared\Merit Order Data\RealTimePrices.csv'    
    # auto_trades_loc         = "C:/Merit Order Operational - Python/Systematic Trading/gate_closure_trades.csv"
    short_term_loc          = '/dbfs/mnt/silver/MOM/Short-Term/Model Outputs/GateClosureRuns/'
    epex_loc                = '/dbfs/mnt/silver/DATA_INGESTION/EPEX/'
    real_time_prices_loc    = '/dbfs/mnt/silver/DATA_INGESTION/LIVE_PRICES/RealTimePrices.csv'
    auto_trades_loc         = '/dbfs/mnt/silver/MOM/Short-Term/Model Outputs/GateClosureRuns/gate_closure_trades.csv'
    
    
    # USER = config._O365_USER
    # PASS = config._O365_PASS
    USER = ''
    PASS = ''


# COMMAND ----------   
# ==================================================================================================================
# Read the gate closure runs and the spot results and the create the curves... 

def model_vs_spot():

    #Get the latest short term files...
    files_in_archive = os.listdir(short_term_loc)[::-1]
    
    MOM_string = datetime.now().strftime("%Y%m%d")
    XGB_string = datetime.now().strftime("%d_%m_%Y")
    
    MOM_FileName = [file for file in files_in_archive if (MOM_string in file) and ('EC OP' in file) and ('HourlyOutput' in file)]
    XGB_FileName = [file for file in files_in_archive if (XGB_string in file) and ('XGBoost_AllForecasts' in file)]
    
    # Tomorrow...
    tomorrow = datetime.now() + timedelta(days=1)
    tomorrow = tomorrow.strftime("%Y-%m-%d")
    end     = tomorrow + " 23:00:00"
    start   = datetime.now().strftime("%Y-%m-%d") + " 23:00:00"
    
    # Read the gateclosure run...
    df_mom = pd.read_csv(short_term_loc + MOM_FileName[0], delimiter =';', index_col = False, usecols = ['VALUEDATETIME', 'POWERPRICES_NL', 'POWERPRICES_DE', 'POWERPRICES_FR', 'POWERPRICES_BE'])
    df_mom = df_mom.loc[df_mom['VALUEDATETIME'] > start]
    df_mom = df_mom.loc[df_mom['VALUEDATETIME'] <= end]
    
    df_xgb = pd.read_csv(short_term_loc + XGB_FileName[0], delimiter =';', usecols = ['VALUEDATETIME', 'NL_XGBoost_EcOP', 'DE_XGBoost_EcOP', 'FR_XGBoost_EcOP', 'BE_XGBoost_EcOP'])
    df_xgb = df_xgb.loc[df_xgb['VALUEDATETIME'] > start]
    df_xgb = df_xgb.loc[df_xgb['VALUEDATETIME'] <= end]
    
    df_forecasts = pd.concat([df_mom, df_xgb], axis =1)
    df_forecasts = df_forecasts.loc[:, ~df_forecasts.columns.duplicated()].copy()
    df_forecasts.columns = [c.replace("POWERPRICES", "MOM") for c in list(df_forecasts.columns)]
    df_forecasts.columns = [c.replace("XGBoost_EcOP", "XGB") for c in list(df_forecasts.columns)]
    
    # Read the spot prices now...
    df_spot = []
    
    
    # cols = ["Hour " + str(h) for h in range(1,25)]
    cols = [f"Hour {h} Q{q}" for h in range(1,25) for q in range(1,5)]
    cols.insert(0, "Delivery day")
    cols = [cols.replace('Hour 3', 'Hour 3A') for cols in cols]
    
    # Interested delivery date... 
    delivery_day_of_interest = (datetime.now() + timedelta(days=1)).strftime("%d/%m/%Y")
    country_abb = 0
    
    
    for country in countries_spotprices:
    
        if country == 'germany': file_country = "germany_luxembourg"
        else: file_country = country
    
        # df_temp = pd.read_csv(epex_loc + country + "/Day-Ahead Auction/Hourly/Current/Prices_Volumes" + "/auction_spot_prices_" + file_country + "_" + datetime.now().strftime("%Y") + ".csv", skiprows = 1, delimiter =',', usecols=cols)
        df_temp = pd.read_csv(epex_loc + country + "/Day-Ahead Auction/Quarter-hourly/Current/Prices_Volumes" + "/auction_spot_15_prices_" + file_country + "_" + datetime.now().strftime("%Y") + ".csv", skiprows = 1, delimiter =',', usecols=cols)
        df_temp = df_temp[df_temp['Delivery day'] == delivery_day_of_interest]
        df_temp = df_temp.melt(id_vars=['Delivery day'], var_name='Hour', value_name= countries[country_abb] + '_Spot')
        df_temp = df_temp.groupby(
            df_temp['Hour'].str.slice(0,-3)
        ).agg({
            df_temp.columns[0]: 'first', 
            df_temp.columns[-1]: 'mean',
        }).sort_index(
            key=lambda x: x.map(lambda x: int(''.join([c for c in x if c.isdigit()])))
        ).reset_index()
        df_spot.append(df_temp)
        country_abb += 1
    
    #df_spot = pd.concat(df_spot, axis =1, ignore_index=True)
    date_hour_df = df_spot[0][['Delivery day', 'Hour', 'NL_Spot']]
    
    # Extract only the necessary columns from other DataFrames (excluding 'Date' and 'Hour')
    dfs_to_concat = [date_hour_df] + [df.drop(columns=['Delivery day', 'Hour']) for df in df_spot[1:]]
    combined_spot_df = pd.concat(dfs_to_concat, axis =1)
    combined_spot_df.reset_index(drop=True, inplace=True)
    df_forecasts.reset_index(drop=True, inplace=True)
    df_final = pd.concat([df_forecasts, combined_spot_df.iloc[:,2:]], axis =1)#, ignore_index = True)
    
    # Save the data from the model and the spot for this particular day...
    df_final.to_csv(short_term_loc + MOM_string + '_Forecast_Spot.csv', index = False)
    
    # For the email...
    df_da = df_final.copy()
    df_da.index = pd.to_datetime(df_da["VALUEDATETIME"])
    df_da = df_da.resample('D').mean()
    df_da.reset_index(inplace = True)
    
    # Update the forecasts of the gate closure runs...
    try:
        old_forecasts = pd.read_csv(short_term_loc + "GateClosureRun_Forecasts.csv", delimiter=';', decimal =',')
        # Append the forecasts and save the file...
        if ~old_forecasts['VALUEDATETIME'].isin(df_final['VALUEDATETIME']).all():
            appended_df = old_forecasts.append(df_final)
            appended_df.to_csv(short_term_loc +"GateClosureRun_Forecasts.csv", sep =';', decimal =',', index = False)
    except:
        print('Old forecast file not found.')    
        df_final.to_csv(short_term_loc +"GateClosureRun_Forecasts.csv", sep =';', decimal =',', index = False)
    
    ########################################################################################################################
    # Plot the hourly forecast and save them...
    colors = ['red', 'black']
    fig, axs = plt.subplots(2, 2, figsize=(10, 7), sharex=True)
    
    for i, country in enumerate(countries):
        row = i // 2
        col = i % 2
        ax = axs[row, col]
        x_values = range(len(df_final))
        ax.plot(df_final['VALUEDATETIME'], df_final[f'MOM_{country}'], label=f'MOM_{country}', color=colors[0])
        ax.plot(df_final['VALUEDATETIME'], df_final[f'{country}_XGB'], label=f'{country}_XGB', linestyle='--', color=colors[0])
        ax.plot(df_final['VALUEDATETIME'], df_final[f'{country}_Spot'], label=f'{country}_Spot', linestyle=':', color=colors[1])
        ax.set_xlim([0, len(df_final)-1])  # Set x-axis limits
        ax.set_title(f'{country} Prices')
        ax.set_xlabel('Hour')
        ax.set_ylabel('€/MWh')
        ax.legend()
    
        # Remove x-axis labels for the bottom subplots...
        if row == 1:
            ax.set_xticklabels([])
    
    plt.tight_layout()
    fig.savefig(short_term_loc + 'GateClosure_HourlyShape_' + MOM_string + '.png')
    plt.close()
    
    return MOM_string, df_da

# COMMAND ----------
# ==================================================================================================================
# Load the graphs created and send emails... 

def sendout_email(MOM_string, df_da, trades_df):

    df_da = df_da.iloc[:,1:]

    # load the image convert it to base64
    with open(short_term_loc + 'GateClosure_Trades_PNL' + '.png', 'rb') as image_file:
        pnl_image = base64.b64encode(image_file.read()).decode('utf-8')
        
        
    # load the image convert it to base64
    with open(short_term_loc + 'GateClosure_HourlyShape_' + MOM_string + '.png', 'rb') as image_file:
        hourlyshape_image = base64.b64encode(image_file.read()).decode('utf-8')
    
    
    # Send out the email... 
    email_dfs = dict()
    
    for country in countries:
        columns = ['VALUEDATETIME', f'{country}_Bid', f'{country}_Ask', f'MOM_{country}', f'{country}_XGB', f'{country}_Spot']
        email_dfs[country] = df_da[columns]
        email_dfs[country].rename(columns = {'VALUEDATETIME': 'Date'}, inplace = True)
        email_dfs[country]['Abs Error MOM'] = abs(df_da[f'MOM_{country}'] - df_da[f'{country}_Spot'])
        email_dfs[country]['Abs Error XGB'] = abs(df_da[f'{country}_XGB'] - df_da[f'{country}_Spot'])
        email_dfs[country] = email_dfs[country].round(2)
        email_dfs[country].columns = email_dfs[country].columns.str.replace(f'_{country}', '')
        email_dfs[country].columns = email_dfs[country].columns.str.replace(f'{country}_', '')

    
    SUBJECT = f"{MOM_string} DA Spot vs Model Forecasts"
    
    # Function to apply styles
    def style_trades(df):
        def style_row(row):
            # Style "Trade" column
            if row['Trade'] == 'Buy':
                trade_style = f'<td style="color: white; background-color: green;">{row["Trade"]}</td>'
            else:
                trade_style = f'<td style="color: white; background-color: red;">{row["Trade"]}</td>'
            
            # Style "PnL" column
            if row['PnL'] >= 0:
                pnl_style = f'<td style="color: green;">{row["PnL"]}</td>'
            else:
                pnl_style = f'<td style="color: red;">{row["PnL"]}</td>'
            #<td>{row['DateTime']}</td>
            # Return formatted row
            return f"""
            <tr>
                
                <td>{row['Model']}</td>
                <td>{row['Country']}</td>
                {trade_style}
                <td>{row['Price']}</td>
                {pnl_style}
            </tr>
            """
        # <th>DateTime</th>
        # Build HTML table
        table_header = """
        <table style="border-collapse: collapse; width: 100%;" border="1">
            <thead>
                <tr>
                    
                    <th>Model</th>
                    <th>Country</th>
                    <th>Trade (25 MW)</th>
                    <th>Price</th>
                    <th>PnL</th>
                </tr>
            </thead>
            <tbody>
        """
        table_rows = "\n".join([style_row(row) for _, row in df.iterrows()])
        table_footer = "</tbody></table>"
        return table_header + table_rows + table_footer
    
    # Generate styled HTML for the trades table
    if not trades_df.empty:
        styled_trades_html = style_trades(trades_df)
        
    else:
        styled_trades_html = """
        <p style="font-size:16px;">
        <br>
        Here are the forecasts from our models' gate closure run vs the Spot.
        </p>
        """
    
    # Add this to the email body
    HTMLBODY = f"""
    <p style="font-size:16px;">
    Hi,
    <br>
    <br>
    Here are the forecasts from our models' gate closure run vs the Spot.
    </p>
    <table style="width: 100%; border-spacing: 10px;">
        <tr>
            <td style="vertical-align: top; width: 50%;">
                <h3 style="margin: 0; padding: 0;">Netherlands</h3>
                {email_dfs["NL"].to_html(index=False, border=1)}
            </td>
            <td style="vertical-align: top; width: 50%;">
                <h3 style="margin: 0; padding: 0;">Germany</h3>
                {email_dfs["DE"].to_html(index=False, border=1)}
            </td>
        </tr>
        <tr>
            <td style="vertical-align: top; width: 50%;">
                <h3 style="margin: 0; padding: 0;">France</h3>
                {email_dfs["FR"].to_html(index=False, border=1)}
            </td>
            <td style="vertical-align: top; width: 50%;">
                <h3 style="margin: 0; padding: 0;">Belgium</h3>
                {email_dfs["BE"].to_html(index=False, border=1)}
            </td>
        </tr>    
    </table>
    <p style="font-size:12px;">
    *Bids and Asks in the above table are collected at 11:30<br>    
    </p>
    <h3>Trades based on models' forecast</h3>
    {styled_trades_html}
    <br>
    <img src="data:image/png;base64,{hourlyshape_image}" alt="Plot">
    <img src="data:image/png;base64,{pnl_image}" alt="Plot">
    <p style="font-size:16px;">
    Best regards,<br>
    Niranjan
    </p>
    """
    
    # Get configuration variables
    BASE_HORIZON_AND_THRESHOLDS, PEAK_HORIZON_AND_THRESHOLDS, EMAIL_LIST = config.read_config(filepath=filepath_yml)
    
    # Send email
    em = PZEMEmail(
        config._O365_HOST, config._O365_PORT, USER, PASS
    )
    em.set_details(EMAIL_LIST, SUBJECT)
    em.set_htmlbody(HTMLBODY)
    em.send_message()
    del em

# COMMAND ----------
# ==================================================================================================================
# MAIN TRADING FUNCTION...

def trade_and_save_pnl(df, MOM_string):
    
    trades = []

    for country in countries:
        bid_col = f"{country}_Bid"
        ask_col = f"{country}_Ask"
        mom_col = f"MOM_{country}"
        xgb_col = f"{country}_XGB"
        spot_col = f"{country}_Spot"
        
        # Check if Bid and Ask columns are available and not empty
        if bid_col in df.columns and ask_col in df.columns:
            for index, row in df.iterrows():
                # MOM Model Trading Logic
                if not pd.isna(row[ask_col]) and row[mom_col] > row[ask_col]:                           # Buying condition
                    pnl_mom = (row[spot_col] - row[ask_col]) * 25 * 24 if not pd.isna(row[spot_col]) else 0
                    trades.append({
                        'DateTime': datetime.now().strftime("%d-%m-%Y"),
                        'Model': 'MOM',
                        'Country': country,
                        'Trade': 'Buy',
                        'Price': row[ask_col],
                        'PnL': pnl_mom
                    })
                
                if not pd.isna(row[bid_col]) and row[mom_col] < row[bid_col]:                           # Selling condition
                    pnl_mom = (row[bid_col] - row[spot_col]) * 25 * 24 if not pd.isna(row[spot_col]) else 0
                    trades.append({
                        'DateTime': datetime.now().strftime("%d-%m-%Y"),
                        'Model': 'MOM',
                        'Country': country,
                        'Trade': 'Sell',
                        'Price': row[bid_col],
                        'PnL': pnl_mom
                    })

                # XGB Model Trading Logic
                if not pd.isna(row[ask_col]) and row[xgb_col] > row[ask_col]:                           # Buying condition
                    pnl_xgb = (row[spot_col] - row[ask_col]) * 25 * 24 if not pd.isna(row[spot_col]) else 0
                    trades.append({
                        'DateTime': datetime.now().strftime("%d-%m-%Y"),
                        'Model': 'XGB',
                        'Country': country,
                        'Trade': 'Buy',
                        'Price': row[ask_col],
                        'PnL': pnl_xgb
                    })
                
                if not pd.isna(row[bid_col]) and row[xgb_col] < row[bid_col]:                           # Selling condition
                    pnl_xgb = (row[bid_col] - row[spot_col]) * 25 * 24 if not pd.isna(row[spot_col]) else 0
                    trades.append({
                        'DateTime': datetime.now().strftime("%d-%m-%Y"),
                        'Model': 'XGB',
                        'Country': country,
                        'Trade': 'Sell',
                        'Price': row[bid_col],
                        'PnL': pnl_xgb
                    })

    if len(trades) >= 1:
      
      # Convert trades to a DataFrame
      trades_df = pd.DataFrame(trades)
      trades_df['PnL'] = round(trades_df['PnL'])
      #trades_df['PnL'] = pd.to_datetime(trades_df['DateTime']).dt.strftime("%Y-%m-%d")
      
      today_trades = trades_df.copy()
      
      # Save or update CSV
      if os.path.exists(auto_trades_loc):
          existing_data = pd.read_csv(auto_trades_loc)
          trades_df = pd.concat([existing_data, trades_df], ignore_index=True)

      trades_df.to_csv(auto_trades_loc, index=False)
      trades_df.to_csv(auto_trades_loc[:-4] + datetime.now().strftime("_%d_%m_%Y.csv"), index=False)
      
      print(f"Trade history updated in {auto_trades_loc}")
      
      # Ensure DateTime column is datetime for proper sorting
      trades_df['DateTime'] = pd.to_datetime(trades_df['DateTime'], format = "%d-%m-%Y")
      
      # Get the list of unique countries
      #countries = trades_df['Country'].unique()
      
      # Define custom styles for models
      model_styles = {
          'MOM': {'bar_color': 'red', 'line_color': 'red', 'line_style': 'solid'},
          'XGB': {'bar_color': 'lightcoral', 'line_color': 'red', 'line_style': 'dashed'}
      }
      
      # Create a grid layout for the plots
      num_countries = len(countries)
      rows = 2
      cols = 2
      fig, axes = plt.subplots(rows, cols, figsize=(16, 12))  # Adjust size as needed
      axes = axes.flatten()  # Flatten to iterate easily

      for i, country in enumerate(countries):
          # Filter data for the current country
          country_data = trades_df[trades_df['Country'] == country]
          
          # Sort by DateTime for proper plotting
          country_data = country_data.sort_values(by='DateTime')

          # Group by model and date for daily PnL
          daily_pnl = country_data.groupby(['Model', 'DateTime'])['PnL'].sum().unstack(level=0, fill_value=0)
          
          # Calculate cumulative PnL
          cumulative_pnl = daily_pnl.cumsum()

          # Get the corresponding subplot axis
          ax = axes[i]

          # Bar chart for daily PnL
          x = np.arange(len(daily_pnl.index))  # X-axis positions
          bar_width = 0.4  # Width of bars
          for j, model in enumerate(daily_pnl.columns):
              ax.bar(
                  x + j * bar_width, 
                  daily_pnl[model], 
                  width=bar_width, 
                  label=f'Daily PnL ({model})',
                  color=model_styles[model]['bar_color']
              )
          
          # Line chart for cumulative PnL
          for model in cumulative_pnl.columns:
              ax.plot(
                  x + (bar_width / 2),  # Align lines with bars
                  cumulative_pnl[model],
                  label=f'Cumulative PnL ({model})',
                  color=model_styles[model]['line_color'],
                  linestyle=model_styles[model]['line_style'],
                  marker='o'
              )
              
              # Annotate the cumulative PnL at the end of the line
              ax.text(
                  x[-1] + (bar_width / 2),  # Position at the last x value
                  cumulative_pnl[model].iloc[-1],  # Last cumulative PnL value
                  f"{cumulative_pnl[model].iloc[-1]:.2f}",  # Format the value
                  fontsize=10, 
                  fontweight='bold',
                  color=model_styles[model]['line_color']
              )
          
          # Customize the plot
          ax.set_xticks(x + bar_width / 2)
          ax.set_xticklabels(daily_pnl.index.date, rotation=45)  # Align x-ticks with bars
          ax.set_title(f"Daily and Cumulative PnL for {country}")
          ax.set_xlabel("Date")
          ax.set_ylabel("PnL")
          ax.legend(title="Legend")
          ax.grid(axis='y', linestyle='--', alpha=0.7)

      # Remove empty subplots if any
      for j in range(len(countries), len(axes)):
          fig.delaxes(axes[j])
      
      # Adjust layout
      plt.tight_layout()

      # Save the figure as a PNG file
      plt.savefig(short_term_loc + 'GateClosure_Trades_' + MOM_string + '.png', dpi=300)
      plt.savefig(short_term_loc + 'GateClosure_Trades_PNL.png', dpi=300)
      print(f"Graphs saved as {short_term_loc + 'GateClosure_Trades_.png'}")
      
      return today_trades
   
    else:
      return  pd.DataFrame(trades)

# COMMAND ----------
# ==================================================================================================================
# Run the functions...

# Compare the spot and the gate closure run and create the graphs.  
print("Getting the gate closure run's forecast and the spot prices....\n")

MOM_string, df_da = model_vs_spot() 

print("Finished collecting the forecasts and spot results. Now collecting market prices from 11:30 \n")

# ========================================
# Trade based on the model forecasts but only if the prices are from today and if bid/ask is available.
# Read the market prices at 11:30

df_market = pd.read_csv(real_time_prices_loc)
prices_time = datetime.strptime(df_market.iloc[-1,-1], '%m/%d/%Y %H:%M')

df_market           = df_market.iloc[:3,:]

bid_ask = []
bid_ask.append(datetime.now().strftime("%Y-%m-%d 00:00:00"))

bid_index = 1
ask_index = 2

for country in countries:
    bid_ask.append(df_market.iloc[2, bid_index])
    bid_ask.append(df_market.iloc[2, ask_index])
    
    bid_index += 8
    ask_index += 8

df_bidask = pd.DataFrame([bid_ask], columns= ['VALUEDATETIME', 'NL_Bid', 'NL_Ask', 'DE_Bid', 'DE_Ask', 'FR_Bid', 'FR_Ask', 'BE_Bid', 'BE_Ask'])
df_bidask.iloc[:, 1:] = df_bidask.iloc[:, 1:].astype(float)

# ========================================
# Read the models' forecast and save everything in one single csv...
df_everything = pd.concat([df_bidask, df_da], axis = 1)

now = datetime.now()

print("Now checking the bid/ask and making trades based on models' forecast...\n")
if prices_time.date() == now.date() and 10 <= prices_time.hour <= 12:
    trades_df = trade_and_save_pnl(df_everything, MOM_string)
else:
    trades_df = pd.DataFrame([])

# Use the graphs created in the above functions and then send out the email...
print("Potential trades done. Now sending out email with graphs of the prices and pnl...\n")
sendout_email(MOM_string, df_everything, trades_df)
print("SUCCESSS!!!!")