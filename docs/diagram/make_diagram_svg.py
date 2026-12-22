#!/usr/bin/env python3
"""Reefer Dispatch Agent — animated AWS-style architecture diagram (BEFORE / NOW).

Hand-placed SVG inside an HTML page (viewBox 1800 wide). Official icons embedded as
base64 (AWS icons from the `diagrams` package + product logos in ./icons), Poppins from
Google Fonts, data flows animated with CSS flowing dots, control flows dashed.
AWS convention throughout: icon above, component name below. Group hierarchy:
AWS Cloud > Region > VPC > Availability Zone > Public subnet > Security group.

Usage: python3 make_diagram_svg.py [output.html]
       python3 check_overlap.py architecture.html      # must report 0 issues
       python3 render_gif.py architecture.html ../architecture.gif 1500 11 25
"""
import base64, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = next(Path("/usr/local/lib").glob("python3*/dist-packages/resources"))
LOGOS = HERE / "icons"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "architecture.html"
W, H = 1800, 1900

# ---------- palette (AWS group colours + the LinkedIn house style) ----------
NAVY, TEAL, PURPLE, GREY, INK, MUTED = "#1E3A8A", "#0D9488", "#7C3AED", "#64748B", "#0F172A", "#475569"
CLOUD, REGION, VPC, AZ, SUBNET, SG = "#232F3E", "#0E7490", "#8C4FFF", "#2563EB", "#1E8900", "#DD344C"
RED = "#DC2626"

def b64(path):
    return "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode()

ICON = {
    # official AWS / generic icons shipped with the `diagrams` package
    "users": b64(RES / "aws/general/users.png"), "ec2": b64(RES / "aws/compute/ec2-instance.png"),
    "vpc": b64(RES / "aws/network/vpc.png"), "python": b64(RES / "programming/language/python.png"),
    "mssql": b64(RES / "onprem/database/mssql.png"), "db": b64(RES / "aws/general/generic-database.png"),
    "lock": b64(RES / "aws/general/ssl-padlock.png"), "ml": b64(RES / "aws/ml/machine-learning.png"),
    "docs": b64(RES / "programming/flowchart/multiple-documents.png"), "phone": b64(RES / "aws/general/mobile-client.png"),
    "internet": b64(RES / "aws/general/internet-alt1.png"),
    # product logos (./icons)
    "aws": b64(LOGOS / "aws-logo.png"), "pinecone": b64(LOGOS / "pinecone-mark.png"), "langgraph": b64(LOGOS / "langgraph-mark.png"),
    "docker": b64(LOGOS / "docker.png"), "gha": b64(LOGOS / "github-actions.png"), "github": b64(LOGOS / "github.png"),
    "robot": b64(LOGOS / "robot-tile.png"), "openmeteo": b64(LOGOS / "openmeteo-tile.png"), "streamlit": b64(LOGOS / "streamlit-logo.png"),
}

parts = []
def add(s): parts.append(s)

def text(x, y, s, size=18, weight=600, fill=INK, anchor="start", extra=""):
    add(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>')

def image(name, x, y, w, h):
    add(f'<image href="{ICON[name]}" x="{x}" y="{y}" width="{w}" height="{h}" data-icon="{name}"/>')

def node(name, cx, cy, w, h, title, sub="", title_size=18):
    """AWS convention: icon centred at (cx, cy), component name underneath, detail under that."""
    image(name, cx - w / 2, cy - h / 2, w, h)
    text(cx, cy + h / 2 + 24, title, title_size, 700, INK, "middle")
    if sub: text(cx, cy + h / 2 + 44, sub, 16, 500, MUTED, "middle")

def box(x, y, w, h, stroke, fill="none", dash=None, rx=12, sw=2.5, kind="box"):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d} data-kind="{kind}"/>')

