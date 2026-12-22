#!/usr/bin/env python3
"""Reefer Dispatch Agent — animated architecture diagram (BEFORE / NOW), infographic style.

Hand-placed SVG inside an HTML page (viewBox 1800 wide). Big official icons embedded as
base64 (AWS icons from the `diagrams` package + product logos in ./icons), Poppins from
Google Fonts, flat colour panels with numbered headers, data flows animated with CSS
flowing dots, control flows dashed. Component names sit under every icon.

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
W, H = 1800, 1905

# ---------- palette ----------
NAVY, TEAL, PURPLE, GREY, INK, MUTED = "#1E3A8A", "#0D9488", "#7C3AED", "#64748B", "#0F172A", "#475569"
CLOUD, SG, RED, GREEN = "#232F3E", "#DD344C", "#DC2626", "#15803D"

def b64(path):
    return "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode()

ICON = {
    "users": b64(RES / "aws/general/users.png"), "ec2": b64(RES / "aws/compute/ec2-instance.png"),
    "python": b64(RES / "programming/language/python.png"), "mssql": b64(RES / "onprem/database/mssql.png"),
    "db": b64(RES / "aws/general/generic-database.png"), "lock": b64(RES / "aws/general/ssl-padlock.png"),
    "ml": b64(RES / "aws/ml/machine-learning.png"), "docs": b64(RES / "programming/flowchart/multiple-documents.png"),
    "phone": b64(RES / "aws/general/mobile-client.png"), "internet": b64(RES / "aws/general/internet-alt1.png"),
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

def node(name, cx, cy, w, h, title, subs=(), title_size=20, sub_size=18):
    """Big icon centred at (cx, cy); component name under it; detail lines under that."""
    image(name, cx - w / 2, cy - h / 2, w, h)
    y = cy + h / 2 + 28
    text(cx, y, title, title_size, 700, INK, "middle")
    for s in subs:
        y += sub_size + 8
        text(cx, y, s, sub_size, 500, MUTED, "middle")

def box(x, y, w, h, stroke, fill="none", dash=None, rx=14, sw=2.5, kind="box"):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d} data-kind="{kind}"/>')

def panel(x, y, w, h, head_fill, body_fill, border, title, title_fill, n=None, kind="panel", head_h=52, icon_name=None):
    """Tutorial-style panel: coloured header bar with optional number badge, light body."""
    box(x, y, w, h, border, body_fill, rx=16, sw=2.2, kind=kind)
    add(f'<path d="M{x + 16},{y} H{x + w - 16} a16,16 0 0 1 16,16 V{y + head_h} H{x} V{y + 16} a16,16 0 0 1 16,-16 Z" fill="{head_fill}"/>')
    tx = x + 22
    if n is not None:
        badge(x + 36, y + head_h / 2, n, title_fill); tx = x + 62
    if icon_name:
        image(icon_name, tx, y + head_h / 2 - 18, 36, 36); tx += 48
    text(tx, y + head_h / 2 + 8, title, 22, 700, title_fill)

def flow(d, color, kind="data"):
    if kind == "data":
        add(f'<path d="{d}" class="flow" stroke="{color}" data-arrow="data"/>')
        add(f'<path d="{d}" class="line" stroke="{color}" marker-end="url(#head-{color[1:]})" data-arrow="data"/>')
    else:
        add(f'<path d="{d}" class="ctrl" stroke="{color}" marker-end="url(#head-{color[1:]})" data-arrow="control"/>')

def label(x, y, s, anchor="middle", fill=MUTED):
    text(x, y, s, 16, 600, fill, anchor, 'data-label="1"')

def badge(cx, cy, n, color=NAVY):
    add(f'<g data-icon="badge{n}"><circle cx="{cx}" cy="{cy}" r="16" fill="{color}"/>'
        f'<text x="{cx}" y="{cy + 7}" font-size="19" font-weight="800" fill="#fff" text-anchor="middle" data-badge="1">{n}</text></g>')

def pill(x, y, s, fill, color, size=20, w=None, h=42):
    w = w or int(len(s) * size * 0.58 + 40)
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}" fill="{fill}" data-kind="pill"/>')
    text(x + w / 2, y + h / 2 + size * 0.36, s, size, 800, color, "middle", 'data-nostroke="1"')
    return w

def check(cx, cy):
    add(f'<g data-icon="check"><circle cx="{cx}" cy="{cy}" r="14" fill="{GREEN}"/><path d="M{cx - 7},{cy} l5,5 l9,-10" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/></g>')

# ================= title =================
add(f'<text x="60" y="66" font-size="54" font-weight="800"><tspan fill="{NAVY}">Reefer Dispatch Agent</tspan><tspan fill="{TEAL}"> — Agentic AI on AWS</tspan></text>')
text(60, 110, "A dispatcher asks in plain English; the agent queries the fleet database, checks live weather, cites the SOP — and logs every step", 26, 500, MUTED)

# ================= BEFORE =================
box(40, 150, 1720, 330, "#FCA5A5", "#FFF1F2", rx=18, sw=2, kind="before")
pill(70, 172, "BEFORE", RED, "#fff", 20, 130)
text(222, 201, "Every incident was stitched together by hand across three systems — and nothing recorded what was checked.", 22, 700, "#7F1D1D")
node("users", 150, 290, 80, 80, "Dispatcher", ("night shift",))
cards = (("db", "SQL dashboards", "cryptic legacy columns"), ("docs", "SOP binders & PDFs", "which version is current?"),
         ("internet", "Weather website", "per corridor, by hand"), ("phone", "Phone and email", "escalation from memory"))
for i, (nm, t, s) in enumerate(cards):
    x = 330 + i * 368
    box(x, 236, 310, 160, "#FECACA", "#ffffff", rx=14, sw=2, kind=f"card{i}")
    node(nm, x + 155, 284, 64, 64, t, (s,), 20, 16)
flow("M198,290 H326", RED); label(262, 276, "asks")
for x0 in (644, 1012, 1380):
    flow(f"M{x0},290 H{x0 + 50}", RED)
pill(330, 418, "⚠  3 systems · 3 skills · minutes per shipment · no audit trail · SOP changes missed", "#FEE2E2", "#991B1B", 18, 1100, 42)

# ================= NOW =================
box(40, 510, 1720, 1318, "#86EFAC", "#F0FDF4", rx=18, sw=2, kind="now")
pill(70, 532, "NOW", GREEN, "#fff", 20, 100)
text(192, 561, "One conversation. The agent queries, checks and cites — and the database, not the prompt, decides what it may touch.", 22, 700, "#14532D")
image("robot", 1630, 520, 104, 104)

# --- AWS Cloud boundary (one box; Region / VPC / subnet named in the label) ---
CX0, CX1 = 320, 1310
box(CX0, 640, CX1 - CX0, 1065, CLOUD, dash="12 8", rx=18, sw=3, kind="cloud")
image("aws", CX0 + 16, 650, 56, 38); text(CX0 + 84, 678, "AWS Cloud", 22, 700, CLOUD)
text(CX0 + 216, 678, "· Region · VPC · public subnet · two EC2 instances, one security group each", 18, 500, MUTED)

# --- Panel A: app node ---
AX0, AX1, AY0, AY1 = 350, 1280, 710, 1330
panel(AX0, AY0, AX1 - AX0, AY1 - AY0, "#EDE9FE", "#FAF5FF", PURPLE, "App node — EC2 instance", "#4C1D95", None, "app", 52, "ec2")
text(AX1 - 20, AY0 + 34, "app-sg: 8501 public · 22 from my IP · Ubuntu 24.04 · systemd", 18, 500, "#6D28D9", "end")
SX, AGX = 455, 740
node("streamlit", SX, 940, 120, 67, "Streamlit console", ("chat + audit pages",));     badge(SX, 878, 1)
node("langgraph", AGX, 940, 150, 82, "LangGraph ReAct agent", ("reason → tool → reason", "memory per thread")); badge(596, 1004, 2)
# tools sub-panel
TX0, TX1, TY0, TY1 = 900, 1260, 820, 1310
panel(TX0, TY0, TX1 - TX0, TY1 - TY0, "#F3E8FF", "#FBF7FF", "#A78BFA", "@tool functions", "#5B21B6", 3, "tools", 48)
TX = (TX0 + TX1) // 2
for cy, name in ((940, "search_compliance_sop"), (1090, "get_live_corridor_conditions"), (1240, "query_telemetry_database")):
    node("python", TX, cy, 56, 56, name, (), 18)

# --- Panel B: db node ---
BX0, BX1, BY0, BY1 = 350, 1280, 1380, 1665
panel(BX0, BY0, BX1 - BX0, BY1 - BY0, "#CCFBF1", "#F0FDFA", TEAL, "DB node — EC2 instance", "#115E59", 5, "dbnode", 52, "ec2")
text(BX1 - 20, BY0 + 34, "db-sg: 1433 only from app-sg · 22 from my IP", 18, 500, "#0F766E", "end")
node("db", 470, 1520, 84, 84, "agent_audit_log", ("INSERT only · every step",), 20, 16)
node("mssql", 700, 1520, 84, 84, "SQL Server 2022", ("legacy telemetry · 32k rows",), 20, 16)
node("docker", 920, 1520, 84, 84, "Docker", ("volume mssql_data",), 20, 16)
node("lock", 1130, 1520, 84, 84, "user_FDRO", ("SELECT vw_active_fleet only", "DENY on all of dbo"), 20, 16)

# --- outside AWS: left ---
node("users", 150, 940, 96, 96, "Dispatcher", ("web browser",), 22)
node("github", 150, 1380, 72, 72, "GitHub repo", (), 20)
node("gha", 150, 1560, 72, 72, "GitHub Actions", ("workflow_dispatch",), 20); badge(222, 1524, 6)

# --- outside AWS: right ---
RX = 1500
node("ml", RX, 782, 80, 80, "Reasoner LLM", ("DeepSeek · OpenAI · Ollama",), 22);   badge(1430, 748, 4)
node("pinecone", RX, 940, 88, 88, "Pinecone", ("serverless vector index",), 22)
node("openmeteo", RX, 1090, 88, 88, "Open-Meteo API", ("live corridor weather",), 22)

# --- flows ---
flow(f"M206,940 H{SX - 64}", NAVY);                            label(266, 926, "HTTPS :8501")
flow(f"M{SX + 64},940 H{AGX - 79}", NAVY);                     label(588, 918, "chat + events")
flow(f"M{AGX},895 V782 H{RX - 44}", PURPLE);                   label(1370, 768, "LLM call")
flow(f"M{AGX + 79},940 H{TX0 - 4}", PURPLE);                   label(857, 918, "tool calls")
flow(f"M{TX1 + 4},940 H{RX - 48}", TEAL);                      label(1370, 968, "SOP, k=2")
flow(f"M{TX1 + 4},1090 H{RX - 48}", TEAL);                     label(1370, 1118, "weather")
flow(f"M{TX},{TY1 + 4} V{BY0 - 4}", TEAL);                     label(TX - 14, 1361, "T-SQL :1433 as user_FDRO", "end")
flow(f"M{SX},1050 V{BY0 - 4}", TEAL);                          label(SX + 14, 1361, "audit INSERT", "start")
flow("M150,1462 V1520", GREY, kind="control");                 label(162, 1496, "push", "start")
flow(f"M186,1560 H250 V1190 H{AX0 - 4}", GREY, kind="control"); label(242, 1320, "SSH deploy", "end")

# --- key points strip ---
box(70, 1730, 1660, 76, "#86EFAC", "#DCFCE7", rx=14, sw=1.5, kind="keys")
text(90, 1776, "Key improvements", 20, 800, "#14532D")
items = ("Plain-English questions", "Cited SOP answers", "Least privilege in DB", "Every step audited", "Local ⇄ cloud switch")
for i, s_ in enumerate(items):
    x = 340 + i * 280
    check(x, 1768); text(x + 22, 1774, s_, 16, 700, "#14532D")

# ================= legend + credit =================
add(f'<path d="M60,1868 H130" class="flow" stroke="{TEAL}"/><path d="M60,1868 H130" class="line" stroke="{TEAL}"/>')
text(146, 1874, "data flow", 16, 600, MUTED)
add(f'<path d="M270,1868 H340" class="ctrl" stroke="{GREY}"/>')
text(356, 1874, "control / deployment", 16, 600, MUTED)
text(1740, 1874, "Chinmayee Pradhan · 2026 · github.com/chinmayee19feb/Project-Reefer-Dispatch-Agent-AWS", 16, 600, MUTED, "end")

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
