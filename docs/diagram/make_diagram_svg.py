#!/usr/bin/env python3
"""Reefer Dispatch Agent — animated AWS-style architecture diagram.

Hand-placed SVG inside an HTML page (viewBox 1800 x 1180), official icons from the
`diagrams` package embedded as base64, Poppins from Google Fonts, data flows animated
with CSS flowing dots, control flows dashed. Render to GIF with render_gif.py; check
for overlaps with check_overlap.py.

Usage: python3 make_diagram_svg.py [output.html]
       python3 check_overlap.py architecture.html      # must report 0 issues
       python3 render_gif.py architecture.html ../architecture.gif 1500 11 25
"""
import base64, sys
from pathlib import Path

RES = next(Path("/usr/local/lib").glob("python3*/dist-packages/resources"))
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "architecture.html"
W, H = 1800, 1180

# ---------- palette ----------
NAVY, TEAL, PURPLE, GREY, INK, MUTED = "#1E3A8A", "#0D9488", "#7C3AED", "#64748B", "#0F172A", "#475569"
AWS_GREY, VPC_PURPLE = "#232F3E", "#8C4FFF"
APP_FILL, APP_HEAD, DB_FILL, DB_HEAD = "#faf5ff", "#6D28D9", "#f0fdfa", "#0F766E"

def b64(rel):
    return "data:image/png;base64," + base64.b64encode((RES / rel).read_bytes()).decode()

ICON = {
    "users": b64("aws/general/users.png"),
    "ec2": b64("aws/compute/ec2-instance.png"),
    "vpc": b64("aws/network/vpc.png"),
    "client": b64("aws/general/client.png"),
    "python": b64("programming/language/python.png"),
    "mssql": b64("onprem/database/mssql.png"),
    "db": b64("aws/general/generic-database.png"),
    "lock": b64("aws/general/ssl-padlock.png"),
    "ml": b64("aws/ml/machine-learning.png"),
    "storage": b64("generic/storage/storage.png"),
    "internet": b64("aws/general/internet-alt1.png"),
    "gha": b64("onprem/ci/github-actions.png"),
    "docker": b64("onprem/container/docker.png"),
}

parts = []
def add(s): parts.append(s)

def text(x, y, s, size=18, weight=600, fill=INK, anchor="start", extra=""):
    add(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>')

def icon(name, x, y, size):
    add(f'<image href="{ICON[name]}" x="{x}" y="{y}" width="{size}" height="{size}" data-icon="{name}"/>')

def service(name, x, y, size, title, sub, title_size=20, title_fill=INK):
    """Icon with the name to its RIGHT (never below), subtitle under the name."""
    icon(name, x, y - size / 2, size)
    tx = x + size + 14
    text(tx, y - 4, title, title_size, 700, title_fill)
    text(tx, y + 18, sub, 16, 500, MUTED)

def box(x, y, w, h, stroke, fill="none", dash=None, rx=12, sw=2.5, kind="box"):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d} data-kind="{kind}"/>')

def flow(d, color, kind="data"):
    """Animated data flow: faint base line with arrowhead + flowing dots. Control = dashed, static."""
    if kind == "data":
        add(f'<path d="{d}" class="flow" stroke="{color}" data-arrow="data"/>')
        add(f'<path d="{d}" class="line" stroke="{color}" marker-end="url(#head-{color[1:]})" data-arrow="data"/>')
    else:
        add(f'<path d="{d}" class="ctrl" stroke="{color}" marker-end="url(#head-{color[1:]})" data-arrow="control"/>')

def label(x, y, s, anchor="middle", fill=MUTED):
    text(x, y, s, 16, 600, fill, anchor, 'data-label="1"')

# ---------- title ----------
add(f'<text x="60" y="66" font-size="54" font-weight="800"><tspan fill="{NAVY}">Reefer Dispatch Agent</tspan><tspan fill="{TEAL}"> — Agentic AI on AWS</tspan></text>')
text(60, 110, "LangGraph ReAct agent · text-to-SQL on a read-only SQL Server view · RAG on Pinecone · live weather · audit trail", 26, 500, MUTED)

# ---------- AWS Cloud > VPC ----------
box(350, 160, 940, 960, AWS_GREY, dash="12 8", rx=16, sw=3, kind="cloud")
text(372, 192, "AWS Cloud", 22, 700, AWS_GREY)
box(380, 206, 880, 880, VPC_PURPLE, dash="10 7", rx=14, sw=2.5, kind="vpc")
icon("vpc", 398, 218, 28); text(434, 240, "VPC", 22, 700, VPC_PURPLE)

# ---------- App node ----------
box(410, 256, 820, 404, PURPLE, APP_FILL, kind="app")
icon("ec2", 428, 272, 44)
text(484, 294, "App node — EC2 instance", 22, 700, APP_HEAD)
text(484, 316, "app-sg: 8501 public, 22 from my IP · Ubuntu 24.04 · venv · systemd", 16, 500, MUTED)
service("client", 450, 380, 56, "Streamlit console", "chat page · audit page")
# LangGraph agent glyph (no official icon exists): two nodes in a loop
add('<g transform="translate(900,352)" data-icon="agent">'
    f'<rect x="0" y="0" width="56" height="56" rx="12" fill="#ede9fe"/>'
    f'<circle cx="17" cy="28" r="9" fill="{PURPLE}"/><circle cx="39" cy="28" r="9" fill="{TEAL}"/>'
    f'<path d="M17 19 Q28 6 39 19" fill="none" stroke="{PURPLE}" stroke-width="3"/>'
    f'<path d="M39 37 Q28 50 17 37" fill="none" stroke="{TEAL}" stroke-width="3"/>'
    f'<path d="M36 15 L40 20 L34 21 Z" fill="{PURPLE}"/><path d="M20 41 L16 36 L22 35 Z" fill="{TEAL}"/>'
    '</g>')