def group_label(x, y, title, color, glyph):
    g = {
        "flag": f'<path d="M6 3v18M6 4h11l-2.5 4 2.5 4H6" fill="none" stroke="{color}" stroke-width="2.2" stroke-linejoin="round"/>',
        "az": f'<rect x="4" y="4" width="16" height="16" rx="3" fill="none" stroke="{color}" stroke-width="2.2" stroke-dasharray="3 2"/>',
        "lockopen": f'<rect x="5" y="11" width="14" height="10" rx="2" fill="none" stroke="{color}" stroke-width="2.2"/><path d="M8 11V8a4 4 0 0 1 7.5-1.8" fill="none" stroke="{color}" stroke-width="2.2"/>',
        "shield": f'<path d="M12 3 5 6v6c0 4.5 3 7.5 7 9 4-1.5 7-4.5 7-9V6Z" fill="none" stroke="{color}" stroke-width="2.2" stroke-linejoin="round"/>',
    }[glyph]
    add(f'<g transform="translate({x + 12},{y + 10})" data-icon="group-{glyph}">{g}</g>')
    text(x + 42, y + 28, title, 20, 700, color)

def flow(d, color, kind="data"):
    if kind == "data":
        add(f'<path d="{d}" class="flow" stroke="{color}" data-arrow="data"/>')
        add(f'<path d="{d}" class="line" stroke="{color}" marker-end="url(#head-{color[1:]})" data-arrow="data"/>')
    else:
        add(f'<path d="{d}" class="ctrl" stroke="{color}" marker-end="url(#head-{color[1:]})" data-arrow="control"/>')

def label(x, y, s, anchor="middle", fill=MUTED):
    text(x, y, s, 16, 600, fill, anchor, 'data-label="1"')

def badge(cx, cy, n, color=NAVY):
    add(f'<g data-icon="badge{n}"><circle cx="{cx}" cy="{cy}" r="14" fill="{color}"/>'
        f'<text x="{cx}" y="{cy + 6}" font-size="17" font-weight="800" fill="#fff" text-anchor="middle" data-badge="1">{n}</text></g>')

def pill(x, y, s, fill, color, size=20, w=None, h=40):
    w = w or int(len(s) * size * 0.58 + 40)
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}" fill="{fill}" data-kind="pill"/>')
    text(x + w / 2, y + h / 2 + size * 0.36, s, size, 800, color, "middle", 'data-nostroke="1"')
    return w

# ================= title =================
add(f'<text x="60" y="66" font-size="54" font-weight="800"><tspan fill="{NAVY}">Reefer Dispatch Agent</tspan><tspan fill="{TEAL}"> — Agentic AI on AWS</tspan></text>')
text(60, 110, "A dispatcher asks in plain English; the agent queries the fleet database, checks live weather, cites the SOP — and logs every step", 26, 500, MUTED)

# ================= BEFORE =================
box(40, 150, 1720, 310, "#FCA5A5", "#FFF1F2", rx=18, sw=2, kind="before")
pill(70, 172, "BEFORE", "#DC2626", "#fff", 20, 130)
text(222, 200, "Every incident was stitched together by hand across three systems — and nothing recorded what was checked.", 22, 700, "#7F1D1D")
node("users", 150, 270, 64, 64, "Dispatcher", "night shift")
cards = (("db", "SQL dashboards", "cryptic legacy columns"), ("docs", "SOP binders & PDFs", "which version is current?"),
         ("internet", "Weather website", "per corridor, by hand"), ("phone", "Phone and email", "escalation from memory"))
for i, (nm, t, s) in enumerate(cards):
    x = 330 + i * 368
    box(x, 232, 310, 140, "#FECACA", "#ffffff", rx=14, sw=2, kind=f"card{i}")
    node(nm, x + 155, 270, 48, 48, t, s)
flow("M190,270 H326", RED); label(258, 256, "asks")
for x0 in (644, 1012, 1380):
    flow(f"M{x0},270 H{x0 + 50}", RED)
pill(330, 398, "⚠  3 systems · 3 skills · minutes per shipment · no audit trail · SOP changes missed", "#FEE2E2", "#991B1B", 18, 1100, 40)

# ================= NOW =================
box(40, 490, 1720, 1350, "#86EFAC", "#F0FDF4", rx=18, sw=2, kind="now")
pill(70, 512, "NOW", "#15803D", "#fff", 20, 100)
text(192, 540, "One conversation. The agent queries, checks and cites — and the database, not the prompt, decides what it may touch.", 22, 700, "#14532D")
image("robot", 1630, 500, 104, 104)

