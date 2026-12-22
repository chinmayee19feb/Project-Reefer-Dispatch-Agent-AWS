"""Phase 6 — the Streamlit app: dispatch console (agent user), fleet monitor (read-only KPIs), audit trail (admin user)."""
import os, sys, json, uuid, urllib.parse
from pathlib import Path
import altair as alt
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, ToolMessage
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))                    # `streamlit run src/ui.py` puts src/ on the path, not the repo root
load_dotenv(ROOT / ".env")
from src.orchestrator import dispatch_agent      # importing compiles the graph once per process
from src.agent_tools import ENGINE, DEMO         # agent engine: SELECT on the view, INSERT on the audit table

FLEET_VIEW = "vw_active_fleet" if DEMO else "FDE_views.vw_active_fleet"
AUDIT_TABLE = "agent_audit_log" if DEMO else "FDE_views.agent_audit_log"
AUDIT_SQL = text(f"INSERT INTO {AUDIT_TABLE} (session_id, event, tool, payload) VALUES (:session_id, :event, :tool, :payload)")
ENGINE_NAME = "DEMO (scripted)" if os.getenv("AGENT_LLM", "ollama").lower() == "demo" else os.getenv("AGENT_LLM", "ollama").upper()

def audit(session_id: str, event: str, tool: str | None, payload: str) -> None:
    """One row per agent event. Failures are printed, never raised: logging must not kill the chat."""
    try:
        with ENGINE.begin() as conn:
            conn.execute(AUDIT_SQL, {"session_id": session_id, "event": event, "tool": tool, "payload": payload})
    except Exception as exc:
        print(f"audit write failed: {exc}")

def show_and_log(thread: str, node: str, msg) -> str | None:
    """Render one streamed message inside the status panel, write it to the audit log, return the answer text if this was it."""
    if node == "tools" and isinstance(msg, ToolMessage):
        with st.expander(f"View raw output ({msg.name})"):
            st.code(str(msg.content))
        audit(thread, "tool_result", msg.name, str(msg.content))
    elif getattr(msg, "tool_calls", None):
        for call in msg.tool_calls:
            st.markdown(f"⚡ **Tool selected:** `{call['name']}`")
            with st.expander(f"View generated input ({call['name']})"):
                st.json(call["args"])
            audit(thread, "tool_call", call["name"], json.dumps(call["args"]))
    elif msg.content:
        audit(thread, "answer", None, msg.content)
        return msg.content
    return None

@st.cache_data(ttl=30)
def load_fleet() -> pd.DataFrame:
    with ENGINE.connect() as conn:
        return pd.read_sql(f"SELECT * FROM {FLEET_VIEW}", conn)

def load_audit(limit: int = 200) -> pd.DataFrame:
    with ENGINE.connect() as conn:
        return pd.read_sql(f"SELECT logged_at, session_id, event, tool, payload FROM {AUDIT_TABLE} ORDER BY logged_at DESC", conn).head(limit)

# ---------------- shell ----------------
st.set_page_config(page_title="Reefer Dispatch Agent", page_icon="🧊", layout="wide")
st.session_state.setdefault("thread_id", str(uuid.uuid4()))   # one LangGraph thread per browser session
st.session_state.setdefault("history", [])

with st.sidebar:
    st.markdown("## 🚛 Dispatch Command Center")
    page = st.radio("System mode", ["🧊 Dispatch console", "📊 Fleet monitor", "🛡️ Security & audit log"])
    st.divider()
    st.caption(f"Session token: `{st.session_state.thread_id[:8]}…`")
    st.markdown(f"**Reasoning engine:** `{ENGINE_NAME}`")
    st.markdown(f"**Tools:** `query_telemetry_database` · `get_live_corridor_conditions` · `search_compliance_sop`")
    if DEMO:
        st.warning("Demo mode — sample data, scripted model. Set DEMO_MODE=0 for the real back-ends.")
    st.divider()
    if st.button("🗑️ Purge dispatch session"):
        st.session_state.thread_id, st.session_state.history = str(uuid.uuid4()), []
        st.rerun()

# ---------------- page 1: dispatch console ----------------
if page.endswith("Dispatch console"):
    st.title("🧊 Cold-Chain Incident Control Dashboard")
    st.caption("Reefer Dispatch Agent · text-to-SQL on fleet telemetry · live corridor weather · SOP retrieval · every step audited")
    for turn in st.session_state.history:                      # replay: Streamlit reruns the file on every click
        with st.chat_message(turn["role"]):
            st.markdown(turn["content"])

    if question := st.chat_input("Query fleet telemetry, corridor conditions, or compliance thresholds…"):
        st.session_state.history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            answer = ""
            thread = st.session_state.thread_id
            with st.status("Executing dispatch tools…", expanded=True) as status:
                config = {"configurable": {"thread_id": thread}}
                for step in dispatch_agent.stream({"messages": [HumanMessage(question)]}, config=config, stream_mode="updates"):
                    for node, update in step.items():
                        for msg in update["messages"]:
                            answer = show_and_log(thread, node, msg) or answer
                status.update(label="Incident evaluation complete", state="complete", expanded=False)
            st.markdown(answer or "The agent produced no answer. Check the audit trail.")
            st.session_state.history.append({"role": "assistant", "content": answer})

