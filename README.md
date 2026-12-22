# AI Artist

A Claude Code skill that finds, makes and checks game art and sound, in 2D and 3D. You ask in plain words. It writes finished
files to your project: sprites, sheets, 3D models, sounds and their licence lines. It works with any engine. For Godot games it also
writes ready scenes.

![Painted room made from a short spec](skills/ai-artist/guide/examples/kitchen/preview_scene.jpg)

| Animated knight | Animated goblin | Vector scene | 3D models |
|---|---|---|---|
| ![Pixel art knight walking](skills/ai-artist/guide/examples/characters/knight_pixel_4_directions/walk.gif) | ![Goblin attacking](skills/ai-artist/guide/img/goblin.gif) | ![Toon robot scene in layers](skills/ai-artist/guide/examples/vector/scene.gif) | ![Glossy 3D ships](skills/ai-artist/guide/examples/pbr/models.jpg) |

**Contents:** [Install](#install) · [First use](#first-use) · [Tutorial](#tutorial) · [Gallery](#gallery) ·
[More requests](#more-requests) · [Your own references](#your-own-references) · [Without Claude](#without-claude) · [Limits](#limits) · [Thanks](#thanks) · [Licences](#licences)

## Install

You need [Claude Code](https://code.claude.com/docs), macOS, and [Homebrew](https://brew.sh). Other systems are not tested.

```bash
git clone git@github.com:cpinan/ai-artist.git ~/Documents/ai-artist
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

Another folder works too, but then the library previews in the guide page do not load.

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

## More requests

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
uv run $A/check.py sprites/                             # with Godot: --demo demo.gif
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

**Guides and skills we learned from**

- [awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills), [blender-game-skills](https://github.com/majidmanzarpour/blender-game-skills), [claude-skill-game-assets-enhancer](https://github.com/adamlyttleapps/claude-skill-game-assets-enhancer)
- The TinyKeep dungeon method, used in `dungeon.py`
- [Game UI Database](https://github.com/opengamehq/game-ui-database) by OpenGame: menu layouts, as reference only
- [Godot documentation](https://docs.godotengine.org), [Khronos 3D guidelines](https://github.com/KhronosGroup/3DC-Asset-Creation), [Xbox accessibility guidelines](https://learn.microsoft.com/en-us/gaming/accessibility/guidelines)
- [TileMapDual](https://github.com/pablogila/TileMapDual), [SLYNYRD Pixelblog](https://slynyrd.com/blog), [Game Developer](https://www.gamedeveloper.com)

**Recommended or studied, not included**

- Godot add-ons: [Terrain3D](https://github.com/TokisanGames/Terrain3D), [Voxel Tools](https://github.com/Zylann/godot_voxel), [Effekseer](https://github.com/effekseer/EffekseerForGodot4)
- Engine libraries: [Jolt Physics](https://github.com/jrouwe/JoltPhysics), [Recast Navigation](https://github.com/recastnavigation/recastnavigation), [FastNoiseLite](https://github.com/Auburn/FastNoiseLite), [FastNoise2](https://github.com/Auburn/FastNoise2), [ozz-animation](https://github.com/guillaumeblanc/ozz-animation), [The Forge](https://github.com/ConfettiFX/The-Forge)
- Places to find more, each file with its own licence: [Anokolisa](https://anokolisa.itch.io), [OpenGameArt](https://opengameart.org), [itch.io](https://itch.io/game-assets/free), [GameDev Market](https://www.gamedevmarket.net), [Mixkit](https://mixkit.co/free-sound-effects/game/)

Something missing or wrong? Tell us, and it will be corrected.

## Licences

This repository is private and has no licence for reuse yet. Fonts in `skills/ai-artist/fonts` are under the SIL Open Font
License 1.1. The library packs are CC0. The image model FLUX.2 klein 4B is Apache-2.0. Details:
[sources and licences](skills/ai-artist/references/sources-and-licences.md). Read a pack's licence again before you release.

Changes: [CHANGELOG.md](CHANGELOG.md)
