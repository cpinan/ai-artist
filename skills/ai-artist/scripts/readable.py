#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""Can a player read it? Checks game art against its background at game size. Reasons and sources: references/best-practices.md.

  uv run readable.py look a.png b.png --back "#1b2440" --height 64 -o read.png     contrast, squint test, colour blindness, look-alikes
  uv run readable.py look sprites/ --back level.png --height 64 -o read.png        --back can be a screenshot of the level
  uv run readable.py text "#12203a" "#e3f7ea" [--large]                            contrast of text or a HUD part: 4.5, large 3
  uv run readable.py flash fx/burst.png --frames 12 --fps 24 --screen 0.3 --back "#1b2440" [--loop]    flashes for each second

FAIL ends with exit code 1. WARN is a hint: look at the picture. The flash check follows XAG 118 but does not replace the Harding test."""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as N

DEUTAN = np.array([[.367322, .860646, -.227968], [.280085, .672501, .047413], [-.011820, .042940, .968881]])      # Machado 2009, full strength, linear light
LUM = np.array([.2126, .7152, .0722])


def lin(v):
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055)


def ratio(a, b):
    a, b = np.maximum(a, b), np.minimum(a, b)
    return (a + .05) / (b + .05)


def colour(c):
    try:
        return np.array([int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    except ValueError:
        sys.exit(f"{c!r} is not a colour like #1b2440")


def lab(rgb):
    x = lin(rgb) @ np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]]).T / np.array([.9505, 1, 1.089])
    f = np.where(x > .008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def back(c, w, h):
    if not Path(c).exists():
        return np.broadcast_to(colour(c), (h, w, 3)).copy()
    im = Image.open(c).convert("RGB")
    k = max(w / im.width, h / im.height, 1)
    im = im.resize((round(im.width * k), round(im.height * k)))
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return np.asarray(im.crop((x, y, x + w, y + h)), float) / 255


def look(o):
    files = [f for p in map(Path, o.pictures) for f in (sorted(p.glob("*.png")) if p.is_dir() else [p])]
    if not files:
        sys.exit("no pictures found")
    info, tiles = [], []
    for f in files:
        im = Image.open(f).convert("RGBA")
        box = im.getchannel("A").point(lambda v: 255 * (v > 100)).getbbox()
        if not box:
            sys.exit(f"{f}: the picture is empty, or has no solid part")
        im = im.crop(box)
        im = im.resize((max(3, round(im.width * o.height / im.height)), o.height), Image.BOX)
        pad = max(4, o.height // 6)
        a = np.pad(np.asarray(im, float) / 255, ((pad, pad), (pad, pad), (0, 0)))
        h, w = a.shape[:2]
        b, al = back(o.back, w, h), a[..., 3:]
        c = a[..., :3] * al + b * (1 - al)
        solid = al[..., 0] > .5
        ring = solid & ~N.binary_erosion(solid, iterations=max(1, o.height // 24))
        near = N.binary_dilation(solid, iterations=pad // 2) & ~solid
        bg = np.median((lin(b) @ LUM)[near])
        L = lin(c) @ LUM
        edge = float((ratio(L[ring], bg) >= 3).mean())        # share of the outline that stands out from what is behind it
        inside = np.percentile(L[solid], [5, 95])
        cvd = srgb(lin(c) @ DEUTAN.T)
        shape = np.asarray(Image.fromarray(solid[pad:-pad, pad:-pad]).convert("L").resize((48, 48))) > 127
        col = lab(cvd)[solid]
        info.append((f.stem, shape, w / h, np.median(col[np.argsort(-np.hypot(col[:, 1], col[:, 2]))[:max(1, len(col) // 3)]], axis=0)))
        warn = []
        if edge < .25:
            warn.append(f"only {edge:.0%} of the outline has contrast 3 with the background: add a lighter rim, an outline or a glow")
        if ratio(*inside) < 2:
            warn.append("nearly one brightness inside: it reads as a flat patch")
        print(f"{'WARN' if warn else 'ok  '} {f.name}: outline {edge:.0%}, brightness range {ratio(*inside):.1f}:1" + "".join("; " + x for x in warn))
        g = lambda v: np.repeat(srgb(v)[..., None], 3, -1)
        small = N.gaussian_filter(c, (o.height * .04, o.height * .04, 0))
        tiles.append((f.stem, [c, g(L), small, cvd, np.where(solid[..., None], 0., .85) * np.ones(3)]))
    for i in range(len(info)):
        for j in range(i):
            (n, s, r, c), (m, t, q, d) = info[i], info[j]
            same, far = (s & t).sum() / max(1, (s | t).sum()), float(np.linalg.norm(c - d))
            if same > .8 and .75 < r / q < 1.33 and far < 20:
                print(f"WARN {m} and {n}: same outline ({same:.0%}) and nearly one colour for a colour-blind player (distance {far:.0f}). Fine for variants; if they mean different things, change shape or icon")
    if o.out:
        k = max(1, min(3, 200 // o.height))
        cw = max(t[1][0].shape[1] for t in tiles) * k + 10
        hs = tiles[0][1][0].shape[0] * k + 24
        s = Image.new("RGB", (cw * 5, hs * len(tiles) + 18), "#26262b")
        d = ImageDraw.Draw(s)
        for i, n in enumerate(("game", "grey", "squint", "colour-blind", "outline")):
            d.text((i * cw + 3, 3), n, "#ffffff")
        for r, (n, t) in enumerate(tiles):
            d.text((3, 18 + r * hs), n, "#c8c8d0")
            for i, x in enumerate(t):
                q = Image.fromarray((np.clip(x, 0, 1) * 255).astype("uint8"))
                s.paste(q.resize((q.width * k, q.height * k), 0), (i * cw, 32 + r * hs))
        s.save(o.out), print(o.out)
    return 0


def text(o):
    r, need = float(ratio(lin(colour(o.front)) @ LUM, lin(colour(o.behind)) @ LUM)), 3 if o.large else 4.5
    print(f"{'ok  ' if r >= need else 'FAIL'} contrast {r:.1f}:1, needed {need}:1")
    return int(r < need)


def flash(o):
    im = Image.open(o.sheet).convert("RGBA")
    if im.width % o.frames:
        sys.exit(f"{im.width} px is not a multiple of {o.frames} frames")
    w = im.width // o.frames
    fr = [np.asarray(im.crop((i * w, 0, i * w + w, im.height)).resize((64, max(1, round(64 * im.height / w))), Image.BOX), float) / 255 for i in range(o.frames)]
    b = colour(o.back)
    S = np.stack([lin(a[..., :3] * a[..., 3:] + b * (1 - a[..., 3:])) for a in fr] * (max(1, round(o.fps / o.frames)) + 1 if o.loop else 1))
    if not o.loop:                                          # before and after a one-shot the player sees only the background
        z = np.broadcast_to(lin(b), S[:1].shape)
        S = np.concatenate([z, S, z])
    red = (S[..., 0] / np.maximum(S.sum(-1), 1e-6) >= .8)

    def pairs(V, step, ok):
        """Highest number of up-and-down pairs in any second, for each point of the picture."""
        lo = hi = V[0]
        way, turn = np.zeros(V.shape[1:]), np.zeros(V.shape)
        lo, hi = lo.copy(), hi.copy()
        for i in range(1, len(V)):
            up, dn = (V[i] - lo >= step) & (way != 1) & ok(lo, i), (hi - V[i] >= step) & (way != -1) & ok(V[i], i)
            turn[i] = up | dn
            way = np.where(up, 1, np.where(dn, -1, way))
            lo, hi = np.where(up | dn, V[i], np.minimum(lo, V[i])), np.where(up | dn, V[i], np.maximum(hi, V[i]))
        n = max(1, round(o.fps))
        return max(((turn[i:i + n].sum(0) / 2) for i in range(max(1, len(V) - n + 1))), key=lambda t: t.sum())
    bad = 0
    for name, V, step, ok in (("light", S @ LUM, .1, lambda dark, i: dark < .8), ("red", (S[..., 0] - S[..., 1] - S[..., 2]).clip(0) * 320, 20, lambda dark, i: red[i] | red[i - 1])):
        t = pairs(V, step, ok)
        area = float((t > 3).mean()) * o.screen
        bad |= area >= .2
        print(f"{'FAIL' if area >= .2 else 'ok  '} {name}: up to {t.max():.1f} flashes a second, more than 3 on {area:.0%} of the screen (limit 20%)")
    return int(bad)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="do", required=True)
    a = s.add_parser("look")
    a.add_argument("pictures", nargs="+"), a.add_argument("--back", required=True), a.add_argument("--height", type=int, default=64), a.add_argument("-o", "--out")
    a = s.add_parser("text")
    a.add_argument("front"), a.add_argument("behind"), a.add_argument("--large", action="store_true")
    a = s.add_parser("flash")
    a.add_argument("sheet"), a.add_argument("--frames", type=int, required=True), a.add_argument("--fps", type=float, default=24), a.add_argument("--screen", type=float, default=1, help="share of the screen that the effect covers"), a.add_argument("--back", default="#000000"), a.add_argument("--loop", action="store_true")
    o = p.parse_args()
    sys.exit({"look": look, "text": text, "flash": flash}[o.do](o))


if __name__ == "__main__":
    main()
