#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""HUD parts and light effects that belong to a neon3d.py set. Look and rules: references/neon-toy.md.

  uv run neon2d.py hud example > hud.json       then   uv run neon2d.py hud hud.json -o ui/       needs Google Chrome
  uv run neon2d.py fx -o fx/ --effects ring,burst,trail,pillar --colours pink,mint,blue --size 256 --frames 12

HUD: light plates with dark text, so they read on a dark game. Every part is also written empty (*_blank.png): the game writes the numbers.
Effects: <effect>_<colour>.png = frames in one row, transparent, plus <effect>_<colour>_still.png at the peak.
ring and burst are one-shots: brightest within the first quarter, then a slow fade. trail and pillar are loops."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vec import Svg, box, ellipse, mix, pts, render, slant  # noqa: E402

GLOW = {"pink": "#ff3d9e", "mint": "#3dffa0", "blue": "#2fb4ff", "red": "#ff3434", "amber": "#ff8a1e"}
HUD = {"plate": "#e3f7ea", "edge": "#8fd3b0", "text": "#12203a", "empty": "#b4c4c2", "size": 64,
       "parts": [{"name": "time", "kind": "value", "icon": "clock", "text": "1:32"}, {"name": "distance", "kind": "value", "icon": "flag", "text": "1.9 km"},
                 {"name": "health", "kind": "bar", "icon": "heart", "colour": "#f0288f", "full": 5, "of": 5}, {"name": "energy", "kind": "bar", "icon": "bolt", "colour": "#18a0f0", "full": 2, "of": 4},
                 {"name": "speed", "kind": "value", "icon": "speed", "text": "29 km/h"}, {"name": "hint", "kind": "keys", "keys": ["W", "S"], "text": "Rise and dip"},
                 {"name": "logo", "kind": "logo", "lines": ["ORBIT", "COURIER"], "colours": ["#d9f6ff", "#ff4fa8"]}]}


def icon(s, kind, x, y, r, c, paper):
    if kind == "clock":
        s.path(ellipse(x, y, r * .86), "none", c, r * .24).path(f"M{x} {y - r * .5}V{y}L{x + r * .36} {y + r * .22}", "none", c, r * .22)
    elif kind == "heart":
        s.path(f"M{x} {y + r * .85}C{x - r * 1.5} {y - r * .1} {x - r * .75} {y - r * 1.2} {x} {y - r * .4}C{x + r * .75} {y - r * 1.2} {x + r * 1.5} {y - r * .1} {x} {y + r * .85}Z", "#f0288f", c, r * .16)
    elif kind == "bolt":
        s.path(pts([(x + a * r, y + b * r) for a, b in ((.2, -1), (-.65, .15), (-.08, .15), (-.25, 1), (.65, -.2), (.1, -.2))]), c)
    elif kind == "flag":
        s.path(f"M{x - r * .8} {y - r * .85}L{x - r * .45} {y + r * .95}", "none", c, r * .2)
        k = r * .4
        for i in range(4):
            for j in range(3):
                a, b = x - r * .72 + i * k + j * k * .2, y - r * .85 + j * k
                s.path(slant(a, b, k, k, -k * .2) if (i + j) % 2 == 0 else pts([(a, b), (a + k, b), (a + k * 1.2, b + k), (a + k * .2, b + k)]), c if (i + j) % 2 == 0 else paper)
    elif kind == "speed":
        s.path(f"M{x - r * .85} {y + r * .5}A{r * .95} {r * .95} 0 1 1 {x + r * .85} {y + r * .5}", "none", c, r * .24).path(f"M{x} {y + r * .1}L{x + r * .45} {y - r * .4}", "none", c, r * .24)
    else:
        sys.exit(f"unknown icon {kind!r}: clock, heart, bolt, flag, speed")


