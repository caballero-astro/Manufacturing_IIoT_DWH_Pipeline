# c6) dwh_analytics.py
#################################################
## MODULE FOR ANSWERING DHW BUSINESS QUESTIONS ##
##           AND GENERATE REPORT(S)            ##
#################################################

import pandas as pd
from sqlalchemy.engine import Engine
from typing import TextIO, Dict, Any
import dwh_config
from datetime import datetime

# Helper function for better report readability (Markdown table format)
def format_markdown_table(df: pd.DataFrame) -> str:
    """Converts a DataFrame to a clean markdown table string."""
    if df.empty:
        return "No results found."

    # 1. Header and Separator (Using old format for better readability)
    
    # Calculate column widths for consistent spacing
    col_widths = [max(len(col), 10) for col in df.columns]
    
    header_parts = [col.ljust(width) for col, width in zip(df.columns, col_widths)]
    header = "| " + " | ".join(header_parts) + " |"
    
    # Separator uses markdown alignment syntax
    separator_parts = [":-" + "-" * (width - 1) for width in col_widths]
    separator = "|" + "|".join(separator_parts) + "|"

    # 2. Data Rows
    rows = []
    for _, row in df.iterrows():
        row_parts = [str(item).ljust(width) for item, width in zip(row.tolist(), col_widths)]
        row_str = "| " + " | ".join(row_parts) + " |"
        rows.append(row_str)

    return "\n".join([header, separator] + rows)


def write_report_to_file(content: str, output_file: str):
    """Writes the generated report content to a specified file."""
    try:
        with open(output_file, 'w') as f:
            f.write(content)
        print(f"\nPipeline Execution Complete. Report saved to {output_file}")
    except Exception as e:
        print(f"!!! ERROR writing report to file {output_file}: {e}")
        raise


def export_analytics_to_csv(df: pd.DataFrame, filename: str):
    """Exports the dataframe in csv format to the designated exports folder."""
    target_path = dwh_config.EXPORT_DIR / filename
    df.to_csv(target_path, index=False)
    print(f"-> Data export saved: {filename}")

