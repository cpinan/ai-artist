# Style profiles

What twelve art styles look like, in words and measured numbers, so that art can match them without the 2 GB library. The numbers come
from the packs in the library (CC0); the descriptions are from looking at their pictures. Use them as targets in the art bible, the
prompt, the script or the Blender model. A game still needs its own palette: the colours only show the range.

**See the style first.** Words and numbers do not replace a picture. "Look at" names one small pack per style. Ask the user, then:

    uv run scripts/library.py fetch --only kaykit-dungeon     # one pack, not 2 GB; several names are possible

It prints nothing to view by itself: run `library.py find "" --style STYLE` and open the `look:` pictures.

## 2D

| Style | Usual size, px | Colours per sprite | Edge | Dark outline | Saturation, lightness | Look at (download) |
|---|---|---|---|---|---|---|
| flat-vector | 64, 128, 70 | 42 | smooth | none | 0.32, 0.63 | `kenney-new-platformer-pack` (5 MB) |
| hand-drawn | 256x352, 128, 64 | 69 | smooth | see below | 0.02, 0.72 | `kenney-scribble-dungeons` (2 MB) |
| one-bit | 16 | 4 | hard | none | 0.22, 0.60 | `kenney-1-bit-platformer-pack` (4 MB) |
| pixel-art | 16, 18, 8 | 4 | hard | partly, 46% of the edge | 0.37, 0.49 | `kenney-tiny-dungeon` (1 MB) |
| pixel-art-detailed | large sheets | 84 | hard | yes, 80% of the edge | 0.42, 0.55 | `duelyst` (45 MB) |
| prerendered-isometric | 256x512, 111x128, 192 | 228 | smooth | none | 0.45, 0.51 | `kenney-isometric-miniature-library` (6 MB) |

"Hard" means no half-transparent pixels. "Smooth" means about 4% of the pixels are half transparent.

**flat-vector.** Simple rounded shapes that read in one glance. Each part has one flat colour, one darker tone of the same hue for the
side or lower edge, and sometimes one lighter strip on top. No texture, no line around the shape, no black. Faces are two dark ovals
without whites. Metal is pale blue-grey with round bolts in the corners.
Colours: #fcfcfc #b4cccc #b4843c #cc9c6c #849c9c #545454 #e4ccb4 #24cc6c #cc8454 #e46c0c

**hand-drawn.** Two kinds. Scribble: white paper shapes, an uneven near-black pen line 3 to 5 px wide at 64 px, thinner grey lines
inside, corners that overshoot, no shading. Sketch: small isometric blocks in soft orange, cream, green and pale blue, with slightly
crooked edges, three tones per block and a thin light line on the upper edges. The measured outline is low because of the second kind.
Colours: #fcfcfc #242424 #b4b4b4 #cc8454 #e4846c #9ccc54 #fc9c6c #e4cc9c #b4e4fc #9c84fc

**one-bit.** Black and white, or one hue in 4 steps such as handheld green or lilac. Shapes are built from solid areas and gaps, not
lines. Texture is a few single pixels. The darkest step makes the outline and the holes; the lightest is the main light.
Colours: #fcfcfc #0c0c0c, or #e4fccc #84cc6c #3c6c54 #0c2424, or #b4b4e4 #8484b4 #54546c

**pixel-art.** Whole pixels, 3 to 5 flat tones for each thing, no gradients and no dithering. The outline is a very dark purple or blue,
not black, and often only around characters and items; ground tiles have none. A lighter strip on the top edge, a darker strip on the
lower edge, 2 to 4 loose pixels as texture. Eyes are 1 or 2 pixels.
Colours: #3c243c #3c5454 #fcfcfc #cccce4 #cc8454 #fce4cc #849cb4 #24b484 #b46c54 #e49c6c

**pixel-art-detailed.** Same hard pixels, but figures of 40 to 100 px with 6 to 10 tones per material, a dark tinted outline, strong
light from the upper left and small bright accents, such as a glowing weapon. Animated with many frames. Buildings stand on an oval of
their own ground.
Colours: #cce4e4 #b4cce4 #9ccc54 #9c846c #b4b49c #24243c #fcfcfc #3c240c #0c0c24 #6cb454

**prerendered-isometric.** Small 3D models rendered from one fixed camera. The top face is lightest, one side middle, the other side
dark, on every piece the same. Soft bevels catch a thin light line. Wood and stone show real grain. No outline; a small soft shadow at most.
Colours: #b48454 #9c6c3c #6c543c #e48424 #fc9c24 #ccb484 #e4cc9c #3c3c54 #849c9c

## 3D

| Style | Triangles, usual (middle half) | Materials per model | Texture | Look at (download) |
|---|---|---|---|---|
| low-poly-toy | 204 (84 to 516) | 1 | 92%, one small shared palette picture | `kaykit-dungeon` (4 MB), animated: `kaykit-adventurers` (5 MB) |
| low-poly-flat | 2292 (552 to 4180) | 1 | all, a palette picture | `quaternius-lowpoly-survival-pack` (2 MB) |
| low-poly-retro | 488 (148 to 1092) | 4 | half of them | `retro-shipyard` (5 MB) |
| pixel-textured-3d | 364 (160 to 1032) | 3 | 98%, low-resolution, no smoothing | `world-kit` (53 MB) |
| stylised-textured-3d | 376 (104 to 1292) | 1 | 97%, painted | `quaternius-fantasy-props-megakit` (59 MB) |
| realistic-pbr | 10515 (4830 to 27659) | 1 | all: colour, normal, roughness | `polyhaven-models-furniture` (30 MB) |

