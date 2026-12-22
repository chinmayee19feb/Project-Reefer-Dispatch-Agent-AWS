#!/usr/bin/env python3
"""Render the animated diagram to a seamless looping GIF.
Playwright pauses the CSS animation, steps currentTime through exactly one loop,
screenshots each frame; ffmpeg builds a palette and encodes the GIF.
Usage: python3 render_gif.py architecture.html out.gif [width=1500] [frames=11] [fps=25]"""
import subprocess, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

html = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
width = int(sys.argv[3]) if len(sys.argv) > 3 else 1500
frames = int(sys.argv[4]) if len(sys.argv) > 4 else 11
fps = int(sys.argv[5]) if len(sys.argv) > 5 else 25
LOOP_MS = 450                                   # must match the CSS animation duration

vb = [int(v) for v in html.read_text().split('viewBox="')[1].split('"')[0].split()]
height = round(width * vb[3] / vb[2])
tmp = Path(tempfile.mkdtemp())

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
    pg.goto(html.as_uri()); pg.wait_for_timeout(900)
    pg.evaluate("document.fonts.ready")
    pg.evaluate("document.getAnimations().forEach(a => a.pause())")
    for i in range(frames):
        t = i * LOOP_MS / frames                # 0 .. one step short of a full loop -> seamless
        pg.evaluate("t => document.getAnimations().forEach(a => { a.currentTime = t })", t)
        pg.screenshot(path=str(tmp / f"frame_{i:02d}.png"), clip={"x": 0, "y": 0, "width": width, "height": height})
    b.close()

palette = tmp / "palette.png"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(tmp / "frame_%02d.png"),
                "-vf", "palettegen=max_colors=96:stats_mode=diff", str(palette)], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(tmp / "frame_%02d.png"), "-i", str(palette),
                "-lavfi", "paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle", "-loop", "0", str(out)], check=True)
print(f"{out} — {width}x{height}, {frames} frames @ {fps} fps, {out.stat().st_size // 1024} KB")
