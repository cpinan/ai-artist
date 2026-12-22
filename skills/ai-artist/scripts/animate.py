#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.15"
# dependencies = ["pillow", "numpy"]
# ///
"""Animate one still picture: squash, bob, lunge, flash. For painted characters, enemies, items and icons.

  uv run animate.py slime.png -o art/generated/slime --moves idle,walk,attack,hurt,death
  uv run animate.py coin.png  -o art/generated/coin  --moves spin,appear --frames 10
  uv run animate.py ghost.png -o art/generated/ghost --moves float,attack,hurt,death --size 96 --facing left

The picture needs a transparent background. Limbs do not move: for real walking use character.py with a rigged model,
or paint key poses with paint.py. --size N makes the figure N pixels tall; --pixel keeps hard edges for pixel art.
Moves: idle walk hop float attack hurt death spin appear pulse shake
"""
import argparse, sys
from math import cos, pi, sin
from pathlib import Path

import numpy as np
from PIL import Image

from character import export

TAU = 2 * pi


def ease(x):
    return x * x * (3 - 2 * x)


# each move: t from 0 to 1 -> stretch x, stretch y, turn in degrees, move x, move y (in heights), white flash, alpha
def idle(t): s = 0.025 * sin(TAU * t); return 1 - s, 1 + s, 0, 0, 0, 0, 1
def walk(t): return 1 + 0.03 * cos(2 * TAU * t), 1 - 0.03 * cos(2 * TAU * t), 5 * sin(TAU * t), 0, -0.05 * abs(sin(TAU * t)), 0, 1
def hop(t): h = sin(pi * min(1, max(0, (t - 0.2) / 0.6))); q = 0.16 * (cos(TAU * t) if t < 0.2 or t > 0.8 else -0.6 * h); return 1 + q, 1 - q, 0, 0, -0.35 * h, 0, 1
def float_(t): return 1, 1, 2 * sin(TAU * t), 0, -0.06 - 0.05 * sin(TAU * t), 0, 1
def hurt(t): k = 1 - t; return 1 + 0.12 * k, 1 - 0.12 * k, -9 * k, -0.12 * sin(pi * t), 0, 0.85 * (t < 0.35), 1
def death(t): e = ease(min(1, t / 0.75)); return 1 + 0.06 * e, 1 - 0.12 * e, -88 * e, -0.1 * e, 0, 0.7 * (t < 0.12), 1 if t < 0.8 else max(0, 1 - (t - 0.8) / 0.22)
def spin(t): c = cos(TAU * t); return (max(0.16, abs(c)) * (1 if c >= 0 else -1)), 1, 0, 0, 0, 0.25 * (abs(c) < 0.35), 1
def appear(t): return *([max(0.05, 1 - (1 - t) ** 3 + 0.22 * sin(pi * t) * (t > 0.3))] * 2), 0, 0, 0, 0.8 * max(0, 0.4 - t), min(1, 0.2 + 2 * t)
def pulse(t): s = 1 + 0.07 * (1 - cos(TAU * t)) / 2; return s, s, 0, 0, 0, 0.12 * (1 - cos(TAU * t)) / 2, 1
def shake(t): return 1, 1, 7 * sin(3 * TAU * t) * (1 - t), 0, 0, 0, 1


def attack(t):
    if t < 0.35:                                       # lean back, then strike, then return
        e = ease(t / 0.35)
        return 1 + 0.08 * e, 1 - 0.08 * e, -8 * e, -0.12 * e, 0, 0, 1
    if t < 0.55:
        e = ease((t - 0.35) / 0.2)
        return 1.08 + 0.1 * e, 0.92, -8 + 20 * e, -0.12 + 0.5 * e, 0, 0, 1
    e = ease((t - 0.55) / 0.45)
    return 1.18 - 0.18 * e, 0.92 + 0.08 * e, 12 * (1 - e), 0.38 * (1 - e), 0, 0, 1