# --- AWS group staircase ---
CX0, CX1 = 300, 1310
box(CX0, 580, CX1 - CX0, 1180, CLOUD, dash="12 8", rx=16, sw=3, kind="cloud")
image("aws", CX0 + 12, 588, 48, 33);                                                         text(CX0 + 70, 612, "AWS Cloud", 20, 700, CLOUD)
box(CX0 + 22, 626, CX1 - CX0 - 44, 1114, REGION, dash="10 7", rx=14, sw=2.5, kind="region"); group_label(CX0 + 22, 626, "Region", REGION, "flag")
box(CX0 + 44, 672, CX1 - CX0 - 88, 1048, VPC, rx=14, sw=2.5, kind="vpc")
image("vpc", CX0 + 54, 678, 26, 26);                                                          text(CX0 + 86, 700, "VPC", 20, 700, VPC)
box(CX0 + 66, 718, CX1 - CX0 - 132, 982, AZ, dash="8 7", rx=12, sw=2.2, kind="az");           group_label(CX0 + 66, 718, "Availability Zone", AZ, "az")
box(CX0 + 88, 764, CX1 - CX0 - 176, 916, SUBNET, "#F4FBF2", rx=12, sw=2.2, kind="subnet");    group_label(CX0 + 88, 764, "Public subnet", SUBNET, "lockopen")

# --- app-sg ---
AX0, AX1 = CX0 + 110, CX1 - 110          # 410 .. 1200
box(AX0, 810, AX1 - AX0, 530, SG, "#FFF7F7", dash="7 6", rx=10, sw=2.2, kind="app-sg")
group_label(AX0, 810, "Security group  app-sg · 8501 public · 22 from my IP", SG, "shield")
node("ec2", 520, 880, 48, 48, "EC2 · app node", "Ubuntu · venv · systemd", 16)
SX, AGX, TX, TRUNK = 560, 800, 1070, 930   # Streamlit column, agent column, tools column, tool-call trunk
node("streamlit", SX, 1000, 64, 36, "Streamlit console", "chat + audit pages")
node("langgraph", AGX, 1000, 96, 52, "LangGraph ReAct agent", "reason → tool → reason")
for y, name in ((1000, "search_compliance_sop"), (1110, "get_live_corridor_conditions"), (1220, "query_telemetry_database")):
    node("python", TX, y, 40, 40, name, "", 16)

# --- db-sg ---
box(AX0, 1390, AX1 - AX0, 260, SG, "#FFF7F7", dash="7 6", rx=10, sw=2.2, kind="db-sg")
group_label(AX0, 1390, "Security group  db-sg · 1433 only from app-sg · 22 from my IP", SG, "shield")
node("ec2", 468, 1460, 48, 48, "EC2 · db node", "", 16)
node("db", SX, 1510, 56, 56, "agent_audit_log", "FDE_views · INSERT only")
node("docker", AGX, 1510, 56, 56, "Docker", "volume mssql_data")
node("mssql", TX, 1510, 56, 56, "SQL Server 2022", "legacy telemetry · 32k rows")
image("lock", 426, 1588, 24, 24); text(458, 1606, "user_FDRO may SELECT vw_active_fleet — nothing else", 16, 600, INK)
image("lock", 426, 1614, 24, 24); text(458, 1632, "tbl_sc_fleet_history and all of dbo — DENY", 16, 600, INK)

# --- outside AWS: left actors, right services ---
node("users", 150, 1000, 64, 64, "Dispatcher", "web browser")
node("github", 150, 1400, 56, 56, "GitHub repo", "", 16)
node("gha", 150, 1540, 56, 56, "GitHub Actions", "workflow_dispatch", 16)
RX = 1500
node("ml", RX, 880, 56, 56, "Reasoner LLM", "DeepSeek · OpenAI · Ollama")
node("pinecone", RX, 1000, 56, 56, "Pinecone", "serverless vector index")
node("openmeteo", RX, 1110, 56, 56, "Open-Meteo API", "live corridor weather")

