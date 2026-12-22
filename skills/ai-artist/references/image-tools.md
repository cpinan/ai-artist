# Image tools: `scripts/assets.py`

`uv run scripts/assets.py <command> <input> -o <output>`. Input is a file or a folder. Sources are never changed, and
existing output is never overwritten. `--help` lists every option.

| Command | Does | Notes |
|---|---|---|
| `report` | duplicates, mirrored twins, wasted canvas, oversized images, video memory | run first on any folder |
| `cutout` | removes a flat background and its tint from the edges, keeps smooth edges | `--tol` 24; `--holes 40` clears gaps such as between legs |
| `cutout --soft` | the same, and keeps see-through parts of any width: hair, glass, smoke | green or magenta background only |
| `cutout --glow` | brightness becomes opacity | fire, magic, light painted on black |
| `cutout --ai` | removes any background | see below |
| `split` | cuts an uneven sheet, such as one from an AI, into single sprites | `--gap` joins loose parts |
| `slice` | cuts an even sheet | `--cell 32x32` |
| `resize` | smooth without dark edges | `--pixel` for pixel art: whole steps only |
| `canvas` | one canvas for all frames | `--keep` when the movement between frames matters |
| `sheet` | even grid and Godot `SpriteFrames` | frames need one size: `canvas` first |
| `atlas` | tight atlas and Godot `AtlasTexture` files | padding 2 and extrude 1 are built in |
| `gif` | preview of an animation | `--zoom 4` for pixel art |
| `compress` | PNG without any change to the pixels; `.glb` too | `--colours 128` or `--webp 85` are lossy |
| `game` | cutout, resize, canvas or atlas, compress in one go | `--anim walk` for frames |

## Choosing

- Flat background: `cutout`. It refuses if the border is not one colour. Ask generators for flat `#ff00ff`, or
  `#00ff00` when the subject is pink or purple.
- Hair, glass or smoke: `--soft`. Green gives better opacity than magenta. Not for a subject in the background colour.
- Photo or painted background: `cutout --ai`. It uses rembg (MIT) in a temporary environment. The default model
  `isnet-general-use` downloads once, about 170 MB; `--model u2netp` is 4 MB and rougher; `isnet-anime` suits drawn
  characters. Do not use `bria-rmbg`: its licence forbids commercial use. View every result.
- Pixel art: `pixel_post.py`, not `cutout`. Pixel art needs hard edges and a fixed palette.
- After a lossy step, compare at game size. `LOOK AT IT` marks results that differ clearly from the source.

## What compression changes

A smaller PNG makes the download smaller, not the video memory: that depends on width and height. To save memory,
resize, or set the import mode to VRAM Compressed in Godot for large 3D textures. Do not use that mode on pixel art.
Godot imports PNG and WebP into its own format, so lossless PNG squeezing mainly helps the repository and web pages.

Libraries, fetched by `uv` into its own cache: Pillow (MIT-CMU), NumPy and SciPy (BSD), pyoxipng (MIT).