def generate_analytics_report(engine: Engine, output_file_report: str, output_file_csv: str):
    # Executive txt report and csv dataframe export that are activated
    # only for TESTING analysis mode
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    report_content = []
    
    # 1. Load raw metrics from SQL View
    df = pd.read_sql("SELECT * FROM View_Line_Performance_Metrics", con=engine)
    if df.empty:
        write_report_to_file("No data found.", output_file_report)
        return
    
    # We calculate the utilization rate Pythonically here so the CSV and Tables can use it
    total_time = df['uptime_seconds'] + df['total_downtime_seconds']

    df['utilization_rate'] = (df['uptime_seconds'] / total_time * 100).fillna(0)

    # 2. CSV EXPORT (csv file for additional external analysis)
    if dwh_config.EXPORT_CSV:
        pbi_export = df.copy()
        # Calculate "Production-style" columns in Python for the testing mode CSV export file
        pbi_total_period = pbi_export['uptime_seconds'] + pbi_export['total_downtime_seconds']
        
        pbi_export['pct_norm_downtime'] = (pbi_export['norm_downtime_seconds'] / pbi_total_period * 100).fillna(0)
        pbi_export['pct_maint_downtime'] = (pbi_export['maint_downtime_seconds'] / pbi_total_period * 100).fillna(0)
        
        # Use human-readable hours for up/down-times
        pbi_export['uptime_hours'] = (pbi_export['uptime_seconds'] / 3600).round(2)
        pbi_export['total_downtime_hours'] = (pbi_export['total_downtime_seconds'] / 3600).round(2)
        
        # Round the final rates for cleanliness
        rate_cols = ['utilization_rate', 'pct_norm_downtime', 'pct_maint_downtime']
        pbi_export[rate_cols] = pbi_export[rate_cols].round(2)
        
        export_analytics_to_csv(pbi_export, output_file_csv)

    # 3. TEXT REPORT LOGIC (Aggregating the daily rows back into totals)
    # To get the true total period, we sum across all dates/shifts

    # --- 1. PRE-CALCULATE FLOOR TOTALS (FOR TABLE 1 & 3) ---
    floor_total_up = df['uptime_seconds'].sum()
    floor_total_down = df['total_downtime_seconds'].sum()
    floor_total_period = floor_total_up + floor_total_down
    
    floor_util_rate = (floor_total_up / floor_total_period * 100) if floor_total_period > 0 else 0
    floor_err_count = df['error_count'].sum()
    
    # Calculate floor-level downtime breakdown


    floor_pct_norm =  (df['norm_downtime_seconds'].sum() / floor_total_period * 100) if floor_total_down > 0 else 0
    floor_pct_maint = (df['maint_downtime_seconds'].sum() / floor_total_period * 100) if floor_total_down > 0 else 0


    line_stats = df.groupby('production_line_id').agg({
    'uptime_seconds': 'sum',
    'total_downtime_seconds': 'sum',
    'norm_downtime_seconds': 'sum',
    'maint_downtime_seconds': 'sum',
    'error_count': 'sum'
    }).reset_index()

    # Now calculate the percentages
    line_total_period = line_stats['uptime_seconds'] + line_stats['total_downtime_seconds']

    line_stats['line_utilization_rate'] = (line_stats['uptime_seconds'] / line_total_period) * 100
    line_stats['pct_norm_downtime'] = (line_stats['norm_downtime_seconds'] / line_total_period) * 100
    line_stats['pct_maint_downtime'] = (line_stats['maint_downtime_seconds'] / line_total_period) * 100

    # Handle potential division by zero (if a line has 0 total period)
    line_stats.fillna(0, inplace=True)


    # --- REPORT ASSEMBLY ---
    report_content.append("=====================================================")
    report_content.append("=== PRODUCTION PERFORMANCE STRATEGIC REPORT ===")
    report_content.append(f"=== Date: {current_time} ===")
    report_content.append("=====================================================\n")

    # TABLE 1: Production Floor Overview
    report_content.append("--- TABLE 1: PRODUCTION FLOOR SUMMARY ---")
    t1_df = pd.DataFrame([{
        'floor_utilization_rate': f"{floor_util_rate:.2f}%",
        'total_downtime_mins': round(floor_total_down / 60, 1),
        'error_count': int(floor_err_count),
        '% normal downtime': f"{floor_pct_norm:.2f}%",
        '% maintenance downtime': f"{floor_pct_maint:.2f}%"
    }])
    report_content.append(format_markdown_table(t1_df) + "\n")

    # TABLE 2: Top 3 Lines by Downtime (Option A: Own Unavailability)
    report_content.append(f"--- TABLE 2: TOP {dwh_config.TOP_N_DOWNTIME_TARGET} WORST PERFORMING LINES ---")
    line_stats['%_total_time_down'] = (line_stats['total_downtime_seconds'] / (line_stats['uptime_seconds'] + line_stats['total_downtime_seconds']) * 100)
    t2_df = line_stats.nlargest(dwh_config.TOP_N_DOWNTIME_TARGET, 'total_downtime_seconds').copy()
    t2_df['downtime_mins'] = (t2_df['total_downtime_seconds'] / 60).round(1)
    t2_df['% downtime'] = t2_df['%_total_time_down'].map('{:.2f}%'.format)
    report_content.append(format_markdown_table(t2_df[['production_line_id', 'downtime_mins', '% downtime']]) + "\n")

    # TABLE 3: Per Production Line Comparative (The Delta Table)
    report_content.append("--- TABLE 3: LINE PERFORMANCE VS. FLOOR BENCHMARK ---")
    line_stats['diff_utilization_rate'] = line_stats['line_utilization_rate'] - floor_util_rate
    
    t3_display = line_stats.copy()
    t3_display['line_utilization_rate'] = t3_display['line_utilization_rate'].map('{:.2f}%'.format)
    t3_display['diff_utilization_rate'] = t3_display['diff_utilization_rate'].map('{:+.2f}%'.format) # force +/- sign for clear and easy comparison
    t3_display['% normal downtime'] = t3_display['pct_norm_downtime'].map('{:.2f}%'.format)
    t3_display['% maintenance downtime'] = t3_display['pct_maint_downtime'].map('{:.2f}%'.format)
    
    cols_t3 = ['production_line_id', 'line_utilization_rate', 'diff_utilization_rate', 'error_count', '% normal downtime', '% maintenance downtime']
    report_content.append(format_markdown_table(t3_display[cols_t3]) + "\n")

    # TABLE 4: Floor Utilization Per Shift
    report_content.append("--- TABLE 4: FLOOR PERFORMANCE BY SHIFT ---")
    # aggregate data
    shift_group = df.groupby('shift_name').agg({
        'uptime_seconds': 'sum',
        'total_downtime_seconds': 'sum',
        'error_count': 'sum'
    }).reset_index()

    # set the correct order
    shift_order = ['Morning', 'Afternoon', 'Night']
    shift_group['shift_name'] = pd.Categorical(shift_group['shift_name'], categories=shift_order, ordered=True)
    shift_group = shift_group.sort_values('shift_name')



    shift_group['utilization_rate'] = (shift_group['uptime_seconds'] / (shift_group['uptime_seconds'] + shift_group['total_downtime_seconds']) * 100).map('{:.2f}%'.format)
        
    report_content.append(format_markdown_table(shift_group[['shift_name', 'utilization_rate', 'error_count']]))

    write_report_to_file("\n".join(report_content), output_file_report) 