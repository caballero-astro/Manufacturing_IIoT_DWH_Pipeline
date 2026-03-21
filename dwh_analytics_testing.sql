-- dwh_analytics_testing.sql

-- USE Production_Floor_DWH; -- USE is controled by Python 
-- GO

-- View 1 & 2 (Internal Logic)
CREATE OR ALTER VIEW View_Line_Event_Details AS
SELECT
    FPE.production_line_id,
    FPE.event_time,
    DS.status_name,
    DR.reason_code,
    CASE 
        WHEN DATEPART(HOUR, FPE.event_time) >= 6 AND DATEPART(HOUR, FPE.event_time) < 14 THEN 'Morning'
        WHEN DATEPART(HOUR, FPE.event_time) >= 14 AND DATEPART(HOUR, FPE.event_time) < 22 THEN 'Afternoon'
        ELSE 'Night'
    END AS shift_name
FROM Fact_ProcessEvents FPE
JOIN Dim_Status DS ON FPE.status_id = DS.status_id
JOIN Dim_StopReason DR ON FPE.reason_id = DR.reason_id;
GO

-- View 2: Timeline with Gap Calculation
CREATE OR ALTER VIEW View_Line_Timeline AS
SELECT
    production_line_id,
    event_time AS start_time,
    status_name,
    reason_code,
    shift_name,
    DATEDIFF(SECOND, event_time, LEAD(event_time) OVER (PARTITION BY production_line_id ORDER BY event_time)) AS gap_seconds
FROM View_Line_Event_Details;
GO

-- View 3: Testing Aggregated Metrics (Outputs Raw Seconds for Python math, plus Hours for easy reading)
CREATE OR ALTER VIEW View_Line_Performance_Metrics AS
SELECT
    CAST(start_time AS DATE) AS event_date,
    production_line_id,
    shift_name,
    -- Raw seconds for Python Summary Report
    SUM(CASE WHEN status_name IN ('START', 'ON') THEN gap_seconds ELSE 0 END) AS uptime_seconds,
    SUM(CASE WHEN status_name = 'STOP' THEN gap_seconds ELSE 0 END) AS total_downtime_seconds,
    SUM(CASE WHEN status_name = 'STOP' AND reason_code = 'NORM' THEN gap_seconds ELSE 0 END) AS norm_downtime_seconds,
    SUM(CASE WHEN status_name = 'STOP' AND reason_code = 'MAINT' THEN gap_seconds ELSE 0 END) AS maint_downtime_seconds,
    SUM(CASE WHEN reason_code = 'ERR' THEN 1 ELSE 0 END) AS error_count
FROM View_Line_Timeline
GROUP BY CAST(start_time AS DATE), production_line_id, shift_name;
GO
