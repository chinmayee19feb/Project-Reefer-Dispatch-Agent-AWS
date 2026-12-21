# Reefer Dispatch Agent

**An agentic AI assistant for refrigerated-fleet dispatchers — LangGraph · SQL Server · Pinecone · Streamlit · AWS**

![Architecture](docs/architecture.png)

A dispatcher types a question in plain English — *"any shipments near Los Angeles running warm, and what does the SOP say I should do?"* — and the agent writes and runs a SQL query against fleet telemetry, pulls live weather for that corridor, retrieves the relevant SOP clauses, and answers with a cited action plan. It is physically unable to touch the raw tables, and it leaves an audit row for every step it takes.

This README is written for one purpose: **to understand every component from the top down, and then exactly how each one is implemented**, so the same pattern can be rebuilt in other projects. Part 1 is the system from 10,000 feet. Part 2 is every component in depth, in the same shape each time: *what / why → code → what happens when you run it → verify → common errors*. Part 3 is the build order with done-criteria. Part 4 is the transferable patterns.

> **Status:** learning build, in progress. The write-up is complete; code lands in this repo phase by phase as I build it. Stack and versions are pinned in [Part 3](#part-3--build-it-yourself-the-roadmap).

---

## Contents

- [Part 1 — The system from the top](#part-1--the-system-from-the-top)
  - [1.1 The dispatcher's problem](#11-the-dispatchers-problem)
  - [1.2 The six building blocks](#12-the-six-building-blocks)
  - [1.3 One question, traced end to end](#13-one-question-traced-end-to-end)
  - [1.4 The security model in plain words](#14-the-security-model-in-plain-words)
  - [1.5 Repo layout](#15-repo-layout)
- [Part 2 — Every component in depth](#part-2--every-component-in-depth)
  - [2.1 Foundations](#21-foundations)
  - [2.2 Legacy data → SQL Server](#22-legacy-data--sql-server)
  - [2.3 SOP documents → Pinecone](#23-sop-documents--pinecone)
  - [2.4 Database least-privilege](#24-database-least-privilege)
  - [2.5 The three agent tools](#25-the-three-agent-tools)
  - [2.6 The LangGraph ReAct orchestrator](#26-the-langgraph-react-orchestrator)
  - [2.7 Streamlit UI and audit trail](#27-streamlit-ui-and-audit-trail)
  - [2.8 AWS deployment and CI/CD](#28-aws-deployment-and-cicd)
- [Part 3 — Build it yourself: the roadmap](#part-3--build-it-yourself-the-roadmap)
- [Part 4 — Patterns to reuse in your own projects](#part-4--patterns-to-reuse-in-your-own-projects)
- [Part 5 — Glossary](#part-5--glossary)
- [Credits and license](#credits-and-license)

---

## Part 1 — The system from the top

### 1.1 The dispatcher's problem

A refrigerated ("reefer") fleet lives or dies by temperature. Fresh perishables must stay between 0 °C and 4 °C; a few hours above that and the cargo is written off. Today, when a driver reports a temperature drift, a dispatcher has to:

1. Query the fleet database or a dashboard to see which shipments are affected and where they are.
2. Check the weather and port congestion on that corridor.
3. Find the right page of the Standard Operating Procedure (SOP) — which changes often — to know whether this is a breach, who to escalate to, and where to divert.
4. Execute the escalation.

Each step is a different system and a different skill (SQL, a weather site, a PDF search). The cost of that friction is measured in spoiled cargo and missed SLAs.

**The assistant collapses steps 1–3 into one conversation.** The dispatcher still makes the decision (human-in-the-loop); the agent does the gathering and the cross-referencing, and cites the SOP clause it used.

### 1.2 The six building blocks

| # | Block | What it is | Why it exists | Where it lives |
|---|---|---|---|---|
| 1 | **Legacy telemetry database** | SQL Server 2022 in Docker, holding ~32k hourly rows of fleet telemetry in a cryptic 2000s-style schema (`V_LAT`, `IOT_TEMP_VAL_C`, …) | Represents the real-world system of record you are never allowed to replace, only to read | EC2 "db node" |
| 2 | **Semantic view + read-only role** | A SQL view with clean column names, and a database user that can read *only* that view and write *only* one audit table | The agent's guardrail is enforced by the database, not by the prompt | same DB |
| 3 | **SOP vector index** | SOP documents chunked and embedded into Pinecone (one index per embedding model) | Lets the agent find the *relevant clause* for any question instead of stuffing the whole SOP into every prompt | Pinecone serverless |
| 4 | **Three tools** | Plain Python functions the LLM is allowed to call: text-to-SQL on the view, live weather lookup, SOP search | Tools are the only way the model touches the world; each one is small, typed and testable on its own | `src/agent_tools.py` |
| 5 | **LangGraph ReAct orchestrator** | A two-node state machine: *reasoner* (the LLM) ⇄ *tools*, with per-conversation memory | Makes the "think → act → observe → think" loop explicit, inspectable and resumable | `src/orchestrator.py` |
| 6 | **Streamlit console + audit trail** | A chat page for dispatchers and an audit page for admins; every tool call and answer is inserted into `FDE_views.agent_audit_log` | The UI is stateless; the DB keeps the evidence | EC2 "app node" |

Around these sit three swappable providers: the **reasoner LLM** (DeepSeek, OpenAI, or a local Ollama model), the **embedder** (local `BAAI/bge-m3` or OpenAI), and the **weather API** (Open-Meteo, free, no key). One `.env` variable flips each.

### 1.3 One question, traced end to end

Dispatcher asks: *"Find active shipments near Los Angeles (around 33.8, −118.1), check the local weather, and tell me whether the cargo temperature violates the SOP for fresh perishables."*

```mermaid
sequenceDiagram
    participant D as Dispatcher
    participant UI as Streamlit UI
    participant R as Reasoner LLM
    participant T as Tools
    participant DB as SQL Server view
    participant W as Open-Meteo
    participant P as Pinecone
    participant A as agent_audit_log

    D->>UI: question
    UI->>R: messages so far + question
    R-->>UI: tool_call query_telemetry_database(SELECT ...)
    UI->>A: INSERT (reasoner, tool name, args)
    T->>DB: SELECT TOP 10 ... WHERE latitude BETWEEN ...
    DB-->>T: 10 rows
    T-->>R: rows as text
    R-->>UI: tool_call get_live_corridor_conditions(33.8, -118.1)
    T->>W: GET /v1/forecast
    W-->>T: temperature, windspeed
    R-->>UI: tool_call search_compliance_sop("fresh perishables temperature")
    T->>P: similarity search, k=2
    P-->>T: two SOP passages
    R-->>UI: final answer: summary, evidence table, action plan with SOP citation
    UI->>A: INSERT (final answer)
    UI-->>D: rendered answer
```

What is happening, in words:

1. The UI sends the conversation so far to the **reasoner** (the LLM with the three tools bound to it).
2. The LLM does not answer yet. It replies with a *tool call*: "run `query_telemetry_database` with this SQL". LangGraph's `tools_condition` sees the tool call and routes to the **tools** node.
3. The tools node runs the function, wraps the result in a `ToolMessage`, and the graph loops back to the reasoner.
4. The LLM reads the rows, decides it also needs weather and the SOP, and asks for those tools in turn (steps 2–3 repeat).
5. When it has enough, it replies with plain text instead of a tool call. `tools_condition` routes to END. That text is the answer.
6. The UI inserted an audit row at every one of those hops, using the agent's own database login.

That loop — *reason, act, observe, repeat* — is what "ReAct" means. LangGraph just makes it a graph you can draw, step through and persist.

### 1.4 The security model in plain words

The LLM writes SQL. Anyone who can type into the chat can try to make it write `DROP TABLE`. The defence is **not** a clever prompt:

- The agent connects to the database as `user_FDRO`, a login that has `SELECT` on exactly one view (`FDE_views.vw_active_fleet`) and `INSERT` on exactly one table (`FDE_views.agent_audit_log`).
- Everything in the `dbo` schema — the raw table included — is explicitly `DENY`-ed for that user. In SQL Server, `DENY` beats any `GRANT`.
- The Python tool also refuses anything that doesn't start with `SELECT`. That is belt-and-braces; the belt is the database role.
- Network-wise, the database EC2 accepts port 1433 **only from the app EC2's security group**. It is not reachable from the internet at all. The app EC2 exposes only 8501 (and 22 from your own IP).
- Secrets live in `.env` on the box and in GitHub Actions secrets — never in code.

Result: a prompt-injection attack can make the model *try* anything; it cannot *do* anything the role can't do. The worst case is a read of the view it was always allowed to read.

### 1.5 Repo layout

```
reefer-dispatch-agent/
├── .github/workflows/deploy.yml       # manual deploy: SSH → git pull → restart service   (2.8)
├── .streamlit/config.toml             # fileWatcherType = "none"                           (2.7)
├── cache/sop_hash.json                # generated: file hashes for incremental SOP ingest  (2.3)
├── data/
│   ├── raw/fleet_telemetry.csv        # the telemetry dataset (not committed)              (2.2)
│   └── policy/*.md | *.pdf | *.csv    # SOP documents to index                             (2.3)
├── docs/architecture.png
├── scripts/
│   ├── ingest_legacy_data.py          # CSV → dbo.tbl_sc_fleet_history                     (2.2)
│   ├── ingest_sop_pinecone.py         # policy docs → Pinecone                              (2.3)
│   └── security_setup.sql             # schema, view, role, GRANT/DENY, audit table        (2.4)
├── src/
│   ├── agent_tools.py                 # the three @tool functions                          (2.5)
│   ├── orchestrator.py                # LangGraph state machine                            (2.6)
│   ├── ui.py                          # Streamlit console + audit page                     (2.7)
│   └── prompts/system_prompt.txt      # the agent's operating instructions                 (2.6)
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---
## Part 2 — Every component in depth

Every section below has the same shape: **what / why** → **code** → **what happens when you run it** → **verify** → **common errors**. Read it once top to bottom; build it with Part 3 open next to it.

### 2.1 Foundations

**What.** The local toolchain and accounts everything else assumes.

**Why.** Three of the libraries (`torch`, `sentence-transformers`, `pyodbc`) are fussy about Python version and system packages. Pinning them now saves hours later.

| Need | Choice | Note |
|---|---|---|
| Python | 3.12.x | The pinned libraries are tested on 3.12; on WSL/Ubuntu 22.04 install it alongside the system 3.10 (`pyenv` or the deadsnakes PPA) and create the venv from it |
| Containers | Docker Desktop (WSL 2 backend) or Docker Engine | SQL Server runs as a container |
| SQL client | VS Code extension **SQL Server (mssql)** by Microsoft | Azure Data Studio works too, but the extension lives where your code is |
| ODBC driver | Microsoft ODBC Driver 18 for SQL Server + `unixodbc-dev` | `pyodbc` will not even install without the dev headers on Linux |
| Vector DB | Pinecone account (free tier) → API key | Serverless index on AWS `us-east-1` |
| LLM | One of: DeepSeek API key (cheapest cloud), OpenAI key, or **Ollama** locally with `qwen2.5:7b` (free, no key) | The code picks by `AGENT_LLM` |
| Embedder | Local `BAAI/bge-m3` (downloads ~2.2 GB once) or OpenAI `text-embedding-3-small` | The code picks by `EMBEDDING_MODEL` |

**`.env` — the single switchboard** (copy `.env.example`):

```ini
# SQL Server (local Docker now, the db EC2's private IP later)
SQL_SERVER_HOST=localhost
SQL_SERVER_PORT=1433
SQL_ADMIN_USER=sa
SQL_ADMIN_PASSWORD=<strong password, 8+ chars, upper+lower+digit+symbol>
SQL_AGENT_USER=user_FDRO
SQL_AGENT_PASSWORD=<another strong password>

# Pinecone
PINECONE_API_KEY=pcsk_...

# Routing switches
EMBEDDING_MODEL=local            # local | openai
LOCAL_EMBEDDING_MODEL=BAAI/bge-m3
AGENT_LLM=ollama                 # ollama | deepseek | openai

# LLM keys — only the one matching AGENT_LLM is read
DEEPSEEK_API_KEY=sk-...
DEEPSEEK_MODEL=deepseek-flash    # current API id; the older alias deepseek-v4-flash still routes here
OPENAI_API_KEY=sk-...
OLLAMA_MODEL=qwen2.5:7b
```

**Verify.**

```bash
python --version            # Python 3.12.x
docker --version
odbcinst -q -d              # [ODBC Driver 18 for SQL Server]
```

**Common errors.**

| Symptom | Cause | Fix |
|---|---|---|
| `pip install pyodbc` fails with `sql.h: No such file` | missing `unixodbc-dev` | `sudo apt install unixodbc-dev` then reinstall |
| `.env` shows up in `git status` | `.gitignore` written after the first commit | `git rm --cached .env` and commit |
| Opaque `AuthenticationError` from the LLM client | a duplicated or misspelled key name in `.env` | `grep -n API_KEY .env` — one line per key |

---

### 2.2 Legacy data → SQL Server

**What.** Run SQL Server 2022 in Docker, then load a public supply-chain telemetry CSV (~32k hourly rows, 26 columns) into a table that *looks* like a 20-year-old enterprise schema: nine cryptic columns plus a system flag.

**Why.** The whole point of the project is "chat with the data you already have", so the data has to look like the data companies actually have: terse names, no documentation, a schema you may read but never change. The clean names come later, in a view (2.4).

**Start the database (once).**

```bash
docker run -d --name legacy_mssql \
  -e ACCEPT_EULA=Y -e "MSSQL_SA_PASSWORD=$SQL_ADMIN_PASSWORD" \
  -p 1433:1433 -v mssql_data:/var/opt/mssql \
  mcr.microsoft.com/mssql/server:2022-latest
```

`-v mssql_data:/var/opt/mssql` is what makes the data survive `docker rm`. Without it, every restart is a fresh, empty server.

**Code — `scripts/ingest_legacy_data.py`.**

```python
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

# clean dataset column -> cryptic legacy column (what real 2000s-era schemas look like)
LEGACY_COLUMNS = {
    "timestamp":              "TS_UTC",
    "vehicle_gps_latitude":   "V_LAT",
    "vehicle_gps_longitude":  "V_LON",
    "iot_temperature":        "IOT_TEMP_VAL_C",
    "cargo_condition_status": "CGO_COND_CD",
    "risk_classification":    "RISK_CLS_TXT",
    "delay_probability":      "DELAY_PROB_DEC",
    "port_congestion_level":  "PRT_CNG_LVL",
    "route_risk_level":       "RT_RSK_IDX",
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
```

The legacy column names are deliberately kept as-is because the SOP text refers to them (`IOT_TEMP_VAL_C`, `PRT_CNG_LVL`, …) — the agent will quote the SOP, and the SOP speaks the legacy dialect.

**What happens when you run it.**

1. `load_dotenv` reads `.env`; the `os.environ[...]` lookups fail loudly if a variable is missing (better than a silent `None`).
2. pandas loads the CSV into memory (~32k rows is nothing).
3. The nine mapped columns are selected and renamed; everything else in the CSV is dropped.
4. SQLAlchemy opens an ODBC connection as `sa`; `to_sql(if_exists="replace")` drops and recreates `dbo.tbl_sc_fleet_history`, inserting 1,000 rows per round-trip.

**Verify** (VS Code → mssql extension → connect as `sa`, *Trust server certificate* ON, *Encrypt* Optional):

```sql
SELECT COUNT(*) AS rows_loaded FROM dbo.tbl_sc_fleet_history;   -- ~32,000
SELECT TOP 3 * FROM dbo.tbl_sc_fleet_history;                   -- TS_UTC, V_LAT, V_LON, IOT_TEMP_VAL_C, ...
```

**Common errors.**

| Symptom | Cause | Fix |
|---|---|---|
| Container exits immediately | SA password too weak | 8+ chars with upper, lower, digit and symbol |
| `Login failed for user 'sa'` | password in `.env` ≠ password the container was created with | `docker rm -f legacy_mssql` and recreate (the volume keeps the old password: remove it too if you changed it) |
| VS Code: `certificate chain was issued by an authority that is not trusted` | Encrypt=Mandatory against the container's self-signed cert | set *Trust server certificate* ON and *Encrypt* Optional |
| `Data source name not found` | ODBC driver name mismatch | `odbcinst -q -d` and use the exact name in the connection string |

---

### 2.3 SOP documents → Pinecone

**What.** Chunk every document in `data/policy/` (Markdown, text, PDF, CSV or Excel), embed each chunk, and upsert it into a Pinecone index — *incrementally*, so re-running the script only touches files that changed.

**Why.** The agent must cite the exact SOP clause. Vector search finds the two most relevant passages for any question in milliseconds, whatever the wording. Incremental ingest matters because SOPs change often and re-embedding everything each time is slow and costs money.

Two design rules that save you from the classic failure modes:

- **One index per embedding model.** `bge-m3` produces 1,024-dimensional vectors; OpenAI's `text-embedding-3-small` produces 1,536. A vector can only be compared with vectors of the same length. Keeping `fde-sop-index-local` and `fde-sop-index-openai` separate means switching embedders never corrupts an index.
- **IDs carry the filename.** Pinecone serverless deletes by ID (or ID prefix), not by metadata filter. Naming every chunk `<file>-<n>` means "remove this file's old chunks" is one prefix listing.

**Code — `scripts/ingest_sop_pinecone.py`.**

```python
"""Phase 2 — chunk every SOP in data/policy and upsert it into Pinecone, incrementally."""
import os, json, hashlib
from pathlib import Path
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec
from langchain_core.documents import Document
from langchain_pinecone import PineconeVectorStore
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
POLICY_DIR = ROOT / "data" / "policy"
HASH_FILE = ROOT / "cache" / "sop_hash.json"

# ---- 1. one embedder, one index per embedder: dimensions never mix ----
if os.getenv("EMBEDDING_MODEL", "local").lower() == "openai":
    from langchain_openai import OpenAIEmbeddings
    embedder, index_name, dim = OpenAIEmbeddings(model="text-embedding-3-small"), "fde-sop-index-openai", 1536
else:
    from langchain_huggingface import HuggingFaceEmbeddings
    local_model = os.getenv("LOCAL_EMBEDDING_MODEL", "BAAI/bge-m3")
    embedder, index_name, dim = HuggingFaceEmbeddings(model_name=local_model, model_kwargs={"device": "cpu"}), "fde-sop-index-local", 1024

pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])
if index_name in pc.list_indexes().names() and pc.describe_index(index_name).dimension != dim:
    pc.delete_index(index_name)              # self-heal: an index with the wrong width is useless
if index_name not in pc.list_indexes().names():
    pc.create_index(name=index_name, dimension=dim, metric="cosine",
                    spec=ServerlessSpec(cloud="aws", region="us-east-1"))
index = pc.Index(index_name)
store = PineconeVectorStore(index_name=index_name, embedding=embedder)

# ---- 2. one parser, any format ----
splitter = RecursiveCharacterTextSplitter(chunk_size=600, chunk_overlap=60)

def chunk_file(path: Path) -> list[Document]:
    ext = path.suffix.lower()
    if ext == ".md":                          # split on headings first so a chunk never straddles two sections
        sections = MarkdownHeaderTextSplitter([("#", "h1"), ("##", "h2"), ("###", "h3")]).split_text(path.read_text(encoding="utf-8"))
        docs = splitter.split_documents(sections)
    elif ext == ".txt":
        docs = splitter.split_documents([Document(page_content=path.read_text(encoding="utf-8"))])
    elif ext == ".pdf":
        import pypdf
        pages = [Document(page_content=p.extract_text() or "", metadata={"page": n + 1})
                 for n, p in enumerate(pypdf.PdfReader(str(path)).pages)]
        docs = splitter.split_documents(pages)
    elif ext in (".csv", ".xlsx"):            # one row = one chunk: "col: value | col: value"
        import pandas as pd
        table = pd.read_csv(path) if ext == ".csv" else pd.read_excel(path)
        docs = [Document(page_content=" | ".join(f"{c}: {v}" for c, v in row.items() if pd.notna(v)),
                         metadata={"row": int(n)}) for n, row in table.iterrows()]
    else:
        return []
    return [d for d in docs if d.page_content.strip()]

def purge(file_name: str) -> None:
    """Delete every vector whose ID starts with '<file>-' (serverless-safe)."""
    for page in index.list(prefix=f"{file_name}-"):
        index.delete(ids=list(page))

# ---- 3. incremental upsert keyed on a content hash ----
seen = json.loads(HASH_FILE.read_text()) if HASH_FILE.exists() else {}
current = {}
files = {p.name: p for pat in ("*.md", "*.txt", "*.pdf", "*.csv", "*.xlsx") for p in POLICY_DIR.glob(pat)}

for gone in set(seen) - set(files):          # deleted on disk -> deleted in the index
    purge(gone); print(f"purged     {gone}")

for name, path in files.items():
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    current[name] = digest
    if seen.get(name) == digest:
        print(f"unchanged  {name}"); continue
    purge(name)                              # replace, never duplicate
    chunks = chunk_file(path)
    for n, chunk in enumerate(chunks):
        chunk.metadata.update(source_file=name, file_format=path.suffix[1:].upper(), chunk=n)
    ids = [f"{name}-{n}" for n in range(len(chunks))]
    for start in range(0, len(chunks), 100): # batches keep each request small
        store.add_documents(chunks[start:start + 100], ids=ids[start:start + 100])
    print(f"upserted   {name}: {len(chunks)} chunks")

HASH_FILE.parent.mkdir(exist_ok=True)
HASH_FILE.write_text(json.dumps(current, indent=2))
```

**What happens when you run it.**

1. The embedder is chosen from `EMBEDDING_MODEL`. First local run downloads `bge-m3` (~2.2 GB) into the Hugging Face cache; later runs load from disk.
2. Pinecone is asked whether the index exists and has the right dimension; it is created (or recreated) if not.
3. Every policy file is hashed. The hash is compared with `cache/sop_hash.json` from the previous run.
4. For a new or changed file: old chunks with that filename prefix are deleted, the file is parsed into ~600-character chunks with 60 characters of overlap (so a sentence cut at a boundary still appears whole in one of the two chunks), each chunk gets `source_file` metadata, and chunks are embedded and upserted 100 at a time.
5. The hash file is rewritten. Run it again immediately: every file prints `unchanged`.

**Verify.**

```bash
python scripts/ingest_sop_pinecone.py      # upserted   cold_chain_incident_SOP.md: N chunks
python scripts/ingest_sop_pinecone.py      # unchanged  cold_chain_incident_SOP.md
```

Then in the Pinecone console: index `fde-sop-index-local`, dimension 1024, vector count = N.

**Common errors.**

| Symptom | Cause | Fix |
|---|---|---|
| `Vector dimension 1024 does not match the dimension of the index 1536` | index created with the other embedder | the script now self-heals; or delete the index in the console |
| Download stalls / `HF_HUB` symlink warning on Windows | Hugging Face cache on NTFS | set `HF_HUB_DISABLE_SYMLINKS_WARNING=1`; wait for the first download |
| Re-running re-embeds everything | `cache/sop_hash.json` ignored or deleted | keep `cache/` out of `.gitignore`-driven clean-ups on the server; it is per-machine state |
| Chunks from a deleted file still come back in search | purge ran before the index was created, or IDs lack the prefix | check IDs look like `file.md-12` in the console |

---

### 2.4 Database least-privilege

**What.** A schema `FDE_views`, a view with clean snake_case column names, a login `user_FDRO` that can `SELECT` that view and nothing else, and an audit table that same login can `INSERT` into.

**Why.** This is the component that makes the project safe to demo in front of a security team. The LLM generates SQL; the database decides what that SQL is allowed to do. snake_case column names are a small extra: the model never needs square brackets, so it writes fewer broken queries.

**Code — `scripts/security_setup.sql`** (run as `sa`; `GO` is a batch separator understood by the mssql extension and `sqlcmd`, not by every client).

```sql
-- Phase 3: give the agent a keyhole, not a door.
CREATE SCHEMA FDE_views;
GO

-- 1. The semantic layer: legacy dialect in, plain English out.
CREATE VIEW FDE_views.vw_active_fleet AS
SELECT
    TS_UTC                        AS event_time,
    V_LAT                         AS latitude,
    V_LON                         AS longitude,
    CAST(IOT_TEMP_VAL_C AS FLOAT) AS temperature_c,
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

-- 3. Exactly one thing it may read, and an explicit wall around everything else.
GRANT SELECT ON FDE_views.vw_active_fleet TO user_FDRO;
DENY  SELECT ON dbo.tbl_sc_fleet_history  TO user_FDRO;
DENY  INSERT, UPDATE, DELETE, ALTER ON SCHEMA::dbo TO user_FDRO;
GO

-- 4. Exactly one thing it may write: the audit trail (append-only by permission).
CREATE TABLE FDE_views.agent_audit_log (
    log_id        INT IDENTITY(1,1) PRIMARY KEY,
    logged_at     DATETIME2     DEFAULT SYSUTCDATETIME(),
    session_id    VARCHAR(50),
    node_executed VARCHAR(50),
    tool_name     VARCHAR(100),
    content       NVARCHAR(MAX)
);
GRANT INSERT ON FDE_views.agent_audit_log TO user_FDRO;
GO
```

**What happens when you run it.**

1. A new schema is a namespace: everything the agent is allowed to see lives under `FDE_views`, everything legacy stays under `dbo`.
2. The view is a saved query. It stores no data; every `SELECT` on it reads the raw table at that moment, through the aliases.
3. A *login* is server-level (can connect), a *user* is database-level (can do things). Both are needed.
4. `DENY ... ON SCHEMA::dbo` applies to every object in `dbo`, including tables created later. `DENY` always wins over `GRANT` in SQL Server, which is why the raw table is denied explicitly even though it was never granted.
5. The audit table has no `UPDATE`/`DELETE` grant for the agent: it can add evidence, never alter it.

**Verify** — add a second VS Code connection as `user_FDRO` and run:

```sql
SELECT TOP 5 * FROM FDE_views.vw_active_fleet;     -- works: event_time, latitude, ...
SELECT TOP 5 * FROM dbo.tbl_sc_fleet_history;      -- fails: "The SELECT permission was denied"
INSERT INTO FDE_views.agent_audit_log (session_id, node_executed, tool_name, content)
VALUES ('test', 'manual', 'none', 'hello');        -- works
DELETE FROM FDE_views.agent_audit_log;             -- fails
```

**Common errors.**

| Symptom | Cause | Fix |
|---|---|---|
| `Incorrect syntax near 'GO'` | client that doesn't understand `GO` | run each batch separately, or use the mssql extension / `sqlcmd` |
| `CREATE VIEW must be the only statement in the batch` | missing `GO` before/after the view | keep the `GO` lines exactly as above |
| `Login failed for user 'user_FDRO'` from Python but not VS Code | password in `.env` differs from the one in the script | they must match; change both |
| Agent can still read `dbo` | you granted `db_datareader` while experimenting | `ALTER ROLE db_datareader DROP MEMBER user_FDRO` |

---
### 2.5 The three agent tools

**What.** Three Python functions decorated with `@tool`. The LLM never calls the database, the weather API or Pinecone directly; it asks for one of these by name, with arguments, and gets text back.

**Why.** A tool is the unit of trust. Each one is tiny, typed, independently testable, and does exactly one thing with exactly the credentials it needs. **The docstring is the interface** — it is what the model reads when deciding which tool to call and how. Write docstrings for the model, not for humans: name the columns, state the limits, say what "good" input looks like.

**Code — `src/agent_tools.py`.**

```python
"""Phase 4 — the three tools the agent may call. The docstring IS the contract the LLM reads."""
import os, urllib.parse
from pathlib import Path
import requests
from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_pinecone import PineconeVectorStore
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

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
        return OpenAIEmbeddings(model="text-embedding-3-small"), "fde-sop-index-openai"
    from langchain_huggingface import HuggingFaceEmbeddings
    local_model = os.getenv("LOCAL_EMBEDDING_MODEL", "BAAI/bge-m3")
    return HuggingFaceEmbeddings(model_name=local_model, model_kwargs={"device": "cpu"}), "fde-sop-index-local"

ENGINE = _agent_engine()
_embed, _index_name = _embedder()
RETRIEVER = PineconeVectorStore(index_name=_index_name, embedding=_embed).as_retriever(search_kwargs={"k": 2})

# ---------- tool 1: text-to-SQL over ONE view ----------
@tool
def query_telemetry_database(sql: str) -> str:
    """Run a T-SQL SELECT against the view FDE_views.vw_active_fleet and return up to 10 rows.
    Columns: event_time, latitude, longitude, temperature_c, cargo_condition, risk_class,
    delay_probability, port_congestion, route_risk.
    Use TOP n (not LIMIT). Only SELECT statements are allowed."""
    if not sql.lstrip().upper().startswith("SELECT"):
        return "REJECTED: only SELECT statements are allowed."
    try:
        with ENGINE.connect() as conn:
            result = conn.execute(text(sql))
            rows = result.fetchmany(10)
            if not rows:
                return "No rows matched."
            header = " | ".join(result.keys())
            body = "\n".join(" | ".join(str(v) for v in row) for row in rows)
            return f"{header}\n{body}"
    except Exception as exc:                 # hand the error back as text: the model can fix its own SQL
        return f"SQL ERROR: {exc}"

# ---------- tool 2: live weather for a corridor ----------
@tool
def get_live_corridor_conditions(latitude: float, longitude: float) -> str:
    """Current weather at a GPS point from Open-Meteo (free, no key): temperature, wind speed,
    and a derived corridor-disruption flag. Use it to check external conditions around a shipment."""
    try:
        reply = requests.get("https://api.open-meteo.com/v1/forecast",
                             params={"latitude": latitude, "longitude": longitude, "current_weather": "true"},
                             timeout=6)
        reply.raise_for_status()
        now = reply.json().get("current_weather", {})
        wind = float(now.get("windspeed", 0))
        disruption = "HIGH (wind over 10 km/h)" if wind > 10 else "normal"
        return (f"corridor at {latitude},{longitude}: air temperature {now.get('temperature', 'n/a')} C, "
                f"wind {wind} km/h, disruption {disruption}")
    except Exception as exc:
        return f"WEATHER UNAVAILABLE: {exc}"  # say so — never let the model guess the weather

# ---------- tool 3: retrieval over the SOPs ----------
@tool
def search_compliance_sop(question: str) -> str:
    """Find the SOP clauses relevant to a question: temperature limits, breach procedures,
    congestion rules, escalation tiers. Returns the two best-matching passages with their source file."""
    try:
        docs = RETRIEVER.invoke(question)
        if not docs:
            return "No SOP passage matched."
        return "\n\n".join(f"[{d.metadata.get('source_file', '?')}] {d.page_content}" for d in docs)
    except Exception as exc:
        return f"SOP SEARCH ERROR: {exc}"

if __name__ == "__main__":                   # smoke-test each tool on its own, no LLM involved
    print(query_telemetry_database.invoke("SELECT TOP 3 latitude, longitude, temperature_c FROM FDE_views.vw_active_fleet"))
    print(get_live_corridor_conditions.invoke({"latitude": 33.8, "longitude": -118.1}))
    print(search_compliance_sop.invoke("temperature limit for fresh perishables"))
```

Three things worth noticing:

- **Errors are returned, not raised.** If the model writes bad SQL, it gets `SQL ERROR: Invalid column name 'temp'` back as a tool result, reads it, and tries again with `temperature_c`. That is the self-correction loop, and it costs nothing to implement.
- **`fetchmany(10)` caps what reaches the prompt.** A `SELECT *` over 32k rows would blow the context window and the bill.
- **Connections are module-level.** Python imports a module once per process, so the engine and the 2.2 GB embedding model are built once, not per question.

**What happens when you run it** (`python -m src.agent_tools`).

1. `.env` is loaded; the read-only engine and the retriever are built at import.
2. The first local run loads `bge-m3` into RAM (20–40 s on CPU); later runs are instant.
3. Each tool is invoked directly with sample input and prints its text result.

**Verify.**

```
latitude | longitude | temperature_c
40.37... | -77.01... | 0.57...
...
corridor at 33.8,-118.1: air temperature 17.4 C, wind 8.2 km/h, disruption normal
[cold_chain_incident_SOP.md] ### 1. Temperature Control ... must remain between 0.0°C and 4.0°C ...
```

**Common errors.**

| Symptom | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'src'` | ran `python src/agent_tools.py` from inside `src/` | run from the repo root as `python -m src.agent_tools` |
| `SQL ERROR: ... permission was denied on the object 'tbl_sc_fleet_history'` | the model (or you) queried the raw table | correct behaviour — the view is the only door |
| `SOP SEARCH ERROR: ... dimension` | `EMBEDDING_MODEL` differs from the value used at ingest | set it to the same value, or ingest again |
| `WEATHER UNAVAILABLE: ... timed out` | no outbound internet on the box / proxy | check `curl https://api.open-meteo.com` from the same machine |

---

### 2.6 The LangGraph ReAct orchestrator

**What.** A graph with two nodes. `reasoner` calls the LLM (with the tools bound to it). `tools` executes whatever the LLM asked for. A conditional edge decides, after every reasoner turn, whether to go to `tools` or stop. A checkpointer keeps the conversation per `thread_id`.

**Why.** You *could* write this as a `while` loop. The graph buys you three things: the loop is explicit and drawable, every step is streamed as an event (which the UI and the audit log consume), and state is persisted per conversation so a dispatcher can ask a follow-up ("and the one near Long Beach?") without repeating context.

**Code — `src/prompts/system_prompt.txt`.** The agent's operating instructions. Kept in a text file so it can change without a code deploy.

```text
You are the dispatch assistant for a refrigerated-fleet control tower.
Your job: answer a dispatcher's question using the tools, then give a short, cited action plan.

How to work:
1. If the question is about shipments, start with query_telemetry_database (one SELECT, TOP 10, snake_case columns).
2. If a location matters, call get_live_corridor_conditions for that latitude/longitude.
3. If the question involves a rule, limit, breach or escalation, call search_compliance_sop and quote the clause.
4. If a tool fails or returns nothing, say so. Never invent telemetry, weather or rules.
5. A general question that needs no data (e.g. "what is a Tier 2 escalation?") may be answered from the SOP tool alone.

Answer format (markdown):
### Summary — two sentences: what is happening and the immediate risk.
### Evidence — a small table: location, temperature, risk class, weather or congestion.
### Action plan — numbered steps taken from the SOP, each ending with its source file in brackets.
Keep it under 200 words. No raw JSON, no SQL in the answer.
```

**Code — `src/orchestrator.py`.**

```python
"""Phase 5 — the ReAct loop as a LangGraph state machine: reason -> (tool) -> reason -> answer."""
import os
from pathlib import Path
from typing import Annotated, TypedDict
from dotenv import load_dotenv
from langchain_core.messages import BaseMessage, SystemMessage
from langgraph.graph import StateGraph, START
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import MemorySaver

from src.agent_tools import query_telemetry_database, get_live_corridor_conditions, search_compliance_sop

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
SYSTEM_PROMPT = (ROOT / "src" / "prompts" / "system_prompt.txt").read_text(encoding="utf-8")
TOOLS = [query_telemetry_database, get_live_corridor_conditions, search_compliance_sop]

# ---------- 1. state: the conversation, appended to, never overwritten ----------
class DispatchState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

# ---------- 2. the reasoner LLM, chosen by one env var ----------
def build_llm():
    choice = os.getenv("AGENT_LLM", "ollama").lower()
    if choice == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model="gpt-4o", temperature=0)
    if choice == "deepseek":
        from langchain_openai import ChatOpenAI          # DeepSeek speaks the OpenAI protocol
        return ChatOpenAI(model=os.getenv("DEEPSEEK_MODEL", "deepseek-flash"), temperature=0, max_tokens=2048,
                          api_key=os.environ["DEEPSEEK_API_KEY"], base_url="https://api.deepseek.com")
    from langchain_ollama import ChatOllama               # free and local; no key
    return ChatOllama(model=os.getenv("OLLAMA_MODEL", "qwen2.5:7b"), temperature=0)

llm_with_tools = build_llm().bind_tools(TOOLS)

# ---------- 3. nodes and edges ----------
def reasoner(state: DispatchState) -> dict:
    """One LLM turn. The reply either carries tool_calls (-> tools) or a final answer (-> END)."""
    reply = llm_with_tools.invoke([SystemMessage(content=SYSTEM_PROMPT)] + state["messages"])
    return {"messages": [reply]}

graph = StateGraph(DispatchState)
graph.add_node("reasoner", reasoner)
graph.add_node("tools", ToolNode(TOOLS))
graph.add_edge(START, "reasoner")
graph.add_conditional_edges("reasoner", tools_condition)  # tool_calls present? -> "tools"; otherwise -> END
graph.add_edge("tools", "reasoner")                       # tool results always go back to the reasoner

dispatch_agent = graph.compile(checkpointer=MemorySaver())  # memory per thread_id, in RAM

# ---------- 4. terminal test loop ----------
if __name__ == "__main__":
    config = {"configurable": {"thread_id": "cli-session"}}
    while (question := input("\ndispatcher > ").strip()) not in ("", "exit", "quit"):
        for step in dispatch_agent.stream({"messages": [("user", question)]}, config=config, stream_mode="updates"):
            for node, update in step.items():
                for msg in update["messages"]:
                    if node == "tools":
                        print(f"  [tool:{msg.name}] {str(msg.content)[:160]}")
                    elif msg.content:
                        print(f"\n{msg.content}")
```

```mermaid
flowchart LR
    S([START]) --> R["reasoner: LLM with tools bound"]
    R -- "reply has tool_calls" --> T["tools: ToolNode runs them"]
    T --> R
    R -- "reply is plain text" --> E([END])
```

How the pieces fit:

- **`DispatchState`** has one field, `messages`. The `add_messages` annotation tells LangGraph that when a node returns `{"messages": [x]}`, `x` is *appended* to the list rather than replacing it. That is the whole memory model.
- **`bind_tools`** sends the three tools' names, docstrings and argument schemas to the model with every call. The model answers either with text or with a structured `tool_calls` list — the protocol is the same for OpenAI, DeepSeek and Ollama.
- **`tools_condition`** is a prebuilt function: if the last message has `tool_calls`, return `"tools"`, else return `END`. The node must be named exactly `tools`.
- **`ToolNode`** matches each requested name to a function, runs it, and appends one `ToolMessage` per call.
- **`MemorySaver`** stores the state after every step, keyed by `thread_id`. The UI gives each browser session its own `thread_id`. (Memory is in RAM: a restart forgets conversations. Swap in `SqliteSaver` or `PostgresSaver` when that matters.)
- **The system prompt is prepended on every reasoner turn** rather than stored in the state, so a new thread never starts without it and editing the prompt file takes effect on the next question.
- **`temperature=0`** for an operational agent: you want the same question to produce the same SQL.

**What happens when you run it** (`python -m src.orchestrator`).

1. Importing `src.agent_tools` builds the DB engine and loads the embedder (first run: slow).
2. The LLM client is built from `AGENT_LLM`; the graph compiles.
3. You type a question. It is appended to the thread's `messages` and the graph starts at `reasoner`.
4. The loop runs: each tool result is printed as `[tool:name] …`, the final text is printed as the answer.
5. Ask a follow-up: the thread already contains the earlier rows and SOP passages, so the model can answer without new tool calls — or can call them again if needed.

**Verify** — the two canonical test questions:

- *Domino test* (should trigger all three tools, in order):
  `Find any active shipments near Los Angeles (latitude about 33.8, longitude about -118.1). Check the local weather there and tell me if the current cargo temperature violates the SOP for fresh perishables.`
  Expect: `[tool:query_telemetry_database]`, `[tool:get_live_corridor_conditions]`, `[tool:search_compliance_sop]`, then a Summary / Evidence / Action plan answer citing the SOP file.
- *Restraint test* (should trigger only the SOP tool, or none):
  `I'm a new dispatcher on the night shift. Can you quickly explain the difference between a Tier 1 and a Tier 2 escalation?`
  Expect: no SQL call, no weather call.

**Common errors.**

| Symptom | Cause | Fix |
|---|---|---|
| Model answers in text but never calls a tool | small local model, or a model without tool-calling support | use `qwen2.5:7b` or larger locally; cloud models always work |
| `KeyError: 'tools'` or graph never routes to tools | tools node not named `tools` | `tools_condition` routes to that exact name |
| `AuthenticationError` with DeepSeek | wrong key, or base URL missing | `base_url="https://api.deepseek.com"`, key from the DeepSeek platform page |
| Same question gives different SQL each time | `temperature` left at default | set `temperature=0` |
| Follow-up questions "forget" the first one | different `thread_id` per call | reuse the same `config` for the whole conversation |

---

### 2.7 Streamlit UI and audit trail

**What.** One Streamlit app, two pages. **Dispatch console**: a chat that streams the agent's steps (tool name → arguments → raw result → answer). **Audit trail**: a table of `FDE_views.agent_audit_log`, loaded with admin credentials typed into a form, never stored.

**Why.** Dispatchers need a chat, not a terminal. Admins need to see *what the agent did* — which SQL it ran, what the SOP tool returned — and that evidence must live in the client's own database, not in a third-party tracing SaaS. Streamlit gives both pages in under 150 lines.

**Code — `.streamlit/config.toml`** (one line, and it is mandatory on any machine with `torch` installed):

```toml
[server]
fileWatcherType = "none"
```

Streamlit's file watcher walks every imported module looking for changes; walking `torch` crashes it (`No module named torchvision` / `RuntimeError: Tried to instantiate class '__path__._path'`). Turning the watcher off is the fix.

**Code — `src/ui.py`.**

```python
"""Phase 6 — two-page Streamlit app: dispatch chat (agent user) + audit viewer (admin user)."""
import os, json, uuid, urllib.parse
from pathlib import Path
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, ToolMessage
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
from src.orchestrator import dispatch_agent      # importing compiles the graph once per process
from src.agent_tools import ENGINE               # read-only engine: SELECT on the view, INSERT on the audit table

AUDIT_SQL = text("INSERT INTO FDE_views.agent_audit_log (session_id, node_executed, tool_name, content) "
                 "VALUES (:session_id, :node, :tool, :content)")

def audit(session_id: str, node: str, tool: str, content: str) -> None:
    """One row per agent event. Failures are printed, never raised: logging must not kill the chat."""
    try:
        with ENGINE.begin() as conn:
            conn.execute(AUDIT_SQL, {"session_id": session_id, "node": node, "tool": tool, "content": content})
    except Exception as exc:
        print(f"audit write failed: {exc}")

st.set_page_config(page_title="Reefer Dispatch Agent", page_icon="🧊", layout="wide")
st.session_state.setdefault("thread_id", str(uuid.uuid4()))   # one LangGraph thread per browser session
st.session_state.setdefault("history", [])
page = st.sidebar.radio("Page", ["Dispatch console", "Audit trail"])
if st.sidebar.button("New session"):
    st.session_state.thread_id, st.session_state.history = str(uuid.uuid4()), []
    st.rerun()

if page == "Dispatch console":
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
                            if node == "reasoner" and getattr(msg, "tool_calls", None):
                                for call in msg.tool_calls:
                                    st.write(f"calling `{call['name']}`")
                                    st.json(call["args"])
                                    audit(thread, "reasoner", call["name"], json.dumps(call["args"]))
                            elif node == "tools" and isinstance(msg, ToolMessage):
                                with st.expander(f"result of {msg.name}"):
                                    st.code(str(msg.content))
                                audit(thread, "tools", msg.name, str(msg.content))
                            elif node == "reasoner" and msg.content:
                                answer = msg.content
                                audit(thread, "final", "llm", answer)
                status.update(label="Done", state="complete", expanded=False)
            st.markdown(answer or "The agent produced no answer. Check the audit trail.")
            st.session_state.history.append({"role": "assistant", "content": answer})

else:  # ---- Audit trail: the database is the authorization gate; nothing typed here is stored ----
    with st.form("admin_login"):
        user = st.text_input("Admin user", value=os.getenv("SQL_ADMIN_USER", "sa"))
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
            st.dataframe(log, use_container_width=True, hide_index=True)
        except Exception as exc:
            st.error(f"Could not load the audit log: {exc}")
```

**What happens when you run it** (`streamlit run src/ui.py`).

1. Streamlit starts a server on 8501 and runs `ui.py` top to bottom. Importing the orchestrator builds the agent once; the import is cached for the life of the process.
2. Every click or message **reruns the whole file**. `st.session_state` is the only thing that survives a rerun, which is why `thread_id` and `history` live there.
3. On a question, the agent's stream is consumed event by event: tool calls render as `calling …` + JSON, tool results as collapsible raw output, and each one is inserted into the audit table *as it happens*, with the agent's own read-only login.
4. The final text is rendered and stored in `history`, so the conversation redraws correctly on the next rerun.
5. The audit page connects with whatever credentials were typed; if SQL Server rejects them, the error is shown. No password comparison in Python, nothing in `.env` is echoed.

**Verify.**

- Ask the *Domino* question in the console → three `calling …` blocks, three result expanders, a formatted answer.
- Open **Audit trail** → log in as `sa` → rows with `node_executed` = `reasoner`, `tools`, `final`, newest first.
- Run `SELECT COUNT(*) FROM FDE_views.agent_audit_log` as `user_FDRO` → permission denied (it can write, not read). That asymmetry is intentional.

**Common errors.**

| Symptom | Cause | Fix |
|---|---|---|
| App crashes at start mentioning `torchvision` or `__path__._path` | Streamlit file watcher walking `torch` | `.streamlit/config.toml` with `fileWatcherType = "none"` |
| First question takes a minute | `bge-m3` loading into RAM | expected once per process; a restart repeats it |
| Audit page works locally, fails on EC2 | `SQL_SERVER_HOST` still `localhost` on the app box | set it to the db node's **private** IP |
| Chat answers but audit table stays empty | `user_FDRO` lacks `INSERT`, or wrong schema name in the SQL | re-run step 4 of `security_setup.sql`; check the console for `audit write failed` |
| Conversation resets on every message | `thread_id` regenerated on rerun | keep it in `st.session_state` (as above) |

---

### 2.8 AWS deployment and CI/CD

**What.** Two EC2 instances in one VPC. The **db node** runs the SQL Server container; the **app node** runs the Streamlit app as a `systemd` service. A GitHub Actions workflow, triggered by hand, SSHes into the app node, pulls `main`, and restarts the service.

**Why.** Two boxes because the database must never be reachable from the internet, and security groups make that a one-line rule. `systemd` because the app must survive reboots and crashes without anyone logging in. A *manual* workflow (`workflow_dispatch`) because for an operations tool you want a human to decide when production changes.

**Infrastructure.**

| Item | Value |
|---|---|
| Instances | 2 × `c7i-flex.large`, Ubuntu 24.04, 30 GB gp3 (the embedding model needs RAM and disk) |
| `app-sg` inbound | 8501 from `0.0.0.0/0`; 22 from *your* IP only |
| `db-sg` inbound | 1433 with **source = `app-sg`** (a security group, not a CIDR); 22 from your IP only |
| Outbound | default allow (Pinecone, Open-Meteo, DeepSeek, GitHub, apt) |
| Key pair | one `.pem`; its private key also goes into a GitHub secret for the deploy job |

**db node (once).** Install Docker, then run the same `docker run … mssql_data` command as in 2.2. Load data and run the security script *from your laptop* by temporarily pointing `SQL_SERVER_HOST` at the db node's public IP with 1433 opened to your IP — then close that rule again. From then on only the app node talks to it, on the private IP.

**app node (once).**

```bash
sudo apt update && sudo apt install -y python3.12-venv git unixodbc-dev
curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | sudo gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg
curl -fsSL https://packages.microsoft.com/config/ubuntu/24.04/prod.list | sudo tee /etc/apt/sources.list.d/mssql-release.list
sudo apt update && sudo ACCEPT_EULA=Y apt install -y msodbcsql18
git clone https://github.com/<you>/<this-repo>.git ~/reefer-dispatch-agent && cd ~/reefer-dispatch-agent
python3.12 -m venv venv && source venv/bin/activate && pip install -r requirements.txt
nano .env     # SQL_SERVER_HOST=<db node PRIVATE ip>, keys, AGENT_LLM=deepseek
```

**Code — `/etc/systemd/system/reefer-agent.service`.**

```ini
[Unit]
Description=Reefer Dispatch Agent (Streamlit)
After=network-online.target
Wants=network-online.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/reefer-dispatch-agent
ExecStart=/home/ubuntu/reefer-dispatch-agent/venv/bin/streamlit run src/ui.py --server.port 8501 --server.address 0.0.0.0 --server.headless true
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now reefer-agent
systemctl status reefer-agent          # active (running)
journalctl -u reefer-agent -f          # live logs
```

**Code — `.github/workflows/deploy.yml`.**

```yaml
name: Deploy to EC2 (manual)

on:
  workflow_dispatch:        # a button in the Actions tab; nothing deploys on push

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - name: Pull latest main on the app node and restart the service
        uses: appleboy/ssh-action@v1.0.3
        with:
          host: ${{ secrets.EC2_HOST }}
          username: ${{ secrets.EC2_USER }}
          key: ${{ secrets.EC2_SSH_KEY }}
          script: |
            set -e
            cd ~/reefer-dispatch-agent
            git pull --ff-only origin main
            venv/bin/pip install -r requirements.txt --quiet
            sudo systemctl restart reefer-agent
            systemctl is-active reefer-agent
```

Repository secrets: `EC2_HOST` (app node public IP), `EC2_USER` (`ubuntu`), `EC2_SSH_KEY` (the full contents of the `.pem`).

**What happens when you click "Run workflow".**

1. GitHub spins up a runner, opens an SSH session to the app node with the key from the secret.
2. On the box: fast-forward pull of `main` (fails loudly if someone edited files on the server), dependency sync, service restart.
3. `systemctl is-active` is the last line: if the app failed to start, the step — and the workflow — goes red.
4. `set -e` makes any failed line abort the script instead of continuing to a restart of broken code.

**Verify.**

- `http://<app public ip>:8501` loads the console; the Domino question works end to end (the DB call now crosses the VPC on the private IP).
- From your laptop: `nc -zv <db public ip> 1433` → times out. From the app node: `nc -zv <db private ip> 1433` → succeeded.
- Edit the system prompt, push to `main`, run the workflow, ask a question: the new behaviour is live.

**Common errors.**

| Symptom | Cause | Fix |
|---|---|---|
| `pip install pyodbc` fails on the app node | ODBC headers missing | `unixodbc-dev` *before* `pip install`; `msodbcsql18` before first run |
| App can't reach the database | `db-sg` rule uses the app's public IP, or `SQL_SERVER_HOST` is the public IP | source = `app-sg`; host = db node **private** IP |
| VS Code connection to the db node times out silently | instance stopped, or 1433 closed to your IP | start it; `docker start legacy_mssql`; temporarily allow your IP |
| Workflow green but old code running | `Restart=always` restarted before `git pull` finished? No — usually the branch on the box diverged | `git status` on the box; the `--ff-only` pull tells you |
| Service dies on boot | `.env` missing on the box or model download blocked | `journalctl -u reefer-agent -n 50` |

---
## Part 3 — Build it yourself: the roadmap

Build in this order. Each phase ends with something you can run and check; don't start the next one until the check passes. Hours are for a first build with the explanations in Part 2 open next to you.

| Phase | Build | You're done when | ~Time |
|---|---|---|---|
| **0 Foundations** (2.1) | Python 3.12 venv, Docker, mssql extension, ODBC 18, Pinecone + LLM accounts, repo with `.gitignore` *before* the first commit, `.env` from `.env.example` | `python --version` → 3.12; `odbcinst -q -d` lists Driver 18; `git status` doesn't show `.env` | 1–2 h |
| **1 Legacy ingest** (2.2) | SQL Server container with a volume; `scripts/ingest_legacy_data.py` | `SELECT COUNT(*) FROM dbo.tbl_sc_fleet_history` ≈ 32,000 | 1 h |
| **2 SOP → Pinecone** (2.3) | `data/policy/` with at least one SOP; `scripts/ingest_sop_pinecone.py` | second run prints `unchanged`; Pinecone console shows the index with dimension 1024 (or 1536) | 1–2 h (model download) |
| **3 DB security** (2.4) | `scripts/security_setup.sql` as `sa`; a second VS Code connection as `user_FDRO` | view readable, raw table denied, audit insert allowed, delete denied — all four checks | 1 h |
| **4 Tools** (2.5) | `src/agent_tools.py` | `python -m src.agent_tools` prints rows, weather, and an SOP passage with its filename | 1–2 h |
| **5 Orchestrator** (2.6) | `src/prompts/system_prompt.txt`, `src/orchestrator.py` | Domino question → 3 tool calls + formatted answer; Restraint question → no SQL/weather call | 2 h |
| **6 UI + audit** (2.7) | `.streamlit/config.toml`, `src/ui.py` | chat streams tool calls; audit page shows `reasoner / tools / final` rows | 2 h |
| **7 AWS + CI/CD** (2.8) | 2 EC2 + 2 SGs, db container, app venv + service, workflow + 3 secrets | console reachable on `:8501`; db unreachable from your laptop; "Run workflow" redeploys | 3–4 h |

**`requirements.txt`** (Python 3.12; these are the pins the build was tested against — bump deliberately, one at a time):

```text
langgraph==1.2.11
langgraph-checkpoint==4.2.0
langchain-openai==1.6.0
langchain-huggingface==1.2.2
langchain-pinecone==0.2.13
langchain-ollama
pinecone==7.3.0
openai==3.3.1
sentence-transformers==6.0.0
torch==2.13.0
streamlit==1.62.0
SQLAlchemy==2.0.52
pyodbc==5.3.0
pandas==3.0.5
openpyxl==3.1.5
pypdf==6.16.2
requests
python-dotenv==1.2.3
```

**Where the money goes.** Local embedder + Ollama: €0. DeepSeek Flash as the reasoner: a few cents per hundred questions. Pinecone serverless free tier covers one small index. The two EC2 instances are the only real cost — stop them when you're not demoing.

**Keep a build journal.** One line per phase: what you ran, what broke, what fixed it. Half of Part 2's "common errors" tables came from exactly that habit.

---

## Part 4 — Patterns to reuse in your own projects

These are the parts of this build that transfer to *any* "agent over company data" project, whatever the domain.

1. **Tools are the API; docstrings are the contract.** Give the model three or four small, typed functions and describe each one the way you'd brief a new colleague: what it returns, which columns exist, what input is valid. Most "the agent is dumb" problems are docstring problems.

2. **Guard at the database, not in the prompt.** Create a dedicated login for the agent; grant it a view, deny the schema. A prompt can be injected; a `DENY` cannot. Keep the Python `startswith("SELECT")` check as a second layer, and write the audit table so the agent can only append.

3. **Return errors as text.** A tool that raises kills the run. A tool that returns `SQL ERROR: Invalid column name` gives the model a chance to fix its own query on the next loop — and the error lands in the audit log for free.

4. **One index per embedding model, IDs that encode provenance.** Never mix vector widths in one index; name chunks `<file>-<n>` so re-ingest and deletion are prefix operations; hash files so a re-run is idempotent and cheap.

5. **Route providers with one environment variable, default to the free option.** `AGENT_LLM=ollama` and `EMBEDDING_MODEL=local` mean the project runs end-to-end on a laptop with zero keys; the cloud path is a one-word change. Keep `temperature=0` for anything operational.

6. **Stateless UI, stateful graph.** The UI holds a `thread_id` and a display history; the graph's checkpointer holds the real conversation. That split is what lets you swap Streamlit for Slack, or `MemorySaver` for Postgres, without touching the other side.

7. **Evidence in the customer's database, deploys that a human triggers.** An audit table the client already knows how to query beats a tracing SaaS they'd have to onboard; `workflow_dispatch` + `systemd` is boring on purpose.

---

## Part 5 — Glossary

| Term | Meaning here |
|---|---|
| **Agent / agentic** | An LLM that can decide to call tools, read their results, and loop until it has an answer — instead of answering in one shot |
| **ReAct** | *Reason + Act*: the loop reason → choose a tool → observe the result → reason again |
| **Tool / tool calling** | A function the model may request by name with arguments; the model returns a structured `tool_calls` list, your code runs the function |
| **Text-to-SQL** | The model writes a SQL query from a natural-language question; here constrained to one view |
| **RAG** | *Retrieval-Augmented Generation*: fetch relevant passages (here from Pinecone) and give them to the model as context |
| **Embedding / dimension** | A text chunk turned into a list of numbers (1,024 or 1,536 of them) so that similar meaning → nearby vectors; the list's length is the dimension |
| **Vector index / Pinecone** | A database optimised for "find the nearest vectors to this one"; serverless means you pay per request, not per hour |
| **Chunk / overlap** | SOP text split into ~600-character pieces; 60 characters repeated between neighbours so sentences aren't cut in half |
| **LangGraph `StateGraph`** | A state machine: nodes are functions that update the state, edges say which node runs next; a conditional edge decides at runtime |
| **`ToolNode` / `tools_condition`** | Prebuilt node that executes tool calls; prebuilt edge function that routes to it when the last message has tool calls |
| **Checkpointer / `thread_id`** | Saves the state after each step under a conversation ID so later questions see earlier context |
| **Semantic view** | A SQL view that renames cryptic legacy columns into readable ones; the only object the agent can query |
| **Least privilege** | A principal gets exactly the permissions its job needs — here one `SELECT` and one `INSERT` |
| **`GRANT` / `DENY`** | SQL Server permissions; `DENY` overrides any `GRANT`, including inherited ones |
| **Security group** | AWS firewall rules attached to an instance; a rule can name another security group as its source |
| **`systemd` service** | Linux's way of running a program at boot and restarting it when it dies |
| **`workflow_dispatch`** | A GitHub Actions trigger that runs only when a person presses the button |
| **ODBC / Driver 18** | The driver layer Python uses to talk to SQL Server; `pyodbc` + SQLAlchemy sit on top of it |
| **T-SQL** | SQL Server's dialect of SQL: `TOP n` instead of `LIMIT`, `GETDATE()`, square brackets for odd names |
| **Idempotent** | Running it twice gives the same result as running it once — the SOP ingest is idempotent thanks to the hash file |

---

## Credits and license

This is a learning build. The architecture follows the *AI Forward-Deployed Engineer* project tutorial by **Krish Naik and Monal Kumar** (September 2026); the write-up, diagram and code in this repository are my own, written from scratch in my own names and structure as I rebuilt each component to understand it. Public telemetry data and SOP text are not included — bring your own.

Licensed under the [MIT License](LICENSE).
