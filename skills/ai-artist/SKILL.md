---
name: ai-artist
description: "Make or find game art and sound, 2D and 3D: animated characters, sprite sheets, painted art, tiles, models, VFX, textures, sounds, music. Use for any game asset, or on a BLOCKED reply."
---

# AI Artist

Lock the style, pick one route, make the asset, check it. Relative paths start at this skill's folder.
`ART` below means the folder that holds this skill's real folder: `cd -P "${CLAUDE_SKILL_DIR}/.." && pwd`.

If the user asks how to use this skill, run `open guide/index.html` from this folder and answer in short.

## 1. Lock the style

1. Read `art/ART_BIBLE.md` in the project. If it is missing, create it from
   `ART/sprite-forge/references/art-bible-template.md` and get the user to accept it.
   For 3D add `ART/ai-artist-pack/references/3d-bible-sections.md`.
2. Look at the references: `art/references/` in the project, then `~/Documents/ArtReferences/`.
   Run `uv run scripts/refs.py scan <folder>` and view the sheets in `_sheets/`.
   `references.csv` decides what each file may be used for; see `references/references-and-library.md`.
3. If the user names a look but has no bible, use `references/styles.md` to turn it into rules.

## 2. Reuse before making

The shared CC0 library is `~/Documents/ArtReferences/library/` (282 packs). Search it, view the hits, and
offer a match before generating anything:

    uv run scripts/library.py find "door" --cat 3d --style low-poly --theme medieval

Each hit prints a `look:` picture of the whole pack: view it before choosing. `LIBRARY.md` lists all categories,
styles and themes; `previews/` has one sheet per category. Browse `by-category/`, `by-style/` or `by-theme/`. Copy files into the project and
record the pack, author and licence in the project's asset index. Never edit files inside `library/`.

**No library on this computer?** Everything still works, but matching a style is harder. Use `references/style-profiles.md`, which has the
look and the numbers of every style. Then offer the user, once, the one small pack it names for the chosen style:
`uv run scripts/library.py fetch --only PACK`. An animated character needs a rigged model: `kaykit-adventurers` is 5 MB. Say in the
report that the style was matched from the description, if no picture was available.

## 3. Learn the style

When nothing fits and the asset must be made:

1. Look in `~/Documents/ArtReferences/my-styles/` for a style the user taught you. Otherwise choose the nearest one in
   `references/style-profiles.md`, and view its example sheet in `library/styles/` if it exists.
2. Use its measured numbers as the target: size, colours per sprite, edge, outline, triangles, materials.
3. `find` 3 to 5 pieces of the same kind in that style and view them. Note proportions, detail and shading.
4. Put those numbers in the prompt, the script or the Blender model. CC0 pieces may be attached to an
   external AI as style references; `mood` files may not.
5. Compare the result with the same pieces side by side, and measure it against the numbers.

This is guidance by example. No model is trained, so state what was matched, not that the style was learned.

## 4. Pick the route

