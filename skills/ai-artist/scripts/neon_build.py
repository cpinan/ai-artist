"""Blender side of neon3d.py: builds the pieces of a neon-toy set, exports .glb and renders pictures. Start it through neon3d.py.

Metres, +Y forward (-Z in Godot), Z up. Every opaque face points at one small palette picture, so a model is one material (plus one for glass).
Add a kind: write a function that calls the shapes below, and list it in KINDS."""
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pbr3d import studio  # noqa: E402
from toon3d import clip, lin  # noqa: E402

BM, SW, EDGE, PLANET = None, [], {}, {}
GLASS, OWN = 1000, 1001                                     # faces with their own UVs: glass, planet picture


def sw(name):
    if name not in SW:
        raise SystemExit(f"unknown colour name {name!r}. Known: {', '.join(SW)}")
    return SW.index(name)


def put(bm, name, at=(0, 0, 0), turn=(0, 0, 0), bevel=0, line=1, smooth=40, normals=True):
    """Bevel, colour and place one part. The bevel gets a lighter colour: that pale edge is half of the look."""
    lay = bm.faces.layers.int.get("sw") or bm.faces.layers.int.new("sw")
    if name:
        for f in bm.faces:
            f[lay] = sw(name)
    if bevel:
        new = bmesh.ops.bevel(bm, geom=[e for e in bm.edges if not e.is_boundary and e.calc_face_angle(0) > .5], offset=bevel, segments=2, affect="EDGES", profile=.6, clamp_overlap=True)["faces"]
        for f in new:
            if f[lay] < GLASS:
                f[lay] = EDGE.get(f[lay], f[lay])
    if normals:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.transform(bm, matrix=Matrix.Translation(at) @ Euler([math.radians(v) for v in turn]).to_matrix().to_4x4(), verts=bm.verts[:])
    PARTS.append((bm, line, smooth))


def box(size, name, at=(0, 0, 0), turn=(0, 0, 0), bevel=.04, taper=(1, 1), line=1):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        k = taper if v.co.z > 0 else (1, 1)
        v.co = Vector((v.co.x * size[0] * k[0], v.co.y * size[1] * k[1], v.co.z * size[2]))
    put(bm, name, at, turn, bevel, line)


def loft(rings, name, at=(0, 0, 0), turn=(0, 0, 0), bevel=0, line=1, smooth=30, colour=None, caps=True, closed=True):
    """Skin over rings with equal point counts. colour(i, j) names the colour of the face after ring i and point j."""
    bm, n = bmesh.new(), len(rings[0])
    lay = bm.faces.layers.int.new("sw")
    V = [[bm.verts.new(p) for p in r] for r in rings]
    for i in range(len(V) - 1):
        for j in range(n if closed else n - 1):
            f = bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][(j + 1) % n], V[i][(j + 1) % n]))
            f[lay] = sw(colour(i, j) if colour else name)
    if caps and closed:
        for r, c in ((V[0][::-1], colour(0, 0) if colour else name), (V[-1], colour(len(V) - 2, 0) if colour else name)):
            bm.faces.new(r)[lay] = sw(c)
    put(bm, None, at, turn, bevel, line, smooth)


def lathe(profile, name, at=(0, 0, 0), turn=(0, 0, 0), sides=24, line=1, smooth=35, bevel=0):
    """Turned part around Z. profile = [(radius, z)] or [(radius, z, colour of the band above)]."""
    p = [(max(r[0], 1e-3), r[1], r[2] if len(r) > 2 else name) for r in profile]
    loft([[(r * math.cos(2 * math.pi * j / sides), r * math.sin(2 * math.pi * j / sides), z) for j in range(sides)] for r, z, _ in p], name, at, turn, bevel, line, smooth, lambda i, j: p[i][2])


def ball(r, name, at=(0, 0, 0), detail=3, line=1, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=r)
    for v in bm.verts:
        v.co = Vector(a * b for a, b in zip(v.co, scale))
    put(bm, name, at, line=line, smooth=80)


def ring(r, thick, name, at=(0, 0, 0), turn=(0, 0, 0), sides=40, tube=10, flat=1, line=1):
    """Ring around Z. flat < 1 = a band."""
    bm = bmesh.new()
    V = [[bm.verts.new(((r + thick * math.cos(b)) * math.cos(a), (r + thick * math.cos(b)) * math.sin(a), thick * flat * math.sin(b))) for b in (2 * math.pi * j / tube for j in range(tube))] for a in (2 * math.pi * i / sides for i in range(sides))]
    for i in range(sides):
        for j in range(tube):
            bm.faces.new((V[i][j], V[(i + 1) % sides][j], V[(i + 1) % sides][(j + 1) % tube], V[i][(j + 1) % tube]))
    put(bm, name, at, turn, line=line, smooth=60)


def plate(points, thick, name, at=(0, 0, 0), turn=(90, 0, 0), bevel=0, line=0):
    """Flat shape from 2D points, by default standing up and facing -Y: icons, stripes, fins."""
    bm = bmesh.new()
    lo, hi = [bm.verts.new((x, y, -thick / 2)) for x, y in points], [bm.verts.new((x, y, thick / 2)) for x, y in points]
    bm.faces.new(lo[::-1]), bm.faces.new(hi)
    for i in range(len(points)):
        j = (i + 1) % len(points)
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    put(bm, name, at, turn, bevel, line)


def stripes(w, h, thick, at, light="amber", dark="dark", n=4, turn=0):
    """Warning board: a bright box with dark stripes standing 1 cm out on both faces."""
    box((w, thick, h), light, at, bevel=.03)
    k, w1, h1 = w / n, w - .06, h - .06
    for i in range(-2, n + 1):
        q = clip(clip([(i * k, 0), (i * k + k / 2, 0), (i * k + k / 2 + h * .8, h1), (i * k + h * .8, h1)], 0, 1), w1, -1)
        if len(q) > 2:
            plate([(x - w1 / 2, y - h1 / 2) for x, y in q], thick + .02, dark, at)


def lamp(r, at, colour="pink"):
    ball(r, f"core_{colour}", at, 2, 0)
    lathe([(r * .75, 0), (r * .75, r * .5)], "dark", (at[0], at[1], at[2] - r * 1.25), sides=12)


# ---- pieces that follow a path ----

