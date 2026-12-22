"""Clean vector game art from code: backgrounds in layers, UI panels, signs, robots, vehicles, sprite sheets.

    from vec import Svg, render          # python3 scene.py   (needs Google Chrome or Chromium; Pillow for pictures under 500 pixels)
    s = Svg(1720, 920)
    s.part(chamfer(100, 600, 700, 60, 14), "#5b5d78", ink=6, top="#8f8fae", bevel=9, rim=("#ff5a48", 0, 7))
    s.neon(300, 670, 80, 14, "#ff4a3c")
    render({"near.png": s}, "out", scale=1)

Every colour, width and position is a plain number, so the same drawing gives the same pixels each time."""
import html
import math
import os
import random
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

INK = "#0b0a14"
FONTS = Path(__file__).resolve().parent.parent / "fonts"
f1 = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")


def hexrgb(c):
    c = c.lstrip("#")
    return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


def mix(a, b, t):
    """Colour between a and b."""
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(hexrgb(a), hexrgb(b)))


def pts(points, closed=True):
    return "M" + "L".join(f"{f1(x)} {f1(y)}" for x, y in points) + ("Z" if closed else "")


def chamfer(x, y, w, h, c=10):
    """Rectangle with cut corners. c is one size or (top left, top right, bottom right, bottom left)."""
    a, b, d, e = (c,) * 4 if isinstance(c, (int, float)) else c
    p = [(x + a, y), (x + w - b, y), (x + w, y + b), (x + w, y + h - d), (x + w - d, y + h), (x + e, y + h), (x, y + h - e), (x, y + a)]
    return pts([q for i, q in enumerate(p) if q != p[i - 1]])


def box(x, y, w, h, r=0):
    r = min(r, w / 2, h / 2)
    if not r:
        return pts([(x, y), (x + w, y), (x + w, y + h), (x, y + h)])
    a = f"a{f1(r)} {f1(r)} 0 0 1 "
    return f"M{f1(x + r)} {f1(y)}h{f1(w - 2 * r)}{a}{f1(r)} {f1(r)}v{f1(h - 2 * r)}{a}{f1(-r)} {f1(r)}h{f1(2 * r - w)}{a}{f1(-r)} {f1(-r)}v{f1(2 * r - h)}{a}{f1(r)} {f1(-r)}Z"


def slant(x, y, w, h, k=12):
    """Parallelogram leaning right."""
    return pts([(x + k, y), (x + w, y), (x + w - k, y + h), (x, y + h)])


def ellipse(cx, cy, rx, ry=None):
    ry = ry or rx
    return f"M{f1(cx - rx)} {f1(cy)}a{f1(rx)} {f1(ry)} 0 1 1 {f1(2 * rx)} 0a{f1(rx)} {f1(ry)} 0 1 1 {f1(-2 * rx)} 0Z"


def bar(a, b, w):
    """A beam from a to b with width w."""
    d = math.dist(a, b) or 1
    nx, ny = (b[1] - a[1]) / d * w / 2, (a[0] - b[0]) / d * w / 2
    return pts([(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)])


