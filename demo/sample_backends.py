"""Demo backends — lets the app run on a laptop with NO AWS, NO SQL Server, NO Pinecone and NO LLM key.

Switched on by DEMO_MODE=1 in .env. Everything here is sample data or a plain-text lookup:
  * a small SQLite file stands in for the SQL Server view  (same columns as FDE_views.vw_active_fleet)
  * the SOP is searched by keyword overlap instead of vector similarity (same two-passage contract)
  * the weather call returns a canned reading instead of calling Open-Meteo
The real tools, graph and UI code are unchanged; only the three back-ends are swapped.
"""
import re
from pathlib import Path
import pandas as pd
from langchain_core.documents import Document
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
DB_FILE = ROOT / "demo" / "sample_fleet.db"
CSV_FILE = ROOT / "demo" / "sample_fleet.csv"


def demo_engine():
    """SQLite with the fleet view as a table plus the audit table, rebuilt from the CSV on every start."""
    if DB_FILE.exists():
        DB_FILE.unlink()
    engine = create_engine(f"sqlite:///{DB_FILE}", connect_args={"check_same_thread": False})
    pd.read_csv(CSV_FILE).to_sql("vw_active_fleet", engine, index=False)
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE agent_audit_log (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                          "logged_at TEXT DEFAULT CURRENT_TIMESTAMP, session_id TEXT, event TEXT, tool TEXT, payload TEXT)"))
    return engine


def rewrite_tsql(statement: str) -> str:
    """Make the agent's T-SQL run on SQLite: drop the schema prefix, turn TOP n into LIMIT n."""
    statement = statement.replace("FDE_views.", "")
    top = re.search(r"\bTOP\s+(\d+)\b", statement, flags=re.I)
    if top:
        statement = statement[:top.start()] + statement[top.end():]
        statement = re.sub(r"\s+", " ", statement).strip() + f" LIMIT {top.group(1)}"
    return statement


def demo_weather(latitude: float, longitude: float) -> str:
    """Canned reading — a warm, calm afternoon on the Los Angeles / Long Beach corridor."""
    return (f"corridor {latitude},{longitude} at 2026-12-22T15:00 (sample): air 31.6 C, "
            f"wind 14.0 km/h, precipitation 0.0 mm, corridor status normal")


class DemoRetriever:
    """Keyword-overlap search over the SOP markdown; returns the two best sections like the vector index does."""

    def __init__(self, policy_dir: Path):
        self.sections = []
        for file in sorted(policy_dir.glob("*.md")):
            body = file.read_text(encoding="utf-8")
            for chunk in re.split(r"(?m)^## ", body)[1:]:
                heading, _, content = chunk.partition("\n")
                self.sections.append(Document(page_content=content.strip(),
                                              metadata={"source_file": file.name, "h2": heading.strip()}))

    @staticmethod
    def _words(s: str) -> set[str]:
        return {w for w in re.findall(r"[a-z]{3,}", s.lower()) if w not in {"the", "and", "for", "what", "does", "should"}}

    def invoke(self, question: str) -> list[Document]:
        q = self._words(question)
        scored = sorted(self.sections, key=lambda d: -len(q & self._words(d.metadata["h2"] + " " + d.page_content)))
        return scored[:2]