# --- flows ---
flow(f"M190,1000 H{SX - 36}", NAVY);                      label(250, 986, "HTTPS :8501");             badge(222, 1026, 1)
flow(f"M{SX + 36},1000 H{AGX - 52}", NAVY);               label(672, 978, "chat + events")
flow(f"M{AGX},974 V880 H{RX - 32}", PURPLE);              label(1350, 858, "LLM call");               badge(1322, 906, 2)
flow(f"M{AGX + 52},1000 H{TX - 24}", PURPLE);             label(960, 978, "tool calls");              badge(900, 982, 3)
flow(f"M{TRUNK},1000 V1220 H{TX - 24}", PURPLE)
flow(f"M{TRUNK},1110 H{TX - 24}", PURPLE)
flow(f"M{TX + 24},1000 H{RX - 32}", TEAL);                label(1350, 978, "SOP, k=2")
flow(f"M{TX + 24},1110 H{RX - 32}", TEAL);                label(1350, 1088, "weather")
flow(f"M{TX},1278 V1386", TEAL);                          label(TX - 14, 1370, "T-SQL :1433 as user_FDRO", "end")
flow(f"M{SX},1080 V1386", TEAL);                          label(SX + 14, 1370, "audit INSERT", "start");  badge(SX - 24, 1300, 4)
flow("M150,1468 V1508", GREY, kind="control");             label(162, 1492, "push", "start")
flow(f"M178,1540 H240 V1300 H{AX0 - 4}", GREY, kind="control"); label(232, 1350, "SSH deploy", "end")

# --- takeaway pills ---
pill(70, 1772, "Agent login user_FDRO: SELECT on one view · INSERT on one audit table · DENY on everything else in dbo", "#DCFCE7", "#14532D", 18, 1000, 40)
pill(1090, 1772, "One .env switch: local Ollama + bge-m3 ⇄ cloud DeepSeek / OpenAI", "#EDE9FE", "#4C1D95", 18, 650, 40)

# ================= legend + credit =================
add(f'<path d="M60,1866 H130" class="flow" stroke="{TEAL}"/><path d="M60,1866 H130" class="line" stroke="{TEAL}"/>')
text(146, 1872, "data flow", 16, 600, MUTED)
add(f'<path d="M270,1866 H340" class="ctrl" stroke="{GREY}"/>')
text(356, 1872, "control / deployment", 16, 600, MUTED)
text(1740, 1872, "Chinmayee Pradhan · 2026 · github.com/chinmayee19feb/Project-Reefer-Dispatch-Agent-AWS", 16, 600, MUTED, "end")

markers = "".join(
    f'<marker id="head-{c[1:]}" markerWidth="16" markerHeight="16" refX="15" refY="8" orient="auto" markerUnits="userSpaceOnUse">'
    f'<path d="M0,1 L15,8 L0,15 Z" fill="{c}"/></marker>' for c in (NAVY, TEAL, PURPLE, GREY, RED))

html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Reefer Dispatch Agent — architecture</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700;800&display=swap">
<style>
  html,body{{margin:0;background:#ffffff}}
  svg{{display:block;width:100%;height:auto;font-family:Poppins,'Segoe UI',sans-serif}}
  .flow{{fill:none;stroke-width:9;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1 21;animation:flow 0.45s linear infinite}}
  @keyframes flow{{to{{stroke-dashoffset:-22}}}}
  .line{{fill:none;stroke-width:3;stroke-opacity:.5;stroke-linejoin:round}}
  .ctrl{{fill:none;stroke-width:3;stroke-dasharray:10 8;stroke-linejoin:round}}
  text{{paint-order:stroke;stroke:#ffffff;stroke-width:4px;stroke-linejoin:round}}
  text[data-badge],text[data-nostroke]{{stroke:none}}
</style></head>
<body><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<defs>{markers}</defs>
<rect width="{W}" height="{H}" fill="#ffffff"/>
{chr(10).join(parts)}
</svg></body></html>"""
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(html)
print(f"wrote {OUT} ({len(html)//1024} KB)")
