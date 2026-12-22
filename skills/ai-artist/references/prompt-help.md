# Improve a prompt

Use this when the user brings a rough idea, asks for prompt suggestions, or asks to improve a prompt.
Only write prompts here. Make nothing until the user picks one.

## Steps

1. Read what exists: `art/ART_BIBLE.md` in the project, the game's engine and view, and the user's references. Take style,
   colours, pixel height and view from there. Never ask for something these files already say.
   Write Godot in a prompt only when the project or the user uses it. Otherwise ask for files that work everywhere: PNG, JSON, GLB, GIF.
2. Pick the route from the table in `SKILL.md`, because it decides what the prompt must contain (see below).
3. Search the library once for a finished match: `uv run scripts/library.py find "<subject>"`. If one fits, say so first.
4. Check the idea against the list below. Fill gaps with a sensible choice and mark it as your choice.
5. Answer in the format below. Ask at most one question, and only if the answer changes the route.
6. When the user picks one, run it, and save it in `prompt.txt` beside the result.

## What a good prompt says

| Part | Weak | Strong |
|---|---|---|
| Subject | a dragon | a stocky young dragon with short wings and one broken horn |
| Colours, by body part | red | dark red scales, cream belly, orange wing skin |
| Shape that reads small | scary | big head, small legs, thick tail: clear outline at 64 px |
| Style | nice, HD, epic | flat colours, thick dark outline, soft light from the top-left |
| View and pose | - | side view facing right, standing, mouth closed |
| Size and background | - | 64 px high, transparent |
| Movement | animated | idle 6, walk 8, attack 8 frames; feet stay on the ground |
| Use | - | boss in a side-scrolling Godot game, seen on a dark cave |
| Avoid | - | no text, no ground shadow, no second character |

Also fix these:
- "Dark" colours with `paint.py`: "dark red" came out almost brown-black. Write "bright red" or "strong red", and let the shading darken it.
- Words with two meanings: "tuxedo cat in a suit" came out in a business jacket. Say what it looks like: "black and white cat, skin-tight
  hero bodysuit", and name what must not be there: "no jacket, no buttons".
- White fur or cloth takes a tint from the flat background. Look at white parts at full size; try the other background colour with `--bg`.
- Two ideas in one prompt: split them. One subject per picture.
- Words that no tool can draw, such as "epic" or "AAA": replace them with something visible.
- A living artist, a brand or a character from another game: describe the look in own words instead.
- A request the route cannot do. Say it, and offer what works.

## What each route needs

| Route | The prompt must have | It cannot |
|---|---|---|
| `character.py` | which rigged model, view, height, pixel or smooth, clips | invent a new body: it uses models from the library |
| `paint.py` | subject, a colour for every part, look, kind, size; for HD: 3 small versions first, then `hd` | keep small details the same in many poses; write readable text |
| `animate.py` | the picture, which moves, height | move single limbs |
| `ink.py` | full design by part, tones, views, key poses, frame counts, a target picture | be quick: each new view is a new drawing |
| `world_set.py`, `inkworld.py` | materials and three stone or wood tones, one or two motifs, damage, where the light comes from, size and states | carved leaves, cloth, animals |
| `pbr3d.py` | main shape, two paint colours, what glows and what it means, words on the hull, triangle limit | people, animals, cloth |
| `vec.py`, `toon3d.py` | scene layers or UI parts, two accent colours and their meaning, picture size, what the player touches | painted textures, realistic faces |
| Blender model | parts, size in metres, triangle limit, materials, where it stands | realistic faces |
| `make_sound.py` | event, material, length, natural or 8-bit | voices and animals |
| `make_music.py` | mood, speed, length, where it plays | named songs or singing |
| Their own external AI | everything in the first table, plus one flat background colour | see `ART/ai-artist-pack` |

## Answer format

Short. The user reads it in a terminal.

    **Your idea:** one line on what already works.
    **Missing:** 2 to 5 short points that matter most.

    **A. Close to your idea**       -> code block with the full prompt, starting with /ai-artist
    **B. Stronger**                 -> clearer shape, colours or story detail; one line on what changed
    **C. Simpler and faster**       -> smaller scope or a library asset; one line on what is lost

    **My pick:** A, B or C, and why in one sentence.
    **My choices:** the details you filled in, so the user can correct them.
    Reply A, B or C, or tell me what to change.

Each prompt must work alone when pasted into a new session: no "as above", no gaps to fill in.
Keep the user's own idea. Do not replace it with a different one.
If the user only wants ideas, give five one-line ideas that suit the game, then improve the one they choose.
