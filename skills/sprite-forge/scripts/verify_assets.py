#!/usr/bin/env python3
# /// script
# dependencies = ["numpy", "pillow"]
# ///
"""Gate sprite PNGs against the Art Bible. Exit 1 on any failure."""
import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

PIXEL_POST = Path(__file__).resolve().parents[2] / "pixel-post" / "scripts"


def load_bible(path):
    """Same reading rules as ai-gen's load_art_bible."""
    text = path.read_text(encoding="utf-8")
    block = re.search(r"```ya?ml\s*(.*?)```", text, re.S)
    config = {}
    for line in (block.group(1) if block else text).splitlines():
        if ":" in line and not line.strip().startswith("#"):
            key, value = line.split(":", 1)
            config[key.strip()] = re.sub(r"\s+#.*$", "", value).strip().strip('"').strip("'")
    return config


def palette_colours(spec):
    if not spec:
        return None
    if not spec.startswith("#"):
        sys.path.insert(0, str(PIXEL_POST))
        sys.dont_write_bytecode = True
        from pixel_post import PALETTES
        if spec not in PALETTES:
            raise SystemExit(f"unknown palette {spec!r}")
        hexes = PALETTES[spec]
    else:
        hexes = [c for c in spec.split(",") if c.strip()]
    return {int(c.strip().lstrip("#"), 16) for c in hexes}


def check(rgba, colours, args, opaque):
    errors = []
    alpha = rgba[:, :, 3]
    visible = alpha > 0
    if not visible.any():
        return ["fully transparent"]
    if not opaque and alpha.min() == 255:
        errors.append("no transparency (background not removed?)")
    soft = int(((alpha > 0) & (alpha < 255)).sum())
    if soft and not args.allow_soft:
        errors.append(f"{soft} semi-transparent pixels (halo); --allow-soft for HD art")
    if colours:
        rgb = rgba[visible][:, :3].astype(np.uint32)
        packed = rgb[:, 0] << 16 | rgb[:, 1] << 8 | rgb[:, 2]
        stray = set(np.unique(packed).tolist()) - colours
        if stray:
            sample = ", ".join(f"#{c:06x}" for c in sorted(stray)[:3])
            errors.append(f"{len(stray)} colours outside palette, e.g. {sample}")
    height, width = alpha.shape
    if args.grid and (width % args.grid or height % args.grid):
        errors.append(f"{width}x{height} not a multiple of {args.grid}")
    if args.pot and (width & (width - 1) or height & (height - 1)):
        errors.append(f"{width}x{height} not power of two")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--bible", type=Path, default=Path("art/ART_BIBLE.md"))
    parser.add_argument("--grid", type=int, help="width and height must be multiples of this")
    parser.add_argument("--pot", action="store_true", help="require power-of-two sizes")
    parser.add_argument("--allow-soft", action="store_true", help="allow anti-aliased alpha")
    parser.add_argument("--opaque", default="tiles,backgrounds,bg",
                        help="folder names where opaque images are fine")
    parser.add_argument("--baseline", type=int, default=1,
                        help="max feet-row drift in pixels within an animation")
    args = parser.parse_args()

    files = sorted(args.folder.rglob("*.png"))
    if not files:
        print(f"NOT ASSESSED: no PNG in {args.folder}")
        return 1
    if args.bible.exists():
        colours = palette_colours(load_bible(args.bible).get("palette"))
    else:
        colours = None
        print(f"NOT ASSESSED: palette ({args.bible} not found)")

    opaque_dirs = set(args.opaque.split(","))
    failures = []
    animations = defaultdict(list)
    for path in files:
        rgba = np.array(Image.open(path).convert("RGBA"))
        opaque = bool(opaque_dirs & set(path.relative_to(args.folder).parts[:-1]))
        name = path.relative_to(args.folder)
        failures += [f"{name}: {e}" for e in check(rgba, colours, args, opaque)]
        frame = re.match(r"(.+)_(\d+)$", path.stem)
        rows = np.flatnonzero(rgba[:, :, 3].any(axis=1))
        if frame and not opaque and rows.size:
            key = name.parent / frame.group(1)
            animations[key].append((rgba.shape[1::-1], int(rows[-1])))

    for key, frames in animations.items():
        sizes = {size for size, _ in frames}
        if len(sizes) > 1:
            failures.append(f"{key}: frames differ in canvas size {sorted(sizes)}")
        feet = [row for _, row in frames]
        if len(sizes) == 1 and max(feet) - min(feet) > args.baseline:
            failures.append(f"{key}: feet row drifts {min(feet)}..{max(feet)}")

    for line in failures:
        print("FAIL", line)
    print(f"{len(files)} png, {len(animations)} animation sets, {len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
