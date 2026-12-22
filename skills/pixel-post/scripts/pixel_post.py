#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow", "numpy"]
# ///
"""Turn raster images into game-ready sprites.

Ops, in canonical order: cutout, dehalo, downscale, quantize, outline, trim, pad.
Run on a single file or a whole directory.
"""
import argparse
import json
import os
import sys
from collections import deque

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


PALETTES = {
    "pico8": ["#000000", "#1D2B53", "#7E2553", "#008751", "#AB5236", "#5F574F",
              "#C2C3C7", "#FFF1E8", "#FF004D", "#FFA300", "#FFEC27", "#00E436",
              "#29ADFF", "#83769C", "#FF77A8", "#FFCCAA"],
    "sweetie16": ["#1a1c2c", "#5d275d", "#b13e53", "#ef7d57", "#ffcd75",
                  "#a7f070", "#38b764", "#257179", "#29366f", "#3b5dc9",
                  "#41a6f6", "#73eff7", "#f4f4f4", "#94b0c2", "#566c86", "#333c57"],
    "endesga8": ["#241527", "#411d31", "#752438", "#b34648",
                 "#e08e59", "#f2b381", "#f8e3c0", "#ffffff"],
    "gameboy": ["#0f380f", "#306230", "#8bac0f", "#9bbc0f"],
}
ALL_OPS = ["cutout", "dehalo", "downscale", "quantize", "outline", "trim", "pad"]


def hex_to_rgb(h):
    h = h.strip().lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def resolve_palette(spec):
    if not spec:
        return None
    if spec in PALETTES:
        return np.array([hex_to_rgb(c) for c in PALETTES[spec]], dtype=np.int16)
    return np.array([hex_to_rgb(c) for c in spec.split(",") if c.strip()],
                    dtype=np.int16)


# ---------------------------------------------------------------- ops

def op_cutout(a, tol=32):
    """Flood-fill transparent from the four corners within a colour tolerance."""
    h, w = a.shape[:2]
    rgb = a[:, :, :3].astype(np.int16)
    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for sy, sx in ((0, 0), (0, w - 1), (h - 1, 0), (h - 1, w - 1)):
        if not visited[sy, sx]:
            visited[sy, sx] = True
            q.append((sy, sx, rgb[sy, sx].copy()))
    while q:
        y, x, ref = q.popleft()
        a[y, x, 3] = 0
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx]:
                if np.abs(rgb[ny, nx] - ref).max() <= tol:
                    visited[ny, nx] = True
                    q.append((ny, nx, ref))
    return a


def op_dehalo(a, thresh=128):
    """Force binary alpha and strip background bleed from surviving edge pixels."""
    alpha = a[:, :, 3]
    keep = alpha >= thresh
    partial = keep & (alpha < 250) & (alpha > 0)
    if partial.any():
        # Un-premultiply: recover the true colour of partially blended pixels.
        f = (alpha[partial].astype(np.float32) / 255.0)[:, None]
        rgb = a[:, :, :3][partial].astype(np.float32)
        a[:, :, :3][partial] = np.clip(rgb / np.maximum(f, 0.25), 0, 255).astype(np.uint8)
    a[:, :, 3] = np.where(keep, 255, 0).astype(np.uint8)
    a[~keep, :3] = 0
    return a


def op_downscale(a, target):
    """Box-average down to target long edge, then re-threshold alpha."""
    img = Image.fromarray(a, "RGBA")
    w, h = img.size
    if max(w, h) <= target:
        return a
    scale = target / max(w, h)
    nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
    img = img.resize((nw, nh), Image.BOX)
    out = np.array(img)
    out[:, :, 3] = np.where(out[:, :, 3] >= 128, 255, 0).astype(np.uint8)
    return out


def op_quantize(a, palette, dither=False):
    if palette is None:
        return a
    if dither:
        pal_img = Image.new("P", (1, 1))
        flat = [int(v) for c in palette for v in c]
        flat += [0] * (768 - len(flat))
        pal_img.putpalette(flat)
        rgb = Image.fromarray(a[:, :, :3], "RGB").quantize(
            palette=pal_img, dither=Image.FLOYDSTEINBERG).convert("RGB")
        a[:, :, :3] = np.array(rgb)
        return a
    # int32 is required: squared channel deltas reach ~65k and overflow int16.
    rgb = a[:, :, :3].astype(np.int32)
    pal = palette.astype(np.int32)
    d = ((rgb[:, :, None, :] - pal[None, None, :, :]) ** 2).sum(axis=3)
    a[:, :, :3] = palette[np.argmin(d, axis=2)].astype(np.uint8)
    return a


def op_outline(a, color, mode="full"):
    h, w = a.shape[:2]
    solid = (a[:, :, 3] > 0).astype(np.int8)
    pad = np.pad(solid, 1)
    up, dn = pad[:-2, 1:-1], pad[2:, 1:-1]
    lf, rt = pad[1:-1, :-2], pad[1:-1, 2:]
    if mode == "selective":
        near = (dn | rt)
    else:
        near = (up | dn | lf | rt)
    edge = (solid == 0) & (near == 1)
    a[edge, :3] = color
    a[edge, 3] = 255
    return a