**low-poly-toy.** Chunky and friendly, like plastic or wooden toys. Large bevels on every edge, thick parts, nothing thin. Characters
have a big head, a third to half of the height, short limbs and simple dot eyes. Each part is one colour with a soft change from light
to dark. Medium, slightly muted colours with one bright accent.

**low-poly-flat.** Normal proportions with visible flat triangles and no bevels. Each part has one plain, muted colour: brown, grey,
rust, olive. The shape carries all detail. Animals and people have natural proportions.

**low-poly-retro.** Few triangles, box-like buildings on a square piece of ground, straight edges, plain walls with small painted
windows, simple trees made of one or two faceted lumps. Like models from late 1990s games.

**pixel-textured-3d.** Simple boxes and cones with coarse pixel textures and sharp texture filtering (Nearest). One texture pixel has the
same size on every model. Dark, earthy colours with small bright parts, such as striped cloth.

**stylised-textured-3d.** Clean, slightly exaggerated shapes with painted textures: soft light on upper edges, darker hollows, large
readable wood grain and chipped stone. No photo noise.

**realistic-pbr.** Real proportions, scanned or photo-like surfaces, wear on edges, dirt in hollows, different roughness for each
material. Heavy for phones. Do not mix it with the others in one game.

**voxel.** Not in the library; measured on nine small mechs. 40 to 60 cubes high, 2,800 to 8,300 faces, one colour per cube from a palette of 256.
No smoothing and no texture detail: panels, bolts and vents are single cubes in a slightly lighter or darker tone. Two or three dull body
colours (olive, sand, rust, grey), dark joints, and a few small glowing cubes in one or two bright colours for eyes, lamps and vents.

## Movement

Measured on nine professional sprite packs: small pixel art, 16-bit and HD. Numbers are medians.

| Animation | Frames, pixel art | Frames, HD | Lowest point may move, share of the height | Change from frame to frame |
|---|---|---|---|---|
| idle | 6 to 10 | 14 to 15 | 0% | 8%, very calm |
| walk | 8 | 14 to 15 | 9% | 15% |
| run | 8 to 10 | 14 to 16 | 3% | 26% |
| attack | 6 to 8 | 14 to 15 | 8% | 32%, one step near 60%: the strike |
| hit | 4 | 14 to 15 | 0% | 22% |
| death | 4 to 8 | 14 to 15 | 6% | 26%, one step near 55%: the fall |

- "Change" is the part of the silhouette that differs. An attack with equal steps looks weak: hold the wind-up, then make one big step.
- The figure is small in its frame: 15 to 40 px in a 64 to 128 px frame, 40 to 65 px in 128 px. The room is for weapons and slashes.
- Several packs come with and without ground shadow. Keep the shadow on its own layer.

## Menus

From looking at game screens in the [Game UI Database](https://github.com/opengamehq/game-ui-database) by OpenGame. Layout and mood only:
never copy a screen. `python3 scripts/ui_refs.py --styles pixel-art --each 2` downloads a few to look at.

| Look | Title and menu | In-game display and panels |
|---|---|---|
| dark and gritty | rough white or red lettering on a night scene, small menu text at the left or lower edge, one warm light | thin bars in the upper left, items in the lower right, near-black see-through panels, thin frames |
| fantasy | carved or gold lettering in the middle, menu on wood, parchment or an ornate plate | bars with metal ends, boss bar at the bottom, book or satchel as inventory |
| hand-drawn 2D | large lettering that is part of the drawing, few menu items | almost no display: one round badge and a counter; panels look like paper, luggage or a journal |
| minimalist | big plain capitals, 4 to 5 words as a menu, the chosen one brighter | nothing, or one line of numbers |
| pixel art | lettering made of blocks, centred list, a small picture as pointer | hearts and item slots along the top edge; panels with a 1 or 2 px frame and a dark fill |
| realistic | thin wide capitals, menu at the left | thin lines, curved around the edges, one accent colour such as cyan |
| retro 3D | menu list at the left with dark strips, one bright colour for the choice | grid of framed items beside a description, old screen lines |
| sci-fi | very large plain white lettering on a dark scene | small text, thin frames, much empty space, white choice on dark |
| stylised 3D | logo as an emblem, menu on a scroll, sign or card | thick frames, slightly tilted strips, one colour for each kind of information |
| voxel | block letters or round friendly lettering, wide buttons in the middle | light rounded panels with thick borders, slots in a grid, large switches |

Shared by nearly all: one clear choice marker, 4 to 7 items, button hints in the bottom corner, the scene still visible behind menus.

## Your own styles

Styles that the user taught this skill are in `~/Documents/ArtReferences/my-styles/<name>/`; see `references-and-library.md`.
