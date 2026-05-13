import yaml


# Sample data directory and rundate
sample_yml_filepath = r'REMIT_EMAIL/sample/config.yml'
sample_filepath = r'REMIT_EMAIL/sample/Daily_20220711_REMIT_Delta_Daily.csv'
sample_rundate = "20220711010030"

# Office365 PEC details.
_O365_HOST = 'smtp.office365.com'
_O365_PORT = 587
_O365_USER = 'no-reply-datascience@pzem.nl'
_O365_PASS = ''


def read_config(filepath: str):
    ''' Read .yml file containing config settings '''
    # Open YAML file with settings
    with open(filepath) as c:
        config = yaml.load(c, Loader=yaml.Loader)

    # Read base and peakload thresholds 
    BASE_HORIZON_AND_THRESHOLDS = config['BASE_HORIZON_AND_THRESHOLDS']
    PEAK_HORIZON_AND_THRESHOLDS = config['PEAK_HORIZON_AND_THRESHOLDS']
    # Read email list
    EMAIL_LIST = config['EMAIL_LIST']

    return BASE_HORIZON_AND_THRESHOLDS, PEAK_HORIZON_AND_THRESHOLDS, EMAIL_LIST
