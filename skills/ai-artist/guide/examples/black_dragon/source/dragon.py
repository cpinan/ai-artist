"""Black dragon brawler, 16-bit console style. Shapes are drawn 10 times larger with ink.py, then turned into real pixels with fixed colour ramps.
Pose units are sprite pixels: x from the body's middle (right = forward), y up from the ground."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from ink import Canvas, joint

K, W, H, CX, GY = 10, 260, 270, 145, 240          # units per pixel, cell size, ground point
h = lambda s: tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
INKC = h("08080f")
RAMP = {"scale": ["14142a", "23233f", "4b4c96", "98a4ff"], "belly": ["5b5a72", "9b9aae", "dcdbe4"], "wing": ["6a0e26", "b81a34", "f24c4c"],
        "bone": ["8c6a44", "d9b87e", "fff3cf"], "eye": ["ffd91f"]}
CUT = {4: (98, 172, 216), 3: (104, 178), 1: ()}
TONE = ((50,) * 3, (128,) * 3, (235,) * 3)        # grey stands for light; the ramps give the colour


class Px(Canvas):
    def __init__(self):
        super().__init__(W * K, H * K, line=13, grain=0)
        self.mat = np.zeros((H * K, W * K), int)

    def p(self, mat, poly=None, limb=None, lines=(), patches=(), soft=(), line=13, **k):
        f = lambda q: (CX * K + q[0] * K, GY * K - q[1] * K, *q[2:])
        poly = [f(q) for q in poly] if poly else None
        limb = ([f(q) for q in limb[0]], [r * K for r in limb[1]]) if limb else None
        from ink import spline
        M = self._poly(spline(poly)) if poly else self._limb(*limb)
        self.part(TONE, poly=poly, limb=limb, line=line, lines=[([f(q) for q in a], w * K, *t) for a, w, *t in lines], patches=[([f(q) for q in a], v) for a, v in patches],
                  soft=[([f(q) for q in a], w * K, d) for a, w, d in soft], fade=.10, cast=k.pop("cast", .35), **k)
        self.mat[M] = list(RAMP).index(mat) + 1

    def pixels(self):
        c = lambda a: a.reshape(H, K, W, K).swapaxes(1, 2).reshape(H, W, K * K)
        v, al, mt = c(self.rgb[..., 0]), c(self.a), c(self.mat)
        ink = al & (v < 30)
        solid = al.mean(2) >= .5
        body = al & ~ink & (mt > 0)
        n = np.stack([(body & (mt == i)).sum(2) for i in range(1, len(RAMP) + 1)], -1)
        m = n.argmax(-1)
        inked = (ink.sum(2) > .40 * np.maximum(al.sum(2), 1)) | (n.max(-1) == 0)
        shade = np.zeros((H, W), int)
        for i, r in enumerate(RAMP.values()):
            w = body & (mt == i + 1)
            mean = (v * w).sum(2) / np.maximum(w.sum(2), 1)
            shade[m == i] = np.digitize(mean, CUT[len(r)])[m == i]
        ok = solid & ~inked
        for _ in range(2):                        # no single stray pixels
            s = shade.copy()
            for y, x in zip(*np.where(ok)):
                q = [shade[b, a] for b, a in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)) if 0 <= b < H and 0 <= a < W and ok[b, a] and m[b, a] == m[y, x]]
                if len(q) >= 3 and shade[y, x] not in q:
                    s[y, x] = max(set(q), key=q.count)
            shade = s
        out = np.zeros((H, W, 4), "uint8")
        out[solid] = (*INKC, 255)
        for i, r in enumerate(RAMP.values()):
            for j, col in enumerate(r):
                out[ok & (m == i) & (shade == j)] = (*h(col), 255)
        return Image.fromarray(out)


def add(p, d): return (p[0] + d[0], p[1] + d[1], *p[2:])
def at(o, pts, rot=0, s=1):
    c, n = np.cos(np.radians(rot)), np.sin(np.radians(rot))
    return [(o[0] + s * (p[0] * c - p[1] * n), o[1] + s * (p[0] * n + p[1] * c), *p[2:]) for p in pts]


IDLE = dict(
    hip=(-6, 41), chest=(0, 69), head=(19, 88), head_rot=0, jaw=0,
    tail=[(-12, 38), (-29, 26), (-47, 23), (-61, 35)],
    near_arm=[(-8, 77), (-26, 61), (-19, 43)], far_arm=[(19, 74), (33, 61), (45, 66)],
    near_leg=[(-11, 40), (-3, 26), (-15, 11)], far_leg=[(3, 41), (21, 29), (15, 11)], near_foot=0, far_foot=0,
    near_wing=[(-10, 84), (-28, 95), (-38, 123), (-77, 110), (-76, 82), (-58, 62)], far_wing=[(4, 86), (-6, 106), (-8, 133), (-44, 143), (-58, 127), (-46, 104)])


def wing(c, w, far, seed):
    root, elbow, wrist, *tips = w
    web = [(*root, 1), (*elbow, 1), (*wrist, 1)]
    prev = wrist
    for i, t in enumerate(tips):
        if i:                                     # scalloped edge between two fingers
            mid = ((prev[0] + t[0]) / 2, (prev[1] + t[1]) / 2)
            web.append((mid[0] + (wrist[0] - mid[0]) * .24, mid[1] + (wrist[1] - mid[1]) * .24))
        web.append((*t, 1))
        prev = t
    mid = ((prev[0] + root[0]) / 2, (prev[1] + root[1]) / 2)
    web.append((mid[0] + (elbow[0] - mid[0]) * .22, mid[1] + (elbow[1] - mid[1]) * .22))
    fold = []
    for a, b in zip(tips, tips[1:]):
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        fold.append(([wrist, (wrist[0] * .35 + m[0] * .65, wrist[1] * .35 + m[1] * .65)], 3.5, .45))
    c.p("wing", poly=web, seed=seed, soft=fold, round_=70, cast=0 if far else .3)
    for t in tips:
        m = ((wrist[0] + t[0]) / 2 + (t[1] - wrist[1]) * .05, (wrist[1] + t[1]) / 2 - (t[0] - wrist[0]) * .05)
        c.p("scale", limb=([wrist, m, t], [1.9, 1.5, .9]), seed=seed, line=9, cast=.2)
    c.p("scale", limb=([root, elbow, wrist], [4.6, 3.4, 2.6]), seed=seed, cast=.2)
    d = np.subtract(wrist, elbow); d = d / np.hypot(*d)
    c.p("bone", poly=[(wrist[0] - 2.4, wrist[1], 1), (wrist[0] + d[0] * 9 + 3, wrist[1] + d[1] * 9, 1), (wrist[0] + 2.6, wrist[1] - 1, 1)], line=9, seed=seed, cast=0)


def leg(c, L, rot, seed):
    hip, knee, ank = L
    c.p("scale", limb=([knee, ((knee[0] + ank[0]) / 2 - 1, (knee[1] + ank[1]) / 2), ank], [6.4, 5.6, 4.4]), seed=seed)
    f = lambda pts: at(ank, pts, rot)
    c.p("scale", poly=f([(-6, 2), (0, 5), (8, 2), (17, -4), (18, -9), (12, -11, 1), (-6, -11, 1), (-9, -6)]), seed=seed + 1, lines=[(f([(7, -10), (6, -5)]), 1.1), (f([(12.5, -10), (11.5, -6)]), 1.1)])
    for x in (4.5, 10.5, 16.5):
        c.p("bone", poly=f([(x - 2.4, -6.5), (x + 1.5, -6.2), (x + 5.6, -11, 1), (x - 1.8, -11, 1)]), seed=seed, line=9, cast=0)
    c.p("bone", poly=f([(-7, -5, 1), (-13, -11, 1), (-5, -11, 1)]), seed=seed, line=9, cast=0)
    m = ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2 + 1)
    c.p("scale", limb=([hip, m, knee], [11, 10.5, 7]), seed=seed + 2, patches=[(at(m, [(-6, 6), (3, 7), (7, 1), (0, 2)]), .25)], lines=[(at(knee, [(-5, 3), (0, -3), (5, -1)]), 1.0, (.3, .3))])


def arm(c, A, seed, fist_rot=0):
    s, e, w = A
    c.p("scale", limb=([s, ((s[0] + e[0]) / 2 - 1, (s[1] + e[1]) / 2), e], [8, 8.4, 6]), seed=seed)
    d = np.subtract(w, e); n = np.hypot(*d); d = d / n; ang = np.degrees(np.arctan2(d[1], d[0]))
    c.p("scale", limb=([e, add(e, d * n * .42), add(e, d * n * .95)], [6.4, 10, 6.4]), seed=seed + 1, patches=[(at(add(e, d * n * .4), [(-6, 6), (4, 8), (9, 4), (2, 3)], ang), .28)],
        lines=[(at(add(e, d * n * .4), [(-6, -2), (2, -4), (9, -2)], ang), 1.0, (.2, .2))])
    for q in (-3, 3):                             # elbow spikes
        pass
    c.p("bone", poly=at(e, [(-3, 4, 1), (-13, 1, 1), (-3, -4, 1)], ang), seed=seed, line=9, cast=0)
    f = lambda pts: at(add(w, d * 3), pts, ang + fist_rot)
    c.p("scale", poly=f([(-6, 6), (2, 9), (9, 7), (11, 0), (9, -7), (1, -9), (-6, -6)]), seed=seed + 2, patches=[(f([(-3, 6), (2, 8), (8, 6.5), (9, 3), (3, 4), (-3, 2)]), .34)],
        lines=[(f([(10, 3.4), (3, 3.2)]), 1.0, (1, .3)), (f([(11, -1.4), (3, -1.2)]), 1.0, (1, .3))])
    c.p("scale", poly=f([(-3, -3), (4, -4), (7, -8), (3, -11), (-4, -9)]), seed=seed + 3, line=10, cast=.2)
    for y in (6, 1, -4):
        c.p("bone", poly=f([(8, y + 1.8, 1), (14, y - .8, 1), (8.6, y - 2, 1)]), seed=seed, line=8, cast=0)


def head(c, P):
    f = lambda pts: at(P["head"], pts, P["head_rot"])
    j = lambda pts: f(at((6, 1), [(x - 6, y - 1, *r) for x, y, *r in pts], -P["jaw"]))
    c.p("bone", poly=f([(16, 13, 1), (15, 23), (8, 31), (-3, 35, 1), (3, 28), (7, 20), (7, 12, 1)]), seed=40)                       # far horn, whole
    if P["jaw"] > 2:
        c.p("wing", poly=f([(4, 6), (28, 6), (27, -6), (8, -6)]), seed=41, cast=0)
    c.p("scale", poly=j([(-3, 3), (7, 2), (20, 2), (31, 4, 1), (34, 1), (33, -9), (28, -13), (14, -14), (3, -11), (-4, -4)]), seed=42,
        patches=[(j([(12, -5), (28, -3), (30, -7), (16, -10)]), .22)], lines=[(j([(1, -2), (6, -6), (8, -11)]), 1.0, (.3, .3))])
    c.p("scale", poly=f([(-8, 2), (-7, 12), (0, 18), (9, 19), (15, 16, 1), (21, 13), (28, 14), (33, 11), (33, 5), (30, 2, 1), (18, 3), (7, 1), (-2, -4)]), seed=44,
        patches=[(f([(2, 16), (10, 17), (12, 14), (3, 12)]), .25), (f([(20, 12), (29, 12.5), (30, 9), (21, 9)]), .22)],
        lines=[(f([(30, 9.6), (28, 10.4)]), 1.9), (f([(20, 8), (24, 6), (30, 6)]), .9, (.3, .3))])
    for x, t in ((29, 8), (21, 5.5), (13, 4.5)):                                                                                      # underbite teeth
        c.p("bone", poly=j([(x - 2.4, 1.2, 1), (x + .4, t + 1.5, 1), (x + 2.5, 1.4, 1)]), seed=45, line=8, cast=0)
    c.p("eye", poly=f([(9, 11.5, 1), (17, 8.6, 1), (15, 6.4), (10.5, 7, 1)]), seed=46, line=9, cast=0)
    c.p("scale", poly=f([(4, 14.5), (11, 14.5), (19, 9.4, 1), (17, 8.4), (8, 11.2)]), seed=47, line=9, patches=[(f([(6, 14), (12, 13.5), (16, 10.5), (9, 12)]), .3)])
    c.p("scale", poly=f([(-3, 6, 1), (-15, 9, 1), (-9, 3), (-13, -3, 1), (-3, 0)]), seed=48, line=10)                                  # ear fin
    c.p("bone", poly=f([(3, 14, 1), (1, 20), (-3, 24, 1), (-4.5, 20.5, 1), (-7.5, 23, 1), (-9, 18, 1), (-7, 10, 1)]), seed=49, lines=[(f([(-8, 14.5), (-3, 15.5), (3, 17)]), .9)])  # near horn, broken


def dragon(P):
    c = Px()
    hip, ch = P["hip"], P["chest"]
    wing(c, P["far_wing"], True, 10)
    if not P.get("wing_front"):
        wing(c, P["near_wing"], False, 14)
    T = P["tail"]
    d = np.subtract(T[-1], T[-2]); d = d / np.hypot(*d); a = np.degrees(np.arctan2(d[1], d[0]))
    c.p("bone", poly=at(T[-1], [(-2, 4, 1), (-3, 13, 1), (6, 4.5, 1), (18, 0, 1), (6, -4.5, 1), (-3, -13, 1), (-2, -4, 1)], a), seed=20)
    c.p("scale", limb=(T, [11, 9.5, 7, 4]), seed=21)
    for i, s in ((.34, 6), (.60, 5.2), (.82, 4.2)):
        q = np.array(T); k = i * (len(T) - 1); n = int(k); b = q[n] + (q[n + 1] - q[n]) * (k - n); u = (q[n + 1] - q[n]) / np.hypot(*(q[n + 1] - q[n])); nrm = np.array([u[1], -u[0]]); nrm = nrm if nrm[1] > 0 else -nrm
        r = np.interp(i, [0, .33, .66, 1], [11, 9.5, 7, 4]) - 1
        c.p("wing", poly=[(*(b + nrm * r - u * s), 1), (*(b + nrm * (r + s * 1.9) + u * s * .9), 1), (*(b + nrm * r + u * s), 1)], seed=22, line=9, cast=0)
    leg(c, P["far_leg"], P["far_foot"], 24)
    arm(c, P["far_arm"], 28, P.get("fist", 0))
    o = lambda pts, k=1: [add(p, (hip[0] * (1 - t) + ch[0] * t, hip[1] * (1 - t) + ch[1] * t)) for *p, t in pts]
    # neck, then a wedge-shaped trunk: narrow waist, huge chest. The last number says how much a point follows the chest.
    nk = add(P["head"], (-1, 3))
    c.p("scale", limb=([add(ch, (3, 8)), add(ch, ((nk[0] - ch[0]) * .55, (nk[1] - ch[1]) * .7 + 3)), nk], [14, 11.5, 9.5]), seed=32)
    c.p("scale", poly=o([(-9, 6, 0), (-13, 0, 0), (-7, -9, 0), (6, -10, 0), (12, -2, 0), (11, 8, 0), (21, -6, 1), (23, 5, 1), (15, 14, 1), (0, 18, 1), (-14, 14, 1), (-19, 3, 1), (-14, -9, 1)]), seed=33,
        patches=[(o([(-12, 11, 1), (-2, 15, 1), (0, 10, 1), (-10, 6, 1)]), .25)], round_=90)
    c.p("belly", poly=o([(4, -9, 0), (11, -2, 0), (10, 8, 0), (20, -5, 1), (22, 5, 1), (15, 12.5, 1), (8, 9, 1), (5, -2, 1), (3, 6, 0), (1, -3, 0)]), seed=34, line=9, cast=0, round_=60,
        lines=[(o([(5, 6, 1), (14, 3.5, 1), (22, 5, 1)]), 1.0), (o([(4, -3, 1), (13, -6, 1), (21, -5, 1)]), 1.0), (o([(2, 9, 0), (7, 7, 0), (13, 9, 0)]), 1.0), (o([(1, 1, 0), (6, -.5, 0), (12, 1, 0)]), 1.0)])
    leg(c, P["near_leg"], P["near_foot"], 36)
    head(c, P)
    if P.get("wing_front"):
        wing(c, P["near_wing"], False, 14)
    arm(c, P["near_arm"], 52, P.get("fist", 0))
    s = P["near_arm"][0]                                                                                                              # shoulder cap
    c.p("scale", poly=[add(s, q) for q in ((-11, 0), (-8, 9), (2, 12), (11, 7), (12, -3), (5, -9), (-6, -8))], seed=58, patches=[([add(s, q) for q in ((-7, 5), (0, 9), (6, 6), (-1, 3))], .32)])
    c.p("bone", poly=[(*add(s, (-6, 9)), 1), (*add(s, (-10, 19)), 1), (*add(s, (1, 11)), 1)], seed=59, line=9, cast=0)
    return c.pixels()
