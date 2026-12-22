# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Newest first.

## [1.0.1] - 2026-12-22

### Added
- Example: black dragon boss in 16-bit pixel art with idle, walk and fly. Includes the sheet, Godot files, source code and the
  prompt. Its `dragon.py` shows how to turn an `ink.py` drawing into pixel art with fixed colour ramps.

## [1.0.0] - 2026-12-22

First version in its own repository. Before this, the skill and the skills it depends on were in separate folders of a private
backup. The history of that work stays there.

### Added
- `install.sh`: links the skill into Claude Code, and `--remove` takes the links away. It never replaces a file.
- `selftest.sh`: makes small real assets with the main tools and checks them.
- This changelog, and a README with installation, tutorial and examples.
- **Library:** 282 packs of CC0 art and 12 packs of sounds, sorted by category, style and theme, with search and previews.
- **Characters:** sprite sheets from rigged 3D models, in 1, 4 or 8 directions, pixel or smooth.
- **Painting:** offline image model for items, creatures, backgrounds and textures.
- **Drawing by code:** inked characters, painted rooms and props, vector scenes and UI, toon and glossy 3D models.
- **Sets from a short spec:** `world_set.py` makes 18 matching pictures.
- **Sound:** 46 effects, 7 ambiences and music in 9 moods.
- **Image tools:** background removal, split, slice, resize, sheets, atlases, GIFs, compression.
- **Checks:** `check.py` (faults, and a real load in Godot), `look.py`, `art_set_score.py`.
- **Prompt help:** `/ai-artist-prompt` turns a rough idea into three prompts.
- **Guide:** a web page with every feature, playable examples and full prompts. It now also covers installation, checking assets
  and running the tools by hand.
- README gallery: 11 results with their prompts.

### Changed
- All parts find each other by relative path, so the repository works from any folder.
- `doctor.sh` separates needed tools from optional ones and fails when a needed one is missing.
- `ai-artist-pack` puts setup in one prompt and orders many images per prompt, so a game needs about ten prompts, not 150. Its
  example game is invented.

### Fixed
- `art_set_score.py --help` crashed.
- `/ai-artist-prompt` existed only on the author's computer. It is now part of the repository.
