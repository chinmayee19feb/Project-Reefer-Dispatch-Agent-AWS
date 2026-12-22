#!/usr/bin/env python3
"""Reefer Dispatch Agent — animated architecture diagram, "legacy vs AI-powered" infographic.

Hand-placed SVG inside an HTML page (viewBox 1800 wide). Two panels side by side — the legacy
set-up on the left, the agentic architecture on the right — every component drawn as its own
labelled box with a big official icon (AWS icons from the `diagrams` package, product logos in
./icons) and its name under the icon. Data flows are animated with CSS flowing dots; the
deployment path is dashed. No network details (ports, addresses, security groups) on purpose.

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
W, H = 1800, 1315

# ---------- palette ----------
NAVY, TEAL, PURPLE, GREY, INK, MUTED = "#1E3A8A", "#0D9488", "#7C3AED", "#64748B", "#0F172A", "#475569"
SLATE, RED, GREEN, IOT = "#334155", "#DC2626", "#15803D", "#3F8624"

def b64(path):
    return "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode()

ICON = {
    "user": b64(RES / "aws/general/user.png"), "laptop": b64(RES / "aws/general/client.png"),
    "ec2": b64(RES / "aws/compute/ec2.png"), "mssql": b64(RES / "onprem/database/mssql.png"),
    "lock": b64(RES / "aws/general/ssl-padlock.png"), "ml": b64(RES / "aws/ml/machine-learning.png"),
    "gps": b64(RES / "aws/iot/iot-car.png"), "sensor": b64(RES / "aws/iot/iot-thermostat.png"),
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

def node(name, cx, cy, w, h, title=None, subs=(), title_size=18, sub_size=16, gap=24):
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

def panel(x, y, w, h, head_fill, body_fill, border, title, title_fill, n=None, kind="panel", head_h=48, size=18, rx=14):
    """Tutorial-style box: coloured header bar with optional number badge, light body."""
    box(x, y, w, h, border, body_fill, rx=rx, sw=2, kind=kind)
    add(f'<path d="M{x + rx},{y} H{x + w - rx} a{rx},{rx} 0 0 1 {rx},{rx} V{y + head_h} H{x} V{y + rx} a{rx},{rx} 0 0 1 {rx},-{rx} Z" fill="{head_fill}"/>')
    tx = x + 18
    if n is not None:
        badge(x + 34, y + head_h / 2, n, title_fill); tx = x + 58
    text(tx, y + head_h / 2 + size * 0.36, title, size, 700, title_fill, "start", 'data-nohalo="1"')

def flow(d, color, kind="data", head=True):
    m = f' marker-end="url(#head-{color[1:]})"' if head else ""
    if kind == "data":
        add(f'<path d="{d}" class="flow" stroke="{color}" data-arrow="data"/>')
        add(f'<path d="{d}" class="line" stroke="{color}"{m} data-arrow="data"/>')
    elif kind == "static":
        add(f'<path d="{d}" class="plain" stroke="{color}"{m} data-arrow="static"/>')
    else:
        add(f'<path d="{d}" class="ctrl" stroke="{color}"{m} data-arrow="control"/>')

def label(x, y, s, anchor="middle", fill=MUTED):
    text(x, y, s, 16, 600, fill, anchor, 'data-label="1"')

def badge(cx, cy, n, color=NAVY, r=15, size=18):
    add(f'<g data-icon="badge{n}"><circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}"/>'
        f'<text x="{cx}" y="{cy + size * 0.36}" font-size="{size}" font-weight="800" fill="#fff" text-anchor="middle" data-badge="1">{n}</text></g>')

def check(cx, cy):
    add(f'<g data-icon="check"><circle cx="{cx}" cy="{cy}" r="14" fill="{GREEN}"/><path d="M{cx - 7},{cy} l5,5 l9,-10" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/></g>')

def bullets(x, y, lines, size=16, step=22, fill=MUTED, weight=500):
    for i, s in enumerate(lines):
        text(x, y + i * step, "•  " + s, size, weight, fill)

def bubble(x, y, w, h, lines, tail, fill="#ffffff", stroke="#94A3B8", size=16, kind="bubble"):
    """Speech bubble: rounded rect + tail triangle. tail = 'left' | 'right' | 'bottom'."""
    box(x, y, w, h, stroke, fill, rx=12, sw=2, kind=kind)
    if tail == "left":
        add(f'<path d="M{x},{y + h / 2 - 9} L{x - 16},{y + h / 2} L{x},{y + h / 2 + 9} Z" fill="{fill}" stroke="{stroke}" stroke-width="2" stroke-linejoin="round"/>')
        add(f'<path d="M{x + 1},{y + h / 2 - 8} L{x + 1},{y + h / 2 + 8}" stroke="{fill}" stroke-width="3"/>')
    step = size + 8
    y0 = y + (h - step * (len(lines) - 1)) / 2 + size * 0.36
    for i, s in enumerate(lines):
        text(x + w / 2, y0 + i * step, s, size, 600, INK, "middle")

# ---------- hand-drawn glyphs (grouped as icons so the overlap check treats them as such) ----------
def glyph_route(cx, cy, s):
    """Route telemetry: AWS-IoT-style chip frame with a route inside (two stops + path)."""
    k = s / 100
    g = [f'<g data-icon="route" transform="translate({cx - s / 2},{cy - s / 2}) scale({k})" fill="none" stroke="{IOT}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round">',
         '<rect x="16" y="16" width="68" height="68" rx="6"/>']
    for p in (30, 42, 54, 66):
        g.append(f'<path d="M{p},4 V16 M{p},84 V96 M4,{p} H16 M84,{p} H96"/>')
    g.append('<path d="M30,66 C30,46 50,58 50,44 C50,32 66,38 68,30"/>')
    g.append('<circle cx="30" cy="68" r="6" fill="#fff"/><circle cx="69" cy="30" r="6" fill="#fff"/></g>')
    add("".join(g))

def glyph_dashboard(cx, cy, s):
    """Static BI dashboard: monitor with three bars."""
    k = s / 100
    add(f'<g data-icon="dashboard" transform="translate({cx - s / 2},{cy - s / 2}) scale({k})" stroke-linecap="round" stroke-linejoin="round">'
        f'<rect x="8" y="12" width="84" height="60" rx="6" fill="#fff" stroke="{SLATE}" stroke-width="6"/>'
        f'<path d="M50,72 V88 M32,88 H68" fill="none" stroke="{SLATE}" stroke-width="6"/>'
        f'<rect x="22" y="44" width="12" height="18" rx="2" fill="{GREY}"/><rect x="44" y="30" width="12" height="32" rx="2" fill="{NAVY}"/>'
        f'<rect x="66" y="38" width="12" height="24" rx="2" fill="{TEAL}"/></g>')

def glyph_docs(cx, cy, s, color=NAVY):
    """Stack of documents (SOPs)."""
    k = s / 100
    add(f'<g data-icon="docs" transform="translate({cx - s / 2},{cy - s / 2}) scale({k})" fill="#fff" stroke="{color}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M34,8 H78 V70 H34 Z"/><path d="M22,22 H66 V84 H22 Z"/><path d="M10,36 H54 V98 H10 Z"/>'
        '<path d="M20,52 H44 M20,64 H44 M20,76 H36" fill="none"/></g>')

def glyph_audit(cx, cy, s, color=NAVY):
    """Document with a magnifier (audit trail)."""
    k = s / 100
    add(f'<g data-icon="audit" transform="translate({cx - s / 2},{cy - s / 2}) scale({k})" fill="#fff" stroke="{color}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M14,6 H58 L78,26 V94 H14 Z"/><path d="M58,6 V26 H78" fill="none"/>'
        '<path d="M26,40 H60 M26,54 H48 M26,68 H42" fill="none"/>'
        f'<circle cx="68" cy="68" r="14" fill="#fff"/><path d="M78,78 L94,94" fill="none" stroke-width="8"/></g>')

def warn(cx, cy):
    add(f'<g data-icon="warn"><circle cx="{cx}" cy="{cy}" r="15" fill="{RED}"/>'
        f'<text x="{cx}" y="{cy + 7}" font-size="20" font-weight="800" fill="#fff" text-anchor="middle" data-badge="1">!</text></g>')

# ================= title =================
add(f'<text x="30" y="80" font-size="48" font-weight="800"><tspan fill="{NAVY}">Reefer Dispatch Agent</tspan><tspan fill="{TEAL}"> — legacy vs AI-powered</tspan></text>')

# ================= 1. LEGACY =================
LX0, LX1, PY0, PY1 = 30, 630, 125, 1150
panel(LX0, PY0, LX1 - LX0, PY1 - PY0, SLATE, "#F8FAFC", "#94A3B8", "1. Legacy system (traditional set-up)", "#ffffff", None, "legacy", 64, 28, 18)
text((LX0 + LX1) / 2, 222, "Fleet data analysed by hand, in static dashboards.", 19, 500, MUTED, "middle")

legacy_cards = (("gps", "GPS data", ("position (lat / lon)", "route", "timestamp")),
                ("sensor", "Truck sensors", ("temperature", "cargo condition", "risk class")),
                ("route", "Route telemetry", ("delay probability", "port congestion", "route risk")))
for i, (ic, t, subs) in enumerate(legacy_cards):
    y = 275 + i * 140
    box(55, y, 245, 120, "#94A3B8", "#ffffff", dash="7 5", rx=12, sw=2, kind=f"lcard{i}")
    if ic == "route": glyph_route(92, y + 60, 58)
    else: image(ic, 63, y + 31, 58, 58)
    text(132, y + 40, t, 18, 700, INK)
    bullets(132, y + 66, subs, 16, 22)
    flow(f"M300,{y + 60} H357", GREY, "static"); label(330, y + 36, ("GPS", "temp", "route")[i])

# legacy database (tall box so the three feeds land on it)
box(361, 285, 110, 365, "#CBD5E1", "#ffffff", rx=12, sw=2, kind="ldb")
node("mssql", 416, 345, 90, 90, "SQL Server", ("legacy DB",), 18, 16)
for j, s_ in enumerate(("GPS history", "sensor data", "route data")):
    text(416, 490 + j * 24, s_, 16, 500, MUTED, "middle")
flow("M475,345 H513", GREY, "static"); label(494, 321, "SQL")
glyph_dashboard(552, 345, 76)
text(552, 408, "Dashboard", 18, 700, INK, "middle"); text(552, 430, "static reports", 16, 500, MUTED, "middle")
flow("M552,446 V558", GREY, "static"); label(540, 506, "views", "end")
node("user", 552, 600, 76, 76, "Dispatcher", (), 18)
add('<circle cx="578" cy="673" r="3" fill="#fff" stroke="#94A3B8" stroke-width="2"/><circle cx="570" cy="684" r="5" fill="#fff" stroke="#94A3B8" stroke-width="2"/>')
bubble(350, 696, 250, 84, ("Where are my reefers?", "Any spoilage risk? Let me", "check the dashboard…"), None, "#ffffff", "#94A3B8", 16, "thought")

# limitations
box(55, 800, 550, 320, "#FCA5A5", "#FFF1F2", rx=14, sw=2, kind="limits")
warn(85, 838); text(110, 846, "Limitations", 22, 800, "#991B1B")
bullets(80, 890, ("Manual queries and analysis for every question", "Static dashboards — no real-time reasoning",
                  "No external data (weather, port congestion)", "No access to the company SOPs",
                  "No audit trail of who checked what", "Does not scale with the number of questions"), 18, 42, "#7F1D1D", 600)

# ================= 2. AI-POWERED =================
RX0, RX1 = 655, 1770
panel(RX0, PY0, RX1 - RX0, PY1 - PY0, NAVY, "#F3F7FF", "#93C5FD", "2. AI-powered architecture (agent on AWS)", "#ffffff", None, "ai", 64, 28, 18)
text((RX0 + RX1) / 2, 222, "An autonomous agent that reasons, calls tools and returns cited, actionable answers — with every step logged.", 19, 500, MUTED, "middle")

# --- data sources ---
panel(675, 250, 170, 440, "#DCFCE7", "#F0FDF4", "#86EFAC", "Data sources", "#14532D", None, "sources", 44, 18)
mini = (("gps", "GPS data", "lat / lon · time"), ("sensor", "Truck sensors", "temp · cargo"), ("route", "Route telemetry", "delay · risk"))
for i, (ic, t, sub) in enumerate(mini):
    y = 305 + i * 128
    box(681, y, 158, 110, "#86EFAC", "#ffffff", rx=10, sw=1.5, kind=f"mini{i}")
    if ic == "route": glyph_route(760, y + 32, 50)
    else: image(ic, 735, y + 7, 50, 50)
    text(760, y + 78, t, 17, 700, INK, "middle"); text(760, y + 100, sub, 16, 500, MUTED, "middle")
    flow(f"M839,{y + 55} H896", TEAL); label(870, y + 31, ("GPS", "temp", "route")[i])

# --- 1. fleet database ---
panel(900, 250, 205, 440, "#DBEAFE", "#EFF6FF", "#93C5FD", "Fleet database", "#1E3A8A", 1, "db", 48, 18)
text(1002, 325, "SQL Server 2022", 16, 600, MUTED, "middle"); text(1002, 347, "in Docker on EC2", 16, 600, MUTED, "middle")
node("mssql", 1002, 420, 104, 104, "SQL Server", ("view: vw_active_fleet",), 18, 16)
node("docker", 952, 572, 48, 48, "Docker", ("container",), 16, 16, 20)
node("lock", 1052, 572, 48, 48, "user_FDRO", ("view only",), 16, 16, 20)

# --- user ---
panel(1190, 250, 560, 150, "#E0E7FF", "#F5F7FF", "#A5B4FC", "User (natural language)", "#312E81", None, "userbox", 44, 18)
node("user", 1245, 334, 64, 64, "Dispatcher", (), 16, 16, 24)
flow("M1283,334 H1325", PURPLE); label(1304, 310, "types")
node("streamlit", 1375, 334, 88, 49, "Streamlit chat UI", (), 16, 16, 31)
bubble(1456, 298, 279, 94, ("Shipments near Los Angeles", "running warm — what does the", "SOP say I should do?"), "left", "#ffffff", "#A5B4FC")

# --- 2. AI agent ---
panel(1190, 455, 296, 270, "#EDE9FE", "#FAF5FF", "#A78BFA", "AI agent (orchestrator)", "#4C1D95", 2, "agent", 48, 18)
node("robot", 1242, 551, 72, 72, "Agent", (), 16, 16, 22)
node("langgraph", 1340, 551, 104, 57, "LangGraph", (), 16, 16, 30)
node("ml", 1427, 552, 50, 50, "LLM", (), 16, 16, 33)
bullets(1208, 636, ("understands the question", "reasons in a ReAct loop", "tools: SQL, weather, RAG", "DeepSeek · OpenAI · Ollama"), 16, 22)

# --- 4. weather API ---
panel(1565, 455, 185, 270, "#FEE2E2", "#FFF5F5", "#FCA5A5", "Weather API", "#991B1B", 4, "weather", 48, 18)
node("openmeteo", 1657, 554, 88, 88, "Open-Meteo", (), 18, 16, 26)
bullets(1583, 654, ("live weather", "heat or frost alerts", "per corridor"), 16, 22)

# --- 3. vector RAG ---
panel(1190, 785, 220, 200, "#FEF3C7", "#FFFBEB", "#FCD34D", "Vector RAG", "#78350F", 3, "rag", 48, 18)
glyph_docs(1234, 866, 52); text(1234, 914, "SOP docs", 16, 700, INK, "middle")
flow("M1262,866 H1324", NAVY); label(1293, 895, "embed")
node("pinecone", 1360, 866, 66, 66, "Pinecone", (), 16, 16, 22)
bullets(1206, 946, ("bge-m3 vectors", "top-2 chunk search"), 16, 22)

# --- 5. audit trail ---
panel(1565, 785, 185, 200, "#E2E8F0", "#F8FAFC", "#94A3B8", "Audit trail", "#1E293B", 5, "audit", 48, 18)
glyph_audit(1657, 852, 56); text(1657, 902, "agent_audit_log", 16, 700, INK, "middle")
bullets(1583, 928, ("every tool call", "every SQL query", "every answer"), 16, 22)

# --- end user output ---
panel(1190, 1010, 560, 125, "#DCFCE7", "#F0FDF4", "#86EFAC", "End user output", "#14532D", None, "output", 40, 18)
node("laptop", 1238, 1080, 48, 48, "Live app", (), 16, 16, 22)
bubble(1290, 1054, 445, 77, ("2 shipments near Los Angeles are running warm:", "7.9 °C vs the 4 °C SOP limit, in a heat wave.",
                             "Restart cooling; risk 0.7 so escalate to Tier 2."), None, "#ffffff", "#86EFAC", 16, "answer")

# --- 6. deployment ---
panel(675, 730, 410, 200, "#E0E7FF", "#EEF2FF", "#A5B4FC", "Deployment (AWS + CI/CD)", "#312E81", 6, "deploy", 48, 18)
image("aws", 1030, 739, 44, 30)
node("github", 745, 823, 64, 64, "GitHub repo", ("code push",), 16, 16, 22)
flow("M783,823 H843", GREY, "control"); label(813, 799, "push")
node("gha", 881, 823, 64, 64, "GitHub Actions", ("CI/CD pipeline",), 16, 16, 22)
flow("M919,823 H979", GREY, "control"); label(949, 799, "SSH")
node("ec2", 1017, 823, 64, 64, "AWS EC2 ×2", ("app + DB nodes",), 16, 16, 22)

# --- guardrails ---
panel(675, 955, 410, 160, "#CCFBF1", "#F0FDFA", "#5EEAD4", "Guardrails (least privilege)", "#134E4A", None, "guard", 48, 18)
node("lock", 726, 1043, 56, 56, "user_FDRO", (), 16, 16, 22)
bullets(780, 1025, ("agent login reads one view only", "DENY on all raw tables", "single SELECT per call", "secrets in .env, never in Git"), 16, 22)

# --- flows ---
flow("M1109,560 H1186", NAVY);  label(1147, 536, "T-SQL"); label(1147, 589, "(view)")
flow("M1375,404 V451", PURPLE); label(1387, 432, "question", "start")
flow("M1561,590 H1490", NAVY);  label(1525, 566, "weather")
flow("M1300,781 V729", NAVY);   label(1312, 755, "SOP chunks", "start")
flow("M1470,729 V752 H1652 V781", NAVY); label(1527, 728, "audit")
flow("M1445,729 V1006", PURPLE); label(1457, 870, "answer", "start")
flow("M1017,787 V706 H1186", GREY, "control"); label(1140, 735, "deploy")

# ================= key improvements =================
box(30, 1175, 1740, 110, "#86EFAC", "#F0FDF4", rx=14, sw=1.5, kind="keys")
text(56, 1211, "Key improvements with the agentic approach", 22, 800, "#14532D")
items = (("Natural-language", "interface"), ("Real-time insight", "with external data"), ("Compliance-aware", "answers via RAG"),
         ("Autonomous reasoning", "and decision support"), ("Full audit trail for", "trust and transparency"), ("Automated deployment", "with CI/CD"))
for i, (a, b) in enumerate(items):
    x = 60 + i * 288
    check(x + 14, 1251); text(x + 38, 1247, a, 16, 700, "#14532D"); text(x + 38, 1269, b, 16, 500, "#14532D")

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
