#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pillow", "numpy", "scipy", "pyoxipng"]
# ///
"""One tool for game image files. Sources are never changed: results go to a new folder.

  uv run assets.py report   art/                          sizes, video memory, duplicates, mirrored twins
  uv run assets.py cutout   in/ -o out/                   remove a flat background, keep smooth edges
  uv run assets.py cutout   photo.png -o out/ --ai        remove any background with a model (first run downloads it)
  uv run assets.py split    sheet.png -o out/             cut an uneven sheet into one file per sprite
  uv run assets.py slice    sheet.png -o out/ --cell 32x32
  uv run assets.py resize   in/ -o out/ --max 512         or --scale 0.5; --pixel for whole steps without blur
  uv run assets.py canvas   in/ -o out/ --pivot bottom    one shared canvas for all frames, so nothing jumps
  uv run assets.py sheet    frames/ -o out/hero --fps 12 --anim walk      even grid and Godot SpriteFrames
  uv run assets.py atlas    props/ -o out/props           tight atlas and Godot AtlasTextures; --json for others
  uv run assets.py gif      frames/ -o out/walk.gif --fps 12
  uv run assets.py compress in/ -o out/                   same pixels, smaller PNG; .glb through gltfpack
  uv run assets.py compress in/ -o out/ --colours 128     lossy, or --webp 85
  uv run assets.py game     raw/ -o out/hero --max 256    cutout, resize, canvas, atlas and compress in one go

For pixel art with a fixed palette use pixel-post (pixel_post.py) before sheet or atlas."""
import argparse, hashlib, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parents[2]
EXT = {".png", ".jpg", ".jpeg", ".webp"}


def files(src, ext=EXT):
    src = Path(src)
    out = [src] if src.is_file() else sorted(p for p in src.rglob("*") if p.is_file() and p.suffix.lower() in ext and not any(x.startswith((".", "_")) for x in p.relative_to(src).parts))
    if not out:
        sys.exit(f"no usable files in {src}")
    return out, src.parent if src.is_file() else src


def target(root, base, f, suffix=None):
    p = Path(root) / f.relative_to(base)
    p = p.with_suffix(suffix) if suffix else p
    if p.exists():
        sys.exit(f"{p} already exists; choose a new folder")
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def load(p):
    with Image.open(p) as im:
        return im.convert("RGBA")


def each(a, work, suffix=None, ext=EXT):
    fs, base = files(a.input, ext)
    if Path(a.out).resolve() == Path(base).resolve():
        sys.exit("the output folder must not be the source folder")
    jobs = [(f, target(a.out, base, f, suffix)) for f in fs]
    if len({t for _, t in jobs}) < len(jobs):
        sys.exit("two sources would give the same output name")
    with ThreadPoolExecutor(4) as x:
        for (f, t), msg in zip(jobs, x.map(lambda j: work(*j), jobs)):
            print(f"{f.name}: {msg}")


def kb(n):
    return f"{n / 1024:.1f} KB" if n < 1 << 20 else f"{n / (1 << 20):.1f} MB"


# ---------------------------------------------------------------- background
def spill(rgb, bg):
    """How much of a strong background colour (green, magenta, blue ...) is in each pixel: 1 = all, 0 or less = none. None for dull colours."""
    hi = bg > (bg.max() + bg.min()) / 2
    full = bg[hi].min() - bg[~hi].max() if hi.any() and not hi.all() else 0
    return (rgb[..., hi].min(-1) - rgb[..., ~hi].max(-1)) / full if full > 70 else None


def despill(px, bg, width):
    """Take the background's tint out of the pixels near the edge."""
    from scipy import ndimage
    t = spill(px[..., :3], bg)
    if t is None:
        return px
    hi = bg > (bg.max() + bg.min()) / 2
    edge = (px[..., 3] > 0) & (t > 0) & ndimage.binary_dilation(px[..., 3] == 0, iterations=width)
    over = px[..., :3][..., hi].min(-1) - px[..., :3][..., ~hi].max(-1)
    px[..., :3][..., hi] -= np.where(edge, over, 0)[..., None] * np.ones(hi.sum())
    return px


