# Clean vector scenes, UI and toon 3D from code

For the "modern indie" look: thick ink line, flat metal, neon lamps, bold UI. No image model. Same design in every
frame, transparent, any size. Tools: `scripts/vec.py` (2D, needs Chrome) and `scripts/toon3d.py` (Blender).
Read the docstrings: each function is one drawing trick. Full worked example, with its code:
`~/Documents/ArtReferences/made-by-ai-artist/drawn_by_claude/halo_works/source/`.

## Numbers that give this look (measured on finished game screens, about 920 pixels high)

| | Target |
|---|---|
| Ink line | 0.4 to 0.7% of picture height: 5 to 6 px outside, 3 to 4 px for small parts |
| Dark base | brightness 10/50/90%: about 15-30 / 60-70 / 150-180. Mostly dark, few bright spots |
| Accent colour | 5 to 8% of the pixels, 12% in a neon tunnel; two accents with fixed meaning: warm = danger, cool = goal |
| Pure white | 1 to 2%, only in lamp cores and text |

`uv run scripts/study.py mine.png reference.png -o study/` prints these for any full picture.

## 2D scene, back to front

1. **Sky:** gradient, stars, one very large shape such as a planet. No ink. Cover it with 15% of the air colour.
2. **Far:** simple blocks and lit windows in two or three tones of the air colour. Blur 3.
3. **Middle:** one readable machine or building. Blur 1.5 to 2, no ink. Leave a gap in the front layer so it shows.
4. **Near:** everything the player touches. Ink on every part, no blur. Each metal piece = base, light strip on top,
   dark strip below, seams, bolts, and a rim in the colour of the nearest lamp.
5. **Characters:** light sticker border (`sticker()`), so they read on any background. Interactive props get one too.
6. **UI** on top.

Save each layer as its own transparent PNG for parallax. Draw the sky and the middle wider than the screen if they scroll far.

- Lamp = soft glow, dark housing, coloured tube, almost white core. Without the white core it looks painted.
- Keep glow small on inked parts: a wide glow turns the black line grey.
- Damage: tapered cracks from an edge, one broken plate, sparks, a few falling pieces. Not everywhere.
- Railing feet go behind the deck: draw the rail first.

## UI

- Shapes: cut corners or slanted ends, one family for the whole game. Metal frame, dark glass, bolts in the corners.
- Buttons have a solid black side of 7 px. Pressed = the face moves down onto it. Hover = accent colour and glow.
- Titles: heavy slanted font, cream fill, ink outline, solid drop side (`depth`). Fonts in `fonts/` are OFL: keep the licence file.
- Export blank pieces (buttons, frame, panel, cells, icons). The game writes the text, so it can be translated.
- A logo ring may cross behind the letters, never through them.

## Sprites

Write the figure as a function of feet, hands, bob and lean; draw every frame in one sheet. `limb()` makes arms and legs.
Walk = 8 frames: foot goes back on the ground, forward in the air. Make cells large enough: the jump and the glow must
not touch the cell edge, and check that by script. For soft painted characters use `ink.md` instead.

## Toon 3D

- `finish(name, line)` adds a black shell with inverted faces: an outline without any shader. Works in Godot as is.
- Few flat colours, bevels of 2 to 5 cm, real geometry for stripes and icons, no textures. 500 to 3,000 triangles, outline included.
- +Y is forward in Blender and becomes -Z in Godot. Line 0.035 m for props of 1 to 3 m, thicker for far, large things.
- For a game picture: render transparent, use `fade()` for distance, put the 2D sky behind and the 2D UI in front.
- Only lamps may glow. Yellow paint must stay darker than the lamps, or the glow step catches it.

## Before saying done

View the picture at full size. Then: frames touch no cell edge, sprites, layers and `.glb` load in Godot
(`--write-movie shot/f.png --fixed-fps 12 --quit-after 34` records a test quickly), numbers compared with the reference.
Do not copy a reference's characters, logo or layout unless the user owns them. Take the numbers and the tricks.
