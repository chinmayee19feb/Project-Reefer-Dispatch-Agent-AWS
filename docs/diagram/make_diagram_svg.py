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
W, H = 1800, 1620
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
    "robot": b64(LOGOS / "robot-tile.png"), "openmeteo": b64(LOGOS / "openmeteo-tile.png"), "streamlit": b64(LOGOS / "streamlit-logo.png"),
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

def label(x, y, s, anchor="middle", fill=MUTED):
    text(x, y, s, 16, 600, fill, anchor, 'data-label="1"')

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

# ================= 1. LEGACY =================
LX0, LX1, PY0, PY1 = 30, 630, 125, 1456
panel(LX0, PY0, LX1 - LX0, PY1 - PY0, SLATE, "#F8FAFC", "#94A3B8", "1. Legacy system (traditional set-up)", "#ffffff", "legacy", 64, 28, 18)
text((LX0 + LX1) / 2, 222, "Fleet data analysed by hand, in static dashboards.", 19, 500, MUTED, "middle")

legacy_cards = (("gps", "GPS data", ("position (lat/lon)", "route", "timestamp")),
                ("sensor", "Truck sensors", ("temperature", "cargo condition", "risk class")),
                ("route", "Route telemetry", ("delay probability", "port congestion", "route risk")))
for i, (ic, t, subs) in enumerate(legacy_cards):
    y = 275 + i * 140
    box(55, y, 245, 120, "#94A3B8", "#ffffff", dash="7 5", rx=12, sw=2, kind=f"lcard{i}")
    if ic == "route": glyph_route(94, y + 60, 64)
    else: image(ic, 62, y + 28, 64, 64)
    text(136, y + 40, t, 18, 700, INK)
    bullets(136, y + 66, subs, 16, 22)
    flow(f"M300,{y + 60} H357", GREY, "static"); label(330, y + 36, ("GPS", "temp", "route")[i])

box(361, 285, 110, 365, "#CBD5E1", "#ffffff", rx=12, sw=2, kind="ldb")
node("mssql", 416, 345, 96, 96, "SQL Server", ("legacy DB",), 18, 16)
for j, s_ in enumerate(("GPS history", "sensor data", "route data")):
    text(416, 496 + j * 24, s_, 16, 500, MUTED, "middle")
flow("M475,345 H513", GREY, "static"); label(494, 321, "SQL")
glyph_dashboard(552, 345, 84)
text(552, 412, "Dashboard", 18, 700, INK, "middle"); text(552, 434, "static reports", 16, 500, MUTED, "middle")
flow("M552,450 V550", GREY, "static"); label(540, 506, "views", "end")
node("user", 552, 604, 100, 100, "Dispatcher", (), 18)
add('<circle cx="586" cy="694" r="3" fill="#fff" stroke="#94A3B8" stroke-width="2"/><circle cx="576" cy="705" r="5" fill="#fff" stroke="#94A3B8" stroke-width="2"/>')
bubble(350, 716, 250, 84, ("Where are my reefers?", "Any spoilage risk? Let me", "check the dashboard…"), None, "#ffffff", "#94A3B8", 16, "thought")

box(55, 830, 550, 600, "#FCA5A5", "#FFF1F2", rx=14, sw=2, kind="limits")
warn(85, 868); text(110, 876, "Limitations", 22, 800, "#991B1B")
bullets(80, 936, ("Manual queries and analysis for every question", "Static dashboards — no real-time reasoning",
                  "No external data (weather, port congestion)", "No access to the company SOPs",
                  "No audit trail of who checked what", "Does not scale with the number of questions"), 18, 78, "#7F1D1D", 600)

# ================= 2. AI-POWERED, ON AWS =================
RX0, RX1 = 655, 1770
panel(RX0, PY0, RX1 - RX0, PY1 - PY0, NAVY, "#F3F7FF", "#93C5FD", "2. AI-powered architecture (deployed on AWS)", "#ffffff", "ai", 64, 28, 18)
text((RX0 + RX1) / 2, 222, "An autonomous agent that reasons, calls tools and returns cited, actionable answers — with every step logged.", 19, 500, MUTED, "middle")

