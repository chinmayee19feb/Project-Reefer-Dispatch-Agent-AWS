#!/usr/bin/env python3
"""Overlap check for the SVG diagram, measured in a real browser (Playwright + Chrome).
Flags: text crossing a box edge it isn't inside; text over an icon; text over an arrow;
arrows through icons; two arrows on the same line. Exit 1 if anything is found."""
import json, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

HTML = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "architecture.html"

JS = """
() => {
  const svg = document.querySelector('svg'); const inv = svg.getScreenCTM().inverse();
  const bb = el => {           // bbox in root user units, transform-aware (glyph groups use transform=)
    const b = el.getBBox(); const m = inv.multiply(el.getScreenCTM());
    const P = [[b.x, b.y], [b.x + b.width, b.y], [b.x, b.y + b.height], [b.x + b.width, b.y + b.height]].map(([x, y]) => {
      const p = svg.createSVGPoint(); p.x = x; p.y = y; const q = p.matrixTransform(m); return [q.x, q.y]; });
    const xs = P.map(p => p[0]), ys = P.map(p => p[1]);
    return {x: Math.min(...xs), y: Math.min(...ys), w: Math.max(...xs) - Math.min(...xs), h: Math.max(...ys) - Math.min(...ys)};
  };
  const texts = [...document.querySelectorAll('svg text:not([data-badge])')].map(t => ({...bb(t), s: t.textContent.trim().slice(0,40)}));
  const images = [...document.querySelectorAll('svg image, svg g[data-icon]')].map(i => ({...bb(i), s: i.getAttribute('data-icon') || 'img'}));
  const boxes = [...document.querySelectorAll('svg rect[data-kind]')].map(r => ({...bb(r), s: r.getAttribute('data-kind')}));
  const arrows = [...document.querySelectorAll('svg path[data-arrow]')].filter(p => !p.classList.contains('flow')).map(p => {
    const L = p.getTotalLength(); const pts = [];
    for (let d = 0; d <= L; d += 3) { const q = p.getPointAtLength(d); pts.push([q.x, q.y]); }
    const e = p.getPointAtLength(L); pts.push([e.x, e.y]);
    return {d: p.getAttribute('d'), pts, len: L};
  });
  return {texts, images, boxes, arrows};
}
"""

def inter(a, b, pad=0):
    return not (a["x"] + a["w"] + pad <= b["x"] or b["x"] + b["w"] + pad <= a["x"] or a["y"] + a["h"] + pad <= b["y"] or b["y"] + b["h"] + pad <= a["y"])

def inside(a, b):
    return a["x"] >= b["x"] and a["y"] >= b["y"] and a["x"] + a["w"] <= b["x"] + b["w"] and a["y"] + a["h"] <= b["y"] + b["h"]

def pt_in(p, r, pad=0):
    return r["x"] - pad <= p[0] <= r["x"] + r["w"] + pad and r["y"] - pad <= p[1] <= r["y"] + r["h"] + pad

def segments(d):
    """Axis-aligned segments from a path using only M/H/V (what this diagram uses)."""
    segs, cur = [], None
    for cmd, arg in re.findall(r"([MHV])\s*([-\d.,\s]+)", d):
        if cmd == "M":
            x, y = map(float, re.split(r"[,\s]+", arg.strip())); cur = (x, y)
        elif cmd == "H":
            x = float(arg); segs.append(("h", cur[1], min(cur[0], x), max(cur[0], x))); cur = (x, cur[1])
        elif cmd == "V":
            y = float(arg); segs.append(("v", cur[0], min(cur[1], y), max(cur[1], y))); cur = (cur[0], y)
    return segs

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 1800, "height": 1180})
    pg.goto(HTML.resolve().as_uri()); pg.wait_for_timeout(800)
    pg.evaluate("document.fonts.ready")
    data = pg.evaluate(JS); b.close()

issues = []
for t in data["texts"]:
    for bx in data["boxes"]:
        if inter(t, bx) and not inside(t, bx):
            issues.append(f"text crosses {bx['s']} edge: '{t['s']}' @({t['x']:.0f},{t['y']:.0f})")
    for im in data["images"]:
        if inter(t, im, 2):
            issues.append(f"text over icon {im['s']}: '{t['s']}'")
    for a in data["arrows"]:
        n = len(a["pts"])
        for i, q in enumerate(a["pts"]):
            pad = 10 if i >= n - 6 else 6
            if pt_in(q, t, pad):
                issues.append(f"arrow {a['d'][:28]} crosses text '{t['s']}'"); break
T = data["texts"]
for i in range(len(T)):                      # text vs text (tspans of one <text> are one bbox)
    for j in range(i + 1, len(T)):
        ox = min(T[i]["x"] + T[i]["w"], T[j]["x"] + T[j]["w"]) - max(T[i]["x"], T[j]["x"])
        oy = min(T[i]["y"] + T[i]["h"], T[j]["y"] + T[j]["h"]) - max(T[i]["y"], T[j]["y"])
        if ox > 0 and oy > 8:                # stacked lines touch by ~1px (font ascent/descent); real collisions overlap more
            issues.append(f"text overlaps text: '{T[i]['s']}' / '{T[j]['s']}'")
for im in data["images"]:                    # icon vs icon
    for jm in data["images"]:
        if im is not jm and im["s"] < jm["s"] and inter(im, jm, 1):
            issues.append(f"icon overlaps icon: {im['s']} / {jm['s']}")
for a in data["arrows"]:
    for im in data["images"]:
        hits = [q for q in a["pts"][2:-2] if pt_in(q, {"x": im["x"] + 1, "y": im["y"] + 1, "w": im["w"] - 2, "h": im["h"] - 2})]
        if hits:
            issues.append(f"arrow {a['d'][:28]} passes through icon {im['s']}")
segs = [(a["d"], s) for a in data["arrows"] for s in segments(a["d"])]
for i in range(len(segs)):
    for j in range(i + 1, len(segs)):
        (d1, s1), (d2, s2) = segs[i], segs[j]
        if d1 == d2 or s1[0] != s2[0]: continue
        if abs(s1[1] - s2[1]) < 5 and min(s1[3], s2[3]) - max(s1[2], s2[2]) > 8:
            issues.append(f"two arrows on the same line: {d1[:24]} / {d2[:24]}")
for i in sorted(set(issues)): print("ISSUE:", i)
print(f"{len(set(issues))} issues ({len(data['texts'])} texts, {len(data['images'])} icons, {len(data['boxes'])} boxes, {len(data['arrows'])} arrows)")
sys.exit(1 if issues else 0)