class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.out, self.defs, self.n = w, h, [], [], 0

    def id(self):
        self.n += 1
        return f"i{self.n}"

    def add(self, x):
        self.out.append(x)
        return self

    def open(self, move="", blur=0, opacity=1, clip=None, blend=None, tint=None):
        """Start a group. tint=(colour, amount) pushes a whole layer towards the air colour: distance."""
        a = f' transform="{move}"' if move else ""
        if clip:
            i = self.id()
            self.defs.append(f'<clipPath id="{i}"><path d="{clip}"/></clipPath>')
            a += f' clip-path="url(#{i})"'
        if opacity < 1:
            a += f' opacity="{opacity}"'
        if blend:
            a += f' style="mix-blend-mode:{blend}"'
        if blur or tint:
            i = self.id()
            x = f'<feGaussianBlur stdDeviation="{blur}"/>' if blur else ""
            if tint:
                c, k = [v / 255 for v in hexrgb(tint[0])], tint[1]
                x += '<feColorMatrix values="' + " ".join(" ".join(f1(1 - k) if j == r else "0" for j in range(3)) + f" 0 {c[r] * k:.3f}" for r in range(3)) + ' 0 0 0 1 0"/>'
            self.defs.append(f'<filter id="{i}" x="0" y="0" width="{self.w}" height="{self.h}" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB">{x}</filter>')
            a += f' filter="url(#{i})"'
        return self.add(f"<g{a}>")

    def close(self):
        return self.add("</g>")

    def grad(self, stops, a=(0, 0), b=(0, 1), radial=None, units="objectBoundingBox"):
        """Gradient fill. stops = [(0, colour), (1, colour, opacity)]. radial=(cx, cy, r)."""
        i = self.id()
        st = "".join(f'<stop offset="{s[0]}" stop-color="{s[1]}" stop-opacity="{s[2] if len(s) > 2 else 1}"/>' for s in stops)
        if radial:
            self.defs.append(f'<radialGradient id="{i}" gradientUnits="{units}" cx="{radial[0]}" cy="{radial[1]}" r="{radial[2]}">{st}</radialGradient>')
        else:
            self.defs.append(f'<linearGradient id="{i}" gradientUnits="{units}" x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}">{st}</linearGradient>')
        return f"url(#{i})"

    def path(self, d, fill="none", stroke=None, w=0, opacity=1, extra=""):
        s = f' stroke="{stroke}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"' if stroke else ""
        return self.add(f'<path d="{d}" fill="{fill}"{s}{"" if opacity == 1 else f" opacity=\"{opacity}\""} {extra}/>')

    def part(self, d, base, ink=5, top=None, bevel=6, low=None, rim=(), inside=None, ink_colour=INK):
        """One solid piece: base colour, light strip on top, dark strip below, coloured rim light, ink line.

        rim = (colour, dx, dy) or a list: light from the side the edge faces, e.g. (red, 0, 6) = from above, (red, 6, 0) = from the left.
        inside = function(self) that draws details cut off at the edge of the piece."""
        i = self.id()
        self.defs.append(f'<clipPath id="{i}"><path d="{d}"/></clipPath>')
        big = f"M-9999-9999H19999V19999H-9999Z{d}"
        self.add(f'<g clip-path="url(#{i})">').path(d, base)
        edge = lambda c, dx, dy, o=1: self.add(f'<path d="{big}" transform="translate({dx} {dy})" fill="{c}" fill-rule="evenodd" opacity="{o}"/>')
        k = ink / 2
        if low:
            edge(low, 0, -bevel - k)
        if top:
            edge(top, 0, bevel + k)
        if inside:
            inside(self)
        for c, dx, dy in ([rim] if rim and isinstance(rim[0], str) else rim):
            edge(c, dx + math.copysign(k, dx) * bool(dx), dy + math.copysign(k, dy) * bool(dy))
        self.add("</g>")
        return self.path(d, "none", ink_colour, ink) if ink else self

    def glow(self, cx, cy, rx, ry, colour, power=.8):
        """Soft light in the air."""
        i = self.grad([(0, colour, power), (.35, colour, power * .42), (1, colour, 0)], radial=(.5, .5, .5))
        return self.path(ellipse(cx, cy, rx, ry), i, extra='style="mix-blend-mode:screen"')

    def neon(self, x, y, w, h, colour, housing="#2b2d42", ink=4, spread=5, frame=5):
        """Lamp: glow, dark housing, coloured tube, almost white core."""
        m = min(w, h)
        self.glow(x + w / 2, y + h / 2, w / 2 + m * spread, h / 2 + m * spread, colour, .6)
        if housing:
            self.part(chamfer(x - frame - 1, y - frame, w + 2 * frame + 2, h + 2 * frame, 4), housing, ink)
        self.path(box(x, y, w, h, 2), colour)
        m = max(1.5, min(w, h) * .2)
        return self.path(box(x + m, y + m, w - 2 * m, h - 2 * m, 2), mix(colour, "#ffffff", .82))

    def cone(self, x, y, w0, w1, length, colour, power=.45):
        """Light beam pointing down."""
        g = self.grad([(0, colour, power), (1, colour, 0)])
        return self.path(pts([(x - w0 / 2, y), (x + w0 / 2, y), (x + w1 / 2, y + length), (x - w1 / 2, y + length)]), g, extra='style="mix-blend-mode:screen"')

    def limb(self, points, w, base, light=None, dark=None, ink=5, d=None):
        """Arm, leg, hose or tail: a round tube through the points, drawn with one curve."""
        if d is None:
            p = points
            d = f"M{f1(p[0][0])} {f1(p[0][1])}" + (f"Q{f1(p[1][0])} {f1(p[1][1])} {f1(p[2][0])} {f1(p[2][1])}" if len(p) == 3 else "".join(f"L{f1(x)} {f1(y)}" for x, y in p[1:]))
        self.path(d, "none", INK, w + 2 * ink)
        self.path(d, "none", dark or base, w)
        if dark:
            self.path(d, "none", base, w * .72, extra=f'transform="translate({f1(-w * .1)} {f1(-w * .12)})"')
        return self.path(d, "none", light, w * .16, extra=f'transform="translate({f1(-w * .26)} {f1(-w * .14)})"') if light else self

    def sticker(self, colour="#ffffff", w=5, area=None):
        """Start a group with an even border around everything in it, so a sprite reads on a busy background. End with close().

        area = (x, y, w, h) that the drawing covers, in the coordinates of the group. Needed after a translate."""
        a = area or (0, 0, self.w, self.h)
        i = self.id()
        self.defs.append(f'<filter id="{i}" x="{a[0]}" y="{a[1]}" width="{a[2]}" height="{a[3]}" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB"><feGaussianBlur in="SourceAlpha" stdDeviation="{w * .62:.2f}"/>'
                         f'<feComponentTransfer result="a"><feFuncA type="linear" slope="14" intercept="-.7"/></feComponentTransfer><feFlood flood-color="{colour}"/><feComposite in2="a" operator="in"/><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
        return self.add(f'<g filter="url(#{i})">')

    def crack(self, x, y, length, angle, seed=1, w=6, light="#8f8fae"):
        """Jagged crack: thick at the start, thin at the end, one or two branches."""
        r = random.Random(seed)

        def run(x, y, length, a, w, depth):
            n = max(3, int(length / 15))
            p = [(x, y)]
            for i in range(n):
                b = a + r.uniform(-.95, .95)
                p.append((p[-1][0] + math.cos(b) * length / n, p[-1][1] + math.sin(b) * length / n))
            up, dn = [], []
            for i, q in enumerate(p):
                k = w / 2 * (1 - i / n) + .4
                up.append((q[0] - math.sin(a) * k, q[1] + math.cos(a) * k)), dn.append((q[0] + math.sin(a) * k, q[1] - math.cos(a) * k))
            d = pts(up + dn[::-1])
            self.add(f'<path d="{d}" fill="{light}" transform="translate(1.6 2)" opacity=".7"/>').path(d, INK)
            for _ in range(depth):
                q = p[r.randrange(1, n)]
                run(*q, length * .4, a + r.choice([-1, 1]) * r.uniform(.6, 1.1), w * .55, 0)
        run(x, y, length, math.radians(angle), w, 2)
        return self

    def bolt(self, x, y, r=4, colour="#2a2b3d", light="#9a9bb5"):
        if r < 6:
            return self.path(ellipse(x, y, r), colour).path(ellipse(x + r * .25, y + r * .3, r * .45), light, opacity=.45)
        self.path(ellipse(x, y, r), light, INK, r * .3).path(ellipse(x - r * .2, y - r * .25, r * .45), "#ffffff", opacity=.7)
        return self.path(f"M{f1(x - r * .5)} {f1(y + r * .3)}L{f1(x + r * .5)} {f1(y - r * .3)}", "none", INK, r * .24)

    def hazard(self, d, x, y, w, h, stripe=18, colour="#f6c619", dark="#17172a", ink=4, lean=1):
        """Warning stripes inside any shape."""
        def draw(s):
            for i in range(int(-h / stripe / 2) - 1, int((w + h) / stripe / 2) + 2):
                a = x + i * stripe * 2
                s.path(pts([(a, y + h), (a + stripe, y + h), (a + stripe + h * lean, y), (a + h * lean, y)]), dark)
        return self.part(d, colour, ink, inside=draw)

    def text(self, x, y, t, size, fill="#fdf8ea", font="RussoOne-Regular", ink=0, depth=0, dcolour=INK, anchor="start", skew=0, gap=0, light=None, glow=None):
        """Text with outline, solid drop side and optional light from above."""
        base = f'font-family="{font}" font-size="{size}" text-anchor="{anchor}" letter-spacing="{gap}"'
        t = html.escape(t)
        self.add(f'<g transform="translate({x} {y}) skewX({-skew})">')
        if glow:
            i = self.id()
            self.defs.append(f'<filter id="{i}" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="{size * .1}"/></filter>')
            self.add(f'<text {base} fill="{glow}" stroke="{glow}" stroke-width="{size * .1}" filter="url(#{i})">{t}</text>')
        for k in range(int(depth), -1, -1):
            if ink or k:
                self.add(f'<text {base} x="{k * .7:.1f}" y="{k}" fill="{dcolour}" stroke="{dcolour}" stroke-width="{ink * 2}" stroke-linejoin="round">{t}</text>')
        self.add(f'<text {base} fill="{self.grad([(0, light), (.55, fill)]) if light else fill}">{t}</text></g>')
        return self

    def svg(self, prefix=""):
        """The picture as SVG text. prefix keeps the names apart when several pictures share a page."""
        t = self._svg()
        return re.sub(r'(id="|url\(#)i(\d+)', lambda m: f"{m[1]}{prefix}i{m[2]}", t) if prefix else t

    def _svg(self):
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}"><defs>{"".join(self.defs)}</defs>{"".join(self.out)}</svg>'


