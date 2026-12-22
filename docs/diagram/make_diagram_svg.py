#!/usr/bin/env python3
"""Reefer Dispatch Agent — animated architecture diagram: legacy vs AI-powered, deployed on AWS.

Hand-placed SVG inside an HTML page (viewBox 1800 wide). Left panel: the legacy set-up. Right panel:
the tutorial's components in the tutorial's order (① fleet database → ② AI agent → ③ vector RAG,
④ weather API, ⑤ audit trail, ⑥ deployment), drawn the way AWS diagrams are drawn: everything that
runs in AWS sits inside AWS Cloud → Region → VPC (public subnet) → two EC2 instances, each in its
own named security-group frame; the Internet gateway sits on the question's path; the dispatcher,
the data export, CI/CD and the external SaaS (LLM API, Open-Meteo, vector index) sit outside.
Official icons (AWS icons from the `diagrams` package, product logos and the user's own icons in
./icons), the component name under every icon, every arrow straight and labelled, data flows
animated, deployment dashed. No ports, addresses or security-group rules with numbers.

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
W, H = 1800, 1920
REGION = "eu-west-1"

# ---------- palette ----------
NAVY, TEAL, PURPLE, GREY, INK, MUTED = "#1E3A8A", "#0D9488", "#7C3AED", "#64748B", "#0F172A", "#475569"
SLATE, RED, GREEN, IOT = "#334155", "#DC2626", "#15803D", "#3F8624"
AWS_DARK, AWS_REGION, AWS_VPC, AWS_SG, AWS_EC2 = "#232F3E", "#00A4A6", "#8C4FFF", "#DD3522", "#ED7100"

def b64(path):
    return "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode()

ICON = {
    "ec2": b64(RES / "aws/compute/ec2.png"), "mssql": b64(RES / "onprem/database/mssql.png"),
    "ml": b64(RES / "aws/ml/machine-learning.png"), "gps": b64(RES / "aws/iot/iot-car.png"),
    "sensor": b64(RES / "aws/iot/iot-thermostat.png"), "igw": b64(RES / "aws/network/internet-gateway.png"),
    "vpc": b64(RES / "aws/network/vpc.png"), "csv": b64(RES / "programming/flowchart/document.png"),
    "laptop": b64(RES / "aws/general/client.png"),
    "aws": b64(LOGOS / "aws-logo.png"), "langgraph": b64(LOGOS / "langgraph-mark.png"),
    "gha": b64(LOGOS / "github-actions.png"), "github": b64(LOGOS / "github.png"),
    "robot": b64(LOGOS / "robot-tile.png"), "bot": b64(LOGOS / "bot-tile.png"), "openmeteo": b64(LOGOS / "openmeteo-tile.png"), "streamlit": b64(LOGOS / "streamlit-logo.png"),
    "user": b64(LOGOS / "user-boy.png"), "rag": b64(LOGOS / "rag-mark.png"), "vectordb": b64(LOGOS / "vectordb-tile.png"),
}

parts = []
def add(s): parts.append(s)

def text(x, y, s, size=18, weight=600, fill=INK, anchor="start", extra=""):
    add(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>')

def image(name, x, y, w, h):
    add(f'<image href="{ICON[name]}" x="{x}" y="{y}" width="{w}" height="{h}" data-icon="{name}"/>')

def node(name, cx, cy, w, h, title=None, subs=(), title_size=16, sub_size=16, gap=24):
    """Icon centred at (cx, cy) with its component name under it, then detail lines."""
    image(name, cx - w / 2, cy - h / 2, w, h)
    y = cy + h / 2 + gap
    if title:
        text(cx, y, title, title_size, 700, INK, "middle")
    for s in subs:
        y += sub_size + 6
        text(cx, y, s, sub_size, 500, MUTED, "middle")

def box(x, y, w, h, stroke, fill="none", dash=None, rx=14, sw=2.5, kind="box"):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d} data-kind="{kind}"/>')

def badge(cx, cy, n, color=NAVY, r=15, size=18):
    add(f'<g data-icon="badge{n}"><circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}"/>'
        f'<text x="{cx}" y="{cy + size * 0.36}" font-size="{size}" font-weight="800" fill="#fff" text-anchor="middle" data-badge="1">{n}</text></g>')

def group(x, y, w, h, stroke, label, label_fill, fill="none", dash=None, tile=None, kind="group", sw=2.5, size=16, rx=6, right=False, label_w=0):
    """AWS-style group frame: icon tile + label in the top-left (or top-right) corner."""
    box(x, y, w, h, stroke, fill, dash=dash, rx=rx, sw=sw, kind=kind)
    ty = y + 21 + size * 0.36
    if right:
        tx = x + w - 12
        if tile == "region":
            rx0 = tx - label_w - 38
            add(f'<g data-icon="region"><rect x="{rx0}" y="{y + 7}" width="28" height="28" rx="4" fill="{AWS_REGION}"/>'
                f'<circle cx="{rx0 + 14}" cy="{y + 21}" r="9" fill="none" stroke="#fff" stroke-width="2"/>'
                f'<ellipse cx="{rx0 + 14}" cy="{y + 21}" rx="4" ry="9" fill="none" stroke="#fff" stroke-width="2"/>'
                f'<path d="M{rx0 + 5},{y + 21} H{rx0 + 23}" stroke="#fff" stroke-width="2"/></g>')
        text(tx, ty, label, size, 700, label_fill, "end", 'data-nohalo="1"')
        return
    tx = x + 12
    if tile == "aws":
        image("aws", x + 10, y + 8, 40, 27); tx = x + 58
    elif tile:
        image(tile, x + 10, y + 7, 28, 28); tx = x + 46
    text(tx, ty, label, size, 700, label_fill, "start", 'data-nohalo="1"')

def panel(x, y, w, h, head_fill, body_fill, border, title, title_fill, kind="panel", head_h=36, size=16, rx=12, tile=None, n=None):
    """Box with a coloured header bar; optional EC2/product tile or number badge in the header."""
    box(x, y, w, h, border, body_fill, rx=rx, sw=2, kind=kind)
    add(f'<path d="M{x + rx},{y} H{x + w - rx} a{rx},{rx} 0 0 1 {rx},{rx} V{y + head_h} H{x} V{y + rx} a{rx},{rx} 0 0 1 {rx},-{rx} Z" fill="{head_fill}"/>')
    tx = x + 14
    if tile:
        image(tile, x + 12, y + (head_h - 28) / 2, 28, 28); tx = x + 50
    if n is not None:
        badge(x + 24, y + head_h / 2, n, title_fill, 13, 16); tx = x + 44
    text(tx, y + head_h / 2 + size * 0.36, title, size, 700, title_fill, "start", 'data-nohalo="1"')

def flow(d, color, kind="data"):
    m = f' marker-end="url(#head-{color[1:]})"'
    if kind == "data":
        add(f'<path d="{d}" class="flow" stroke="{color}" data-arrow="data"/>')
        add(f'<path d="{d}" class="line" stroke="{color}"{m} data-arrow="data"/>')
    elif kind == "static":
        add(f'<path d="{d}" class="plain" stroke="{color}"{m} data-arrow="static"/>')
    else:
        add(f'<path d="{d}" class="ctrl" stroke="{color}"{m} data-arrow="control"/>')

def label(x, y, s, anchor="middle", fill=MUTED, size=16):
    text(x, y, s, size, 600, fill, anchor, 'data-label="1"')

def check(cx, cy):
    add(f'<g data-icon="check"><circle cx="{cx}" cy="{cy}" r="14" fill="{GREEN}"/><path d="M{cx - 7},{cy} l5,5 l9,-10" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/></g>')

def bullets(x, y, lines, size=16, step=22, fill=MUTED, weight=500):
    for i, s in enumerate(lines):
        text(x, y + i * step, "•  " + s, size, weight, fill)

def bubble(x, y, w, h, lines, tail=None, fill="#ffffff", stroke="#94A3B8", size=16, kind="bubble", step=None):
    """Speech bubble: rounded rect + tail triangle. tail = 'left' | None."""
    box(x, y, w, h, stroke, fill, rx=12, sw=2, kind=kind)
    if tail == "left":
        add(f'<path d="M{x},{y + h / 2 - 9} L{x - 16},{y + h / 2} L{x},{y + h / 2 + 9} Z" fill="{fill}" stroke="{stroke}" stroke-width="2" stroke-linejoin="round"/>')
        add(f'<path d="M{x + 1},{y + h / 2 - 8} V{y + h / 2 + 8}" stroke="{fill}" stroke-width="3"/>')
    step = step or size + 8
    y0 = y + (h - step * (len(lines) - 1)) / 2 + size * 0.36
    for i, s in enumerate(lines):
        text(x + w / 2, y0 + i * step, s, size, 600, INK, "middle")

# ---------- hand-drawn glyphs (grouped as icons so the overlap check treats them as such) ----------
def glyph_route(cx, cy, s):
    k = s / 100
    g = [f'<g data-icon="route" transform="translate({cx - s / 2},{cy - s / 2}) scale({k})" fill="none" stroke="{IOT}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round">',
         '<rect x="16" y="16" width="68" height="68" rx="6"/>']
    for p in (30, 42, 54, 66):
        g.append(f'<path d="M{p},4 V16 M{p},84 V96 M4,{p} H16 M84,{p} H96"/>')
    g.append('<path d="M30,66 C30,46 50,58 50,44 C50,32 66,38 68,30"/>')
    g.append('<circle cx="30" cy="68" r="6" fill="#fff"/><circle cx="69" cy="30" r="6" fill="#fff"/></g>')
    add("".join(g))

def glyph_dashboard(cx, cy, s):
    k = s / 100
    add(f'<g data-icon="dashboard" transform="translate({cx - s / 2},{cy - s / 2}) scale({k})" stroke-linecap="round" stroke-linejoin="round">'
        f'<rect x="8" y="12" width="84" height="60" rx="6" fill="#fff" stroke="{SLATE}" stroke-width="6"/>'
        f'<path d="M50,72 V88 M32,88 H68" fill="none" stroke="{SLATE}" stroke-width="6"/>'
        f'<rect x="22" y="44" width="12" height="18" rx="2" fill="{GREY}"/><rect x="44" y="30" width="12" height="32" rx="2" fill="{NAVY}"/>'
        f'<rect x="66" y="38" width="12" height="24" rx="2" fill="{TEAL}"/></g>')

def glyph_audit(cx, cy, s, color=NAVY):
    k = s / 100
    add(f'<g data-icon="audit" transform="translate({cx - s / 2},{cy - s / 2}) scale({k})" fill="#fff" stroke="{color}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M14,6 H58 L78,26 V94 H14 Z"/><path d="M58,6 V26 H78" fill="none"/>'
        '<path d="M26,40 H60 M26,54 H48 M26,68 H42" fill="none"/>'
        f'<circle cx="68" cy="68" r="14" fill="#fff"/><path d="M78,78 L94,94" fill="none" stroke-width="8"/></g>')

def warn(cx, cy):
    add(f'<g data-icon="warn"><circle cx="{cx}" cy="{cy}" r="15" fill="{RED}"/>'
        f'<text x="{cx}" y="{cy + 7}" font-size="20" font-weight="800" fill="#fff" text-anchor="middle" data-badge="1">!</text></g>')

# ================= title =================
add(f'<text x="30" y="80" font-size="48" font-weight="800"><tspan fill="{NAVY}">Reefer Dispatch Agent</tspan><tspan fill="{TEAL}"> — legacy vs AI-powered, on AWS</tspan></text>')

# ================= 1. LEGACY (compact strip) =================
panel(30, 128, 1740, 282, SLATE, "#F8FAFC", "#94A3B8", "1. Legacy system (traditional set-up)", "#ffffff", "legacy", 54, 26, 16)
box(55, 198, 600, 196, "#94A3B8", "#ffffff", dash="7 5", rx=12, sw=2, kind="fleet")
text(70, 224, "Fleet data — manual CSV exports", 17, 700, INK)
for i, (ic, t, sub) in enumerate((("gps", "GPS data", "lat / lon · route · time"), ("sensor", "Truck sensors", "temp °C · cargo"), ("route", "Route data", "delay · port · risk"))):
    x = 70 + i * 195; y = 238
    box(x, y, 180, 120, "#CBD5E1", "#F8FAFC", rx=10, sw=1.5, kind=f"card{i}")
    if ic == "route": glyph_route(x + 90, y + 34, 52)
    else: image(ic, x + 64, y + 8, 52, 52)
    text(x + 90, y + 82, t, 17, 700, INK, "middle"); text(x + 90, y + 104, sub, 16, 500, MUTED, "middle")
flow("M659,300 H721", GREY, "static"); label(690, 276, "load")
node("mssql", 760, 300, 72, 72, "SQL Server", ("legacy DB",), 18, 16)
flow("M800,300 H852", GREY, "static"); label(826, 276, "SQL")
glyph_dashboard(890, 300, 72)
text(890, 360, "Dashboard", 18, 700, INK, "middle"); text(890, 382, "static reports", 16, 500, MUTED, "middle")
flow("M930,300 H982", GREY, "static"); label(950, 276, "views")
node("user", 1020, 296, 80, 80, "Dispatcher", (), 18)
add('<circle cx="1064" cy="272" r="3" fill="#fff" stroke="#94A3B8" stroke-width="2"/><circle cx="1074" cy="260" r="5" fill="#fff" stroke="#94A3B8" stroke-width="2"/>')
bubble(1088, 212, 212, 96, ("Where are my reefers?", "Any spoilage risk?", "Let me check…"), None, "#ffffff", "#94A3B8", 16, "thought")
box(1320, 198, 430, 196, "#FCA5A5", "#FFE4E6", rx=12, sw=2, kind="limits")
warn(1348, 230); text(1370, 237, "Limitations", 20, 800, "#991B1B")
bullets(1340, 272, ("manual queries", "static dashboards", "no weather / port data"), 16, 26, "#7F1D1D", 600)
bullets(1555, 272, ("no SOP access", "no audit trail", "does not scale"), 16, 26, "#7F1D1D", 600)

# ================= 2. AI-POWERED, ON AWS (full width) =================
PY1 = 1756
panel(30, 430, 1740, PY1 - 430, NAVY, "#F3F7FF", "#93C5FD", "2. AI-powered architecture (deployed on AWS)", "#ffffff", "ai", 64, 32, 16)
text(900, 528, "An autonomous agent that reasons, calls tools and returns cited, actionable answers — with every step logged.", 22, 500, MUTED, "middle")

# --- user (outside AWS, top) ---
panel(730, 550, 1020, 178, "#E0E7FF", "#F5F7FF", "#A5B4FC", "User (natural language)", "#312E81", "userbox", 40, 20)
node("user", 800, 644, 96, 96, "Dispatcher", (), 18, 16, 26)
bubble(870, 604, 860, 80, ("Shipments near Los Angeles running warm —", "what does the SOP say I should do?"), "left", "#ffffff", "#A5B4FC", 18, "qbubble", 26)

# --- data sources (outside AWS, left) ---
panel(50, 776, 220, 560, "#DCFCE7", "#F0FDF4", "#86EFAC", "Data sources", "#14532D", "sources", 40, 20)
node("csv", 160, 864, 72, 72, "CSV export", ("loaded by script",), 18, 17, 28)
for i, (ic, t, sub) in enumerate((("gps", "GPS data", "lat / lon · time"), ("sensor", "Truck sensors", "temp · cargo"), ("route", "Route data", "delay · risk"))):
    y = 970 + i * 122
    box(56, y, 208, 116, "#86EFAC", "#ffffff", rx=10, sw=1.5, kind=f"mini{i}")
    if ic == "route": glyph_route(160, y + 36, 60)
    else: image(ic, 130, y + 6, 60, 60)
    text(160, y + 90, t, 18, 700, INK, "middle"); text(160, y + 110, sub, 16, 500, MUTED, "middle")

# --- AWS Cloud / Region → VPC (public subnet) → two EC2 instances in their security groups ---
group(340, 776, 1000, 728, AWS_DARK, "AWS Cloud  ·  Region " + REGION, AWS_DARK, tile="aws", kind="cloud", sw=2.5, size=20)
group(360, 818, 960, 670, AWS_VPC, "VPC · public subnet", "#6D28D9", fill="#FAF8FF", tile="vpc", kind="vpc", sw=2.5, size=20)
node("igw", 1180, 890, 80, 80, "Internet gateway", (), 18, 16, 24)
group(376, 982, 280, 490, AWS_SG, "Security group db-sg", "#B91C1C", dash="6 5", kind="sg1", sw=2, size=18)
group(730, 982, 574, 490, AWS_SG, "Security group app-sg", "#B91C1C", dash="6 5", kind="sg2", sw=2, size=18)

# DB node — EC2: ① SQL Server (+ ⑤ the audit table inside it)
panel(392, 1026, 248, 430, "#FFEDD5", "#FFFBF5", AWS_EC2, "DB node · EC2", "#9A3412", "dbnode", 48, 22, 12, "ec2")
badge(419, 1106, 1, NAVY); text(442, 1113, "Fleet database", 20, 700, NAVY)
node("mssql", 516, 1200, 96, 96, "SQL Server 2022", ("vw_active_fleet",), 18, 17, 28)
panel(404, 1310, 224, 136, "#E2E8F0", "#F8FAFC", "#94A3B8", "Audit trail", "#1E293B", "audit", 40, 20, 10, None, 5)
glyph_audit(516, 1384, 56); text(516, 1438, "agent_audit_log", 18, 700, INK, "middle")

# App node — EC2: ② AI Agent (Orchestrator) with the Streamlit chat UI
panel(746, 1026, 542, 430, "#FFEDD5", "#FFFBF5", AWS_EC2, "App node — EC2", "#9A3412", "appnode", 48, 22, 12, "ec2")
panel(758, 1086, 518, 344, "#EDE9FE", "#FAF5FF", "#A78BFA", "AI Agent (Orchestrator)", "#4C1D95", "agent", 44, 20, 10, None, 2)
node("robot", 840, 1200, 96, 96, "Agent", (), 18, 16, 28)
node("langgraph", 1010, 1200, 160, 90, "LangGraph", (), 18, 16, 31)
node("streamlit", 1186, 1200, 160, 90, "Streamlit chat UI", (), 18, 16, 31)
bullets(772, 1324, ("understands the question", "plans & reasons (ReAct)", "calls tools: SQL, APIs, RAG"), 18, 30)
bullets(1030, 1324, ("gives actionable insights", "memory per thread"), 18, 30)

# --- external services (outside AWS, right) ---
panel(1430, 1106, 320, 170, "#F1F5F9", "#F8FAFC", "#CBD5E1", "LLM API", "#1E293B", "llm", 40, 20)
node("ml", 1500, 1200, 80, 80, "DeepSeek API", (), 18, 16, 28)
text(1574, 1194, "reasoning model", 18, 500, MUTED); text(1574, 1220, "called via API", 18, 500, MUTED)
panel(1430, 1286, 320, 170, "#FEE2E2", "#FFF5F5", "#FCA5A5", "Weather API", "#991B1B", "weather", 40, 20, 12, None, 4)
node("openmeteo", 1500, 1366, 80, 80, "Open-Meteo", (), 18, 16, 28)
for j, s_ in enumerate(("live weather data", "heat waves", "temperature alerts")):
    text(1574, 1340 + j * 26, s_, 18, 500, MUTED)

# --- bottom row (outside AWS): deployment, vector RAG, end user output ---
panel(50, 1554, 640, 180, "#E0E7FF", "#EEF2FF", "#A5B4FC", "Deployment (AWS + CI/CD)", "#312E81", "deploy", 40, 20, 12, None, 6)
node("github", 125, 1640, 72, 72, "Code push", ("to GitHub",), 18, 17, 26)
flow("M165,1640 H245", GREY, "control"); label(205, 1614, "push", size=18)
node("gha", 285, 1640, 72, 72, "GitHub Actions", ("CI/CD pipeline",), 18, 17, 26)
flow("M325,1640 H405", GREY, "control"); label(365, 1614, "deploy", size=18)
node("ec2", 445, 1640, 72, 72, "Deploy to", ("AWS EC2",), 18, 17, 26)
flow("M485,1640 H565", GREY, "control"); label(525, 1614, "serves", size=18)
node("laptop", 605, 1640, 72, 72, "Live application", ("via browser",), 18, 17, 26)

panel(710, 1554, 470, 180, "#FEF3C7", "#FFFBEB", "#FCD34D", "Vector RAG (company knowledge)", "#78350F", "rag", 40, 20, 12, None, 3)
node("rag", 782, 1648, 80, 80, "SOPs", (), 18, 16, 26)
for j, s_ in enumerate(("company SOPs", "compliance rules", "safety guidelines", "best practices")):
    text(850, 1624 + j * 26, "•  " + s_, 18, 500, MUTED)
node("vectordb", 1100, 1648, 63, 80, "Vector DB", (), 18, 16, 26)

panel(1200, 1554, 550, 180, "#DCFCE7", "#F0FDF4", "#86EFAC", "End User Output", "#14532D", "output", 40, 20)
node("bot", 1252, 1652, 78, 100, "Assistant", (), 18, 16, 24)
bubble(1308, 1604, 432, 100, ("2 shipments near LA are above the", "4 °C SOP limit in a heat wave.", "Restart cooling; escalate to Tier 2."), "left", "#ffffff", "#86EFAC", 18, "answer", 27)

# --- flows (all straight) ---
flow("M1180,732 V846", PURPLE);   label(1192, 757, "question", "start", size=18)
flow("M1180,968 V1022", PURPLE);  label(1192, 1008, "HTTPS", "start", size=18)
flow("M284,1200 H388", TEAL);     label(305, 1174, "ingest", size=18)
flow("M644,1200 H742", NAVY);     label(693, 1174, "T-SQL", size=18)
flow("M742,1384 H644", NAVY);     label(693, 1358, "audit", size=18)
flow("M1292,1200 H1426", NAVY);   label(1385, 1174, "LLM call", size=18)
flow("M1292,1366 H1426", NAVY);   label(1385, 1340, "weather", size=18)
flow("M950,1434 V1550", NAVY);    label(962, 1529, "SOP k=2", "start", size=18)
flow("M1240,1434 V1550", PURPLE); label(1252, 1529, "answer", "start", size=18)

# ================= key improvements =================
box(30, 1781, 1740, 110, "#86EFAC", "#F0FDF4", rx=14, sw=1.5, kind="keys")
text(56, 1818, "Key improvements with the agentic approach", 24, 800, "#14532D")
items = (("Natural-language", "interface"), ("Real-time insight", "with external data"), ("Compliance-aware", "answers via RAG"),
         ("Autonomous reasoning", "and decision support"), ("Full audit trail for", "trust and transparency"), ("Automated deployment", "with CI/CD"))
for i, (a, b) in enumerate(items):
    x = 60 + i * 288
    check(x + 14, 1858); text(x + 38, 1854, a, 18, 700, "#14532D"); text(x + 38, 1878, b, 18, 500, "#14532D")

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
  .plain{{fill:none;stroke-width:3;stroke-linejoin:round}}
  .ctrl{{fill:none;stroke-width:3;stroke-dasharray:10 8;stroke-linejoin:round}}
  text{{paint-order:stroke;stroke:#ffffff;stroke-width:4px;stroke-linejoin:round}}
  text[data-badge],text[data-nohalo]{{stroke:none}}
</style></head>
<body><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<defs>{markers}</defs>
<rect width="{W}" height="{H}" fill="#ffffff"/>
{chr(10).join(parts)}
</svg></body></html>"""
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(html)
print(f"wrote {OUT} ({len(html)//1024} KB)")