def path(kind, length=8, radius=8, angle=90, rise=2, steps=None):
    """Frames (place, right, up) along a straight, curve or ramp. Curves turn right."""
    out, n = [], steps or {"straight": 1, "curve": max(6, round(angle / 6)), "ramp": 14}[kind]
    for i in range(n + 1):
        t = i / n
        if kind == "curve":
            a = math.radians(angle) * t
            out.append((Vector((radius - radius * math.cos(a), radius * math.sin(a), 0)), Vector((math.cos(a), -math.sin(a), 0)), Vector((0, 0, 1))))
        else:
            r = rise if kind == "ramp" else 0
            s = r * 6 * t * (1 - t) / length
            out.append((Vector((0, length * t, r * (3 * t * t - 2 * t ** 3))), Vector((1, 0, 0)), Vector((0, -s, 1)).normalized()))
    return out


def sweep(section, frames, name, line=1, smooth=30, colour=None, **k):
    loft([[o + r * x + u * z for x, z in section] for o, r, u in frames], name, line=line, smooth=smooth, colour=colour, **k)


def bar(x, z, w, h):
    return [(x - w / 2, z), (x + w / 2, z), (x + w / 2, z + h), (x - w / 2, z + h)]


def arrows(frames, w, colour, x=0, z=.02, count=2):
    """Flat chevrons in the middle of a piece, pointing the way of travel."""
    m = len(frames) // 2
    (a, r, u), b = frames[m], frames[min(m + 1, len(frames) - 1)][0]
    if len(frames) == 2:
        a, b = frames[0][0].lerp(frames[1][0], .5), frames[1][0]
    f = u.cross(r)
    t = w * .3
    for i in range(count):
        o = a + r * x + u * z + f * (i - (count - 1) / 2) * w * .62
        for s in (1, -1):
            q = [(0, w * .3), (0, w * .3 - t), (s * w / 2, -w * .1 - t), (s * w / 2, -w * .1)]
            bm = bmesh.new()
            lo, hi = ([bm.verts.new(o + r * p + f * v + u * d) for p, v in q] for d in (0, .012))
            bm.faces.new(hi), bm.faces.new(lo[::-1])
            for k in range(4):
                bm.faces.new((lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]))
            put(bm, f"glow_{colour}", line=0)


def road(p, frames=None, w=None, rails=True):
    frames = frames or path(p.get("path", "straight"), p.get("length", 8), p.get("radius", 8), p.get("angle", 90), p.get("rise", 2))
    w = w or p.get("width", 4)
    sweep(bar(0, -.35, w, .35), frames, "road", colour=lambda i, j: "road" if j == 2 else "navy")
    if rails:
        for s in (1, -1):
            sweep([(s * w / 2 - .11, -.4), (s * w / 2 + .11, -.4), (s * w / 2 + .11, .1), (s * w / 2 + .05, .17), (s * w / 2 - .05, .17), (s * w / 2 - .11, .1)], frames, "steel_dark", colour=lambda i, j: "steel" if j in (2, 3, 4) else "steel_dark")
    lines = p.get("lines", [["mint", -.4], ["blue", 0], ["pink", .4]])
    for c, x in lines:
        sweep(bar(x * w, .004, .15 * w / 4, .014), frames, f"glow_{c}", line=0)
    if p.get("arrows", "mint"):
        arrows(frames, w * .2, p.get("arrows", "mint"), p.get("arrow_x", -.2) * w)
    return frames


