from datetime import datetime, timedelta, date
from multiprocessing import Pool, Manager
from functools import partial
import os, glob, logging, sys, fnmatch, itertools


try:
    dbutils.widgets.text("cloudLocation", "/dbfs/mnt/silver/MOM/Prod_Base Case/")
    dbutils.widgets.text("scenario", "*")
    cloudLocation = dbutils.widgets.get("cloudLocation")
    scenario = dbutils.widgets.get("scenario")
    
except NameError:
    
    cloudLocation = '/dbfs/mnt/silver/MOM/Prod_Base Case/'
    scenario = '*'


# Additional patterns: Summary Outputs targeted files (WindModelInputs, Location Spreads, Calibration)
summary_filename_patterns = [
    '*_WindModelInputs.*',
    '*_Location Spreads.*',
    '*_Calibration.*',
]



if 'Strategic' in cloudLocation:
    pattern = os.path.join(
        cloudLocation,          # Base cloud location 
        '[0-9][0-9][0-9][0-9]', # Year
        '[0-9][0-9]',           # Month
        '*',                    # RunDate
        'Model Outputs',        # Model Outputs folder
        scenario,               # Scenario subfolder inside Model Outputs
        '*.csv',                # All CSV files
    )
    
    summary_patterns = [
        os.path.join(
            cloudLocation,
            '[0-9][0-9][0-9][0-9]',  # Year
            '[0-9][0-9]',            # Month
            '*',                     # RunDate
            'Model Outputs',
            scenario,
            'Summary Outputs',
            ptn,
        )
        for ptn in summary_filename_patterns
    ]
        
else:
    # Prod_Base Case
    pattern = os.path.join(
        cloudLocation,          # Base cloud location 
        '[0-9][0-9][0-9][0-9]', # Year
        '[0-9][0-9]',           # Month
        '[0-9][0-9]',           # Day
        '*',                    # Scenario
        'Model Outputs',        # Model Outputs folder
        scenario,               # Scenario subfolder inside Model Outputs
        '*.csv',                # All CSV files
    )
    
    summary_patterns = [
        os.path.join(
            cloudLocation,
            '[0-9][0-9][0-9][0-9]',  # Year
            '[0-9][0-9]',            # Month
            '[0-9][0-9]',            # Day
            '*',                     # Scenario (run id)
            'Model Outputs',
            scenario,
            'Summary Outputs',
            ptn,
        )
        for ptn in summary_filename_patterns
    ]


# Calculate the cutoff dates
# Default retention: 3 months
cutoff_date = date.today() - timedelta(days=90)
# Business as Usual retention: 1 year
cutoff_date_bau = date.today() - timedelta(days=365)
# 1 month cutoff for recent data
cutoff_date_1month = date.today() - timedelta(days=30)


# COMMAND ----------

