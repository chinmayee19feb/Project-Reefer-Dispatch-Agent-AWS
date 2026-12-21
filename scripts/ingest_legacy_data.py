"""Phase 1 — load the raw fleet CSV into SQL Server as a 'legacy' table."""
import os, urllib.parse
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

CSV = ROOT / "data" / "raw" / "fleet_telemetry.csv"
TABLE = "tbl_sc_fleet_history"           # the 'legacy' table the agent must never read directly

# clean dataset column -> cryptic legacy column, in the order the columns appear in the CSV
LEGACY_COLUMNS = {
    "timestamp":              "TS_UTC",
    "vehicle_gps_latitude":   "V_LAT",
    "vehicle_gps_longitude":  "V_LON",
    "port_congestion_level":  "PRT_CNG_LVL",
    "iot_temperature":        "IOT_TEMP_VAL_C",
    "cargo_condition_status": "CGO_COND_CD",
    "route_risk_level":       "RT_RSK_IDX",
    "delay_probability":      "DELAY_PROB_DEC",
    "risk_classification":    "RISK_CLS_TXT",
}

def admin_engine():
    """Admin login: this script is the ONLY place the sa password is used by code."""
    odbc = (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        f"SERVER={os.environ['SQL_SERVER_HOST']},{os.getenv('SQL_SERVER_PORT', '1433')};"
        "DATABASE=master;"
        f"UID={os.environ['SQL_ADMIN_USER']};PWD={os.environ['SQL_ADMIN_PASSWORD']};"
        "Encrypt=no;TrustServerCertificate=yes;"
    )
    return create_engine("mssql+pyodbc:///?odbc_connect=" + urllib.parse.quote_plus(odbc))

if __name__ == "__main__":
    frame = pd.read_csv(CSV)
    legacy = frame[list(LEGACY_COLUMNS)].rename(columns=LEGACY_COLUMNS)
    legacy["SYS_INGEST_FLAG"] = "Y"
    legacy.to_sql(TABLE, admin_engine(), schema="dbo", if_exists="replace", index=False, chunksize=1000)
    print(f"loaded {len(legacy):,} rows into dbo.{TABLE}")
