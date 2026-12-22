#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow"]
# ///
"""Pack sprites into an atlas (or slice one apart) and emit engine metadata.

Layouts: grid (uniform cells, ideal for animation) | packed (MaxRects, tight).
Formats: godot-spriteframes | godot-atlas | json | json-hash
"""
import argparse
import json
import math
import os
import sys

from PIL import Image


def _allow_pipe_to_head():
    """Exit quietly when stdout is closed early (e.g. `| head`). No SIGPIPE on Windows."""
    try:
        import signal
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    except (ImportError, AttributeError, ValueError):
        pass


_allow_pipe_to_head()



# ------------------------------------------------------------ MaxRects

class MaxRects:
    """Minimal MaxRects bin packer, best-short-side-fit heuristic."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.free = [(0, 0, w, h)]
        self.used = []

    def _score(self, fr, w, h):
        fx, fy, fw, fh = fr
        if w > fw or h > fh:
            return None
        leftover_h = abs(fw - w)
        leftover_v = abs(fh - h)
        return (min(leftover_h, leftover_v), max(leftover_h, leftover_v))

    def insert(self, w, h):
        best, best_score = None, None
        for fr in self.free:
            s = self._score(fr, w, h)
            if s and (best_score is None or s < best_score):
                best, best_score = fr, s
        if best is None:
            return None
        rect = (best[0], best[1], w, h)
        self._split(rect)
        self.used.append(rect)
        return rect

    def _split(self, rect):
        rx, ry, rw, rh = rect
        new_free = []
        for fr in self.free:
            fx, fy, fw, fh = fr
            if rx >= fx + fw or rx + rw <= fx or ry >= fy + fh or ry + rh <= fy:
                new_free.append(fr)
                continue
            if rx > fx:
                new_free.append((fx, fy, rx - fx, fh))
            if rx + rw < fx + fw:
                new_free.append((rx + rw, fy, fx + fw - (rx + rw), fh))
            if ry > fy:
                new_free.append((fx, fy, fw, ry - fy))
            if ry + rh < fy + fh:
                new_free.append((fx, ry + rh, fw, fy + fh - (ry + rh)))
        # Drop rectangles fully contained in another.
        pruned = []
        for i, a in enumerate(new_free):
            if not any(i != j and _contains(b, a) for j, b in enumerate(new_free)):
                pruned.append(a)
        self.free = pruned


def _contains(outer, inner):
    ox, oy, ow, oh = outer
    ix, iy, iw, ih = inner
    return ox <= ix and oy <= iy and ox + ow >= ix + iw and oy + oh >= iy + ih


# ------------------------------------------------------------ helpers

def next_pow2(n):
    return 1 << (n - 1).bit_length()


def load_sprites(indir):
    files = sorted(f for f in os.listdir(indir) if f.lower().endswith(".png"))
    out = []
    for f in files:
        p = os.path.join(indir, f)
        img = Image.open(p).convert("RGBA")
        name = os.path.splitext(f)[0]
        pivot = None
        side = os.path.join(indir, name + ".pivot.json")
        if os.path.exists(side):
            with open(side) as fh:
                pivot = json.load(fh).get("pivot")
        out.append({"name": name, "img": img, "pivot": pivot})
    return out


def extrude_paste(sheet, img, x, y, ex):
    """Paste img at (x,y) and bleed its edge pixels ex px outward."""
    sheet.paste(img, (x, y), img)
    if ex <= 0:
        return
    w, h = img.size
    left = img.crop((0, 0, 1, h))
    right = img.crop((w - 1, 0, w, h))
    for i in range(1, ex + 1):
        sheet.paste(left, (x - i, y), left)
        sheet.paste(right, (x + w - 1 + i, y), right)
    top = sheet.crop((x - ex, y, x + w + ex, y + 1))
    bot = sheet.crop((x - ex, y + h - 1, x + w + ex, y + h))
    for i in range(1, ex + 1):
        sheet.paste(top, (x - ex, y - i), top)
        sheet.paste(bot, (x - ex, y + h - 1 + i), bot)


# ------------------------------------------------------------ layouts

def pack_grid(sprites, padding, extrude, cols=0):
    sizes = {s["img"].size for s in sprites}
    if len(sizes) > 1:
        print("WARNING: frame sizes differ -> animation will jitter.\n"
              "         Run: pixel_post.py <dir> -o <dir> --ops trim,pad --uniform",
              file=sys.stderr)
    cw = max(s["img"].width for s in sprites)
    chh = max(s["img"].height for s in sprites)
    n = len(sprites)
    cols = cols or math.ceil(math.sqrt(n))
    rows = math.ceil(n / cols)
    step_x, step_y = cw + padding * 2, chh + padding * 2
    W, H = cols * step_x, rows * step_y
    sheet = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    frames = []
    for i, s in enumerate(sprites):
        r, c = divmod(i, cols)
        x = c * step_x + padding + (cw - s["img"].width) // 2
        y = r * step_y + padding + (chh - s["img"].height)
        extrude_paste(sheet, s["img"], x, y, extrude)
        frames.append({"name": s["name"], "x": x, "y": y,
                       "w": s["img"].width, "h": s["img"].height,
                       "pivot": s["pivot"], "index": i})
    meta = {"layout": "grid", "cols": cols, "rows": rows,
            "cell_w": cw, "cell_h": chh, "padding": padding, "extrude": extrude}
    return sheet, frames, meta


def pack_maxrects(sprites, padding, extrude):
    items = sorted(sprites, key=lambda s: -(s["img"].width * s["img"].height))
    total = sum((s["img"].width + padding * 2) * (s["img"].height + padding * 2)
                for s in items)
    # Start at the tightest plausible square, then grow the SMALLER dimension
    # first. Doubling both at once wastes half the page on rectangular sets.
    base = next_pow2(max(int(math.sqrt(total)),
                         max(max(s["img"].size) for s in items) + padding * 2))
    pw = ph = base
    placed = None
    while pw <= 8192 and ph <= 8192:
        mr = MaxRects(pw, ph)
        trial, ok = [], True
        for s in items:
            w = s["img"].width + padding * 2
            h = s["img"].height + padding * 2
            r = mr.insert(w, h)
            if r is None:
                ok = False
                break
            trial.append((s, r))
        if ok:
            placed = trial
            break
        if pw <= ph:
            pw *= 2
        else:
            ph *= 2
    if placed is None:
        sys.exit("cannot pack: exceeds 8192px")
    side = max(pw, ph)

    sheet = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    frames = []
    for i, (s, r) in enumerate(placed):
        x, y = r[0] + padding, r[1] + padding
        extrude_paste(sheet, s["img"], x, y, extrude)
        frames.append({"name": s["name"], "x": x, "y": y,
                       "w": s["img"].width, "h": s["img"].height,
                       "pivot": s["pivot"], "index": i})
    # Trim unused bottom/right whitespace to the next power of two.
    bbox = sheet.getbbox()
    if bbox:
        nw, nh = next_pow2(bbox[2]), next_pow2(bbox[3])
        if nw < sheet.width or nh < sheet.height:
            sheet = sheet.crop((0, 0, nw, nh))
    used = sum(f["w"] * f["h"] for f in frames)
    meta = {"layout": "packed", "padding": padding, "extrude": extrude,
            "efficiency": round(100.0 * used / (sheet.width * sheet.height), 1)}
    return sheet, frames, meta


# ------------------------------------------------------------ emitters

def emit_json(frames, meta, sheet, out_base, png_name, hash_style=False):
    if hash_style:
        doc = {"frames": {
            f["name"] + ".png": {
                "frame": {"x": f["x"], "y": f["y"], "w": f["w"], "h": f["h"]},
                "rotated": False, "trimmed": False,
                "spriteSourceSize": {"x": 0, "y": 0, "w": f["w"], "h": f["h"]},
                "sourceSize": {"w": f["w"], "h": f["h"]},
            } for f in frames},
            "meta": {"image": png_name, "format": "RGBA8888",
                     "size": {"w": sheet.width, "h": sheet.height}, "scale": "1"}}
    else:
        doc = {"frames": {f["name"]: {k: f[k] for k in
                                      ("x", "y", "w", "h", "pivot", "index")}
                          for f in frames},
               "meta": dict(meta, image=png_name,
                            size={"w": sheet.width, "h": sheet.height})}
    p = out_base + ".json"
    with open(p, "w") as fh:
        json.dump(doc, fh, indent=2)
    return p


def emit_godot_spriteframes_multi(anims, out_base, png_name, fps, loop):
    """One SpriteFrames resource holding several named animations.

    anims: list of (name, [frame dicts]) in the order they should appear.
    """
    all_frames = [f for _, fl in anims for f in fl]
    n = len(all_frames)
    subs, idx = [], {}
    for i, f in enumerate(all_frames):
        idx[id(f)] = i
        subs.append(f'[sub_resource type="AtlasTexture" id="Atlas_{i}"]\n'
                    f'atlas = ExtResource("1_tex")\n'
                    f'region = Rect2({f["x"]}, {f["y"]}, {f["w"]}, {f["h"]})\n')

    blocks = []
    for name, fl in anims:
        fr = ",\n".join(
            '{\n"duration": 1.0,\n"texture": SubResource("Atlas_%d")\n}' % idx[id(f)]
            for f in fl)
        blocks.append('{\n"frames": [\n%s\n],\n"loop": %s,\n"name": &"%s",\n'
                      '"speed": %s\n}' % (fr, str(loop).lower(), name, float(fps)))

    doc = (f'[gd_resource type="SpriteFrames" load_steps={n + 2} format=3]\n\n'
           f'[ext_resource type="Texture2D" path="res://{png_name}" id="1_tex"]\n\n'
           + "\n".join(subs)
           + "\n[resource]\nanimations = ["
           + ", ".join(blocks) + "]\n")
    p = out_base + ".tres"
    with open(p, "w", encoding="utf-8") as f:
        f.write(doc)
    return p


def emit_godot_spriteframes(frames, out_base, png_name, anim, fps, loop):
    n = len(frames)
    ids = "\n".join(
        f'[sub_resource type="AtlasTexture" id="Atlas_{i}"]\n'
        f'atlas = ExtResource("1_tex")\n'
        f'region = Rect2({f["x"]}, {f["y"]}, {f["w"]}, {f["h"]})\n'
        for i, f in enumerate(frames))
    fr = ",\n".join(
        f'{{\n"duration": 1.0,\n"texture": SubResource("Atlas_{i}")\n}}'
        for i in range(n))
    doc = f'''[gd_resource type="SpriteFrames" load_steps={n + 2} format=3]

[ext_resource type="Texture2D" path="res://{png_name}" id="1_tex"]

{ids}
[resource]
animations = [{{
"frames": [
{fr}
],
"loop": {str(loop).lower()},
"name": &"{anim}",
"speed": {float(fps)}
}}]
'''
    p = out_base + ".tres"
    with open(p, "w") as fh:
        fh.write(doc)
    return p


def emit_godot_atlas(frames, out_dir, png_name):
    os.makedirs(out_dir, exist_ok=True)
    written = []
    for f in frames:
        doc = f'''[gd_resource type="AtlasTexture" load_steps=2 format=3]

[ext_resource type="Texture2D" path="res://{png_name}" id="1_tex"]

[resource]
atlas = ExtResource("1_tex")
region = Rect2({f["x"]}, {f["y"]}, {f["w"]}, {f["h"]})
filter_clip = true
'''
        p = os.path.join(out_dir, f["name"] + ".tres")
        with open(p, "w") as fh:
            fh.write(doc)
        written.append(p)
    return written


# ------------------------------------------------------------ slice

def do_slice(path, out_dir, spec):
    fw, fh = (int(v) for v in spec.lower().split("x"))
    img = Image.open(path).convert("RGBA")
    os.makedirs(out_dir, exist_ok=True)
    n = 0
    for r in range(img.height // fh):
        for c in range(img.width // fw):
            cell = img.crop((c * fw, r * fh, c * fw + fw, r * fh + fh))
            if cell.getbbox() is None:
                continue
            cell.save(os.path.join(out_dir, f"frame_{n:03d}.png"))
            n += 1
    print(f"sliced {n} non-empty frames -> {out_dir}")


# ------------------------------------------------------------ main

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", help="directory of PNGs, or a sheet when --slice")
    ap.add_argument("-o", "--out", required=True, help="output base path (no ext)")
    ap.add_argument("--layout", choices=["grid", "packed"], default="grid")
    ap.add_argument("--format", dest="fmt",
                    choices=["godot-spriteframes", "godot-atlas", "json", "json-hash"],
                    default="json")
    ap.add_argument("--padding", type=int, default=0)
    ap.add_argument("--extrude", type=int, default=0)
    ap.add_argument("--cols", type=int, default=0)
    ap.add_argument("--fps", type=float, default=12.0)
    ap.add_argument("--anim-name", default="default")
    ap.add_argument("--no-loop", action="store_true")
    ap.add_argument("--slice", help="slice a sheet instead, e.g. 32x32")
    ap.add_argument("--multi",
                    help="several animations into ONE sheet + one SpriteFrames, "
                         "e.g. 'idle=dir1,walk=dir2,run=dir3'")
    args = ap.parse_args()

    if args.slice:
        do_slice(args.input, args.out, args.slice)
        return

    if args.multi and args.layout != "grid":
        sys.exit("--multi requires --layout grid (packed reorders frames)")
    if args.multi and args.fmt != "godot-spriteframes":
        sys.exit("--multi currently only supports --format godot-spriteframes")

    if args.extrude > 0 and args.padding <= 0:
        sys.exit("--extrude requires --padding (nowhere to bleed into). "
                 "Try --padding 2 --extrude 1")

    # --multi: gather every animation's frames, remembering the grouping.
    groups = None
    if args.multi:
        groups, sprites = [], []
        for pair in args.multi.split(","):
            if "=" not in pair:
                sys.exit(f"--multi needs name=dir pairs, got {pair!r}")
            nm, d = (x.strip() for x in pair.split("=", 1))
            got = load_sprites(d)
            if not got:
                sys.exit(f"no PNGs in {d} (animation {nm!r})")
            for sp in got:
                sp["anim"] = nm
            groups.append((nm, len(got)))
            sprites += got
        print("animations: " + ", ".join(f"{n}({c})" for n, c in groups))
    else:
        sprites = load_sprites(args.input)
    if not sprites:
        sys.exit(f"no PNGs found in {args.input}")

    if args.layout == "grid":
        sheet, frames, meta = pack_grid(sprites, args.padding, args.extrude, args.cols)
    else:
        sheet, frames, meta = pack_maxrects(sprites, args.padding, args.extrude)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    png_path = args.out + ".png"
    sheet.save(png_path)
    png_name = os.path.basename(png_path)

    if max(sheet.size) > 4096:
        print(f"WARNING: atlas is {sheet.width}x{sheet.height} — exceeds the 4096px "
              "limit on older mobile GPUs. Split into pages.", file=sys.stderr)
    elif max(sheet.size) > 2048:
        print(f"NOTE: atlas is {sheet.width}x{sheet.height} — above the 2048px "
              "comfortable mobile budget.", file=sys.stderr)

    if args.fmt == "godot-spriteframes" and groups:
        # Grid packing preserves input order, so split frames back per animation.
        anims, at = [], 0
        for nm, count in groups:
            anims.append((nm, frames[at:at + count]))
            at += count
        meta_path = emit_godot_spriteframes_multi(anims, args.out, png_name,
                                                  args.fps, not args.no_loop)
    elif args.fmt == "godot-spriteframes":
        meta_path = emit_godot_spriteframes(frames, args.out, png_name,
                                            args.anim_name, args.fps,
                                            not args.no_loop)
    elif args.fmt == "godot-atlas":
        w = emit_godot_atlas(frames, args.out + "_textures", png_name)
        meta_path = f"{len(w)} .tres files in {args.out}_textures/"
    else:
        meta_path = emit_json(frames, meta, sheet, args.out, png_name,
                              hash_style=(args.fmt == "json-hash"))

    print(f"atlas : {png_path}  ({sheet.width}x{sheet.height}, "
          f"{len(frames)} frames)")
    print(f"meta  : {meta_path}")
    if "efficiency" in meta:
        print(f"packing efficiency: {meta['efficiency']}%")
    if meta["layout"] == "grid":
        print(f"grid  : {meta['cols']}x{meta['rows']} cells of "
              f"{meta['cell_w']}x{meta['cell_h']}")


if __name__ == "__main__":
    main()
