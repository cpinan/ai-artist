# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Newest first.

## [1.2.1] - 2026-12-25

### Fixed
- `study.py` crashed on very thin figures, such as a spear two pixels wide.

## [1.2.0] - 2026-12-25

### Added
- `neon3d.py`: neon-toy 3D sets from a spec: ship, tunnel and road kit, barrier, mine, truck, pickups, planets, station, props. One palette material for each model, joints in `kit.json`.
- `neon3d.py` kinds `police` (patrol ship with a siren that can light one side) and `toll` (toll gate; the arm opens, or comes as its own model).
- README and guide: the prompt and picture of the police ship and toll gate.
- `neon2d.py`: matching HUD plates (also empty) and light effects. `board.py`: one page that shows a finished set.
- `readable.py`: contrast with the background, squint and colour-blind views, look-alikes, flashes a second.
- `references/best-practices.md` with sources, `references/neon-toy.md`, and eight more looks in `styles.md`.
- `game-design-review`: reviews a game's art, animation, effects, game feel and interface against its own style, and writes a ranked report. Comes with the `game-design-reviewer` agent and the `/game-design-review` command. `setup.sh` does not link them yet.

## [1.1.6] - 2026-12-23

### Added
- `dog3d.py`: an animated 3D dog from a small spec file, with any coat. Realistic (fur, 2K maps, 37 bones, 4 clips) or `--retro` (about 800 triangles).
- `references/creatures.md`: the spec, how to make other animals, and the faults to avoid.

### Changed
- Rule: assets and their previews show only the asset, on a transparent background, unless a scene is asked for.

## [1.1.5] - 2026-12-23

### Changed
- `character.py --vivid`: grey metal becomes blue steel, at most 5 tones of one hue, small accent colours stay, and dark figures get lighter.

## [1.1.4] - 2026-12-23

### Added
- `character.py --anims FILE`: a body without clips takes them from another model with the same skeleton. `--double` gives twice the frames, for HD.
- `references/style-profiles.md`: frame counts and movement for each animation, measured on nine professional sprite packs, and a voxel profile.
- `check.py` warns about a bright pink or green patch at the outline.
- `character.py --vivid`: strong contrast, clear tones and coloured shadows for pixel characters made from 3D models.

### Changed
- `character.py` makes 8 frames for idle, attack and death and 4 for hit; before, it made 4, 6, 6 and 3.

### Fixed
- `paint.py` left a pink glow beside shiny subjects. It now clears it.
- `character.py` shows the reason when Blender stops, not Blender's own log lines.

## [1.1.3] - 2026-12-23

### Added
- README: "Match a style", with a tested example of a style learned from three pictures, and a table of what works with each install.
- Rules for teaching a painted style: no colour names in the style, no other character as reference, longer subjects, two takes for shiny things.

## [1.1.2] - 2026-12-23

### Added
- `references/style-profiles.md`: twelve art styles and ten menu styles in words and numbers, so the skill can match a style without the library.
- `library.py fetch --only PACK`: one pack of a few MB in place of 2 GB.
- A way to teach a style from your own pictures and keep it for all projects.

### Fixed
- `setup.sh --all` now also makes the style example sheets. Before, the skill pointed to a file that new users did not have.

## [1.1.1] - 2026-12-23

### Added
- README: each idea with its author and the place where it is used.
- `THIRD_PARTY_NOTICES.md`: the licence text for adapted rules.

## [1.1.0] - 2026-12-23

### Added
- MIT licence.
- Install as a Claude Code plugin: `/plugin marketplace add cpinan/ai-artist`, then `/plugin install ai-artist@cpinan`.
- Automatic tests on a clean Mac: `setup.sh --basic` and `selftest.sh` run on every push. `setup.sh --all` can be started by hand.
- `publish.py release` refuses a commit when the versions in the plugin, the guide and this file differ.

### Fixed
- `git clone` uses HTTPS, so it needs no SSH key.
- Guide: no links to the author's own folders. Library links work from any folder, and a note replaces the pictures when the library is missing.
- `library.py`, `style_profiles.py`, `sounds.py` and `master_loop.py` say what to install when a library, `ffmpeg` or `oggenc` is missing.

