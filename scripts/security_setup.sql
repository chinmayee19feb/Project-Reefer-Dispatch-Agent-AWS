-- Phase 3: give the agent a keyhole, not a door.
CREATE SCHEMA FDE_views;
GO

-- 1. The semantic layer: legacy dialect in, plain English out.
CREATE VIEW FDE_views.vw_active_fleet AS
SELECT
    TS_UTC                        AS event_time,
    V_LAT                         AS latitude,
    V_LON                         AS longitude,
    CAST(IOT_TEMP_VAL_C AS FLOAT) AS temperature_c,   -- defensive: legacy systems love numbers stored as text
    CGO_COND_CD                   AS cargo_condition,
    RISK_CLS_TXT                  AS risk_class,
    DELAY_PROB_DEC                AS delay_probability,
    PRT_CNG_LVL                   AS port_congestion,
    RT_RSK_IDX                    AS route_risk
FROM dbo.tbl_sc_fleet_history;
GO

-- 2. The agent's identity.
CREATE LOGIN user_FDRO WITH PASSWORD = '<the SQL_AGENT_PASSWORD from .env>';
CREATE USER  user_FDRO FOR LOGIN user_FDRO;
GO

-- 3. Wall first, keyhole second: deny the whole legacy schema, then grant exactly one view.
DENY  SELECT, INSERT, UPDATE, DELETE, ALTER ON SCHEMA::dbo TO user_FDRO;
DENY  SELECT ON dbo.tbl_sc_fleet_history TO user_FDRO;    -- redundant on purpose: the raw table, by name
GRANT SELECT ON FDE_views.vw_active_fleet TO user_FDRO;
GO

-- 4. Exactly one thing it may write: the audit trail (append-only by permission).
CREATE TABLE FDE_views.agent_audit_log (
    log_id      BIGINT IDENTITY(1,1) PRIMARY KEY,
    logged_at   DATETIME2(0)  NOT NULL DEFAULT SYSUTCDATETIME(),
    session_id  CHAR(36)      NOT NULL,        -- the UI's thread_id, a UUID
    event       VARCHAR(20)   NOT NULL,        -- tool_call | tool_result | answer
    tool        VARCHAR(64)   NULL,
    payload     NVARCHAR(MAX) NULL
);
GRANT INSERT ON FDE_views.agent_audit_log TO user_FDRO;
GO
