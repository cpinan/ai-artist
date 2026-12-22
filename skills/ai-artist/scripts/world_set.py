#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""A whole painted cartoon set from one short spec: window, door, props, tiles, interface, icons, fire and a lit scene.

  uv run world_set.py example > my_set.json          then edit the colours, motifs and pieces
  uv run world_set.py my_set.json -o out/            draws everything, about 15 s
  uv run world_set.py my_set.json -o out/ --only door,scene

Spec: colours (stone, wood, iron, paint, metal, sky, bands), motif and motif2 (moon fish star drop heart leaf sun key flame diamond),
window ("waves", "hills" or "plain" under the round pane), icons [[shape, colour]], pieces ("all" or a list), seed, scene.
Scene: size, floor (y where the floor starts), ambient, beam (light from the window), items [[piece, x of middle, y of feet, height]].
Lamps, fires and windows in the scene light it by themselves. Need another kind of prop? Write it with inkworld.py and the
helpers here: from world_set import stone, plank, iron, shape, theme."""
import argparse
import json
import random
import re
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inkworld import *

EXAMPLE = {
    "name": "Tide Cellar", "seed": 0, "motif": "moon", "motif2": "fish", "window": "waves",
    "colours": {"stone": "#5d6268", "wood": "#7a5236", "iron": "#474b52", "paint": "#2c6f78", "metal": "#c08a35",
                "sky": "#1d4f8c", "bands": ["#2aa59a", "#1c8089", "#17627a", "#124a66"], "accents": ["#e2623f", "#f0ab35"]},
    "icons": [["moon", "#e8ab35"], ["fish", "#d2553f"], ["drop", "#2478c8"], ["key", "#c4c9d0"], ["heart", "#2aa07c"], ["star", "#cfdcf0"]],
    "pieces": "all",
    "scene": {"size": [1536, 1024], "floor": 640, "ambient": "#39465f", "beam": True,
              "items": [["window", 700, 610, 560], ["door", 1160, 676, 470], ["shelf", 300, 694, 400], ["lantern", 958, 330, 190], ["crate", 1370, 800, 210],
                        ["barrel", 1250, 850, 215], ["rope_coil", 1395, 925, 120], ["chest_open", 560, 830, 200], ["brazier_lit", 215, 930, 330]]}}
MOTIFS = ("moon", "fish", "star", "drop", "heart", "leaf", "sun", "key", "flame", "diamond")
T = {}


def theme(spec):
    """Load the colours and motifs of a spec. Call it before drawing."""
    T.clear()
    T.update(EXAMPLE | spec)
    T.update(EXAMPLE["colours"] | spec.get("colours", {}))
    T["scene"] = EXAMPLE["scene"] | (spec.get("scene") or {})
    unknown = set(spec) - set(EXAMPLE) | set(spec.get("colours", {})) - set(EXAMPLE["colours"])
    if unknown:
        sys.exit(f"unknown words in the spec: {', '.join(sorted(unknown))}")
    bad = [m for m in (T["motif"], T["motif2"], *(i[0] for i in T["icons"])) if m not in MOTIFS]       # check here: an exit inside a worker would hang
    if bad:
        sys.exit(f"unknown motif {', '.join(bad)}: use {' '.join(MOTIFS)}")
    if T["window"] not in ("waves", "hills", "plain"):
        sys.exit("window must be waves, hills or plain")
    cols = [T[k] for k in ("stone", "wood", "iron", "paint", "metal", "sky")] + T["bands"] + T["accents"] + [i[1] for i in T["icons"]] + [T["scene"]["ambient"]]
    bad = [c for c in cols if not re.fullmatch("#[0-9a-fA-F]{6}", str(c))]
    if bad or len(T["bands"]) != 4 or len(T["accents"]) != 2:
        sys.exit(f"colours must look like #a1b2c3, with 4 bands and 2 accents. Wrong: {', '.join(map(str, bad)) or 'the number of colours'}")
    bad = [i[0] for i in T["scene"]["items"] if i[0] not in ONE]
    if bad:
        sys.exit(f"unknown pieces in the scene: {', '.join(bad)}")


def tone(key, k):
    """A colour of the theme, lighter (k > 0) or darker (k < 0)."""
    return mix(T[key], "#ffffff" if k > 0 else "#0a0a10", abs(k))


def shape(name, x, y, r):
    """Outline of a motif, about 2r wide."""
    star = lambda n, q, o=0: [(x + r * (1 if k % 2 == 0 else q) * math.sin(math.pi * k / n + o), y - r * (1 if k % 2 == 0 else q) * math.cos(math.pi * k / n + o)) for k in range(2 * n)]
    u = lambda p: curve([(x + a * r, y + b * r, *c) for a, b, *c in p])
    if name == "moon":
        return moon(x, y, r)
    if name == "fish":
        return curve([(x + (a - 14) * r / 76, y + b * r / 76, *q) for a, b, *q in FISH])
    if name == "star":
        return star(4, .42)
    if name == "sun":
        return star(9, .72)
    if name == "drop":
        return u([(0, -1.1, 1), (.32, -.5), (.66, .15), (.52, .72), (0, 1), (-.52, .72), (-.66, .15), (-.32, -.5)])
    if name == "heart":
        return u([(0, .95), (-.78, .24), (-.94, -.36), (-.66, -.76), (-.24, -.74), (0, -.4, 1), (.24, -.74), (.66, -.76), (.94, -.36), (.78, .24)])
    if name == "leaf":
        return u([(0, -1.05, 1), (.5, -.5), (.6, .1), (.3, .62), (.06, .8, 1), (.06, 1.05, 1), (-.06, 1.05, 1), (-.06, .8, 1), (-.3, .62), (-.6, .1), (-.5, -.5)])
    if name == "flame":
        return u([(-.5, .7), (-.68, .1), (-.36, -.3), (-.3, -.62, 1), (-.02, -.44), (.1, -1.08, 1), (.4, -.4), (.66, .1), (.5, .7), (0, .98)])
    if name == "diamond":
        return [(x, y + r), (x - .95 * r, y - .2 * r), (x - .55 * r, y - .75 * r), (x + .55 * r, y - .75 * r), (x + .95 * r, y - .2 * r)]
    if name == "key":
        ring = [(x - .0 * r + .46 * r * math.sin(a), y - .5 * r - .46 * r * math.cos(a)) for a in np.linspace(math.pi + .25, 3 * math.pi - .25, 30)]
        return ring + [(x + q * r, y + p * r) for q, p in ((.11, .35), (.48, .35), (.48, .55), (.11, .55), (.11, .68), (.38, .68), (.38, .88), (.11, .88), (.11, 1), (-.11, 1))]
    raise ValueError(f"unknown motif {name}")


def stone(w, p, seed, r=8, c=None, **k):
    c = T["stone"] if c is None else c
    seed += T["seed"]
    return w.part(soften(p, r) if r else p, c, mix(c, "#dfe2d8", .5), mix(c, "#14161c", .42), **{**dict(bevel=7, ink=9, seed=seed, cast=.25, fall=.14, facet=.9), **k})


def plank(w, p, seed, c=None, grain=(0, 1), n=5, **k):
    c = T["wood"] if c is None else c
    seed += T["seed"]
    w.part(p, c, mix(c, "#e0ac70", .45), mix(c, "#1a0f0a", .45), **{**dict(bevel=5, ink=8, seed=seed, cast=.3, fall=.12, facet=.5), **k})
    x, y = np.array([q[:2] for q in p]).T
    r = random.Random(seed)
    for _ in range(n):
        a, b = r.uniform(x.min() + 6, x.max() - 6), r.uniform(y.min() + 6, y.max() - 6)
        L = r.uniform(.12, .32) * max(np.ptp(x), np.ptp(y))
        w.line([(a, b), (a + grain[0] * L / 2 + r.uniform(-2, 2), b + grain[1] * L / 2 + r.uniform(-2, 2)), (a + grain[0] * L, b + grain[1] * L)], 3, mix(c, "#1a0d08", .6), .7, (.1, .1))
    return w


def iron(w, p, seed, c=None, **k):
    c = T["iron"] if c is None else c
    return w.part(p, c, mix(c, "#c9ced2", .5), mix(c, "#0d0f14", .5), **{**dict(bevel=4, ink=7, seed=seed, cast=.3, facet=.6), **k})


FISH = [(-62, 0), (-34, -25), (4, -30), (38, -14), (58, -2, 1), (90, -30, 1), (84, 0), (90, 30, 1), (58, 4, 1), (34, 18), (0, 27), (-36, 20)]


def fish(w, x, y, k, c, flip=1, lead=6):
    p = curve([(x + flip * a * k, y + b * k, *q) for a, b, *q in FISH])
    w.wash(p, c, 1)
    w.wash(curve([(x + flip * a * k, y + b * k) for a, b in ((-50, 4), (0, 12), (44, 3), (20, 20), (-20, 22))]), mix(c, "#000000", .35), .6, 2 * k)
    w.wash(curve([(x + flip * a * k, y + b * k) for a, b in ((-44, -8), (-10, -22), (26, -14), (-6, -14))]), "#ffffff", .35, 1.5 * k)
    w.line(p + p[:1], lead)
    w.line([(x + flip * a * k, y + b * k) for a, b in ((-24, -24), (-16, 0), (-24, 20))], lead * .8)
    w.wash(oval(x - flip * 40 * k, y - 5 * k, 5 * k), INK, 1)


def moon(x, y, r):
    a = [(x + r * math.cos(t), y + r * math.sin(t)) for t in np.radians(np.linspace(50, 310, 40))]
    b = [(x + r * .42 + r * .80 * math.cos(t), y + r * .80 * math.sin(t)) for t in np.radians(np.linspace(287, 73, 36))]
    return a + b


def window():
    """Pointed window: a moon over the sea and two fish."""
    w = World(640, 960)
    cx, spring = 320, 400
    R = 470

    def arc(r, n=30):                                   # pointed arch, left foot to top to right foot
        d = R - 250
        t = np.linspace(0, math.acos(d / r), n)
        left = [(cx + d - r * math.cos(q), spring - r * math.sin(q)) for q in t]
        return left + [(2 * cx - x, y) for x, y in left[::-1]]
    out, inn = arc(R), arc(R - 62)
    w.part([(x, max(y, 16)) for x, y in out] + [(570, 830), (70, 830)], INK, ink=9, bevel=0, cast=0, streak=0)
    glass = arc(R - 72) + [(cx + 178, 828), (cx - 178, 828)]
    w.part(glass, T["sky"], tone("sky", .2), tone("sky", -.4), bevel=6, ink=0, cast=0, seed=3, streak=1.8, facet=.8, fall=.25)
    hold = w.last
    r = random.Random(4)
    w.wash([(150, 40), (320, 60), (320, 420), (150, 420)], tone("sky", .12), .5, 26)
    w.wash([(320, 300), (500, 300), (500, 520), (320, 480)], tone("sky", .08), .6, 26)
    for q in range(0, 360, 45):                          # rays round the moon
        a = math.radians(q + 12)
        w.line([(320 + 92 * math.cos(a), 300 + 92 * math.sin(a)), (320 + 330 * math.cos(a), 300 + 330 * math.sin(a))], 8)
    w.wash(oval(320, 300, 100), tone("sky", .4), .95)
    gold = mix(T["accents"][1], "#fff3c4", .55)
    m = shape(T["motif"], 312 if T["motif"] == "moon" else 320, 300, 74)
    w.wash(m, gold, 1)
    w.wash(oval(300, 282, 42), "#fffbe6", .6, 12) if T["motif"] != "moon" else w.wash(moon(306, 296, 60), "#fff3c4", .8, 6)
    w.line(oval(320, 300, 100) + [(420, 300)], 11)
    w.line(m + m[:1], 8)
    if T["window"] != "plain":
        for i, (y, c) in enumerate(zip((500, 585, 675, 755), T["bands"])):
            if T["window"] == "waves":
                top = [(130, y + 6), (190, y - 14), (255, y + 12), (320, y - 14), (385, y + 12), (450, y - 14), (510, y + 10)]
            else:
                q = (-1) ** i
                top = [(130, y + 34 * q), (230, y - 22 * q), (330, y - 6), (430, y + 24 * q), (510, y - 26 * q)]
            wave = curve(top, False)
            w.wash(wave + [(510, 832), (130, 832)], c, 1)
            w.wash([(x, q + 9) for x, q in wave] + [(x, q + 18) for x, q in wave[::-1]], "#ffffff", .25, 2)
            w.line(wave, 10)
    else:
        for y in (500, 660):
            w.line([(130, y), (510, y)], 10)
    for x, y, k, c, f in ((262, 632, .95, T["accents"][0], 1), (384, 716, .85, T["accents"][1], -1)):
        if T["motif2"] == "fish":
            fish(w, x, y, k, c, f)
        else:
            p = shape(T["motif2"], x, y, 44 * k)
            w.wash(p, c, 1)
            w.wash(oval(x - 10, y - 12, 16, 12), "#ffffff", .35, 5)
            w.line(p + p[:1], 7)
    w.line([(320, 748), (320, 832)], 9)
    for i in range(5):
        a = np.linspace(.03 + i * .243, .24 + i * .243, 9) * (math.acos((R - 250) / R) / 1.24)
        d = R - 250
        p = [(cx + d - R * math.cos(q), spring - R * math.sin(q)) for q in a] + [(cx + d - (R - 64) * math.cos(q), spring - (R - 64) * math.sin(q)) for q in a[::-1]]
        for m in (0, 1):
            q = [(2 * cx - x, y) if m else (x, y) for x, y in p]
            stone(w, [(x, max(y, 20)) for x, y in q], i + 7 * m, 0, bevel=9, ink=5, facet=.6, cast=0)
    stone(w, [(280, 14), (360, 14), (352, 92), (320, 112), (288, 92)], 40, 9, bevel=11)
    for m in (0, 1):
        for j, (a, b) in enumerate(((410, 545), (553, 690), (698, 826))):
            x = 76 if not m else 502
            stone(w, rect(x, a, x + 62, b, 8), j + 20 + m * 5, 0, bevel=9, ink=6, facet=.6, cast=0)
    stone(w, [(40, 842), (600, 842), (618, 874), (618, 930), (22, 930), (22, 874)], 50, 9, top=34, top_tone=tone("stone", .32), ink=10)
    w.crack([(520, 930), (500, 900), (510, 878)], 7)
    return w


def door():
    w = World(560, 828)
    top = [(280 + 196 * math.cos(t), 230 - 190 * math.sin(t)) for t in np.linspace(math.pi, 0, 40)]
    for i in range(7):
        t = np.linspace(math.pi * i / 7 + .02, math.pi * (i + 1) / 7 - .02, 9)
        stone(w, [(280 - 262 * math.cos(q), 236 - 224 * math.sin(q)) for q in t] + [(280 - 206 * math.cos(q), 236 - 184 * math.sin(q)) for q in t[::-1]], i, 0, ink=9)
    for m in (0, 1):
        for j, (a, b) in enumerate(((246, 400), (410, 590), (600, 792))):
            x = 14 if not m else 490
            stone(w, rect(x, a, x + 58, b, 8), 10 + j + 4 * m, 0)
    w.part(top + [(476, 792), (84, 792)], INK, ink=4, bevel=0, cast=0, streak=0)
    M = np.zeros(w.a.shape, "float32")
    k, win = w._mask([(280 + 188 * math.cos(t), 232 - 182 * math.sin(t)) for t in np.linspace(math.pi, 0, 40)] + [(468, 786), (92, 786)], 2)
    M[win] = k
    for i, (a, b) in enumerate(((92, 160), (166, 240), (246, 316), (322, 394), (400, 468))):
        c = tone("paint", -.18 * (i % 2))
        w.part(wobble(rect(a, 40, b, 786, 5), .8, i), c, mix(c, "#e4f4ea", .3), mix(c, "#080c12", .5), bevel=6, ink=0, seed=i, cast=0, facet=.7, fall=.25, inside=M)
        r = random.Random(i)
        for _ in range(5):
            x, y = r.uniform(a + 12, b - 12), r.uniform(120, 700)
            w.line([(x, y), (x + r.uniform(-4, 4), y + 30), (x, y + r.uniform(50, 90))], 4, tone("paint", -.5), .8, (.1, .1))
        for _ in range(3):                                # worn paint shows the wood
            x, y = r.uniform(a + 10, b - 14), r.uniform(560, 770)
            h = r.uniform(10, 34)
            chip = wobble([(x - 6, y + h), (x - 3, y - h), (x + 5, y - h * .6), (x + 7, y + h * .7)], 3, x, 5)
            w.wash(moved(chip, 1.5, 2), tone("paint", .4), .5)
            w.wash(chip, tone("wood", -.08), .95)
    for y in (300, 620):
        iron(w, curve([(88, y - 24, 1), (330, y - 13), (372, y - 34), (404, y - 14), (438, y, 1), (404, y + 14), (372, y + 34), (330, y + 13), (88, y + 24, 1)]), y)
        for x in (116, 190, 264):
            w.ball(x, y, 10, "#858a90", 4)
    w.part(oval(420, 452, 34, 34), T["metal"], tone("metal", .5), tone("metal", -.5), bevel=9, ink=8, seed=4)
    w.line(oval(420, 478, 25, 30) + [(445, 478)], 18)
    w.line(oval(420, 478, 25, 30) + [(445, 478)], 8, tone("metal", .15))
    w.ball(420, 446, 11, tone("metal", .25), 4)
    stone(w, [(26, 786), (534, 786), (548, 806), (548, 816), (12, 816), (12, 806)], 60, 5, top=10, ink=4)
    return w


def crate():
    w = World(420, 420)
    w.part(rect(34, 66, 386, 386, 6), INK, ink=6, bevel=0, cast=0, streak=0)
    for i in range(5):
        plank(w, wobble(rect(44 + i * 67, 76, 106 + i * 67, 378, 5), 1, i), i, tone("wood", .06), ink=4, cast=0)
    plank(w, [(74, 330), (330, 92), (356, 118), (100, 358)], 9, tone("wood", .13), (.75, -.66), 4)
    for y in (76, 326):
        plank(w, wobble(rect(28, y, 392, y + 56, 7), 1.2, y), y, tone("wood", .15), (1, 0), 6)
    for x in (28, 338):
        plank(w, wobble(rect(x, 62, x + 54, 392, 7), 1.2, x), x, tone("wood", .1))
    plank(w, [(48, 24), (372, 24), (400, 62), (20, 62)], 77, tone("wood", .26), (1, 0), 6)
    for x in (55, 365):
        for y in (104, 354):
            w.ball(x, y, 9, "#7d828a", 4)
    w.last = w.last
    w.part(oval(210, 222, 52), tone("wood", .13), tone("wood", .4), tone("wood", -.45), bevel=5, ink=6, seed=5, facet=.5)
    w.wash(shape(T["motif"], 210 - 6 * (T["motif"] == "moon"), 222, 34), tone("wood", -.6), .9, .8)
    return w


def barrel():
    w = World(380, 460)
    body = curve([(74, 60, 1), (306, 60, 1), (338, 140), (348, 230), (338, 320), (306, 410, 1), (190, 428), (74, 410, 1), (42, 320), (32, 230), (42, 140)])
    w.part(body, tone("wood", .04), tone("wood", .38), tone("wood", -.55), bevel=6, ink=10, seed=2, curve_=.8, facet=.6, fall=.12)
    hold = w.last
    for q in (-.78, -.46, -.15, .16, .47, .79):
        c = curve([(190 + q * 116, 62), (190 + q * 158, 235), (190 + q * 116, 420)], False)
        w.line(c, 5)
        w.line([(x + 4, y) for x, y in c], 2.5, "#c79a63", .5)
    for y, h, hw in ((112, 30, 146), (330, 30, 146)):
        p = curve([(190 - hw, y, 1), (190, y + 17), (190 + hw, y, 1), (190 + hw + (5 if y < 200 else -5), y + h, 1), (190, y + h + 17), (190 - hw - (5 if y < 200 else -5), y + h, 1)])
        iron(w, p, y, curve_=.7, cast=.35)
        for x in (-92, 0, 92):
            w.ball(190 + x, y + h / 2 + 17 - (x / 40) ** 2 * 1.4, 7, "#888d93", 3)
    w.part(oval(190, 62, 118, 30), tone("wood", -.3), tone("wood", .42), tone("wood", -.55), bevel=9, ink=9, seed=6)
    w.wash(oval(190, 65, 98, 19), "#23424f", .95, .8)
    w.wash(oval(166, 60, 40, 5), "#8fd0d0", .7, 2)
    return w


def chest(open_=False):
    w = World(520, 460)
    B = mix(T["wood"], "#a5522e", .4)
    if open_:
        plank(w, soften([(64, 178), (76, 62), (120, 30), (400, 30), (444, 62), (456, 178)], 10), 3, mix(B, "#0a0a10", .25), (1, 0), 8)
        w.wash(soften([(92, 170), (102, 76), (134, 54), (386, 54), (418, 76), (428, 170)], 8), "#3a1f17", .9, 2)
        w.part(rect(64, 176, 456, 236, 6), "#241410", ink=8, bevel=0, cast=0)
        r = random.Random(8)
        for i in range(120):
            x = r.uniform(92, 428)
            y = 158 + 56 * i / 120 + 26 * (1 - math.sin((x - 80) / 360 * math.pi))
            if y > 222:
                continue
            w.part(oval(x, y, 17, 11), mix(T["metal"], "#ffb020", .5), mix(T["metal"], "#fff0a0", .75), tone("metal", -.4), bevel=5, ink=3.5, cast=.3, seed=i)
        w.part([(300, 150), (320, 120), (352, 120), (370, 150), (334, 192)], T["paint"], tone("paint", .6), tone("paint", -.5), bevel=17, ink=6, facet=1)
        w.part(oval(176, 168, 17), "#f1ede0", "#ffffff", "#9aa0ae", bevel=13, ink=5, hard=.2)
    else:
        plank(w, soften([(52, 206), (60, 118), (104, 62), (416, 62), (460, 118), (468, 206)], 12), 3, B, (1, 0), 9, bevel=9)
        w.line([(66, 128), (454, 128)], 5)
        w.line([(66, 134), (454, 134)], 2.5, "#d59a63", .6)
    plank(w, wobble(rect(56, 218, 464, 408, 9), 1, 2), 5, B, (1, 0), 10, bevel=8)
    for y in (282, 346):
        w.line([(62, y), (458, y)], 5)
        w.line([(62, y + 5), (458, y + 5)], 2.5, "#d59a63", .6)
    for x in (46, 420):
        iron(w, rect(x, 210, x + 54, 416, 7), x)
        [w.ball(x + 27, y, 9, "#8b9096", 4) for y in (238, 312, 388)]
        if not open_:
            iron(w, soften([(x + 2, 208), (x + (8 if x < 200 else -2), 122), (x + (46 if x < 200 else 8), 62), (x + (92 if x < 200 else -38), 62) if 0 else (x + (54 if x < 200 else 0), 58), (x + 56 if x < 200 else x + 46, 122), (x + 52, 208)], 5), x + 1)
    iron(w, rect(40, 200, 480, 232, 6), 8)
    w.part(soften([(218, 192), (302, 192), (308, 262), (260, 300), (212, 262)], 8), T["metal"], tone("metal", .5), tone("metal", -.5), bevel=7, ink=9, seed=9, facet=.8)
    w.wash(shape(T["motif"], 260 - 4 * (T["motif"] == "moon"), 236, 24), tone("metal", -.68), 1, .5)
    for x in (52, 416):
        iron(w, rect(x, 404, x + 52, 428, 5), x + 2)
    return w


def flame(w, x, y, k, t=0):
    """Fire: ink-free, three nested shapes that sway in a loop. t = 0 to 1."""
    a = t * 2 * math.pi

    def tongue(s, sway, hgt):
        q = lambda n: math.sin(a + n) * sway
        return curve([(x - 58 * s * k, y - 10 * k), (x - 66 * s * k, y - 52 * k * hgt), (x + (-34 * s + q(1)) * k, y - 92 * k * hgt), (x + (-30 * s + q(2.2)) * k, y - (136 + 10 * math.sin(a)) * k * hgt, 1),
                      (x + (-6 * s + q(2)) * k, y - 116 * k * hgt), (x + (8 * s + q(3.1) * 1.6) * k, y - (196 + 14 * math.sin(2 * a + 1)) * k * hgt, 1), (x + (34 * s + q(2)) * k, y - 118 * k * hgt),
                      (x + (46 * s + q(4)) * k, y - (138 + 9 * math.sin(a + 2)) * k * hgt, 1), (x + (66 * s + q(1) * .5) * k, y - 62 * k * hgt), (x + 56 * s * k, y - 10 * k), (x, y + 8 * k)])
    w.last = None
    for s, sw, hg, c, b in ((1.12, 9, 1.06, "#c8421c", 5), (.98, 9, .98, "#ee7a22", 1.4), (.72, 7, .76, "#ffb93c", 1.4), (.42, 5, .50, "#fff2b8", 2.2)):
        p = tongue(s, sw, hg)
        g, win = w._clip(p, b * k, False)
        w._over(win, rgb(c), g * (.55 if s > 1.1 else 1))
    r = random.Random(3)
    for i in range(9):
        u = (t + r.random()) % 1
        sx, sy = x + (r.uniform(-52, 52) + 12 * math.sin(a + i)) * k, y - (70 + 190 * u) * k
        g, win = w._clip(oval(sx, sy, 4.5 * (1 - u) * k + .6), .7, False)
        if g is not None:
            w._over(win, rgb("#ffc65a"), g * (1 - u))


def brazier(lit=True, t=0.0):
    w = World(420, 560)
    for q in (-1, 1):
        iron(w, strip(curve([(210 + q * 88, 330), (210 + q * 62, 420), (210 + q * 106, 524)], False), [26, 20, 26]), 3 + q)
    iron(w, strip([(210, 340), (210, 512)], 24), 2, curve_=.6)
    iron(w, soften([(118, 436), (302, 436), (298, 456), (122, 456)], 4), 5)
    iron(w, curve([(84, 262, 1), (336, 262, 1), (318, 318), (272, 356), (210, 368), (148, 356), (102, 318)]), 6, bevel=9, curve_=.5, facet=1.1)
    w.part(oval(210, 256, 132, 30), T["iron"], tone("iron", .5), tone("iron", -.5), bevel=6, ink=8, seed=7)
    w.wash(oval(210, 256, 112, 20), "#1a1411", 1, .6)
    r = random.Random(5)
    for i in range(16):
        x, y = 210 + r.uniform(-86, 86), 254 + r.uniform(-8, 8)
        w.part(wobble(oval(x, y, 17, 12, n=9), 2, i), "#3a2622" if lit else "#33343a", "#ff8a3a" if lit else "#5d6068", "#1a1213", bevel=5, ink=3, cast=0, seed=i)
    if lit:
        flame(w, 210, 262, 1.18, t)
        w.last = None
        w.wash(oval(210, 270, 128, 30), "#ff9a3a", .35, 10, clip=False)
    for x in (122, 210, 298):
        w.ball(x, 296 if x == 210 else 288, 10, "#989da3", 4)
    return w


def lantern():
    w = World(260, 420)
    w.line(oval(130, 46, 24, 28) + [(154, 46)], 20, clip=False)
    w.line(oval(130, 46, 24, 28) + [(154, 46)], 8, "#8a8f95", clip=False)
    iron(w, soften([(108, 74), (152, 74), (204, 128), (56, 128)], 6), 1, facet=1)
    w.part(soften([(62, 140), (198, 140), (188, 318), (72, 318)], 5), "#e7a94a", "#ffe3a0", "#a4621b", bevel=9, ink=8, seed=2, streak=1.5, facet=.7)
    w.wash(oval(130, 240, 46, 66), "#fff0b8", .95, 14)
    w.wash(curve([(130, 186, 1), (150, 226), (150, 254), (130, 272), (110, 254), (112, 226)]), "#ffffff", .95, 3)
    w.part(rect(119, 268, 141, 318, 4), "#efe3bf", "#ffffff", "#a99467", bevel=5, ink=4, cast=0)
    for a, b in (((66, 136), (76, 322)), ((194, 136), (184, 322))):
        iron(w, strip([a, b], 11), 4, ink=5, bevel=3)
    iron(w, rect(48, 120, 212, 146, 7), 5)
    iron(w, rect(58, 312, 202, 338, 6), 6)
    iron(w, soften([(80, 344), (180, 344), (196, 380), (64, 380)], 6), 7)
    [w.ball(x, 133, 6, "#a5aab0", 3) for x in (72, 130, 188)]
    return w


def shelf():
    w = World(560, 640)
    w.part(rect(34, 40, 526, 612, 5), "#2a1a14", ink=8, bevel=0, cast=0, facet=.5)
    r = random.Random(12 + T["seed"])
    C = [T["accents"][0], T["paint"], "#a5402f", "#2f6f78", "#c58a2f", "#4d6a3a", "#5b4a78", "#8a5a3a", "#2f4f80", "#b9b08e"]
    for j, base in enumerate((206, 396, 588)):
        x = 66
        while x < 478:
            b = r.randint(24, 44)
            h = r.randint(96, 138)
            if x + b > 494:
                break
            if r.random() < .13 and x < 420:
                p = [(x + 26, base - h), (x + 26 + b, base - h + 12), (x + b, base), (x, base - 6)]
                adv = b + 32
            else:
                p, adv = [(x, base - h), (x + b, base - h), (x + b, base), (x, base)], b + 5
            c = r.choice(C)
            w.part(soften(p, 5), c, mix(c, "#fff0d0", .4), mix(c, "#0c0a10", .5), bevel=5, ink=5, cast=.3, seed=x, curve_=.4, facet=.6)
            for q in (.16, .24, .80):
                a_, b_ = [np.array(p[i]) * (1 - q) + np.array(p[3 - i]) * q for i in (0, 1)]
                w.line([tuple(a_), tuple(b_)], 4, "#e8c063", .85)
            x += adv
        plank(w, rect(44, base, 516, base + 24, 4), j, tone("wood", .02), (1, 0), 6)
    for x in (20, 498):
        plank(w, rect(x, 34, x + 42, 624, 6), x, tone("wood", .06))
    plank(w, soften([(8, 8), (552, 8), (540, 42), (20, 42)], 5), 30, tone("wood", .14), (1, 0), 6)
    return w


def coil():
    """A coil of rope with a loose end."""
    w = World(500, 320, ink="#2a1c12")
    for i, (y, rx) in enumerate(((214, 158), (184, 150), (154, 140), (126, 126))):
        w.rope(oval(214, y - 22, rx, 48, 0, 360) + [(214 + rx, y - 22)], 40, "#cfae74", 7, seed=i)
    w.last = None
    w.wash(oval(214, 100, 84, 22), "#1c120c", .85, 5, clip=False)
    w.rope(curve([(362, 176), (396, 224), (356, 262), (408, 280)], False), 36, "#cfae74", 7)
    return w


def icons():
    """Cut-glass icons on one sheet, 256 px cells, in the order of the spec."""
    L = T["icons"]
    w = World(256 * len(L), 256)
    for i, (n, c) in enumerate(L):
        x = 128 + 256 * i
        thin = n in ("key", "fish", "moon", "star")
        w.part(shape(n, x, 128, 98), c, mix(c, "#ffffff", .6), mix(c, "#060814", .55), bevel=12 if n == "key" else 23 if thin else 32, ink=9, seed=i + 1, hard=.9, facet=1.2, streak=1.2, fall=.14, cast=.2, rim=.6)
        if n in ("drop", "heart", "flame"):
            w.wash(oval(x - 26, 150 if n != "heart" else 92, 12, 22), "#ffffff", .5, 4)
        if n == "fish":
            w.ball(x - 66, 122, 7, "#fff4d8", 4)
            w.line([(x - 36, 100), (x - 26, 128), (x - 36, 152)], 6)
        if n == "leaf":
            w.line([(x, 60), (x, 214)], 6)
        if n == "key":
            w.wash(oval(x, 79, 20), INK, 1)
    return w


def panel():
    """Window frame for menus and dialogue. Keep 110 px at every side when it stretches."""
    w = World(960, 640)
    C = mix(T["iron"], T["stone"], .5)
    L, D = mix(C, "#e6eef0", .5), mix(C, "#0c1018", .5)
    w.part(rect(24, 24, 936, 616, 10), C, L, D, ink=9, bevel=9, cast=0, facet=.5, fall=.05)
    w.part(rect(56, 56, 904, 584, 6), INK, ink=0, bevel=0, cast=0, streak=0)
    w.part(rect(64, 64, 896, 576, 5), mix(T["paint"], "#1c1e2c", .82), mix(T["paint"], "#10121c", .85), mix(T["paint"], "#4a5468", .7), ink=0, bevel=5, cast=0, seed=4, fall=.10, streak=1.2)
    m, win = w.last
    d = N.distance_transform_edt(m) / w.s
    w.c[win] *= (1 - .38 * np.exp(-d / 30) * m)[..., None]
    for sx in (0, 1):
        for sy in (0, 1):
            q = lambda p: [(960 - z[0] if sx else z[0], 640 - z[1] if sy else z[1], *z[2:]) for z in p]
            w.part(curve(q([(12, 12, 1), (112, 12, 1), (104, 40), (78, 50), (72, 72), (50, 78), (40, 104), (12, 112, 1)])), T["metal"], tone("metal", .5), tone("metal", -.5), ink=8, bevel=7, cast=.35, seed=sx + 2 * sy, facet=.8)
            w.wash(shape(T["motif"], 922 if sx else 38, 602 if sy else 38, 17), tone("metal", -.68), .95, .6)
    return w


def button(state=0):
    """0 normal, 1 hover, 2 pressed, 3 disabled."""
    w = World(640, 200)
    base = mix(T["iron"], T["stone"], .5)
    C = (base, mix(base, "#ffffff", .08), mix(base, "#000000", .22), "#6d7076")[state]
    F = (tone("paint", -.25), tone("paint", .06), tone("paint", -.5), "#585c62")[state]
    cut = lambda x0, y0, x1, y1, c: [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]
    w.part(cut(16, 20, 624, 180, 30), C, mix(C, "#dfe6e8", .5), mix(C, "#0c1018", .5), ink=9, bevel=8, cast=0, facet=.5)
    w.part(cut(42, 44, 598, 156, 22), INK, ink=0, bevel=0, cast=0, streak=0)
    up = state != 2
    w.part(cut(48, 50, 592, 150, 19), F, mix(F, "#e6fff8", .35) if up else mix(F, "#000000", .5), mix(F, "#04080c", .5) if up else mix(F, "#e6fff8", .2), ink=0, bevel=7, cast=0, seed=5, facet=.9, fall=.22 if up else -.1, streak=1.4)
    for x in (32, 608):
        c = "#8a8d92" if state == 3 else tone("metal", .12)
        w.part([(x, 68), (x + 20, 100), (x, 132), (x - 20, 100)], c, mix(c, "#ffffff", .55), mix(c, "#2a1405", .6), ink=7, bevel=14, cast=0, hard=.9)
    if state == 1:
        w.last = None
        p = cut(45, 47, 595, 153, 20)
        w.line(p + p[:1], 9, tone("paint", .6), .55, blur=4, clip=False)
        w.line(p + p[:1], 4, tone("paint", .88), 1, clip=False)
    if state == 3:
        w.last = None
        w.crack([(150, 50), (176, 84), (160, 108), (190, 150)], 6)
    return w


def buttons():
    w = World(640, 800)
    for i in range(4):
        w.paste(button(i).image(), 0, 200 * i)
    return w


FLOOR = [(0, 0, 200, 120), (200, 0, 330, 210), (330, 0, 512, 130), (0, 120, 110, 300), (110, 120, 200, 210), (110, 210, 330, 340), (330, 130, 430, 340), (430, 130, 512, 250), (430, 250, 512, 340), (0, 300, 110, 420), (110, 340, 260, 512), (260, 340, 430, 430), (430, 340, 512, 512), (0, 420, 110, 512), (260, 430, 430, 512)]


def floor():
    def draw(w, dx, dy):
        r = random.Random(1 + T["seed"])
        for i, (a, b, c, d) in enumerate(FLOOR):
            f = mix(tone("stone", -.24), r.choice(["#474e55", "#53534f", "#3c4656", "#4a4e52"]), .3)
            w.part(moved(wobble(rect(a + 3, b + 3, c - 3, d - 3, 9), 1.2, i), dx, dy), f, mix(f, "#b9c4c4", .32), mix(f, "#14181e", .35), bevel=5, ink=0, fall=.05, seed=i, rim=.4, cast=0, facet=.6)
        w.last = None
        for x, y in ((201, 66), (330, 268), (110, 380), (348, 340)):
            w.wash(oval(x + dx, y + dy, 7, 5), tone("stone", -.72), 1, .6, clip=False)
    return tile(512, 512, draw, tone("stone", -.72), ink=tone("stone", -.72))


def wall():
    rows = ((0, 128, (0, 170, 330)), (128, 256, (90, 260, 420)), (256, 384, (20, 200, 350)), (384, 512, (110, 280, 440)))

    def draw(w, dx, dy):
        for j, (y0, y1, X) in enumerate(rows):
            X = (*X, X[0] + 512)
            for i, (a, b) in enumerate(zip(X, X[1:])):
                f = mix(T["stone"], ["#6a6f66", "#526076", "#746c60"][(i + j) % 3], .35)
                w.part(moved(wobble(rect(a + 3, y0 + 3, b - 3, y1 - 3, 10), 1.3, i + 5 * j), dx, dy), f, mix(f, "#cdd5d2", .42), mix(f, "#14181e", .4), bevel=7, ink=0, fall=.12, seed=i + 5 * j, rim=.5, cast=0, facet=.8)
        w.last = None
        for x, y in ((170, 128), (420, 256), (200, 330), (280, 384), (90, 200)):
            w.wash(oval(x + dx, y + dy, 8, 6), tone("stone", -.74), 1, .6, clip=False)
    return tile(512, 512, draw, tone("stone", -.74), ink=tone("stone", -.74))


GLOW = {"lantern": ([(62, 146), (198, 146), (188, 312), (72, 312)], 420, "#ffb062", 210, 1.15), "brazier_lit": (None, 560, "#ffb062", 255, 1.35), "window": (None, 960, "#b8d4f4", 0, 0)}


def glass():
    d = 220
    left = [(320 + d - 398 * math.cos(q), 400 - 398 * math.sin(q)) for q in np.linspace(0, math.acos(d / 398), 30)]
    return left + [(640 - x, y) for x, y in left[::-1]] + [(498, 828), (142, 828)]


def scene(folder):
    """Wall, floor, the listed pieces, then the light. Lamps, fires and the window light the room."""
    sc = T["scene"]
    W, H = sc["size"]
    fy = sc["floor"]
    w = World(W, H, tone("stone", -.66), ink="#17191e")
    r = random.Random(6 + T["seed"])
    for j, y in enumerate(range(-20, fy, 110)):
        x = -60 - (j % 2) * 95
        while x < W:
            b = r.randint(150, 230)
            f = mix(tone("stone", .1), r.choice(["#75766f", "#626d78"]), .3)
            w.part(wobble(rect(x + 2, y + 2, x + b - 2, y + 108, 9), 1.2, x + 999), f, mix(f, "#cfd8d8", .4), mix(f, "#15181d", .4), bevel=5, ink=0, seed=x + y + 4000, cast=0, facet=1.3, fall=.08)
            x += b
    y0, h, j, cx = fy + 32, 40, 0, W / 2
    while y0 < H:
        y1 = y0 + h
        x = -1500 + 110 * (j % 2)
        while x < 1900:
            b = r.randint(150, 210)
            q = lambda a, y: cx + (a - 100) * (.62 + (y - fy - 32) / 420)
            p = [(q(x, y0) + 2, y0 + 2), (q(x + b, y0) - 2, y0 + 2), (q(x + b, y1) - 2, y1 - 2), (q(x, y1) + 2, y1 - 2)]
            if p[2][0] > 0 and p[3][0] < W:
                f = mix(tone("stone", .03), r.choice(["#6d6c68", "#5a6570"]), .35)
                w.part(soften(p, 7), f, mix(f, "#cfd8d8", .35), mix(f, "#15181d", .4), bevel=4, ink=0, seed=x + y0 + 4000, cast=0, facet=1.4, fall=.04)
            x += b
        y0, h, j = y1, h * 1.36, j + 1
    stone(w, rect(-20, fy - 4, W + 20, fy + 34, 4), 5, 0, c=tone("stone", .12), ink=6)
    for x in (92, W - 92):
        for i, (a, b, hw) in enumerate(((-20, fy * .23, 44), (fy * .24, fy * .51, 44), (fy * .52, fy * .875, 44), (fy * .885, fy * .94, 58), (fy * .945, fy + 50, 68))):
            stone(w, rect(x - hw, a, x + hw, b, 7), i + x, 0, c=tone("stone", .14), curve_=.25, ink=7)
    X, Y = w.grid()
    sp = lambda x, y, a, b=None: np.exp(-((X - x) / a) ** 2 - ((Y - y) / (b or a)) ** 2)
    pl = planes(w.a.shape, 40 * w.s, 31) * .5 + planes(w.a.shape, 18 * w.s, 32) * .3
    L = np.zeros((*w.a.shape, 3), "float32") + rgb(sc["ambient"]) / 255 * .95
    hot, add, win_at = np.zeros(w.a.shape, "float32"), [], None
    for n, x, y, ph in sc["items"]:
        im = Image.open(folder / f"{n}.png").convert("RGBA")
        wd, k = im.width * ph / im.height, ph / im.height
        if y > fy + 10 and n not in ("window", "door", "lantern"):
            w.last = None
            w.wash(oval(x + 8, y - 4, wd * .50, ph * .06), "#0c0e12", .6, 9, clip=False)
        w.paste(im, x - wd / 2, y - ph, ph)
        full = np.zeros(w.a.shape, "float32")                       # later pieces hide the glow of earlier ones
        lay = Image.new("L", (W * w.s, H * w.s))
        lay.paste(im.getchannel("A").resize((round(wd * w.s), round(ph * w.s))), (round((x - wd / 2) * w.s), round((y - ph) * w.s)))
        hot *= 1 - np.asarray(lay) / 255
        if n not in GLOW:
            continue
        pts, _, col, rad, power = GLOW[n]
        if n == "brazier_lit":
            big = np.asarray(im).astype(float) / 255
            m = np.clip((big[..., 0] - .62) / .2, 0, 1) * (big[..., 0] > big[..., 2] + .25) * big[..., 3] * (np.arange(im.height)[:, None] < im.height * .49)
            lay = Image.new("L", (W * w.s, H * w.s))
            lay.paste(Image.fromarray((m * 255).astype("uint8")).resize((round(wd * w.s), round(ph * w.s))), (round((x - wd / 2) * w.s), round((y - ph) * w.s)))
            hot = np.maximum(hot, np.asarray(lay) / 255.)
            g = ph / 330
            fire = np.clip((power * sp(x, y - 230 * g, 260 * g, 250 * g) + .5 * sp(x + 115 * g, y, 330 * g, 90 * g)) * (1 + .30 * pl), 0, 3)
            L += fire[..., None] * rgb(col) / 255
            add += [(.42 * sp(x, y - 250 * g, 130 * g, 150 * g) + .10 * sp(x, y - 230 * g, 300 * g, 280 * g), "#ff8a34")]
        else:
            g_, win = w._mask(moved(glass() if n == "window" else pts, x - wd / 2, y - ph, k), 4)
            full[win] = g_
            if n == "lantern":
                hot = np.maximum(hot, full * .9)
                g = ph / 190
                L += np.clip(power * sp(x, y - 80 * g, rad * g, 230 * g) * (1 + .30 * pl), 0, 3)[..., None] * rgb(col) / 255
                add += [(.40 * sp(x, y - 85 * g, 70 * g, 80 * g) + .10 * sp(x, y - 80 * g, 190 * g, 200 * g), "#ffb04a")]
            else:
                win_at = (x, y, ph)
                L += (.95 * sp(x, y - ph * .5, ph * .27, ph * .45) * full)[..., None]
                add += [(.13 * sp(x, y - ph * .5, ph * .34, ph * .5), tone("sky", .45))]
    dust = None
    if sc["beam"] and win_at:                                       # light falls from the window to the floor
        x, y, ph = win_at
        top, end = y - ph * .41, min(H - 124, y + 290)
        u = np.clip((Y - top) / (end + 20 - top), 0, 1)
        shaft = np.exp(-(np.abs(X - x - 150 * u) / (ph * .21 + 130 * u)) ** 4) * np.clip((Y - top + 50) / 160, 0, 1)
        cool = np.clip((.95 * sp(x + 160, end - 20, 270, 70) + .30 * shaft) * (1 + .35 * pl), 0, 2)
        L += cool[..., None] * rgb("#b8d4f4") / 255 * 1.05
        add += [(np.clip(shaft * .17 * (1 + .25 * pl), 0, 1), "#9cc4ee")]
        dust = np.zeros(w.a.shape, "float32")
        for _ in range(60):
            q = r.uniform(top, end - 40)
            i, j = int(q * w.s), int(min(max(x + 150 * (q - top) / (end - top) + r.uniform(-150, 150), 4), W - 4) * w.s)
            dust[i - 2:i + 2, j - 2:j + 2] = r.uniform(.4, 1)
    L *= (1 - .35 * np.clip(np.hypot((X - W / 2) / (W * .586), (Y - H * .508) / (H * .625)), 0, 1.2) ** 3)[..., None]
    w.c = np.clip(w.c / 255 * np.maximum(L, hot[..., None]), 0, 1) * 255
    for k, c in add:
        w.light(np.clip(k, 0, 1), c)
    if dust is not None:
        w.light(N.gaussian_filter(dust, 1.6) * .8, "#e8f4ff")
    return w


ONE = {"window": window, "door": door, "crate": crate, "barrel": barrel, "chest_closed": chest, "chest_open": lambda: chest(True), "brazier_unlit": lambda: brazier(False), "brazier_lit": brazier,
       "lantern": lantern, "shelf": shelf, "rope_coil": coil, "icons": icons, "panel": panel, "buttons": buttons, "floor_tile": floor, "wall_tile": wall, **{f"fire_{i}": (lambda i=i: brazier(True, i / 8)) for i in range(8)}}


def run(job):
    spec, n, folder = job
    theme(spec)
    r = scene(folder) if n == "scene" else ONE[n]()
    (r.image() if isinstance(r, World) else r).save(folder / f"{n}.png")
    return n


def main():
    if sys.argv[1:] == ["example"]:
        return print(json.dumps(EXAMPLE, indent=1))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", type=Path)
    ap.add_argument("-o", "--out", type=Path, required=True)
    ap.add_argument("--only", help="names, separated by commas")
    a = ap.parse_args()
    spec = json.loads(a.spec.read_text())
    theme(spec)
    a.out.mkdir(parents=True, exist_ok=True)
    every = [n for n in ONE if not n.startswith("fire_")]
    fire = [n for n in ONE if n.startswith("fire_")]
    want = a.only.split(",") if a.only else every + ["fire", "scene"] if T["pieces"] == "all" else list(T["pieces"])
    bad = set(want) - set(every) - {"fire", "scene"}
    if bad:
        sys.exit(f"unknown pieces: {', '.join(sorted(bad))}. Known: {', '.join(every)}, fire, scene")
    jobs = [n for n in want if n in ONE]
    if "scene" in want:                                              # the scene needs its pieces first
        jobs += [n for n in dict.fromkeys(i[0] for i in T["scene"]["items"]) if n not in jobs and not (a.out / f"{n}.png").exists()]
    if "fire" in want:
        jobs += fire
    with Pool(5) as p:
        for _ in p.imap_unordered(run, [(spec, n, a.out) for n in jobs]):
            pass
    if "fire" in want:
        f = [Image.open(a.out / f"{n}.png").copy() for n in fire]
        s = Image.new("RGBA", (f[0].width * len(f), f[0].height))
        for i, im in enumerate(f):
            s.paste(im, (i * im.width, 0))
            (a.out / f"{fire[i]}.png").unlink()
        s.save(a.out / "brazier_fire_8_frames.png")
    if "scene" in want:
        run((spec, "scene", a.out))
    print(f"{len(list(a.out.glob('*.png')))} pictures in {a.out}. Next: check.py {a.out}")


if __name__ == "__main__":
    main()
