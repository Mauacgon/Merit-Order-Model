
# BS30 REMIT Email

The Merit Order Model forecasts prices for different scenarios, 1 of which is the Remit Scenario.
In this scenario the future available capacity of the BS30 nuclear plant is slightly reduced relative to our Base Case scenario.
It is important to know whether this reduction may have a significant impact on wholesale power prices. Using pre-defined 
thresholds we calculate whether the price spread between the Base Case and Remit Scenario exceeds these thresholds.
If the thresholds are exceeded, a warning email will be sent out to Risk and Compliance.

### Steps in the script
1) Extract the latest Daily Delta .csv file in the Scenario Remit folder
2) Extract the base and peak power price simulation differences separately
3) Calculate the 75th and 95th percentiles for different contracts (i.e. 1 week ahead, 3 months ahead)
4) Determine whether 75th percentiles exceeds the thresholds
5) Send out email regardless of the thresholds being exceeded or not

# Running locally
If you want to work on this locally you should clone this repository and move the BS30 Remit Email.py file located in the *notebooks* folder into the *src* > *python* folder.
See the directory tree below:
```
notebooks/
src/
├─ matlab/
├─ python/
│  ├─ REMIT_EMAIL/
│  ├─ BS30 Remit Email.py
```

After doing so, you should change the line ```RUN_LOCAL = False``` to ```RUN_LOCAL = True```. This will 
import the sample Daily Delta csv file in the *sample* folder located inside the *REMIT_EMAIL* sub-module folder. It will
also use a sample rundate string specified in config.py.

Next, you should add the password of the no-reply email if you want to send out an email. You can do so by changing the ```_O365_PASS```
empty string in ```config.py```.

# Running on the cloud
If you want to run this in the cloud you should use the BS30 Remit Email notebook in the *notebooks* folder. Make sure that ```RUN_LOCAL``` is set to ```False```.

The BS30 Remit Email is given 3 parameters via Azure Data Factory and they are retrieved in the ```dbutils.widgets.get``` calls. The following 3 values are supplied:
* cloudLocation: gives the cloud location (i.e. '/dbfs/mnt/silver/MOM/Prod_Base Case/')
* shortFolderString: gives the date and the rundate (i.e. '2022/07/12/20220713010012')
* scenarioName: gives the scenario name (i.e. 'Base Case' or 'Scenario Remit')
* rundate: gives the rundate (i.e. '20220713010012')

## Changing the parameters (for cloud and local development)
You can change the following settings in the ```config.py``` file
* Email settings:
    * Office 365 host (```_O365_HOST```), port (```_O365_PORT```), the email address (```_O365_USER```) and password (```_O365_PASS```) of the no-reply email. If you try to run this locally without updating ```_O365_PASS``` variable in ```config.py``` you will get an authetication error when you try to send the email.
    * *NOTE*: if you are running this in the cloud, the email address and password are retrieved through Azure's Key Vault. Any changes would have to be made over there.

You can change the following settings in the ```config.yml``` located in ```MOM/Prod_Base Case/Inputdata/Config_Settings/REMIT_EMAIL/``` in the DEV Azure Storage Explorer. Go to the Azure Storage Explorer > PZEM BICC Data Science DEV > Storage Accounts > sapzemweuddssilver01 > Blob Containers > silver-pdp-ds.
* Threshold settings:
    * The thresholds for base and peak prices are defined in a dictionary that consists of a key-value pair, where the key is the 'contract' and the value if a list consisting of the forecast horizon and the corresponding thresholds.
    * For example:
        ```
        BASE_HORIZON_AND_THRESHOLDS = {
        'D': [1, [1.20]],
        'W': [1, [1.20]],
        'M': [3, [0.75, 0.75, 0.75]],
        'Q': [4, [0.75, 2, 0.75, 0.75]],
        'Y': [3, [0.75, 0.75, 0.75]],
        }
        ```
        Shows that we set define thresholds for day-ahead (D), week-ahead (W), month-ahead (M), quarter-ahead (Q) and year-ahead (Y).

        For day-ahead the first element of the list is 1 - which indicates that we only want a forecast horizon of D+1. The threshold for day-ahead is set to 1.20.

        If we would want to add checks for up to 3 days ahead, we can simply change the 1 to 3. We should adjust the thresholds accordingly, hence we should supply 3 thresholds such as 1.20, 1.25 and 1.28 for example.
* Recipients list:
    * Change the ```EMAIL_LIST``` to add people to the mailing list.
    * *NOTE*: In the sample directory there is also a sample config.yml file in which you can change the email recipients list if you are running this locally