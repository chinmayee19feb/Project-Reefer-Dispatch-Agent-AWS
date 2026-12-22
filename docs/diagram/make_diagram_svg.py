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
W, H = 1800, 2020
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
    th = size + 8                                   # tile height scales with the label
    if tile == "aws":
        tw_ = round(th * 1.48); image("aws", x + 10, y + 8, tw_, th); tx = x + 18 + tw_
    elif tile:
        image(tile, x + 10, y + 7, th, th); tx = x + 18 + th
    text(tx, ty, label, size, 700, label_fill, "start", 'data-nohalo="1"')

def panel(x, y, w, h, head_fill, body_fill, border, title, title_fill, kind="panel", head_h=36, size=16, rx=12, tile=None, n=None):
    """Box with a coloured header bar; optional EC2/product tile or number badge in the header."""
    box(x, y, w, h, border, body_fill, rx=rx, sw=2, kind=kind)
    add(f'<path d="M{x + rx},{y} H{x + w - rx} a{rx},{rx} 0 0 1 {rx},{rx} V{y + head_h} H{x} V{y + rx} a{rx},{rx} 0 0 1 {rx},-{rx} Z" fill="{head_fill}"/>')
    tx = x + 14
    th = size + 10                                  # tile / badge scale with the title
    if tile:
        image(tile, x + 12, y + (head_h - th) / 2, th, th); tx = x + 22 + th
    if n is not None:
        r = round(size * 0.64); badge(x + 12 + r, y + head_h / 2, n, title_fill, r, round(size * 0.82)); tx = x + 16 + 2 * r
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
panel(30, 128, 1740, 300, SLATE, "#F8FAFC", "#94A3B8", "1. Legacy System (Traditional Setup)", "#ffffff", "legacy", 56, 28, 16)
box(55, 200, 590, 212, "#94A3B8", "#ffffff", dash="7 5", rx=12, sw=2, kind="fleet")
text(70, 228, "Fleet data — manual CSV exports", 18, 700, INK)
for i, (ic, t, sub) in enumerate((("gps", "GPS data", "lat / lon · time"), ("sensor", "Truck sensors", "temp °C · cargo"), ("route", "Route data", "delay · port · risk"))):
    x = 70 + i * 188; y = 242
    box(x, y, 176, 130, "#CBD5E1", "#F8FAFC", rx=10, sw=1.5, kind=f"card{i}")
    if ic == "route": glyph_route(x + 88, y + 36, 56)
    else: image(ic, x + 60, y + 8, 56, 56)
    text(x + 88, y + 92, t, 18, 700, INK, "middle"); text(x + 88, y + 114, sub, 17, 500, MUTED, "middle")
flow("M649,300 H704", GREY, "static"); label(676, 274, "load", size=18)
node("mssql", 746, 300, 76, 76, "SQL Server", ("legacy DB",), 20, 18, 24)
flow("M788,300 H836", GREY, "static"); label(812, 274, "SQL", size=18)
glyph_dashboard(878, 300, 76)
text(878, 362, "Dashboard", 20, 700, INK, "middle"); text(878, 386, "static reports", 18, 500, MUTED, "middle")
flow("M920,300 H974", GREY, "static"); label(947, 274, "views", size=18)
node("user", 1020, 296, 84, 84, "Dispatcher", (), 20, 18, 24)
add('<circle cx="1066" cy="270" r="3" fill="#fff" stroke="#94A3B8" stroke-width="2"/><circle cx="1076" cy="258" r="5" fill="#fff" stroke="#94A3B8" stroke-width="2"/>')
bubble(1090, 212, 236, 104, ("Where are my reefers?", "Any spoilage risk?", "Let me check…"), None, "#ffffff", "#94A3B8", 18, "thought", 28)
box(1340, 200, 410, 212, "#FCA5A5", "#FFE4E6", rx=12, sw=2, kind="limits")
warn(1368, 232); text(1390, 240, "Limitations", 22, 800, "#991B1B")
bullets(1362, 278, ("manual queries", "static dashboards", "no weather / port data"), 18, 27, "#7F1D1D", 600)
bullets(1589, 278, ("no SOP access", "no audit trail", "does not scale"), 18, 27, "#7F1D1D", 600)

# ================= 2. AI-POWERED, ON AWS (full width) =================
PY1 = 1862
panel(30, 450, 1740, PY1 - 450, NAVY, "#F3F7FF", "#93C5FD", "2. AI-Powered Architecture (Built by an AI FDE)", "#ffffff", "ai", 70, 34, 16)
text(900, 556, "An autonomous agent that reasons, calls tools and returns cited, actionable answers — with every step logged.", 24, 500, MUTED, "middle")

