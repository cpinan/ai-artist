"""Draws inked, softly painted cartoon art from shapes. No image model: numpy, scipy, Pillow.

Units: 4 units = 1 pixel at normal size. Light comes from the top-left."""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as N

INK = np.array([9, 9, 12.])
_noise = {}


def noise(shape, sigma, seed):
    k = (shape, sigma, seed)
    if k not in _noise:
        n = N.gaussian_filter(np.random.default_rng(seed).standard_normal((shape[0] // 2 + 1, shape[1] // 2 + 1)), sigma / 2, mode="wrap")
        n = N.zoom(n / n.std(), 2, order=1)[:shape[0], :shape[1]]
        _noise[k] = n
    return _noise[k]


def facets(shape, size, seed):
    """Small flat brush planes: every point takes the value of its nearest seed."""
    k = (shape, "f", size, seed)
    if k not in _noise:
        from scipy.spatial import cKDTree
        q, g = 4, np.random.default_rng(seed)
        h, w = shape[0] // q, shape[1] // q
        n = int(shape[0] * shape[1] / size ** 2)
        pts = g.random((n, 2)) * [h, w]
        yy, xx = np.mgrid[:h, :w].astype(float)
        yy += noise((h, w), 6, seed + 1) * 1.2
        xx += noise((h, w), 6, seed + 2) * 1.2
        i = cKDTree(pts * [1, .75]).query(np.c_[yy.ravel(), xx.ravel() * .75], workers=1)[1]
        v = np.clip(g.standard_normal(n), -1.6, 1.6)[i].reshape(h, w)
        _noise[k] = N.gaussian_filter(N.zoom(v, q, order=0), 2.2)
    return _noise[k]


def spline(pts, closed=True, step=14):
    """Smooth curve through points. A point (x, y, 1) is a sharp corner."""
    n, out = len(pts), []
    P = np.array([p[:2] for p in pts], float)
    sharp = [len(p) > 2 and p[2] for p in pts]
    idx = (lambda i: i % n) if closed else (lambda i: min(max(i, 0), n - 1))
    for i in range(n if closed else n - 1):
        a, b = P[idx(i)], P[idx(i + 1)]
        L = np.hypot(*(b - a))
        def tan(j):
            if sharp[idx(j)]:
                return np.zeros(2)
            v = P[idx(j + 1)] - P[idx(j - 1)]
            m = np.hypot(*v)
            return v / m * L / 3 if m else v
        c1, c2 = a + tan(i), b - tan(i + 1)
        t = np.linspace(0, 1, step, endpoint=False)[:, None]
        out.append((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t * t * c2 + t ** 3 * b)
    if not closed:
        out.append(P[-1:])
    return np.concatenate(out)


def move(pts, at=(0, 0), rot=0, pivot=(0, 0), scale=1, flip=False):
    """Turn (degrees, clockwise on screen), scale and shift points."""
    c, s, r = np.cos(np.radians(rot)), np.sin(np.radians(rot)), []
    sx, sy = scale if isinstance(scale, tuple) else (scale, scale)
    for p in pts:
        x, y = (p[0] - pivot[0]) * sx * (-1 if flip else 1), (p[1] - pivot[1]) * sy
        r.append((x * c - y * s + pivot[0] + at[0], x * s + y * c + pivot[1] + at[1], *p[2:]))
    return r


def joint(a, b, l1, l2, bend):
    """Elbow or knee position for a limb from a to b. bend is +1 or -1. b may come closer if it is out of reach."""
    a, b = np.array(a, float), np.array(b, float)
    d = np.hypot(*(b - a)) or 1e-6
    k = min(d, (l1 + l2) * 0.999)
    k = max(k, abs(l1 - l2) + 1)
    u = (b - a) / d
    x = (l1 * l1 - l2 * l2 + k * k) / (2 * k)
    h = np.sqrt(max(l1 * l1 - x * x, 0))
    return tuple(a + u * x + bend * h * np.array([-u[1], u[0]])), tuple(a + u * k)


class Canvas:
    def __init__(self, w, h, line=24, grain=1.0):
        self.w, self.h, self.line, self.grain = w, h, line, grain
        self.rgb, self.a = np.zeros((h, w, 3)), np.zeros((h, w), bool)

    def _poly(self, pts):
        im = Image.new("1", (self.w, self.h))
        ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1)
        return np.array(im)

    def _limb(self, pts, radii):
        im = Image.new("1", (self.w, self.h))
        d = ImageDraw.Draw(im)
        c = spline(pts, closed=False, step=30)
        r = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(radii)), radii)
        for (x, y), q in zip(c, r):
            d.ellipse((x - q, y - q, x + q, y + q), fill=1)
        return np.array(im)

    def _strokes(self, lines):
        im = Image.new("1", (self.w, self.h))
        d = ImageDraw.Draw(im)
        for ln in lines:
            pts, w = ln[0], ln[1]
            taper = ln[2] if len(ln) > 2 else (1, 1)
            c = spline(pts, closed=False, step=40)
            q = np.linspace(0, 1, len(c))
            r = w / 2 * np.where(q < .5, taper[0] + (1 - taper[0]) * q * 2, taper[1] + (1 - taper[1]) * (1 - q) * 2)
            for (x, y), k in zip(c, r):
                d.ellipse((x - k, y - k, x + k, y + k), fill=1)
        return np.array(im)

    def part(self, tones, poly=None, limb=None, lines=(), soft=(), patches=(), round_=None, seed=1, cast=0.4, line=None, sheen=1.0, ink=None, fade=0.16):
        """tones = (shadow, base, light) colours. lines = [(points, width, (start taper, end taper))], soft = [(points, width, darkness)].
        patches = [(points, amount)] lighter or darker flat areas. round_ = how far the volume curves in from the edge."""
        line = self.line if line is None else line
        M = self._poly(spline(poly)) if poly else self._limb(*limb)
        ys, xs = np.where(M)
        if not len(ys):
            return
        pad = int(line + 60)
        Y = slice(max(ys.min() - pad, 0), ys.max() + pad)
        X = slice(max(xs.min() - pad, 0), xs.max() + pad)
        m = M[Y, X]
        rgb, al = self.rgb[Y, X], self.a[Y, X]
        # soft shadow this part drops on what is already there
        if cast:
            s = N.gaussian_filter(N.shift(m.astype(float), (22, 8), order=0), 9)
            k = np.clip(s * 1.3, 0, 1) * cast
            rgb[al] *= 1 - k[al][:, None] * np.array([1, .97, .88])
        d = N.distance_transform_edt(m)
        R = round_ or max(d.max(), 1)
        q = np.clip(d / R, 0, 1)
        z = np.sqrt(1 - (1 - q) ** 2) * R
        z = N.gaussian_filter(z, max(R * .16, 3))
        gy, gx = np.gradient(z)
        nl = np.sqrt(gx ** 2 + gy ** 2 + 1)
        lit = (.50 * gx + .62 * gy + .60) / nl          # surface facing the top-left light
        yy = (np.arange(m.shape[0])[:, None] - (ys.min() - Y.start)) / max(np.ptp(ys), 1)
        v = (lit - .60) * .62 - (yy - .45) * fade
        g = self.grain
        ox = seed * 97 % 400
        big = noise((2400, 2400), 26, 3)[ox:ox + m.shape[0], ox:ox + m.shape[1]]
        mid = noise((2400, 2400), 9, 4)[ox:ox + m.shape[0], ox:ox + m.shape[1]]
        v = v + big * .045 * g + (facets((2400, 2400), 46, 7)[ox:ox + m.shape[0], ox:ox + m.shape[1]] * .055 + facets((2400, 2400), 20, 8)[ox:ox + m.shape[0], ox:ox + m.shape[1]] * .022) * g
        # brush-like steps: soft bands instead of a smooth gradient
        n = 5
        f = v * n
        st = np.floor(f)
        fr = f - st
        v = .72 * (st + 1 / (1 + np.exp(-(fr - .5) * 14))) / n + .28 * v
        L = self._strokes(lines)[Y, X] & m if lines else np.zeros_like(m)
        for pts, amt in patches:
            pm = N.gaussian_filter(self._poly(spline(pts))[Y, X].astype(float), 1.5)
            v = v + pm * amt
        # thin light rim beside the ink, strongest where an edge faces the light
        e = N.distance_transform_edt(m & ~L)
        half = line * .42
        din = np.where(L.any(), np.minimum(e, 1e9), e)
        near_out = d < half + 7
        rim = np.exp(-((np.where(near_out, d - half, din) - 4.5) / 3.0) ** 2)
        ey, ex = np.gradient(N.gaussian_filter(e, 2))
        # every pane between two lines is a little cushion of its own
        pz = N.gaussian_filter(np.minimum(e, 30), 5)
        py, px_ = np.gradient(pz)
        v = v + (px_ * .5 + py * .75) * .20 * sheen
        rimk = rim * np.clip(.30 + .75 * (ex * .6 + ey * .8), 0, 1) * sheen
        sh, ba, li = (np.array(t, float) for t in tones)
        t = np.clip(v / .5, -1, 1)[..., None]
        col = np.where(t < 0, ba + (ba - sh) * t, ba + (li - ba) * t)
        fine = noise((2400, 2400), 3.2, 6)[ox:ox + m.shape[0], ox:ox + m.shape[1]]
        streak = noise((2400, 2400), 6, 9)[ox:ox + m.shape[0], ox:ox + m.shape[1]]
        col = col * (1 + (.012 * fine + .012 * streak) * g)[..., None] + rimk[..., None] * (li * .30 + 14)
        for pts, w, amt in soft:            # creases: soft dark strokes, not ink
            k = N.gaussian_filter(self._strokes([(pts, w, (.3, .3))])[Y, X].astype(float), 2.2)
            col = col * (1 - amt * k)[..., None]
        rgb[m], al[m] = col[m], True
        ic = INK if ink is None else np.array(ink, float)
        out = N.distance_transform_edt(~m)
        edge = ((m & (d < half)) | (~m & (out < line - half)))
        edge_in = edge | L
        rgb[edge_in] = ic + np.clip(mid[edge_in], -1, 1)[:, None] * 2.5
        al[edge] = True

    def image(self, px=None):
        """Finished picture, px pixels high."""
        a = self.a
        im = Image.fromarray(np.dstack([np.clip(self.rgb, 0, 255), a * 255.]).astype("uint8"))
        pm = np.asarray(im).astype(float)
        k = (px or self.h // 4) / self.h
        size = (round(self.w * k), round(self.h * k))
        al = np.asarray(Image.fromarray((a * 255).astype("uint8")).resize(size, Image.BOX), float)
        ch = [np.asarray(Image.fromarray((pm[..., i] * a).astype("float32")).resize(size, Image.BOX)) for i in range(3)]
        rgb = np.stack(ch, -1) / np.maximum(al / 255, 1e-3)[..., None]
        return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), al]).round().astype("uint8"))
