#!/usr/bin/env python3
"""Build the demo video: title card + terminal scenes -> mp4 (<=3 min).

Usage: python tools/build_video.py
Output: demo/demo-video.mp4 (1280x720, ~85s, no audio)
"""

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_frames import render_terminal, render_title_card  # noqa: E402

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES = os.path.join(BASE, "demo", "frames")
os.makedirs(FRAMES, exist_ok=True)

# (kind, content, seconds)
SCENES = [
    ("title", (["SolScreener", "Solana Token Screener Agent"],
               "Live CoinGecko data + on-chain Solana checks — no wallet, no signing"), 5),
    ("term", ("solscreener — trending", None), 0),  # filled from scenes.txt below
]

# Parse scenes.txt: "## title" starts a scene, rest is terminal text.
with open(os.path.join(BASE, "demo", "scenes.txt"), encoding="utf-8") as f:
    raw = f.read()
scenes = []
cur = {"title": "", "lines": []}
for line in raw.splitlines():
    if line.startswith("## "):
        if cur["lines"] or cur["title"]:
            scenes.append(cur)
        cur = {"title": line[3:].strip(), "lines": []}
    else:
        cur["lines"].append(line)
if cur["lines"] or cur["title"]:
    scenes.append(cur)

# Durations per terminal scene (seconds) — order: scan, check, trending, report.
DURATIONS = [22, 18, 14, 12]

segments = []  # (png_path, seconds)

# Title card
title_png = os.path.join(FRAMES, "frame_000_title.png")
render_title_card(["SolScreener", "Solana Token Screener Agent"],
                  title_png,
                  sub="Live CoinGecko data + on-chain Solana checks")
segments.append((title_png, 5))

for i, scene in enumerate(scenes):
    path = os.path.join(FRAMES, f"frame_{i+1:03d}.png")
    render_terminal(scene["lines"], path, title=scene["title"], font_size=21)
    segments.append((path, DURATIONS[i] if i < len(DURATIONS) else 12))

# "How it works" card
how_png = os.path.join(FRAMES, "frame_090_how.png")
render_title_card(["CoinGecko API  →  score  →  verdict"],
                  how_png,
                  sub="Mint & freeze authority verified on Solana RPC — every figure traceable")
segments.append((how_png, 7))

# End card
end_png = os.path.join(FRAMES, "frame_091_end.png")
render_title_card(["SolScreener", "github.com/marjafidsid/coingecko-solana-agent"],
                  end_png,
                  sub="Superteam Earn — Long Tail: AI Agents with Coingecko Data")
segments.append((end_png, 7))

# Build ffmpeg concat input
concat_path = os.path.join(FRAMES, "concat.txt")
with open(concat_path, "w", encoding="utf-8") as f:
    for path, dur in segments:
        f.write(f"file '{path}'\nduration {dur}\n")
    # repeat last frame so concat doesn't drop the final segment
    f.write(f"file '{segments[-1][0]}'\n")

out = os.path.join(BASE, "demo", "demo-video.mp4")
cmd = [
    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_path,
    "-vf", "scale=1280:720,format=yuv420p", "-c:v", "libx264",
    "-r", "30", "-pix_fmt", "yuv420p", out,
]
print(" ".join(cmd))
subprocess.run(cmd, check=True)
total = sum(d for _, d in segments)
print(f"wrote {out} ({total}s total)")
