---
name: tileset-forge
description: "Build tilesets, autotile/wang sets, seamless textures, Godot 4 TileSet .tres"
---

# Tileset Forge — tiles that actually connect

## First: pick the tiling system, because it determines how many tiles you draw

| System | Tiles needed | Use when |
|---|---|---|
| Single tile | 1 | Flat ground, no edges. Needs seamless texture. |
| 16-tile bitmask (4-bit) | 16 | Walls, platforms. Checks N/E/S/W only. Corners look chunky. |
| 47-tile blob (8-bit) | 47 | Ground with smooth corners. The industry default for top-down. |
| Wang 2-corner | 16 | Terrain *blending* (grass→sand). Corner-based, not edge-based. |

Drawing 47 tiles by hand is a mistake. `scripts/tileset_forge.py --autotile blob47`
generates the whole set from **one base tile plus one edge/corner treatment**, so
the artist authors two things instead of forty-seven.

## Godot 4 specifics that trip people up

Godot 4 replaced Godot 3's "autotile" with **terrains**. Key facts:

- `TileMap` is deprecated in Godot 4.3+; use **`TileMapLayer`** nodes, one per layer.
- Terrain matching modes: `Match Corners and Sides` (this is the 47-blob) vs
  `Match Corners` vs `Match Sides`. The script writes **Corners and Sides** for blob47 and
  **Sides** for bitmask16.
- Each tile needs *peering bits* that agree with its art, or Godot picks random tiles. The
  script writes them with `--autotile`. Tiles from `--dir` get no terrain: set it in the editor.
- Physics: add a physics layer in the TileSet, then a collision polygon per tile.
  The script emits full-square collision for solid tiles, none for decorative ones,
  driven by a `--solid` name pattern.

## Usage

```bash
# One base texture -> full 47-tile blob set + Godot TileSet
python scripts/tileset_forge.py --base grass.png --autotile blob47 \
    --tile-size 32 -o art/dist/grass_tiles --godot --terrain-name grass

# Pack hand-drawn tiles into a sheet + TileSet, marking walls solid
python scripts/tileset_forge.py --dir tiles/ --tile-size 16 \
    -o art/dist/dungeon --godot --solid "wall_*,rock_*"

# Make an existing texture seamlessly tileable
python scripts/tileset_forge.py --base rock.png --seamless --blend 12 -o rock_tileable

# Verify a tile actually tiles without a visible seam
python scripts/tileset_forge.py --base rock.png --check-seams
```

## Seamless textures: what `--seamless` does

It offset-wraps the image by half in both axes (bringing the outer edges into the
centre) and cross-fades the resulting cross-shaped seam over `--blend` pixels.
This guarantees the *edges* match. It does not guarantee the result looks good —
strongly directional or large-feature textures will show obvious repetition.
For those, generate a larger source and cut multiple variant tiles instead.

`--check-seams` reports the mean colour delta across wrapped edges. Under ~4 is
invisible in practice; over ~15 will show as a grid.

## Variation kills the grid look

A single ground tile repeated over a screen reads as wallpaper. Always:
- Generate 3–4 variants (`--variants 4`) with subtle noise differences.
- With `--autotile`, `--variants 4` adds three more versions of the full tile, and Godot mixes
  them in (probability 0.3 each). Without it, scatter the variants from code on level load.
- Keep the *base value* identical across variants; vary only detail pixels.
  Varying brightness makes the variation itself read as a pattern.

## Checklist before shipping a tileset

- [ ] Edges wrap: `--check-seams` under 4
- [ ] 3+ variants for any tile covering large areas
- [ ] Import filter set to Nearest, mipmaps off (pixel art)
- [ ] `Texture Region Size` in the TileSet matches `--tile-size` exactly
- [ ] Physics layer added and collision polygons present on solid tiles
- [ ] Autotile: paint a 6x6 patch in Godot and look at the corners and edges