| Need | Route |
|---|---|
| A rough idea, prompt suggestions, or "improve my prompt" | `references/prompt-help.md`: suggest prompts, make nothing yet |
| Animated character or enemy, sprite sheet from a rigged model | `scripts/character.py`; see `references/create.md` |
| Large HD painting | `scripts/paint.py`, then its `hd` command, then `scripts/check.py --hd`; see `references/create.md` |
| Painted item, creature, icon, portrait, background, texture | `scripts/paint.py`; see `references/create.md` |
| Inked cartoon character with one exact design in many poses, no image model | `scripts/ink.py`, checked with `scripts/art_compare.py`; see `references/ink.md` |
| Painted cartoon places: tiles, doors, windows, props, UI, icons, fire, lit scene, no image model | `scripts/world_set.py` with a short spec; other props with `scripts/inkworld.py`; see `references/inkworld.md` |
| 3D dog with any coat, realistic with fur or late-1990s low-poly, animated; another four-legged animal | `scripts/dog3d.py`; see `references/creatures.md` |
| Glossy 3D ships, vehicles, stations, props with drawn textures; matching supplied .glb models | `scripts/pbr3d.py`, `scripts/model_score.py`; see `references/pbr3d.md` |
| Clean outlined scene in layers, UI kit, sign, logo, robots, toon 3D models, no image model | `scripts/vec.py`, `scripts/toon3d.py`; see `references/vector.md` |
| Neon arcade look: chunky dark 3D with glowing lines, ships, tunnels, road kits, barriers, planets, stations; matching HUD and light effects | `scripts/neon3d.py`, `scripts/neon2d.py`; see `references/neon-toy.md` |
| One page that shows a finished set, like a studio asset sheet | `scripts/board.py` (`example` prints a layout) |
| Movement for one still picture | `scripts/animate.py`; see `references/create.md` |
| Placeholder or geometric sprite, 2D set, UI | read `ART/sprite-forge/SKILL.md` |
| The user wants prompts for their own external AI | read `ART/ai-artist-pack/SKILL.md` (prompts for an external AI) |
| The external AI replied `BLOCKED:` | same file, section on `BLOCKED:` |
| Remove a background, split or slice a sheet, resize, sprite sheet, atlas, GIF, compress | `scripts/assets.py`; see `references/image-tools.md` |
| Pixel art clean-up: fixed palette, outline, hard edges | read `ART/pixel-post/SKILL.md` |
| Several animations in one sheet, tilesets, isometric maths | read `ART/sprite-atlas`, `ART/tileset-forge`, `ART/iso-forge` (each `SKILL.md`) |
| 3D model, 3D to sprites, smaller meshes | `references/3d.md` |
| Particles, spells, hits | `references/vfx-and-materials.md` |
| Surface textures | `references/vfx-and-materials.md` |
| Sound effects, music, voices | `references/sounds.md` |
| Shaders, lighting, tilemaps, UI, game feel, engine import | `references/gamedev-skills.md` |
| Dungeon layout, terrain, voxels, navigation | `references/worlds.md` |
| Which generator, add-on or asset site is allowed | `references/sources-and-licences.md` |

Make the asset, not a plan for it. A request such as "an enemy with sounds" ends with files in the project: sheet,
scene, sounds and licence lines. `bash scripts/doctor.sh` lists the tools that are present, and prints the setup command for the rest.

## 5. Check before saying done

1. `uv run scripts/check.py <dir>`: cut-off art, magenta, seams, feet and loops, models. Add `--pixel` for pixel art. FAIL: repair it. WARN: look at it.
   **Work and judge without a game engine:** Blender pictures for 3D, GIFs for sprites. Not everyone has Godot. Run it (`--godot`, or
   `--demo demo.gif`) only as the last step, and only when the user asks for it or the project is a Godot game. Pixel art also: `uv run ART/sprite-forge/scripts/verify_assets.py <dir>`.
2. Look once at `uv run scripts/look.py sheet <dir>`, and at one piece at game size on the game's background colour.
3. Things the player must notice: `uv run scripts/readable.py look <dir> --back <colour or level picture> --height <px in the game> -o read.png`.
   Flashing effects: `readable.py flash`. Before starting a set read `references/best-practices.md`: outline, contrast, effects, kits, cost.
4. 3D: `references/3d.md`. Sound: `references/sounds.md`.
5. Every shipped file has a source, author and licence in the asset index.
6. Report what was checked and what was not.

## Spend little

Read `references/workflow.md` before practising on references, making a set of more than three assets, or changing this skill.
In short: spec before code, `look.py` instead of a new picture script, numbers before pictures, at most three rounds.

## Hard rules

- `mood` references are only looked at. Never trace them, ship them or give them to a generator.
- Never copy a commercial game's art. Take the mood, not the drawing.
- **Only the asset, no surroundings.** Models, sprites and their preview pictures have a transparent background, with no floor, sky or shadow
  (Blender: `film_transparent = True`), unless the user asks for a scene.
- Never overwrite source art. Write to `art/generated/`.
- Installing an add-on or a model needs the user's yes, with its licence and size.
