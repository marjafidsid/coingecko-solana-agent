#!/usr/bin/env python3
"""Render terminal-style SVG screenshots from text files (UTF-8, GitHub-safe).

Usage: python tools/render_svg.py <input.txt> <output.svg> [--title TEXT]
"""

import argparse
import html

BG = "#0d1117"
FG = "#e6edf3"
GREEN = "#3fb950"
YELLOW = "#d29922"
RED = "#ff7b72"
CYAN = "#58a6ff"
DIM = "#8b949e"
FONT = "DejaVu Sans Mono, monospace"

# DejaVu has no color-emoji glyphs; map them to ASCII markers for rendering.
EMOJI_MAP = {"🔴": "[!!]", "🟡": "[!]", "ℹ️": "[i]", "ℹ": "[i]", "✅": "[OK]", "❌": "[X]"}


def sanitize(text):
    for k, v in EMOJI_MAP.items():
        text = text.replace(k, v)
    return text


def color_for(line):
    if line.startswith("$ "):
        return GREEN
    if line.startswith("===") or line.startswith("# "):
        return CYAN
    if "🔴" in line or "AVOID" in line:
        return RED
    if "🟡" in line or "RISKY" in line:
        return YELLOW
    return FG


def render(lines, out_path, title=None, font_size=15, width=900):
    lh = font_size + 8
    content_h = 70 + lh * len(lines) + 16
    height = max(content_h, 120)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'font-family="{FONT}" font-size="{font_size}">',
        f'<rect width="100%" height="100%" rx="8" fill="{BG}"/>',
        f'<circle cx="28" cy="26" r="6" fill="#ff5f56"/>',
        f'<circle cx="52" cy="26" r="6" fill="#ffbd2e"/>',
        f'<circle cx="76" cy="26" r="6" fill="#27c93f"/>',
    ]
    if title:
        parts.append(f'<text x="104" y="31" fill="{DIM}">{html.escape(title)}</text>')
    parts.append(f'<line x1="0" y1="48" x2="{width}" y2="48" stroke="#30363d"/>')
    y = 70
    for line in lines:
        parts.append(
            f'<text x="24" y="{y}" fill="{color_for(line)}">{html.escape(sanitize(line))}</text>'
        )
        y += lh
    parts.append("</svg>")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))
    print(f"wrote {out_path} ({width}x{height})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--title")
    ap.add_argument("--font-size", type=int, default=15)
    ap.add_argument("--width", type=int, default=900)
    args = ap.parse_args()
    with open(args.input, encoding="utf-8") as f:
        lines = f.read().splitlines()
    render(lines, args.output, title=args.title, font_size=args.font_size, width=args.width)


if __name__ == "__main__":
    main()
