# Generators and licences

Checked December 2026. Read the licence again before a release.

| Tool | Makes | Licence and limits | Here |
|---|---|---|---|
| External AI through `ai-artist-pack` | images, some 3D | that service's terms | ready |
| Blender scripts | models, renders | output is yours | ready |
| Material Maker, pixelfx, gltfpack | textures, effects, smaller meshes | MIT | installed |
| `paint.py`: FLUX.2 klein 4B through mflux | images, edits of images | model Apache-2.0, mflux MIT; offline, 4.6 GB in `~/.local/share/ai-artist` | installed |
| ComfyUI or other FLUX models | images | differs per model; check commercial use | not installed |
| TRELLIS.2 | 3D from an image | MIT; officially Linux and a 24 GB NVIDIA card | not installed |
| AssetFurnace (`Bingeljell/image-to-3dlab`) | images and 3D on Apple Silicon | Apache-2.0; claims 15-35 min per model on 32 GB; not tested; large download | ask first |
| Hunyuan3D | 3D from an image | not licensed in the EU, UK and South Korea | avoid for worldwide games |

Never pipe an installer into a shell. Download it, read it, then run it.

Asset licences: CC0 needs no credit. CC-BY needs credit in the game. CC-BY-SA and GPL art can affect your own files:
ask first. "Free" with no licence text means `mood` only.

## Fonts in `fonts/`

Anton, Russo One and Chakra Petch, from Google Fonts, SIL Open Font License 1.1. Free in commercial games. When a game ships
the font file, ship its `OFL-*.txt` too. Pictures made with the font need nothing.
