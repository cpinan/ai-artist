---
name: sprite-atlas
description: "Pack sprite PNGs into a sheet/atlas or slice one back; Godot .tres or JSON"
---

# Sprite Atlas — pack, slice, and emit engine metadata

## Two layouts, pick deliberately

**Grid strip** (`--layout grid`) — every frame the same cell size, laid out in rows.
Use for animation frames. Godot's `AnimatedSprite2D` and most engines read this
trivially. Wastes some space, but indexing is `frame = row * cols + col` which means
no metadata is strictly required. **Default for animations.**

**MaxRects packed** (`--layout packed`) — tight bin packing, variable rects.
Use for UI icons, props, mixed-size assets. Saves 30–60% texture memory but
*requires* the metadata file. **Default for static asset collections.**

## Usage

```bash
# Animation frames → Godot SpriteFrames, ready for AnimatedSprite2D
python scripts/atlas_pack.py frames/ -o art/dist/hero \
    --layout grid --format godot-spriteframes --fps 12 --anim-name walk

# Mixed props → packed atlas + AtlasTexture resources
python scripts/atlas_pack.py props/ -o art/dist/props \
    --layout packed --format godot-atlas --padding 2 --extrude 1

# Engine-agnostic JSON
python scripts/atlas_pack.py icons/ -o dist/icons --layout packed --format json

# Slice an existing sheet back into numbered frames
python scripts/atlas_pack.py sheet.png -o frames/ --slice 32x32
```

## Several animations in one SpriteFrames

A character needs idle, walk, run and jump in **one** resource, not four. Use
`--multi` with `name=dir` pairs:

```bash
python scripts/atlas_pack.py . -o art/dist/hero --layout grid \
    --format godot-spriteframes --fps 12 \
    --multi "idle=dist_idle,walk=dist_walk,run=dist_run,jump=dist_jump"
```

One PNG, one `.tres`, four named animations. Switch at runtime with
`$AnimatedSprite2D.play("run")`.

`--multi` requires `--layout grid`, because packed layout reorders frames by
size and would scramble animation order. It only emits `godot-spriteframes`.

## Padding vs extrude — they solve different bugs

- `--padding N` inserts N transparent pixels *between* rects. Fixes neighbouring
  sprites bleeding into each other under linear filtering or mipmaps.
- `--extrude N` copies each rect's edge pixels outward into the padding. Fixes the
  *sprite's own* edge becoming transparent at non-integer scales or on rotation.

For pixel art with Nearest filtering you often need neither. For anything scaled,
rotated, or on mobile GPUs with mipmapping, use `--padding 2 --extrude 1`. Extrude
without padding is meaningless and the script will reject it.

## Godot import settings that must match

After importing the atlas PNG into Godot, set in the Import dock:

| Setting | Pixel art | HD 2D |
|---|---|---|
| Filter | Nearest | Linear |
| Mipmaps | Off | On |
| Fix Alpha Border | On | On |

Then re-import. **"Fix Alpha Border" on + extrude in the atlas** is belt and braces;
harmless together, and between them they kill essentially all edge artifacts.

## Output formats

- `godot-spriteframes` — a `.tres` `SpriteFrames` with animation name, fps, loop flag.
  Drop straight onto an `AnimatedSprite2D`.
- `godot-atlas` — one `.tres` `AtlasTexture` per source sprite, all referencing the
  single atlas PNG. Good for `TextureRect`/`Sprite2D` in UI.
- `json` — `{frames: {name: {x,y,w,h,pivot}}, meta: {...}}`. Engine-agnostic.
- `json-hash` — TexturePacker-compatible, readable by Phaser, PixiJS, LibGDX.

## Pivots carry through

If `pixel-post` wrote `<name>.pivot.json` sidecars, this skill reads them and bakes
the pivot into the metadata (`AtlasTexture.margin` for Godot, `pivot` in JSON).
Do not re-derive pivots here — that is `pixel-post`'s job and doing it twice
produces disagreement.

## Sanity checks the script performs

- Rejects `--extrude` without `--padding`.
- Warns if the atlas exceeds 2048px (mobile GPU safe limit) or 4096px (hard limit
  on older devices) and suggests splitting into multiple pages.
- Warns if grid layout was requested but frame sizes differ — this is the
  animation-jitter bug; it tells the user to run `pixel-post --uniform` first.
- Reports packing efficiency so the user can judge grid vs packed.
