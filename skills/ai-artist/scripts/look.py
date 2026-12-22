#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""Look at pictures without writing a script. Prints the path of one PNG, at most 1400 px wide, to keep viewing cheap.

  uv run look.py sheet   folder-or-pictures...            all on one page with names (--cell 240)
  uv run look.py pair    originals/ mine/                 same names side by side, original left (--only name,name)
  uv run look.py crop    a.png --box 100,50,400,300       one part, enlarged
  uv run look.py grid    a.png --box 100,50,400,300       the same with a pixel grid, to read coordinates
  uv run look.py overlay original.png mine.png            red = only mine is dark, cyan = only the original (--box)
  uv run look.py tones   a.png --line 100,50,100,300      colours along a line, as text (--n 30)

-o out.png chooses the file. Magenta backgrounds are shown as neutral grey-green."""
import argparse
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from art_set_score import BG, load

PICS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
WIDE = 1400


def files(paths):
    out = [f for p in map(Path, paths) for f in (sorted(p.rglob("*")) if p.is_dir() else [p]) if f.suffix.lower() in PICS]
    return out or sys.exit("no pictures found")


def flat(p):
    return Image.fromarray(load(p, Image.open(p).size)[0].astype("uint8"))


def page(items, cell):
    """items = [(label, [pictures])]"""
    k = len(items[0][1])
    while cell > 90 and -(-len(items) // max(1, WIDE // (k * cell))) * (cell + 14) > WIDE:      # keep the page square and small
        cell -= 10
    cols = max(1, min(WIDE // (k * cell), len(items)))
    o = Image.new("RGB", (cols * k * cell, -(-len(items) // cols) * (cell + 14)), (40, 40, 44))
    d = ImageDraw.Draw(o)
    for i, (n, ims) in enumerate(items):
        x, y = i % cols * k * cell, i // cols * (cell + 14)
        for j, im in enumerate(ims):
            im = im.copy()
            im.thumbnail((cell - 4, cell - 2))
            o.paste(im, (x + j * cell, y + 13))
        d.text((x + 2, y + 1), n[:cell * k // 6], fill=(235, 235, 235))
    return o


def cut(im, box):
    im = im.crop(box) if box else im
    s = min(WIDE / im.width, 1400 / im.height, 8)
    return im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS), s


def lines(im, box, s):
    x0, y0 = box[:2] if box else (0, 0)
    step = next(q for q in (5, 10, 20, 50, 100, 200, 500) if q * s >= 38)
    d = ImageDraw.Draw(im)
    for ax, o, n in ((0, x0, im.width), (1, y0, im.height)):
        for v in range(-(-o // step) * step, int(o + n / s) + 1, step):
            q = (v - o) * s
            d.line([(q, 0), (q, im.height)] if ax == 0 else [(0, q), (im.width, q)], fill=(255, 220, 0) if v % (step * 2) == 0 else (120, 110, 0))
            t = (q + 2, 1) if ax == 0 else (1, q + 1)
            d.rectangle(d.textbbox(t, str(v)), fill=(0, 0, 0))
            d.text(t, str(v), fill=(255, 255, 255))
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["sheet", "pair", "crop", "grid", "overlay", "tones"])
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--box", type=lambda t: tuple(map(int, t.split(","))))
    ap.add_argument("--line", type=lambda t: tuple(map(float, t.split(","))))
    ap.add_argument("--only")
    ap.add_argument("--cell", type=int, default=240)
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("-o", "--out", type=Path)
    a = ap.parse_args()
    if a.what == "tones":
        im = np.asarray(Image.open(a.paths[0]).convert("RGB")).astype(int)
        x0, y0, x1, y1 = a.line or ap.error("tones needs --line x0,y0,x1,y1")
        for t in np.linspace(0, 1, a.n):
            x, y = round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t)
            c = im[max(y - 1, 0):y + 2, max(x - 1, 0):x + 2].mean((0, 1)).round().astype(int)
            print(f"{x},{y}:#%02x%02x%02x" % tuple(c), end="  ")
        return print()
    if a.what == "sheet":
        f = files(a.paths)
        im = page([(p.stem, [flat(p)]) for p in f], a.cell)
    elif a.what == "pair":
        r, m = map(Path, a.paths)
        both = [(r, m)] if r.is_file() else [(p, m / p.name) for p in sorted(r.glob("*.png")) if (m / p.name).exists() and (not a.only or p.stem in a.only.split(","))]
        if not both:
            sys.exit("no pictures with the same names")
        cell = a.cell if len(both) > 3 else 460
        im = page([(p.stem, [flat(p), flat(q)]) for p, q in both], cell)
    elif a.what == "overlay":
        r = flat(a.paths[0])
        m = flat(a.paths[1]).resize(r.size)
        x, y = (np.asarray(i.convert("L")) for i in (r, m))
        im, s = cut(Image.fromarray(np.dstack([x, y, y])), a.box)
        lines(im, a.box, s)
    else:
        im, s = cut(flat(a.paths[0]), a.box)
        if a.what == "grid":
            lines(im, a.box, s)
    out = a.out or Path(tempfile.mkdtemp(prefix="look_")) / f"{a.what}.png"
    im.save(out)
    print(out, f"{im.width}x{im.height}")


if __name__ == "__main__":
    main()
