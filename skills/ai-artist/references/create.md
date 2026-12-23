# Make new assets

All tools write a finished asset: image, Godot `SpriteFrames` (`.tres`), a scene (`.tscn`) with the ground point set, JSON
for other engines, and GIF previews. Always open the sheet or a GIF and look at it before reporting.

## Which tool

| Asset | Tool |
|---|---|
| Character or enemy that walks, attacks and dies, in 1, 4 or 8 directions | `character.py` with a rigged model |
| Painted item, icon, portrait, building, background, texture, or a creature that no model exists for | `paint.py` |
| Movement for one still picture: idle, hop, float, attack, hurt, death, spin, appear | `animate.py` |
| Spell, hit or explosion animation | pixelfx, see `vfx-and-materials.md` |
| Sound, ambience, music | `make_sound.py` and `make_music.py`, see `sounds.md` |

## Animated characters: `character.py`

    uv run scripts/library.py find "knight" --cat 3d
    uv run scripts/character.py Knight.glb --list                      # meshes and clips
    uv run scripts/character.py Knight.glb -o art/generated/knight --name knight --view topdown4 --height 32 \
        --hide "1H_Sword_Offhand|2H_Sword|Badge|Rectangle|Spike"

- Views: `side`, `topdown4`, `topdown8`, `iso4`, `iso8`. For `side`, flip the sprite in the engine to look left.
- `--style pixel` (default) gives one shared palette, hard edges and an outline; `--palette` takes the art bible's
  colours. `--style smooth` keeps the shading.
- KayKit models carry every weapon at once: use `--hide`. Look at the sheet to see what is still there.
- `--vivid` with `--style pixel` gives strong contrast, few clear tones, blue shadows and warm lights, as in hand-made pixel art.
  Without it a 3D model often looks grey and flat at 32 px. Not together with a dark, muted art bible.
- `--hue 220` makes a colour variant. `--turn 90` corrects a model that looks the wrong way.
- Clips are picked by name. The chosen ones are printed; replace them with `--clips "attack=2H_Melee_Attack_Spin:8"`.
- `--anims other.glb` takes the clips from a second file with the same skeleton, so a body without clips can move. Example: any
  character on the Quaternius universal skeleton with `UAL1_Standard.glb` from `quaternius-universal-animation-library` (43 clips).
  Different skeletons are refused. Look at the `jump` row: `Jump_Loop` only hangs in the air, so choose with `--clips`.
- Idle, walk, run, attack and death get 8 frames, hit gets 4. `--double` gives twice as many, for HD characters.
- Realistic bodies need 64 px or more: at 40 px the head is 5 px and seems to be missing. Below that, use a model with a big head.
- Good rigged packs: `kaykit-adventurers`, `kaykit-skeletons`, `quaternius-lowpoly-rpg-characters`,
  `quaternius-lowpoly-animated-monsters`, `quaternius-lowpoly-animated-farm-animal-pack`, `quaternius-animated-mech-pack`.

## Painted art: `paint.py`

FLUX.2 klein 4B (Apache-2.0) runs on this Mac: about 30 seconds and 4 GB of memory per picture. `paint.py setup`
installs it again if `~/.local/share/ai-artist` is gone.

    uv run scripts/paint.py make "forest goblin with green skin, brown leather vest, wooden club" --kind character --takes 3 -o art/generated/goblin
    uv run scripts/paint.py change art/generated/goblin/goblin.png "swinging the club forward" -o art/generated/goblin
    uv run scripts/paint.py make "iron sword" "wooden shield" --ref art/generated/goblin/goblin.png -o art/generated/items

- Name the colours. "Forest goblin" alone came out almost black.
- `--look` takes the style words from the art bible. Use the same `--look` for the whole game.
- Make one anchor, let the user accept it, then pass it with `--ref` for everything else. That keeps a set together.
- `change` keeps the design in a new pose. Details such as hands or a second weapon can drift: view each result.
  It is good for key poses, not for a smooth walk cycle.
- **HD art:** paint small versions with `--takes 3`, let the user choose, then `paint.py hd <chosen.png> -o <folder>`. It paints the
  same picture again at 1536 px (wide ones at 1920) in about 2 minutes. Do not start again with a larger `--paint`: that changes the design.
  A picture is never stretched. Look at the result at full size: hands, weapon, eyes, symmetry. Then `check.py --hd`.
- **Fire, magic, light:** `--kind effect` paints on black and turns brightness into opacity.
- `--pixel 32` makes pixel art. Pink or purple subjects need `--bg "#00ff00"`.
- `--ref` may only be art marked `input` or `ship`, CC0 packs or our own work. Never `mood` files.
- Do not ask for a living artist, a brand or a character from another game.
- `AI_SOURCES.md` records prompt and seed. Tell the user that stores such as Steam ask about AI-made art.

## Movement for a still: `animate.py`

    uv run scripts/animate.py goblin.png -o art/generated/goblin_anim --moves idle,walk,attack,hurt,death --size 96

Limbs do not move, the whole figure does. It suits slimes, ghosts, items, icons and simple games. `walk` is a waddle.
For real leg movement use `character.py`. Add `--pixel` for pixel art and `--facing left` if the picture looks left.

## Whole set for a game

1. Art bible accepted, with colours and pixel height.
2. One anchor character, one background, one item. View them together. The user accepts them.
3. The rest with the same `--look` and `--ref`, or the same `--height` and `--palette` for characters.
4. Sounds for the same events as the animations: swing, hit, hurt, death, coin, step, jump.
5. Load all of it in the engine and take a screenshot before saying done.

## Save the prompt with every result

Put a `prompt.txt` beside every finished asset or example:

1. The user's message, word for word.
2. A full prompt that asks for the same result again: subject, style, size, view, colours, animations, output. Say so if it was written afterwards.
3. The exact commands that ran.
4. The full text sent to an image model, with seed and input pictures (`AI_SOURCES.md` has it). If no model was used, say that.
