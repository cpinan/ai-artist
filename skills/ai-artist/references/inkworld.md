# Inked places, props, interface and light, drawn by code

For the world around inked, painted cartoon characters: walls, floors, doors, windows, furniture, UI frames, icons, fire, light.
No image model. **Start with `scripts/world_set.py`**: a 1 KB spec with colours and motifs gives a window, door, shelf, chests, crate,
barrel, lantern, brazier with fire, rope, two tiles, panel, buttons, icons and a lit scene in about 15 seconds.
Run `uv run scripts/world_set.py example > spec.json`, edit, run. Write code only for pieces it does not have:
`from world_set import stone, plank, iron, shape, theme` gives ready materials. `scripts/inkworld.py` is the drawing tool under it. Characters: `ink.md`. Clean flat vector look: `vector.md`.

    from inkworld import *                                         # uv run --with pillow --with numpy --with scipy python set.py
    w = World(512, 512)                                            # final pixels; transparent; light from the top left
    w.part(rect(20, 20, 400, 200, 10), "#5b5963", bevel=9, ink=10, facet=.9, seed=1)
    w.crack([(300, 20), (270, 70), (280, 110)], 8)
    w.save("block.png")

## Tools

| Call | Use |
|---|---|
| `part(points, face, light, dark)` | one stone, plank, plate or pane. `top=` shows an upper plane, `curve_=` makes it round like a column, `facet=` adds flat brush planes |
| `rect`, `oval`, `curve`, `strip`, `soften`, `wobble` | outlines. `strip` turns a line into a bar, `wobble` makes a hand-cut edge |
| `line`, `wash`, `crack`, `ball` | ink or lead lines, patches of colour, damage, rivets. They stay inside the last part |
| `rope(points, width)` | twisted rope along any line |
| `glow`, `light`, `relight`, `grid` | light added at the end |
| `tile(w, h, draw, background)` | seamless tile; `draw(world, dx, dy)` moves every piece by dx, dy |
| `paste(picture, x, y, height)` | put finished sprites into a scene |

## What makes it look painted

- Flat face plus a narrow, crisp bevel: light on the top and left edges, dark on the right and bottom. 5 to 9 px, never a soft airbrush edge.
- Ink lies outside the piece. Leave 4 to 8 px between stones and let the dark background be the joint.
- Low contrast inside a face: strokes change the tone by 3 to 5%. Mix two or three slightly different stone colours. More looks dirty.
- Wood: one lighter streak, thin dark grain lines with pointed ends, a wobbly end, a lit edge under each plank line.
- Cut gems and metal icons: `bevel=` at least half the width of the part, `hard=.9`. The bevels meet in a ridge.
- Stained glass: one part for the whole pane, `wash` for each colour, then lead lines 8 to 11 px on top. Never outline each piece twice.
- Knots: draw each visible loop as its own part from back to front, with 2 to 3 twist lines. A rope path that crosses itself looks wrong.
- Fire, sparks, beams and light have no ink. Fire is four nested shapes from dark orange to cream that sway with sine waves, so it loops.
- Shadows between parts only fall on what is already drawn. On a transparent sprite nothing spills outside.

## Lighting a scene

1. Draw everything in its normal daylight colour and place it.
2. Multiply by a dark blue ambient light (about #39465f) plus light spots: cool from the window, warm from fire and lamps.
3. Break the edge of each light with `planes()`, about 30 to 40% strength. This gives angular brush marks and not a smooth gradient.
4. Add a little light on top around flames, lamps and glass. Limit a glass glow to the shape of the glass.
5. Keep a third of the picture dark. Give the darkest corner no detail.

For a game, export the pieces unlit and use the engine's lights. The painted scene is for menus and store pictures.

## Practise on a reference

1. Copy the originals to a work folder. `scripts/look.py grid` to read corner points, `look.py tones` for colours, bevel and ink width.
2. Redraw, then `uv run scripts/art_set_score.py originals/ mine/ sheet.png`. It prints which area to move and how far.
3. `scripts/look.py overlay` for the one or two pictures that stay weak.
4. Stop after three rounds or when a round gains less than 1 point. Then make a new design with the same rules.

Practice result, 19 pictures: 87% on average (shape 96, colour 94, detail 71). Tiles, light and panels 92 to 99; doors, windows and
backgrounds 83 to 89; carved corners, facets, knots and thin ornaments 71 to 83. Detail stays lower because random brush marks never line up.

Limits: carved leaves and scrolls, cloth folds and organic shapes still look simpler than hand-painted ones. Give those the most rounds.
