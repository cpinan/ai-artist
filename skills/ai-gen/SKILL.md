---
name: ai-gen
description: "Generate game art via local ComfyUI/FLUX/SDXL \u2014 sprites, sets, tiles, locked style"
---

# AI Gen — generate game art with a locked style

This is the missing front of the pipeline:

```
ai-gen → pixel-post → sprite-atlas / tileset-forge / iso-forge → Godot
```

## What actually makes AI art usable for games

Not prompt quality. **Consistency.** A beautiful sprite that doesn't match the
next sprite is worthless. Four mechanisms, all enforced by `scripts/ai_gen.py`:

1. **Style lock** — a style suffix built once from `art/ART_BIBLE.md` and appended
   to every prompt in the project, verbatim, forever.
2. **Seed lock** — a project base seed. Every asset derives its seed
   deterministically from `base_seed + hash(asset_name)`, so regenerating asset
   `hero_idle` a month later gives the identical image.
3. **Flat background** — always prompt for a solid magenta background. Diffusion
   models cannot be talked out of adding shadows and gradients; giving them one
   flat colour makes `pixel-post --ops cutout` trivial and reliable.
4. **Palette enforcement downstream** — never trust the model's colours. Generate
   freely, then quantise to the Art Bible palette in `pixel-post`. This is what
   makes 200 assets look like one artist made them.

## Use your own ComfyUI workflow — strongly preferred

Do **not** hand-write node graphs. Export the workflow that already works in your
ComfyUI (menu → Workflow → Export **(API)**), then point the tool at it:

```bash
python scripts/ai_gen.py --workflow ~/flux_klein_api.json \
    --preset character --name hero_idle -o art/generated/
```

The script auto-detects and patches these nodes in any workflow:

| Node type found | What gets injected |
|---|---|
| `CLIPTextEncode` (first) | positive prompt |
| `CLIPTextEncode` (second) | negative prompt |
| `KSampler` / `KSamplerAdvanced` / `RandomNoise` | seed |
| `EmptyLatentImage` / `EmptySD3LatentImage` | width, height, batch |
| `SaveImage` | filename prefix |

Use `--inspect` to print what it detected before generating anything. If it
guesses wrong, override with `--map "prompt=6,seed=25,latent=5"`.

A built-in FLUX template is used when `--workflow` is omitted, but a workflow you
have already verified in your own install will always be more reliable.

## Model families and step counts — not a preference

Step count is architectural, not taste. Distilled models are trained for a fixed
tiny number of steps; running more produces overcooked, waxy output. `--autowire`
sets these from the detected filename:

| Model | Steps | CFG | Sampler |
|---|---|---|---|
| FLUX.2 klein (distilled) | **4** | 1.0 | euler / simple |
| FLUX.2 klein **base** | 24 | 4.0 | euler / simple |
| FLUX.1 schnell / turbo / lightning | 4 | 1.0 | euler / simple |
| FLUX.1 dev | 20 | 3.5 | euler / simple |
| SDXL | 25 | 7.0 | dpmpp_2m / karras |

The `base` in a filename marks the non-distilled variant — `flux-2-klein-4b-fp8`
is distilled, `flux-2-klein-base-4b-fp8` is not. Getting this backwards is the
most common cause of bad FLUX.2 output.

Encoder wiring also differs: FLUX.2 uses a **single Qwen** encoder in both
`DualCLIPLoader` slots with `type: flux2`, while FLUX.1 pairs T5 with `clip_l`
and `type: flux`. `--autowire` reads the available `type` values from your
install rather than guessing.

## Presets

Each preset carries a prompt scaffold, a negative prompt, a default size, and the
right downstream chain.

| Preset | Produces | Chains into |
|---|---|---|
| `character` | Full-body sprite, flat bg, front-facing | `pixel-post` |
| `character-8dir` | 8 facing directions of one character | `pixel-post`, `sprite-atlas` |
| `anim` | N frames of one action (walk, attack, idle) | `pixel-post --uniform`, `sprite-atlas --format godot-spriteframes` |
| `prop` | Environment object, grounded | `pixel-post` |
| `item` | Small pickup, centred | `pixel-post --pivot center` |
| `icon` | UI/inventory icon, square, centred | `pixel-post --pivot center` |
| `tile` | Top-down ground texture, tileable intent | `tileset-forge --seamless --autotile blob47` |
| `iso-tile` | Isometric diamond ground | `iso-forge --ground` |
| `iso-block` | Isometric block, 3-face shading | `iso-forge --block` |
| `portrait` | Dialogue bust | `pixel-post` |

## Usage

