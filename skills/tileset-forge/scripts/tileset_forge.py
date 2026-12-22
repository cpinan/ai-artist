#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow", "numpy"]
# ///
"""Build tilesets: autotile sets, seamless textures, variants, Godot TileSet .tres."""
import argparse
import math
import os
import random
import sys

import numpy as np
from PIL import Image


def _allow_pipe_to_head():
    """Exit quietly when stdout is closed early (e.g. `| head`). No SIGPIPE on Windows."""
    try:
        import signal
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    except (ImportError, AttributeError, ValueError):
        pass


_allow_pipe_to_head()


# Bitmask: 1=N 2=E 4=S 8=W, 16=NE 32=SE 64=SW 128=NW (corners only count when
# both adjacent sides are set — this is what reduces 256 combinations to 47).
SIDES = {"N": 1, "E": 2, "S": 4, "W": 8}
CORNERS = {"NE": (16, 1, 2), "SE": (32, 4, 2), "SW": (64, 4, 8), "NW": (128, 1, 8)}


def blob47_masks():
    """The canonical 47 valid 8-bit blob masks."""
    out = []
    for m in range(256):
        valid = True
        for cbit, a, b in CORNERS.values():
            if (m & cbit) and not ((m & a) and (m & b)):
                valid = False
                break
        if valid:
            out.append(m)
    return sorted(out)


def make_tile(base, mask, size, edge_color, edge_px, corner_px):
    """Carve a tile's edges according to which neighbours are absent."""
    t = base.resize((size, size), Image.NEAREST).convert("RGBA")
    a = np.array(t)
    ec = np.array(edge_color, dtype=np.uint8)

    def band(sl_y, sl_x):
        a[sl_y, sl_x, :3] = ec
        a[sl_y, sl_x, 3] = 255

    # A missing neighbour on a side means that side is an exposed border.
    if not (mask & SIDES["N"]):
        band(slice(0, edge_px), slice(None))
    if not (mask & SIDES["S"]):
        band(slice(size - edge_px, size), slice(None))
    if not (mask & SIDES["W"]):
        band(slice(None), slice(0, edge_px))
    if not (mask & SIDES["E"]):
        band(slice(None), slice(size - edge_px, size))

    # Inner corner nub: both sides present but the diagonal is not.
    cp = corner_px
    for name, (cbit, sa, sb) in CORNERS.items():
        if (mask & sa) and (mask & sb) and not (mask & cbit):
            ys = slice(0, cp) if "N" in name else slice(size - cp, size)
            xs = slice(size - cp, size) if "E" in name else slice(0, cp)
            band(ys, xs)
    return Image.fromarray(a, "RGBA")


