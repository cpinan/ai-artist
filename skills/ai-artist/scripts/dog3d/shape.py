# Shared by all steps: the spec, the place of the head, and which way the hair lies at any point of the body.
import json, os
import numpy as np
SPEC = json.load(open(os.environ["DOG_SPEC"])); NAME, MUZ = SPEC["name"], SPEC["muzzle"]
def rgb(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])          # "#rrggbb" as seen on the screen
def paint(h): return rgb(h) ** 1.45                                                   # the space in which coat.py mixes colours
COLOURS = ["base", "second", "third"]; COAT = [SPEC["colours"].get(c, SPEC["colours"]["base"]) for c in COLOURS]
def contrast(h, dark, mid, light): return float(np.interp(paint(h).max(), [.075, .56, .86], [dark, mid, light]))    # hairs show more on dark coats
C, K, OFF = np.array([0, -.36, .62]), SPEC["head"], np.array([0, .035, -.045])            # head space of sculpt.py
def head(P):
    h = (P - C - OFF) / K + C; h[:, 1] = np.where(h[:, 1] < -.46, -.46 + (h[:, 1] + .46) / MUZ, h[:, 1]); return h
def ss(a, b, v): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def flow(P):
    x, y, z = P.T; ax = np.abs(x); sx = np.sign(x); n = len(P)
    d = np.tile(np.array([0, .9, -.30], np.float32), (n, 1)); d[:, 2] -= .5 * ss(.44, .34, z)
    def mix(k, v): k = np.clip(k, 0, 1)[:, None]; d[:] = d * (1 - k) + np.stack(np.broadcast_arrays(*v), 1) * k
    mix(ss(-.18, -.26, y) * (z > .33), (0 * x, .45 + 0 * x, -.9 + 0 * x))                               # throat and chest fall down
    mix(ss(.27, .20, z), (0 * x, .12 + 0 * x, -1 + 0 * x))                                              # legs
    mix(ss(.050, .028, z), (0 * x, -.8 + 0 * x, -.5 + 0 * x))                                           # paws forward
    h = head(P); hx, hy, hz = h.T; hk = ss(-.27, -.31, y) * ss(.52, .56, z)
    mix(hk, (hx * 6, .9 + 0 * x, (hz - .628) * 5)); mix(hk * ss(.055, .064, np.abs(hx)), (0 * x, .15 + 0 * x, -1 + 0 * x))   # face back and out, ears down
    t = np.clip((y - .28) / .2, 0, 1); mix(ss(.285, .32, y) * (z > .40), (0 * x, 1 - .85 * t, .12 + .95 * t))              # along the tail
    return d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
