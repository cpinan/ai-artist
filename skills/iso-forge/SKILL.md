---
name: iso-forge
description: "Isometric tiles, 2:1 projection, grid math, depth sorting, direction sets"
---

# Iso Forge — isometric that lines up

## Pick your projection first, and never mix them

| Projection | Tile ratio | Angle | Use |
|---|---|---|---|
| **Pixel dimetric (2:1)** | 64×32, 32×16 | 26.57° | Almost all pixel-art "isometric" games. Clean 2px-per-1px stair lines, no anti-aliasing needed. **Default.** |
| True isometric | 64×37 | 30° | Matches 3D renders from Blender at 30°. Needs anti-aliasing; awkward in pixel art. |

If you are rendering from Blender, you must **match the engine**: use 2:1 dimetric
(camera rotation X=60°, Z=45°, orthographic) if your tiles are 2:1, not the "true iso"
54.736° that Blender's numpad-5 axonometric gives you.

## The coordinate math (the part everyone gets wrong)

For a tile of width `TW` and height `TH` (e.g. 64×32), **diamond/staggered-free**
layout where tile (0,0) is at the top:

```
screen_x = (tile_x - tile_y) * (TW / 2)
screen_y = (tile_x + tile_y) * (TH / 2)
```

And the inverse, screen → tile:

```
tile_x = ( screen_x / (TW/2) + screen_y / (TH/2) ) / 2
tile_y = ( screen_y / (TH/2) - screen_x / (TW/2) ) / 2
```

Elevation: subtract `level * TH/2` (or your block height) from `screen_y`.

`scripts/iso_forge.py --emit-gdscript` writes a ready `IsoGrid` GDScript autoload with
these plus neighbour helpers and depth sorting. **Godot 4 users:** `TileMapLayer` with
`tile_layout = TILE_LAYOUT_DIAMOND_DOWN` and `tile_shape = TILE_SHAPE_ISOMETRIC`
does this for you — use the built-in unless you need custom elevation.

## Depth sorting — the #1 isometric bug

Sprites overlapping wrongly is almost always draw order. The rule:

```
depth = tile_x + tile_y   (+ elevation, + a small per-object tiebreak)
```

Sort ascending; draw low depth first. In Godot, set `YSort` on the parent and give
each object a `y_sort_origin` at its **ground contact point**, not its centre.
That is why `pixel-post --pivot bottom-center` matters — the pivot *is* the sort key.

For objects spanning multiple tiles (a 2×2 building), sort by the **maximum**
(x+y) corner, not the origin, or it will sink behind things it should occlude.

## Tile art rules

- **Diamond tiles must be pixel-exact** or you get 1px seams that look like a mesh
  over your map. Use the generated mask (`--emit-mask`) as the authoring template;
  any pixel outside it will overlap the neighbour.
- The 2:1 diamond edge follows a strict 2-across-1-down stair. Never anti-alias it.
- **Blocks/walls**: draw the top face on the diamond, then left and right faces as
  parallelograms below. Shade them differently — a flat-coloured cube reads as a
  hexagon. Convention: top 100% brightness, left ~75%, right ~55%.
- Give tiles a small vertical overhang for terrain height, and make the *sprite*
  taller than the tile while keeping the *pivot* at the diamond centre.

## Usage

```bash
# Authoring templates: diamond mask + guide grid
python scripts/iso_forge.py --emit-mask --tile 64x32 -o art/src/iso_mask.png
python scripts/iso_forge.py --emit-guide --tile 64x32 --cols 6 --rows 6 -o art/src/guide.png

# Turn a flat colour or texture into a finished iso ground tile
python scripts/iso_forge.py --ground --tile 64x32 --texture grass.png -o tiles/grass_iso.png

# Build an iso cube/block with correct face shading
python scripts/iso_forge.py --block --tile 64x32 --height 24 \
    --color "#6a9c3d" -o tiles/grass_block.png

# Coordinate helpers for your engine
python scripts/iso_forge.py --emit-gdscript --tile 64x32 -o scripts/iso_grid.gd

# Sanity check an existing tile against the exact diamond
python scripts/iso_forge.py --check tiles/grass_iso.png --tile 64x32
```

## Character sprites in isometric

You need 4 or 8 facing directions. 8 is standard (N, NE, E, SE, S, SW, W, NW).
Mirroring halves the work: draw NE/E/SE/S and mirror for NW/W/SW. **But** any
asymmetric detail (a sword in the right hand, a satchel) will flip sides — either
keep the character symmetric or draw all 8.

Best path for consistency: model once in Blender, render 8 orthographic views at
45° increments with the `blender-sprites` skill. That guarantees perfect
volume consistency across directions, which is nearly impossible by hand.
