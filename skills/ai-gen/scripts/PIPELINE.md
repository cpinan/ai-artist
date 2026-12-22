# End-to-end: description -> Godot asset

Set `PACK=~/.claude/skills` (or wherever you installed).

## Character walk cycle -> AnimatedSprite2D
```bash
python $PACK/ai-gen/scripts/ai_gen.py --workflow ~/flux_api.json \
    --preset anim --action walk --frames 4 --name hero \
    --desc "andean girl with a woven poncho" -o art/generated/hero_walk/

python $PACK/pixel-post/scripts/pixel_post.py art/generated/hero_walk/ \
    -o art/dist/hero_walk/ --size 48 --palette sweetie16 --uniform --pad 1

python $PACK/sprite-atlas/scripts/atlas_pack.py art/dist/hero_walk/ \
    -o art/dist/hero_walk --layout grid --format godot-spriteframes \
    --fps 12 --anim-name walk
```
Drop `hero_walk.tres` on an `AnimatedSprite2D`.

## Ground tile -> autotiling TileSet
```bash
python $PACK/ai-gen/scripts/ai_gen.py --workflow ~/flux_api.json \
    --preset tile --name grass --desc "andean highland grass" \
    -o art/generated/tiles/

python $PACK/tileset-forge/scripts/tileset_forge.py \
    --base art/generated/tiles/grass.png --seamless --blend 12 -o art/dist/grass
python $PACK/tileset-forge/scripts/tileset_forge.py \
    --base art/dist/grass.png --autotile blob47 --tile-size 32 \
    -o art/dist/grass_tiles --godot --terrain-name grass
```
Use a `TileMapLayer`, terrain mode "Match Corners and Sides".

## Isometric ground tile
```bash
python $PACK/ai-gen/scripts/ai_gen.py --workflow ~/flux_api.json \
    --preset iso-tile --name stone --desc "andean cut stone masonry" \
    -o art/generated/iso/

python $PACK/pixel-post/scripts/pixel_post.py art/generated/iso/stone.png \
    -o art/tmp/stone.png --ops quantize --palette sweetie16
python $PACK/iso-forge/scripts/iso_forge.py --ground --tile 64x32 \
    --texture art/tmp/stone.png -o art/dist/stone_iso.png
python $PACK/iso-forge/scripts/iso_forge.py --check art/dist/stone_iso.png --tile 64x32
```

## Item set from a list
```bash
cat > items.txt <<'ITEMS'
potion | red healing potion in a glass vial
key    | ornate bronze key
rope   | coil of woven rope
ITEMS

python $PACK/ai-gen/scripts/ai_gen.py --workflow ~/flux_api.json \
    --preset item --batch items.txt -o art/generated/items/
python $PACK/pixel-post/scripts/pixel_post.py art/generated/items/ \
    -o art/dist/items/ --size 32 --palette sweetie16 --pivot center
python $PACK/sprite-atlas/scripts/atlas_pack.py art/dist/items/ \
    -o art/dist/items --layout packed --format godot-atlas --padding 2 --extrude 1
```

## First run in any new project
```bash
python $PACK/ai-gen/scripts/ai_gen.py --init-bible \
    --style "flat pixel art, andean folk motifs, chunky readable shapes"
python $PACK/ai-gen/scripts/ai_gen.py --workflow ~/flux_api.json --inspect
```
