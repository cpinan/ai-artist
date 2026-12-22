---
name: pixel-post
description: "Clean rasters into game-ready sprites \u2014 bg removal, palette, downscale, pivots"
---

# Pixel Post — make raster output game-ready

Raw diffusion output is never game-ready. It has off-white backgrounds, semi-transparent
halos, thousands of colours, inconsistent framing, and no pivot. This skill fixes all of that.

## The canonical order of operations

Order matters enormously. Doing these out of sequence produces mush.

```
1. cutout      remove background          → clean alpha
2. dehalo      kill semi-transparent rim  → no fringe when scaled
3. downscale   to target pixel resolution → before quantising, never after
4. quantize    lock to art bible palette  → style consistency
5. outline     add reads-at-distance rim  → optional, per art bible
6. trim/pad    normalise canvas + pivot   → required for animation sets
```

`scripts/pixel_post.py` runs any subset via `--ops`, and the full chain by default.

## Usage

```bash
# Full default chain on a folder
python scripts/pixel_post.py in/ -o out/ --size 48 --palette sweetie16

# Just kill the background and the halo
python scripts/pixel_post.py raw.png -o clean.png --ops cutout,dehalo

# Normalise an animation set to one canvas with bottom-centre pivot
python scripts/pixel_post.py frames/ -o dist/ --ops trim,pad \
    --uniform --pivot bottom-center --pad 2

# Match an exact project palette
python scripts/pixel_post.py in/ -o out/ --ops quantize \
    --palette "#2c1e31,#6b3e75,#c1666b,#f5e6c8"
```

## What each op actually does, and when to skip it

**cutout** — Flood-fills from the four corners with a colour tolerance. Works when the
background is flat, which is why you should *always prompt for a flat background*
(`solid #FF00FF background, no shadow`). Skip if the image already has clean alpha.
For complex backgrounds this will fail; use a dedicated matting model instead and
come back for the rest of the chain.

**dehalo** — The most important and most skipped step. Diffusion + resizing leaves a
rim of pixels at alpha 20–200 carrying background colour. In-engine at small scale
this shows as a light fringe. This op forces alpha to 0 or 255 at a threshold and
un-premultiplies colour from surviving edge pixels.

**downscale** — Uses box-average then a hard alpha threshold. Do this **before**
quantising: quantise-then-downscale reintroduces intermediate colours and defeats
the whole point of a palette.

**quantize** — Nearest-neighbour match in RGB against the palette. Optionally
`--dither` (Floyd–Steinberg) — but for pixel art under 64px, dithering usually
looks like noise. Default off.

**outline** — Adds a 1px rim in the darkest palette colour. `--outline-mode selective`
only outlines the bottom and light-away sides, which looks less sticker-like.

**trim** — Crops to the alpha bounding box. Records the offset so pivots stay correct.

**pad** — Re-expands to a uniform canvas. With `--uniform`, every image in the batch
gets the same canvas, sized to the largest — this is **mandatory** for animation
frames, otherwise the sprite jitters between frames.

## Pivot conventions

- Characters: `bottom-center` — feet on the tile, so ground contact is stable.
- Projectiles / effects: `center`.
- UI icons: `center`, square canvas, no trim.

`--pivot` controls where the trimmed content sits inside the padded canvas. The script
writes a sidecar `<name>.pivot.json` with the pixel pivot so the atlas step can carry
it into Godot offsets.

## Verification

After any batch run, the script prints a report. Check:
- `colors_out` matches the palette size (or fewer). If higher, quantise did not run.
- `alpha_levels_out` is exactly 2 (0 and 255). If more, dehalo did not run.
- `canvas` is identical for every frame in an animation set.

If a user reports "flickering" or "the sprite wobbles", it is almost always
non-uniform canvases. Re-run with `--ops trim,pad --uniform`.

## The palette is part of your background removal

Cutout leaves anti-aliased edge pixels at any sane tolerance. Quantise snaps
each of them to the **nearest palette entry** — so if the palette contains a
vivid colour anywhere near the background's hue, residue becomes that colour and
lights up.

A magenta `#FF00FF` cutout with a violet `#c8a2ff` in the palette produced a
glowing lilac rectangle around a gun barrel and floating speckles above a wreck.

**Give each subject group only the colours it can legitimately use.** Vehicles
got the metals and the two team colours; the vivid shell tints were dropped from
that pass entirely. Residue then lands on dark metal and disappears.

Raise `--tol` as well, but the palette is the fix that actually holds.

## Variants of one object must share a canvas

Two team colours of the same unit, and its destroyed version, all need
`--uniform`. Without it, trim crops each to its own content and the two players'
units come out visibly different sizes — and a wreck the wrong size reads as a
different unit having died.

Group by *what shares a canvas*, not by what shares a folder: bodies in one
pass, barrels in another, icons in a third.

## Verify against the real backgrounds, never a checkerboard

Build a contact sheet of every finished sprite against the actual colours it
must survive in play — sky, mid-ground, ground. Anything that vanishes on one of
them has a keyline problem.

```python
BGS = [("sky", (0x13,0x1a,0x2e)), ("scrub", (0x4c,0x8a,0x3a)), ("rock", (0x45,0x32,0x23))]
```

This caught three defects in one pass that no test could have: the lilac residue
above, a red unit quantising so dark it read as black beside its blue
counterpart, and mismatched canvases. Make the sheet a committed artifact so the
check is repeatable rather than remembered.

## Lift the source before quantising, do not regenerate

When a generator returns a colour darker than the design calls for, nearly all
of it maps onto the palette's shadow tone and the subject reads as black. A
brightness pass on the source before quantising is deterministic and cheap;
regenerating risks losing the silhouette a shared seed bought you.