def hud(spec, out):
    o = HUD | spec
    h, pics = o["size"], {}
    font = "ChakraPetch-Bold"
    for p in o["parts"]:
        t, k = p.get("text", ""), p["kind"]
        if k == "logo":
            a, b = p["lines"]
            n = max(len(a), len(b))
            w, s = n * h * 1.02 + h, Svg(round(n * h * 1.02 + h), round(h * 3))
            s.path(ellipse(w / 2, h * 1.5, w * .47, h * 1.05), "none", mix(o["edge"], "#ffffff", .1), h * .07, extra=f'transform="rotate(-12 {w / 2} {h * 1.5})"')
            for i, (q, c) in enumerate(zip((a, b), p["colours"])):
                s.text(w / 2 + (i - .5) * h * .3, h * (1.38 + i * 1.02), q, h * 1.12, c, "RussoOne-Regular", h * .12, h * .1, "#0b0d20", "middle", 10, light="#ffffff" if i == 0 else mix(c, "#ffffff", .45))
            pics[f"{p['name']}.png"] = s
            continue
        cell, w = h * .42, {"value": h * 1.35 + len(t) * h * .36, "bar": h * 1.2 + p.get("of", 0) * h * .5, "keys": h * .4 + len(p.get("keys", [])) * h * .85 + len(t) * h * .31}.get(k) or sys.exit(f"unknown HUD kind {k!r}: value, bar, keys, logo")
        for blank in (False, True):
            s = Svg(round(w + 8), h + 8)
            s.path(box(4, 4, w, h, h * .36), o["edge"]).path(box(4 + h * .05, 4 + h * .05, w - h * .1, h - h * .1, h * .32), o["plate"])
            y = 4 + h / 2
            if k == "keys":
                x = 4 + h * .3
                for q in p["keys"]:
                    s.path(box(x, y - h * .32, h * .64, h * .64, h * .13), o["text"]).text(x + h * .32, y + h * .18, "" if blank else q, h * .5, o["plate"], font, anchor="middle")
                    x += h * .8
                if not blank:
                    s.text(x + h * .02, y + h * .18, t, h * .52, o["text"], font)
            else:
                icon(s, p["icon"], 4 + h * .62, y, h * .28, o["text"], o["plate"])
                if k == "bar":                              # filled cells also have an outline, so the amount reads without colour
                    for i in range(p["of"]):
                        full = i < p["full"] and not blank
                        s.path(slant(4 + h * 1.08 + i * h * .5, y - h * .22, cell, h * .44, h * .09), p["colour"] if full else o["empty"], o["text"] if full else mix(o["empty"], o["text"], .35), h * .035)
                elif not blank:
                    s.text(4 + h * 1.15, y + h * .2, t, h * .58, o["text"], font)
            pics[f"{p['name']}{'_blank' if blank else ''}.png"] = s
    render(pics, out, scale=2, keep_svg=False)
    print(f"{len(pics)} HUD pictures in {out}")