def setup_logging(cloudLocation):
    """
    Setup logging configuration with file and console handlers.
    Returns the logger instance and log file path.
    """
    # Create logs directory if it doesn't exist
    log_dir = os.path.join(cloudLocation, 'logs')
    os.makedirs(log_dir, exist_ok=True)
    
    # Create log filename with timestamp
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_filename = f'cleanup_{timestamp}.log'
    log_filepath = os.path.join(log_dir, log_filename)
    
    # Configure logger
    logger = logging.getLogger('MOM_Cleanup')
    logger.setLevel(logging.INFO)
    # Avoid duplicate logs by disabling propagation to root logger
    logger.propagate = False
    # Remove existing handlers to avoid duplicates if setup is called multiple times
    logger.handlers.clear()
    
    # File handler
    file_handler = logging.FileHandler(log_filepath)
    file_handler.setLevel(logging.INFO)
    file_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(file_formatter)
    
    # Console handler
    console_handler = logging.StreamHandler(stream=sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter('%(levelname)s - %(message)s')
    console_handler.setFormatter(console_formatter)
    
    # Add handlers to logger
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger, log_filepath


def cleanup_old_logs(log_dir, cutoff_date, logger):
    """
    Delete log files older than 3 months.
    """
    log_pattern = os.path.join(log_dir, 'cleanup_*.log')
    deleted_logs = 0
    
    logger.info(f"Checking for old log files in {log_dir}...")
    
    for log_file in glob.glob(log_pattern):
        try:
            # Extract date from filename: cleanup_YYYYMMDD_HHMMSS.log
            filename = os.path.basename(log_file)
            date_str = filename.split('_')[1]  # Get YYYYMMDD part
            
            try:
                log_date = datetime.strptime(date_str, '%Y%m%d').date()
            except ValueError:
                logger.warning(f"Could not parse date from log filename: {filename}")
                continue
            
            # Delete if older than cutoff
            if log_date < cutoff_date:
                os.remove(log_file)
                deleted_logs += 1
                logger.info(f"Deleted old log file: {log_file} (Date: {log_date})")
        
        except Exception as e:
            logger.error(f"Error processing log file {log_file}: {str(e)}")
    
    if deleted_logs > 0:
        logger.info(f"Deleted {deleted_logs} old log file(s)")
    else:
        logger.info("No old log files to delete")


def process_file(file, cloudLocation, cutoff_date):
    """
    Process a single file and decide deletion based on age and scenario:
    - Within 3 months: keep everything
    - Older than 3 months:
        * Scenario == "Base Case": keep only Wednesdays (delete Mon/Tue/Thu/Fri/Sat/Sun)
        * Other scenarios: delete regardless of weekday
    Returns a tuple: (status, file, file_date, error_message)
    status can be: 'deleted', 'skipped', 'error'
    """
    try:
        # Extract path parts relative to cloudLocation
        path_parts = file.replace(cloudLocation, '').split(os.sep)
        norm_parts = [p for p in path_parts if p]

        # Determine file date from leading YYYY/MM/DD (or YYYY/MM for Strategic -> day=1)
        try:
            file_date = date(*[int(i) for i in norm_parts[:3]])
        except Exception as e:
            try:
                file_date = date(*[int(i) for i in norm_parts[:2]] + [1])
            except Exception:
                return ('error', file, None, f"Error parsing date: {str(e)}")

        # Determine scenario folder just after 'Model Outputs' (robust across structures)
        scenario_name = None
        try:
            mo_idx = norm_parts.index('Model Outputs')
            if mo_idx + 1 < len(norm_parts):
                scenario_name = norm_parts[mo_idx + 1]
        except ValueError:
            # 'Model Outputs' not in path; leave scenario_name as None
            pass

        # Special rule: Summary Outputs targeted files are always deleted if older than 3 months
        if 'Summary Outputs' in norm_parts:
            base = os.path.basename(file)
            if any(fnmatch.fnmatch(base, ptn) for ptn in summary_filename_patterns):
                if file_date < cutoff_date:
                    if os.path.isfile(file):
                        os.remove(file)
                        return ('deleted', file, file_date, 'Summary Outputs targeted file (>3 months)')
                    else:
                        return ('error', file, file_date, 'File not found')
                else:
                    return ('skipped', file, file_date, 'Summary Outputs targeted file (<=3 months)')

        # Choose effective cutoff by scenario
        is_base_case = (scenario_name and scenario_name.lower() == 'base case')
        is_bau = (scenario_name and scenario_name.lower() == 'business as usual')
        effective_cutoff = cutoff_date_bau if is_bau else cutoff_date

        # Only delete files older than the effective cutoff, with special rule for 'Base Case'
        if file_date < effective_cutoff:
            if is_base_case:
                # For Base Case: keep Wednesdays, delete others
                if file_date.weekday() != 2:  # 2 == Wednesday
                    if os.path.isfile(file):
                        os.remove(file)
                        return ('deleted', file, file_date, None)
                    else:
                        return ('error', file, file_date, "File not found")
                else:
                    # Wednesday: keep only *1.csv, *2.csv, *3.csv (where digit is not preceded by another digit)
                    base = os.path.basename(file)
                    # Check if file ends with non-digit followed by 1/2/3.csv
                    import re
                    if re.search(r'[^\d][123]\.csv$', base):
                        return ('skipped', file, file_date, "Wednesday - kept (Base Case, simulation 1/2/3)")
                    else:
                        if os.path.isfile(file):
                            os.remove(file)
                            return ('deleted', file, file_date, "Wednesday - deleted (Base Case, not simulation 1/2/3)")
                        else:
                            return ('error', file, file_date, "File not found")
            else:
                # For all other scenarios: delete regardless of weekday
                if os.path.isfile(file):
                    os.remove(file)
                    return ('deleted', file, file_date, None)
                else:
                    return ('error', file, file_date, "File not found")
        else:
            # File is between 1 month and 3 months
            # Within 1 month: keep everything
            if file_date >= cutoff_date_1month:
                return ('skipped', file, file_date, "Within 1 month")
            
            # Between 1-3 months:
            # For Wednesday: keep everything
            # For other days: keep only simulation 1/2/3 files
            if file_date.weekday() == 2:  # Wednesday
                return ('skipped', file, file_date, "Between 1-3 months (Wednesday)")
            else:
                # Non-Wednesday: keep only *1.csv, *2.csv, *3.csv (where digit is not preceded by another digit)
                base = os.path.basename(file)
                import re
                if re.search(r'[^\d][123]\.csv$', base):
                    return ('skipped', file, file_date, "Between 1-3 months (simulation 1/2/3)")
                else:
                    if os.path.isfile(file):
                        os.remove(file)
                        return ('deleted', file, file_date, "Between 1-3 months (not Wednesday, not simulation 1/2/3)")
                    else:
                        return ('error', file, file_date, "File not found")
    
    except Exception as e:
        return ('error', file, None, f"Unexpected error: {str(e)}")

# COMMAND ----------

def main():
    # Setup logging
    logger, log_filepath = setup_logging(cloudLocation)
    
    logger.info("="*80)
    logger.info("MOM Cleanup Script Started")
    logger.info("="*80)
    logger.info(f"Log file: {log_filepath}")
    logger.info(f"Cloud location: {cloudLocation}")
    logger.info(f"Cutoff date (3 months): {cutoff_date}")
    logger.info(f"Cutoff date (1 month): {cutoff_date_1month}")
    logger.info(f"Cutoff date (BAU 1 year): {cutoff_date_bau}")
    logger.info(f"Pattern: {pattern}")
    
    # Cleanup old log files first
    log_dir = os.path.join(cloudLocation, 'logs')
    cleanup_old_logs(log_dir, cutoff_date, logger)
    
    logger.info("="*80)
    logger.info("Starting CSV File Cleanup (Keep all within 3 months; Base Case: keep only Wednesdays older than 3 months; Business as Usual: delete only when older than 1 year; Other scenarios: delete when older than 3 months)")
    logger.info("Additionally: In Summary Outputs/, delete *_WindModelInputs.*, *_Location Spreads.*, *_Calibration.* if older than 3 months")
    logger.info("="*80)
    
    # Use partial to create a function with fixed arguments
    process_func = partial(process_file, cloudLocation=cloudLocation, cutoff_date=cutoff_date)
    
    deleted_count = 0
    skipped_count = 0
    error_count = 0
    
    # Determine number of worker processes (adjust as needed)
    num_workers = os.cpu_count() or 4
    
    logger.info(f"Using {num_workers} worker processes")
    
    # Use Pool.imap to process files in parallel
    try:
        with Pool(processes=num_workers) as pool:
            # Process files lazily using imap (maintains order, good for large iterables)
            # Combine general pattern with Summary Outputs targeted patterns as generators
            all_files = itertools.chain(glob.iglob(pattern), *(glob.iglob(p) for p in summary_patterns))
            results = pool.imap(process_func, all_files, chunksize=100)
            
            # Process results as they come in
            for status, file, file_date, error_msg in results:
                if status == 'deleted':
                    deleted_count += 1
                    logger.info(f"Deleted file: {file} (Date: {file_date}, {file_date.strftime('%A')})")
                elif status == 'skipped':
                    skipped_count += 1
                    # Log skipped files at DEBUG level to reduce noise
                    reason = error_msg if error_msg else "within 3 months"
                    logger.debug(f"Skipped file ({reason}): {file} (Date: {file_date}, {file_date.strftime('%A') if file_date else 'N/A'})")
                else:  # error
                    error_count += 1
                    logger.error(f"Error processing file: {file} – {error_msg}")
    
    except Exception as e:
        logger.error(f"Fatal error during cleanup: {str(e)}", exc_info=True)
        raise
    
    logger.info("="*80)
    logger.info("MOM Cleanup Completed")
    logger.info("="*80)
    logger.info(f"Files deleted: {deleted_count}  (Base Case non-Wed >3 months; BAU >1 year; all other scenarios >3 months)")
    logger.info(f"Files kept: {skipped_count}  (all within 3 months; Base Case Wednesdays >3 months; BAU within 1 year)")
    logger.info(f"Errors encountered: {error_count}")
    logger.info(f"Log file saved to: {log_filepath}")
    logger.info("="*80)


if __name__ == '__main__':
    main()