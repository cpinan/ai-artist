# Animated 3D animals

## A dog: use the tool

    python3 scripts/dog3d.py example --look calico > dog.json      # also: chocolate, tan, grey
    python3 scripts/dog3d.py dog.json -o art/generated/dog          # realistic, for PS4-class games. About 1 minute
    python3 scripts/dog3d.py dog.json -o art/generated/dog_n64 --retro      # late-1990s style. About 10 seconds
    uv run scripts/check.py art/generated/dog --triangles 90000     # without --triangles for --retro

Do not write a new model for a dog. Change the spec, run, view `preview/turnaround.png` and `preview/face.png`, change the spec again with
`--only coat` (keeps the shape, use it for everything except `head` and `muzzle`). The tool refuses a faulty spec and says why.

| Key | Meaning |
|---|---|
| `colours` | `base`, and if needed `second` and `third`, as `#rrggbb`. Give the colour you want to see; no pure white or black |
| `patches` | Spots: `colour`, `at` [x, y, z] in metres, `size` [x, y, z] as radius. The first metres to know: x above 0 is the dog's left; y -0.2 is the shoulder, 0.2 the hip, above 0.3 the tail; z 0.45 is the back, 0.3 the belly, under 0.15 the lower legs |
| `face` | Colour of the `left` and `right` half with its ear; `blaze` = stripe in the base colour; `muzzle` = muzzle in the base colour |
| `socks` | Height of the socks in the base colour, 0 to 0.28; 0 = none. `tail_tip`: tip in the base colour |
| `hair` | Length, 0.4 (smooth) to 1.6 (fluffy). `head` 1.1 to 1.3 and `muzzle` 0.65 to 1.0 change the shape |
| `eyes`, `collar` | Colours. `collar` null = no collar |
| `retro_spots` | Optional, only for `--retro`: spots by hand. Without it they come from `patches` |

**Say this to the user:** the body is always a hound with hanging ears. The spec changes its coat, not its breed. Upright ears, short legs or a
flat face need the shape itself changed, see below. The mouth does not open, and there is no lighter version for far away.

| | Realistic | `--retro` |
|---|---|---|
| Triangles | about 76,000, of which 51,000 hair | about 800 |
| Textures | 2048 colour, normal, occlusion/roughness; hair and eye pictures | 64x64, 16 colours, linear filter |
| Bones, clips | 37; idle, walk, trot, run | 16; idle, walk, run |
| Speed without sliding paws | walk 0.38, trot 0.98, run 2.4 m/s | not measured |

## Another animal or breed

Copy `scripts/dog3d/` and `dog3d.py` into the project and change them there. Work in this order, and look at a picture after every step:

1. **Shape, `sculpt.py`.** Ellipsoids (`ell`) and tapered limbs (`limb`) that melt together. View it in grey clay from six sides **before** anything else.
   A long neck, a thin muzzle and a small head make every dog look like a greyhound.
2. **Joints, `assemble.py`.** `B`, `HIND`, `FRONT`, `TL`, `EAR` must lie inside the new shape. Same names, new places.
3. **Hair direction, `shape.py`**, then the coat, `coat.py`: nose, lips and eyelids are painted at places in head space.
4. **Movement.** Legs are solved from the paw upwards, so a planted paw stays planted. `LEG TOO SHORT` must be 0: lower the body or shorten the stride.
5. **Low-poly version:** `retro_model.py` is a list of tubes. Eyes and nose are drawn in the texture.

## Faults that happened, and their cause

| Seen | Cause |
|---|---|
| Hair looks like feathers or scales | Strands too wide, or all of one length. Thin strands, 35 to 97% of the card, root as bright as the coat |
| Staring eyes | Bright iris, visible white, round opening. Dark brown iris to the edge, large pupil, lower upper lid |
| Thin dark lines on the body | Colour did not reach past the UV borders, or a wrong mask for them |
| Hard triangles around the eyes | The reduction took triangles from the face. Protect face and paws |
| Light comes from the wrong side | Normals point inwards |
| Toes sink into the floor | The paw must turn around the tip of the toes, not its middle |
| Model has "no tangents" | Faces with more than four corners: triangulate |
| Floor or sky in the preview | Not wanted: transparent, only the animal |

## Which Claude model

The tool makes the same dog whichever model runs it. A new animal needs judgement of shape from pictures: use the strongest model for that.