def seamless(img, blend):
    """Offset-wrap by half, then cross-fade the resulting seam."""
    w, h = img.size
    a = np.array(img.convert("RGBA")).astype(np.float32)
    a = np.roll(a, (h // 2, w // 2), axis=(0, 1))
    b = max(1, blend)

    # Horizontal seam at row h//2, vertical seam at col w//2.
    for i in range(b):
        t = (i + 1) / (b + 1)
        r = h // 2 - b + i
        a[r] = a[r] * (1 - t * 0.5) + a[(r + b * 2) % h] * (t * 0.5)
        c = w // 2 - b + i
        a[:, c] = a[:, c] * (1 - t * 0.5) + a[:, (c + b * 2) % w] * (t * 0.5)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def seam_score(img):
    """Edge discontinuity relative to the texture's own adjacent-pixel baseline.

    Raw edge delta is meaningless on its own: a perfectly seamless noise texture
    still shows a large edge delta, because neighbouring pixels genuinely differ.
    So we normalise by the interior adjacent-pixel delta. ~1.0 means the seam is
    indistinguishable from any other pixel boundary.
    """
    a = np.array(img.convert("RGB")).astype(np.float32)
    edge = (np.abs(a[:, 0] - a[:, -1]).mean() + np.abs(a[0, :] - a[-1, :]).mean()) / 2
    interior = (np.abs(a[:, 1:] - a[:, :-1]).mean()
                + np.abs(a[1:, :] - a[:-1, :]).mean()) / 2
    ratio = edge / max(interior, 1e-6)
    return round(float(edge), 2), round(float(ratio), 2)


def make_variants(base, n, seed, strength=8):
    rng = np.random.default_rng(seed)
    out = [base]
    a0 = np.array(base.convert("RGBA")).astype(np.int16)
    for _ in range(n - 1):
        noise = rng.integers(-strength, strength + 1, a0[:, :, :3].shape)
        a = a0.copy()
        a[:, :, :3] = np.clip(a[:, :, :3] + noise, 0, 255)
        out.append(Image.fromarray(a.astype(np.uint8), "RGBA"))
    return out


# Godot's name for each neighbour, and the mask bit that says "the same terrain is there".
PEERING = {"right_side": 2, "bottom_right_corner": 32, "bottom_side": 4, "bottom_left_corner": 64,
           "left_side": 8, "top_left_corner": 128, "top_side": 1, "top_right_corner": 16}


def emit_godot_tileset(out_base, png_name, tile_size, cols, rows, tiles,
                       terrain_name, solid_flags, masks=None, sides_only=False,
                       chances=None):
    """masks: one neighbour mask per tile. Without it the tiles get no terrain:
    a terrain without peering bits makes Godot choose tiles at random."""
    lines = [
        '[gd_resource type="TileSet" load_steps=3 format=3]',
        "",
        f'[ext_resource type="Texture2D" path="res://{png_name}" id="1_tex"]',
        "",
        '[sub_resource type="TileSetAtlasSource" id="atlas_0"]',
        'texture = ExtResource("1_tex")',
        f"texture_region_size = Vector2i({tile_size}, {tile_size})",
    ]
    for i in range(len(tiles)):
        c, r = i % cols, i // cols
        lines.append(f"{c}:{r}/0 = 0")
        if chances and chances[i] != 1:
            lines.append(f"{c}:{r}/0/probability = {chances[i]}")
        if masks:
            lines.append(f"{c}:{r}/0/terrain_set = 0")
            lines.append(f"{c}:{r}/0/terrain = 0")
            for name, bit in PEERING.items():
                if masks[i] & bit and not (sides_only and "corner" in name):
                    lines.append(f"{c}:{r}/0/terrains_peering_bit/{name} = 0")
        if solid_flags[i]:
            half = tile_size / 2.0
            poly = (f"PackedVector2Array({-half}, {-half}, {half}, {-half}, "
                    f"{half}, {half}, {-half}, {half})")
            lines.append(f"{c}:{r}/0/physics_layer_0/polygon_0/points = {poly}")
    lines += [
        "",
        "[resource]",
        f"tile_size = Vector2i({tile_size}, {tile_size})",
        "physics_layer_0/collision_layer = 1",
    ]
    if masks:
        lines += [
            f"terrain_set_0/mode = {2 if sides_only else 0}",   # 0 corners and sides, 2 sides
            f'terrain_set_0/terrain_0/name = "{terrain_name}"',
            "terrain_set_0/terrain_0/color = Color(0.5, 0.8, 0.4, 1)",
        ]
    lines += [
        'sources/0 = SubResource("atlas_0")',
        "",
    ]
    p = out_base + ".tres"
    with open(p, "w") as f:
        f.write("\n".join(lines))
    return p


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base", help="single base tile image")
    ap.add_argument("--dir", help="directory of hand-drawn tiles")
    ap.add_argument("-o", "--out", help="output base path (not needed for --check-seams)")
    ap.add_argument("--tile-size", type=int, default=32)
    ap.add_argument("--autotile", choices=["blob47", "bitmask16"])
    ap.add_argument("--variants", type=int, default=1)
    ap.add_argument("--seamless", action="store_true")
    ap.add_argument("--blend", type=int, default=8)
    ap.add_argument("--check-seams", action="store_true")
    ap.add_argument("--edge-color", default="#2c1e31")
    ap.add_argument("--edge-px", type=int, default=2)
    ap.add_argument("--corner-px", type=int, default=2)
    ap.add_argument("--godot", action="store_true")
    ap.add_argument("--terrain-name", default="terrain")
    ap.add_argument("--solid", default="", help="comma glob list marking solid tiles")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    if not args.check_seams and not args.out:
        sys.exit("-o/--out is required")

    ec = tuple(int(args.edge_color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    ts = args.tile_size

    if args.check_seams:
        if not args.base:
            sys.exit("--check-seams needs --base")
        img = Image.open(args.base)
        raw, ratio = seam_score(img)
        verdict = ("seamless" if ratio < 1.3 else
                   "subtle seam" if ratio < 2.0 else "will show as a grid")
        print(f"edge delta = {raw}   relative to interior = {ratio}x   ->  {verdict}")
        return

    names, tiles, tile_masks, chances = [], [], None, None

    if args.base:
        base = Image.open(args.base).convert("RGBA")
        if args.seamless:
            base = seamless(base, args.blend)
            out = args.out + ".png"
            os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
            base.save(out)
            _raw, _ratio = seam_score(base)
            print(f"wrote {out}   seam = {_ratio}x interior baseline")
            if not args.autotile:
                return
        if args.autotile:
            masks = blob47_masks() if args.autotile == "blob47" else list(range(16))
            for m in masks:
                tiles.append(make_tile(base, m, ts, ec, args.edge_px, args.corner_px))
                names.append(f"tile_{m:03d}")
            tile_masks, chances = list(masks), [1] * len(masks)
            for i, v in enumerate(make_variants(tiles[-1], args.variants, args.seed)[1:], 1):
                tiles.append(v)                       # more versions of the full tile
                names.append(f"tile_{masks[-1]:03d}_var{i}")
                tile_masks.append(masks[-1])
                chances.append(0.3)
        else:
            for i, v in enumerate(make_variants(
                    base.resize((ts, ts), Image.NEAREST), args.variants, args.seed)):
                tiles.append(v)
                names.append(f"tile_var{i}")
    elif args.dir:
        for f in sorted(x for x in os.listdir(args.dir) if x.endswith(".png")):
            tiles.append(Image.open(os.path.join(args.dir, f))
                         .convert("RGBA").resize((ts, ts), Image.NEAREST))
            names.append(os.path.splitext(f)[0])
    else:
        sys.exit("need --base or --dir")

    cols = math.ceil(math.sqrt(len(tiles)))
    rows = math.ceil(len(tiles) / cols)
    sheet = Image.new("RGBA", (cols * ts, rows * ts), (0, 0, 0, 0))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * ts, (i // cols) * ts))

    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    png = args.out + ("_tiles.png" if args.seamless else ".png")
    sheet.save(png)
    print(f"tileset: {png}  ({sheet.width}x{sheet.height}, {len(tiles)} tiles, "
          f"{cols}x{rows} grid of {ts}px)")

    if args.godot:
        pats = [p.strip() for p in args.solid.split(",") if p.strip()]
        import fnmatch
        flags = [any(fnmatch.fnmatch(n, p) for p in pats) if pats else True
                 for n in names]
        p = emit_godot_tileset(args.out, os.path.basename(png), ts, cols, rows,
                               tiles, args.terrain_name, flags, tile_masks,
                               args.autotile == "bitmask16", chances)
        print(f"godot  : {p}  ({sum(flags)} solid tiles)")
        print("reminder: use TileMapLayer (TileMap is deprecated in Godot 4.3+)")
        if tile_masks:
            print("terrain: ready to paint; from code: set_cells_terrain_connect(cells, 0, 0)")


if __name__ == "__main__":
    main()
