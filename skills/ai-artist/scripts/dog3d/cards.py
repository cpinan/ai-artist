# Hair card texture: two tufts for each coat colour; and the eye. uv run --with numpy --with pillow python cards.py cards.png eye.png
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shape import SPEC, COAT, paint, contrast, rgb
EYE = rgb(SPEC["eyes"])
from PIL import Image, ImageDraw
rng = np.random.default_rng(3); w, h, k = 170, 512, 2
g = 1 / 1.45; cols = [np.array(c) ** g for c in (paint(q) for q in COAT)]; out = np.zeros((h, 1024, 4), np.float32)
for i in range(6):
    c = cols[i // 2]; a = Image.new("L", (w * k, h * k)); s = Image.new("L", (w * k, h * k), 128); da, ds = ImageDraw.Draw(a), ImageDraw.Draw(s)
    for j in range(34):
        x0 = w * k * (.16 + .68 * rng.random()); L = h * k * (.35 + .62 * rng.random()) * (1 - .35 * abs(x0 / (w * k) - .5) * 2); bend = rng.normal(0, .10) * w * k + (x0 - w * k / 2) * -.15; wd = rng.uniform(3.2, 5.6) * k / 2; t = int(128 + rng.normal(0, 30))
        p = [(x0 + bend * (u ** 2), h * k - 1 - L * u, wd * (1 - u) ** .6) for u in np.linspace(0, 1, 26)]
        for (xa, ya, r), (xb, yb, _) in zip(p, p[1:]):
            for d, v in ((da, 255), (ds, t)): d.line((xa, ya, xb, yb), fill=v, width=max(1, int(r * 2)))
    a, s = (np.asarray(q.resize((w, h), Image.LANCZOS), np.float32) / 255 for q in (a, s)); v = np.linspace(1, 0, h)[:, None]
    amp = contrast(COAT[i // 2], .6, .36, .14); rgb = c * (1 + (s[..., None] - .5) * 2 * amp) * (.95 + .07 * v[..., None]); x = 2 + i * w; out[:, x:x + w, :3] = rgb; out[:, x:x + w, 3] = a
Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(sys.argv[1])
# eye: seen along the gaze, 512 x 512, edge of the picture = edge of the ball
n = 512; yy, xx = np.mgrid[0:n, 0:n]; u, v = (xx + .5) / n * 2 - 1, (yy + .5) / n * 2 - 1; r = np.hypot(u, v); th = np.arctan2(v, u); ss = lambda a, b, q: np.clip((q - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((q - a) / (b - a), 0, 1))
fib = sum(np.sin(th * f + p) * a for f, p, a in ((37, 1, .3), (61, 2, .3), (97, .4, .25), (23, 5, .2))); base = EYE * (1 + .22 * fib * ss(.2, .5, r))[..., None] * (1.25 - .5 * ss(.35, .72, r))[..., None] * (1 + .35 * ss(-.4, .7, v))[..., None]
im = base * (1 - .93 * ss(.70, .84, r))[..., None]; scl = np.array([.62, .54, .50]); im = im + scl * (.7 * ss(.90, .95, r))[..., None] * (1 - .55 * ss(.85, 1, r))[..., None]; im = im * ss(.40, .46, r)[..., None] + .012
Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).save(sys.argv[2])
