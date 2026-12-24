# UI, onboarding, accessibility

## Text and contrast
- [S xag102] Contrast 4.5:1 text and gameplay information; 3:1 large or inactive; 7:1 high-contrast mode. Over busy art measure the worst area.
- [S xag101] Minimum text body height: mobile 18 px at 100 DPI (scales with DPI), PC 18 px at 1080p, console 26 px at 1080p. Scales to 200%.
- [S xag102] Text is not baked into images (logos excepted). Also required for localisation.
- [S xag102] No information by colour alone (`measure.py stills` colorblind views).

## Motion and photosensitivity
- [S xag117] Shake, bob, motion blur: off switch or intensity slider.
- [S xag118] Flash limits, see `vfx.md`.

## Touch
- Android 48x48 dp with 8 dp spacing; iOS 44x44 pt default, 28 minimum. [S android, apple]
- [H] Thumb reach: frequent actions low; nothing under notch or system gestures.

## Usability [S nngroup-heuristics]
Status visible; input acknowledged at once; undo for mistakes; confirm only irreversible actions; plain error messages; show controls in context; progressive disclosure; platform conventions; remappable controls where relevant.

## Onboarding
- [S apple] Teach by playing, not by walls of text.
- [H] First meaningful action within about 30 s; tutorial skippable; pause and mute reachable.
