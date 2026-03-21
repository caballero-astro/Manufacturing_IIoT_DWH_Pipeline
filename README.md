Industrial Production Floor DWH Pipeline  
########################################

## Information and Instructions ##

This repository contains an Extract, Transform, Load (ETL) and Data Warehouse (DWH) pipeline designed for industrial IoT manufacturing environments, focused on a small start-up level with the prospect to scale up and expand. 

The pipeline ingests production event data from CSV source files, applies sequential state-logic validation, loads the data into a Star Schema (MS SQL Server), and exposes a Gold-layer analytical environment optimized for Power BI.

The solution is written in Python (Pandas, SQLAlchemy) and SQL, orchestrated by a single entry point: main_runner.py. This project features a dual-mode configuration allowing seamless transition between Testing and Production environments.

1. Project Structure

The repository is organized as follows:

dwh_config.py            : Configuration module for environment toggles, database credentials, and business logic maps.
dwh_sql_connection.py    : Utility module for establishing SQLAlchemy engines and managing SQL Server connections.
dwh_db_setup.py          : Script responsible for database creation and ensuring the environment exists before ETL.
dwh_etl_pipeline.py      : The core ETL logic, including sequential state validation and Star Schema loading.
dwh_analytics.py         : Module that manages the execution of SQL views and generates the final text-based reports.
dwh_main_runner.py       : The main orchestrator script that runs the entire pipeline from setup to analytics.
dwh_sql_schema-tables.sql: T-SQL DDL script defining the Fact and Dimension tables (Star Schema).
dwh_analytics_testing.sql: Analytical SQL views specifically optimized for the Testing/Development phase.
dwh_analytics_production.sql: Advanced Gold-layer views optimized for the Production/DirectQuery phase.
README.md                : This instructional guide and project overview.
DATA/                    : Directory containing the raw telemetry source files (CSV).
exports/                 : Directory where the pipeline saves analytical reports, CSV metrics, and logs. Also contains Power BI files.
dwh_requirements.txt     : List of Python dependencies required to run the pipeline.
LICENSE.txt              : Repository code MIT license
technical_report.pdf     : A technical report document of the pipeline

2. Quick-Start Execution (Local Setup)

This pipeline requires a running MS SQL Server instance and the Microsoft ODBC driver.

Step 1: Install External Dependency (The ODBC Driver)

The Python library pyodbc requires the official Microsoft driver to connect to SQL Server.
- Windows: Install the Microsoft ODBC Driver 18 for SQL Server.
- Linux: Follow Microsoft's documentation to install the official mssql-tools and driver 18 for your distribution.
Note: If using Driver 17, you must update the 'driver' key in the DB_CONFIGS dictionary in dwh_config.py.

Step 2: Set Up Python Environment

Clone the repository and activate a virtual environment:

python -m venv venv

On Windows:
.\venv\Scripts\activate

On Linux/macOS:
source venv/bin/activate

Install dependencies:
pip install -r dwh_requirements.txt

Step 3: Configure Analysis Mode (dwh_config.py)

The pipeline behavior is toggled by the APP_MODE variable:

APP_MODE = 'PRODUCTION'  # Set to 'TESTING' or 'PRODUCTION'

- TESTING: Targets the 'Production_Floor_DWH' database and test_mock_data.csv.
- PRODUCTION: Targets the 'Production_Floor_DWH_PROD_PHASE' database and production_mock_data.csv.

Step 4: Configure Database Access (dwh_config.py)

In the DB_CONFIGS['SQL_SERVER'] section:
- Set Server: Defaults to 'localhost'. Update if using a remote server or named instance.
- Trusted Connection: Defaults to True (Windows Authentication). Adjust if using SQL credentials.

Step 5: Configure Global Pipeline Settings (dwh_config.py)

Four flag variables in Section B control the execution flow:

i) SETUP_DB = True
If True, the database defined by DB_NAME will be created if it does not exist.

ii) SETUP_TABLES = True
If True, the Star Schema tables are created. This is a destructive operation (DROP/CREATE) to ensure schema integrity.

iii) SETUP_VIEWS = True
If True, the analytical views are created or updated using CREATE OR ALTER.

iv) SHOULD_LOAD_DATA = True
If True, the ETL process runs. The loader is idempotent; it checks the MAX(event_time) per line and only appends new, non-overlapping data.

Step 6: Run the Pipeline

Execute the orchestrator from the project root:

python main_runner.py



3. Pipeline Output

Successful execution generates the following in the /exports directory:

i) analytics_report.txt: Contains the final analytical results based on the SQL Views.
ii) test_phase_metrics_table.csv: A flattened export of the analytical views for external validation.
iii) quarantined_events.csv: A log of all source rows that failed data quality or sequential logic checks, including specific error reasons.

4. Power BI Integration

This repository includes two pre-configured Power BI reports (.pbix) located in the root directory. To view the analytics, follow the steps below based on your current APP_MODE.

A. Testing Phase (Import Mode)
File: PBI_Testing_Phase_Visuals.pbix
The data in this report is imported. If you have run the pipeline in 'TESTING' mode and wish to see your new local data:
1. Open the file.
2. If the visuals do not update, go to Home > Refresh.
3. If a connection error occurs, go to Home > Transform Data > Data Source Settings, select the 'Production_Floor_DWH' entry, and click 'Change Source' to point it to your local SQL Server instance.

B. Production Phase (DirectQuery Mode)
File: PBI_Production_Phase_Visuals.pbix
This report uses DirectQuery to provide real-time-ready analytics from the Gold Layer views. Because the local server name varies by machine, you must reset the connection:
1. Open the file.
2. Navigate to Home > Transform Data > Data Source Settings.
3. Select the active database connection and click 'Change Source'.
4. Update the 'Server' field to match your local SQL Server instance (e.g., localhost or your PC Name).
5. Click 'OK' and then 'Close & Apply'. The visuals will now pull live data from 'Production_Floor_DWH_PROD_PHASE'.

---

5. Pipeline Output

Upon successful execution, the following files are generated in the /exports directory:

i) analytics_report.txt: A plain-text summary of key KPIs (Uptime, Downtime, Utilization) for a quick audit.
ii) test_phase_metrics_table.csv: A flattened version of the analytical views for external testing.
iii) quarantined_events.csv: A log file containing source rows that failed data quality checks. Each entry includes a specific 'error_reason' (e.g., "STOP event without preceding START").

---

6. Technical Highlights

* Sequential Logic Validation: A custom "State-Cursor" logic in Python identifies and quarantines impossible machine state transitions before they reach the Fact table.
* Medallion Design Pattern: The architecture follows a refined data flow: Raw CSV (Bronze), Validated Fact Tables (Silver), and Aggregated Analytical Views (Gold).
* Environment Portability: SQL scripts are database-agnostic. By removing hardcoded 'USE' commands, the Python orchestrator can deploy the identical logic to any database name or environment.
* Optimized DirectQuery Performance: All complex time-series calculations (LEAD/DATEDIFF) are shifted to the SQL engine via Views, ensuring minimal latency in Power BI.