def halo(px, bg, reach=3):
    """Mask of a painted glow in the background colour outside the outline: bright, tinted, and open to the background.
    reach: how far from the clear pixels it may start; the cutout has already cleaned the outermost ones."""
    from scipy import ndimage
    none = np.zeros(px.shape[:2], bool)
    t = spill(px[..., :3], bg)
    solid = px[..., 3] > 30
    if t is None or not solid.any() or solid.all():
        return none
    hi = bg > (bg.max() + bg.min()) / 2
    lab, n = ndimage.label((t > .13) & (px[..., :3][..., hi].max(-1) > .92 * bg.max()) & solid)
    if not n:
        return none
    size = np.bincount(lab.ravel(), minlength=n + 1)
    lab_open = np.bincount(lab[ndimage.binary_dilation(~solid, iterations=reach)], minlength=n + 1)
    area = solid.sum()
    ok = (size > .002 * area) & (size < .08 * area) & (lab_open > .8 * np.sqrt(size))   # larger: the subject itself has this colour
    ok[0] = False
    return ok[lab]


def glow(im):
    """Light painted on black: brightness becomes opacity, so fire, magic and sparks keep their soft edges."""
    rgb = np.clip((np.asarray(im.convert("RGB")).astype(np.float32) - 6) / 249, 0, 1)
    al = rgb.max(2)
    out = np.dstack([rgb / np.maximum(al, 1e-3)[..., None] * (al > 0)[..., None], al])
    return Image.fromarray((out * 255).round().astype(np.uint8)), f"brightness is opacity, {(al == 0).mean():.0%} clear"


def key(im, tol, holes, soft=False):
    """soft: see-through parts may be of any width (hair, glass, smoke). Otherwise only a narrow edge can be soft."""
    from scipy import ndimage
    px = np.asarray(im).astype(np.float32)
    rgb, old = px[..., :3], px[..., 3]
    if (old < 250).mean() > 0.02:
        return im, "already has transparency, copied"
    rim = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    bg = np.median(rim, axis=0)
    flat = (np.abs(rim - bg).max(axis=1) <= tol).mean()
    if flat < 0.7:
        return None, f"background is not flat ({flat:.0%} of the border matches); use --ai"
    share = spill(rgb, bg)
    if soft and share is None:
        return None, "--soft needs a strong background colour such as #00ff00 or #ff00ff"
    d = np.abs(rgb - bg).max(axis=2)
    lab, _ = ndimage.label(d <= tol)
    rims = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    out = np.isin(lab, rims[rims > 0])
    if holes:
        for same in [d <= tol] + ([share > 0.75] if share is not None else []):
            lab, _ = ndimage.label(same)
            out |= (np.bincount(lab.ravel())[lab] >= holes) & (lab > 0)
    width = max(2, round(max(im.size) / 250))
    near = ndimage.binary_dilation(out, iterations=2) & ~out
    if share is not None:                                # follow the tint inwards from the background
        tint = share > 0.03
        reach = ndimage.binary_dilation(out, iterations=0 if soft else width, mask=tint | out) & ~out      # 0 = no limit
        near = reach if soft else near | reach
    # An edge pixel is a mix of the background and the solid colour just inside it: measure how much of each.
    solid = ~out & ~near
    fg = None
    if solid.any():
        idx = ndimage.distance_transform_edt(~solid, return_distances=False, return_indices=True)
        fg = rgb[idx[0], idx[1]]
        v = fg - bg
        mix = ((rgb - bg) * v).sum(2) / np.maximum((v * v).sum(2), 1)
    elif soft:
        mix = 1 - share                                  # nothing is solid, for example a pane of glass
    else:
        return None, "nothing left; lower --tol, or use --soft for glass and smoke"
    alpha = np.where(out & (not soft or d <= 6), 0, np.where(near | out, np.clip(mix, 0, 1), 1))
    alpha[alpha < (0.015 if soft else 0.04)] = 0
    clean = np.where((near | out)[..., None], (rgb - bg * (1 - alpha[..., None])) / np.maximum(alpha[..., None], 0.02 if soft else 0.1), rgb)
    if fg is not None and not soft:                       # the fainter the pixel, the less its own colour can be trusted
        k = np.clip(alpha * 1.5 - 0.5, 0, 1)[..., None]
        clean = np.where((near | out)[..., None], np.clip(clean, 0, 255) * k + fg * (1 - k), clean)
    clean[alpha == 0] = 0
    res = despill(np.dstack([np.clip(clean, 0, 255), alpha * 255]), bg, width)
    return Image.fromarray(res.round().astype(np.uint8)), f"removed #{''.join(f'{int(c):02x}' for c in bg)}, {(alpha == 0).mean():.0%} clear"


