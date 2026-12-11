#!/usr/bin/env python3
"""Render terminal-style PNG frames from text (screenshots + demo video).

Usage:
    python tools/render_frames.py <input.txt> <output.png> [--title TEXT] [--w 1280] [--h 720]
    python tools/render_frames.py --video-frames <frames_dir> <script.txt>

The demo video is built from a small script of (title, body-text) scenes:
each scene renders one PNG; ffmpeg stitches them into an mp4.
"""

import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
BG = (13, 17, 23)
FG = (230, 237, 243)
GREEN = (63, 185, 80)
YELLOW = (210, 153, 34)
CYAN = (88, 166, 255)
DIM = (139, 148, 158)

# DejaVu has no color-emoji glyphs; map them to ASCII markers for rendering.
EMOJI_MAP = {"🔴": "[!!]", "🟡": "[!]", "ℹ️": "[i]", "ℹ": "[i]", "✅": "[OK]", "❌": "[X]"}


def sanitize(text):
    for k, v in EMOJI_MAP.items():
        text = text.replace(k, v)
    return text


def _font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT, size)


def render_terminal(lines, out_path, width=1280, height=720, title=None, font_size=22):
    img = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(img)
    # window dots
    for i, color in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([24 + i * 28, 20, 40 + i * 28, 36], fill=color)
    if title:
        d.text((120, 18), title, font=_font(20, bold=True), fill=DIM)
    d.line([(0, 52), (width, 52)], fill=(48, 54, 61), width=1)
    font = _font(font_size)
    lh = font_size + 10
    y = 70
    for line in lines:
        if y + lh > height - 20:
            break
        color = FG
        text = sanitize(line)
        if line.startswith("$ "):
            color = GREEN
        elif line.startswith("===") or line.startswith("# "):
            color = CYAN
        elif "🔴" in line or "AVOID" in line:
            color = (255, 123, 114)
        elif "🟡" in line or "RISKY" in line:
            color = YELLOW
        d.text((28, y), text, font=font, fill=color)
        y += lh
    img.save(out_path)
    return out_path


def render_title_card(text_lines, out_path, width=1280, height=720, sub=None):
    img = Image.new("RGB", (width, height), (10, 20, 16))
    d = ImageDraw.Draw(img)
    y = height // 2 - 90
    for line in text_lines:
        f = _font(64, bold=True)
        w = d.textlength(line, font=f)
        d.text(((width - w) / 2, y), line, font=f, fill=(63, 185, 80))
        y += 84
    if sub:
        f = _font(28)
        w = d.textlength(sub, font=f)
        d.text(((width - w) / 2, y + 20), sub, font=f, fill=DIM)
    img.save(out_path)
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", help="Text file with terminal lines, or scene script for --video-frames")
    ap.add_argument("output")
    ap.add_argument("--title")
    ap.add_argument("--w", type=int, default=1280)
    ap.add_argument("--h", type=int, default=720)
    ap.add_argument("--font-size", type=int, default=22)
    ap.add_argument("--video-frames", action="store_true",
                    help="Input is a scene script: lines starting with '## ' are scene titles, "
                         "blank line separates scenes; each scene becomes frame_NNN.png in output dir.")
    args = ap.parse_args()

    with open(args.input, encoding="utf-8") as f:
        content = f.read()

    if args.video_frames:
        os.makedirs(args.output, exist_ok=True)
        scenes = []
        current = {"title": "", "lines": []}
        for line in content.splitlines():
            if line.startswith("## "):
                if current["lines"] or current["title"]:
                    scenes.append(current)
                current = {"title": line[3:].strip(), "lines": []}
            else:
                current["lines"].append(line)
        if current["lines"] or current["title"]:
            scenes.append(current)
        for i, scene in enumerate(scenes):
            path = os.path.join(args.output, f"frame_{i:03d}.png")
            render_terminal(scene["lines"], path, width=args.w, height=args.h,
                            title=scene["title"], font_size=args.font_size)
            print(f"wrote {path}")
    else:
        render_terminal(content.splitlines(), args.output, width=args.w, height=args.h,
                        title=args.title, font_size=args.font_size)
        print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
