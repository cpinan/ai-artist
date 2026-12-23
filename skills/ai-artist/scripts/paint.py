#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pillow", "numpy", "scipy"]
# ///
"""Paint game art on this Mac with FLUX.2 klein 4B (Apache-2.0). Free, offline, about 30 seconds per picture on an M1 Max.

  uv run paint.py make "wooden treasure chest" "health potion" --kind item --look "hand-painted fantasy, thick dark outline" -o out/
  uv run paint.py make "forest goblin with a club" --kind character --takes 4 -o out/        # 4 versions to choose from
  uv run paint.py make "iron sword" --kind item --ref out/wooden_treasure_chest.png -o out/   # same style as a picture
  uv run paint.py change out/forest_goblin.png "raising the club above its head" -o out/      # same character, new pose
  uv run paint.py make "mossy cobblestone" --kind texture --size 512 -o out/                  # tiles without seams
  uv run paint.py hd out/forest_goblin_2.png -o out/                                          # the version you chose, painted again in HD
  uv run paint.py make "blue frost ring" --kind effect -o out/                                # magic and fire with soft edges
  uv run paint.py setup                                                                       # install, 4.6 GB

A picture is never stretched: ask for more pixels than were painted and it stays smaller. Use hd for large art.
Kinds: item, character, icon, portrait, building, effect (transparent) and background, texture (full picture).
Raw pictures go to <out>/raw. Prompt, seed and model go to <out>/AI_SOURCES.md, which stores such as Steam ask about.
"""
import argparse, os, re, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image

HOME = Path.home() / ".local/share/ai-artist"
MODEL, REPO, REV = HOME / "models/flux2-klein-4b-q4", "mflux-community/flux2-klein-4b-mflux-q4", "794cd159538149ad9830848508c31f0ea7088e58"
FLAT = "plain flat solid {bg} background, no shadow on the ground, no text, no border"
KIND = {
    "item": "single game item sprite of {x}, {look}, three-quarter view, clear silhouette, centered, whole object visible with space around it, " + FLAT,
    "character": "full body game character sprite of {x}, {look}, side view facing right, standing, clear silhouette, centered, head to feet visible with space around, one character only, " + FLAT,
    "building": "single game building sprite of {x}, {look}, isometric three-quarter view, centered, whole building visible with space around it, " + FLAT,
    "icon": "game ability icon of {x}, {look}, bold simple shape, centered, high contrast, " + FLAT,
    "portrait": "game dialogue portrait of {x}, {look}, head and shoulders, looking at the viewer, " + FLAT,
    "effect": "game visual effect of {x}, {look}, glowing light, centered, whole effect visible with space around it, on a pure solid black background, no objects, no smoke-grey background, no text, no border",
    "background": "game background scene of {x}, {look}, wide establishing view, clear empty space in the middle for gameplay, no characters, no text, no interface",
    "texture": "seamless tileable game texture of {x}, {look}, flat top-down view, even lighting, fills the whole picture, no objects, no border, no text"}
FULL = {"background", "texture"}


def setup():
    HOME.mkdir(parents=True, exist_ok=True)
    py = HOME / "venv/bin/python"
    if not py.exists():
        subprocess.run(["uv", "venv", "-q", "--python", "3.13", str(HOME / "venv")], check=True)
        subprocess.run(["uv", "pip", "install", "-q", "--python", str(py), "mflux==0.25.0"], check=True)
    subprocess.run([str(py), "-c", f"from huggingface_hub import snapshot_download as s; s({REPO!r}, revision={REV!r}, local_dir={str(MODEL)!r})"], check=True, env={**os.environ, "HF_HUB_DISABLE_TELEMETRY": "1"})
    print(f"ready: {MODEL}")


def draw(prompt, dest, seed, w, h, refs):
    tool = HOME / "venv/bin" / ("mflux-generate-flux2-edit" if refs else "mflux-generate-flux2")
    cmd = [str(tool), "--model", str(MODEL), "--base-model", "flux2-klein-4b", "--prompt", prompt, "--steps", "4", "--seed", str(seed), "--width", str(w), "--height", str(h), "--output", str(dest)]
    r = subprocess.run(cmd + (["--image-paths", *map(str, refs)] if refs else []), capture_output=True, text=True, env={**os.environ, "HF_HUB_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1"})
    if r.returncode or not dest.exists():
        sys.exit("painting failed: " + " / ".join((r.stderr or r.stdout).strip().splitlines()[-3:]))


