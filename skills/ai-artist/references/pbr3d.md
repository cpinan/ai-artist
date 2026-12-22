# Glossy textured 3D, drawn by code

For ships, vehicles, stations, gates, pickups, planets, signs. No image model. `scripts/pbr3d.py` builds the shapes in
Blender, `scripts/vec.py` draws the textures. For flat colours with an ink outline use `toon3d.py` (`vector.md`).

## Order

1. Textures first (`render()` from vec.py, 512 to 1024 px): one white plate sheet with seams and rivets, hazard stripes, one label or
   livery sheet, one glow sheet. `skin(tint=)` recolours the plate sheet, so many parts share one file.
2. Two or three smooth main shapes (`hull`, `lathe`, `sphere`), then wings, straps, lamps, pipes. Detail comes from the texture.
3. `finish(name)`, `export()`, `studio()`, `shoot()`. View the picture, fix, then load it in Godot.

## Materials that read well

| Part | metal | rough | coat |
|---|---|---|---|
| Lacquer paint | 0.25-0.55 | 0.2-0.3 | 1 |
| Bare metal, gold | 0.75-0.95 | 0.15-0.25 | 0.6-0.8 |
| Glass, gel | 0.1 | 0.05 | 1, alpha 0.75-0.92 |
| Rock, planet | 0-0.05 | 0.85-0.95 | 0 |
| Lamp | `lamp(colour)`, power 1.1 | | |

## Lessons

- Glossy metal needs something to reflect. Use the `.hdr` from `studio()` as Godot's sky for reflections, even behind another backdrop.
- Lamp power far above 1 changes the colour: amber turns yellow, mint turns cyan. Keep 1 to 1.3 and let glow do the rest.
- Bump maps from three.js (`EXT_materials_bump`) are ignored by Godot and Blender. Export a normal map.
- See-through parts: hide back faces, or the inside shows through. `both=True` only for energy fields and planet rings.
- Words on a hull: `sides_uv=True`, or they come out mirrored on one side. Put each word once in the sheet.
- Mirroring a part flips its faces. Reverse them, or it turns dark or vanishes.
- Give the dark side of a planet a little of its own texture as glow (0.1 to 0.3).
- Budget seen in good models: hero ship 10,000 to 15,000 triangles, station 5,000 to 14,000, truck 3,000 to 12,000, gate or pickup 1,000 to
  2,000, rock 80 to 320. Under 1 MB each.

## Practise on a reference

1. Read the numbers from the `.glb`: part sizes, colours, metal, rough, coat, texture repeat. View its textures.
2. Rebuild it from primitives with redrawn textures. Never copy its mesh or images into a new asset.
3. Score it: `scripts/model_views.py`, then `scripts/model_score.py`. Look at the sheet, fix the largest difference, repeat.
4. Then make something new with the same rules. A rebuild is practice, not a game asset, unless the user owns the original.

Practice result: 14 models, 95% on average (shape 98, colour 98, detail 89). Weakest: a rock with random spikes, 75%.
A high score proves the technique on a known design. It does not prove that a new design is good; judge that by eye.
