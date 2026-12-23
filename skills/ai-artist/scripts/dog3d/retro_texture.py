# One 64x64 texture, 16 colours: the size a Nintendo 64 could hold for one character (CI4 format).
import os, sys, math, random
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shape import SPEC, COAT, COLOURS, rgb
random.seed(8); rng = np.random.default_rng(8)
def shade(h): c = rgb(h) * 255; return tuple(c), tuple(c * np.array([.86, .78, .72]) if c.max() > 90 else c * .66)       # hair and its darker tone
TONE = [shade(h) for h in COAT]; WHITE, CREAM = TONE[0]
def tone_at(p):                                                                        # colour of the coat at a point of the body
    for q in SPEC["patches"]:
        if sum(((a - b) / c) ** 2 for a, b, c in zip(p, q["at"], q["size"])) < 1.3: return TONE[COLOURS.index(q["colour"])]
    return TONE[0]
FACE = [TONE[COLOURS.index(SPEC["face"][s])] for s in ("left", "right")]; LEGS = tone_at((.07, -.15, .33)), tone_at((-.07, -.15, .33)); TAIL = tone_at((0, .45, .53))
T = np.zeros((64, 64, 3))
grid = rng.random((9, 9))
def noise(x, y):          # soft noise, 0..1
    x, y = x % 8, y % 8; i, j = int(x), int(y); a, b = x - i, y - j
    g = lambda p, q: grid[q % 8, p % 8]
    return (g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b) + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b
def mix(a, b, k): return tuple(p * (1 - k) + q * k for p, q in zip(a, b))
def fur(base, dark, k): return mix(base, dark, max(0, min(1, k)))
# body, 64x32: across = around the body from the belly, down = from chest to rump
spots = SPEC.get("retro_spots") or []
if not spots:                                                                          # unrolled from the patches of the realistic dog
    for q in SPEC["patches"]:
        (px, py, pz), (rx, ry, rz) = q["at"], q["size"]
        if py > .32 or py < -.17 and pz > .46: continue                                   # tail and neck are not on the body
        a, b = max(.10, (py - ry * .8 + .27) / .56), min(.90, (py + ry * .8 + .27) / .56)     # keep off the closed ends
        spots.append((math.atan2(px, .40 - pz) / math.tau % 1, (a + b) / 2, max(rx, rz) * .75 / .13 / math.tau, (b - a) / 2 / 1.1, q["colour"]))
for y in range(32):
    for x in range(64):
        u, v = (x + .5) / 64, (y + .5) / 32
        belly = abs(math.cos(math.pi * u)) ** 3
        c = fur(WHITE, CREAM, .75 * belly + .25 * noise(x / 5, y / 4))
        for su, sv, ru, rv, col in spots:
            k = COLOURS.index(col)
            du = (u - su + .5) % 1 - .5
            if (du / ru) ** 2 + ((v - sv) / rv) ** 2 < .72 + .6 * noise(x / 4 + k * 3, y / 4):
                c = fur(*TONE[k], 1.3 * noise(x / 3, y / 3) - .35 + .4 * belly)
        T[y, x] = c
# head from the front, 32x32, and from behind, 16x16
def head(px, py, n):
    x, z = (px + .5) / n * 2 - 1, 1 - (py + .5) / n * 2          # -1..1, x > 0 is the right side of the picture
    w = .12 + .10 * noise(px * 32 / n / 4, py * 32 / n / 4)
    if SPEC["face"]["blaze"] and abs(x) < w or SPEC["face"]["muzzle"] and z < -.30 + .12 * noise(px * 8 / n, 1): return fur(WHITE, CREAM, .55 * max(0, -z - .45) + .15 * abs(x))
    return fur(*FACE[x < 0], .5 * max(0, -z) + .25 * noise(px, py / 2))
for y in range(32):
    for x in range(32): T[32 + y, x] = head(x, y, 32)
for y in range(16):
    for x in range(16): T[32 + y, 32 + x] = head(x, y, 16)
def dot(cx, cy, rx, ry, c, soft=.35):
    for y in range(32):
        for x in range(32):
            d = ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2
            if d < 1 + soft: T[32 + y, x] = mix(c, T[32 + y, x], max(0, min(1, (d - 1 + soft / 2) / soft)))
for s in (-1, 1):
    cx = 16 + s * 6.6
    dot(cx, 14.0, 4.1, 5.2, (48, 30, 40), .2); dot(cx, 14.2, 3.4, 4.5, (255, 255, 255), .2); dot(cx - s * .25, 14.8, 2.35, 3.5, (38, 26, 40), .2); dot(cx - s * .25 + .9, 13.0, 1.0, 1.2, (255, 255, 255), .2)
for x in range(11, 21):                                                     # smile
    T[32 + 25 - round(abs(x - 15.5) * .28), x] = (120, 62, 58) if max(WHITE) > 130 else tuple(c * .5 for c in CREAM)
T[32 + 24, 15:17] = T[32 + 23, 15:17] = (150, 98, 90) if max(WHITE) > 130 else tuple(c * .5 for c in CREAM)
# legs: 8x16 strips, top to paw
for y in range(16):
    for x in range(8):
        n = noise(x / 2, y / 3)
        T[32 + y, 48 + x] = fur(*LEGS[0], n * .7) if not SPEC["socks"] or y < 6 + 2.5 * n else fur(WHITE, CREAM, .3 * n)
        T[32 + y, 56 + x] = fur(*LEGS[1], n) if not SPEC["socks"] or y < 10 + 2.5 * n else fur(WHITE, CREAM, .3 * n)
        T[48 + y, 32 + x] = fur(*FACE[0], y / 18 + .3 * n)                    # left ear
        T[48 + y, 40 + x] = fur(*FACE[1], y / 16)                              # right ear
        T[48 + y, 48 + x] = fur(*TAIL, n) if not SPEC["tail_tip"] or y < 10 + 2 * n else WHITE   # tail
T[32 + 15, 48:64:1] = CREAM
for x in (50, 53, 58, 61): T[32 + 14:32 + 16, x] = tuple(c * .62 for c in CREAM)              # toes
T[48:52, 56:64], T[52:56, 56:64], T[56:60, 56:64], T[60:64, 56:64] = tuple(rgb(SPEC["collar"] or COAT[0]) * 255), (246, 196, 52), (34, 26, 34), (236, 128, 128)
im = Image.fromarray(T.clip(0, 255).astype(np.uint8)).quantize(16, Image.MEDIANCUT, kmeans=6, dither=Image.Dither.NONE).convert("RGB")
im.save(sys.argv[1]); print("colours", len(im.getcolors()))
