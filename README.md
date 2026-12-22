# AI Artist

A Claude Code skill that finds, makes and checks game art and sound, in 2D and 3D. You ask in plain words. It writes finished
files to your project: sprites, sheets, Godot scenes, sounds and their licence lines.

![Painted room made from a short spec](skills/ai-artist/guide/examples/kitchen/preview_scene.jpg)

| Animated knight | Animated goblin | Vector scene | 3D models |
|---|---|---|---|
| ![Pixel art knight walking](skills/ai-artist/guide/examples/characters/knight_pixel_4_directions/walk.gif) | ![Goblin attacking](skills/ai-artist/guide/img/goblin.gif) | ![Toon robot scene in layers](skills/ai-artist/guide/examples/vector/scene.gif) | ![Glossy 3D ships](skills/ai-artist/guide/examples/pbr/models.jpg) |

**Contents:** [Install](#install) · [First use](#first-use) · [Tutorial](#tutorial) · [Examples](#examples) ·
[Your own references](#your-own-references) · [Without Claude](#without-claude) · [Limits](#limits) · [Licences](#licences)

## Install

You need [Claude Code](https://code.claude.com/docs), macOS, and [Homebrew](https://brew.sh). Other systems are not tested.

```bash
brew install uv ffmpeg vorbis-tools
git clone git@github.com:cpinan/ai-artist.git ~/Documents/ai-artist
cd ~/Documents/ai-artist
bash install.sh
bash selftest.sh
```

`install.sh` only makes links in `~/.claude`. It downloads nothing and does not replace existing files. It ends with a list of
the tools it found. `selftest.sh` makes a few small assets and checks them. The first run is slower, because `uv` downloads
Python packages.

Another folder works too, but then the library previews in the guide page do not load.

### Optional parts

Install only what you need. `bash skills/ai-artist/scripts/doctor.sh` shows what is missing.

| For | Command | Size |
|---|---|---|
| Animated characters, 3D | `brew install --cask blender` | |
| Loading test and demo GIFs | Install [Godot 4](https://godotengine.org/download), or set `GODOT_BIN` | |
| Art library, free to use (CC0) | `uv run skills/ai-artist/scripts/library.py fetch` | about 2 GB |
| Sound library, free to use (CC0) | `uv run skills/ai-artist/scripts/sounds.py fetch` | about 160 MB |
| Painted art on your Mac (Apple Silicon) | `uv run skills/ai-artist/scripts/paint.py setup` | 4.6 GB |
| Pixel effects | `git clone https://github.com/patch-gg/pixelfx ~/Skills/pixelfx` and Node 18+ | |

The libraries go to `~/Documents/ArtReferences/`.

### Update and remove

```bash
cd ~/Documents/ai-artist && git pull
bash install.sh --remove      # removes the links; your folder and libraries stay
```

## First use

1. Open a terminal in your game's folder and run `claude`.
2. Type `/ai-artist` and what you need.
3. In a new game it first writes `art/ART_BIBLE.md` (sizes, colours, outline, light). Read it and correct it. All later art
   follows it.

No clear idea yet? `/ai-artist-prompt a scary forest enemy` gives three better prompts and makes nothing until you choose.

The full guide has every feature, with examples to play and copy:

```bash
open ~/Documents/ai-artist/skills/ai-artist/guide/index.html
```

## Tutorial

A small dungeon room, from nothing to a game-ready folder. Run it in an empty folder. Only steps 3 and 6 need optional parts.

**1. Lock the style**

```
/ai-artist set up the art style for a top-down dungeon game: painted cartoon, thick dark outlines, warm light
```

Check the colours in `art/ART_BIBLE.md` and accept them.

**2. Make the room**

```
/ai-artist make a painted cartoon set for a frozen dwarf mine: motifs diamond and flame, ice-blue stone, copper metal.
Pieces: door, crate, chest, brazier with fire, floor and wall tiles, icons
```

This uses code only, no image model. Ask for changes in plain words: "darker stone", "swap the diamond for a star".

**3. Add a hero** (needs Blender and the art library)

```
/ai-artist make an animated knight from the library, pixel art 32 px high, 4 directions, for Godot
```

You get one sprite sheet, a Godot scene, and a GIF for each animation.

**4. Add sounds**

```
/ai-artist make sounds for this game: 3 footsteps on stone, chest opening, sword hit, coin, and a looping dungeon track
```

Listen to them. Claude cannot hear, it only measures volume, length and loops.

**5. Make a map**

```
/ai-artist make a dungeon layout with seed 7 and save it as JSON for my tilemap
```

**6. Check everything** (the loading test needs Godot)

```
/ai-artist check all the assets in this game and show them in a Godot demo
```

It reports cut-off art, leftover background colour, tile seams, broken frames and files that Godot cannot load.

## Examples

| You want | Ask |
|---|---|
| Find before making | `/ai-artist find low-poly medieval doors in the library` |
| Painted enemy | `/ai-artist paint a goblin with green skin and a brown vest, 3 versions` |
| Same enemy, new pose | `/ai-artist show this goblin swinging its club: art/generated/goblin.png` |
| Movement for one picture | `/ai-artist animate this potion: idle and appear` |
| Interface | `/ai-artist make a clean outlined UI kit: panel, 4 button states, health bar, 8 icons` |
| 3D props | `/ai-artist make 5 low-poly space crates as .glb, under 800 triangles each` |
| Isometric | `/ai-artist turn this 3D house into isometric sprites, 4 views` |
| Clean up a sheet | `/ai-artist remove the background, split this sheet and pack it for Godot: sheet.png` |
| Smaller files | `/ai-artist compress all images in art/ without visible loss` |
| Prompts for another AI | `/ai-artist write a prompt pack for my image AI from my art bible` |

A good request names the **subject, style, size, colours, view, number and engine**.

## Your own references

1. Put pictures or models in `art/references/` in your game.
2. Say how each may be used: `mood` (only look), `input` (may guide a generator) or `ship` (may go in the game).
3. Ask: `/ai-artist study art/references and make a barrel, a crate and a sign in that style`

It measures line width, colours and shading, then compares its result with your pictures. No model is trained. To add free asset
packs to the library, put the zip in `~/Documents/ArtReferences/inbox/` and ask `/ai-artist add the packs in my inbox`.

## Without Claude

Every tool also runs by hand. `--help` explains most of them.

```bash
A=~/Documents/ai-artist/skills/ai-artist/scripts
uv run $A/world_set.py example > spec.json              # change colours, motifs and icons in this file
uv run $A/world_set.py spec.json -o sprites/
uv run $A/check.py sprites/ --demo demo.gif             # without Godot: --no-godot
uv run $A/look.py sheet sprites/ -o overview.png
python3 $A/dungeon.py --seed 7 --out map
uv run ~/Documents/ai-artist/skills/audio-forge/scripts/make_sound.py coin jump hurt --out sounds
```

## What is inside

| Folder | Job |
|---|---|
| `skills/ai-artist` | The main skill: chooses the route, draws, checks. Also the guide page |
| `skills/audio-forge` | Sounds and music: make, master, check |
| `skills/sprite-forge` | Art bible template, sprite checks |
| `skills/ai-artist-pack` | Prompt packs for an external image AI, and what to do when it answers `BLOCKED:` |
| `skills/pixel-post`, `sprite-atlas`, `tileset-forge`, `iso-forge` | Pixel clean-up, atlases, tilesets, isometric maths |
| `skills/ai-gen` | Images through your own ComfyUI server |
| `commands` | `/ai-artist-prompt` |

Only `ai-artist` and `audio-forge` are linked into Claude Code. `ai-artist` reads the others when it needs them.

For work on this repository: `python3 skills/ai-artist/scripts/publish.py release -m "message"` runs the checks and commits. It
never pushes. It is the author's tool and expects `~/Documents/ArtReferences/`.

## Limits

- Claude cannot hear. Listen to every sound yourself.
- Animals, voices and crowds sound poor when made by code. Use the sound library.
- Smooth walking needs a rigged 3D model. A single picture moves as one piece.
- Characters drawn by code are simpler than hand-painted ones, above all hands, faces and hair.
- `world_set.py` changes colours, motifs and layout. Its prop shapes stay the same.
- Painted art can add wrong details, such as an extra weapon or fake letters. Look at each picture.
- Stores such as Steam ask about AI-made art. `AI_SOURCES.md` records the prompts.
- Ready-made game files target Godot 4. PNG, JSON, WAV, OGG and GLB files work elsewhere.

## Problems

| Problem | Fix |
|---|---|
| `/ai-artist` is unknown | Run `bash install.sh`, then start a new Claude Code session |
| `EXISTS` during install | You already have a file with that name. Move it away and run it again |
| A route does not work | `bash skills/ai-artist/scripts/doctor.sh` shows the missing tool |
| `selftest.sh` fails | It prints the folder with the log files |
| Colours look wrong | Name each colour in the request, or put them in `art/ART_BIBLE.md` |

## Licences

This repository is private and has no licence for reuse yet. Fonts in `skills/ai-artist/fonts` are under the SIL Open Font
License 1.1. The library packs are CC0. The image model FLUX.2 klein 4B is Apache-2.0. Details:
[sources and licences](skills/ai-artist/references/sources-and-licences.md). Read a pack's licence again before you release.

Changes: [CHANGELOG.md](CHANGELOG.md)
