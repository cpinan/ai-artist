#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow", "numpy"]
# ///
"""Deterministic procedural sprite generator for placeholders and simple art.

Generates symmetric pixel-art creatures/props/items from a seed, plus animation
frames via per-frame offsets. Zero dependencies beyond Pillow + numpy.

Examples:
    # A single 32x32 creature
    python procgen_sprite.py --kind creature --size 32 --seed 42 -o out/hero.png

    # A 6-frame idle bob animation as separate frames
    python procgen_sprite.py --kind creature --size 32 --seed 42 \
        --anim idle --frames 6 -o out/hero_idle

    # An item with a fixed palette from the art bible
    python procgen_sprite.py --kind item --size 16 --seed 7 \
        --palette "#2c1e31,#6b3e75,#c1666b,#f5e6c8" -o out/potion.png
"""
import argparse
import math
import os
import random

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


# Curated palettes. Keys are usable as --palette values.
PALETTES = {
    "pico8": ["#1D2B53", "#7E2553", "#008751", "#AB5236", "#5F574F",
              "#C2C3C7", "#FF004D", "#FFA300", "#FFEC27", "#00E436",
              "#29ADFF", "#83769C", "#FF77A8", "#FFCCAA"],
    "sweetie16": ["#1a1c2c", "#5d275d", "#b13e53", "#ef7d57", "#ffcd75",
                  "#a7f070", "#38b764", "#257179", "#29366f", "#3b5dc9",
                  "#41a6f6", "#73eff7", "#f4f4f4", "#94b0c2", "#566c86"],
    "endesga8": ["#241527", "#411d31", "#752438", "#b34648",
                 "#e08e59", "#f2b381", "#f8e3c0", "#ffffff"],
    "gameboy": ["#0f380f", "#306230", "#8bac0f", "#9bbc0f"],
}


def hex_to_rgb(h):
    h = h.strip().lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def resolve_palette(spec):
    if spec in PALETTES:
        return [hex_to_rgb(c) for c in PALETTES[spec]]
    return [hex_to_rgb(c) for c in spec.split(",") if c.strip()]


def _smooth(m, passes=3, birth=5):
    """Cellular-automata majority smoothing. Turns pixel noise into blobs.

    This is the difference between a readable silhouette and static.
    """
    for _ in range(passes):
        p = np.pad(m, 1)
        n = np.zeros_like(m, dtype=np.int16)
        for dy in (0, 1, 2):
            for dx in (0, 1, 2):
                n += p[dy:dy + m.shape[0], dx:dx + m.shape[1]]
        m = (n >= birth).astype(np.int8)
    return m


