---
name: sprite-forge
description: "2D sprite rules used by ai-artist: art bible template, placeholder sprites, consistency rules, asset verification. Use for placeholders, or to fix inconsistent 2D assets."
---

# Sprite Forge — game art pipeline router

`../ai-artist/SKILL.md` is the entry point for game art and picks the route. This skill holds the 2D part: it
(1) locks a style, (2) picks a 2D pipeline, (3) hands off to the specialist skill, (4) verifies output.

## Step 0 — Never skip: establish or load the Art Bible

Before generating a single asset, check for `art/ART_BIBLE.md` in the project root.
If missing, create it from `references/art-bible-template.md`. It must pin down:

| Field | Why it matters |
|---|---|
| `base_resolution` | 16/32/48/64 px for pixel art; 256/512 for HD 2D |
| `palette` | A fixed hex list. Style consistency dies without this. |
| `outline_rule` | none / 1px dark / selective |
| `light_direction` | Pick one (usually top-left) and never vary it |
| `projection` | top-down / side-on / iso 2:1 / iso 30° true |
| `pivot_convention` | bottom-center for characters, center for props |
| `animation_fps` | 8 or 12 for pixel art; drives frame counts |
| `seed_lock` | If AI-generated: base seed + model + LoRA + sampler |

**The Art Bible is the single source of truth.** Every downstream script reads it.
If a user asks for a new asset months later, re-read it rather than re-inventing.

## Step 1 — Route to the right pipeline

| User wants | Route to | Notes |
|---|---|---|
| Simple/geometric/procedural sprites | `scripts/procgen_sprite.py` (in this skill) | Zero deps, deterministic, great for prototypes and placeholders |
| AI-generated character/prop art | ComfyUI MCP or local FLUX → then `pixel-post` | Always post-process; raw diffusion output is never game-ready |
| Cleaning up any generated image | `pixel-post` skill | BG removal, palette lock, outline, trim, pivot |
| Packing loose PNGs into a sheet | `sprite-atlas` skill | Emits PNG + JSON + Godot `.tres` |
| Ground/wall tiles, autotiling | `tileset-forge` skill | Emits Godot `TileSet` with terrain bits |
| Isometric anything | `iso-forge` skill | Handles 2:1 math, depth sort, tile masks |
| 3D models, or 3D → 2D sprites | read `~/Skills/blender-game-skills/skills/blender-image-to-3d/SKILL.md` | For direction sets, then render 8 orthographic views of the model |
| Sound effects, music | `audio-forge` skill | Separate pipeline with its own verify gate |

If a routed skill is not in the skill list, read it from
`../<name>/SKILL.md`.

Pipelines chain. The canonical full chain is:

```
generate → pixel-post → sprite-atlas → engine import
```

## Step 2 — Placeholder-first discipline

Always offer to generate **procedural placeholders first** (`scripts/procgen_sprite.py`).
Reasons: gameplay can be built and felt immediately, frame counts and pivots get
validated before expensive art exists, and the atlas/import pipeline is proven end to end.
Swapping real art in later is a file replacement, not a refactor.

## Step 3 — Verify before declaring done

```bash
uv run <skill>/scripts/verify_assets.py <dir>    # <skill> = this skill's directory
```

Report its output. Exit 0 only if all pass. It checks:
- Alpha present on cutouts (folders named `tiles`, `backgrounds`, `bg` may be opaque)
- No semi-transparent halo pixels (`--allow-soft` for anti-aliased HD art)
- Palette conformance against `art/ART_BIBLE.md`
- `--grid N` or `--pot` dimensions, when asked
- Animation sets (`name_00.png`, `name_01.png`): same canvas, feet row does not drift
  (raise `--baseline` for jumps and flyers)

The script cannot judge style. Also view a contact sheet on the real background colour.

## AI-generated sets: consistency rules

For an external AI that the owner prompts by hand, `../ai-artist-pack/SKILL.md` decides what goes into one image, and it wins
over rules 1 and 3: there, sheets are right, and they are cut into sprites afterwards.

1. **One sprite, one object** in the game files. No merged strips of buildings or trees; compose in code. A sheet with
   clear gaps between its sprites is fine as a source image.
   Parts that move on their own (wheel, flag, held item) are separate sprites.
2. **Anchor first.** Approve the single most important sprite, then make the rest with it
   as reference image (image-edit model) or from its exact prompt and seed.
3. **Frames made one at a time are edits of frame 1,** never of the previous frame (drift).
   Name only the parts that move and pin everything else. Needs an image-edit model;
   seed lock alone does not hold a character.
4. **No text or blank label plates** baked into sprites. UI draws text.
5. **Reuse before regenerate:** mirror or hue-shift instead of generating a near twin.
6. **Soft set pieces** (clouds, mountains): prompt for an isolated shape on a flat
   background, not touching the left or right edges, or cutout leaves a hard rectangle.
7. **Review hero assets at 2x beside a reference** and list shape differences before
   accepting.

## Animation frame counts (starting point)

| Animation | Frames |
|---|---|
| idle | 4-8 |
| walk | 6-12 |
| run | 4-8 |
| attack | 3-6 |
| death | 8-16 |

## Parallax layers (side view), scroll factor vs playfield 1.0

sky 0-0.05 · clouds 0.1 · far hills 0.1-0.15 · near hills 0.25-0.35 · mid props 0.4-0.6 ·
foreground 1.5-1.8 (occasional, never hit-tests). Farther layers are paler and hazier.
Background layers never use shapes the player must react to.

## Hard rules

1. **Never reuse branded or copyrighted assets** from reference games. Original art
   and original mechanics only. If the user names a commercial game as reference,
   extract the *mechanic and mood*, never the sprites.
2. **Never use nearest-neighbour upscaling for the final asset** — author at target
   resolution and let the engine scale. Set Godot import filter to Nearest for pixel art.
3. **Deterministic output.** Every script takes `--seed`. Same seed, same bytes.
4. **Never overwrite source art.** Write to `art/generated/` or `art/dist/`; keep
   `art/src/` pristine.
5. **Non-square is fine, inconsistent is not.** All frames in one animation share
   one canvas size, always.

## Engine defaults for this user

- Engine: **Godot 4 + GDScript**. Emit `.tres` resources, not just raw PNGs.
- Input: Input Map actions, never raw touch/mouse.
- Saves: `user://` via JSON/ConfigFile.
- Ads (games): AdMob rewarded + interstitial, gated behind `PlatformUtils.is_mobile()`.
- Docs: bilingual ES/EN when producing a plan document.

Consistency and parallax rules adapted from adamlyttleapps/claude-skill-game-assets-enhancer
(MIT, © 2026 Adam Lyttle; licence text in `THIRD_PARTY_NOTICES.md` at the top of the repository).

## Handing art to an external AI artist
Read `../ai-artist-pack/SKILL.md`: it builds the copy-paste prompt pack (one setup prompt, a base to approve, then catalogs) from `art/ART_BIBLE.md` and `art/ASSET_INDEX.md`.
