#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow", "numpy"]
# ///
"""Isometric tile utilities: diamond masks, ground tiles, blocks, guides, grid math."""
import argparse
import os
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



def parse_tile(spec):
    w, h = (int(v) for v in spec.lower().split("x"))
    if w != h * 2:
        print(f"NOTE: {w}x{h} is not 2:1. Pixel-art isometric expects width = 2*height "
              "(e.g. 64x32). Non-2:1 works but stair-steps will not be clean.",
              file=sys.stderr)
    return w, h


def diamond_mask(tw, th):
    """Exact 2:1 diamond. Pixel-perfect so adjacent tiles tessellate with no seam."""
    m = np.zeros((th, tw), dtype=bool)
    for y in range(th):
        # Rows mirror about the vertical centre; width grows 2px per row.
        d = y if y < th / 2 else th - 1 - y
        half = (d + 1) * (tw // th)
        cx = tw // 2
        x0, x1 = max(cx - half, 0), min(cx + half, tw)
        m[y, x0:x1] = True
    return m


def emit_mask(tw, th, out):
    m = diamond_mask(tw, th)
    a = np.zeros((th, tw, 4), dtype=np.uint8)
    a[m] = (255, 255, 255, 255)
    # Outline the boundary in magenta as an authoring guide.
    pad = np.pad(m, 1)
    edge = m & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    a[edge] = (255, 0, 255, 255)
    Image.fromarray(a, "RGBA").save(out)
    print(f"wrote {out}  ({tw}x{th} diamond, {int(m.sum())} interior px)")


def emit_guide(tw, th, cols, rows, out):
    """A grid of outlined diamonds with tile coordinates marked, for authoring."""
    W = (cols + rows) * (tw // 2)
    H = (cols + rows) * (th // 2)
    a = np.zeros((H, W, 4), dtype=np.uint8)
    m = diamond_mask(tw, th)
    pad = np.pad(m, 1)
    edge = m & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    ox = rows * (tw // 2)
    for ty in range(rows):
        for tx in range(cols):
            sx = ox + (tx - ty) * (tw // 2) - tw // 2
            sy = (tx + ty) * (th // 2)
            shade = 90 if (tx + ty) % 2 == 0 else 60
            for yy in range(th):
                for xx in range(tw):
                    py, px = sy + yy, sx + xx
                    if 0 <= py < H and 0 <= px < W:
                        if edge[yy, xx]:
                            a[py, px] = (255, 0, 255, 255)
                        elif m[yy, xx]:
                            a[py, px] = (shade, shade, shade + 30, 255)
    Image.fromarray(a, "RGBA").save(out)
    print(f"wrote {out}  ({W}x{H}, {cols}x{rows} tiles) — author art on top of this")


def ground_tile(tw, th, texture, color, out):
    m = diamond_mask(tw, th)
    a = np.zeros((th, tw, 4), dtype=np.uint8)
    if texture:
        t = np.array(Image.open(texture).convert("RGBA").resize((tw, th), Image.NEAREST))
        a[m] = t[m]
    else:
        a[m, :3] = color
    a[m, 3] = 255
    Image.fromarray(a, "RGBA").save(out)
    print(f"wrote {out}  (iso ground tile {tw}x{th})")


def block(tw, th, height, color, out):
    """Top diamond + left/right parallelogram faces, shaded so it reads as a volume."""
    H = th + height
    a = np.zeros((H, tw, 4), dtype=np.uint8)
    m = diamond_mask(tw, th)
    top = np.array(color, dtype=np.float32)
    left = np.clip(top * 0.72, 0, 255)
    right = np.clip(top * 0.52, 0, 255)

    # Side faces: below each diamond column, down to the column's silhouette.
    for x in range(tw):
        col = np.where(m[:, x])[0]
        if len(col) == 0:
            continue
        bottom = col.max()
        face = left if x < tw // 2 else right
        for y in range(bottom + 1, min(bottom + 1 + height, H)):
            a[y, x, :3] = face.astype(np.uint8)
            a[y, x, 3] = 255

    a[:th][m] = np.concatenate([top.astype(np.uint8), [255]])
    Image.fromarray(a, "RGBA").save(out)
    print(f"wrote {out}  (iso block {tw}x{H}, top+{height}px sides)")


def check_tile(path, tw, th):
    img = Image.open(path).convert("RGBA")
    if img.size != (tw, th):
        print(f"size mismatch: tile is {img.size[0]}x{img.size[1]}, expected {tw}x{th}")
    a = np.array(img)
    solid = a[:, :, 3] > 0
    m = diamond_mask(tw, th)
    h = min(a.shape[0], th)
    outside = int((solid[:h] & ~m[:h]).sum())
    missing = int((~solid[:h] & m[:h]).sum())
    print(f"pixels outside the diamond : {outside}  "
          f"{'(these will overlap neighbours)' if outside else 'OK'}")
    print(f"missing inside the diamond : {missing}  "
          f"{'(these will show as gaps/seams)' if missing else 'OK'}")
    return img.size == (tw, th) and not outside and not missing


GDSCRIPT = '''extends Node
## Isometric grid math for {tw}x{th} diamond tiles.
## Autoload as "IsoGrid".

const TILE_W: int = {tw}
const TILE_H: int = {th}
const HALF_W: float = {hw}
const HALF_H: float = {hh}

## Tile coords -> screen position (top corner of the tile's bounding box).
func tile_to_screen(tx: int, ty: int, elevation: int = 0) -> Vector2:
	return Vector2(
		(tx - ty) * HALF_W,
		(tx + ty) * HALF_H - elevation * HALF_H
	)

## Screen position -> fractional tile coords. Floor the result for the tile index.
func screen_to_tile(pos: Vector2) -> Vector2:
	var fx := pos.x / HALF_W
	var fy := pos.y / HALF_H
	return Vector2((fx + fy) * 0.5, (fy - fx) * 0.5)

func screen_to_tile_index(pos: Vector2) -> Vector2i:
	var t := screen_to_tile(pos)
	return Vector2i(floori(t.x), floori(t.y))

## Draw order. Sort ascending; lower draws first (further away).
func depth(tx: int, ty: int, elevation: int = 0) -> int:
	return (tx + ty) * 16 + elevation

## For multi-tile footprints, sort by the FAR corner or the object sinks
## behind things it should occlude.
func depth_footprint(tx: int, ty: int, w: int, h: int, elevation: int = 0) -> int:
	return depth(tx + w - 1, ty + h - 1, elevation)

const NEIGHBORS := [
	Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 1), Vector2i(-1, 1),
	Vector2i(-1, 0), Vector2i(-1, -1), Vector2i(0, -1), Vector2i(1, -1)
]

func neighbors(t: Vector2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for d in NEIGHBORS:
		out.append(t + d)
	return out

## 0..7 facing index (E, SE, S, SW, W, NW, N, NE) for 8-direction sprite sets.
func facing_index(from_tile: Vector2i, to_tile: Vector2i) -> int:
	var d := to_tile - from_tile
	if d == Vector2i.ZERO:
		return 0
	var ang := atan2(float(d.y), float(d.x))
	return int(round(ang / (PI / 4.0))) % 8
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tile", default="64x32", help="TILEWxTILEH, e.g. 64x32")
    ap.add_argument("-o", "--out")
    ap.add_argument("--emit-mask", action="store_true")
    ap.add_argument("--emit-guide", action="store_true")
    ap.add_argument("--emit-gdscript", action="store_true")
    ap.add_argument("--ground", action="store_true")
    ap.add_argument("--block", action="store_true")
    ap.add_argument("--check")
    ap.add_argument("--texture")
    ap.add_argument("--color", default="#6a9c3d")
    ap.add_argument("--height", type=int, default=24)
    ap.add_argument("--cols", type=int, default=5)
    ap.add_argument("--rows", type=int, default=5)
    args = ap.parse_args()

    tw, th = parse_tile(args.tile)
    color = tuple(int(args.color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))

    if args.check:
        sys.exit(not check_tile(args.check, tw, th))
        return
    if not args.out:
        sys.exit("-o/--out is required")
    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)

    if args.emit_mask:
        emit_mask(tw, th, args.out)
    elif args.emit_guide:
        emit_guide(tw, th, args.cols, args.rows, args.out)
    elif args.emit_gdscript:
        with open(args.out, "w") as f:
            f.write(GDSCRIPT.format(tw=tw, th=th, hw=tw / 2.0, hh=th / 2.0))
        print(f"wrote {args.out}  (autoload this as 'IsoGrid')")
    elif args.ground:
        ground_tile(tw, th, args.texture, color, args.out)
    elif args.block:
        block(tw, th, args.height, color, args.out)
    else:
        sys.exit("pick one: --emit-mask --emit-guide --emit-gdscript "
                 "--ground --block --check")


if __name__ == "__main__":
    main()