# --- user (outside AWS, top right) ---
panel(1190, 250, 560, 160, "#E0E7FF", "#F5F7FF", "#A5B4FC", "User (natural language)", "#312E81", "userbox", 36, 16)
node("user", 1250, 334, 80, 80, "Dispatcher", (), 16, 16, 24)
bubble(1310, 300, 425, 100, ("Shipments near Los Angeles", "running warm — what does the", "SOP say I should do?"), "left", "#ffffff", "#A5B4FC")

# --- data sources (outside AWS, left) ---
panel(675, 460, 140, 530, "#DCFCE7", "#F0FDF4", "#86EFAC", "Data sources", "#14532D", "sources", 36, 16)
node("csv", 745, 540, 60, 60, "CSV export", ("loaded by script",), 16, 16, 24)
mini = (("gps", "GPS data", "lat / lon · time"), ("sensor", "Truck sensors", "temp · cargo"), ("route", "Route data", "delay · risk"))
for i, (ic, t, sub) in enumerate(mini):
    y = 640 + i * 112
    box(681, y, 128, 110, "#86EFAC", "#ffffff", rx=10, sw=1.5, kind=f"mini{i}")
    if ic == "route": glyph_route(745, y + 32, 52)
    else: image(ic, 719, y + 6, 52, 52)
    text(745, y + 82, t, 16, 700, INK, "middle"); text(745, y + 104, sub, 16, 500, MUTED, "middle")
    flow(f"M809,{y + 56} H916", TEAL); label(837, y + 32, ("GPS", "°C", "trip")[i])

# --- AWS Cloud / Region → VPC (public subnet) → two EC2 instances in their security groups ---
group(860, 460, 655, 749, AWS_DARK, "AWS Cloud  ·  Region " + REGION, AWS_DARK, tile="aws", kind="cloud", sw=2.5, size=18)
group(880, 498, 615, 696, AWS_VPC, "VPC · public subnet", "#6D28D9", fill="#FAF8FF", tile="vpc", kind="vpc", sw=2.5)
image("igw", 1217, 536, 56, 56); text(1285, 572, "Internet gateway", 16, 700, INK)
group(905, 626, 210, 553, AWS_SG, "Security group db-sg", "#B91C1C", dash="6 5", kind="sg1", sw=2, right=True)
group(1175, 626, 295, 553, AWS_SG, "Security group app-sg", "#B91C1C", dash="6 5", kind="sg2", sw=2, right=True)

# DB node — EC2: ① SQL Server (+ ⑤ the audit table inside it)
panel(920, 662, 180, 502, "#FFEDD5", "#FFFBF5", AWS_EC2, "DB node · EC2", "#9A3412", "dbnode", 40, 18, 12, "ec2")
badge(947, 730, 1, NAVY); text(970, 736, "Fleet database", 16, 700, NAVY)
node("mssql", 1010, 792, 80, 80, "SQL Server 2022", ("vw_active_fleet",), 16, 16, 24)
panel(932, 938, 156, 166, "#E2E8F0", "#F8FAFC", "#94A3B8", "Audit trail", "#1E293B", "audit", 34, 16, 10, None, 5)
glyph_audit(1010, 1010, 56); text(1010, 1062, "agent_audit_log", 16, 700, INK, "middle"); text(1010, 1084, "every step logged", 16, 500, MUTED, "middle")

# App node — EC2: ② AI Agent (Orchestrator) + Streamlit chat UI
panel(1190, 662, 265, 502, "#FFEDD5", "#FFFBF5", AWS_EC2, "App node — EC2", "#9A3412", "appnode", 40, 18, 12, "ec2")
panel(1200, 712, 247, 404, "#EDE9FE", "#FAF5FF", "#A78BFA", "AI Agent (Orchestrator)", "#4C1D95", "agent", 36, 16, 10, None, 2)
node("robot", 1240, 790, 64, 64, "Agent", (), 16, 16, 24)
node("langgraph", 1340, 790, 100, 56, "LangGraph", (), 16, 16, 28)
bullets(1212, 876, ("understands the question", "plans & reasons (ReAct)", "calls tools: SQL, APIs, RAG", "gives actionable insights", "memory per thread"), 16, 22)
node("streamlit", 1390, 1030, 100, 56, "Streamlit", ("chat UI",), 16, 16, 24)