text(970, 376, "LangGraph ReAct agent", 20, 700, INK)
text(970, 398, "ReAct loop · memory per thread", 16, 500, MUTED)
for y, name in ((470, "search_compliance_sop"), (540, "get_live_corridor_conditions"), (610, "query_telemetry_database")):
    icon("python", 870, y - 18, 36)
    text(918, y + 6, name, 16, 700, INK)

# ---------- DB node ----------
box(410, 720, 820, 360, TEAL, DB_FILL, kind="db")
icon("ec2", 428, 736, 44)
text(484, 758, "DB node — EC2 instance", 22, 700, DB_HEAD)
text(484, 780, "db-sg: 1433 only from app-sg · the database port is never public", 16, 500, MUTED)
service("db", 450, 858, 56, "agent_audit_log", "FDE_views · INSERT only")
service("mssql", 880, 858, 56, "SQL Server 2022", "legacy telemetry · 32k hourly rows")
service("docker", 990, 985, 48, "Docker container", "volume mssql_data")
for y, s in ((940, "FDE_views.vw_active_fleet — SELECT, the agent's only read"),
             (980, "dbo.tbl_sc_fleet_history — DENY, the raw legacy table"),
             (1020, "user_FDRO — least-privilege login, DENY on schema dbo")):
    icon("lock", 450, y - 16, 28)
    text(490, y + 6, s, 16, 600, INK)

# ---------- outside AWS: left ----------
service("users", 40, 380, 64, "Dispatcher", "web browser")
service("gha", 40, 592, 64, "GitHub Actions", "workflow_dispatch", title_size=18)

# ---------- outside AWS: right ----------
service("ml", 1440, 380, 48, "Reasoner LLM", "DeepSeek · OpenAI · Ollama")
service("storage", 1440, 470, 48, "Pinecone", "serverless vector index")
service("internet", 1440, 540, 48, "Open-Meteo API", "live corridor weather, no key")

# ---------- flows ----------
flow("M240,380 H446", NAVY);                 label(292, 358, "HTTPS :8501")
flow("M760,380 H896", NAVY);                 label(828, 358, "chat + events")
flow("M1246,380 H1436", PURPLE);             label(1365, 358, "LLM call")
flow("M928,412 V438 H834 V610 H866", PURPLE); label(944, 432, "tool calls", "start")
flow("M834,470 H866", PURPLE)
flow("M834,540 H866", PURPLE)
flow("M1146,470 H1436", TEAL);               label(1365, 448, "SOP search, k=2")
flow("M1184,540 H1436", TEAL);               label(1365, 518, "live weather")
flow("M1000,632 V716", TEAL);                label(1012, 690, "T-SQL :1433 as user_FDRO", "start")
flow("M478,412 V716", TEAL);                 label(490, 690, "audit INSERT", "start")
flow("M72,628 V650 H406", GREY, kind="control"); label(300, 630, "SSH deploy")

# ---------- legend ----------
add(f'<path d="M60,1150 H130" class="flow" stroke="{TEAL}"/><path d="M60,1150 H130" class="line" stroke="{TEAL}"/>')
text(146, 1156, "data flow", 16, 600, MUTED)
add(f'<path d="M270,1150 H340" class="ctrl" stroke="{GREY}"/>')
text(356, 1156, "control / deployment", 16, 600, MUTED)

markers = "".join(
    f'<marker id="head-{c[1:]}" markerWidth="16" markerHeight="16" refX="15" refY="8" orient="auto" markerUnits="userSpaceOnUse">'
    f'<path d="M0,1 L15,8 L0,15 Z" fill="{c}"/></marker>' for c in (NAVY, TEAL, PURPLE, GREY))

html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Reefer Dispatch Agent — architecture</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700;800&display=swap">
<style>
  html,body{{margin:0;background:#ffffff}}
  svg{{display:block;width:100%;height:auto;font-family:Poppins,'Segoe UI',sans-serif}}
  .flow{{fill:none;stroke-width:9;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1 21;animation:flow 0.45s linear infinite}}
  @keyframes flow{{to{{stroke-dashoffset:-22}}}}
  .line{{fill:none;stroke-width:3;stroke-opacity:.55;stroke-linejoin:round}}
  .ctrl{{fill:none;stroke-width:3;stroke-dasharray:10 8;stroke-linejoin:round}}
  text{{paint-order:stroke;stroke:#ffffff;stroke-width:5px;stroke-linejoin:round}}
</style></head>
<body><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<defs>{markers}</defs>
<rect width="{W}" height="{H}" fill="#ffffff"/>
{chr(10).join(parts)}
</svg></body></html>"""
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(html)
print(f"wrote {OUT} ({len(html)//1024} KB)")
