"""Phase 6 — two-page Streamlit app: dispatch chat (agent user) + audit viewer (admin user)."""
import os, sys, json, uuid, urllib.parse
from pathlib import Path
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

AUDIT_TABLE = "agent_audit_log" if DEMO else "FDE_views.agent_audit_log"
AUDIT_SQL = text(f"INSERT INTO {AUDIT_TABLE} (session_id, event, tool, payload) "
                 "VALUES (:session_id, :event, :tool, :payload)")

def audit(session_id: str, event: str, tool: str | None, payload: str) -> None:
    """One row per agent event. Failures are printed, never raised: logging must not kill the chat."""
    try:
        with ENGINE.begin() as conn:
            conn.execute(AUDIT_SQL, {"session_id": session_id, "event": event, "tool": tool, "payload": payload})
    except Exception as exc:
        print(f"audit write failed: {exc}")

def show_and_log(thread: str, node: str, msg) -> str | None:
    """Render one streamed message, write it to the audit log, and return the answer text if this was it."""
    if node == "tools" and isinstance(msg, ToolMessage):
        with st.expander(f"result of {msg.name}"):
            st.code(str(msg.content))
        audit(thread, "tool_result", msg.name, str(msg.content))
    elif getattr(msg, "tool_calls", None):
        for call in msg.tool_calls:
            st.write(f"calling `{call['name']}`")
            st.json(call["args"])
            audit(thread, "tool_call", call["name"], json.dumps(call["args"]))
    elif msg.content:
        audit(thread, "answer", None, msg.content)
        return msg.content
    return None

st.set_page_config(page_title="Reefer Dispatch Agent", page_icon="🧊", layout="wide")
st.session_state.setdefault("thread_id", str(uuid.uuid4()))   # one LangGraph thread per browser session
st.session_state.setdefault("history", [])
page = st.sidebar.radio("Page", ["Dispatch console", "Audit trail"])
if DEMO:
    st.sidebar.warning("Demo mode — sample data, scripted model. Set DEMO_MODE=0 for the real back-ends.")
if st.sidebar.button("New session"):
    st.session_state.thread_id, st.session_state.history = str(uuid.uuid4()), []
    st.rerun()

if page == "Dispatch console":
    st.subheader("🧊 Reefer Dispatch Agent — dispatch console")
    for turn in st.session_state.history:                      # replay: Streamlit reruns the file on every click
        with st.chat_message(turn["role"]):
            st.markdown(turn["content"])

    if question := st.chat_input("Ask about shipments, corridor weather, or SOP rules"):
        st.session_state.history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            answer = ""
            thread = st.session_state.thread_id
            with st.status("Working...", expanded=True) as status:
                config = {"configurable": {"thread_id": thread}}
                for step in dispatch_agent.stream({"messages": [HumanMessage(question)]}, config=config, stream_mode="updates"):
                    for node, update in step.items():
                        for msg in update["messages"]:
                            answer = show_and_log(thread, node, msg) or answer
                status.update(label="Done", state="complete", expanded=False)
            st.markdown(answer or "The agent produced no answer. Check the audit trail.")
            st.session_state.history.append({"role": "assistant", "content": answer})

elif DEMO:  # ---- demo: the audit table lives in the local SQLite file, no admin login to show ----
    st.subheader("🧾 Audit trail — agent_audit_log")
    st.caption("Every agent event of this process, as written by the chat page.")
    with ENGINE.connect() as conn:
        log = pd.read_sql("SELECT logged_at, session_id, event, tool, payload FROM agent_audit_log ORDER BY id DESC", conn)
    st.dataframe(log, width="stretch", hide_index=True)

else:  # ---- Audit trail: the database is the authorization gate; nothing typed here is stored ----
    with st.form("admin_login"):
        user = st.text_input("Admin user")               # nothing pre-filled from .env on a public page
        password = st.text_input("Admin password", type="password")
        load = st.form_submit_button("Load audit log")
    if load:
        odbc = ("DRIVER={ODBC Driver 18 for SQL Server};"
                f"SERVER={os.getenv('SQL_SERVER_HOST', 'localhost')},{os.getenv('SQL_SERVER_PORT', '1433')};"
                f"DATABASE=master;UID={user};PWD={password};Encrypt=no;TrustServerCertificate=yes;")
        try:
            admin = create_engine("mssql+pyodbc:///?odbc_connect=" + urllib.parse.quote_plus(odbc))
            with admin.connect() as conn:
                log = pd.read_sql("SELECT * FROM FDE_views.agent_audit_log ORDER BY logged_at DESC", conn)
            st.dataframe(log, width="stretch", hide_index=True)
        except Exception as exc:
            st.error(f"Could not load the audit log: {exc}")
