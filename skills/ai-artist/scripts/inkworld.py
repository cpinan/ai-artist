"""Draws inked, painted places and props from shapes: stone, wood, metal, stained glass, rope, wax, frames, tiles, light.

No image model: numpy, scipy, Pillow. ink.py draws the characters that stand in these places. Units are final pixels; light comes
from the top left. A part is its painted area; the ink lies outside it, so stones with a gap between them give a black joint.

    w = World(1024, 1024)                                   # uv run --with pillow --with numpy --with scipy python place.py
    w.part(rect(20, 20, 400, 200, 10), "#5b5963", bevel=9, ink=12, seed=1)
    w.crack([(300, 20), (270, 70), (280, 110)], 9)
    w.save("stone.png")"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as N

INK = "#121116"
_cache = {}


def rgb(c):
    return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float) if isinstance(c, str) else np.array(c, float)


def mix(a, b, t):
    return rgb(a) * (1 - t) + rgb(b) * t


def brush(size, long, short, angle, seed):
    """Repeating noise stretched along one direction: brush strokes. angle in degrees, counter-clockwise on screen."""
    k = (size, long, short, angle, seed)
    if k not in _cache:
        h, w = size
        fy, fx = np.meshgrid(np.fft.fftfreq(h), np.fft.rfftfreq(w), indexing="ij")
        a = math.radians(-angle)
        u, v = fx * math.cos(a) + fy * math.sin(a), -fx * math.sin(a) + fy * math.cos(a)
        f = np.fft.rfft2(np.random.default_rng(int(abs(seed) * 97)).standard_normal(size)) * np.exp(-2 * math.pi ** 2 * ((u * long) ** 2 + (v * short) ** 2))
        n = np.fft.irfft2(f, size)
        _cache[k] = (n / n.std()).astype("float32")
    return _cache[k]


def planes(size, cell, seed):
    """Overlapping flat brush marks, like thick paint or chipped stone. Values about -1.6 to 1.6."""
    k = (size, "p", cell, seed)
    if k not in _cache:
        from scipy.spatial import cKDTree
        q, g = 4, np.random.default_rng(int(abs(seed) * 97))
        h, w = size[0] // q, size[1] // q
        n = int(size[0] * size[1] / cell ** 2)
        y, x = np.mgrid[:h, :w].astype("float32")
        a = [N.gaussian_filter(g.standard_normal((h, w)), cell / q * .22, mode="wrap") for _ in range(2)]
        y, x = (c + b / b.std() * cell / q * .20 for c, b in zip((y, x), a))
        u, t = (x * .82 - y * .57) * .62, (x * .57 + y * .82) * 1.25             # long marks along the brush direction
        lo, hi = np.array([t.min(), u.min()]), np.array([t.max(), u.max()])
        n = int(n * np.prod(hi - lo) / (h * w))
        i = cKDTree(lo + g.random((n, 2)) * (hi - lo)).query(np.c_[t.ravel(), u.ravel()], workers=1)[1]
        v = np.clip(g.standard_normal(n), -1.6, 1.6)[i].reshape(h, w)
        _cache[k] = N.gaussian_filter(N.zoom(v, q, order=1), 1.6).astype("float32")
    return _cache[k]


# --- shapes: lists of points. A third value 1 = sharp corner, only used by curve()
def rect(x0, y0, x1, y1, r=8):
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    return soften([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], r)


def soften(pts, r=8):
    """Round the corners of a polygon."""
    out, n = [], len(pts)
    for i in range(n):
        a, b, c = (np.array(pts[(i + k) % n][:2], float) for k in (-1, 0, 1))
        u, v = a - b, c - b
        q = min(r, np.hypot(*u) / 2, np.hypot(*v) / 2)
        p0, p1 = b + u / max(np.hypot(*u), 1e-6) * q, b + v / max(np.hypot(*v), 1e-6) * q
        out += [tuple((1 - t) ** 2 * p0 + 2 * t * (1 - t) * b + t * t * p1) for t in (0, .25, .5, .75, 1)]
    return out


def oval(x, y, rx, ry=None, a0=0, a1=360, n=72):
    ry = rx if ry is None else ry
    return [(x + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + (a1 - a0 != 360))]


def curve(pts, closed=True, step=12):
    """Smooth line through points."""
    n, out, P = len(pts), [], np.array([p[:2] for p in pts], float)
    ix = (lambda i: i % n) if closed else (lambda i: min(max(i, 0), n - 1))

    def tan(j, L):
        if len(pts[ix(j)]) > 2 and pts[ix(j)][2]:
            return np.zeros(2)
        v = P[ix(j + 1)] - P[ix(j - 1)]
        return v / max(np.hypot(*v), 1e-6) * L / 3
    for i in range(n if closed else n - 1):
        a, b = P[ix(i)], P[ix(i + 1)]
        L = np.hypot(*(b - a))
        c1, c2 = a + tan(i, L), b - tan(i + 1, L)
        for t in np.arange(step) / step:
            out.append(tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t * t * c2 + t ** 3 * b))
    return out if closed else out + [tuple(P[-1])]


def strip(pts, w):
    """Outline of a line with a width: bars, straps, lead lines. w = one number or one for each point."""
    P = np.array([p[:2] for p in pts], float)
    W = np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(w)), w) if np.ndim(w) else np.full(len(P), float(w))
    t = np.gradient(P, axis=0)
    n = np.c_[-t[:, 1], t[:, 0]] / np.maximum(np.hypot(*t.T), 1e-6)[:, None]
    return [tuple(p) for p in P + n * W[:, None] / 2] + [tuple(p) for p in (P - n * W[:, None] / 2)[::-1]]


def wobble(pts, amount=1.5, seed=0, step=9):
    """Hand-made edge: small slow waves along the outline."""
    P = np.array([p[:2] for p in pts] + [pts[0][:2]], float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    n = max(int(d[-1] / step), 8)
    s = np.linspace(0, d[-1], n, endpoint=False)
    Q = np.c_[np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])]
    g = np.random.default_rng(int(abs(seed) * 97)).standard_normal((n, 2))
    g = N.gaussian_filter1d(g, 2.2, axis=0, mode="wrap")
    return [tuple(p) for p in Q + g / max(g.std(), 1e-6) * amount]


class World:
    def __init__(self, w, h, background=None, scale=2, grain=1.0, angle=32, ink=INK):
        """background = None for transparent, or a colour. angle = direction of the brush strokes."""
        self.w, self.h, self.s, self.grain, self.angle, self.ink = w, h, scale, grain, angle, ink
        H, W = h * scale, w * scale
        self.c = np.zeros((H, W, 3), "float32")
        self.a = np.zeros((H, W), "float32")
        self.last = None
        if background is not None:
            self.c[:], self.a[:] = rgb(background), 1

    def _mask(self, pts, pad=0):
        """Soft-edged mask of a polygon and the window it covers."""
        P = np.array([p[:2] for p in pts], float) * self.s
        x0, y0 = np.maximum(np.floor(P.min(0)).astype(int) - pad, 0)
        x1, y1 = np.minimum(np.ceil(P.max(0)).astype(int) + pad + 1, [self.w * self.s, self.h * self.s])
        if x1 <= x0 or y1 <= y0:
            return None, None
        im = Image.new("L", (int(x1 - x0), int(y1 - y0)))
        ImageDraw.Draw(im).polygon([(x - x0, y - y0) for x, y in P], fill=255)
        return np.asarray(im) > 127, (slice(int(y0), int(y1)), slice(int(x0), int(x1)))

    def _over(self, win, col, k):
        c, a = self.c[win], self.a[win]
        k = k.astype("float32")
        out = k + a * (1 - k)
        c[:] = (col * k[..., None] + c * (a * (1 - k))[..., None]) / np.maximum(out, 1e-4)[..., None]
        a[:] = out

    def part(self, pts, face, light=None, dark=None, bevel=9, ink=10, top=0, top_tone=None, streak=1.0, fall=.10, seed=1, cast=.35, rim=1.0, hard=1.0, curve_=0, inside=None, side=1.0, facet=0):
        """Paint one piece. face, light, dark = colours of the flat face, of edges toward the light and away from it.

        bevel = width of the cut edge. top = height of a visible upper plane, for things seen from slightly above.
        fall = how much darker the bottom is. curve_ = 0 flat to 1 round like a column (left to right). ink = outline width, 0 = none.
        facet = strength of small flat planes, .5 to 1.5: carved stone, cut glass, thick paint."""
        s, f = self.s, rgb(face)
        li = rgb(light) if light is not None else np.minimum(mix(face, "#ffffff", .26) + 6, 255)
        dk = rgb(dark) if dark is not None else mix(face, "#0c0b12", .30)
        pad = int((ink + 26) * s)
        m, win = self._mask(pts, pad)
        if m is None:
            return self
        if inside is not None:
            m = m & (inside[win] > .5)
        if not m.any():
            return self
        out = N.distance_transform_edt(~m)
        if cast:
            sh = N.gaussian_filter(N.shift((out < ink * s).astype("float32"), (9 * s, 4 * s), order=0), 5 * s) * cast
            self.c[win] *= (1 - sh * (self.a[win] > 0))[..., None]
        if ink:
            self._over(win, rgb(self.ink), np.clip(ink * s - out + .5, 0, 1))
        d = N.distance_transform_edt(m) / s
        ys, xs = np.where(m)
        H, W = max(np.ptp(ys), 1), max(np.ptp(xs), 1)
        yy = (np.arange(m.shape[0])[:, None] - ys.min()) / H
        xx = (np.arange(m.shape[1])[None] - xs.min()) / W
        g = N.gaussian_filter(d, max(bevel * s * .18, 1.2))
        gy, gx = np.gradient(g)
        nn = np.maximum(np.hypot(gx, gy), 1e-4)
        up, left = gy / nn, gx / nn                                  # inward normal: >0 on the upper and left edges
        face_light = np.clip(up * .92 + left * .42 * side, -1, 1)
        inb = 1 / (1 + np.exp(np.clip((d - bevel) * 2.6 * hard, -50, 50))) if bevel else np.zeros_like(d)
        size = (1536 * s, 1536 * s) if max(m.shape) <= 1536 * s else (max(m.shape),) * 2
        r = random.Random(seed)
        oy, ox = (r.randrange(max(size[0] - q, 0) + 1) for q in m.shape)
        n = lambda *a: brush(size, *a)[oy:oy + m.shape[0], ox:ox + m.shape[1]]
        broad, mid = n(60 * s, 13 * s, self.angle, 3), n(26 * s, 4 * s, self.angle, 4)
        fine, spot = n(5 * s, 1.1 * s, self.angle + 6, 5), n(9 * s, 7 * s, 0, 6)
        v = (.030 * np.tanh(broad * 1.6) + .014 * mid + .012 * fine + .012 * spot) * self.grain * streak - fall * (yy - .45)
        if facet:
            P = planes(size, 26 * s, 12)[oy:oy + m.shape[0], ox:ox + m.shape[1]], planes(size, 11 * s, 13)[oy:oy + m.shape[0], ox:ox + m.shape[1]]
            v = v + facet * (.030 * P[0] + .013 * P[1])
        if curve_:
            v = v + curve_ * (.20 - .85 * np.abs(xx - .40) ** 1.5 * 1.25)
        base = np.repeat(f[None, None], 1, 0) * np.ones((*m.shape, 1))
        if top:
            t = m & ~N.shift(m, (top * s, 0), order=0, cval=False)
            t = N.gaussian_filter(t.astype("float32"), .7 * s)[..., None]
            tone = rgb(top_tone) if top_tone is not None else mix(li, f, .25)
            base = base * (1 - t) + tone * t
            lip = np.exp(-((N.distance_transform_edt(~(m & ~N.shift(m, (top * s, 0), order=0, cval=False))) / s - 1.5) / 1.6) ** 2)[..., None] * (up[..., None] > -2)
            base = base + (li - base) * lip * .55
        k = inb * np.abs(face_light) * np.where(face_light > 0, 1, .85)
        col = base + (np.where(face_light[..., None] > 0, li, dk) - base) * k[..., None]
        col = col * (1 + v)[..., None]
        edge = np.exp(-((d - 1.6) / 1.3) ** 2) * np.clip(face_light + .12, 0, 1) * rim * .55
        inner = np.exp(-((d - bevel) / 1.3) ** 2) * np.clip(-face_light, 0, 1) * rim * .16 if bevel else 0
        col = col + ((mix(li, "#ffffff", .25) - col) * (edge + inner)[..., None])
        col = col * (1 - .35 * np.exp(-(d / 1.1) ** 2))[..., None]
        self._over(win, np.clip(col, 0, 255), m.astype("float32"))
        self.last = (m, win)
        return self

    def _clip(self, pts, blur=0, clip=True, pad=None):
        pad = int((blur * 3 + 3) * self.s) if pad is None else pad
        m, win = self._mask(pts, pad)
        if m is None:
            return None, None
        k = N.gaussian_filter(m.astype("float32"), blur * self.s) if blur else m.astype("float32")
        if clip and self.last:
            M = np.zeros(self.a.shape, bool)
            M[self.last[1]] = self.last[0]
            k = k * M[win]
        return k, win

    def wash(self, pts, colour, amount=.5, blur=0, clip=True):
        """Flat or soft patch of colour on the last part: a facet, a stain, a glow on wood."""
        k, win = self._clip(pts, blur, clip)
        if k is not None:
            c = self.c[win]
            c += (rgb(colour) - c) * (k * amount * (self.a[win] > 0))[..., None]
        return self

    def line(self, pts, w=4, colour=None, amount=1, taper=(1, 1), clip=True, blur=0):
        """Line on the last part (clip=False: anywhere). Ink by default. taper = width at the start and at the end."""
        colour = self.ink if colour is None else colour
        n = len(pts)
        q = np.linspace(0, 1, max(n, 9))
        ws = w * np.where(q < .5, taper[0] + (1 - taper[0]) * q * 2, taper[1] + (1 - taper[1]) * (1 - q) * 2)
        k, win = self._clip(strip(pts, ws), blur, clip)
        if k is not None:
            self._over(win, rgb(colour), k * amount) if not clip else self.wash(strip(pts, ws), colour, amount, blur)
        return self

    def crack(self, pts, w=8, colour=None, light=None):
        """Dark crack, widest in the middle, with a lit lower edge."""
        off = [(x + w * .32, y + w * .38) for x, y in pts]
        if light is not False:
            self.line(off, w * .7, "#a39fa9" if light is None else light, .5, (.5, .1))
        return self.line(pts, w, "#1a191f" if colour is None else colour, .92, (.7, .06))

    def ball(self, x, y, r, colour="#77737a", ink=5):
        """Rivet or knob."""
        self.part(oval(x, y, r), colour, light=mix(colour, "#ffffff", .32), bevel=r * .8, ink=ink, hard=.25, streak=.4, fall=.35, rim=.15, cast=.2)
        return self.wash(oval(x - r * .32, y - r * .36, r * .34, r * .26), "#ffffff", .30, r * .16)

    def rope(self, pts, w=48, colour="#d9bd86", ink=8, pitch=1.6, lean=1, seed=1, cast=.3):
        """Twisted rope along a line. lean = 1 or -1 is the direction of the twist."""
        s, P = self.s, np.array(pts, float)
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        q = np.linspace(0, L[-1], max(int(L[-1] / 2), 8))
        C = np.c_[np.interp(q, L, P[:, 0]), np.interp(q, L, P[:, 1])]
        C = N.gaussian_filter1d(C, 3, axis=0, mode="nearest")
        Tn = np.gradient(C, axis=0)
        Tn /= np.maximum(np.hypot(*Tn.T), 1e-6)[:, None]
        pad = int((ink + 22) * s)
        m, win = self._mask(strip([tuple(c) for c in C], w * 1.25), pad)
        Y, X = np.mgrid[win[0], win[1]].astype("float32") / s
        from scipy.spatial import cKDTree
        i = cKDTree(C).query(np.c_[X.ravel(), Y.ravel()], workers=1)[1]
        dx, dy = X.ravel() - C[i, 0], Y.ravel() - C[i, 1]
        al = (q[i] + dx * Tn[i, 0] + dy * Tn[i, 1]).reshape(m.shape)
        ac = ((-dx * Tn[i, 1] + dy * Tn[i, 0]) * lean).reshape(m.shape) / (w / 2)
        step = L[-1] / max(round(L[-1] / (w * .58 * pitch)), 1)
        ph = al / step - np.sin(np.clip(ac, -1, 1) * math.pi / 2) * .75
        u = ph - np.floor(ph)
        bump = 1 - .10 * np.abs(2 * ((al / step - .75 * np.sign(ac)) % 1) - 1) ** 2
        M = (np.abs(ac) < bump) & (al > 0) & (al < L[-1])
        out = N.distance_transform_edt(~M)
        if cast:
            sh = N.gaussian_filter(N.shift((out < ink * s).astype("float32"), (8 * s, 3 * s), order=0), 4 * s) * cast
            self.c[win] *= (1 - sh * (self.a[win] > 0))[..., None]
        self._over(win, rgb(self.ink), np.clip(ink * s - out + .5, 0, 1))
        d = N.distance_transform_edt(M) / s
        nx, ny = -Tn[i, 1].reshape(m.shape) * lean, Tn[i, 0].reshape(m.shape) * lean
        lit = -(nx * .42 + ny * .9) * ac                                  # which side of the rope faces the light
        strand = np.sin(u * math.pi) ** .6
        fib = brush((1536 * s, 1536 * s), 1, 1, 0, 9)[:m.shape[0], :m.shape[1]] * 0 + np.sin((u * 5 + brush((1536 * s, 1536 * s), 14 * s, 8 * s, 0, 11)[:m.shape[0], :m.shape[1]] * .35) * 2 * math.pi)
        v = .62 * strand - .42 + lit * .50 + (u - .5) * -.22 + .05 * fib - .25 * np.exp(-(d / 3) ** 2)
        f, li, dk = rgb(colour), mix(colour, "#fff4d6", .75), mix(colour, "#4a2c12", .72)
        t = np.clip(v / .55, -1, 1)[..., None]
        col = np.where(t > 0, f + (li - f) * t, f + (f - dk) * t)
        seam = np.exp(-(np.minimum(u, 1 - u) * step / 1.9) ** 2)[..., None]
        col = col * (1 - seam * .8) + mix(self.ink, colour, .12) * seam * .8
        self._over(win, np.clip(col, 0, 255), M.astype("float32"))
        self.last = (M, win)
        return self

    # --- light: added on top, no ink
    def glow(self, x, y, rx, ry=None, colour="#dfe8f5", power=1, soft=2.0, turn=0):
        """Additive light spot. soft = how fast it fades: 2 round, 6 flat with a soft edge."""
        ry = ry or rx
        Y, X = np.mgrid[0:self.h * self.s, 0:self.w * self.s].astype("float32") / self.s
        a = math.radians(turn)
        u, v = (X - x) * math.cos(a) + (Y - y) * math.sin(a), -(X - x) * math.sin(a) + (Y - y) * math.cos(a)
        k = np.exp(-(np.hypot(u / rx, v / ry) ** soft))
        return self.light(k * power, colour)

    def light(self, k, colour):
        """Add light where k > 0 (array of the drawing size): screen, so it never turns harsh."""
        e = rgb(colour) / 255 * np.asarray(k, "float32")[..., None]
        self.c = 255 - (255 - self.c) * (1 - np.clip(e, 0, 1))
        self.a = np.maximum(self.a, 0 * self.a)
        return self

    def relight(self, ambient, k, colour="#ffffff"):
        """Night scene: multiply everything by ambient colour plus coloured light k."""
        self.c = np.clip(self.c * (rgb(ambient) / 255 + rgb(colour) / 255 * np.asarray(k, "float32")[..., None]), 0, 255)
        return self

    def grid(self):
        """X and Y of every drawing pixel, in final pixels, for light() and relight()."""
        Y, X = np.mgrid[0:self.h * self.s, 0:self.w * self.s].astype("float32") / self.s
        return X, Y

    def paste(self, im, x, y, height=None):
        """Put a finished transparent picture (from ink.py for example) with its top left at x, y."""
        k = self.s * (height / im.height if height else 1)
        im = im.convert("RGBA").resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
        full = Image.new("RGBA", (self.w * self.s, self.h * self.s))
        full.paste(im, (round(x * self.s), round(y * self.s)))
        a = np.asarray(full).astype("float32")
        self._over((slice(None), slice(None)), a[..., :3], a[..., 3] / 255)
        return self

    def image(self):
        s, (H, W) = self.s, self.a.shape
        a = self.a.reshape(H // s, s, W // s, s).mean((1, 3))
        c = (self.c * self.a[..., None]).reshape(H // s, s, W // s, s, 3).mean((1, 3)) / np.maximum(a, 1e-3)[..., None]
        return Image.fromarray(np.dstack([np.clip(c, 0, 255), a * 255]).round().astype("uint8"))

    def save(self, path):
        im = self.image()
        (im if np.asarray(im)[..., 3].min() < 255 else im.convert("RGB")).save(path, optimize=True)
        return self


def tile(w, h, draw, background, **k):
    """Seamless tile. draw(world, dx, dy) paints every piece moved by dx, dy. Pieces must be smaller than half the tile."""
    big = World(2 * w, 2 * h, background, **k)
    for dy in (-h // 2, h // 2, 3 * h // 2):
        for dx in (-w // 2, w // 2, 3 * w // 2):
            draw(big, dx, dy)
    return big.image().crop((w // 2, h // 2, w // 2 + w, h // 2 + h)).convert("RGB")


def moved(pts, dx=0, dy=0, k=1):
    return [(x * k + dx, y * k + dy, *r) for x, y, *r in pts]
