-- dwh_analytics_production.sql

-- USE Production_Floor_DWH_PROD_PHASE; -- USE is controled by Python 
-- GO

-- View 1: Basic Event Details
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

-- View 3: Aggregated Metrics
CREATE OR ALTER VIEW View_Line_Performance_Metrics AS
SELECT
    CAST(start_time AS DATE) AS event_date,
    production_line_id,
    shift_name,
    SUM(CASE WHEN status_name IN ('START', 'ON', 'UP') THEN gap_seconds ELSE 0 END) AS uptime_seconds,
    SUM(CASE WHEN status_name = 'STOP' THEN gap_seconds ELSE 0 END) AS total_downtime_seconds,
    SUM(CASE WHEN status_name = 'STOP' AND reason_code = 'NORM' THEN gap_seconds ELSE 0 END) AS norm_downtime_seconds,
    SUM(CASE WHEN status_name = 'STOP' AND reason_code = 'MAINT' THEN gap_seconds ELSE 0 END) AS maint_downtime_seconds,
    SUM(CASE WHEN reason_code = 'ERR' THEN 1 ELSE 0 END) AS error_count
FROM View_Line_Timeline
GROUP BY CAST(start_time AS DATE), production_line_id, shift_name;
GO

-- View 4: The Master Reporting View (Optimized for DirectQuery)
CREATE OR ALTER VIEW View_Floor_Utilization AS
WITH RawMetrics AS (
    SELECT 
        event_date,
        production_line_id,
        shift_name,
        uptime_seconds,
        total_downtime_seconds,
        norm_downtime_seconds,
        maint_downtime_seconds,
        error_count AS total_errors
    FROM View_Line_Performance_Metrics 
)
SELECT 
    m.*,
    -- Time Dimensions for Filters
    YEAR(m.event_date) AS [Year],
    MONTH(m.event_date) AS MonthNum,
    FORMAT(m.event_date, 'MMMM') AS MonthName,
    DATEPART(QUARTER, m.event_date) AS [Quarter],
    DATEPART(WEEK, m.event_date) AS WeekOfYear,
    -- DATEPART(WEEKDAY, m.event_date) AS DayOfWeekNum, -- 1=Sun, 2=Mon...
    ((DATEPART(WEEKDAY, m.event_date) + @@DATEFIRST - 2) % 7) + 1 AS DayOfWeekNum, -- replaced the line above to set Monday as day 1
    FORMAT(m.event_date, 'dddd') AS DayOfWeekName,  -- Monday, Tuesday...

    -- Weekend Flag
    CASE 
        WHEN DATEPART(WEEKDAY, DATEADD(day, @@DATEFIRST - 1, m.event_date)) % 7 IN (0, 6) THEN 'Weekend'
        ELSE 'Weekday'
    END AS DayType,
    

    -- In-Database Shift Sorting
    CASE 
        WHEN m.shift_name = 'Morning' THEN 1
        WHEN m.shift_name = 'Afternoon' THEN 2
        WHEN m.shift_name = 'Night' THEN 3
        ELSE 4 
    END AS shift_sort_order,

    -- Pre-calculated Hours
    ROUND(m.uptime_seconds / 3600.0, 2) AS uptime_hours,
    ROUND(m.total_downtime_seconds / 3600.0, 2) AS downtime_hours,
    ROUND(m.norm_downtime_seconds / 3600.0, 2) AS norm_downtime_hours,
    ROUND(m.maint_downtime_seconds / 3600.0, 2) AS maint_downtime_hours,

    -- Utilization Rate
    CAST(
        CASE 
            WHEN (m.uptime_seconds + m.total_downtime_seconds) > 0 
            THEN (m.uptime_seconds * 100.0) / (m.uptime_seconds + m.total_downtime_seconds)
            ELSE 0 
        END AS DECIMAL(10,2)
    ) AS utilization_rate
FROM RawMetrics m
LEFT JOIN Dim_ProductionLine l ON m.production_line_id = l.production_line_id;
GO