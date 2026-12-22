"""Phase 4 — the three tools the agent may call. The docstring IS the contract the LLM reads."""
import os, urllib.parse
from datetime import datetime, timezone
from pathlib import Path
import requests
from dotenv import load_dotenv
from langchain_core.tools import tool
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
DEMO = os.getenv("DEMO_MODE", "0") == "1"        # laptop demo: SQLite + keyword SOP search + canned weather, no keys

# ---------- shared connections, built once at import ----------
def _agent_engine():
    """Logs in as the READ-ONLY agent user — never the admin."""
    odbc = (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        f"SERVER={os.getenv('SQL_SERVER_HOST', 'localhost')},{os.getenv('SQL_SERVER_PORT', '1433')};"
        "DATABASE=master;"
        f"UID={os.getenv('SQL_AGENT_USER', 'user_FDRO')};PWD={os.environ['SQL_AGENT_PASSWORD']};"
        "Encrypt=no;TrustServerCertificate=yes;"
    )
    return create_engine("mssql+pyodbc:///?odbc_connect=" + urllib.parse.quote_plus(odbc), pool_pre_ping=True)

def _embedder():
    """Same routing rule as the ingest script: query the index you filled, with the model you filled it with."""
    if os.getenv("EMBEDDING_MODEL", "local").lower() == "openai":
        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(model="text-embedding-3-small"), "sop-openai-small-1536"
    from langchain_huggingface import HuggingFaceEmbeddings
    local_model = os.getenv("LOCAL_EMBEDDING_MODEL", "BAAI/bge-m3")
    return HuggingFaceEmbeddings(model_name=local_model, model_kwargs={"device": "cpu"}), "sop-bge-m3-1024"

if DEMO:
    from demo.sample_backends import DemoRetriever, demo_engine, demo_weather, rewrite_tsql
    ENGINE = demo_engine()
    RETRIEVER = DemoRetriever(ROOT / "data" / "policy")
else:
    from langchain_pinecone import PineconeVectorStore
    ENGINE = _agent_engine()
    _embed, _index_name = _embedder()
    RETRIEVER = PineconeVectorStore(index_name=_index_name, embedding=_embed).as_retriever(search_kwargs={"k": 2})

# ---------- telemetry freshness: silence is "unknown", never "safe" ----------
STALE_AFTER_MIN = int(os.getenv("STALE_AFTER_MIN", "30"))

def _data_status(event_time, now: datetime) -> str:
    """'current', or 'UNKNOWN (...)' when the reading is too old or its time cannot be read. Times are UTC."""
    try:
        seen = event_time if isinstance(event_time, datetime) else datetime.fromisoformat(str(event_time))
        age = int((now - seen.replace(tzinfo=None)).total_seconds() // 60)
    except (TypeError, ValueError):
        return "UNKNOWN (no readable time)"
    return f"UNKNOWN ({age} min old)" if age > STALE_AFTER_MIN else "current"

def _now(conn) -> datetime:
    if DEMO:   # the sample file is frozen, so "now" is its newest reading
        return datetime.fromisoformat(conn.execute(text("SELECT MAX(event_time) FROM vw_active_fleet")).scalar())
    return datetime.now(timezone.utc).replace(tzinfo=None)

# ---------- tool 1: text-to-SQL over ONE view ----------
def _single_select(sql: str) -> str | None:
    """Return the cleaned statement, or None unless it is exactly one SELECT (no batches)."""
    statement = sql.strip().rstrip(";").strip()
    if not statement.upper().startswith("SELECT") or ";" in statement:
        return None
    return statement

def _markdown_table(columns: list[str], rows) -> str:
    head = "| " + " | ".join(columns) + " |\n|" + "---|" * len(columns)
    body = "\n".join("| " + " | ".join(str(v) for v in row) + " |" for row in rows)
    return f"{head}\n{body}"

@tool
def query_telemetry_database(sql: str) -> str:
    """Run ONE T-SQL SELECT against the view FDE_views.vw_active_fleet and get back up to 10 rows
    as a markdown table. Columns: event_time, latitude, longitude, temperature_c, cargo_condition,
    risk_class, delay_probability, port_congestion, route_risk. Use TOP n (not LIMIT).
    Always select event_time: each row then gets a data_status of current or UNKNOWN."""
    statement = _single_select(sql)
    if statement is None:
        return "REJECTED: send exactly one SELECT statement, with no semicolons."
    if DEMO:
        statement = rewrite_tsql(statement)
    try:
        with ENGINE.connect() as conn:
            result = conn.execute(text(statement))
            columns, rows = list(result.keys()), result.fetchmany(10)
            now = _now(conn)
        if not rows:
            return "No rows matched."
        if "event_time" not in columns:
            return _markdown_table(columns, rows) + "\nNOTE: freshness not checked. Select event_time before calling anything safe."
        at = columns.index("event_time")
        rows = [(*row, _data_status(row[at], now)) for row in rows]
        return _markdown_table(columns + ["data_status"], rows)
    except Exception as exc:                 # hand the error back as text: the model can fix its own SQL
        return f"SQL ERROR: {exc}"

# ---------- tool 2: live weather for a corridor ----------
@tool
def get_live_corridor_conditions(latitude: float, longitude: float) -> str:
    """Live weather at a GPS point from Open-Meteo (free, no key): air temperature, wind, precipitation,
    plus a corridor-status flag. Use it to judge external conditions around a shipment."""
    if DEMO:
        return demo_weather(latitude, longitude)
    try:
        reply = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={"latitude": latitude, "longitude": longitude,
                    "current": "temperature_2m,wind_speed_10m,precipitation", "wind_speed_unit": "kmh"},
            timeout=6,
        )
        reply.raise_for_status()
        now = reply.json()["current"]
        wind, rain = now["wind_speed_10m"], now["precipitation"]
        status = "DISRUPTED" if wind > 40 or rain > 2 else ("WATCH" if wind > 20 else "normal")
        return (f"corridor {latitude},{longitude} at {now['time']}: air {now['temperature_2m']} C, "
                f"wind {wind} km/h, precipitation {rain} mm, corridor status {status}")
    except Exception as exc:
        return f"WEATHER UNAVAILABLE: {exc}"  # say so — never let the model guess the weather

# ---------- tool 3: retrieval over the SOPs ----------
@tool
def search_compliance_sop(question: str) -> str:
    """Look up the SOP clauses relevant to a question: temperature limits, breach procedures,
    congestion rules, escalation tiers. Returns the two best-matching passages, each with its
    source file and section heading, so you can cite them."""
    try:
        hits = RETRIEVER.invoke(question)
    except Exception as exc:
        return f"SOP SEARCH ERROR: {exc}"
    if not hits:
        return "No SOP passage matched."
    passages = []
    for hit in hits:
        meta = hit.metadata
        section = meta.get("h3") or meta.get("h2") or meta.get("h1") or "untitled section"
        passages.append(f"[{meta.get('source_file', '?')} > {section}]\n{hit.page_content}")
    return "\n\n".join(passages)

if __name__ == "__main__":                   # smoke-test each tool on its own, no LLM involved
    print(query_telemetry_database.invoke(
        "SELECT TOP 3 event_time, temperature_c, risk_class FROM FDE_views.vw_active_fleet ORDER BY temperature_c DESC"))
    print(get_live_corridor_conditions.invoke({"latitude": 33.8, "longitude": -118.1}))
    print(search_compliance_sop.invoke("when is a cold-chain breach declared"))
