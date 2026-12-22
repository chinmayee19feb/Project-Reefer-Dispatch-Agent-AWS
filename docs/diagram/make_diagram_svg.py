#!/usr/bin/env python3
"""Reefer Dispatch Agent — animated AWS-style architecture diagram (BEFORE / NOW).

Hand-placed SVG inside an HTML page (viewBox 1800 wide), official icons from the
`diagrams` package embedded as base64, Poppins from Google Fonts, data flows animated
with CSS flowing dots, control flows dashed. Group hierarchy follows the AWS
architecture-diagram convention: AWS Cloud > Region > VPC > Availability Zone >
Public subnet > Security group, each with its corner icon.

Usage: python3 make_diagram_svg.py [output.html]
       python3 check_overlap.py architecture.html      # must report 0 issues
       python3 render_gif.py architecture.html ../architecture.gif 1500 11 25
"""
import base64, sys
from pathlib import Path

RES = next(Path("/usr/local/lib").glob("python3*/dist-packages/resources"))
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "architecture.html"
W, H = 1800, 1750

# ---------- palette (AWS group colours + the LinkedIn house style) ----------
NAVY, TEAL, PURPLE, GREY, INK, MUTED = "#1E3A8A", "#0D9488", "#7C3AED", "#64748B", "#0F172A", "#475569"
CLOUD, REGION, VPC, AZ, SUBNET, SG = "#232F3E", "#0E7490", "#8C4FFF", "#2563EB", "#1E8900", "#DD344C"
RED = "#DC2626"

def b64(rel):
    return "data:image/png;base64," + base64.b64encode((RES / rel).read_bytes()).decode()

ICON = {
    "users": b64("aws/general/users.png"), "ec2": b64("aws/compute/ec2-instance.png"),
    "vpc": b64("aws/network/vpc.png"), "client": b64("aws/general/client.png"),
    "python": b64("programming/language/python.png"), "mssql": b64("onprem/database/mssql.png"),
    "db": b64("aws/general/generic-database.png"), "lock": b64("aws/general/ssl-padlock.png"),
    "ml": b64("aws/ml/machine-learning.png"), "storage": b64("generic/storage/storage.png"),
    "internet": b64("aws/general/internet-alt1.png"), "gha": b64("onprem/ci/github-actions.png"),
    "docker": b64("onprem/container/docker.png"), "docs": b64("programming/flowchart/multiple-documents.png"),
    "phone": b64("aws/general/mobile-client.png"),
}

parts = []
def add(s): parts.append(s)

def text(x, y, s, size=18, weight=600, fill=INK, anchor="start", extra=""):
    add(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>')

def icon(name, x, y, size):
    add(f'<image href="{ICON[name]}" x="{x}" y="{y}" width="{size}" height="{size}" data-icon="{name}"/>')

def service(name, x, y, size, title, sub, title_size=20, title_fill=INK, sub_fill=MUTED):
    """Icon with the name to its RIGHT (never below), subtitle under the name."""
    icon(name, x, y - size / 2, size)
    tx = x + size + 14
    text(tx, y - 4, title, title_size, 700, title_fill)
    if sub: text(tx, y + 18, sub, 16, 500, sub_fill)

def actor(name, cx, y, size, title, sub):
    """A person/actor: icon with the label centred BELOW (AWS convention for users)."""
    icon(name, cx - size / 2, y, size)
    text(cx, y + size + 22, title, 18, 700, INK, "middle")
    text(cx, y + size + 42, sub, 16, 500, MUTED, "middle")

def box(x, y, w, h, stroke, fill="none", dash=None, rx=12, sw=2.5, kind="box"):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d} data-kind="{kind}"/>')