HD = ("The same picture: same subject, same pose, same design, same colours, same composition, same art style, redrawn at very high resolution with crisp fine detail in every material. "
      "Do not add or remove anything")


def on_flat(ref, tmp, bg, box=768):
    """References with transparency go on the same flat colour as the prompt asks for."""
    im = Image.open(ref).convert("RGBA")
    side = max(im.size)
    k = box * 5 / 6 / side
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS if k < 1 or side > 200 else Image.NEAREST)
    c = Image.new("RGBA", (box, box), bg)
    c.alpha_composite(im, ((box - im.width) // 2, (box - im.height) // 2))
    c.convert("RGB").save(tmp)
    return tmp


def no_shadow(cut, im):
    """The model sometimes paints a shadow on the flat background: a darker shade of that same colour. Clear it."""
    from assets import spill
    from scipy import ndimage
    p, out = np.asarray(im, np.float32), np.asarray(cut).copy()
    bg = np.median(np.concatenate([p[0], p[-1], p[:, 0], p[:, -1]]), axis=0)
    shade = (p @ bg) / (bg @ bg)
    if spill(p, bg) is None:
        return cut                                          # grey metal and a shadow on a dull background look the same
    hi = bg > (bg.max() + bg.min()) / 2
    strong = lambda c: (c[..., hi].min(-1) - c[..., ~hi].max(-1)) / np.maximum(c[..., hi].min(-1), 1)      # how pure the colour is
    dark = (strong(p) > 0.8 * strong(bg)) & (shade > 0.3) & (shade < 1.1) & (out[..., 3] > 0)
    lab, n = ndimage.label(dark)
    size = np.bincount(lab.ravel(), minlength=n + 1)
    big = np.flatnonzero(size > 400)
    mask = ndimage.binary_dilation(np.isin(lab, big[big > 0]), iterations=2)
    out[mask] = 0
    lab, n = ndimage.label(out[..., 3] > 0, structure=np.ones((3, 3)))              # crumbs that the shadow leaves behind
    size = np.bincount(lab.ravel(), minlength=n + 1)
    size[0] = 0
    out[(size[lab] < size.max() * 0.002) & (lab > 0)] = 0
    return Image.fromarray(out)


def join(a, ov):
    """Overlap the right edge with the left edge and cut along the path where they differ least, so no blur is needed."""
    h, w = a.shape[:2]
    left, right = a[:, :ov], a[:, w - ov:]
    cost = ((left - right) ** 2).sum(2)
    cost[:, :4] = cost[:, -4:] = 1e9
    best = None
    for s in np.argsort(cost[0] + cost[-1])[:6]:                    # start and end at one place, so the other direction still fits
        c = cost.copy()
        c[0] = c[-1] = 1e12
        c[0, s], c[-1, s] = cost[0, s], cost[-1, s]
        d = c.copy()
        for y in range(1, h):
            p = np.pad(d[y - 1], 1, constant_values=1e15)
            d[y] += np.minimum(np.minimum(p[:-2], p[1:-1]), p[2:])
        if best is None or d[-1, s] < best[0]:
            best = (d[-1, s], d, s)
    _, d, x = best
    path = [x]
    for y in range(h - 2, -1, -1):
        lo = max(0, x - 1)
        x = lo + int(d[y, lo:x + 2].argmin())
        path.append(x)
    cut = np.array(path[::-1])[:, None]
    m = np.clip((np.arange(ov)[None] - cut) / 3 + 0.5, 0, 1)[..., None]    # 3 pixels of softness
    out = a[:, :w - ov].copy()
    out[:, :ov] = right * (1 - m) + left * m
    return out


def seamless(im):
    a = np.asarray(im, np.float32)
    a = join(a, a.shape[1] // 5)
    a = join(a.transpose(1, 0, 2), a.shape[0] // 5).transpose(1, 0, 2)
    return Image.fromarray(a.round().astype(np.uint8))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=["make", "change", "hd", "setup"])
    p.add_argument("what", nargs="*")
    p.add_argument("-o", "--out", type=Path)
    p.add_argument("--kind", choices=KIND, default="item")
    p.add_argument("--look", default="hand-painted stylised game art, clean shapes, dark outline", help="style words from the art bible")
    p.add_argument("--ref", type=Path, action="append", default=[], help="picture whose style to follow; only art you may use as input")
    p.add_argument("--takes", type=int, default=1, help="versions of each")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--size", type=int, help="longest side of the finished picture; 256, and for hd all the painted pixels")
    p.add_argument("--paint", type=int, help="longest side while painting, 512 to 2048: 768, wide 1024, hd 1536, wide hd 1920")
    p.add_argument("--wide", action="store_true", help="16:9, for backgrounds")
    p.add_argument("--pixel", type=int, help="make pixel art this many pixels high")
    p.add_argument("--colours", type=int, default=16)
    p.add_argument("--bg", default="", help="flat colour behind the subject; default #ff00ff, use #00ff00 for pink or purple subjects")
    p.add_argument("--name")
    a = p.parse_args()
    if a.cmd == "setup":
        return setup()
    if not MODEL.exists():
        sys.exit("the image model is not installed: run paint.py setup (4.6 GB, Apache-2.0)")
    if not a.out or not a.what or a.cmd == "change" and len(a.what) < 2:
        sys.exit("give a description and -o; change needs a picture and what to change")
    refs, jobs = list(a.ref), a.what
    if a.cmd == "change":
        refs, jobs = [Path(a.what[0]), *refs], a.what[1:]
    if gone := [r for r in refs if not r.is_file()]:
        sys.exit(f"no such file: {gone[0]}")
    if a.cmd == "hd" and (gone := [j for j in jobs if not Path(j).is_file()]):
        sys.exit(f"no such file: {gone[0]}")
    if a.paint and not 512 <= a.paint <= 2048:
        sys.exit("--paint is 512 to 2048 pixels")
    if a.cmd != "hd":
        a.size = a.size or 256
    if a.name and len(jobs) > 1:
        sys.exit("--name works with one picture")
    raw = a.out / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    bg = a.bg or "#ff00ff"
    colour = {"#ff00ff": "bright magenta #ff00ff", "#00ff00": "bright green #00ff00"}.get(bg.lower(), bg)
    bad = []
    for x in jobs:
        for t in range(a.takes):
            full, light = a.kind in FULL and a.cmd == "make", a.kind == "effect" and a.cmd == "make"
            if a.cmd == "hd":                                   # paint again from the raw picture, not from the small finished one
                small = Path(x)
                src = small.parent / "raw" / small.name
                src = src if src.is_file() else small
                full = np.asarray(Image.open(small).convert("RGBA"))[..., 3].min() > 250
            base = a.name or (f"{small.stem}_hd" if a.cmd == "hd" else "") or (f"{Path(a.what[0]).stem}_" if a.cmd == "change" else "") + re.sub(r"[^a-z0-9]+", "_", x.lower()).strip("_")[:40]
            name = base + (f"_{t + 1}" if a.takes > 1 else "")
            dest, rawf = a.out / f"{name}.png", raw / f"{name}.png"
            if dest.exists():
                print(f"keep {dest}: it exists, use --name for another")
                continue
            if a.cmd == "hd" and not full and src != small:     # keep the background colour that the small painting has
                rim = np.median(np.asarray(Image.open(src).convert("RGB"))[0], axis=0)
                colour = "bright green #00ff00" if rim[1] > max(rim[0], rim[2]) else "bright magenta #ff00ff" if rim[1] < min(rim[0], rim[2]) else "#%02x%02x%02x" % tuple(int(v) for v in rim)
            if a.cmd == "hd":
                prompt = HD + (f". Style: {a.look}" if a.look != p.get_default("look") else "") + ("" if full else ". " + FLAT.format(bg=colour))
            elif a.cmd == "change":
                prompt = f"The same character or object as in the picture, same design, same colours, same art style, now {x}. Whole subject visible, " + FLAT.format(bg=colour)
            else:
                prompt = KIND[a.kind].format(x=x, look=a.look, bg=colour) + (". Use exactly the art style, outline and colours of the reference picture, but draw the new subject" if refs else "")
            w, h = (1024, 576) if a.wide else (768, 768)
            if a.cmd == "hd":
                w, h = Image.open(src).size if src != small or full else (768, 768)
            side = a.paint or (max(w, h) if a.cmd != "hd" else 1920 if w > h else 1536)
            w, h = (round(v * side / max(w, h) / 16) * 16 for v in (w, h))
            if rawf.exists():
                print(f"using the finished painting {rawf}")
            else:
                tmp = [on_flat(r, raw / f".ref{i}.png", bg, min(1024, max(768, side))) for i, r in enumerate(refs)]
                if a.cmd == "hd":
                    tmp = [raw / f".ref_hd.png"]
                    if src == small and not full:
                        on_flat(small, tmp[0], bg)
                    else:
                        Image.open(src).convert("RGB").save(tmp[0])
                    before = np.asarray(Image.open(tmp[0]).convert("L").resize((96, 96), Image.BOX), float)
                draw(prompt, rawf, a.seed + t, w, h, tmp)
                if a.cmd == "hd":
                    moved = np.abs(before - np.asarray(Image.open(rawf).convert("L").resize((96, 96), Image.BOX), float)).mean()
                    print(f"difference from the small picture: {moved:.1f} of 255" + ("; the design changed, try another --seed" if moved > 14 else ""))
                for f in tmp:
                    f.unlink()
            im = Image.open(rawf).convert("RGB")
            w, h = im.size
            if a.kind == "texture" and full:
                im = seamless(im)
            if full:
                if a.size and a.size > max(im.size):
                    print(f"note: painted at {max(im.size)} px, so it stays that size and is not stretched to {a.size}; use hd or --paint")
                im.thumbnail((a.size or side, a.size or side), Image.LANCZOS)
            else:
                from scipy import ndimage
                from assets import despill, glow, halo, key
                cut, msg = glow(im) if light else key(im.convert("RGBA"), 48, max(12, w * h // 60000))
                if cut and not light:
                    rim = np.asarray(im, np.float32)
                    rim = np.median(np.concatenate([rim[0], rim[-1], rim[:, 0], rim[:, -1]]), axis=0)
                    px = np.asarray(no_shadow(cut, im)).astype(np.float32)
                    lit = halo(np.dstack([np.asarray(im, np.float32), px[..., 3]]), rim)
                    if lit.any():
                        px[ndimage.binary_dilation(lit, iterations=2)] = 0
                        print(f"note: cleared a glow in the background colour from {name}; if a part of the subject is missing, paint it again with another --bg")
                    cut = Image.fromarray(despill(px, rim, max(2, side // 250)).clip(0, 255).round().astype(np.uint8))
                box = cut and cut.getchannel("A").point(lambda v: 255 * (v > 30)).getbbox()
                if not box:
                    bad.append(name)
                    print(f"FAIL {name}: {msg}; see {rawf}, then assets.py cutout --ai")
                    continue
                if box[0] <= 1 or box[1] <= 1 or box[2] >= w - 1 or box[3] >= h - 1:
                    print(f"warning: {name} touches the edge of the picture; try another --seed")
                im = cut.crop(box)
                if a.pixel:
                    from character import outline, shrink
                    f = shrink(im, (max(1, round(im.width * a.pixel / im.height)), a.pixel))
                    f[..., 3] = f[..., 3] > 0.5
                    f = np.pad(f, ((1, 1), (1, 1), (0, 0)))
                    m = f[..., 3] > 0
                    q = Image.fromarray((f[m][:, :3][None] * 255).astype(np.uint8)).quantize(a.colours, Image.MEDIANCUT, kmeans=3).convert("RGB")
                    f[m, :3] = np.asarray(q, np.float32)[0] / 255
                    f[~m] = 0
                    im = Image.fromarray((outline(f, (0.1, 0.09, 0.15), 1) * 255).round().astype(np.uint8))
                else:
                    want = a.size or max(im.size) + 4
                    k = min(1, (want - 4) / max(im.size))
                    if want - 4 > max(im.size):
                        print(f"note: painted {max(im.size)} px high or wide, so it is not stretched to {want}; use hd or --paint")
                    im = im.convert("RGBa").resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS).convert("RGBA")
                    c = Image.new("RGBA", (im.width + 4, im.height + 4))
                    c.paste(im, (2, 2))
                    im = c
            im.save(dest, optimize=True)
            log = a.out / "AI_SOURCES.md"
            if not log.exists():
                log.write_text("# AI-made pictures\n\n| File | Model | Seed | Input pictures | Prompt |\n|---|---|---|---|---|\n")
            with log.open("a") as f:
                f.write(f"| {dest.name} | FLUX.2 klein 4B, Apache-2.0 | {a.seed + t} | {(src.name if a.cmd == 'hd' else ', '.join(r.name for r in refs)) or '-'} | {prompt.replace('|', '/')} |\n")
            print(f"{dest}  {im.width}x{im.height}")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
