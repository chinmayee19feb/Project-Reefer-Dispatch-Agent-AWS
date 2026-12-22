#!/usr/bin/env python3
"""Reefer Dispatch Agent — animated AWS architecture diagram (BEFORE strip + NOW architecture).

Hand-placed SVG inside an HTML page (viewBox 1800 wide), drawn the way AWS reference diagrams
and draw.io AWS diagrams are drawn: AWS Cloud → Region → VPC → public subnet → two EC2 instances,
each in its own security-group frame; Internet gateway on the VPC edge; the dispatcher, the CI/CD
pipeline and the data export on the left; external SaaS (LLM API, Open-Meteo, Pinecone) on the right.
Official icons (AWS icons from the `diagrams` package, product logos in ./icons), the component name
under every icon, every arrow straight and labelled, data flows animated, deployment dashed.
No ports, addresses or security-group rules on purpose.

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
W, H = 1800, 1440

# ---------- palette ----------
NAVY, TEAL, PURPLE, GREY, INK, MUTED = "#1E3A8A", "#0D9488", "#7C3AED", "#64748B", "#0F172A", "#475569"
RED, GREEN, IOT = "#DC2626", "#15803D", "#3F8624"
AWS_DARK, AWS_REGION, AWS_VPC, AWS_SUBNET, AWS_SG, AWS_EC2 = "#232F3E", "#00A4A6", "#8C4FFF", "#7AA116", "#DD3522", "#ED7100"

def b64(path):
    return "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode()

ICON = {
    "user": b64(RES / "aws/general/user.png"), "ec2": b64(RES / "aws/compute/ec2.png"),
    "mssql": b64(RES / "onprem/database/mssql.png"), "lock": b64(RES / "aws/general/ssl-padlock.png"),
    "ml": b64(RES / "aws/ml/machine-learning.png"), "gps": b64(RES / "aws/iot/iot-car.png"),
    "sensor": b64(RES / "aws/iot/iot-thermostat.png"), "python": b64(RES / "programming/language/python.png"),
    "igw": b64(RES / "aws/network/internet-gateway.png"), "vpc": b64(RES / "aws/network/vpc.png"),
    "subnet": b64(RES / "aws/network/public-subnet.png"),
    "aws": b64(LOGOS / "aws-logo.png"), "pinecone": b64(LOGOS / "pinecone-mark.png"), "langgraph": b64(LOGOS / "langgraph-mark.png"),
    "docker": b64(LOGOS / "docker.png"), "gha": b64(LOGOS / "github-actions.png"), "github": b64(LOGOS / "github.png"),
    "robot": b64(LOGOS / "robot-tile.png"), "openmeteo": b64(LOGOS / "openmeteo-tile.png"), "streamlit": b64(LOGOS / "streamlit-logo.png"),
}
RAG_ICON = "pinecone"   # swap for a dedicated Vector-RAG icon once provided (drop the PNG in ./icons and add it to ICON)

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

def group(x, y, w, h, stroke, label, label_fill, fill="none", dash=None, tile=None, kind="group", sw=2.5, size=18, rx=6, right=False):
    """AWS-style group frame: optional icon tile at the top-left corner, label beside it."""
    box(x, y, w, h, stroke, fill, dash=dash, rx=rx, sw=sw, kind=kind)
    tx = x + 12
    if tile == "aws":
        image("aws", x + 10, y + 8, 40, 27); tx = x + 58
    elif tile == "region":
        add(f'<g data-icon="region"><rect x="{x + 10}" y="{y + 7}" width="28" height="28" rx="4" fill="{AWS_REGION}"/>'
            f'<circle cx="{x + 24}" cy="{y + 21}" r="9" fill="none" stroke="#fff" stroke-width="2"/>'
            f'<ellipse cx="{x + 24}" cy="{y + 21}" rx="4" ry="9" fill="none" stroke="#fff" stroke-width="2"/>'
            f'<path d="M{x + 15},{y + 21} H{x + 33}" stroke="#fff" stroke-width="2"/></g>'); tx = x + 46
    elif tile:
        image(tile, x + 10, y + 7, 28, 28); tx = x + 46
    if right:
        text(x + w - 12, y + 21 + size * 0.36, label, size, 700, label_fill, "end", 'data-nohalo="1"')
    else:
        text(tx, y + 21 + size * 0.36, label, size, 700, label_fill, "start", 'data-nohalo="1"')

def panel(x, y, w, h, head_fill, body_fill, border, title, title_fill, kind="panel", head_h=40, size=18, rx=12, tile=None):
    """Box with a coloured header bar (used for the EC2 instances and the small external groups)."""
    box(x, y, w, h, border, body_fill, rx=rx, sw=2, kind=kind)
    add(f'<path d="M{x + rx},{y} H{x + w - rx} a{rx},{rx} 0 0 1 {rx},{rx} V{y + head_h} H{x} V{y + rx} a{rx},{rx} 0 0 1 {rx},-{rx} Z" fill="{head_fill}"/>')
    tx = x + 16
    if tile:
        image(tile, x + 12, y + (head_h - 28) / 2, 28, 28); tx = x + 50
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

def pill(x, y, w, h, fill, s, size=20):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h / 2}" fill="{fill}" data-kind="pill"/>')
    text(x + w / 2, y + h / 2 + size * 0.36, s, size, 800, "#fff", "middle", 'data-nohalo="1"')

def check(cx, cy):
    add(f'<g data-icon="check"><circle cx="{cx}" cy="{cy}" r="12" fill="{GREEN}"/><path d="M{cx - 6},{cy} l4,4 l8,-9" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></g>')

def bullets(x, y, lines, size=16, step=24, fill=MUTED, weight=500):
    for i, s in enumerate(lines):
        text(x, y + i * step, "•  " + s, size, weight, fill)

def bubble(x, y, w, h, lines, tail=None, fill="#ffffff", stroke="#94A3B8", size=16, kind="bubble", step=None):
    """Speech bubble: rounded rect + tail triangle. tail = 'left' | 'bottom' | 'top' | None."""
    box(x, y, w, h, stroke, fill, rx=12, sw=2, kind=kind)
    if tail == "left":
        add(f'<path d="M{x},{y + h / 2 - 9} L{x - 16},{y + h / 2} L{x},{y + h / 2 + 9} Z" fill="{fill}" stroke="{stroke}" stroke-width="2" stroke-linejoin="round"/>')
        add(f'<path d="M{x + 1},{y + h / 2 - 8} V{y + h / 2 + 8}" stroke="{fill}" stroke-width="3"/>')
    elif tail == "bottom":
        cx = x + w / 2
        add(f'<path d="M{cx - 9},{y + h} L{cx},{y + h + 14} L{cx + 9},{y + h} Z" fill="{fill}" stroke="{stroke}" stroke-width="2" stroke-linejoin="round"/>')
        add(f'<path d="M{cx - 8},{y + h - 1} H{cx + 8}" stroke="{fill}" stroke-width="3"/>')
    elif tail == "top":
        cx = x + w / 2
        add(f'<path d="M{cx - 9},{y} L{cx},{y - 14} L{cx + 9},{y} Z" fill="{fill}" stroke="{stroke}" stroke-width="2" stroke-linejoin="round"/>')
        add(f'<path d="M{cx - 8},{y + 1} H{cx + 8}" stroke="{fill}" stroke-width="3"/>')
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
        f'<rect x="8" y="12" width="84" height="60" rx="6" fill="#fff" stroke="#334155" stroke-width="6"/>'
        f'<path d="M50,72 V88 M32,88 H68" fill="none" stroke="#334155" stroke-width="6"/>'
        f'<rect x="22" y="44" width="12" height="18" rx="2" fill="{GREY}"/><rect x="44" y="30" width="12" height="32" rx="2" fill="{NAVY}"/>'
        f'<rect x="66" y="38" width="12" height="24" rx="2" fill="{TEAL}"/></g>')

def glyph_audit(cx, cy, s, color=NAVY):
    k = s / 100
    add(f'<g data-icon="audit" transform="translate({cx - s / 2},{cy - s / 2}) scale({k})" fill="#fff" stroke="{color}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M14,6 H58 L78,26 V94 H14 Z"/><path d="M58,6 V26 H78" fill="none"/>'
        '<path d="M26,40 H60 M26,54 H48 M26,68 H42" fill="none"/>'
        f'<circle cx="68" cy="68" r="14" fill="#fff"/><path d="M78,78 L94,94" fill="none" stroke-width="8"/></g>')

def warn(cx, cy):
    add(f'<g data-icon="warn"><circle cx="{cx}" cy="{cy}" r="14" fill="{RED}"/>'
        f'<text x="{cx}" y="{cy + 6.5}" font-size="19" font-weight="800" fill="#fff" text-anchor="middle" data-badge="1">!</text></g>')

# ================= title =================
add(f'<text x="30" y="72" font-size="48" font-weight="800"><tspan fill="{NAVY}">Reefer Dispatch Agent</tspan><tspan fill="{TEAL}"> — on AWS</tspan></text>')
text(30, 108, "LangGraph agent · SQL Server 2022 · Pinecone RAG · Open-Meteo · two EC2 instances · GitHub Actions", 22, 500, MUTED)

# ================= BEFORE =================
box(30, 130, 1740, 250, "#FCA5A5", "#FFF1F2", rx=16, sw=2, kind="before")
pill(55, 148, 128, 36, RED, "BEFORE")
text(200, 174, "Static dashboards and manual queries — no weather, no SOPs, no audit trail.", 20, 600, "#7F1D1D")

box(55, 205, 600, 150, "#94A3B8", "#ffffff", dash="7 5", rx=12, sw=2, kind="fleet")
text(70, 232, "Fleet data — manual CSV exports", 17, 700, INK)
for i, (ic, t, sub) in enumerate((("gps", "GPS data", "lat / lon · route · time"), ("sensor", "Truck sensors", "temp °C · cargo"), ("route", "Route data", "delay · port · risk"))):
    x = 70 + i * 195; y = 246
    box(x, y, 180, 100, "#CBD5E1", "#F8FAFC", rx=10, sw=1.5, kind=f"card{i}")
    if ic == "route": glyph_route(x + 90, y + 28, 40)
    else: image(ic, x + 70, y + 8, 40, 40)
    text(x + 90, y + 70, t, 16, 700, INK, "middle"); text(x + 90, y + 92, sub, 16, 500, MUTED, "middle")
flow("M659,290 H721", GREY, "static"); label(690, 266, "load")
node("mssql", 760, 290, 64, 64, "SQL Server", ("legacy DB",), 18)
flow("M800,290 H852", GREY, "static"); label(826, 266, "SQL")
glyph_dashboard(890, 290, 66)
text(890, 346, "Dashboard", 18, 700, INK, "middle"); text(890, 368, "static reports", 16, 500, MUTED, "middle")
flow("M930,290 H982", GREY, "static"); label(956, 266, "views")
node("user", 1020, 290, 64, 64, "Dispatcher", ("phone + email",), 18)
add('<circle cx="1062" cy="268" r="3" fill="#fff" stroke="#94A3B8" stroke-width="2"/><circle cx="1072" cy="258" r="5" fill="#fff" stroke="#94A3B8" stroke-width="2"/>')
bubble(1085, 206, 215, 96, ("Where are my reefers?", "Any spoilage risk?", "Let me check…"), None, "#ffffff", "#94A3B8", 16, "thought")

box(1320, 205, 430, 150, "#FCA5A5", "#FFE4E6", rx=12, sw=2, kind="limits")
warn(1346, 234); text(1368, 241, "Limitations", 20, 800, "#991B1B")
bullets(1340, 282, ("manual queries", "static dashboards", "no weather / port data"), 16, 26, "#7F1D1D", 600)
bullets(1555, 282, ("no SOP access", "no audit trail", "does not scale"), 16, 26, "#7F1D1D", 600)

# ================= NOW =================
box(30, 400, 1740, 1010, "#86EFAC", "#F0FDF4", rx=16, sw=2, kind="now")
pill(55, 418, 100, 36, GREEN, "NOW")
text(172, 444, "A LangGraph agent on AWS answers in plain English, with live tools, SOP context and a full audit trail.", 20, 600, "#14532D")

# ---- left column (outside AWS) ----
bubble(40, 486, 170, 96, ("Shipments near LA", "running warm —", "what does the", "SOP say to do?"), "bottom", "#ffffff", "#A5B4FC", 16, "qbubble", 20)
node("user", 125, 630, 72, 72, "Dispatcher", ("browser",), 16)
bubble(40, 736, 170, 96, ("2 shipments warm:", "7.9 °C vs 4 °C limit,", "heat wave → restart", "cooling; Tier 2"), "top", "#ffffff", "#86EFAC", 16, "abubble", 20)

panel(40, 850, 170, 120, "#E0E7FF", "#EEF2FF", "#A5B4FC", "CI / CD", "#312E81", "cicd", 36, 18)
node("github", 85, 918, 44, 44, "GitHub", (), 16, 16, 22)
node("gha", 165, 918, 44, 44, "Actions", (), 16, 16, 22)

panel(40, 1090, 170, 120, "#DCFCE7", "#F0FDF4", "#86EFAC", "Fleet data", "#14532D", "fleetdata", 36, 18)
image("gps", 52, 1136, 40, 40); text(72, 1198, "GPS", 16, 700, INK, "middle")
image("sensor", 105, 1136, 40, 40); text(125, 1198, "temp", 16, 700, INK, "middle")
glyph_route(178, 1156, 40); text(178, 1198, "route", 16, 700, INK, "middle")

# ---- AWS Cloud → Region → VPC → public subnet → EC2 ----
group(300, 460, 1060, 880, AWS_DARK, "AWS Cloud", AWS_DARK, tile="aws", kind="cloud", sw=2.5)
group(320, 495, 1020, 825, AWS_REGION, "Region", "#0F766E", dash="8 6", tile="region", kind="region", sw=2.5)
group(340, 530, 980, 770, AWS_VPC, "VPC", "#6D28D9", tile="vpc", kind="vpc", sw=2.5)
group(520, 565, 760, 715, AWS_SUBNET, "Public subnet", "#3F6212", fill="#F2F6E8", tile="subnet", kind="subnet", sw=2, size=16)

node("igw", 420, 633, 56, 56, "Internet", ("gateway",), 16, 16, 24)

# app node
group(540, 605, 720, 400, AWS_SG, "Security group", "#B91C1C", dash="6 5", kind="sg1", sw=2, size=16, right=True)
panel(560, 640, 680, 330, "#FFEDD5", "#FFFBF5", AWS_EC2, "App node — EC2", "#9A3412", "appnode", 40, 18, 12, "ec2")
node("streamlit", 650, 735, 88, 49, "Streamlit chat UI", (), 16, 16, 30)
flow("M698,735 H756", PURPLE); label(727, 711, "chat")
node("robot", 790, 735, 60, 60, "Agent", (), 16, 16, 24)
node("langgraph", 895, 735, 96, 53, "LangGraph", (), 16, 16, 27)
text(580, 815, "LLM: DeepSeek / OpenAI API, or Ollama local", 16, 500, MUTED)
text(580, 839, "memory per thread · ReAct loop", 16, 500, MUTED)
flow("M947,735 H1090 V856", PURPLE); label(1102, 800, "tool calls", "start")
for cx, nm in ((1000, "T-SQL"), (1090, "weather"), (1180, "SOP")):
    node("python", cx, 880, 40, 40, nm, (), 16, 16, 24)
text(1090, 950, "@tool functions", 16, 700, INK, "middle")

# db node
group(540, 1040, 720, 230, AWS_SG, "Security group", "#B91C1C", dash="6 5", kind="sg2", sw=2, size=16, right=True)
panel(560, 1075, 680, 180, "#FFEDD5", "#FFFBF5", AWS_EC2, "DB node — EC2", "#9A3412", "dbnode", 40, 18, 12, "ec2")
node("mssql", 660, 1165, 56, 56, "SQL Server 2022", ("vw_active_fleet view",), 16, 16, 22)
node("docker", 790, 1165, 48, 48, "Docker", ("container",), 16, 16, 26)
node("lock", 920, 1165, 48, 48, "user_FDRO", ("view only · DENY dbo",), 16, 16, 26)
glyph_audit(1070, 1165, 50); text(1070, 1215, "agent_audit_log", 16, 700, INK, "middle"); text(1070, 1237, "audit table", 16, 500, MUTED, "middle")

# ---- right column (outside AWS): external services ----
group(1470, 686, 290, 390, "#94A3B8", "External services (SaaS)", "#334155", dash="8 6", kind="saas", sw=2, size=16)
node("ml", 1600, 745, 48, 48, "LLM API", ("DeepSeek · OpenAI · Ollama",), 18, 16, 24)
node("openmeteo", 1600, 850, 48, 48, "Open-Meteo", ("weather API",), 18, 16, 24)
node(RAG_ICON, 1600, 955, 48, 48, "Vector RAG", ("Pinecone · SOP chunks, top-2",), 18, 16, 24)

# ---- flows ----
flow("M165,618 H388", PURPLE);  label(257, 594, "question")
flow("M452,618 H556", PURPLE);  label(488, 594, "HTTPS")
flow("M556,648 H456", PURPLE);  label(488, 677, "reply")
flow("M388,648 H169", PURPLE);  label(257, 677, "answer")
flow("M214,913 H556", GREY, "control"); label(257, 889, "deploy")
flow("M214,1156 H556", TEAL);   label(257, 1132, "ingest")
flow("M660,974 V1071", NAVY);   label(672, 1026, "T-SQL · view only", "start")
flow("M1070,974 V1071", NAVY);  label(1082, 1026, "audit INSERT", "start")
flow("M1244,745 H1572", NAVY);  label(1415, 721, "LLM call")
flow("M1244,850 H1572", NAVY);  label(1415, 826, "weather")
flow("M1244,955 H1572", NAVY);  label(1415, 931, "SOP k=2")

# ---- summary pill ----
add(f'<rect x="55" y="1356" width="1695" height="38" rx="19" fill="#DCFCE7" stroke="#86EFAC" stroke-width="1.5" data-kind="summary"/>')
items = ("plain-English questions", "live weather + SOP context", "every step logged", "least-privilege DB access", "one-click CI/CD deploy")
for i, s in enumerate(items):
    x = 95 + i * 335
    check(x, 1375); text(x + 20, 1381, s, 17, 700, "#14532D")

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