def tube(p):
    """See-through tunnel with a road inside and a solid collar at both ends, so pieces join collar to collar."""
    r, kind = p.get("tube_radius", 2.4), p.get("path", "straight")
    fr = path(kind, p.get("length", 8), p.get("radius", 8), p.get("angle", 90), p.get("rise", 2), {"straight": 2}.get(kind))
    n, bm = 32, bmesh.new()
    lay, uv = bm.faces.layers.int.new("sw"), bm.loops.layers.uv.new("own")
    V = [[bm.verts.new(o + R * r * math.sin(2 * math.pi * j / n) - U * r * math.cos(2 * math.pi * j / n)) for j in range(n)] for o, R, U in fr]
    for i in range(len(V) - 1):
        for j in range(n):
            f = bm.faces.new((V[i][j], V[i][(j + 1) % n], V[i + 1][(j + 1) % n], V[i + 1][j]))
            f[lay] = GLASS
            for l, q in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
                l[uv].uv = (q[0] / n, q[1] / (len(V) - 1))
    put(bm, None, line=0, smooth=80, normals=False)
    drop = r * .62
    floor = [(o - U * drop, R, U) for o, R, U in fr]
    road({"arrows": p.get("arrows", "blue"), "arrow_x": 0, "lines": p.get("lines", [["blue", -.36], ["blue", .36]])}, floor, 2 * math.sqrt(r * r - drop * drop) - .1, rails=False)
    inner, outer = r * .97, r * 1.12
    marks = [0, len(fr) - 1] + ([len(fr) // 2] if p.get("rib") else [])
    for k in marks:
        o, R, U = fr[k]
        F, d = U.cross(R), r * .11
        base = 0 if k == 0 else -2 * d if k == len(fr) - 1 else -d
        prof = [(inner, 0), (outer - .06, 0), (outer, .06), (outer, 2 * d - .06), (outer - .06, 2 * d), (inner, 2 * d)]
        rings = [[o + F * (base + y) + (R * math.sin(a) - U * math.cos(a)) * q for q, y in prof] for a in (2 * math.pi * j / 40 for j in range(41))]
        loft(rings, "frame", colour=lambda i, j: "frame_edge" if j in (1, 3) else "frame", caps=False, smooth=25)
    return fr


# ---- objects ----

def oct_ring(y, w, h, z, c=.38):
    """Eight-sided cross-section: flat top, flat sides, cut corners. Points start at the right side, going up."""
    a, b = w * (1 - c), h * (1 - c)
    return [(w, y, z - b), (w, y, z + b), (a, y, z + h), (-a, y, z + h), (-w, y, z + b), (-w, y, z - b), (-a, y, z - h), (a, y, z - h)]


def ship(p):
    """Faceted fighter. length, span, sweep (m the tips lie behind the root), engines 1 or 2, accent, flame."""
    L, S, sweep_, acc, fl = p.get("length", 5), p.get("span", 5.2), p.get("sweep", 1.3), p.get("accent", "accent"), p.get("flame", "mint")
    k = L / 5
    body = [(2.75, .10, .06, -.06), (2.6, .2, .1, -.05), (1.7, .42, .2, 0), (1.62, .44, .21, 0), (.5, .66, .36, .06), (-.6, .74, .44, .1), (-.72, .7, .4, .1), (-1.7, .66, .42, .1), (-2.0, .5, .32, .1)]
    tint = {0: acc, 2: "ink", 5: "ink"}
    loft([[(x * k, y * k, z * k) for x, y, z in oct_ring(*s)] for s in body], "navy", bevel=.018 * k, colour=lambda i, j: tint.get(i, acc if i in (1, 3) and j in (1, 3) else "white" if i == 6 and j == 2 else "navy_light" if j in (1, 2, 3) else "navy"))
    dome = [(1.35, .03, .02, .22), (1.0, .2, .1, .3), (.4, .33, .22, .38), (-.25, .36, .27, .42), (-.62, .34, .24, .42)]
    loft([[(x * k, y * k, z * k) for x, y, z in oct_ring(y, w, h, z, .5)] for y, w, h, z in dome], "canopy", smooth=80, line=.6)
    for y, w, h, z in ((.36, .36, .235, .385), (-.6, .38, .26, .42)):
        a = oct_ring(y + .05, w, h, z, .5), oct_ring(y - .05, w, h, z, .5)
        loft([[(x * k, y * k, z * k) for x, y, z in r] for r in a], "dark", line=.5)
    box((.34 * k, .8 * k, .1 * k), acc, (0, -1.12 * k, .54 * k), bevel=.03 * k)
    box((.12 * k, .84 * k, .12 * k), "white", (0, -1.12 * k, .55 * k), bevel=.02 * k)
    for s in (1, -1):
        cuts = [(.6, "navy"), (.95, acc), (1.12, "navy_light"), (S / 2 / k - .42, acc), (S / 2 / k, None)]
        root, tip = (1.0, -1.5), (-sweep_ + .15, -1.75)
        for (x0, c), (x1, _) in zip(cuts, cuts[1:]):
            r = []
            for x in (x0 + .012, x1 - .012):
                t = (x - .6) / (S / 2 / k - .6)
                f, b, th, z = root[0] + (tip[0] - root[0]) * t, root[1] + (tip[1] - root[1]) * t, .15 - .1 * t, .05 - .22 * t
                r.append([(s * x * k, y * k, q * k) for y, q in ((f, z), (f - .16, z + th), (b + .12, z + th), (b, z), (b + .12, z - th), (f - .16, z - th))])
            loft(r, c, bevel=.016 * k)
        box((.2 * k, 1.1 * k, .3 * k), "navy", (s * .78 * k, -.55 * k, .12 * k), bevel=.05 * k)
        box((.12 * k, .3 * k, .05 * k), "dark", (s * .4 * k, -1.35 * k, .5 * k), bevel=.01)
        plate([(-1.9 * k, 0), (-1.2 * k, 0), (-1.75 * k, .5 * k), (-2.0 * k, .5 * k)], .07 * k, acc, (s * .5 * k, 0, .4 * k), (90, 0, 90), .015 * k, 1)
    for x in ((0,) if p.get("engines", 1) == 1 else (.3, -.3)):
        r = (.36 if x == 0 else .24) * k
        lathe([(r * .8, 0, "dark"), (r, .1 * k, "steel_dark"), (r * 1.05, .3 * k, "steel"), (r * .85, .42 * k, "dark"), (r * .7, .42 * k, "dark"), (r * .6, .34 * k, "dark")], "dark", (x * k, -1.88 * k, .1 * k), (90, 0, 0), 20)
        lathe([(r * .62, 0, f"glow_{fl}"), (r * .4, .03 * k, f"core_{fl}"), (.01, .05 * k, f"core_{fl}")], f"glow_{fl}", (x * k, -2.24 * k, .1 * k), (90, 0, 0), 20, 0)


def gate(p):
    """Barrier with warning stripes, a glowing sign and two lamps. sign = x or arrow."""
    w, h, c = p.get("width", 4), p.get("height", 2.8), p.get("lamp", "pink")
    box((w - .8, .18, h - .5), "dark", (0, 0, h / 2 + .1), bevel=.02)
    for z in (.5, h - .1):
        stripes(w - .9, .5, .42, (0, 0, z), n=5)
    for s in (1, -1):
        x = s * (w / 2 - .3)
        stripes(.62, h - .2, .62, (x, 0, h / 2 + .3), n=1)
        box((.95, .95, .55), "amber", (x, 0, .28), bevel=.08)
        box((.5, .97, .2), "dark", (x, 0, .28), bevel=.02, line=0)
        lamp(.24, (x, 0, h + .52), c)
    t, a = .17, .56
    for turn in ((45, -45) if p.get("sign", "x") == "x" else (45,)):
        q = [(-a, -t), (a, -t), (a, t), (-a, t)]
        r = math.radians(turn)
        plate([(x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r)) for x, y in q], .24 + turn / 9000, f"glow_{c}", (0, 0, h / 2 + .2))
    if p.get("sign", "x") != "x":
        raise SystemExit("gate: sign must be x")


def police(p):
    """Patrol ship: blunt cabin between two engine pods, white doors, push bar, red and blue roof lights. siren = both, red or blue (the lit side)."""
    lit = p.get("siren", "both")
    if lit not in ("both", "red", "blue"):
        raise SystemExit("police: siren must be both, red or blue")
    body = [(2.3, .62, .22, .0), (2.12, .86, .34, .02), (1.0, 1.0, .46, .08), (.94, 1.0, .46, .08), (-1.0, 1.04, .5, .1), (-1.06, 1.04, .5, .1), (-2.0, .9, .44, .1), (-2.2, .7, .32, .1)]
    tint = {2: "ink", 4: "ink"}
    loft([oct_ring(*r) for r in body], "navy", bevel=.025, colour=lambda i, j: tint.get(i, "white" if i == 3 and j in (0, 1, 3, 4) else "navy_light" if j == 2 else "navy"))
    loft([oct_ring(y, w, h, z, .3) for y, w, h, z in ((1.25, .62, .04, .5), (.55, .7, .3, .66), (-.75, .7, .32, .68), (-1.35, .6, .06, .56))], "canopy", bevel=.02, smooth=30)
    box((1.24, 1.15, .12), "white", (0, -.1, 1.0), bevel=.04)
    box((1.36, .42, .1), "dark", (0, -.1, 1.1), bevel=.02)                      # roof lights
    box((.2, .36, .2), "steel", (0, -.1, 1.22), bevel=.03)
    for s, c, off in ((-1, "red", "red_dark"), (1, "blue", "canopy")):
        on = lit in ("both", c)
        box((.5, .36, .24), f"glow_{c}" if on else off, (s * .37, -.1, 1.25), bevel=.05, line=0 if on else 1)
        if on:
            box((.34, .38, .09), f"core_{c}", (s * .37, -.1, 1.27), line=0, bevel=0)
    shield = [(-.3, .3), (0, .4), (.3, .3), (.27, -.08), (0, -.4), (-.27, -.08)]        # badge on the bonnet
    plate(shield, .05, "amber", (0, 1.6, .47), (-6, 0, 0), .012, 1)
    plate([(x * .62, y * .62) for x, y in shield], .08, "navy", (0, 1.6, .47), (-6, 0, 0))
    for x in (.42, -.42):                                                          # push bar
        box((.14, .2, .62), "steel", (x, 2.4, -.02), bevel=.04)
    for z in (.16, -.18):
        box((1.36, .14, .13), "steel", (0, 2.5, z), bevel=.04)
    for s in (1, -1):
        box((.27, .1, .24), "dark", (s * .75, 2.22, .01), (0, 0, -s * 53), .02)
        box((.2, .12, .16), "core_amber", (s * .76, 2.225, .01), (0, 0, -s * 53), 0, line=0)
        box((1.0, 1.25, .16), "navy_light", (s * 1.3, -.45, .06), bevel=.05)       # stub wing
        X = s * 1.85
        pod = [(1.35, .2, .2, .05), (1.2, .32, .32, .05), (.5, .38, .38, .05), (.44, .38, .38, .05), (-.7, .38, .38, .05), (-.76, .38, .38, .05), (-1.7, .33, .33, .05)]
        loft([[(X + x, y, z) for x, y, z in oct_ring(*r)] for r in pod], "navy", bevel=.018, colour=lambda i, j: tint.get(i, "white" if i == 3 else "navy"))
        for i in range(6):                                                         # two rows of checks on the outer side
            box((.03, .19, .13), "navy", (X + s * .385, .345 - .19 * i, .05 + (.066 if i % 2 else -.066)), bevel=0, line=0)
        lathe([(.12, 0, "dark"), (.2, .02, "steel"), (.2, .1, "steel")], "steel", (X, 1.3, .05), (-90, 0, 0), 16)
        lathe([(.26, 0, "steel_dark"), (.36, .1, "steel"), (.37, .3, "dark"), (.29, .3, "dark"), (.25, .22, "dark")], "dark", (X, -1.62, .05), (90, 0, 0), 20)
        lathe([(.26, 0, "glow_blue"), (.17, .03, "core_blue"), (.01, .05, "core_blue")], "glow_blue", (X, -1.87, .05), (90, 0, 0), 20, 0)
        plate([(-1.75, 0), (-.75, 0), (-1.45, .62), (-1.85, .62)], .09, "white", (X, 0, .38), (90, 0, 90), .02, 1)
        box((.36, .06, .12), "glow_red", (s * .42, -2.21, .12), bevel=0, line=0)
    box((.3, .8, .1), "dark", (0, -1.6, .58), bevel=.02)


def toll(p):
    """Toll gate over one lane: booth, sign with a coin, lane signal, striped arm. open = angle of the arm, 0 to 85. part = all, frame or arm (origin on the hinge)."""
    W, a, part = p.get("width", 4.6), p.get("open", 0), p.get("part", "all")
    if part not in ("all", "frame", "arm") or not 0 <= a <= 85:
        raise SystemExit("toll: part must be all, frame or arm, and open 0 to 85")
    hinge = Vector((W / 2 + .45, -.72, 1.05))
    c, inner = "mint" if p.get("go", a > 45) else "red", W / 2
    if part != "frame":
        o, L = Vector() if part == "arm" else hinge, W + .3
        at = lambda x, y=0, z=0: o + Vector((x * math.cos(math.radians(a)) + z * math.sin(math.radians(a)), y, -x * math.sin(math.radians(a)) + z * math.cos(math.radians(a))))
        box((L, .16, .3), "amber_light", at(-L / 2), (0, a, 0), .04)
        for i in range(5):
            box((.3, .18, .32), "dark", at(-.75 - i * (L - .9) / 4.6), (0, a, 0), .03, line=0)
        for i in range(4):
            box((.2, .2, .1), "glow_red", at(-1.27 - i * (L - .9) / 4.6), (0, a, 0), 0, line=0)
        box((.55, .3, .5), "steel_dark", at(.3), (0, a, 0), .06)
        lathe([(.26, 0, "steel"), (.26, .34, "steel"), (.18, .4, "dark")], "steel", o + Vector((0, .16, 0)), (90, 0, 0), 20)
    if part == "arm":
        return
    x = inner + .5                                                                 # right pillar with the motor of the arm
    box((1.0, 1.3, .4), "steel", (x, 0, .2), bevel=.08)
    box((.8, .8, 3.2), "steel_dark", (x, .05, 1.8), bevel=.07)
    box((.7, .4, .9), "navy_light", (x - .05, -.36, 1.05), bevel=.06)
    x = -inner - .8                                                                # booth
    box((1.6, 1.9, .4), "steel", (x, 0, .2), bevel=.08)
    box((1.36, 1.6, 1.0), "navy", (x, 0, .85), bevel=.07)
    box((1.2, 1.44, .95), "canopy", (x, 0, 1.8), bevel=.04)
    for i in (1, -1):
        for j in (1, -1):
            box((.16, .16, 1.0), "navy_light", (x + i * .6, j * .72, 1.8), bevel=.03)
    box((1.6, 1.9, .22), "steel", (x, 0, 2.36), bevel=.06)
    stripes(1.5, .24, 1.94, (x, 0, 2.58), n=5)
    box((.8, .8, .9), "navy", (x, .05, 2.95), bevel=.05)
    box((.62, .1, .5), "dark", (x, -.82, .9), bevel=.03)                           # pay slot
    box((.4, .06, .09), "glow_amber", (x, -.87, .98), bevel=0, line=0)
    box((.2, .3, .95), "steel_dark", (-inner + .12, -.72, .47), bevel=.04)         # rest for the end of the arm
    for s in (1, -1):
        box((.24, .06, .1), "steel", (-inner + .12, -.72 + s * .16, .98), bevel=.01)
    box((W + 2.6, .7, .5), "steel_dark", (-.15, .05, 3.5), bevel=.08)
    box((W + 2.7, .8, .14), "steel", (-.15, .05, 3.74), bevel=.04)                    # beam and sign
    box((W - .3, .74, .12), f"glow_{c}", (0, .05, 3.36), bevel=0, line=0)
    box((3.1, .42, 1.5), "steel", (0, .05, 4.4), bevel=.1)
    box((2.8, .46, 1.2), "dark", (0, .05, 4.4), bevel=.04, line=0)
    lathe([(.46, -.27, "amber"), (.46, .27, "amber"), (.36, .27, "amber_light"), (.01, .27, "amber_light"), ], "amber", (-.7, .05, 4.4), (90, 0, 0), 28, 0)
    lathe([(.36, 0, "amber_light"), (.01, .01, "amber_light")], "amber_light", (-.7, -.225, 4.4), (90, 0, 0), 28, 0)
    plate([(0, .24), (.17, 0), (0, -.24), (-.17, 0)], .58, "dark", (-.7, .05, 4.4))
    if c == "mint":
        plate([(-.13, -.42), (.13, -.42), (.13, .02), (.38, .02), (0, .46), (-.38, .02), (-.13, .02)], .54, "glow_mint", (.7, .05, 4.4))
    else:
        for i, r in enumerate((math.pi / 4, -math.pi / 4)):
            plate([(u * math.cos(r) - v * math.sin(r), u * math.sin(r) + v * math.cos(r)) for u, v in ((-.5, -.13), (.5, -.13), (.5, .13), (-.5, .13))], .54 + .01 * i, "glow_red", (.7, .05, 4.4))
    for s in (1, -1):
        lamp(.2, (s * (inner + .55), .05, 4.0), "amber")


def mine(p):
    r = p.get("size", 1)
    ball(r, p.get("colour", "crimson"), detail=4)
    t = (1 + math.sqrt(5)) / 2
    dirs = [Vector(v).normalized() for a in (-1, 1) for b in (-t, t) for v in ((0, a, b), (a, b, 0), (b, 0, a))]
    for d in dirs:
        q = Vector((0, 0, 1)).rotation_difference(d).to_euler()
        lathe([(r * .27, 0, "dark"), (r * .27, r * .07, "steel"), (r * .22, r * .1, "steel"), (r * .02, r * .55, "white")], "steel", d * r * .95, [math.degrees(v) for v in q], 16, .8)


def hauler(p):
    """Cargo truck, driving +Y. colour, cargo."""
    c, d = p.get("colour", "red"), p.get("cargo", "red_dark")
    box((2.3, 5, .5), "steel_dark", (0, 0, .75), bevel=.08)
    box((2.2, 3.1, 1.9), c, (0, -.85, 1.95), bevel=.14)
    for y in (-2.0, -.85, .3):
        box((2.32, .18, 2.0), d, (0, y, 1.95), bevel=.04)
    box((.8, .1, 1.5), "dark", (0, -2.44, 1.95), bevel=.03)
    for s in (1, -1):
        box((.5, .1, 1.5), d, (s * .72, -2.42, 1.95), bevel=.04)
        box((.44, .12, .14), "amber", (s * .72, -2.46, 1.38), bevel=.02)
        box((.42, .1, .32), "dark", (s * .8, -2.62, .8), bevel=.03)
        box((.24, .08, .18), "core_red", (s * .8, -2.68, .8), bevel=0, line=0)
        box((.34, .06, .26), "glow_red", (s * .8, -2.66, .8), bevel=0, line=0)
        box((.34, .1, .24), "core_amber", (s * .72, 2.72, .95), bevel=0, line=0)
        for y in (-1.75, -.7, 1.7):
            lathe([(.28, 0, "dark"), (.42, .02, "ink"), (.46, .08, "ink"), (.46, .34, "ink"), (.42, .4, "steel_dark"), (.24, .4, "steel"), (.2, .44, "steel")], "ink", (s * .78, y, .46), (0, 90 * s, 0), 20)
        box((.3, .5, .2), "amber", (s * .7, -1.9, 3.0), bevel=.05)
    box((2.36, .3, .5), "navy_light", (0, -2.48, .78), bevel=.08)
    box((2.1, 1.5, 1.5), c, (0, 1.65, 1.7), bevel=.16, taper=(.9, .72))
    box((1.7, .1, .55), "canopy", (0, 2.32, 1.95), (-15, 0, 0), .04)
    box((2.2, .5, .45), "navy_light", (0, 2.45, .85), bevel=.08)
    box((1.2, .4, .16), "steel_dark", (0, 1.5, 2.52), bevel=.04)


ICONS = {"gem": [(-.5, .18), (-.28, .46), (.28, .46), (.5, .18), (0, -.5)], "bolt": [(.08, .55), (-.36, -.08), (-.04, -.08), (-.12, -.55), (.36, .1), (.04, .1), (.3, .55)],
         "plus": [(-.16, -.5), (.16, -.5), (.16, -.16), (.5, -.16), (.5, .16), (.16, .16), (.16, .5), (-.16, .5), (-.16, .16), (-.5, .16), (-.5, -.16), (-.16, -.16)],
         "heart": [(0, -.5), (.5, .06), (.5, .3), (.34, .44), (.14, .42), (0, .26), (-.14, .42), (-.34, .44), (-.5, .3), (-.5, .06)]}


def pickup(p):
    """Glowing ring with a solid icon. icon = gem, plus, bolt, heart. Each effect needs its own icon AND colour."""
    c, icon = p.get("glow", "pink"), p.get("icon", "gem")
    if icon not in ICONS:
        raise SystemExit(f"pickup: icon must be one of {', '.join(ICONS)}")
    ring(1, .055, f"core_{c}", (0, 0, 1.2), (90, 0, 0), line=0)
    ring(1, .1, f"glow_{c}", (0, 0, 1.2), (90, 0, 0), flat=.4, line=0)
    q = [(x * 1.05, y * 1.05) for x, y in ICONS[icon]]
    plate(q, .22, f"core_{c}" if icon != "gem" else f"glow_{c}", (0, 0, 1.2), bevel=.03)
    if icon == "gem":
        plate([(-.28, .19), (.28, .19), (0, -.4)], .24, f"core_{c}", (0, 0, 1.2))


def planet(p):
    """Ball with a drawn picture. look = bands or craters; colours = dark, middle, light."""
    r, n, m, bm = p.get("size", 2), 48, 24, bmesh.new()
    lay, uv = bm.faces.layers.int.new("sw"), bm.loops.layers.uv.new("own")
    V = [[bm.verts.new((r * math.sin(b) * math.cos(a), r * math.sin(b) * math.sin(a), -r * math.cos(b))) for a in (2 * math.pi * j / n for j in range(n))] for b in (math.pi * max(.004, min(.996, i / m)) for i in range(m + 1))]
    for i in range(m):
        for j in range(n):
            f = bm.faces.new((V[i][j], V[i][(j + 1) % n], V[i + 1][(j + 1) % n], V[i + 1][j]))
            f[lay] = OWN
            for l, q in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
                l[uv].uv = (q[0] / n, q[1] / m)
    put(bm, None, turn=(p.get("tilt", 18), 0, 0), line=0, smooth=80, normals=False)
    if p.get("ring"):
        for a, b, c in ((1.35, .1, "steel"), (1.62, .13, "ring"), (1.9, .06, "steel")):
            ring(r * a, r * b, "ring" if c == "ring" else "ring_light", turn=(22, 14, 0), sides=72, tube=6, flat=.08, line=0)
    PLANET.update(p)


def planet_picture(p, f):
    rnd, W, H = random.Random(p.get("seed", 1)), 512, 256
    y, x = np.mgrid[0:H, 0:W]
    a, b = x / W * 2 * np.pi, y / H
    P = np.stack([np.sin(b * np.pi) * np.cos(a), np.sin(b * np.pi) * np.sin(a), -np.cos(b * np.pi)], -1)
    wob = sum(np.sin(P @ np.array([rnd.uniform(-7, 7) for _ in range(3)]) + rnd.uniform(0, 6)) for _ in range(6)) / 6
    c = [np.array([int(q.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]) for q in p.get("colours", ["#2f8a5c", "#5cc27a", "#b9e88a"])]
    step = lambda v, e: np.clip((v - e) / .04 + .5, 0, 1)[..., None]
    img = np.ones((H, W, 1)) * c[1]
    if p.get("look", "bands") == "bands":
        s = np.sin(b * np.pi * p.get("bands", 7) * 2 + wob * 2.2)
        img = img * (1 - step(s, .35)) + c[2] * step(s, .35)
        img = img * (1 - step(-s, .55)) + c[0] * step(-s, .55)
    else:
        img = img * (1 - step(wob, .22) * .5) + c[2] * step(wob, .22) * .5
        for _ in range(p.get("craters", 26)):
            v = np.array([rnd.gauss(0, 1) for _ in range(3)])
            v /= np.linalg.norm(v)
            r = rnd.uniform(.05, .22)
            d = np.linalg.norm(P - v, axis=-1) / r
            up = np.linalg.norm(P - v - np.array([0, 0, .16 * r]), axis=-1) / r
            img = img * (1 - step(-up, -1.08) * .7) + c[2] * step(-up, -1.08) * .7
            img = img * (1 - step(-d, -1)) + c[0] * step(-d, -1)
    save(np.dstack([img, np.ones((H, W))]), f)


def tower(p):
    """Space station: stacked discs with window lights."""
    lathe([(1.5, 0), (1.5, .35, "navy_light"), (1.2, .5, "navy"), (.75, .8, "navy"), (.75, 1.5, "steel"), (.95, 1.6, "navy_light"), (.95, 1.9, "steel"), (.6, 2.05, "navy"), (.6, 3.2, "navy"), (1.1, 3.6, "navy_light"), (2.5, 4.0, "steel"), (2.6, 4.12, "navy_light"), (2.6, 4.42, "steel"), (2.4, 4.55, "navy"), (1.2, 4.95, "navy_light"), (.8, 5.1, "navy"), (.8, 5.7, "steel"), (1.3, 5.85, "navy_light"), (1.3, 6.1, "steel"), (.7, 6.3, "navy"), (.3, 6.7, "steel"), (.12, 6.9, "steel"), (.06, 8.0)], "navy", sides=32)
    ball(.17, "core_pink", (0, 0, 8.05), 2, 0)
    ring(2.2, .07, "glow_mint", (0, 0, 3.95), line=0, sides=48)
    ring(.8, .05, "glow_blue", (0, 0, 1.55), line=0)
    ring(1.0, .05, "glow_pink", (0, 0, 6.18), line=0)
    for n, r, z, w, cs in ((20, 2.6, 4.27, .3, ("amber", "amber", "pink", "blue")), (10, 1.3, 5.98, .26, ("pink", "blue")), (8, .95, 1.75, .26, ("blue", "pink"))):
        for i in range(n):
            a = 360 * i / n
            t = math.radians(a)
            box((.05, w, .13), f"glow_{cs[i % len(cs)]}", (r * math.cos(t), r * math.sin(t), z), (0, 0, a), 0, line=0)


def portal(p):
    """Station entrance: a large round gate with two light rings."""
    a, b = p.get("glow", "pink"), p.get("glow2", "blue")
    z = 2.5
    lathe([(2.0, -.9, "navy"), (2.75, -.9, "navy_light"), (2.95, -.7, "steel"), (2.95, .7, "navy_light"), (2.75, .9, "steel"), (2.0, .9, "dark"), (1.9, .7, "dark"), (1.9, -.7, "dark"), (2.0, -.9)], "navy", (0, 0, z), (90, 0, 0), 40)
    ring(2.42, .1, f"glow_{a}", (0, -.95, z), (90, 0, 0), 48, line=0)
    for y in (-.45, .1, .6):
        ring(1.9, .06, f"glow_{b}", (0, y, z), (90, 0, 0), 48, line=0)
    for i in range(12):
        t = math.radians(30 * i + 15)
        box((.5, .3, .34), "steel" if i % 2 else "navy_light", (2.95 * math.cos(t), 0, z + 2.95 * math.sin(t)), (0, -math.degrees(t) + 90, 0), .05)
    for s in (1, -1):
        box((1.5, 2.6, 1.0), "navy", (s * 2.6, 0, .5), bevel=.12, taper=(.75, .85))
        box((.5, .1, .24), "glow_mint", (s * 2.7, -1.27, .5), bevel=0, line=0)
        lathe([(.42, 0), (.42, 1.3, "steel"), (.3, 1.5, "navy"), (.3, 2.0, "steel"), (.1, 2.2)], "navy_light", (s * 3.5, .3, 0), sides=16)
        box((.62, .62, .1), f"glow_{a}", (s * 3.5, .3, 1.0), bevel=0, line=0)


def rock(p):
    r, rnd, bm = p.get("size", 1), random.Random(p.get("seed", 1)), bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
    cuts = [(Vector([rnd.gauss(0, 1) for _ in range(3)]).normalized(), rnd.uniform(.7, .9) * r) for _ in range(30)]
    for v in bm.verts:
        for n, d in cuts:
            v.co -= n * max(0, v.co.dot(n) - d)
        v.co = Vector((v.co.x * 1.12, v.co.y, v.co.z * .86))
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(7), verts=bm.verts[:], edges=bm.edges[:])
    put(bm, "rock", bevel=.022 * r, line=.6, smooth=2)


def crate(p):
    s = p.get("size", 1.4)
    box((s * .92, s * .92, s * .92), "navy", (0, 0, s / 2), bevel=.02)
    t, e = s * .15, s / 2 - s * .075
    for a in (1, -1):
        for b in (1, -1):
            box((t, t, s), "amber", (a * e, b * e, s / 2), bevel=.035)
            box((s - t, t, t), "amber", (0, a * e, s / 2 + b * e), bevel=.035)
            box((t, s - t, t), "amber", (a * e, 0, s / 2 + b * e), bevel=.035)
    for turn in (0, 90, 180, 270):
        r = math.radians(turn)
        box((s * .15, s * .06, s * 1.0), "amber", (math.sin(r) * s * .46, -math.cos(r) * s * .46, s / 2), (0, 45 if turn % 180 else -45, turn) if turn % 180 == 0 else (45, 0, 0), .02)


def barrel(p):
    c = p.get("colour", "accent")
    lathe([(.5, 0, "steel_dark"), (.58, .06, "navy_light"), (.58, .32, "ink"), (.55, .34, c), (.55, .72, "ink"), (.58, .74, "navy_light"), (.58, 1.12, "ink"), (.55, 1.14, c), (.55, 1.5, "ink"), (.58, 1.52, "steel"), (.58, 1.72, "steel"), (.5, 1.8, "steel"), (.42, 1.8, "dark"), (.4, 1.75, "navy_light")], c, sides=28)


def beacon(p):
    lathe([(1.0, 0, "steel_dark"), (1.0, .28, "steel"), (.86, .36, "steel_dark")], "steel_dark", sides=8, bevel=.03)
    lathe([(.8, .36, "amber"), (.62, .95, "amber_light"), (.56, 1.0, "navy_light"), (.5, 1.05, "navy_light"), (.44, 1.42, "steel"), (.38, 1.46, "amber"), (.27, 2.1, "amber_light"), (.22, 2.14, "dark")], "amber", sides=32)
    for i in range(8):
        a = 2 * math.pi * i / 8
        r = [[((.8 - .16 * t + o) * math.cos(a + d + .38 * t), (.8 - .16 * t + o) * math.sin(a + d + .38 * t), .39 + .5 * t) for d, o in ((-.19, .012), (0, .02), (.19, .012))] for t in (0, .5, 1)]
        loft(r, "dark", closed=False, line=0)
    lamp(.27, (0, 0, 2.42), p.get("lamp", "pink"))


KINDS = {"ship": ship, "road": road, "tube": tube, "gate": gate, "police": police, "toll": toll, "mine": mine, "hauler": hauler, "pickup": pickup, "planet": planet, "tower": tower, "portal": portal, "rock": rock, "crate": crate, "barrel": barrel, "beacon": beacon}


# ---- materials, export, pictures ----

def save(a, f):
    h, w = a.shape[:2]
    im = bpy.data.images.new(Path(f).stem, w, h, alpha=True)
    im.pixels.foreach_set(a.astype("float32").ravel())
    im.filepath_raw, im.file_format = str(f), "PNG"
    im.save()
    bpy.data.images.remove(im)


def palette(colours, folder):
    """One picture with a column for each colour, darker at the bottom: a cheap soft shade over the height of the model."""
    SW.clear(), EDGE.clear()
    rgb = lambda c: np.array([int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    col = []
    for n, c in colours.items():
        SW.append(n), col.append(rgb(c))
    for n in list(SW):                                      # a lighter partner for every solid colour: the pale worn edge
        if not n.startswith(("glow_", "core_", "ink")):
            c = col[SW.index(n)]
            EDGE[SW.index(n)] = len(SW)
            SW.append(n + "+"), col.append(c + (np.array([.80, .82, 1]) - c) * .30)
    W, H = 512, 64
    if len(SW) > W // 8:
        raise SystemExit(f"{len(SW)} colours, at most {W // 8} fit")
    a, g = np.zeros((H, W, 4)), np.zeros((H, W, 4))
    a[..., 3] = g[..., 3] = 1
    k = np.linspace(.84, 1.2, H)[:, None, None]
    for i, (n, c) in enumerate(zip(SW, col)):
        lit = n.startswith(("glow_", "core_"))
        a[:, i * 8:i * 8 + 8, :3] = 0 if lit else np.clip(c * k, 0, 1)
        g[:, i * 8:i * 8 + 8, :3] = c if lit else 0
    save(a, folder / "palette.png"), save(g, folder / "palette_glow.png")
    for i, n in enumerate(SW):                              # for the soft light: a pale lamp core still shines in its full colour
        if n.startswith("core_") and "glow_" + n[5:] in SW:
            g[:, i * 8:i * 8 + 8, :3] = col[SW.index("glow_" + n[5:])]
    save(g, folder / "halo.png")
    x = np.arange(256) / 256                                # glass: 0 = floor, .5 = roof, bright streaks at fixed angles
    s = sum(p * np.exp(-((x - m) / w) ** 2) for m, w, p in ((.34, .012, .55), (.38, .005, .35), (.62, .02, .5), (.7, .006, .4), (.5, .05, .1)))
    t = np.zeros((32, 256, 4))
    t[..., :3] = np.array([.50, .68, .95]) + s[None, :, None] * np.array([.5, .32, .05])
    t[..., 3] = .17 + s[None]
    save(np.clip(t, 0, 1), folder / "glass.png")


def material(name, picture, glow=None, rough=.5, alpha=False, metal=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    n = t.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(str(picture), check_existing=True)
    t.links.new(n.outputs[0], b.inputs["Base Color"])
    if alpha:
        t.links.new(n.outputs[1], b.inputs["Alpha"])
        m.surface_render_method = "BLENDED"
    if glow:
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(glow), check_existing=True)
        t.links.new(n.outputs[0], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = 1
    m.use_backface_culling = not alpha
    return m


def finish(name, folder, line):
    """Join the parts into one mesh, with a thin dark line around every part."""
    P = [v.co for bm, _, _ in PARTS for v in bm.verts]
    lo, hi = Vector(map(min, zip(*P))), Vector(map(max, zip(*P)))
    line *= max(hi - lo)
    V, F, S, U, sm = [], [], [], [], []
    for bm, ln, angle in PARTS:
        bm.normal_update()
        lay, own = bm.faces.layers.int["sw"], bm.loops.layers.uv.get("own")
        for f in bm.faces:                                  # corners are doubled where the surface breaks, so edges stay crisp
            f.smooth = True
        sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(angle)]
        moves = {v: v.normal * line * ln / max(.5, min((v.normal.dot(f.normal) for f in v.link_faces), default=1)) for v in bm.verts}
        shell = [([v.co + moves[v] for v in f.verts][::-1], sw("ink")) for f in bm.faces if f[lay] < GLASS] if ln and line else []
        bmesh.ops.split_edges(bm, edges=sharp)
        bm.verts.index_update()
        k = len(V)
        V += [v.co.copy() for v in bm.verts]
        for f in bm.faces:
            F.append([k + v.index for v in f.verts]), S.append(f[lay]), U.append([l[own].uv.copy() for l in f.loops] if own and f[lay] >= GLASS else None)
        for q, c in shell:
            k = len(V)
            V += q
            F.append(list(range(k, k + len(q)))), S.append(c), U.append(None)
        bm.free()
    me = bpy.data.meshes.new(name)
    me.from_pydata(V, [], F)
    uv, h = me.uv_layers.new(name="UVMap").data, max(hi.z - lo.z, .01)
    slots = [None, None, None]
    for p, s, q in zip(me.polygons, S, U):
        slot = {GLASS: 1, OWN: 2}.get(s, 0)
        slots[slot] = True
        p.material_index, p.use_smooth = slot, True
        for i, l in enumerate(p.loop_indices):
            uv[l].uv = q[i] if q else ((s * 8 + 4) / 512, .06 + .88 * min(1, max(0, (V[me.loops[l].vertex_index].z - lo.z) / h)))
    if slots[2]:
        planet_picture(PLANET, folder / f"{name}.png")
    make = (lambda: material("neon", folder / "palette.png", folder / "palette_glow.png"), lambda: material("glass", folder / "glass.png", rough=.08, alpha=True), lambda: material(name, folder / f"{name}.png", rough=.75))
    used = [i for i in range(3) if slots[i]]
    for i in used:
        me.materials.append(make[i]())
    for p in me.polygons:
        p.material_index = used.index(p.material_index)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


VIEWS = {"hero": (-35, 24), "front": (180, 8), "back": (0, 12), "side": (90, 6), "top": (0, 89), "high": (-28, 42), "face": (0, 4), "low": (-48, 14), "nose": (222, 24)}


def pictures(o, out, views, size):
    """Each view twice: the lit model, and only its lamps. neon3d.py makes the soft light from the second one."""
    s = bpy.context.scene
    P = [Vector(v) for v in o.bound_box]
    c = (Vector(map(min, zip(*P))) + Vector(map(max, zip(*P)))) / 2
    r = max((v.co - c).length for v in o.data.vertices)
    d = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", d)
    s.collection.objects.link(cam)
    d.lens, s.camera = 70, cam
    dist = r / math.sin(math.atan(18 / 70)) * 1.3      # room for the soft light
    s.render.engine, s.eevee.taa_render_samples = "BLENDER_EEVEE", 24
    s.render.resolution_x = s.render.resolution_y = size
    s.render.film_transparent, s.view_settings.view_transform = True, "Standard"
    s.render.image_settings.file_format, s.render.image_settings.color_mode = "PNG", "RGBA"

    def shots(tag):
        for v in views:
            if v not in VIEWS:
                raise SystemExit(f"unknown view {v!r}. Known: {', '.join(VIEWS)}")
            a, e = (math.radians(q) for q in VIEWS[v])
            cam.location = c + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
            cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
            s.render.filepath = str(out / f"{o.name}_{v}{tag}.png")
            bpy.ops.render.render(write_still=True)
    shots("")
    for m in o.data.materials:                              # lamps only
        t, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
        for l in list(b.inputs["Base Color"].links) + list(b.inputs["Alpha"].links):
            t.links.remove(l)
        b.inputs["Base Color"].default_value, b.inputs["Specular IOR Level"].default_value = (0, 0, 0, 1), 0
        for n in t.nodes:
            if n.type == "TEX_IMAGE" and n.image and "palette_glow" in n.image.filepath:
                n.image = bpy.data.images.load(n.image.filepath.replace("palette_glow", "halo"))
        if m.name.startswith("glass"):
            b.inputs["Alpha"].default_value = 0
    s.world.node_tree.nodes["Background"].inputs[1].default_value = 0
    for x in [x for x in bpy.data.objects if x.type == "LIGHT"]:
        bpy.data.objects.remove(x)
    shots(".glow")


def main():
    global PARTS
    spec, out, only = json.loads(Path(sys.argv[-3]).read_text()), Path(sys.argv[-2]), sys.argv[-1].split(",")
    info = {}
    for p in spec["pieces"]:
        if p["name"] not in only:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        PARTS = []
        PLANET.clear()
        tex = out / "textures" / p["name"]
        tex.mkdir(parents=True, exist_ok=True)
        palette(spec["colours"], tex)
        frames = KINDS[p["kind"]](p)
        o = finish(p["name"], tex, p.get("line", .0035))
        o.data.calc_loop_triangles()
        info[p["name"]] = {"triangles": len(o.data.loop_triangles), "materials": len(o.data.materials), "size_m": [round(v, 2) for v in o.dimensions]}
        if frames:                                          # where the next piece snaps on, and which way it then goes
            e, r, u = frames[-1]
            f = u.cross(r)
            info[p["name"]]["next"] = {"at": [round(v, 4) + 0 for v in e], "heading": round(math.degrees(math.atan2(f.x, f.y)), 2) + 0}
        bpy.ops.export_scene.gltf(filepath=str(out / "models" / f"{p['name']}.glb"), use_selection=False, export_apply=True)
        L = spec["light"]
        studio(tex / "studio.hdr", L["sky"], L["ground"], "#ffffff", tuple(L["rims"]), L["sun"], L["power"])
        pictures(o, out / "views", p.get("views", ["hero"]), spec.get("size", 640))
    print("NEON " + json.dumps(info))


if __name__ == "__main__":
    main()