def paint(L, colour, white):
    """Light amount to a transparent picture: colour outside, near white where it is strongest. Opacity follows the light."""
    c = np.array([int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    k = np.clip(white, 0, 1)[..., None]
    return np.dstack([c * (1 - k) + (c * .12 + .88) * k, np.clip(L, 0, 1)])


def effect(name, colour, n, S, seed=4):
    K = 2 * S
    y, x = np.mgrid[0:K, 0:K] / K * 2 - 1
    y, out = -y, []
    rnd = np.random.default_rng(seed)
    dots = [(rnd.uniform(0, 2 * np.pi), rnd.uniform(.35, .92), rnd.uniform(.35, 1), rnd.uniform(0, 1)) for _ in range(26)]
    r, a = np.hypot(x, y), np.arctan2(y, x)
    for i in range(n):
        t, core, soft = i / max(1, n - 1), np.zeros((K, K)), np.zeros((K, K))
        go, fade = 1 - (1 - t) ** 3, (min(1, .45 + t / .2) if t < .2 else (1 - (t - .2) / .8) ** 1.5)
        if name == "ring":                                  # flat on the ground, seen from the game camera
            e = np.hypot(x, (y + .1) * 2.6)
            for q, w in ((.25 + .55 * go, .022), (.12 + .4 * go, .012)):
                core += np.exp(-((e - q) / w) ** 2) * fade
            soft += np.exp(-((e - .25 - .55 * go) / .1) ** 2) * .4 * fade
        elif name == "burst":
            for b, d, s, _ in dots:                          # shards: long and thin first, then shorter
                q, l = d * go * .9, (.05 + .16 * (1 - t)) * s
                u, v = x * np.cos(b) + y * np.sin(b), -x * np.sin(b) + y * np.cos(b)
                core += np.clip(1.25 - np.maximum(abs(u - q) / l, 0) - abs(v) / (.016 * s), 0, 1) * fade
            star = np.exp(-(r / (.12 + .13 * np.sin(np.pi * min(1, t * 2.2)))) ** 2) + .5 * np.exp(-(abs(x * y) * 260 + r * 5))
            core += star * max(0, 1 - t * 1.5)
        elif name == "trail":                               # comet: the head is the brightest and hardest edge
            m = .055 * np.sin(x * 9 + 2 * np.pi * i / n) * np.clip(.5 - x, 0, 1)
            w = .20 * np.clip((x + .95) / 1.45, 0, 1) ** .8
            body = np.clip(1.15 - abs(y - m) / np.maximum(w, 1e-3), 0, 1) * np.clip((.5 - x) / .25, 0, 1) * np.clip((x + .95) / 1.1, 0, 1)
            head = np.exp(-(np.hypot((x - .5) * 1.1, y) / .17) ** 4)
            core, soft = body ** 1.6 + head, body * .35
        elif name == "pillar":
            e = np.hypot(x, (y + .6) * 3)
            core += np.exp(-((e - .7) / .035) ** 2) + .6 * np.exp(-((e - .5) / .02) ** 2)
            for b, d, s, q in dots[:14]:                      # thin beams that breathe
                g, z = .7 * np.cos(b), -.6 + .7 * np.sin(b) / 3
                up = np.clip((y - z) / (1.1 * s), 0, 1)
                core += np.exp(-((x - g) / .016) ** 2) * (y > z) * (1 - up) ** 1.5 * (.7 + .3 * np.sin(2 * np.pi * (i / n + q)))
        else:
            sys.exit(f"unknown effect {name!r}: ring, burst, trail, pillar")
        core = np.clip(core, 0, 1.2)
        L = core + soft + .55 * gaussian_filter(core, K * .012) + .6 * gaussian_filter(core, K * .035)
        edge = np.clip((1 - np.maximum(abs(x), abs(y))) / .08, 0, 1)          # no light may touch the frame
        im = Image.fromarray((paint(L * edge, colour, (core - .45) * 1.5) * 255).clip(0, 255).astype("uint8"))
        out.append(im.resize((S, S), Image.BOX))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["hud", "fx"]), p.add_argument("spec", nargs="?"), p.add_argument("-o", "--out")
    p.add_argument("--effects", default="ring,burst,trail,pillar"), p.add_argument("--colours", default="pink", help="names (pink, mint, blue, red, amber) or #rrggbb")
    p.add_argument("--size", type=int, default=256), p.add_argument("--frames", type=int, default=12)
    o = p.parse_args()
    if o.what == "hud" and o.spec == "example":
        return print(json.dumps(HUD, indent=1))
    if not o.out or (o.what == "hud" and not o.spec):
        sys.exit("-o is needed, and hud needs a spec file")
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    if o.what == "hud":
        return hud(json.loads(Path(o.spec).read_text()), out)
    for e in o.effects.split(","):
        for c in o.colours.split(","):
            if c not in GLOW and not c.startswith("#"):
                sys.exit(f"unknown colour {c!r}: {', '.join(GLOW)} or #rrggbb")
            f = effect(e, GLOW.get(c, c), o.frames, o.size)
            row = Image.new("RGBA", (o.size * o.frames, o.size))
            for i, im in enumerate(f):
                row.paste(im, (i * o.size, 0))
            n = f"{e}_{c.lstrip('#')}"
            row.save(out / f"{n}.png"), f[round((o.frames - 1) * .25)].save(out / f"{n}_still.png")
            print(f"{n}: {o.frames} frames of {o.size} px")


if __name__ == "__main__":
    main()