def group_label(x, y, title, color, glyph):
    """AWS-style group header: small corner glyph + bold title. (x,y) = top-left of the box."""
    g = {
        "cloud": f'<path d="M7 17a4.5 4.5 0 0 1 .6-9A6 6 0 0 1 19 7.5 4 4 0 0 1 18.5 17Z" fill="none" stroke="{color}" stroke-width="2.2" stroke-linejoin="round"/>',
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
box(40, 150, 1720, 290, "#FCA5A5", "#FFF1F2", rx=18, sw=2, kind="before")
pill(70, 172, "BEFORE", "#DC2626", "#fff", 20, 130)
text(222, 200, "Every incident was stitched together by hand across three systems — and nothing recorded what was checked.", 22, 700, "#7F1D1D")
actor("users", 150, 250, 64, "Dispatcher", "night shift")
for i, (nm, t, s) in enumerate((("db", "SQL dashboards", "cryptic legacy columns"), ("docs", "SOP binders & PDFs", "which version is current?"),
                                 ("internet", "Weather website", "per corridor, by hand"), ("phone", "Phone and email", "escalation from memory"))):
    x = 330 + i * 368
    box(x, 232, 310, 100, "#FECACA", "#ffffff", rx=14, sw=2, kind=f"card{i}")
    service(nm, x + 20, 282, 56, t, s)
flow("M190,282 H326", RED);   label(258, 268, "asks")
flow("M644,282 H694", RED)
flow("M1012,282 H1062", RED)
flow("M1380,282 H1430", RED)
pill(330, 372, "⚠  3 systems · 3 skills · minutes per shipment · no audit trail · SOP changes missed", "#FEE2E2", "#991B1B", 18, 1100, 40)

# ================= NOW =================
box(40, 470, 1720, 1210, "#86EFAC", "#F0FDF4", rx=18, sw=2, kind="now")
pill(70, 492, "NOW", "#15803D", "#fff", 20, 100)
text(192, 520, "One conversation. The agent queries, checks and cites — and the database, not the prompt, decides what it may touch.", 22, 700, "#14532D")

# --- AWS group staircase: Cloud > Region > VPC > AZ > Public subnet > Security groups ---
CX0, CX1 = 300, 1310
box(CX0, 560, CX1 - CX0, 1030, CLOUD, dash="12 8", rx=16, sw=3, kind="cloud");               group_label(CX0, 560, "AWS Cloud", CLOUD, "cloud")
box(CX0 + 22, 606, CX1 - CX0 - 44, 964, REGION, dash="10 7", rx=14, sw=2.5, kind="region");  group_label(CX0 + 22, 606, "Region", REGION, "flag")
box(CX0 + 44, 652, CX1 - CX0 - 88, 898, VPC, rx=14, sw=2.5, kind="vpc")
icon("vpc", CX0 + 54, 658, 26);                                                            text(CX0 + 86, 680, "VPC", 20, 700, VPC)
box(CX0 + 66, 698, CX1 - CX0 - 132, 832, AZ, dash="8 7", rx=12, sw=2.2, kind="az");          group_label(CX0 + 66, 698, "Availability Zone", AZ, "az")
box(CX0 + 88, 744, CX1 - CX0 - 176, 766, SUBNET, "#F4FBF2", rx=12, sw=2.2, kind="subnet");   group_label(CX0 + 88, 744, "Public subnet", SUBNET, "lockopen")

# --- app-sg ---
AX0, AX1 = CX0 + 110, CX1 - 110          # 410 .. 1200
box(AX0, 790, AX1 - AX0, 406, SG, "#FFF7F7", dash="7 6", rx=10, sw=2.2, kind="app-sg")
group_label(AX0, 790, "Security group  app-sg · 8501 public · 22 from my IP", SG, "shield")
icon("ec2", AX0 + 20, 830, 44)
text(AX0 + 76, 850, "App node — EC2 instance", 22, 700, INK)
text(AX0 + 76, 872, "Ubuntu 24.04 · Python 3.12 venv · systemd", 16, 500, MUTED)
# agent (top row), tools column (right), Streamlit console (bottom row)
add(f'<g transform="translate({AX0 + 30},930)" data-icon="agent">'
    f'<rect x="0" y="0" width="52" height="52" rx="12" fill="#ede9fe"/>'
    f'<circle cx="16" cy="26" r="8" fill="{PURPLE}"/><circle cx="36" cy="26" r="8" fill="{TEAL}"/>'
    f'<path d="M16 18 Q26 6 36 18" fill="none" stroke="{PURPLE}" stroke-width="3"/><path d="M36 34 Q26 46 16 34" fill="none" stroke="{TEAL}" stroke-width="3"/>'
    f'<path d="M33 14 L37 19 L31 20 Z" fill="{PURPLE}"/><path d="M19 38 L15 33 L21 32 Z" fill="{TEAL}"/></g>')
text(AX0 + 96, 954, "LangGraph ReAct agent", 20, 700, INK)
text(AX0 + 96, 976, "reason → tool → reason · memory per thread", 16, 500, MUTED)
TX = AX0 + 470                            # tools column
for y, name in ((1020, "search_compliance_sop"), (1080, "get_live_corridor_conditions"), (1140, "query_telemetry_database")):
    icon("python", TX, y - 18, 36)
    text(TX + 48, y + 6, name, 16, 700, INK)
service("client", AX0 + 30, 1130, 52, "Streamlit console", "chat page · audit page")

# --- db-sg ---
box(AX0, 1250, AX1 - AX0, 250, SG, "#FFF7F7", dash="7 6", rx=10, sw=2.2, kind="db-sg")
group_label(AX0, 1250, "Security group  db-sg · 1433 only from app-sg · 22 from my IP", SG, "shield")
icon("ec2", AX0 + 20, 1290, 44)
text(AX0 + 76, 1310, "DB node — EC2 instance", 22, 700, INK)
text(AX0 + 76, 1332, "the database port is never reachable from the internet", 16, 500, MUTED)
service("mssql", AX0 + 30, 1398, 52, "SQL Server 2022", "legacy telemetry · 32k rows")
service("docker", AX0 + 30, 1462, 40, "Docker", "volume mssql_data", 18)
service("db", AX0 + 400, 1398, 52, "agent_audit_log", "FDE_views · INSERT only")
icon("lock", AX0 + 400, 1432, 28); text(AX0 + 440, 1454, "vw_active_fleet — SELECT only", 16, 600, INK)
icon("lock", AX0 + 400, 1462, 28); text(AX0 + 440, 1484, "tbl_sc_fleet_history + all of dbo — DENY", 16, 600, INK)

# --- outside AWS: left actors, right services ---
actor("users", 150, 1098, 64, "Dispatcher", "web browser")
actor("gha", 150, 1290, 64, "GitHub Actions", "workflow_dispatch")
service("ml", 1410, 904, 48, "Reasoner LLM", "DeepSeek · OpenAI · Ollama")
service("storage", 1410, 1020, 48, "Pinecone", "serverless vector index")
service("internet", 1410, 1080, 48, "Open-Meteo API", "live corridor weather")

# --- flows ---
flow(f"M190,1130 H{AX0 + 26}", NAVY);                            label(250, 1116, "HTTPS :8501");          badge(222, 1156, 1)
flow(f"M{AX0 + 42},1100 V988", NAVY);                            label(AX0 + 84, 1048, "chat + events", "start")
flow(f"M{AX0 + 56},926 V904 H1406", PURPLE);                     label(1358, 882, "LLM call");            badge(1322, 930, 2)
flow(f"M{AX0 + 70},986 V1000 H{TX - 40} V1140 H{TX - 4}", PURPLE); label(AX0 + 250, 1024, "tool calls", "start"); badge(TX - 60, 1024, 3)
flow(f"M{TX - 40},1020 H{TX - 4}", PURPLE)
flow(f"M{TX - 40},1080 H{TX - 4}", PURPLE)
flow(f"M{TX + 266},1020 H1406", TEAL);                           label(1358, 998, "SOP, k=2")
flow(f"M{TX + 304},1080 H1406", TEAL);                           label(1358, 1058, "weather")
flow(f"M{TX + 60},1162 V1246", TEAL);                            label(TX + 72, 1232, "T-SQL :1433 as user_FDRO", "start")
flow(f"M{AX0 + 56},1160 V1246", TEAL);                           label(AX0 + 68, 1232, "audit INSERT", "start"); badge(AX0 + 30, 1222, 4)
flow(f"M182,1322 H254 V1182 H{AX0 - 4}", GREY, kind="control");   label(244, 1260, "SSH deploy", "end")

# --- takeaway pills ---
pill(70, 1612, "Agent login user_FDRO: SELECT on one view · INSERT on one audit table · DENY on everything else in dbo", "#DCFCE7", "#14532D", 18, 1000, 40)
pill(1090, 1612, "One .env switch: local Ollama + bge-m3 ⇄ cloud DeepSeek / OpenAI", "#EDE9FE", "#4C1D95", 18, 650, 40)

# ================= legend + credit =================
add(f'<path d="M60,1716 H130" class="flow" stroke="{TEAL}"/><path d="M60,1716 H130" class="line" stroke="{TEAL}"/>')
text(146, 1722, "data flow", 16, 600, MUTED)
add(f'<path d="M270,1716 H340" class="ctrl" stroke="{GREY}"/>')
text(356, 1722, "control / deployment", 16, 600, MUTED)
text(1740, 1722, "Chinmayee Pradhan · 2026 · github.com/chinmayee19feb/Project-Reefer-Dispatch-Agent-AWS", 16, 600, MUTED, "end")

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
