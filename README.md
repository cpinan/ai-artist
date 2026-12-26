# AI Artist

A Claude Code skill that finds, makes and checks game art and sound, in 2D and 3D. You ask in plain words. It writes finished
files to your project: sprites, sheets, 3D models, sounds and their licence lines. It works with any engine. For Godot games it also
writes ready scenes.

![Painted room made from a short spec](skills/ai-artist/guide/examples/kitchen/preview_scene.jpg)

| Animated knight | Animated goblin | Vector scene | 3D models |
|---|---|---|---|
| ![Pixel art knight walking](skills/ai-artist/guide/examples/characters/knight_pixel_4_directions/walk.gif) | ![Goblin attacking](skills/ai-artist/guide/img/goblin.gif) | ![Toon robot scene in layers](skills/ai-artist/guide/examples/vector/scene.gif) | ![Glossy 3D ships](skills/ai-artist/guide/examples/pbr/models.jpg) |

**Contents:** [Install](#install) · [First use](#first-use) · [Tutorial](#tutorial) · [All prompts](#all-prompts) · [All commands](#all-commands) · [Gallery](#gallery) ·
[Match a style](#match-a-style) · [Your own references](#your-own-references) · [What is inside](#what-is-inside) · [Limits](#limits) · [Thanks](#thanks) · [Licences](#licences)

## Install

You need [Claude Code](https://code.claude.com/docs), macOS, and [Homebrew](https://brew.sh). Other systems are not tested.

```bash
git clone https://github.com/cpinan/ai-artist.git ~/Documents/ai-artist
bash ~/Documents/ai-artist/setup.sh
```

`setup.sh` does everything: it shows what is missing with sizes, asks if you want all of it or only the basic tools, installs it, links
the skill into Claude Code and tests it. It replaces no existing file. If something stops, run it again: it continues.

| Command | What you get |
|---|---|
| `bash setup.sh --all` | everything below, without questions, about 8 GB |
| `bash setup.sh --basic` | drawing by code, image tools, sounds |
| `bash setup.sh --links` | only the links into Claude Code, no downloads |
| `bash setup.sh --godot` | Godot 4 too. **Not needed:** only for Godot games |
| `bash setup.sh --dry-run` | a list of what would happen |

Everything means: Blender (3D, animated characters), a free art library (2 GB, CC0), a free sound library (160 MB, CC0), a model that
paints on your Mac (4.6 GB, Apple Silicon only), pixel effects, Material Maker, gltfpack and guides. The libraries go to
`~/Documents/ArtReferences/`.

Another folder works too.

**What works with which install**

| You want | `--basic` | `--all` |
|---|---|---|
| Tiles, props, icons, pixel art and scenes drawn by code; sounds and music made by code | yes | yes |
| Interface kits and layered vector scenes (`vec.py`, needs Google Chrome, which `setup.sh` does not install) | yes | yes |
| 3D models, animated characters | no, needs Blender | yes |
| Painted art | no | yes, Apple Silicon only |
| Ready-made art and sounds | [single small packs](#match-a-style) | 280 art packs, 12 sound packs |

### Or install it as a plugin

In Claude Code:

```
/plugin marketplace add cpinan/ai-artist
/plugin install ai-artist@cpinan
```

The plugin brings the skill, not the tools it uses. Ask `/ai-artist:ai-artist run doctor.sh and install the basic tools`. In a plugin the
commands are `/ai-artist:ai-artist` and `/ai-artist:ai-artist-prompt`. Choose one way to install: with both, you get the skill twice.
To update: `/plugin marketplace update cpinan`, then `claude plugin update ai-artist@cpinan` in a terminal.

### Update and remove

```bash
cd ~/Documents/ai-artist && git pull && bash setup.sh
bash setup.sh --remove      # removes the links; tools, libraries and your folder stay
```

## First use

1. Open a terminal in your game's folder and run `claude`.
2. Type `/ai-artist` and what you need.
3. In a new game it first writes `art/ART_BIBLE.md` (sizes, colours, outline, light). Read it and correct it. All later art
   follows it.

No clear idea yet? `/ai-artist-prompt a scary forest enemy` gives three better prompts and makes nothing until you choose.

### Read the guide

The guide is a web page with every feature, 72 sounds to play, animations to switch, and copy buttons on all prompts.
GitHub shows only its source, so open it from your copy:

```bash
open ~/Documents/ai-artist/skills/ai-artist/guide/index.html
```

![The guide page](docs/screenshots/guide.jpg)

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

**6. Check everything**

```
/ai-artist check all the assets in this game and show me what is wrong
```

It reports cut-off art, leftover background colour, tile seams, broken frames and faulty models. With Godot installed, add "and show them in a Godot demo".

## All prompts

Type these in Claude Code. Change the words to fit your game. Open a topic to see its prompts.

| Command | What it does |
|---|---|
| `/ai-artist <request>` | makes, finds, cleans or checks art and sound |
| `/ai-artist-prompt <idea>` | turns a rough idea into 3 ready prompts, and makes nothing until you pick one |
| `/ai-artist-prompt` | suggests 5 ideas for the game in this folder |
| `/audio-forge <request>` | only sounds and music |

You can also ask in plain words, without a command: "make a coin sound" works too.

**A good request** names the subject, a colour for each part, style, view, size, movement and what to avoid:

```
/ai-artist make <subject with 2 or 3 clear features>. Colours: <part: colour, part: colour>. Style: <visible words: outline, shading, light>.
View: <side, facing right | from above | isometric>. Size: <pixels or metres>. Animations: <idle 8, walk 8 frames>. Avoid: <text, shadow>.
```

Say what you can see. "Epic" and "AAA" tell the tool nothing; "worn steel, warm rim light, short fur" does. Words with two meanings go wrong:
"tuxedo cat in a suit" gave a cat in a business jacket. "Black and white cat, skin-tight hero bodysuit" worked.

<details><summary><b>Start and plan</b></summary>

| You want | Prompt |
|---|---|
| Lock the style | `/ai-artist set up the art style for this game: top-down pixel art, 16x16, cosy farm. Show me library packs that fit` |
| Improve an idea | `/ai-artist-prompt a fire dragon boss for my platformer` |
| Improve a prompt | `/ai-artist-prompt improve this: paint a cool sword, epic, HD` |
| Everything for a level | `/ai-artist make the art and sounds for level 1: hero, 2 enemies, 5 items, background, tiles, sounds and music` |
| Placeholders | `/ai-artist make placeholder sprites for player, enemy, coin and door, 32x32` |

</details>
<details><summary><b>Characters and animation</b></summary>

| You want | Prompt |
|---|---|
| Animated character | `/ai-artist make an animated knight from the library, pixel art 32 px high, 4 directions, idle, walk, attack` |
| Smooth, not pixel art | `/ai-artist make an animated skeleton from the library, smooth style, side view, 110 px high, dark outline` |
| Team colours | `/ai-artist make a blue and a red version of this knight sheet` |
| Boss drawn by code | `/ai-artist make a stone golem boss sprite sheet with ink.py, then pixel art: 16-bit brawler style, 15 colours, side view, 100 px high, idle, walk and punch. Show me the standing pose first` |
| Animate one picture | `/ai-artist animate goblin.png: idle, walk, attack, hurt, death` |
| Coin, item, ghost | `/ai-artist animate coin.png: spin and appear` |
| New pose | `/ai-artist change goblin.png: swinging the club forward` |

</details>
<details><summary><b>Painted and HD art</b></summary>

| You want | Prompt |
|---|---|
| Creature, 3 versions | `/ai-artist paint a goblin with green skin and a brown vest, 3 versions to choose from` |
| **Large HD picture** | `/ai-artist make an HD owl mage, hand-painted, violet robe with silver stars, oak staff, side view facing right, transparent: 3 small versions first, then paint my choice again in HD` |
| Make a chosen picture HD | `/ai-artist paint art/generated/owl_2.png again in HD, same design` |
| Fire, magic, light | `/ai-artist paint a fire burst and a healing glow as effects with soft edges` |
| Items in one style | `/ai-artist paint an iron sword and a wooden shield in the style of art/generated/goblin.png` |
| Icons | `/ai-artist paint 6 ability icons: fire, ice, heal, shield, speed, poison` |
| Portrait | `/ai-artist paint a dialogue portrait of an old wizard with a white beard and blue hat` |
| Building | `/ai-artist paint an isometric blacksmith house with a red roof, transparent` |
| Background | `/ai-artist paint a wide forest background at sunset, with empty space in the middle` |
| Texture without seams | `/ai-artist paint a mossy cobblestone texture that tiles, 512 px` |

Needs the painting model (`setup.sh --all`).

</details>
<details><summary><b>Places, tiles and interface</b></summary>

| You want | Prompt |
|---|---|
| Painted cartoon set | `/ai-artist make a painted cartoon set: frozen dwarf mine, motifs diamond and flame, ice-blue stone, copper metal` |
| Only some pieces | `/ai-artist make a painted cartoon set with my game's colours, only door, crate, chest, tiles and buttons` |
| Menu background | `/ai-artist draw a menu background 1536x1024: ruined chapel at night, moonlight through stained glass, one candle, no image model` |
| Parallax layers | `/ai-artist draw a side-view background in 4 parallax layers: flooded subway station, thick outlines, cyan and orange lamps` |
| Autotiles | `/ai-artist make a grass and dirt autotile set, 16x16, for Godot` |
| Isometric tiles | `/ai-artist make isometric ground tiles 64x32: grass, dirt, stone, and check that they fit` |
| Interface kit | `/ai-artist make a clean outlined UI kit: panel, 4 button states, health bar, 8 icons` |
| Dungeon map | `/ai-artist make a dungeon layout with seed 7 and save it as JSON for my tilemap` |

</details>
<details><summary><b>3D models, textures and effects</b></summary>

| You want | Prompt |
|---|---|
| Low-poly model | `/ai-artist model a low-poly wooden watchtower, under 800 triangles, as .glb` |
| Animated character | `/ai-artist make an original low-poly 3D grandma shopkeeper in Blender, at most 3,000 triangles, idle, walk and wave, one .glb and a GIF of each clip. Show me the still model first` |
| Realistic dog | `/ai-artist make a realistic 3D calico dog for a PS4-style game, with fur, idle, walk, trot and run` |
| Retro dog | `/ai-artist make a chocolate-brown dog in N64 style, low-poly, idle, walk and run, red collar` |
| Models with an ink outline | `/ai-artist make 6 low-poly models with an ink outline for my runner: ship, barrier, mine, battery, crate, gate, as .glb` |
| Glossy vehicle | `/ai-artist make a glossy sci-fi cargo ship in 3D with panel lines, a glass canopy and glowing engines` |
| Neon arcade look | `/ai-artist make a police ship and a toll gate in neon toy style` |
| Match a pack | `/ai-artist model a low-poly well that matches the medieval village pack, same triangle count and colours` |
| 3D to isometric sprites | `/ai-artist render my models in art/models as isometric sprites, 4 views, 64 pixels per metre` |
| Lighter models | `/ai-artist list the 3D models in this game over 5,000 triangles and make lighter copies` |
| Material | `/ai-artist make a rusty metal material from the library textures` |
| Pixel effect | `/ai-artist make an ice spell effect sheet with the colours from the art bible` |

</details>
<details><summary><b>Sounds and music</b></summary>

| You want | Prompt |
|---|---|
| Sounds for the whole game | `/ai-artist list the sound events in this game and suggest 3 library sounds for each` |
| Make sounds | `/ai-artist make jump, coin, hurt and explosion sounds, 8-bit` |
| Steps that vary | `/ai-artist make 4 versions of a footstep on stone` |
| Background noise | `/ai-artist make 12 seconds of rain that loops` |
| Make music | `/ai-artist compose looping battle music, 3 versions to choose from` |
| Use a file | `/ai-artist use this track as looping title music: <path>` |
| Check | `/ai-artist check all sounds in assets/audio` |

</details>
<details><summary><b>Library and your own references</b></summary>

| You want | Prompt |
|---|---|
| Find before making | `/ai-artist find a medieval house in low-poly 3D and show me the packs` |
| Match a library style | `/ai-artist make a treasure chest that matches the flat-vector style in the library` |
| Add a downloaded pack | `/ai-artist add the packs in my inbox to the library. The page is <link>` |
| Add my own files | `/ai-artist add ~/Desktop/my-trees to the library as 3d/nature. I made them` |
| Fix a category | `/ai-artist the pack kenney-tank-pack-80 is in the wrong category, move it to 2d/vehicles` |
| References for one game | `/ai-artist set up art references for this game` |
| Learn my style | `/ai-artist study the pictures in art/references, practise and score yourself, then draw a new set in that style` |
| Learn from my models | `/ai-artist study the .glb files in this folder, practise until 90% similar, then design a new model` |

</details>
<details><summary><b>Clean up, check and prepare files</b></summary>

| You want | Prompt |
|---|---|
| Split a sheet | `/ai-artist split this sheet into single sprites without the background: sheet.png` |
| Remove any background | `/ai-artist remove the background from photo.png with the AI model` |
| Keep hair or glass | `/ai-artist remove the green background from hero.png and keep the soft hair edges` |
| Sprite sheet or atlas | `/ai-artist make a walk sheet from frames/ and pack props/ in an atlas` |
| Smaller files | `/ai-artist compress all images in art/ without visible loss` |
| Find waste | `/ai-artist report duplicates and wasted space in art/` |
| Check everything | `/ai-artist check all the assets in this game and fix what is wrong` |
| Check HD art | `/ai-artist check art/hd for stretched pictures and coloured edges` |
| See it in Godot | `/ai-artist check art/generated and record a Godot demo` |
| Compare | `/ai-artist compare my originals in refs/ with the redrawn ones in mine/ and improve the worst three` |

</details>
<details><summary><b>ChatGPT or another image AI</b></summary>

| You want | Prompt |
|---|---|
| Prompts for it | `/ai-artist write a prompt pack for my image AI from my art bible` |
| New wording for an old pack | `/ai-artist update this game's prompt pack to the newest ChatGPT format` |
| An image has a fault | `/ai-artist player_walk_sheet has two equal steps in row 2, order it again` |
| It answered `BLOCKED:` | `/ai-artist the image AI replied: BLOCKED: <paste the reply>` |

</details>

## All commands

Every tool also runs without Claude. Set these once in the terminal:

```bash
K=~/Documents/ai-artist/skills; A=$K/ai-artist/scripts; F=$K/audio-forge/scripts
```

Results go to new files. Originals are never changed. `--help` shows all options of a tool.

<details><summary><b>Paint</b>: <code>paint.py</code>, needs the painting model</summary>

```bash
uv run $A/paint.py make "forest goblin with green skin, wooden club" --kind character --takes 3 -o out/     # 3 versions
uv run $A/paint.py hd out/forest_goblin_2.png -o out/                       # the one you chose, again in HD
uv run $A/paint.py change out/goblin.png "raising the club" -o out/         # new pose
uv run $A/paint.py make "iron sword" --ref out/goblin.png -o out/           # same style
uv run $A/paint.py make "blue frost ring" --kind effect -o out/             # soft edges
uv run $A/paint.py make "forest at sunset" --kind background --wide --size 1024 -o out/
uv run $A/paint.py make "mossy cobblestone" --kind texture --size 512 -o out/
uv run $A/paint.py make "slime" --kind character --pixel 32 --colours 12 -o out/       # pixel art
```

Kinds: `item`, `character`, `icon`, `portrait`, `building`, `effect`, `background`, `texture`. Also `--look "style words"`, `--seed 5`, `--name`,
`--size`, `--paint 1024` (painting size) and `--bg "#00ff00"` for pink or purple subjects.

</details>
<details><summary><b>Characters and movement</b>: <code>character.py</code>, <code>animate.py</code>, <code>dog3d.py</code></summary>

```bash
uv run $A/character.py Knight.glb --list                                    # clips and meshes in the model
uv run $A/character.py Knight.glb -o out/knight --name knight --view topdown4 --height 32
uv run $A/character.py Knight.glb -o out/blue --name blue --style smooth --height 110 --hue 220
uv run $A/animate.py goblin.png -o out/goblin --moves idle,walk,attack,hurt,death --size 96
uv run $A/character.py Mage.glb -o out/mage --name mage --view side --height 32 --vivid   # colours like hand-made pixel art
uv run $A/character.py Body.gltf --anims UAL1_Standard.glb -o out/hero --name hero   # clips from another file, same skeleton
uv run $A/animate.py coin.png -o out/coin --moves spin,appear --frames 10
python3 $A/dog3d.py example --look calico > dog.json                        # also chocolate, tan, grey
python3 $A/dog3d.py dog.json -o out/dog                                     # realistic 3D dog with fur
python3 $A/dog3d.py dog.json -o out/dog_retro --retro                       # late-1990s style, about 800 triangles
```

Views: `side`, `topdown4`, `topdown8`, `iso4`, `iso8`. Moves: `idle walk hop float attack hurt death spin appear pulse shake`.
`character.py` needs Blender.

</details>
<details><summary><b>Places, tiles, maps</b>: <code>world_set.py</code>, <code>tileset_forge.py</code>, <code>iso_forge.py</code>, <code>dungeon.py</code></summary>

```bash
uv run $A/world_set.py example > spec.json                                  # change colours, motifs and icons in this file
uv run $A/world_set.py spec.json -o set/ --only door,crate,floor_tile       # without --only: everything
uv run $K/tileset-forge/scripts/tileset_forge.py --base grass.png --autotile blob47 --variants 3 -o tiles/grass --godot
uv run $K/tileset-forge/scripts/tileset_forge.py --base rock.png --seamless --blend 12 -o rock_tileable
uv run $K/iso-forge/scripts/iso_forge.py --ground --tile 64x32 --texture grass.png -o grass_iso.png
uv run $K/iso-forge/scripts/iso_forge.py --check grass_iso.png --tile 64x32
python3 $A/dungeon.py --seed 7 --out map                                    # .json, .txt and .png
```

</details>
<details><summary><b>Image files</b>: <code>assets.py</code>, <code>pixel_post.py</code></summary>

```bash
uv run $A/assets.py report art/                                             # sizes, memory, duplicates
uv run $A/assets.py cutout raw/ -o cut/                                     # flat background
uv run $A/assets.py cutout hair.png -o cut/ --soft                          # hair, glass, smoke on green or magenta
uv run $A/assets.py cutout glow.png -o cut/ --glow                          # light painted on black
uv run $A/assets.py cutout photo.png -o cut/ --ai                           # any background, downloads a model once
uv run $A/assets.py split sheet.png -o parts/                               # uneven sheet
uv run $A/assets.py slice tiles.png -o cells/ --cell 32x32                  # even sheet
uv run $A/assets.py resize art/ -o small/ --max 256
uv run $A/assets.py canvas parts/ -o frames_same/ --pivot bottom            # one size for all frames
uv run $A/assets.py sheet frames/ -o out/hero --fps 12 --anim walk
uv run $A/assets.py atlas props/ -o out/props --json
uv run $A/assets.py gif frames/ -o out/walk.gif --fps 12
uv run $A/assets.py compress art/ -o light/                                 # same pixels; also .glb
uv run $A/assets.py game raw/ -o out/items --max 256                        # all steps in one go
uv run $K/pixel-post/scripts/pixel_post.py raw/ -o pixel/ --size 48 --palette sweetie16
```

</details>
<details><summary><b>Look and check</b>: <code>look.py</code>, <code>check.py</code>, <code>art_set_score.py</code>, <code>study.py</code></summary>

```bash
uv run $A/check.py out/                                                     # needs no game engine
uv run $A/check.py out/ --pixel                                             # or --hd for large art
uv run $A/check.py out/ --demo demo.gif                                     # in Godot, only if you have it
uv run $A/look.py sheet out/ -o overview.png
uv run $A/look.py pair originals/ mine/
uv run $A/look.py crop hero.png --box 10,10,60,60                           # or grid, to read coordinates
uv run $A/art_set_score.py originals/ mine/ score.png
uv run $A/study.py art/ -o style/                                           # line width, colours, grain
```

</details>
<details><summary><b>3D</b>: Blender scripts</summary>

```bash
blender -b --factory-startup --python-exit-code 1 --python $A/render_directions.py -- house.glb --out iso --name house --ppu 64 --dirs 4 --start 45 --elevation 30
uv run $A/assets.py compress models/ -o light_models/ --triangles 0.5
uv run $A/neon3d.py example > neon.json                                     # neon toy set: 26 pieces, edit as you like
uv run $A/neon3d.py neon.json -o neon/ --only police_ship,toll_gate         # .glb models and pictures
```

`toon3d.py` (outlined), `pbr3d.py` (glossy) and `ink.py`, `inkworld.py`, `vec.py` (2D) are drawing kits for scripts, not commands. See
[`references/`](skills/ai-artist/references/) and the source in [`guide/examples/`](skills/ai-artist/guide/examples/).

</details>
<details><summary><b>Sounds and music</b></summary>

```bash
uv run $F/make_sound.py --list                                              # 46 sounds, 7 ambiences
uv run $F/make_sound.py coin jump hurt --out audio
uv run $F/make_sound.py step_stone --variants 4 --out audio
uv run $F/make_sound.py laser --style 8bit --pitch -3 --name boss_laser --out audio
uv run $F/make_sound.py rain --seconds 12 --out raw_audio
uv run $F/make_music.py battle --seed 3 --out raw_audio
uv run $F/master_loop.py raw_audio/mus_battle.wav --out audio
uv run $F/verify_audio.py audio --max-sfx 1.6
```

Moods: `adventure battle calm dungeon shop title retro puzzle horror`.

</details>
<details><summary><b>Libraries and references</b></summary>

```bash
uv run $A/library.py find "door" --cat 3d --style low-poly --theme medieval
uv run $A/library.py fetch                                                  # 2 GB, skips what you have
uv run $A/library.py inbox                                                  # zips in ~/Documents/ArtReferences/inbox
uv run $A/library.py add FILE.zip --id author-pack --cat 2d/tiles --author NAME --licence CC0 --source LINK
uv run $A/library.py index                                                  # rebuild lists and previews
python3 $A/sounds.py find "door"
python3 $A/sounds.py fetch
python3 $A/sounds.py use FILE.wav --as sfx_door --out assets/audio
uv run $A/refs.py init art/references                                       # then: refs.py scan art/references
```

</details>
<details><summary><b>Setup, and your own ComfyUI</b></summary>

```bash
bash ~/Documents/ai-artist/setup.sh                                         # --all, --basic, --links, --godot, --dry-run, --remove
bash $A/doctor.sh                                                           # what is installed
bash ~/Documents/ai-artist/selftest.sh                                      # tests every main tool
uv run $K/ai-gen/scripts/ai_gen.py --doctor                                 # is ComfyUI ready
uv run $K/ai-gen/scripts/ai_gen.py --preset item --name potion --desc "red potion in a round bottle" -o out/
open $K/ai-artist/guide/index.html                                          # the guide page
```

</details>

## Gallery

Everything here was made by this skill. Each prompt asks for the same result again. Most results were made by running the tools
directly, and the prompt was written for them, so a new result can differ a little. The guide has the exact commands.

### Painted room, drawn by code

![Cellar with a moon window, teal door, bookshelf, chest and brazier](skills/ai-artist/guide/examples/world/scene.jpg)

```
/ai-artist make a painted cartoon game set, no image model. World: "Tide Cellar", an old harbour cellar at night.
Motifs: a crescent moon and fish. Colours: blue-grey stone, warm oak, teal paint, amber, coral.
Pieces: stained-glass window, plank door, crate, barrel, chest closed and open, bookshelf, rope, lantern, brazier with an
8-frame fire, seamless floor and wall tiles, dialogue panel, button in 4 states, 6 icons, and one lit scene 1536x1024
```

Shortened. The guide has the full prompt.

### The same tool, another theme

![All pieces of a wizard kitchen on a stone wall in Godot, the fire moves](skills/ai-artist/guide/examples/kitchen/preview_godot.gif)

```
/ai-artist make a painted cartoon set, no image model. World: a wizard's kitchen at dusk. Motifs: a four-point star and
a leaf. Colours: warm mauve stone, dark red-brown wood, plum paint, brass, violet sky over orange and green hills.
Icons: flame, leaf, star, heart, diamond, sun, key, drop. Check it in Godot and show me the demo
```

Recorded in Godot by `check.py --demo`.

### Animated character

| Idle | Walk | Run | Attack | Death |
|---|---|---|---|---|
| ![Knight idle](skills/ai-artist/guide/examples/characters/knight_pixel_4_directions/idle.gif) | ![Knight walk](skills/ai-artist/guide/examples/characters/knight_pixel_4_directions/walk.gif) | ![Knight run](skills/ai-artist/guide/examples/characters/knight_pixel_4_directions/run.gif) | ![Knight attack](skills/ai-artist/guide/examples/characters/knight_pixel_4_directions/attack.gif) | ![Knight death](skills/ai-artist/guide/examples/characters/knight_pixel_4_directions/death.gif) |

```
/ai-artist make an animated knight from the KayKit Knight model, pixel art 32 px high, 4 directions seen from above, one
sword only, clips idle, walk, run, attack, hit, jump, death, sprite sheet and Godot scene
```

Model: KayKit Adventurers, CC0.

### Animated pixel art boss, drawn by code

![Black dragon in Godot: idle, walk and fly](skills/ai-artist/guide/examples/black_dragon/preview/in_godot.gif)

```
/ai-artist make a black dragon brawler boss sprite sheet with ink.py, no image model, then convert it to pixel art. Style: 16-bit console beat-em-up from the early 1990s, exaggerated cartoon anatomy, thick black outline, hard-edged shading in 3 tones, bright rim light from the top left, 15 colours plus transparent. Design: upright on two legs, huge chest and forearms, small waist, big square jaw with an underbite, one broken horn, short thick tail with a spiked tip. Colours: black scales with strong blue-violet highlights, light grey belly plates, bright crimson wing skin, glowing yellow eyes, cream horns, teeth and claws. Side view facing right, 112 px high standing, transparent. Jointed wings, arms, legs, tail, neck and jaw. First show me the standing pose at 1x and 4x and wait for my OK. Then animate: idle 8 frames (heavy breathing, fists clench, tail flick), walk 8 frames (stomping, shoulders roll, feet do not slide), fly 8 frames (fast downstroke, slow upstroke, body bobs, legs hang). One sheet, same cell size and pivot, Godot scene, a GIF for each animation on a dark and a light background. No text, no ground shadow.
```

This is the exact prompt that was used. 24 frames, 15 colours, no image model. Game files, source code and the full prompt file:
[`examples/black_dragon`](skills/ai-artist/guide/examples/black_dragon/).

### Large HD painting

![Fox knight and ice magic in front of a forest shrine](skills/ai-artist/guide/examples/fox_knight/scene.jpg)

![Left: small painting, stretched. Right: painted again in HD](skills/ai-artist/guide/examples/fox_knight/before_after.jpg)

```
/ai-artist make an HD fox knight for a 2D fantasy game: an armoured fox with an ornate sword and a flowing torn cape, AAA hand-painted fantasy game art, rich material detail, rim light, side view facing right, standing, transparent. Paint a small version first and show it to me. After my OK, paint the same picture again at 1536 px with paint.py hd, cut it out without green edges, and run check.py --hd. Also paint a 1920x1080 background: an ancient forest shrine at dawn with an empty middle for gameplay, and a ring of blue frost magic as an effect with soft edges.
```

This prompt was written afterwards. The exact texts sent to the image model are in the prompt file. Character 854x1360, transparent;
background 1920 px wide. All files: [`examples/fox_knight`](skills/ai-artist/guide/examples/fox_knight/).

### Three versions to choose from

![Three versions of a black and white hero cat](skills/ai-artist/guide/examples/spider_cat/three_versions.jpg)

```
/ai-artist paint an original superhero cat with spider powers: athletic black and white cat on two legs, low action stance, one arm forward with open paw, white muzzle, chest and paws, yellow-green eyes, skin-tight deep teal bodysuit with orange shoulders and silver web lines, orange eye mask, silver wrist gadgets, torn orange scarf, no jacket. 3 small versions to choose from.
```

This prompt was written afterwards; the exact text sent to the image model is in `AI_SOURCES.md`. Small versions, not cleaned: some
ground shadow and green tint are still there. All files: [`examples/spider_cat`](skills/ai-artist/guide/examples/spider_cat/).

### Animated low-poly character, made in Blender

![Kid from the front, three-quarter, side and back](skills/ai-artist/guide/examples/yoyo_kid/still_4_views.jpg)

| Idle | Walk | Wave |
|---|---|---|
| ![Kid stands and breathes](skills/ai-artist/guide/examples/yoyo_kid/idle.gif) | ![Kid walks](skills/ai-artist/guide/examples/yoyo_kid/walk.gif) | ![Kid waves](skills/ai-artist/guide/examples/yoyo_kid/wave.gif) |

```
/ai-artist make an original low-poly 3D kid in Blender, using toon3d.py for the parts, no image model. Feel: quirky 1990s small-town adventure, toy-like. Big round head, about 40% of the height, short body, stubby arms and legs, mitten hands. Colours: orange baseball cap turned slightly sideways with a cream brim, messy dark brown hair below it, light tan skin, black oval dot eyes, small smile, teal and cream striped T-shirt, mustard shorts, white socks, red sneakers, purple backpack with two straps, wooden yo-yo in the right hand. Flat colours, no textures, thin dark outline. 1.2 m high, origin between the feet, at most 3,000 triangles and 8 surfaces including the outline. First show me the still model from the front, side, back and three-quarter view, and wait for my OK. Then add a simple skeleton with rigid parts (body, head, arms, legs) and three clips: idle 1.2 s loop (breathing, small head tilt), walk 0.8 s loop (bouncy, arms swing, feet do not slide), wave 1.2 s. Export one .glb with the clips, run check.py, play them in Godot, and give me a GIF of each clip. No text, no logos.
```

This is the exact prompt that was used. The Godot step was then dropped, so the clips were measured and recorded in Blender only.
2,996 triangles, 1 material, no image model. Model, source code and the full prompt file: [`examples/yoyo_kid`](skills/ai-artist/guide/examples/yoyo_kid/).

### Painted enemy, three versions

![Three painted goblins with clubs](docs/screenshots/goblins.jpg)

```
/ai-artist paint a goblin with green skin, brown leather vest and a wooden club, 3 versions to choose from
```

Painted by the offline image model FLUX.2 klein 4B.

### Painted background

![Snowy mountain village at night](docs/screenshots/village.jpg)

```
/ai-artist paint a snowy mountain village at night as a wide background, with empty space in the middle
```

Painted by the offline image model.

### Portrait

![Old wizard with a white beard and blue hat](docs/screenshots/portrait.jpg)

```
/ai-artist paint a dialogue portrait of an old wizard with a white beard and blue hat
```

Painted by the offline image model.

### Interface kit

![Buttons, bars, panel and icons in one outlined style](skills/ai-artist/guide/examples/vector/ui.jpg)

```
/ai-artist make a UI kit in the vector style for a space gas station game: ring timer, health and energy bars, result panel,
buttons in normal, hover, pressed and locked, icons, logo. Violet-grey metal, coral = danger, mint = goal
```

Drawn by code. Shortened: it was one part of a larger set.

### Glossy 3D models

![Nine glossy 3D models: ships, station, gate, planet, rocks, cell and sign](skills/ai-artist/guide/examples/pbr/models.jpg)

```
/ai-artist make a glossy 3D set, no image model. World: a gas-harvest company in space. Teal lacquer hulls, white engine
pods, coral gas tanks, amber glass. Models: tank tug, gas hauler, refinery station, energy gate, ringed gas giant, lava rock,
asteroid, energy cell, dock sign. Drawn textures with normal maps, under 14,000 triangles each, as .glb
```

Built by Blender scripts. Shortened. The guide has the full prompt.

### Neon toy 3D: police ship and toll gate

![Police ship from four sides, a toll gate closed and open, and two siren states](skills/ai-artist/guide/examples/neon/police_toll.jpg)

```
/ai-artist make a police ship and a toll gate in neon toy style
```

This is the full prompt, as typed. Built by a Blender script: the ship has about 5,300 triangles, the gate about 6,500. The gate's arm is also a
separate model, so it can move. Its spec is in [`guide/examples/neon/`](skills/ai-artist/guide/examples/neon/spec.json). Not tested in a game engine yet.

### Low-poly model

![Wooden watchtower](docs/screenshots/watchtower.jpg)

```
/ai-artist model a low-poly wooden watchtower, under 800 triangles, as .glb, and show me a picture
```

582 triangles.

### Isometric sprites from a 3D model

![One house from four sides](docs/screenshots/isometric_house.jpg)

```
/ai-artist render this house as isometric sprites, 4 views, 32 pixels per metre
```

The house is a CC0 model from the library.

### Pixel effect

![Pixel explosion](docs/screenshots/pixel_explosion.gif)

```
/ai-artist make a pixel explosion effect as a sprite sheet
```

Made with pixelfx (MIT).

## Match a style

There are three ways. None of them needs the 2 GB library.

**1. A known style.** The skill includes [profiles of twelve art styles and ten menu styles](skills/ai-artist/references/style-profiles.md):
how each one looks, with measured sizes, colours, edges and triangle counts. No pictures are included, to keep the download small.

```
/ai-artist make a treasure chest in the low-poly-toy style
```

**2. A known style, with pictures to compare.** This is more exact. Get one small pack:

```bash
A=~/Documents/ai-artist/skills/ai-artist/scripts
uv run $A/library.py fetch --only kaykit-dungeon kaykit-adventurers     # about 9 MB, the second one has animated characters
```

**3. Your own style.** Put pictures of one look in `~/Documents/ArtReferences/training/my-look/` and ask:

```
/ai-artist study my training folder my-look and keep it as a style
```

It measures line, tones and colours, writes the rules to `~/Documents/ArtReferences/my-styles/`, practises on new subjects, corrects the
rules, and uses them in all your projects. Use pictures that you made or may use.

### Example: a style learned from three pictures

![The fox knight at the left, and five new subjects painted four times. In the last row they have its ink lines, hatching and light, with their own designs and colours](skills/ai-artist/guide/examples/fox_knight_style/comparison.jpg)

The bottom row uses rules learned from the fox knight, after two corrections:

- **Keep colours out of the style.** Rules that said "rust red" turned the badger, the shield and the bottle red. Line, shading and light belong to the
  style; colours belong to the description of each thing.
- **Do not use a character as the reference for another character.** The badger became a fox in the same armour.

The subjects in the bottom row were also described in more words, which helps too. One fault is left: glass keeps a purple tint from the backdrop.
[All prompts and commands](skills/ai-artist/guide/examples/fox_knight_style/prompt.txt)

This teaches rules to Claude. No model is trained. Training a small add-on for the painting model (a LoRA) is possible with other tools, but this skill
does not do it yet.

## Your own references

1. Put pictures or models in `art/references/` in your game.
2. Say how each may be used: `mood` (only look), `input` (may guide a generator) or `ship` (may go in the game).
3. Ask: `/ai-artist study art/references and make a barrel, a crate and a sign in that style`

It measures line width, colours and shading, then compares its result with your pictures. No model is trained. To add free asset
packs to the library, put the zip in `~/Documents/ArtReferences/inbox/` and ask `/ai-artist add the packs in my inbox`.

To keep a style for all your games, see [Match a style](#match-a-style).

## What is inside

| Folder | Job |
|---|---|
| `skills/ai-artist` | The main skill: chooses the route, draws, checks. Also the guide page |
| `skills/audio-forge` | Sounds and music: make, master, check |
| `skills/sprite-forge` | Art bible template, sprite checks |
| `skills/ai-artist-pack` | Prompt packs for an external image AI, and what to do when it answers `BLOCKED:` |
| `skills/pixel-post`, `sprite-atlas`, `tileset-forge`, `iso-forge` | Pixel clean-up, atlases, tilesets, isometric maths |
| `skills/ai-gen` | Images through your own ComfyUI server |
| `skills/game-design-review` | Reviews a game's art, animation, effects, feel and interface for its style, and writes a report |
| `agents` | `game-design-reviewer`, which runs that review. Link it into `~/.claude/agents/` yourself |
| `commands` | `/ai-artist-prompt`, `/game-design-review` (link the second one yourself) |

Only `ai-artist` and `audio-forge` are linked into Claude Code. `ai-artist` reads the others when it needs them.

For work on this repository: `python3 skills/ai-artist/scripts/publish.py release -m "message"` runs the checks and commits. It
never pushes. It is the author's tool and expects `~/Documents/ArtReferences/`.

## Limits

- Claude cannot hear. Listen to every sound yourself.
- Animals, voices and crowds sound poor when made by code. Use the sound library.
- Smooth walking needs a rigged 3D model. A single picture moves as one piece.
- Characters drawn by code are simpler than hand-painted ones, above all hands, faces and hair.
- `world_set.py` changes colours, motifs and layout. Its prop shapes stay the same.
- A style from a description is less exact than one with pictures to compare.
- Painted glass can keep a purple tint from the backdrop, and `check.py` does not see it. Paint two takes and choose.
- Painted art can add wrong details, such as an extra weapon or fake letters. Look at each picture.
- Stores such as Steam ask about AI-made art. `AI_SOURCES.md` records the prompts.
- PNG, JSON, WAV, OGG and GLB files work in any engine. Ready scenes and tilesets exist only for Godot 4.

## Problems

| Problem | Fix |
|---|---|
| `/ai-artist` is unknown | Run `bash setup.sh`, then start a new Claude Code session |
| `EXISTS` during install | You already have a file with that name. Move it away and run it again |
| A route does not work | `bash setup.sh` shows what is missing and installs it |
| `selftest.sh` fails | It prints the folder with the log files |
| Colours look wrong | Name each colour in the request, or put them in `art/ART_BIBLE.md` |

## Thanks

This project stands on the work of these people. Thank you.

**Art packs in the library, all CC0**

- **Kenney**, [kenney.nl](https://kenney.nl): most of the 2D and 3D packs, and most sounds. [Starter Kit City Builder](https://github.com/KenneyNL/Starter-Kit-City-Builder), [Starter Kit 3D Platformer](https://github.com/KenneyNL/Starter-Kit-3D-Platformer), [Starter Kit Racing](https://github.com/KenneyNL/Starter-Kit-Racing)
- **Kay Lousberg**, [KayKit](https://kaylousberg.itch.io): [Dungeon Remastered](https://github.com/KayKit-Game-Assets/KayKit-Dungeon-Remastered-1.0), [Medieval Hexagon Pack](https://github.com/KayKit-Game-Assets/KayKit-Medieval-Hexagon-Pack-1.0), [Character Pack Adventures](https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0), [Character Pack Skeletons](https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Skeletons-1.0), [City Builder Bits](https://github.com/KayKit-Game-Assets/KayKit-City-Builder-Bits-1.0), [Furniture Bits](https://github.com/KayKit-Game-Assets/KayKit-Furniture-Bits-1.0), [Halloween Bits](https://github.com/KayKit-Game-Assets/KayKit-Halloween-Bits-1.0), [Prototype Bits](https://github.com/KayKit-Game-Assets/KayKit-Prototype-Bits-1.0), [Restaurant Bits](https://github.com/KayKit-Game-Assets/KayKit-Restaurant-Bits-1.0), [Space Base Bits](https://github.com/KayKit-Game-Assets/KayKit-Space-Base-Bits-1.0)
- **Quaternius**, [quaternius.com](https://quaternius.com): low-poly characters, monsters and props
- **Poly Haven**, [polyhaven.com](https://polyhaven.com): realistic models, textures and skies
- **Pixel-boy and Sparklin Labs**: [superpowers-asset-packs](https://github.com/sparklinlabs/superpowers-asset-packs), art and sound
- **Counterplay Games** and **Jordyfel**: [duelyst-animated-sprites-godot](https://github.com/Jordyfel/duelyst-animated-sprites-godot)
- **Vuena**: [characters](https://github.com/Vuena/free-low-poly-characters-cc0), [animals](https://github.com/Vuena/free-low-poly-animals-cc0), [toy cars](https://github.com/Vuena/free-low-poly-toy-cars-cc0)
- **Kayque Rotondo**: [city kit](https://github.com/kayquer/kit-cidade-lowpoly), [countryside](https://github.com/kayquer/nature-countryside-low-poly-3d-models), [retro town](https://github.com/kayquer/retro-town-buildings-low-poly-3d)
- **luriddream** [retro-shipyard-kit](https://github.com/luriddream/retro-shipyard-kit), **iamnbutler** [world-kit](https://github.com/iamnbutler/world-kit), **HoangLong256** [pixel-buildings](https://github.com/HoangLong256/pixel-buildings), **JaiGod** [rpg-pixel-pack](https://github.com/JaiGod/rpg-pixel-pack), **doficia and contributors** [project-cordon-sprites](https://github.com/doficia/project-cordon-sprites)

**Sound packs and mirrors, CC0**

- **Wyzowl**: [sfx-kit](https://github.com/wyzowl/sfx-kit)
- Copies of Kenney and Quaternius packs on GitHub: **zuujis-cc0** ([2D](https://github.com/zuujis-cc0/opengameart-kenney-2d-art), [3D](https://github.com/zuujis-cc0/opengameart-kenney-3d-art), [Quaternius 1](https://github.com/zuujis-cc0/opengameart-quaternius-3d-art), [Quaternius 2](https://github.com/zuujis-cc0/opengameart-quaternius-3d-art-2), [sound](https://github.com/zuujis-cc0/opengameart-kenney-sound-effect)), **Calinou** [kenney-ui-audio](https://github.com/Calinou/kenney-ui-audio), **mge372585-png** [kenney-audio-packs](https://github.com/mge372585-png/kenney-audio-packs)

**Tools and models**

- [Blender](https://www.blender.org), [Godot](https://godotengine.org), [Material Maker](https://github.com/RodZill4/material-maker), [FFmpeg](https://ffmpeg.org), [Vorbis Tools](https://github.com/xiph/vorbis-tools), [uv](https://github.com/astral-sh/uv)
- [pixelfx](https://github.com/patch-gg/pixelfx): pixel effects
- [meshoptimizer](https://github.com/zeux/meshoptimizer): gltfpack, smaller 3D files
- [FLUX.2 klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) by Black Forest Labs, run with [mflux](https://github.com/mflux-community/mflux)
- [rembg](https://github.com/danielgatis/rembg): background removal
- Python: [Pillow](https://github.com/python-pillow/Pillow), [NumPy](https://github.com/numpy/numpy), [SciPy](https://github.com/scipy/scipy), [pyoxipng](https://github.com/nfrasser/pyoxipng)
- Fonts: [Anton](https://fonts.google.com/specimen/Anton), [Russo One](https://fonts.google.com/specimen/Russo+One), [Chakra Petch](https://fonts.google.com/specimen/Chakra+Petch)
- Tested for the reviews: [glTF Transform](https://github.com/donmccurdy/glTF-Transform), [glTF Validator](https://github.com/KhronosGroup/glTF-Validator)

**Ideas, and where they are used**

| Idea | From | Used in |
|---|---|---|
| Rules for consistent assets, and parallax speeds | **Adam Lyttle**, [claude-skill-game-assets-enhancer](https://github.com/adamlyttleapps/claude-skill-game-assets-enhancer) (MIT, text adapted) | `skills/sprite-forge` |
| Dungeons: push rooms apart, link the main ones, add loops | **Phi Dinh**, developer of TinyKeep, [original post](https://gamedev.net/forums/topic/642621-my-procedural-dungeon-generation-algorithm-explained-for-my-game-tinykeep/). Also explained by **A Adonaac** in [Game Developer](https://www.gamedeveloper.com/programming/procedural-dungeon-generation-algorithm) | `dungeon.py`, `dungeon_generator.gd` |
| From a picture to a 3D model in Blender | **majidmanzarpour**, [blender-game-skills](https://github.com/majidmanzarpour/blender-game-skills) (MIT) | read by the 3D route, not copied |
| Guides for engines, shaders, menus and game feel | **gamedev-skills**, [awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) (Apache-2.0) | read when a task needs one, not copied |
| Pixel effects as small pieces of code | **patch-gg**, [pixelfx](https://github.com/patch-gg/pixelfx) (MIT) | the effects route, not copied |
| Menu layouts | **OpenGame**, [Game UI Database](https://github.com/opengamehq/game-ui-database) | looked at only, never shipped |
| Import settings, tile terrains, name suffixes such as `-col` | [Godot documentation](https://docs.godotengine.org) | Godot files and `check.py` |
| Rules for clean 3D files | **Khronos**, [3D guidelines](https://github.com/KhronosGroup/3DC-Asset-Creation) | the review of the 3D tools |
| Text size and contrast in menus | **Microsoft**, [Xbox accessibility guidelines](https://learn.microsoft.com/en-us/gaming/accessibility/guidelines) | the review of the menu art |

Also studied while planning: [TileMapDual](https://github.com/pablogila/TileMapDual) (dual grid tiles), [SLYNYRD Pixelblog](https://slynyrd.com/blog)
(walk cycles), and the Game Developer articles on [normal maps in The Siege and the Sandfox](https://gamedeveloper.com/art/adding-depth-to-2d-with-hand-drawn-normal-maps-in-i-the-siege-and-the-sandfox-i-)
and [the characters of Blightbound](https://www.gamedeveloper.com/programming/finding-a-suitable-toolchain-for-animating-blightbound-s-2d-characters).

**Recommended or studied, not included**

- Godot add-ons: [Terrain3D](https://github.com/TokisanGames/Terrain3D), [Voxel Tools](https://github.com/Zylann/godot_voxel), [Effekseer](https://github.com/effekseer/EffekseerForGodot4)
- Engine libraries: [Jolt Physics](https://github.com/jrouwe/JoltPhysics), [Recast Navigation](https://github.com/recastnavigation/recastnavigation), [FastNoiseLite](https://github.com/Auburn/FastNoiseLite), [FastNoise2](https://github.com/Auburn/FastNoise2), [ozz-animation](https://github.com/guillaumeblanc/ozz-animation), [The Forge](https://github.com/ConfettiFX/The-Forge)
- Places to find more, each file with its own licence: [Anokolisa](https://anokolisa.itch.io), [OpenGameArt](https://opengameart.org), [itch.io](https://itch.io/game-assets/free), [GameDev Market](https://www.gamedevmarket.net), [Mixkit](https://mixkit.co/free-sound-effects/game/)

Something missing or wrong? [Open an issue](https://github.com/cpinan/ai-artist/issues), and it will be corrected.

## Licences

The code, guides and examples are under the [MIT licence](LICENSE). Text adapted
from others is listed in [third-party notices](THIRD_PARTY_NOTICES.md). Fonts in `skills/ai-artist/fonts` are under the SIL Open Font
License 1.1. The library packs are CC0. The image model FLUX.2 klein 4B is Apache-2.0. Details:
[sources and licences](skills/ai-artist/references/sources-and-licences.md). Read a pack's licence again before you release.

Changes: [CHANGELOG.md](CHANGELOG.md)
