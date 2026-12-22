#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""Score a folder of redrawn pictures against the originals with the same file names.

    uv run art_set_score.py originals/ mine/ sheet.png

Backgrounds may be transparent or magenta. Magenta is removed at full size, before shrinking, so it cannot tint the edges.
shape = overlap of the outlines (100 for a full picture). colour = 100 minus the mean difference. detail = local pattern match (SSIM).
Pictures are compared 512 px wide. Read all three: colour alone stays above 90 even for a poor copy. Sheet: original left, mine right.

Below each weak picture it says where the lines are off and how far to move them, in pixels of the original. It keeps the scores of
earlier rounds in mine/scores.json, shows the change, and says when more rounds stop paying off."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as N

BG = np.array([110, 120, 110.])


def load(path, size=None):
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im).astype(float)
    c, solid = a[..., :3], a[..., 3] / 255
    if np.abs(c[2, 2] - [255, 0, 255]).max() < 60 and a[2, 2, 3] > 200:
        key = (np.minimum(c[..., 0], c[..., 2]) - c[..., 1]) > 90
        solid = 1. - N.binary_dilation(key, iterations=1)
    size = size or tuple(round(s * 512 / max(im.size)) for s in im.size)
    flat = Image.fromarray((c * solid[..., None] + BG * (1 - solid[..., None])).astype("uint8")).resize(size, Image.LANCZOS)
    m = Image.fromarray((solid * 255).astype("uint8")).resize(size, Image.LANCZOS)
    return np.asarray(flat).astype(float), np.asarray(m) > 127, size


def score(ref, mine):
    a, A, size = load(ref)
    b, B, _ = load(mine, size)
    U = A | B
    g = lambda i: N.gaussian_filter(i, 2.5)
    x, y = a.mean(2) / 255, b.mean(2) / 255
    mx, my = g(x), g(y)
    s = ((2 * mx * my + 1e-4) * (2 * (g(x * y) - mx * my) + 9e-4)) / ((mx ** 2 + my ** 2 + 1e-4) * (g(x * x) - mx ** 2 + g(y * y) - my ** 2 + 9e-4))
    return ((A & B).sum() / U.sum() * 100, 100 - np.abs(a - b)[U].mean() / 2.55, s[U].mean() * 100), (a, b)


def hints(a, b, k, most=4):
    """Find areas where moving my picture a little fits much better. k = original pixels for one compared pixel."""
    x, y = (N.gaussian_filter(i.mean(2), 1) for i in (a, b))
    H, W = x.shape
    out, c = [], min(64, H // 2, W // 2)
    m = min(14, c // 3)
    for y0 in range(m, H - c - m + 1, c // 2):
        for x0 in range(m, W - c - m + 1, c // 2):
            p = x[y0:y0 + c, x0:x0 + c]
            if p.std() < 8:
                continue
            err = lambda i, j: ((p - y[y0 + j:y0 + j + c, x0 + i:x0 + i + c]) ** 2).mean()
            e = {(i, j): err(i, j) for i in range(-m, m + 1, 2) for j in range(-m, m + 1, 2)}
            i, j = min(e, key=e.get)                               # coarse, then fine
            e |= {(q, s): err(q, s) for q in range(max(i - 1, -m), min(i + 1, m) + 1) for s in range(max(j - 1, -m), min(j + 1, m) + 1)}
            (i, j), v = min(e.items(), key=lambda q: q[1])
            if v < .6 * e[0, 0] and e[0, 0] > 60 and abs(i) + abs(j) > 0:
                out.append((e[0, 0] - v, x0, y0, -i, -j))
    picked = []
    for q in sorted(out, reverse=True):
        if all(abs(q[1] - o[1]) >= c or abs(q[2] - o[2]) >= c for o in picked):
            picked.append(q)
    say = lambda v, p, n: f"{abs(v) * k:.0f} px {p if v > 0 else n}"
    return [f"x {x0 * k:.0f}-{(x0 + c) * k:.0f}, y {y0 * k:.0f}-{(y0 + c) * k:.0f}: move mine " + " and ".join(t for t in (dx and say(dx, "right", "left"), dy and say(dy, "down", "up")) if t) for _, x0, y0, dx, dy in picked[:most]]


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    R, M = map(Path, sys.argv[1:3])
    rows, pics, names = [], [], []
    log = M / "scores.json"
    past = json.loads(log.read_text()) if log.exists() else []
    last = past[-1] if past else {}
    show = lambda n, v: print(f"{n:22s} shape {v[0]:5.1f}  colour {v[1]:5.1f}  detail {v[2]:5.1f}  average {np.mean(v):5.1f}" + (f"  ({np.mean(v) - last[n]:+.1f})" if n in last and abs(np.mean(v) - last[n]) >= .1 else ""))
    for p in sorted(M.glob("*.png")):
        if (R / p.name).exists():
            v, ab = score(R / p.name, p)
            rows.append(v)
            pics.append(ab)
            names.append(p.stem)
            show(p.stem, v)
            if np.mean(v) < 90:
                for h in hints(*ab, max(Image.open(R / p.name).size) / 512):
                    print("    " + h)
    if not rows:
        sys.exit("no pictures with the same names")
    show("ALL", np.mean(rows, 0))
    now = {n: round(float(np.mean(v)), 1) for n, v in zip(names, rows)} | {"ALL": round(float(np.mean(rows)), 1)}
    if last and now != last and now["ALL"] - last["ALL"] < 1 and set(now) == set(last):
        print("Less than 1 point better than the last round: stop here, or change the method and not the numbers.")
    if now != last:
        log.write_text(json.dumps([*past, now], indent=1))
    if len(sys.argv) < 4:
        sys.exit()
    c, W = 240, 4
    o = Image.new("RGB", (W * 2 * c, -(-len(pics) // W) * (c + 4)), (40, 40, 40))
    for i, ab in enumerate(pics):
        for k, z in enumerate(ab):
            im = Image.fromarray(z.astype("uint8"))
            im.thumbnail((c - 3, c))
            o.paste(im, (i % W * 2 * c + k * c, i // W * (c + 4)))
    o.save(sys.argv[3])
