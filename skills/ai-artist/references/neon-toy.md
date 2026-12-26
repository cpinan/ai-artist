# Neon toy 3D

Chunky dark-navy models with pale worn edges, thin dark gaps and a few glowing lines; bright flat planets, clear tunnels, mint HUD plates.
For arcade racers, runners and space games. No image model. Measured on one asset sheet of the owner; rebuilt with a new design.

    uv run scripts/neon3d.py example > spec.json          # 26 pieces; edit names, colours, sizes, views
    uv run scripts/neon3d.py spec.json -o out/            # models/*.glb, views/*.png, kit.json; about 45 s. --only ship,gate for less
    uv run scripts/neon2d.py hud example > hud.json && uv run scripts/neon2d.py hud hud.json -o ui/
    uv run scripts/neon2d.py fx -o fx/ --colours pink,mint,blue
    uv run scripts/board.py board.json -o board.png       # only if the user wants one page that shows everything

## Numbers

| | Target |
|---|---|
| Brightness 10/50/90% of the full sheet | 30 / 52 / 146: mostly dark |
| Strong accent colour | 3% of the picture. More, and nothing leads the eye |
| Dark line around parts | 0.4% of the sheet height; `line` 0.0035 of the model size |
| Body | navy `#2b2d4c`, lighter panel `#3f4270`, dark hollow `#1c1b2e` |
| Edges | the same colour 30% nearer to pale blue-white, on every bevel |
| Signal colours | pink `#ff3d9e`, mint `#3dffa0`, blue `#2fb4ff`; amber `#eda020` with dark stripes; dull red `#9c3b52` for traffic |
| HUD plate | `#e3f7ea` with text `#12203a`: contrast 14:1 |

## Rules

1. **Large simple masses.** Two or three main shapes with cut corners, then straps, vents and lamps. Nothing thinner than 2% of the model.
2. **Pale bevels do the drawing.** Without them a dark model on a dark background is a black patch.
3. **Glow has a job.** Lane, arrow, lamp, engine, pickup. Never as decoration on a hull. Keep one meaning for each colour in the whole game,
   for example mint = safe or repair, pink = boost or your own team, blue = direction, amber stripes = do not touch.
4. **Lamp = pale core, strong colour around it, soft light in the air.** The core stays pale; the light takes the full colour.
5. **Satin, not chrome:** roughness 0.5, no metal. Only the glass shines, with 3 or 4 fixed streaks.
6. **Different kinds of thing, different outline:** wedge = player, box with stripes = barrier, spikes = danger, ring = pickup.
7. **Planets are the only large bright areas**, flat with two or three tones, far from the lane.

## The kit

- Kinds: ship, police, road, tube, gate, toll, mine, hauler, pickup, planet, tower, portal, rock, crate, barrel, beacon. A new kind is a function of 10 to 40
  lines in `neon_build.py`, added to `KINDS` and to the list in the `neon3d.py` help text. Give the player's ship its own shape: do not ship the example.
- Roads and tunnels: the origin is in the middle of the entrance, on the driving surface (tunnels: on the centre line). `kit.json` gives `next`:
  where the next piece goes and its heading. Keep length, radius and rise multiples of one number, such as 4 m. `check.py` warns about
  the origin of these pieces; that is intended.
- Every opaque face points at one small palette picture, so a model is one material. Glass and planets add one each. All pieces of a spec have
  the same `palette.png`: in the engine let them share one material, and they can be drawn together.
- The soft light is only in the pictures. In an engine switch on glow/bloom with a threshold near 1, or put a soft picture behind the lamp.
- `police`: `siren` = both, red or blue lights that side only. Export red and blue and swap them for a flashing siren; at most 3 flashes a second.
- `toll`: `open` = arm angle 0 to 85; the signal turns from a red cross to a mint arrow above 45 (`go` sets it by hand). `width` = clear lane, 4.6 m fits the
  4 m road. To animate: export `part` = `frame` and `part` = `arm`. The arm has its origin on the hinge, which sits at (width / 2 + 0.45, -0.72, 1.05)
  in Blender axes; in Godot that is (width / 2 + 0.45, 1.05, 0.72), turning around Z.
- `views`: hero, nose, front, back, side, top, high, low, face.

## Not included

A Y-shaped tunnel, the overhead sign and damaged versions. The glass has no refraction. The models are not tested in an engine or on a phone.

## With an image model instead

For `paint.py` or an external AI, one line for the look (untested): "chunky toy-like 3D game asset, satin dark navy body panels, pale worn bevel edges, thin dark
panel gaps, few emissive neon strips, soft studio light, single object". Write the colours of each part in the description of the subject.