# --- external services (outside AWS, right) ---
panel(1590, 664, 160, 136, "#F1F5F9", "#F8FAFC", "#CBD5E1", "LLM API", "#1E293B", "llm", 32, 16)
node("ml", 1670, 734, 60, 60, "DeepSeek API", (), 16, 16, 24)
panel(1590, 810, 160, 210, "#FEE2E2", "#FFF5F5", "#FCA5A5", "Weather API", "#991B1B", "weather", 32, 16, 12, None, 4)
node("openmeteo", 1670, 880, 60, 60, "Open-Meteo", (), 16, 16, 24)
for j, s_ in enumerate(("live weather data", "heat waves", "temperature alerts")):
    text(1670, 964 + j * 22, s_, 16, 500, MUTED, "middle")
panel(1590, 1030, 160, 230, "#FEF3C7", "#FFFBEB", "#FCD34D", "Vector RAG", "#78350F", "rag", 32, 16, 12, None, 3)
node("rag", 1628, 1098, 56, 56, "SOPs", (), 16, 16, 24)
node("vectordb", 1706, 1098, 44, 56, "Vector DB", (), 16, 16, 24)
for j, s_ in enumerate(("company SOPs", "compliance rules", "safety guidelines", "best practices")):
    text(1670, 1180 + j * 22, s_, 16, 500, MUTED, "middle")

# --- bottom row (outside AWS): security groups in words, CI/CD, end user output ---
panel(675, 1274, 635, 160, "#E0E7FF", "#EEF2FF", "#A5B4FC", "Deployment (AWS + CI/CD)", "#312E81", "deploy", 36, 16, 12, None, 6)
node("github", 745, 1350, 60, 60, "Code push", ("to GitHub",), 16, 16, 24)
flow("M779,1350 H866", GREY, "control"); label(822, 1326, "push")
node("gha", 900, 1350, 60, 60, "GitHub Actions", ("CI/CD pipeline",), 16, 16, 24)
flow("M934,1350 H1021", GREY, "control"); label(977, 1326, "deploy")
node("ec2", 1055, 1350, 60, 60, "Deploy to", ("AWS EC2",), 16, 16, 24)
flow("M1089,1350 H1176", GREY, "control"); label(1132, 1326, "serves")
node("laptop", 1210, 1350, 60, 60, "Live application", ("via browser",), 16, 16, 24)
flow("M1244,1350 H1346", GREY, "control"); label(1276, 1326, "opens")

panel(1350, 1274, 400, 160, "#DCFCE7", "#F0FDF4", "#86EFAC", "End User Output", "#14532D", "output", 36, 16)
node("laptop", 1392, 1350, 60, 60, "Live app", (), 16, 16, 24)
bubble(1432, 1313, 310, 74, ("2 shipments near LA are above the", "4 °C SOP limit in a heat wave.", "Restart cooling; escalate to Tier 2."), None, "#ffffff", "#86EFAC", 16, "answer", 22)

# --- flows (all straight) ---
flow("M1245,416 V532", PURPLE);  label(1257, 442, "question", "start")
flow("M1245,596 V658", PURPLE);  label(1257, 615, "HTTPS", "start")
flow("M1104,792 H1186", NAVY);   label(1145, 768, "T-SQL")
flow("M1186,1010 H1104", NAVY);  label(1145, 986, "audit")
flow("M1459,734 H1586", NAVY);   label(1551, 710, "LLM call")
flow("M1459,880 H1586", NAVY);   label(1551, 856, "weather")
flow("M1459,1098 H1586", NAVY);  label(1551, 1074, "SOP k=2")
flow("M1390,1118 V1270", PURPLE); label(1402, 1246, "answer", "start")

# ================= key improvements =================
box(30, 1481, 1740, 110, "#86EFAC", "#F0FDF4", rx=14, sw=1.5, kind="keys")
text(56, 1517, "Key improvements with the agentic approach", 22, 800, "#14532D")
items = (("Natural-language", "interface"), ("Real-time insight", "with external data"), ("Compliance-aware", "answers via RAG"),
         ("Autonomous reasoning", "and decision support"), ("Full audit trail for", "trust and transparency"), ("Automated deployment", "with CI/CD"))
for i, (a, b) in enumerate(items):
    x = 60 + i * 288
    check(x + 14, 1557); text(x + 38, 1553, a, 16, 700, "#14532D"); text(x + 38, 1575, b, 16, 500, "#14532D")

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