# --- user (outside AWS, top) ---
panel(740, 580, 1010, 200, "#E0E7FF", "#F5F7FF", "#A5B4FC", "User (natural language)", "#312E81", "userbox", 44, 22)
node("user", 810, 694, 100, 100, "Dispatcher", (), 20, 18, 26)
bubble(880, 652, 850, 86, ("Shipments near Los Angeles running warm —", "what does the SOP say I should do?"), "left", "#ffffff", "#A5B4FC", 20, "qbubble", 28)

# --- data sources (outside AWS, left) ---
panel(50, 820, 220, 596, "#DCFCE7", "#F0FDF4", "#86EFAC", "Data sources", "#14532D", "sources", 44, 22)
node("csv", 160, 912, 72, 72, "CSV export", ("loaded by script",), 20, 18, 28)
for i, (ic, t, sub) in enumerate((("gps", "GPS data", "lat / lon · time"), ("sensor", "Truck sensors", "temp · cargo"), ("route", "Route data", "delay · risk"))):
    y = 1026 + i * 126
    box(56, y, 208, 120, "#86EFAC", "#ffffff", rx=10, sw=1.5, kind=f"mini{i}")
    if ic == "route": glyph_route(160, y + 36, 60)
    else: image(ic, 130, y + 6, 60, 60)
    text(160, y + 92, t, 20, 700, INK, "middle"); text(160, y + 114, sub, 18, 500, MUTED, "middle")

# --- AWS Cloud / Region → VPC (public subnet) → two EC2 instances in their security groups ---
group(340, 820, 980, 774, AWS_DARK, "AWS Cloud  ·  Region " + REGION, AWS_DARK, tile="aws", kind="cloud", sw=2.5, size=22)
group(360, 866, 940, 710, AWS_VPC, "VPC · public subnet", "#6D28D9", fill="#FAF8FF", tile="vpc", kind="vpc", sw=2.5, size=22)
node("igw", 1180, 940, 80, 80, "Internet gateway", (), 20, 18, 26)
group(376, 1036, 262, 520, AWS_SG, "Security group db-sg", "#B91C1C", dash="6 5", kind="sg1", sw=2, size=20)
group(710, 1036, 574, 520, AWS_SG, "Security group app-sg", "#B91C1C", dash="6 5", kind="sg2", sw=2, size=20)

# DB node — EC2: ① SQL Server (+ ⑤ the audit table inside it)
panel(390, 1082, 234, 456, "#FFEDD5", "#FFFBF5", AWS_EC2, "DB node · EC2", "#9A3412", "dbnode", 52, 24, 12, "ec2")
badge(417, 1166, 1, NAVY, 16, 19); text(442, 1174, "Fleet database", 22, 700, NAVY)
node("mssql", 507, 1270, 100, 100, "SQL Server 2022", ("vw_active_fleet",), 20, 18, 28)
panel(402, 1388, 210, 142, "#E2E8F0", "#F8FAFC", "#94A3B8", "Audit trail", "#1E293B", "audit", 44, 22, 10, None, 5)
glyph_audit(507, 1468, 56); text(507, 1520, "agent_audit_log", 20, 700, INK, "middle")

# App node — EC2: ② AI Agent (Orchestrator) with the LLM it calls and the Streamlit chat UI
panel(726, 1082, 542, 456, "#FFEDD5", "#FFFBF5", AWS_EC2, "App node — EC2", "#9A3412", "appnode", 52, 24, 12, "ec2")
panel(738, 1144, 518, 372, "#EDE9FE", "#FAF5FF", "#A78BFA", "AI Agent (Orchestrator)", "#4C1D95", "agent", 48, 22, 10, None, 2)
node("robot", 795, 1270, 92, 92, "Agent", (), 20, 18, 30)
node("langgraph", 928, 1270, 130, 72, "LangGraph", (), 20, 18, 40)
node("ml", 1054, 1270, 78, 78, "LLM API", ("DeepSeek",), 20, 18, 37)
node("streamlit", 1180, 1270, 130, 72, "Streamlit", ("chat UI",), 20, 18, 40)
bullets(752, 1410, ("understands questions", "plans & reasons (ReAct)", "calls tools: SQL, APIs, RAG"), 20, 32)
bullets(1038, 1410, ("actionable insights", "thread memory"), 20, 32)

