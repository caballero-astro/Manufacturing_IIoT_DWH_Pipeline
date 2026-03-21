-- c7) dwh_sql_schema-tables.sql
-- Create Production_Floor_DWH Tables


-- USE Production_Floor_DWH; -- USE is controled by Python 
-- GO

-- 1. CLEANUP (Individual batches for maximum reliability)
IF OBJECT_ID('dbo.Fact_ProcessEvents', 'U') IS NOT NULL DROP TABLE dbo.Fact_ProcessEvents; 
GO
IF OBJECT_ID('dbo.Dim_ProductionLine', 'U') IS NOT NULL DROP TABLE dbo.Dim_ProductionLine; 
GO
IF OBJECT_ID('dbo.Dim_StopReason', 'U') IS NOT NULL DROP TABLE dbo.Dim_StopReason; 
GO
IF OBJECT_ID('dbo.Dim_Status', 'U') IS NOT NULL DROP TABLE dbo.Dim_Status; 
GO
IF OBJECT_ID('dbo.Staging_Reject_Events', 'U') IS NOT NULL DROP TABLE dbo.Staging_Reject_Events; 
GO

-- 2. DIMENSIONS
CREATE TABLE Dim_Status(
    status_id TINYINT PRIMARY KEY, 
    status_name VARCHAR(10) NOT NULL UNIQUE
);
GO
INSERT INTO Dim_Status (status_id, status_name) VALUES (1, 'START'), (2, 'ON'), (3, 'STOP');
GO

CREATE TABLE Dim_StopReason(
    reason_id TINYINT PRIMARY KEY,
    reason_code VARCHAR(10) NOT NULL UNIQUE
);
GO
-- Note: 0 is 'NONE' (for START/ON), 1-3 are our business reasons
INSERT INTO Dim_StopReason (reason_id, reason_code) VALUES (0, 'NONE'), (1, 'NORM'), (2, 'MAINT'), (3, 'ERR');
GO

CREATE TABLE Dim_ProductionLine(production_line_id VARCHAR(10) PRIMARY KEY);
GO

-- 3. FACT TABLE
CREATE TABLE Fact_ProcessEvents (
    event_key BIGINT IDENTITY(1,1) NOT NULL,
    production_line_id VARCHAR(10) NOT NULL,
    status_id TINYINT NOT NULL,
    reason_id TINYINT DEFAULT 0,
    event_time DATETIME2(0) NOT NULL,
    
    CONSTRAINT PK_Fact_ProcessEvents PRIMARY KEY CLUSTERED 
    (
        production_line_id ASC,
        event_time ASC 
    ),
    
    CONSTRAINT UQ_Fact_ProcessEvents_SK UNIQUE NONCLUSTERED (event_key),
    
    FOREIGN KEY (production_line_id) REFERENCES Dim_ProductionLine(production_line_id),
    FOREIGN KEY (status_id) REFERENCES Dim_Status(status_id),
    FOREIGN KEY (reason_id) REFERENCES Dim_StopReason(reason_id)
);
GO

-- 4. QUARANTINE TABLE (Now including reason_code for audit)
CREATE TABLE Staging_Reject_Events (
    reject_key BIGINT IDENTITY(1,1) PRIMARY KEY,
    production_line_id VARCHAR(10),
    status_name VARCHAR(10),
    reason_code VARCHAR(10), -- Added this to see why it was rejected
    event_time DATETIME2(0),
    error_reason VARCHAR(255) NOT NULL,
    rejection_timestamp DATETIME2(0) DEFAULT GETDATE()
);
GO
