# c1) dwh_config.py
####################################################################
## MODULE TO SET THE PIPELINE ANALYSIS PARAMETERS (CONFIGURATION) ##
####################################################################
import os
from pathlib import Path


# --- A. FILE PATHS AND DIRECTORIES ---
BASE_DIR = Path(__file__).resolve().parent

# Input data file (relative to this directory)
# Ensure the folder 'data' exists or adjust this path to where your CSV actually is.
# If your CSV is in the same folder as the scripts, remove / 'data'

#  Choose analysis mode with APP_MODE: 
# This is set depending on whether we are in testing/development phase or commissioning/production phase
# for testing/development data, set to 'TESTING'
# for commissioning/production data, set to 'PRODUCTION'
# Note: To add any more possibile options, update the ANALYTICS_SQL_MA dict below in F. HELPERS section
APP_MODE = 'TESTING'
# APP_MODE = 'PRODUCTION'


if APP_MODE == 'TESTING':
    INPUT_DATAFILE_PATH = BASE_DIR / 'DATA' / 'test_mock_data.csv'  # use for test
else: # any invlaid APP_MODE will cause error in dwh_main/validate_config, so no need to be more specific here
    INPUT_DATAFILE_PATH = BASE_DIR / 'DATA' / 'production_mock_data.csv' # use for production

SQL_DIR = BASE_DIR # Assuming SQL files are in the root or 'sql' subfolder

# Output files
EXPORT_DIR = BASE_DIR / 'exports'
EXPORT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_REPORT_FILE = EXPORT_DIR / 'test_phase_analytics_report.txt' # read for TESTING mode only
OUTPUT_CSV_FILE = EXPORT_DIR / 'test_phase_metrics_table.csv' # also read for TESTING mode
QUARANTINE_FILE = EXPORT_DIR / 'quarantined_events.csv'


# --- B. DWH SETUP AND CONTROL FLAGS ---

# Global setting to determine tyif DDL scripts should be run

# Use False if the DB is already set up to save time/avoid errors
SETUP_DB = True

# Control for destructive Table DDL (DROP/CREATE). Set False to protect data.
SETUP_TABLES = True

# Control for non-destructive View DDL (CREATE OR ALTER VIEW). 
# Set True to easily update business logic views.
SETUP_VIEWS = True

# Data loading
SHOULD_LOAD_DATA = True # Set to False to skip the ETL loading step


# --- C. DATABASE CONNECTION SETTINGS ---

DB_TYPE = 'SQL_SERVER' 

if APP_MODE == 'TESTING':
    DB_NAME = 'Production_Floor_DWH'
else: # any invlaid APP_MODE will cause error in dwh_main/validate_config, so no need to be more specific here
    DB_NAME = 'Production_Floor_DWH_PROD_PHASE'


DB_CONFIGS = {
    'SQL_SERVER': {
        'server': os.getenv('DB_SERVER', 'localhost'), # Replace with your server name if env var not set
        'database': DB_NAME,
        'driver': os.getenv('DB_DRIVER', 'ODBC Driver 18 for SQL Server'),
        'username': None, 
        'password': None,
        'trusted_connection': True,
        'encrypt': True,     # Required for some newer SQL Server configurations
        'trust_cert': True   # Bypasses SSL certificate validation errors
    },
    'POSTGRESQL': {
        'server': os.getenv('PG_HOST', 'localhost'),
        'port': os.getenv('PG_PORT', 5432),
        'database': DB_NAME,
        'username': 'postgres', 
        'password': 'your_postgres_password_here' 
    }
}

# --- D. ETL SETTINGS ---

# Normalization map 1: Map csv status string to integer status_id
# This MUST match the values inserted into Dim_Status table

STATUS_MAP = {
    'START': 1,
    'ON': 2,
    'STOP': 3
}

# Normalization map 2: Map csv reason_stop string to integer reason_stop_id
# This MUST match the values inserted into Dim_Status table
REASON_MAP = {
    'NORM': 1,
    'MAINT': 2,
    'ERR': 3,
    'NONE': 0  # Used for START/ON statuses
}

# Definitions map 1:  Map Shift Definitions (for reporting/validation)
SHIFTS = {
    'MORNING': (6, 14),
    'AFTERNOON': (14, 22),
    'NIGHT': (22, 6)
}
# --- E. ANALYTICS PARAMETERS ---

# LINE_ID_Q1 = 'gr-np-47'
# TOP_LINES_Q3 = 1 

# LINE_FILTER = SELECT lines for which to report the stats (instead of all)
# Set to None for 'Global Floor' analysis of all lines.
# Set to a list for specific lines, e.g., ['gr-np-47', 'gr-np-55']
LINE_FILTER = None # will inclujde all lines
# LINE_FILTER = ['L1',''] # will only include lines listed
 
# The desired number of lines for the Downtime Top-N report
TOP_N_DOWNTIME_TARGET = 3

# Parameters for CSV exports
EXPORT_CSV = True # Set to False to not export a csv file at all
# EXPORT_LINE_METRICS = True # Controls if csv will allow to filter by line # currently not used
# EXPORT_SHIFT_METRICS = True # Controls if csv will allow to filter by shift # currently not used

# --- F. HELPERS ---

def get_active_credentials():
    """Returns the credentials dictionary for the currently selected DB_TYPE."""
    if DB_TYPE not in DB_CONFIGS:
        raise ValueError(f"DB_TYPE '{DB_TYPE}' is not defined in DB_CONFIGS.")
    return DB_CONFIGS[DB_TYPE]

ANALYTICS_SQL_MAP = {
    'TESTING': 'dwh_analytics_testing.sql',
    'PRODUCTION': 'dwh_analytics_production.sql'
}    

##END##