def cutout(a):
    if a.ai:                                             # rembg (MIT) in its own temporary environment
        fs, base = files(a.input)
        jobs = [(str(f), str(target(a.out, base, f, ".png"))) for f in fs]
        code = ("import sys,json\nfrom rembg import remove,new_session\nfrom PIL import Image\ns=new_session(sys.argv[1])\n"
                "for i,o in json.loads(sys.argv[2]):\n remove(Image.open(i).convert('RGB'),session=s).save(o); print('cut out',o)")
        import json
        sys.exit(subprocess.run(["uv", "run", "-q", "--no-project", "--python", "3.12", "--with", "rembg[cpu]", "python", "-c", code, a.model, json.dumps(jobs)]).returncode)
    bad = []

    def work(f, t):
        im, msg = glow(load(f)) if a.glow else key(load(f), a.tol, a.holes, a.soft)
        if im is None:
            bad.append(f)
            return "SKIPPED: " + msg
        im.save(t)
        return msg
    each(a, work, ".png")
    return bool(bad)


# ---------------------------------------------------------------- sheets
def split(a):
    from scipy import ndimage
    im = load(a.input)
    if np.asarray(im)[..., 3].min() > 250:
        im, msg = key(im, a.tol, 0)
        if im is None:
            sys.exit(msg)
    px = np.asarray(im)
    solid = px[..., 3] > 16
    lab, n = ndimage.label(ndimage.binary_dilation(solid, iterations=a.gap) if a.gap else solid, structure=np.ones((3, 3)))
    boxes = []
    for i, s in enumerate(ndimage.find_objects(lab), 1):
        own = solid[s] & (lab[s] == i)
        if own.sum() < a.min:
            continue
        ys, xs = np.where(own)
        boxes.append((s[0].start + ys.min(), s[0].start + ys.max() + 1, s[1].start + xs.min(), s[1].start + xs.max() + 1, i))
    if not boxes:
        sys.exit("no sprites found")
    rows, tall = [], np.median([b[1] - b[0] for b in boxes])
    for b in sorted(boxes, key=lambda b: (b[0] + b[1]) / 2):     # read in rows, left to right
        mid = (b[0] + b[1]) / 2
        if rows and abs(mid - np.mean([(c[0] + c[1]) / 2 for c in rows[-1]])) < tall / 2:
            rows[-1].append(b)
        else:
            rows.append([b])
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    k = 0
    for r, row in enumerate(rows):
        for c, (y0, y1, x0, x1, i) in enumerate(sorted(row, key=lambda b: b[2])):
            part = px[y0:y1, x0:x1].copy()
            part[lab[y0:y1, x0:x1] != i] = 0
            t = out / f"{Path(a.input).stem}_r{r}_{c:02d}.png"
            if t.exists():
                sys.exit(f"{t} already exists; choose a new folder")
            Image.fromarray(part).save(t)
            k += 1
    print(f"{k} sprites in {len(rows)} rows" + (f"; ignored {n - k} specks" if n > k else ""))


def packer(*args):
    r = subprocess.run([sys.executable, str(ART / "sprite-atlas/scripts/atlas_pack.py"), *map(str, args)])
    if r.returncode:
        sys.exit(r.returncode)


def fresh(out):
    out = Path(out)
    if out.with_suffix(".png").exists():
        sys.exit(f"{out.with_suffix('.png')} already exists; choose a new name")
    out.parent.mkdir(parents=True, exist_ok=True)