def _largest_blob(m):
    """Keep only the biggest connected region so sprites never float apart."""
    h, w = m.shape
    seen = np.zeros_like(m, dtype=np.int8)
    best, best_size = None, 0
    for sy in range(h):
        for sx in range(w):
            if m[sy, sx] == 0 or seen[sy, sx]:
                continue
            stack, cells = [(sy, sx)], []
            seen[sy, sx] = 1
            while stack:
                y, x = stack.pop()
                cells.append((y, x))
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and m[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = 1
                        stack.append((ny, nx))
            if len(cells) > best_size:
                best, best_size = cells, len(cells)
    out = np.zeros_like(m)
    for y, x in (best or []):
        out[y, x] = 1
    return out


def _coherent(rng, ch, cw, shape_fn, passes=3):
    """Seed noise weighted by a silhouette function, then smooth it into a blob."""
    m = np.zeros((ch, cw), dtype=np.int8)
    for y in range(ch):
        ny = y / max(ch - 1, 1)
        for x in range(cw):
            nx = x / max(cw - 1, 1)
            if rng.random() < shape_fn(ny, nx):
                m[y, x] = 1
    m = _smooth(m, passes=passes)
    m[:, 0] = np.maximum(m[:, 0], m[:, min(1, cw - 1)])  # keep the mirror seam solid
    return m


def _upscale(m, fy, fx):
    return np.repeat(np.repeat(m, fy, axis=0), fx, axis=1)


def _coarse(h, w):
    """Coarse grid size: big enough to hold shape, small enough to stay chunky."""
    return max(6, h // 2), max(4, w // 2)


def _mask_creature(rng, w, h):
    """Symmetric body: wide shoulders, pinched waist, planted feet."""
    half = (w + 1) // 2
    ch, cw = _coarse(h, half)

    def shape(ny, nx):
        # Head lobe near the top, torso through the middle, legs at the base.
        head = 1.00 - 2.6 * abs(ny - 0.15) - 0.85 * nx
        torso = 1.00 - 1.2 * abs(ny - 0.50) - 0.55 * nx
        legs = 0.95 - 2.2 * abs(ny - 0.85) - 0.70 * nx
        return max(head, torso, legs)

    m = _coherent(rng, ch, cw, shape, passes=3)
    m[int(ch * 0.08):int(ch * 0.95), 0] = 1  # spine guarantees connectivity
    m = _largest_blob(m)
    # Carve a gap at the centre of the base so it reads as two legs.
    if ch >= 8 and rng.random() < 0.75:
        m[int(ch * 0.88):, 0] = 0
    m = _upscale(m, math.ceil(h / ch), math.ceil(half / cw))
    return m[:h, :half]


def _mask_prop(rng, w, h):
    """Grounded object: narrow at the top, wide and flat at the base."""
    half = (w + 1) // 2
    ch, cw = _coarse(h, half)
    top = rng.uniform(0.05, 0.28)

    def shape(ny, nx):
        if ny < top:
            return 0.0
        t = (ny - top) / max(1e-6, 1 - top)
        return (0.45 + 0.75 * t) - nx * 0.85

    m = _coherent(rng, ch, cw, shape, passes=3)
    m[ch - 1, :max(int(cw * 0.7), 1)] = 1  # flat contact with the ground
    m = _largest_blob(m)
    m = _upscale(m, math.ceil(h / ch), math.ceil(half / cw))
    return m[:h, :half]


def _mask_item(rng, w, h):
    """Compact rounded pickup, centred vertically."""
    half = (w + 1) // 2
    ch, cw = _coarse(h, half)
    rad = rng.uniform(0.34, 0.46)

    def shape(ny, nx):
        d = math.hypot(ny - 0.5, nx * 0.62)
        return 1.05 - d / rad

    m = _coherent(rng, ch, cw, shape, passes=2)
    m = _largest_blob(m)
    m = _upscale(m, math.ceil(h / ch), math.ceil(half / cw))
    return m[:h, :half]


def _mask_tile(rng, w, h):
    """Full-bleed ground tile: solid coverage with organic texture variation.

    Not mirrored — bilateral symmetry reads as wrong on terrain.
    """
    return np.ones((h, w), dtype=np.int8)


MASKS = {"creature": _mask_creature, "prop": _mask_prop,
         "item": _mask_item, "tile": _mask_tile}


def build_sprite(kind, size_w, size_h, palette, seed, outline=True,
                 light_dir=(-1, -1)):
    rng = random.Random(seed)
    half_mask = MASKS[kind](rng, size_w, size_h)

    if kind == "tile":
        mask = half_mask
    else:
        # half_mask column 0 is the CENTRE spine, growing outward.
        # Reflect it about the vertical midline.
        half = half_mask.shape[1]
        mask = np.zeros((size_h, size_w), dtype=np.int8)
        mask[:, :half] = np.fliplr(half_mask)          # centre lands at half-1
        mask[:, size_w - half:] = np.maximum(
            mask[:, size_w - half:], half_mask)        # centre lands at size_w-half

    rgba = np.zeros((size_h, size_w, 4), dtype=np.uint8)
    body = [c for c in palette[1:]] or palette
    dark = palette[0]

    # Tiles get mottled texture instead of a directional gradient.
    if kind == "tile":
        noise = _smooth(
            np.array([[1 if rng.random() < 0.5 else 0 for _ in range(size_w)]
                      for _ in range(size_h)], dtype=np.int8),
            passes=2)
        noise2 = _smooth(
            np.array([[1 if rng.random() < 0.35 else 0 for _ in range(size_w)]
                      for _ in range(size_h)], dtype=np.int8),
            passes=1)
        for y in range(size_h):
            for x in range(size_w):
                idx = int(noise[y, x]) + int(noise2[y, x])
                rgba[y, x, :3] = body[min(idx, len(body) - 1)]
                rgba[y, x, 3] = 255
        return Image.fromarray(rgba, "RGBA")

    # Shade by distance from the light direction corner.
    ly, lx = light_dir
    for y in range(size_h):
        for x in range(size_w):
            if not mask[y, x]:
                continue
            t = ((y / size_h) * (-ly) + (x / size_w) * (-lx) + 2) / 4.0
            idx = min(int(t * len(body)), len(body) - 1)
            rgba[y, x, :3] = body[idx]
            rgba[y, x, 3] = 255

    if outline:
        pad = np.pad(mask, 1)
        edge = (pad[1:-1, 1:-1] == 0) & (
            (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]) == 1
        )
        rgba[edge, :3] = dark
        rgba[edge, 3] = 255

    return Image.fromarray(rgba, "RGBA")


def animate(img, style, frames):
    """Return a list of frames. Canvas size is preserved exactly."""
    w, h = img.size
    out = []
    for i in range(frames):
        p = i / frames
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        if style == "idle":
            dy = int(round(math.sin(p * 2 * math.pi)))
            canvas.paste(img, (0, dy), img)
        elif style == "bounce":
            dy = -abs(int(round(2 * math.sin(p * math.pi))))
            canvas.paste(img, (0, dy), img)
        elif style == "walk":
            dy = int(round(math.sin(p * 4 * math.pi)))
            dx = int(round(math.sin(p * 2 * math.pi)))
            canvas.paste(img, (dx, dy), img)
        elif style == "spin":
            sq = img.rotate(-p * 360, resample=Image.NEAREST, expand=False)
            canvas.paste(sq, (0, 0), sq)
        elif style == "pulse":
            s = 1.0 + 0.12 * math.sin(p * 2 * math.pi)
            nw, nh = max(1, int(w * s)), max(1, int(h * s))
            sc = img.resize((nw, nh), Image.NEAREST)
            canvas.paste(sc, ((w - nw) // 2, (h - nh) // 2), sc)
        else:
            canvas.paste(img, (0, 0), img)
        out.append(canvas)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kind", choices=list(MASKS), default="creature")
    ap.add_argument("--size", type=int, default=32, help="square size")
    ap.add_argument("--width", type=int, help="override width")
    ap.add_argument("--height", type=int, help="override height")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--palette", default="sweetie16",
                    help="preset name or comma-separated hex list")
    ap.add_argument("--no-outline", action="store_true")
    ap.add_argument("--anim", choices=["idle", "bounce", "walk", "spin", "pulse"])
    ap.add_argument("--frames", type=int, default=4)
    ap.add_argument("--sheet", action="store_true",
                    help="write animation as one horizontal strip")
    ap.add_argument("-o", "--out", required=True,
                    help="file path, or prefix when writing frames")
    args = ap.parse_args()

    w = args.width or args.size
    h = args.height or args.size
    pal = resolve_palette(args.palette)
    img = build_sprite(args.kind, w, h, pal, args.seed, outline=not args.no_outline)

    if not args.anim:
        out = args.out if args.out.endswith(".png") else args.out + ".png"
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        img.save(out)
        print(f"wrote {out}  ({w}x{h}, seed={args.seed})")
        return

    frames = animate(img, args.anim, args.frames)
    base = args.out[:-4] if args.out.endswith(".png") else args.out
    os.makedirs(os.path.dirname(os.path.abspath(base)) or ".", exist_ok=True)

    if args.sheet:
        strip = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
        for i, f in enumerate(frames):
            strip.paste(f, (i * w, 0))
        strip.save(base + ".png")
        print(f"wrote {base}.png  (strip {len(frames)}x{w}x{h}, seed={args.seed})")
    else:
        for i, f in enumerate(frames):
            p = f"{base}_{i:02d}.png"
            f.save(p)
        print(f"wrote {len(frames)} frames -> {base}_NN.png  ({w}x{h})")


if __name__ == "__main__":
    main()