# ---------------- page 2: fleet monitor (read-only, same view the agent reads) ----------------
elif page.endswith("Fleet monitor"):
    st.title("📊 Fleet Monitor")
    st.caption(f"Live view of `{FLEET_VIEW}` — the same rows the agent can query. Breach limit 4.0 °C (SOP §1), Tier 2 when High Risk and delay probability > 0.65 (SOP §3).")
    fleet = load_fleet()
    breaches = fleet[fleet["temperature_c"] > 4.0]
    tier2 = fleet[(fleet["risk_class"] == "High Risk") & (fleet["delay_probability"] > 0.65)]
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Active shipments", len(fleet))
    k2.metric("Cold-chain breaches", len(breaches), f"{len(breaches)} above 4.0 °C", delta_color="inverse")
    k3.metric("Tier 2 escalations", len(tier2), "High Risk · delay > 0.65", delta_color="inverse")
    k4.metric("Avg delay probability", f"{fleet['delay_probability'].mean():.2f}")
    k5.metric("Port congestion (max)", f"{fleet['port_congestion'].max():.1f}", "limit 7.0", delta_color="inverse")

    left, right = st.columns((3, 2))
    with left:
        st.subheader("Cargo temperature per shipment")
        temp = fleet.assign(label=fleet["event_time"].astype(str).str[-5:] + " · " + fleet["latitude"].round(2).astype(str) + ", " + fleet["longitude"].round(2).astype(str),
                            state=lambda d: d["temperature_c"].map(lambda t: "breach" if t > 4.0 else "in range"))
        bars = alt.Chart(temp).mark_bar().encode(
            x=alt.X("temperature_c:Q", title="°C"), y=alt.Y("label:N", sort="-x", title=None),
            color=alt.Color("state:N", scale=alt.Scale(domain=["in range", "breach"], range=["#38BDF8", "#F87171"]), legend=alt.Legend(title=None)),
            tooltip=["event_time", "temperature_c", "cargo_condition", "risk_class", "delay_probability"])
        limit = alt.Chart(pd.DataFrame({"x": [4.0]})).mark_rule(color="#FBBF24", strokeDash=[6, 4]).encode(x="x:Q")
        st.altair_chart((bars + limit).properties(height=360), use_container_width=True)
    with right:
        st.subheader("Positions (lat / lon)")
        pts = alt.Chart(fleet).mark_circle(size=140).encode(
            x=alt.X("longitude:Q", scale=alt.Scale(zero=False)), y=alt.Y("latitude:Q", scale=alt.Scale(zero=False)),
            color=alt.Color("risk_class:N", scale=alt.Scale(domain=["Low Risk", "Moderate Risk", "High Risk"], range=["#34D399", "#FBBF24", "#F87171"]), legend=alt.Legend(title=None)),
            tooltip=["event_time", "temperature_c", "risk_class", "delay_probability", "route_risk"])
        st.altair_chart(pts.properties(height=360), use_container_width=True)

    st.subheader("Shipments needing action")
    action = fleet[(fleet["temperature_c"] > 4.0) | (fleet["risk_class"] == "High Risk")].sort_values("temperature_c", ascending=False)
    st.dataframe(action, width="stretch", hide_index=True)

    st.subheader("Agent activity")
    try:
        log = load_audit(500)
        a1, a2, a3 = st.columns(3)
        a1.metric("Sessions", log["session_id"].nunique()); a2.metric("Tool calls", int((log["event"] == "tool_call").sum())); a3.metric("Answers", int((log["event"] == "answer").sum()))
        calls = log[log["event"] == "tool_call"].groupby("tool").size().reset_index(name="calls")
        if not calls.empty:
            st.altair_chart(alt.Chart(calls).mark_bar(color="#A78BFA").encode(x=alt.X("calls:Q", axis=alt.Axis(tickMinStep=1)), y=alt.Y("tool:N", title=None)).properties(height=120), use_container_width=True)
    except Exception as exc:
        st.info(f"Audit table not readable from this login: {exc}")

# ---------------- page 3: audit trail ----------------
elif DEMO:  # demo: the audit table lives in the local SQLite file, nothing to authenticate against
    st.title("🛡️ Agent Audit Trail")
    st.caption(f"Inspection of `{AUDIT_TABLE}` — every agent event of this process, as written by the console.")
    st.dataframe(load_audit(), width="stretch", hide_index=True)

else:  # production: the database is the authorization gate; nothing typed here is stored
    st.title("🛡️ Agent Audit Trail")
    st.caption(f"Inspection of `{AUDIT_TABLE}`. The agent login cannot read this table; an admin login is required.")
    st.subheader("Database authorization gate")
    with st.form("admin_login"):
        user = st.text_input("Admin user")               # nothing pre-filled from .env on a public page
        password = st.text_input("Admin password", type="password")
        load = st.form_submit_button("Authenticate & load log")
    if load:
        odbc = ("DRIVER={ODBC Driver 18 for SQL Server};"
                f"SERVER={os.getenv('SQL_SERVER_HOST', 'localhost')},{os.getenv('SQL_SERVER_PORT', '1433')};"
                f"DATABASE=master;UID={user};PWD={password};Encrypt=no;TrustServerCertificate=yes;")
        try:
            admin = create_engine("mssql+pyodbc:///?odbc_connect=" + urllib.parse.quote_plus(odbc))
            with admin.connect() as conn:
                log = pd.read_sql(f"SELECT * FROM {AUDIT_TABLE} ORDER BY logged_at DESC", conn)
            st.dataframe(log, width="stretch", hide_index=True)
        except Exception as exc:
            st.error(f"Could not load the audit log: {exc}")