```bash
# One character, style-locked to the project
python scripts/ai_gen.py --preset character --name hero \
    --desc "andean girl with a woven poncho and a sling" -o art/generated/

# A full 8-frame walk cycle, then straight into a Godot SpriteFrames
python scripts/ai_gen.py --preset anim --action walk --frames 8 \
    --name hero --desc "andean girl with a woven poncho" -o art/generated/hero_walk/
python ../pixel-post/scripts/pixel_post.py art/generated/hero_walk/ \
    -o art/dist/hero_walk/ --size 48 --palette sweetie16 --uniform --pad 1
python ../sprite-atlas/scripts/atlas_pack.py art/dist/hero_walk/ \
    -o art/dist/hero_walk --layout grid --format godot-spriteframes --fps 12 \
    --anim-name walk

# 8 directions for isometric
python scripts/ai_gen.py --preset character-8dir --name alpaca \
    --desc "fluffy white alpaca with red tassels" -o art/generated/alpaca/

# Ground tile that will be made seamless afterwards
python scripts/ai_gen.py --preset tile --name grass \
    --desc "andean highland grass, short tufts" -o art/generated/tiles/

# Batch a whole item set from a list file, one seed each, all consistent
python scripts/ai_gen.py --preset item --batch items.txt -o art/generated/items/

# See the prompts and seeds without generating (no ComfyUI needed)
python scripts/ai_gen.py --preset character --name hero --desc "..." --dry-run

# Write the patched workflow to disk to load manually in ComfyUI
python scripts/ai_gen.py --preset tile --name grass --desc "..." \
    --dry-run --emit-workflow out.json
```

## Art Bible integration

If `art/ART_BIBLE.md` exists, the script reads these keys from a fenced `yaml`
block and applies them automatically:

```yaml
style: "flat pixel art, 3/4 top-down, chunky readable shapes"
palette: sweetie16
base_resolution: 48
base_seed: 20260816
light_direction: top-left
negative: "photorealistic, blurry, text, watermark, drop shadow"
```

Missing file → the script offers to create one from the first generation's
settings, which is how the style gets locked in the first place.

## Prompt scaffolding: what the script adds around your description

```
<preset framing> , <your --desc> , <art bible style> ,
solid #FF00FF background, no shadow, centred, full body visible,
<light direction> lighting
```

Negative always includes: `drop shadow, gradient background, multiple views,
cropped, text, watermark, signature, frame, border`.

**Why magenta:** `#FF00FF` never appears in natural art, so the cutout flood-fill
never eats into the subject. Grey or white backgrounds bleed into highlights.

## Seed lock only holds a silhouette if the PROMPTS stay structurally close

The seed is half the mechanism. The other half is that the prompts have to be
near-identical in *shape*, not merely in subject.

Generating a vehicle hull, then its destroyed version as a freshly-worded
sentence — "a destroyed tank, blackened, turret blown off" — produced a
consistently **different vehicle** on the same seed: six road wheels against the
original's four, a different hull length, and a gun barrel the design
specifically did not want.

Rewriting it as the hull prompt **word for word plus damage** fixed it:

```
hull:  a small squat side-view tank hull with NO gun barrel, sloped front
       armour plate, tracks with four road wheels, a round turret cap on top,
       crimson red armour, facing right
wreck: a small squat side-view tank hull with NO gun barrel and NO turret,
       sloped front armour plate, tracks with four road wheels, a jagged torn
       hole where the turret cap was, burnt black and heavily scorched,
       one track snapped, facing right
```

So: **derive variants by editing the base prompt, never by rewriting it.** Team
colour swaps are the easy case and work perfectly — same seed, same sentence,
one word changed, identical silhouette in a different colour.

**State absences twice.** "no gun barrel" once is a suggestion; the model added
one anyway. `NO gun barrel and NO turret` plus a positive description of what
*is* there ("a jagged torn hole where the cap was") is what actually held.

**Check the preset's framing text before trusting it.** A preset that injects
"three-quarter view" will fight an art bible that specifies side-on — and fight
your own negative prompt at the same time. `--dry-run` prints the assembled
prompt; read it. For a flat side-view object, `item` ("single object, centred,
no ground") dictates no camera, while `prop` does.

## Reliability notes

- **8-direction consistency is the hardest case.** Diffusion will not hold a
  character's design across 8 angles reliably. If it drifts, that is expected —
  model the character once in Blender and render 8 orthographic views instead.
  The script prints this warning when `--preset character-8dir` is used.
- **Animation frames drift too.** For anything past ~4 frames, generate one
  strong base pose and derive frames by transforming it, or use ControlNet with
  pose conditioning. Independent generations will not animate cleanly.
- **Tiles are the best case.** Texture-like content is where diffusion is most
  reliable, and `tileset-forge --seamless` fixes the edges regardless.
- Always `--dry-run` first on a new preset. Generating 48 images with a bad
  prompt scaffold wastes an hour of GPU time.

## Connection settings

Defaults to `127.0.0.1:8188`. Override with `--host` / `--port`, or set
`COMFYUI_HOST` and `COMFYUI_PORT`. The script polls `/history/<id>` and
downloads finished images via `/view`. If ComfyUI is unreachable it fails
immediately with the URL it tried, rather than hanging.
