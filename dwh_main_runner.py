# c2) dwh_main_runner.py
#####################################
##MAIN MODULE FOR EXECUTION OF CODE##
#####################################

import sys
import time
import traceback
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

# Import configuration settings and file paths
import dwh_config 
from dwh_config import get_active_credentials

# Import core pipeline modules
import dwh_db_setup
import dwh_sql_connection
import dwh_etl_pipeline
import dwh_analytics


# --- Validation Functions ---
# Check if user selected dwh_config.APP_MODE is appliacble
# If the selected mode is not permitted, raise ValueError and terminate the code

def validate_config():
    if dwh_config.APP_MODE not in dwh_config.ANALYTICS_SQL_MAP:
        # We use .keys() only for the error message formatting
        valid_options = ", ".join([f"'{m}'" for m in dwh_config.ANALYTICS_SQL_MAP.keys()])
        raise ValueError(
            f"\n[CONFIG ERROR] Invalid APP_MODE: '{dwh_config.APP_MODE}'\n"
            f"Please choose from: {valid_options}"
            )

# --- Main Execution Functions ---

def execute_pipeline():
    """
    Main function to run the DWH pipeline from setup to reporting.
    """

    # make the dwh_config.APP_MODE first

    validate_config()

    start_time = time.time()
    successful_run = False # <-- Flag to track successful completion
    
    # 1. Configuration Setup
    credentials = get_active_credentials()
    db_type = dwh_config.DB_TYPE
    
    print("====================================================")
    print(f"DWH PIPELINE STARTING ({db_type} Backend)")
    print("====================================================")
    print(f"Target DB:   {dwh_config.DB_NAME}")
    print(f"Input File:  {dwh_config.INPUT_DATAFILE_PATH.name}")
    print(f"Export Dir:  {dwh_config.EXPORT_DIR.name}/")
    
    # Initialize the engine to the target DWH (non-master connection)
    dwh_engine: Engine = None
    
    try:
        # --- PHASE 1: INFRASTRUCTURE SETUP ---
        
        # db_setup.initialize_dwh handles connection to 'master'/'postgres' 
        # and runs DDL scripts based on SETUP_DB and SETUP_SCHEMA flags.
        dwh_db_setup.initialize_dwh(dwh_config)
        
        # Now, create the main engine connected directly to the target DWH
        print("\n--- Connecting to Target DWH ---")
        dwh_engine = dwh_sql_connection.get_db_engine(
            db_type=db_type,
            credentials=credentials,
            database_only=False # Connect to the named database
        )
        print("Connection successful.")

        # --- PHASE 2: ETL EXECUTION ---
        
        if dwh_config.SHOULD_LOAD_DATA:
            print("\n====================================================")
            print("PHASE III: ETL PIPELINE EXECUTION")
            print("====================================================")
            
            dwh_etl_pipeline.run_etl_pipeline(
                input_file_path=dwh_config.INPUT_DATAFILE_PATH,
                engine=dwh_engine,
                load_data=dwh_config.SHOULD_LOAD_DATA
            )
        else:
            print("\n--- ETL LOADING SKIPPED (SHOULD_LOAD_DATA=False) ---")


        
        if dwh_config.APP_MODE == 'TESTING':
            print("\n====================================================")
            print("PHASE IV: BENCHMARKING & REPORTING")
            print("====================================================")
            
            dwh_analytics.generate_analytics_report(
                engine=dwh_engine,
                output_file_report=dwh_config.OUTPUT_REPORT_FILE,
                output_file_csv = dwh_config.OUTPUT_CSV_FILE
            )
            
        successful_run = True
            

    except Exception as e:
        print(f"\n!!! AN UNEXPECTED FATAL ERROR OCCURRED: {e}", file=sys.stderr)
        # Optional: traceback.print_exc() if you want deep debugging
        sys.exit(1)

    finally:
        if dwh_engine:
            dwh_engine.dispose()
            
        end_time = time.time()
        duration = end_time - start_time
        
        if successful_run:
            
            print("\n====================================================")
            print(f"PIPELINE COMPLETED SUCCESSFULLY in {duration:.2f} seconds.")
            if dwh_config.APP_MODE == 'TESTING':
                print('!! NOTE !! PIPELINE EXECUTED FOR TESTING DATA !!')
                print('SQL database ready to be connected to Power BI ***in Import mode***.')
                print(f"Check '{dwh_config.EXPORT_DIR.name}/{dwh_config.OUTPUT_REPORT_FILE.name}' for executive summary.")
                if dwh_config.EXPORT_CSV:
                    print(f"Analysis main metrics exported to: '{dwh_config.EXPORT_DIR.name}/{dwh_config.OUTPUT_CSV_FILE.name}'")
            elif dwh_config.APP_MODE == 'PRODUCTION':
                print('!! NOTE !! PIPELINE EXECUTED FOR PRODUCTION DATA !!')
                print('SQL database ready to be connected to Power BI ***in DirectQuery mode***.')

            print("====================================================")
        else:
            print(f"\nPIPELINE EXECUTION HALTED due to error.")





if __name__ == '__main__':
    execute_pipeline()

##END##