def chrome():
    for c in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", shutil.which("google-chrome"), shutil.which("chromium")):
        if c and os.path.exists(c):
            return c
    raise SystemExit("Google Chrome or Chromium is needed to draw the picture")


def shot(pictures, target, scale):
    """Draw one or more pictures below each other on one page."""
    face = "".join(f'@font-face{{font-family:"{f.stem}";src:url("{f.as_uri()}")}}' for f in FONTS.glob("*.ttf"))
    w, h = max(500, *(math.ceil(s.w) for s in pictures)), max(400, sum(math.ceil(s.h) for s in pictures))
    body = "".join(f'<div style="height:{math.ceil(s.h)}px">{s.svg(f"p{k}_")}</div>' for k, s in enumerate(pictures))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        page = Path(t) / "p.html"
        page.write_text(f"<meta charset=utf-8><style>{face}body{{margin:0;overflow:hidden}}svg{{display:block}}</style>{body}")
        for k in range(2):
            try:
                subprocess.run([chrome(), "--headless=new", f"--user-data-dir={t}/c{k}", "--allow-file-access-from-files", "--hide-scrollbars", "--default-background-color=00000000",
                                f"--force-device-scale-factor={scale}", f"--window-size={w},{h}", "--virtual-time-budget=1500", f"--screenshot={target}", page.as_uri()],
                               capture_output=True, timeout=40, check=True)
                break
            except subprocess.TimeoutExpired:
                if k:
                    raise
    if not Path(target).exists():
        raise SystemExit(f"{target}: nothing was drawn")