MOVES = {  # function, frames, seconds, loop
    "idle": (idle, 6, 1.0, True), "walk": (walk, 8, 0.7, True), "hop": (hop, 8, 0.7, True), "float": (float_, 8, 1.4, True), "attack": (attack, 7, 0.45, False),
    "hurt": (hurt, 4, 0.28, False), "death": (death, 8, 0.8, False), "spin": (spin, 8, 0.7, True), "appear": (appear, 7, 0.4, False), "pulse": (pulse, 8, 0.9, True), "shake": (shake, 7, 0.4, False)}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("image", type=Path)
    p.add_argument("-o", "--out", type=Path, required=True)
    p.add_argument("--name")
    p.add_argument("--moves", default="idle,walk,attack,hurt,death")
    p.add_argument("--frames", type=int, help="frames for every move")
    p.add_argument("--size", type=int, help="height of the figure in pixels; default: as it is")
    p.add_argument("--facing", choices=["left", "right"], default="right", help="where the picture looks; the sheet always looks right")
    p.add_argument("--pixel", action="store_true")
    a = p.parse_args()
    moves = a.moves.split(",")
    if bad := [m for m in moves if m not in MOVES]:
        sys.exit(f"unknown: {', '.join(bad)}. Moves: {' '.join(MOVES)}")
    if a.out.exists() and any(a.out.iterdir()):
        sys.exit(f"{a.out} is not empty; choose a new folder")
    im = Image.open(a.image).convert("RGBA")
    box = im.getchannel("A").point(lambda v: 255 * (v > 20)).getbbox()
    if not box or im.getchannel("A").getextrema()[0] > 250:
        sys.exit("the picture has no transparent background; run assets.py cutout first")
    im = im.crop(box)
    if a.facing == "left":
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    h = a.size or im.height
    w = max(1, round(im.width * h / im.height))
    W, H = round(max(w * 1.3 + h * 0.75, h * 2.1)) // 2 * 2, round(h * 1.5) // 2 * 2
    gx, gy = W / 2, H - round(h * 0.08) - 1                                        # ground point
    up = 4                                                                        # draw large, then average down
    src = np.asarray(im, np.float32) / 255
    src = np.dstack([src[..., :3] * src[..., 3:], src[..., 3]])
    layers = [Image.fromarray(np.pad(src[..., c], 2)) for c in range(4)]
    k = im.height / h                                                             # source pixels per output pixel
    rows = []
    for m in moves:
        fn, n, secs, loop = MOVES[m]
        n = a.frames or n
        frames = []
        for i in range(n):
            sx, sy, turn, dx, dy, flash, alpha = fn(i / n if loop else i / max(1, n - 1))
            mid = h / 2 if m in ("spin", "appear", "pulse") else 0                  # items turn around their centre
            if m == "death":
                dy -= w / h / 2 * abs(sin(turn * pi / 180))                      # lies on the ground, not in it
            c, s = cos(-turn * pi / 180), sin(-turn * pi / 180)
            ox, oy = gx + dx * h, gy + dy * h - mid
            # output pixel -> source pixel
            q = 1 if a.pixel else up
            A, B, D, E = c / sx * k / q, s / sx * k / q, -s / sy * k / q, c / sy * k / q
            C = (-c * ox - s * oy) / sx * k + im.width / 2 + 2
            F = (s * ox - c * oy) / sy * k + im.height - mid * k + 2
            if a.pixel:
                A0 = [l.transform((W, H), Image.AFFINE, (A, B, C, D, E, F), Image.NEAREST) for l in layers]
            else:
                A0 = [l.transform((W * up, H * up), Image.AFFINE, (A, B, C, D, E, F), Image.BILINEAR).resize((W, H), Image.BOX) for l in layers]
            f = np.dstack([np.asarray(x) for x in A0])
            al = np.clip(f[..., 3:], 0, 1)
            col = np.where(al > 1e-3, f[..., :3] / np.maximum(al, 1e-3), 0)
            col = col + (1 - col) * flash * (al > 0)
            frames.append(np.dstack([np.clip(col, 0, 1), al * alpha]))
        rows.append((m, frames, round((n if loop else max(1, n - 1)) / secs, 2), loop))
    # one tight canvas for all frames; the ground point stays in the middle
    seen = np.max([f[..., 3] for r in rows for f in r[1]], 0) > 0.02
    if seen[0].any() or seen[:, 0].any() or seen[:, -1].any():
        print("warning: a frame touches the edge of the canvas")
    xs, ys = np.flatnonzero(seen.any(0)), np.flatnonzero(seen.any(1))
    half = min(W // 2, int(max(gx - xs[0], xs[-1] + 1 - gx)) + 2)
    top, bot = max(0, ys[0] - 2), min(H, ys[-1] + 3)
    rows = [(m, [f[top:bot, W // 2 - half:W // 2 + half] for f in fs], fps, loop) for m, fs, fps, loop in rows]
    name = "".join(ch if ch.isalnum() else "_" for ch in (a.name or a.image.stem).lower()).strip("_")
    export(a.out, name, rows, (int(half), int(gy - top)), a.pixel, {"source": a.image.name, "leaves_ground": [m for m in moves if m in ("walk", "hop", "float")]})


if __name__ == "__main__":
    main()