# --- external services (outside AWS, right): ③ vector RAG, ④ weather ---
panel(1420, 1082, 330, 298, "#FEF3C7", "#FFFBEB", "#FCD34D", "Vector RAG (knowledge)", "#78350F", "rag", 44, 22, 12, None, 3)
node("rag", 1480, 1178, 80, 80, "SOPs", (), 20, 18, 26)
node("vectordb", 1480, 1300, 63, 80, "Vector DB", (), 20, 18, 26)
for j, s_ in enumerate(("company SOPs", "compliance rules", "safety guidelines", "best practices")):
    text(1536, 1205 + j * 32, "•  " + s_, 20, 500, MUTED)
panel(1420, 1396, 330, 184, "#FEE2E2", "#FFF5F5", "#FCA5A5", "Weather API", "#991B1B", "weather", 44, 22, 12, None, 4)
node("openmeteo", 1490, 1498, 80, 80, "Open-Meteo", (), 20, 18, 26)
for j, s_ in enumerate(("live weather data", "heat waves", "temperature alerts")):
    text(1546, 1472 + j * 30, s_, 20, 500, MUTED)

# --- bottom row (outside AWS): ⑥ deployment → production, end user output ---
panel(50, 1640, 1130, 200, "#E0E7FF", "#EEF2FF", "#A5B4FC", "Deployment (AWS + CI/CD)", "#312E81", "deploy", 44, 22, 12, None, 6)
node("github", 230, 1732, 80, 80, "Code push", ("to GitHub",), 20, 18, 26)
flow("M274,1732 H456", GREY, "control"); label(365, 1706, "push", size=20)
node("gha", 500, 1732, 80, 80, "GitHub Actions", ("CI/CD pipeline",), 20, 18, 26)
flow("M544,1732 H726", GREY, "control"); label(635, 1706, "deploy", size=20)
node("ec2", 770, 1732, 80, 80, "Deploy to", ("AWS EC2",), 20, 18, 26)
flow("M814,1732 H996", GREY, "control"); label(905, 1706, "serves", size=20)
node("laptop", 1040, 1732, 80, 80, "Live application", ("via browser",), 20, 18, 26)
flow("M1084,1732 H1196", GREY, "control"); label(1140, 1706, "opens", size=20)

panel(1200, 1640, 550, 200, "#DCFCE7", "#F0FDF4", "#86EFAC", "End User Output", "#14532D", "output", 44, 22)
node("bot", 1262, 1752, 78, 100, "Assistant", (), 20, 18, 26)
bubble(1316, 1696, 420, 124, ("2 shipments near LA are above the", "4 °C SOP limit in a heat wave.", "Restart cooling; escalate to Tier 2."), "left", "#ffffff", "#86EFAC", 20, "answer", 30)

# --- flows (all straight) ---
flow("M1180,784 V896", PURPLE);   label(1194, 808, "question", "start", size=20)
flow("M1180,1022 V1078", PURPLE); label(1194, 1062, "HTTPS", "start", size=20)
flow("M274,1270 H386", TEAL);     label(304, 1244, "ingest", size=20)
flow("M628,1270 H722", NAVY);     label(674, 1244, "T-SQL", size=20)
flow("M722,1468 H628", NAVY);     label(674, 1442, "audit", size=20)
flow("M1272,1270 H1416", NAVY);   label(1370, 1244, "SOP k=2", size=20)
flow("M1272,1498 H1416", NAVY);   label(1370, 1472, "weather", size=20)
flow("M770,1636 V1542", GREY, "control"); label(784, 1624, "deploys to production", "start", size=20)
flow("M1240,1520 V1636", PURPLE); label(1254, 1624, "answer", "start", size=20)

# ================= key improvements =================
box(30, 1884, 1740, 116, "#86EFAC", "#F0FDF4", rx=14, sw=1.5, kind="keys")
text(56, 1922, "Key Improvements with the AI FDE Approach", 26, 800, "#14532D")
items = (("Natural-language", "interface"), ("Real-time insight", "with external data"), ("Compliance-aware", "answers via RAG"),
         ("Autonomous reasoning", "and decision support"), ("Full audit trail for", "trust and transparency"), ("Automated deployment", "with CI/CD"))
for x, (a, b) in zip((50, 311, 565, 840, 1155, 1460), items):
    check(x + 14, 1962); text(x + 38, 1958, a, 20, 700, "#14532D"); text(x + 38, 1982, b, 20, 500, "#14532D")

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