### Changed
- Prompt pack: fewer sends. Prompt 1 goes into a ChatGPT Project once, and faulty images are merged into one FIX prompt
  per character and one for the rest. The Project setup is not tested in ChatGPT yet.
- Prompt pack for ChatGPT: short labelled lines, lettered attachments with a job, a "do not redesign" rule, row and column for every
  cell, one definite background for sheets, and `EDIT:` messages for small faults. The new wording is not tested in ChatGPT yet.
- **One script sets up everything:** `setup.sh` replaces `install.sh`. It installs the tools, libraries and painting model, links the skill
  and runs the tests. Options: `--all`, `--basic`, `--links`, `--godot`, `--dry-run`, `--remove`.
- **Godot is optional.** `check.py` no longer starts it by default: add `--godot` or `--demo`. The skill works and judges in Blender and
  with GIFs, and tests in Godot only at the end, when you ask or when the project is a Godot game.
- `ai-artist-pack`: after the approved base, everything else is ordered in a few long catalog prompts, one per main character,
  one for the world and one for the interface. Faulty images go into their own FIX prompt. Catalogs of more than 6 images are
  not tested with an external AI yet.
- `ai-artist-pack`: the pack script attaches needed images by itself, warns about mixed characters and stops on repeated poses.

### Added
- Example `spider_cat`: one prompt, three painted versions to choose from.
- README: every prompt by topic, and every command with an example. A self-test checks that the named tools and options exist.
- **HD painting:** `paint.py hd` paints a chosen small picture again at 1536 px (wide: 1920). `--paint` sets the painting size.
- `paint.py make --kind effect`: fire, magic and light with soft edges.
- `assets.py cutout --soft` for hair, glass and smoke, and `--glow` for light on black.
- `check.py --hd` refuses stretched pictures. `check.py` also warns about green or magenta edges.
- HD rules in the art bible template, a self-test for all of this, and the example `fox_knight`.
- README: a Thanks section with every pack, tool, guide and repository used or studied.
- Example `yoyo_kid`: a low-poly character with a skeleton and three clips, with source, prompt and a script that measures foot sliding.
- `selftest.sh` tests the pack script, with good and faulty tables.

### Fixed
- `pixel_post.py`, `tileset_forge.py`, `iso_forge.py`, `atlas_pack.py`, `preview.py` and `procgen_sprite.py` run with plain `uv run`.
  Before, they stopped with "No module named numpy" or "PIL".
- `paint.py` no longer stretches small paintings when `--size` is larger than what was painted. It says so instead.
- Cut-outs keep no green or magenta rim, and small background holes are cleared.
- Dark metal is no longer removed as if it were a shadow, when the painted background is a dull green.
- `ai-artist-pack`: the pack script stops when a sheet is `DONE` but one of its keys is not. Before, that `REDO` was lost without a
  message. It also stops at more than 6 images in a BASE prompt, and catalogs no longer forbid copying an image that they name.
- The guide describes the BASE, CATALOG and FIX stages.
- `sprite-forge` no longer contradicts `ai-artist-pack` about sheets, calls itself the entry point or describes the old prompts.

## [1.0.2] - 2026-12-22

### Fixed
- **Autotiles now work in Godot.** `tileset_forge.py --autotile ... --godot` writes the peering bits, the cell size and the right
  terrain mode. Before, Godot chose random tiles. Make old sets again to repair them.
- `check.py` no longer reports false Godot errors for every `.glb`.
- `iso_forge.py --check` now exits with 1 when a tile has gaps, overlaps or the wrong size.

### Added
- `check.py` finds feet that leave the ground line, loops that jump, two pixel sizes in one picture, blurred pixel art (`--pixel`) and
  models with more than 8 surfaces (`--surfaces`). It warns about missing tangents and a badly placed origin.
- `--autotile` with `--variants 4` adds more versions of the full tile, and Godot mixes them in.
- `selftest.sh` also tests tilesets, isometric tiles, sheets, atlases, 3D props and characters, and checks that broken assets are refused.

### Changed
- `check.py` separates FAIL (exit 1) from WARN (exit 0). Tiles from `--dir` no longer get a terrain, because it had no peering bits.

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