def _bbox(a):
    ys, xs = np.where(a[:, :, 3] > 0)
    if len(ys) == 0:
        return None
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def op_trim(a):
    b = _bbox(a)
    return a if b is None else a[b[1]:b[3], b[0]:b[2]]


def op_pad(a, canvas_w, canvas_h, pivot="bottom-center", pad=0):
    h, w = a.shape[:2]
    cw, ch = canvas_w + pad * 2, canvas_h + pad * 2
    out = np.zeros((ch, cw, 4), dtype=np.uint8)
    if pivot == "bottom-center":
        ox, oy = (cw - w) // 2, ch - pad - h
    elif pivot == "top-center":
        ox, oy = (cw - w) // 2, pad
    else:  # center
        ox, oy = (cw - w) // 2, (ch - h) // 2
    ox, oy = max(ox, 0), max(oy, 0)
    out[oy:oy + h, ox:ox + w] = a[:min(h, ch - oy), :min(w, cw - ox)]
    return out, (ox, oy)


# ---------------------------------------------------------------- driver

def load(p):
    return np.array(Image.open(p).convert("RGBA"))


def stats(a):
    vis = a[a[:, :, 3] > 0]
    colors = len(np.unique(vis[:, :3].reshape(-1, 3), axis=0)) if len(vis) else 0
    return {"canvas": f"{a.shape[1]}x{a.shape[0]}",
            "colors_out": colors,
            "alpha_levels_out": len(np.unique(a[:, :, 3]))}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", help="file or directory")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--ops", default=",".join(ALL_OPS),
                    help=f"comma list from: {','.join(ALL_OPS)}")
    ap.add_argument("--size", type=int, default=0, help="target long edge")
    ap.add_argument("--palette", default="")
    ap.add_argument("--dither", action="store_true")
    ap.add_argument("--tol", type=int, default=32, help="cutout colour tolerance")
    ap.add_argument("--alpha-thresh", type=int, default=128)
    ap.add_argument("--outline-mode", choices=["full", "selective"], default="full")
    ap.add_argument("--outline-color", default="")
    ap.add_argument("--pivot", choices=["bottom-center", "center", "top-center"],
                    default="bottom-center")
    ap.add_argument("--pad", type=int, default=0)
    ap.add_argument("--uniform", action="store_true",
                    help="one shared canvas for the whole batch (animations!)")
    args = ap.parse_args()

    ops = [o.strip() for o in args.ops.split(",") if o.strip()]
    bad = [o for o in ops if o not in ALL_OPS]
    if bad:
        sys.exit(f"unknown ops: {bad}. valid: {ALL_OPS}")
    palette = resolve_palette(args.palette)

    if os.path.isdir(args.input):
        files = sorted(f for f in os.listdir(args.input)
                       if f.lower().endswith((".png", ".webp", ".jpg", ".jpeg")))
        paths = [os.path.join(args.input, f) for f in files]
        outdir = args.out
        os.makedirs(outdir, exist_ok=True)
    else:
        paths = [args.input]
        outdir = None
        os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)

    if not paths:
        sys.exit("no input images found")

    oc = hex_to_rgb(args.outline_color) if args.outline_color else (
        tuple(palette[0]) if palette is not None else (0, 0, 0))

    # Pass 1: everything except pad.
    staged = []
    for p in paths:
        a = load(p)
        for op in ops:
            if op == "cutout":
                a = op_cutout(a, args.tol)
            elif op == "dehalo":
                a = op_dehalo(a, args.alpha_thresh)
            elif op == "downscale" and args.size:
                a = op_downscale(a, args.size)
            elif op == "quantize":
                a = op_quantize(a, palette, args.dither)
            elif op == "outline":
                a = op_outline(a, oc, args.outline_mode)
            elif op == "trim":
                a = op_trim(a)
        staged.append((p, a))

    # Pass 2: pad, using a shared canvas if requested.
    if "pad" in ops:
        if args.uniform:
            cw = max(a.shape[1] for _, a in staged)
            chh = max(a.shape[0] for _, a in staged)
        else:
            cw = chh = None
        final = []
        for p, a in staged:
            w = cw if cw else a.shape[1]
            h = chh if chh else a.shape[0]
            a2, off = op_pad(a, w, h, args.pivot, args.pad)
            final.append((p, a2, off))
    else:
        final = [(p, a, (0, 0)) for p, a in staged]

    for p, a, off in final:
        if outdir:
            dst = os.path.join(outdir, os.path.splitext(os.path.basename(p))[0] + ".png")
        else:
            dst = args.out
        Image.fromarray(a, "RGBA").save(dst)
        s = stats(a)
        px, py = a.shape[1] // 2, a.shape[0] - 1
        if args.pivot == "center":
            py = a.shape[0] // 2
        with open(os.path.splitext(dst)[0] + ".pivot.json", "w") as f:
            json.dump({"pivot": [px, py], "convention": args.pivot,
                       "content_offset": list(off)}, f)
        print(f"{os.path.basename(dst):28} {s['canvas']:>10}  "
              f"colors={s['colors_out']:<5} alpha_levels={s['alpha_levels_out']}")

    if "pad" in ops and args.uniform:
        print(f"\nuniform canvas applied to {len(final)} frames — safe for animation")


if __name__ == "__main__":
    main()