def sheet(a):
    fresh(a.out)
    fs, _ = files(a.input)
    if len({load(f).size for f in fs}) > 1:
        sys.exit("frames have different sizes; run canvas first")
    packer(a.input, "-o", a.out, "--layout", "grid", "--format", "json" if a.json else "godot-spriteframes", "--fps", a.fps, "--anim-name", a.anim, "--cols", a.cols)


def atlas(a):
    fresh(a.out)
    packer(a.input, "-o", a.out, "--layout", "packed", "--format", "json" if a.json else "godot-atlas", "--padding", 2, "--extrude", 1)


def slice_(a):
    if Path(a.out).exists() and any(Path(a.out).iterdir()):
        sys.exit(f"{a.out} is not empty; choose a new folder")
    packer(a.input, "-o", a.out, "--slice", a.cell)


def canvas(a):
    fs, base = files(a.input)
    ims = [load(f) for f in fs]
    if a.keep:                                          # crop all frames by the same box: movement is kept
        bs = [b for b in (i.getchannel("A").getbbox() for i in ims) if b]
        if len({i.size for i in ims}) > 1:
            sys.exit("--keep needs frames of one size")
        box = (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))
        cut = [i.crop(box) for i in ims]
    else:
        cut = [i.crop(i.getchannel("A").getbbox() or (0, 0, 1, 1)) for i in ims]
    w, h = max(i.width for i in cut) + 2 * a.pad, max(i.height for i in cut) + 2 * a.pad
    for f, i in zip(fs, cut):
        c = Image.new("RGBA", (w, h))
        c.paste(i, ((w - i.width) // 2, h - a.pad - i.height if a.pivot == "bottom" else (h - i.height) // 2))
        c.save(target(a.out, base, f, ".png"))
    print(f"{len(fs)} frames on {w}x{h}, pivot {a.pivot}")


def shrink(im, a):
    k = a.scale or min(1, a.max / max(im.size))
    if a.pixel:
        n = round(1 / k) if k < 1 else round(k)
        size = (max(1, im.width // n), max(1, im.height // n)) if k < 1 else (im.width * n, im.height * n)
        return im.resize(size, Image.NEAREST)
    px = np.asarray(im).astype(np.float32)               # weight colours by alpha, or edges turn dark
    al = px[..., 3:] / 255
    size = (max(1, round(im.width * k)), max(1, round(im.height * k)))
    ch = [np.asarray(Image.fromarray(c).resize(size, Image.LANCZOS if k < 1 else Image.BICUBIC)) for c in [*(px[..., :3] * al).transpose(2, 0, 1), al[..., 0]]]
    al2 = np.clip(ch[3], 0, 1)
    rgb = np.dstack(ch[:3]) / np.maximum(al2, 1e-3)[..., None]
    rgb[al2 < 0.004] = 0
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), al2 * 255]).round().astype(np.uint8))


def resize(a):
    if not (a.scale or a.max):
        sys.exit("give --max or --scale")

    def work(f, t):
        im = load(f)
        r = shrink(im, a)
        r.save(t)
        return f"{im.width}x{im.height} to {r.width}x{r.height}"
    each(a, work, ".png")


def gif(a):
    out = Path(a.out)
    if out.exists():
        sys.exit(f"{out} already exists")
    ims = []
    for f in files(a.input)[0]:
        i = load(f)
        i = i.resize((i.width * a.zoom, i.height * a.zoom), Image.NEAREST)
        b = Image.new("RGBA", i.size, a.bg)
        b.alpha_composite(i)
        ims.append(b.convert("RGB"))
    out.parent.mkdir(parents=True, exist_ok=True)
    ims[0].save(out, save_all=True, append_images=ims[1:], duration=round(1000 / a.fps), loop=0)
    print(f"{len(ims)} frames, {kb(out.stat().st_size)}")


