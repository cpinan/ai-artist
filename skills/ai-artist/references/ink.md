# Drawing with code: inked cartoon characters

`scripts/ink.py` draws thick-outline, softly painted 2D art from shapes. No image model.
Use it when one design must stay the same in many poses, or when a painted picture gets the design wrong.
Use `paint.py` for one-off pictures, backgrounds and rich textures.

    from ink import Canvas, spline, move, joint      # uv run --with pillow --with numpy --with scipy python hero.py
    c = Canvas(1100, 1240, line=24)                  # 4 units = 1 pixel at normal size
    c.part((shadow, base, light), poly=[(x, y), (x, y, 1), ...], lines=[(points, width, (start, end))], seed=1)
    c.part(tones, limb=([shoulder, elbow, hand], [80, 100, 76]), seed=2)
    c.image(310).save("hero.png")                    # 310 pixels high, transparent

- Points make a smooth closed curve. A third value `1` makes a sharp corner.
- Draw from back to front. Each part gets its outline, volume, top-left light, brush grain and a soft shadow on the parts behind it.
- `patches=[(points, amount)]` make flat planes: hammer faces, crystal facets, muscle highlights.
- `soft=[(points, width, darkness)]` are creases that are not ink: knuckles, folds, hair.
- Write the figure as a function of a pose dictionary. Give shoulder, elbow, hand, hip, knee and ankle as plain coordinates, read from the target picture: x from the middle, y from the ground. This matched much better than calculating the joints.
- Put the draw order in the pose too. A raised arm goes in front of its shoulder plate; in a squat the legs go in front of the skirt.
- Mix two poses for in-between frames. `joint()` can find an elbow or knee when there is no target.
- Give every part a fixed `seed`, or its grain flickers between frames.

## Method

1. Measure the target: `uv run scripts/study.py folder -o study/` gives line width, three tones per colour and grain, and cuts out every figure. The user's folder is `~/Documents/ArtReferences/training/`.
   Then zoom in 3 times on two or three figures. Look at how hands, creases, plates and shadows are drawn, not only at the colours.
2. Draw the idle pose first. Compare: `uv run scripts/art_compare.py target.png mine.png --side side.png`. Look at the picture too.
3. Correct the largest difference, then compare again. Aim for overlap 0.90 and colours within 12.
4. Only then add poses. Look at every frame: arms fold wrongly when a hand comes close to its shoulder.
5. Attack timing: crouch, wind up, hold, hit in one frame, hold, recover. Keep the feet still.
6. Only copy a design the user owns. For other references, match the style numbers, not the character.

The world around the character (walls, props, UI, light) is drawn with `inkworld.py`; see `inkworld.md`.

Limits: each new view (front, back, side) needs its own head, body and poses; limbs, hands, boots and tools can be shared. Hands and faces need the most rounds.
