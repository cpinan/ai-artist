#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pillow", "numpy"]
# ///
"""Presentation board: finished pictures of any style in titled panels on one page, like a studio's asset sheet.

  uv run board.py example > board.json
  uv run board.py board.json -o board.png         paths in the file start at the file's own folder

A panel = {"title", "box": [x, y, w, h], "items": [picture, ...]}. Pictures stand in one row on a common ground line and fill the panel.
An item can also be {"img": file, "h": 0.6, "label": "Boost"}: h = height compared with its neighbours. "rows": 2 breaks into rows.
Only for showing work. The game gets the separate files."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = Path(__file__).resolve().parent.parent / "fonts/ChakraPetch-Bold.ttf"
EXAMPLE = {"size": [1536, 1024], "back": ["#1b2440", "#0f1629"], "line": "#46557f", "title_back": "#121a33", "text": "#eef2ff", "shadow": True,
           "panels": [{"title": "PLAYER SHIP", "box": [20, 30, 740, 320], "items": ["views/ship_nose.png", {"img": "views/ship_top.png", "h": 1.2}]},
                      {"title": "PICKUPS", "box": [780, 30, 736, 320], "items": [{"img": "views/boost_face.png", "label": "Boost"}, {"img": "views/repair_face.png", "label": "Repair"}]}]}


def rgb(c):
    return tuple(int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))


def panel(im, p, o, base):
    x, y, w, h = p["box"]
    d = ImageDraw.Draw(im, "RGBA")
    if p.get("frame", True):
        d.rounded_rectangle((x, y, x + w, y + h), 14, (*rgb(o["title_back"]), 70), (*rgb(o["line"]), 255), 2)
    top = 0
    if p.get("title"):
        f = ImageFont.truetype(str(FONT), 21)
        tw, top = f.getlength(p["title"]), 26
        d.rounded_rectangle((x - 2, y - 14, x + tw + 34, y + 20), 16, rgb(o["title_back"]), rgb(o["line"]), 2)
        d.text((x + 16, y + 3), p["title"], rgb(o["text"]), f, "lm")
    items = [i if isinstance(i, dict) else {"img": i} for i in p["items"]]
    rows = p.get("rows", 1)
    per, gap, pad = -(-len(items) // rows), 16, 14
    lab = 26 if any(i.get("label") for i in items) else 0
    rh = (h - top - 2 * pad - (rows - 1) * gap) / rows
    for r in range(rows):
        row = []
        for i in items[r * per:(r + 1) * per]:
            f = base / i["img"]
            if not f.exists():
                sys.exit(f"{p.get('title')}: {f} does not exist")
            a = Image.open(f).convert("RGBA")
            a = a.crop(a.getchannel("A").point(lambda v: 255 * (v > 0)).getbbox() or (0, 0, *a.size))
            row.append((a, i.get("h", 1) / a.height, i))
        k = min((w - 2 * pad - gap * (len(row) - 1)) / sum(a.width * s for a, s, _ in row), (rh - lab) / max(i.get("h", 1) for _, _, i in row))
        free = (w - 2 * pad - sum(a.width * s * k for a, s, _ in row)) / (len(row) + 1)
        cx, floor = x + pad + free, y + top + pad + r * (rh + gap) + (rh - lab + k * max(i.get("h", 1) for _, _, i in row)) / 2
        for a, s, i in row:
            b = a.resize((max(1, round(a.width * s * k)), max(1, round(a.height * s * k))), Image.LANCZOS)
            if o["shadow"] and p.get("shadow", True):        # a soft dark spot keeps things on the ground
                q = Image.new("RGBA", im.size)
                ImageDraw.Draw(q).ellipse((cx + b.width * .06, floor - b.width * .05, cx + b.width * .94, floor + b.width * .05), (4, 6, 16, 150))
                im.alpha_composite(q.filter(ImageFilter.GaussianBlur(7)))
            im.alpha_composite(b, (round(cx), round(floor - b.height)))
            if i.get("label"):
                ImageDraw.Draw(im).text((cx + b.width / 2, floor + 16), i["label"], rgb(o["text"]), ImageFont.truetype(str(FONT), 18), "mm")
            cx += b.width + free


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("spec"), p.add_argument("-o", "--out")
    a = p.parse_args()
    if a.spec == "example":
        return print(json.dumps(EXAMPLE, indent=1))
    if not a.out:
        sys.exit("-o is needed")
    o = EXAMPLE | json.loads(Path(a.spec).read_text())
    W, H = o["size"]
    t = np.linspace(0, 1, H)[:, None, None]
    im = Image.fromarray(np.broadcast_to((np.array(rgb(o["back"][0])) * (1 - t) + np.array(rgb(o["back"][1])) * t), (H, W, 3)).astype("uint8")).convert("RGBA")
    for q in o["panels"]:
        x, y, w, h = q["box"]
        if x < 0 or y < 0 or x + w > W or y + h > H:
            sys.exit(f"{q.get('title')}: the box leaves the page")
        panel(im, q, o, Path(a.spec).resolve().parent)
    im.convert("RGB").save(a.out)
    print(f"{a.out} {W}x{H}, {len(o['panels'])} panels")


if __name__ == "__main__":
    main()