# ---------------------------------------------------------------- size
def squeeze(f, t, colours=0, webp=0):
    import oxipng
    e = f.suffix.lower()
    if e == ".glb":
        r = subprocess.run(["gltfpack", "-i", str(f), "-o", str(t), "-noq", "-kn", "-km", "-ke", *(["-si", str(colours)] if 0 < colours < 1 else [])], capture_output=True, text=True)
        if r.returncode:
            return "FAILED: " + (r.stderr or r.stdout).strip()[:120]
        if t.stat().st_size >= f.stat().st_size:
            shutil.copyfile(f, t)
    elif e in (".jpg", ".jpeg") and not webp:
        shutil.copyfile(f, t)                            # saving a JPEG again only loses quality
        return "JPEG copied as it is"
    elif webp:
        load(f).save(t, "WEBP", quality=webp, method=6, exact=False)
    else:
        im = load(f)
        note = ""
        if colours:
            q = im.quantize(int(colours), method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
            x, y = (np.asarray(i.convert("RGBA")).astype(np.float32) for i in (im, q))
            w = x[..., 3:] / 255
            err = float(np.sqrt((((x[..., :3] - y[..., :3]) * w) ** 2).mean() + ((x[..., 3] - y[..., 3]) ** 2).mean()))
            note = f", average error {err:.1f} of 255" + (" LOOK AT IT" if err > 6 else "")
            q.save(t)
        else:
            shutil.copyfile(f, t) if e == ".png" else im.save(t)
        oxipng.optimize(t, level=4, strip=oxipng.StripChunks.safe(), optimize_alpha=False)
        if not colours and t.stat().st_size > f.stat().st_size and e == ".png":
            shutil.copyfile(f, t)
        b, s = f.stat().st_size, t.stat().st_size
        return f"{kb(b)} to {kb(s)} ({s / b - 1:+.0%}){note}"
    b, s = f.stat().st_size, t.stat().st_size
    return f"{kb(b)} to {kb(s)} ({s / b - 1:+.0%})"


def compress(a):
    fs, base = files(a.input, EXT | {".glb"})
    if any(f.suffix.lower() == ".glb" for f in fs) and not shutil.which("gltfpack"):
        sys.exit("gltfpack is not installed")
    tot = [0, 0]
    failed = []

    def work(j):
        f, t = j
        m = squeeze(f, t, a.triangles if f.suffix.lower() == ".glb" else a.colours, 0 if f.suffix.lower() == ".glb" else a.webp)
        return m
    jobs = [(f, target(a.out, base, f, ".webp" if a.webp and f.suffix.lower() != ".glb" else None)) for f in fs]
    if len({t for _, t in jobs}) < len(jobs):
        sys.exit("two sources would give the same output name")
    with ThreadPoolExecutor(4) as x:
        for (f, t), m in zip(jobs, x.map(work, jobs)):
            if m.startswith("FAILED"):
                failed.append(f)
            else:
                tot[0] += f.stat().st_size
                tot[1] += t.stat().st_size
            if len(jobs) <= 40 or "LOOK" in m or "FAILED" in m:
                print(f"{f.name}: {m}")
    print(f"total: {kb(tot[0])} to {kb(tot[1])} ({tot[1] / max(tot[0], 1) - 1:+.0%}), {len(jobs)} files")
    return bool(failed)


def report(a):
    fs, base = files(a.input)
    seen, rows = {}, []
    for f in fs:
        im = load(f)
        px = np.asarray(im)
        keys = [hashlib.md5(str(p.shape).encode() + p.tobytes()).hexdigest() for p in (px, px[:, ::-1])]
        box = im.getchannel("A").getbbox()
        waste = 1 - (box[2] - box[0]) * (box[3] - box[1]) / (im.width * im.height) if box else 1
        rows.append((f, im.size, waste))
        if keys[0] in seen:
            print(f"SAME    {f.relative_to(base)} = {seen[keys[0]].relative_to(base)}")
        elif keys[1] in seen:
            print(f"MIRROR  {f.relative_to(base)} = {seen[keys[1]].relative_to(base)} flipped; use flip_h")
        seen.setdefault(keys[0], f)
        if max(im.size) > 2048:
            print(f"BIG     {f.relative_to(base)} is {im.width}x{im.height}; over 2048 is unsafe on older phones")
        if waste > 0.6 and max(im.size) > 64:
            print(f"EMPTY   {f.relative_to(base)}: {waste:.0%} of the canvas is empty")
    print(f"{len(rows)} images, {kb(sum(f.stat().st_size for f, _, _ in rows))} on disk, {kb(sum(w * h * 4 for _, (w, h), _ in rows))} of video memory uncompressed")


def game(a):
    fresh(a.out)
    with tempfile.TemporaryDirectory() as t:
        ns = lambda **k: argparse.Namespace(**{**vars(a), **k})
        if cutout(ns(out=f"{t}/1", ai=False, glow=False, soft=False)):
            sys.exit("some backgrounds could not be removed; run cutout --ai on those first")
        src = f"{t}/1"
        if a.max:
            resize(ns(input=src, out=f"{t}/2", scale=0))
            src = f"{t}/2"
        if a.anim:
            canvas(ns(input=src, out=f"{t}/3", pad=1, keep=False))
            sheet(ns(input=f"{t}/3", cols=0))
        else:
            atlas(ns(input=src))
        png = Path(a.out).with_suffix(".png")
        print("compress:", squeeze(png, Path(t) / "z.png", a.colours))
        shutil.copyfile(Path(t) / "z.png", png)


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
S = p.add_subparsers(dest="cmd", required=True)


def cmd(name, fn, *opts, out=True):
    s = S.add_parser(name)
    s.add_argument("input")
    if out:
        s.add_argument("-o", "--out", required=True)
    for flag, kw in opts:
        s.add_argument(flag, **kw)
    s.set_defaults(fn=fn)


TOL = ("--tol", dict(type=int, default=24, help="how far a colour may differ from the background"))
HOLES = ("--holes", dict(type=int, default=0, metavar="PIXELS", help="also clear enclosed background areas of at least this size"))
FPS = ("--fps", dict(type=float, default=12))
PIV = ("--pivot", dict(choices=["bottom", "center"], default="bottom"))
JS = ("--json", dict(action="store_true", help="JSON for other engines instead of Godot files"))
COL = ("--colours", dict(type=int, default=0, help="lossy: at most this many colours, 2 to 256"))
MAX = ("--max", dict(type=int, default=0, help="longest side in pixels"))
PIX = ("--pixel", dict(action="store_true"))
cmd("report", report, out=False)
cmd("cutout", cutout, TOL, HOLES, ("--ai", dict(action="store_true")), ("--soft", dict(action="store_true", help="hair, glass, smoke on a green or magenta background")),
    ("--glow", dict(action="store_true", help="fire, magic and light painted on black")), ("--model", dict(default="isnet-general-use", help="u2netp is small, isnet-anime suits drawn characters")))
cmd("split", split, TOL, ("--gap", dict(type=int, default=2, help="join parts closer than this")), ("--min", dict(type=int, default=24, help="ignore smaller specks")))
cmd("slice", slice_, ("--cell", dict(required=True)))
cmd("resize", resize, MAX, ("--scale", dict(type=float, default=0)), PIX)
cmd("canvas", canvas, PIV, ("--pad", dict(type=int, default=1)), ("--keep", dict(action="store_true", help="keep movement between frames")))
cmd("sheet", sheet, FPS, ("--anim", dict(default="default")), ("--cols", dict(type=int, default=0)), JS)
cmd("atlas", atlas, JS)
cmd("gif", gif, FPS, ("--zoom", dict(type=int, default=1)), ("--bg", dict(default="#3a3e46")))
cmd("compress", compress, COL, ("--webp", dict(type=int, default=0, metavar="QUALITY")), ("--triangles", dict(type=float, default=0, help="for .glb: share of triangles to keep, such as 0.5")))
cmd("game", game, TOL, HOLES, MAX, PIX, COL, PIV, FPS, JS, ("--anim", dict(default="", help="treat the files as frames of this animation")))
if __name__ == "__main__":
    a = p.parse_args()
    sys.exit(bool(a.fn(a)))