def render(pictures, out=".", scale=1, keep_svg=True):
    """pictures = {file name: Svg}. Writes transparent PNGs, and the SVG beside each.

    Small pictures (under 500 pixels) share one page, because Chrome hangs on tiny windows; cutting them out needs Pillow."""
    out = Path(out)
    small = [(n, s) for n, s in pictures.items() if s.w < 500 or s.h < 400]
    jobs = [[(n, s)] for n, s in pictures.items() if (n, s) not in small]
    if small:
        from PIL import Image
        jobs += [small[i:i + 16] for i in range(0, len(small), 16)]
    for n, s in pictures.items():
        (out / n).parent.mkdir(parents=True, exist_ok=True)
        if keep_svg:
            (out / n).with_suffix(".svg").write_text(s.svg())

    def one(job):
        if job[0] not in small:
            return shot([job[0][1]], (out / job[0][0]).resolve(), scale)
        with tempfile.TemporaryDirectory() as t:
            shot([s for _, s in job], f"{t}/all.png", scale)
            page, y = Image.open(f"{t}/all.png"), 0
            for n, s in job:
                page.crop((0, round(y * scale), round(s.w * scale), round((y + s.h) * scale))).save(out / n)
                y += math.ceil(s.h)
    with ThreadPoolExecutor(4) as x:
        list(x.map(one, jobs))
