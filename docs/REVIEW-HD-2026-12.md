# Can the tools make HD, AAA-style 2D art? Review, 22 December 2026

"Tested" means it was run on this computer (M1 Max, 32 GB). "Source" means a page that was read, or a search summary where marked.
"Judgement" means neither. **Status:** part 1 of the plan is done, except different pixel density inside a set and a hair matting model,
which `cutout --soft` makes less urgent. The findings describe the state before that.

## Main result

The installed image model can paint real HD. `paint.py` does not let it: it always paints 768 px (1024x576 for wide pictures) and
stretches the result. After that, the largest gap is motion: HD characters need jointed parts, not sheets of full frames.

## What was tested

| # | Finding | Evidence |
|---|---|---|
| 1 | **`paint.py` makes false HD.** `--size 2048` stretches a 768 px painting and says nothing | Fine detail score 0.40 stretched, 1.36 painted at 1536 px |
| 2 | **Real HD works with the installed model** | 1536x1536 in 87 s, background 1920x1088 in 82 s |
| 3 | **An approved small picture can be redrawn in HD** with the edit command, no new download | 768 to 1536 px in 106 s, detail 0.40 to 2.52, same pose and design. It added pen hatching to the cape, so the style moved a little |
| 4 | **Painting new at a larger size changes the design** | Same seed and prompt, other pose, and a sword with a blade at both ends |
| 5 | **Soft edges are lost in the cut-out** | Known test shapes, mean opacity error: hair 19 %, glow 34 %, glass 60 % |
| 6 | **Coloured edges stay, and `check.py` passes them** | Green rim and green spots in the cape of the fox knight; 0 problems, 0 warnings |
| 7 | **HD animation as a sheet is too heavy** | 5 moves at 800 px: 10784x4495, 185 MB of graphics memory for one character. The limbs do not move either. `check.py` does refuse it |
| 8 | **No tool makes normal, specular or glow maps for 2D** | A trial from outline and brightness reacts to light, but the light already painted in the picture fights it |
| 9 | **Few HD references** | Sample of 700 library pictures: 14 are 1024 px or higher |
| 10 | **`check.py` does not know HD** | It passes the stretched 2048 px picture |

## What HD 2D needs, and where we stand

| Need | Now |
|---|---|
| One target size, for example 1920x1080 or 3840x2160, and one pixel density for all art (source: Godot) | Not in the art bible template as a hard rule |
| Paint larger than shown, then shrink | Reversed: small, then stretched |
| Characters in parts with bones and bending meshes | Missing. Sheets only |
| Base art with even light, plus normal map; light added in the game (sources: search summaries, The Siege and the Sandfox) | Light is painted in |
| Backgrounds in 4 to 7 separate layers with the hidden parts painted | Painted backgrounds are one flat picture |
| Clean soft edges for hair, smoke, glass | Finding 5 |
| Mipmaps when large art is shown smaller; no VRAM compression for 2D (source: Godot) | Not written in the skill |
| The same character in every picture | One reference picture, shrunk to 640 px |

## Plan

S = one tool change, M = new tool or several changes, L = more than one session.

### 1. Real HD pictures, no new download
1. **`paint.py --hd`** (S). Choose from small versions, then redraw the chosen one at 1536 or 1920 px. Never stretch in silence: warn when the
   finished size is larger than the painted size. Send references larger than 640 px.
2. **Better cut-out** (M). Real soft opacity and edge colour repair. Glow and magic: paint on black and use light as opacity. Hair: a matting model
   (BiRefNet, MIT, search summary only).
3. **`check.py --hd`** (S). Find stretched pictures, coloured edges of any key colour, and different pixel density inside a set.
4. **HD rules in the art bible** (S). Target size, height of the hero in pixels, light direction, materials, detail level near and far.

### 2. Motion and light
5. **`rig2d.py`** (L). Character in parts, joints, bending mesh, clips. One 2048 px texture is 16 MB, against 185 MB above. Neutral JSON first,
   Godot `Skeleton2D` as an option. The hard part is painting what the parts hide.
6. **`maps2d.py`** (M). Normal, specular and glow maps. Exact ones for art drawn by code, which knows its surface; estimated ones for paintings,
   from an evenly lit version.
7. **Layered backgrounds** (M). Each layer painted alone with the same reference, wider than the screen, with a parallax preview GIF.

### 3. Quality control
8. **Scorecard** (S). Shape in black, reads at game size, value groups, anatomy, weapon and hands, same design as the reference. Checked by eye on
   zoomed parts before anything is shown as done.
9. **HD reference set** (S). Pictures the author may use, sorted by style and measured with `study.py`.
10. **Optional upscaler SeedVR2 3B** (S). Apache-2.0, 2.6 GB in 4 bit, already supported by the installed `mflux`. Not tested. Only worth it
    where the redraw changes the style too much.

## Limits that tools do not remove

- AAA is mostly art direction, consistency and hand-made animation. These steps bring single pictures and lighting close. Character animation
  will still look simpler than work by a studio animator.
- The 4B model makes mistakes in hands, weapons and symmetry. Every HD picture needs a look at full size.
- Code drawing (`ink.py`, `inkworld.py`, `vec.py`) can render at any size, but more pixels do not add more design detail.
- Not tested: phone performance, 4K painting in one pass, SeedVR2, BiRefNet, Qwen-Image-Layered (Apache-2.0, no Mac information found).

## Sources

- Godot, read: [importing images](https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_images.html),
  [multiple resolutions](https://docs.godotengine.org/en/stable/tutorials/rendering/multiple_resolutions.html),
  [2D lights](https://docs.godotengine.org/en/stable/tutorials/2d/2d_lights_and_shadows.html),
  [2D skeletons](https://docs.godotengine.org/en/stable/tutorials/animation/2d_skeletons.html)
- Read: [normal maps in The Siege and the Sandfox](https://gamedeveloper.com/art/adding-depth-to-2d-with-hand-drawn-normal-maps-in-i-the-siege-and-the-sandfox-i-)
- Search summaries only: [Blightbound characters](https://www.gamedeveloper.com/programming/finding-a-suitable-toolchain-for-animating-blightbound-s-2d-characters),
  [Spine demos](https://en.esotericsoftware.com/spine-demos), [SeedVR2 3B](https://huggingface.co/ByteDance-Seed/SeedVR2-3B),
  [4 bit version](https://huggingface.co/AbstractFramework/seedvr2-3b-4bit), [matting overview](https://ice-ice-bear.github.io/posts/2026-04-13-matting-libraries),
  [Qwen-Image-Layered](https://huggingface.co/Qwen/Qwen-Image-Layered)
