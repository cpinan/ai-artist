# Good practice for game art

Read it when starting a set, and before calling one finished. Facts have a source; lines marked *(ours)* come from work with this skill.

## Order of work

1. **Goal first:** camera, size on screen in pixels, background, what the player must notice first. A detail smaller than 2 px there is noise *(ours)*.
2. **Block out** with plain shapes and test them at game size, before any texture. Changes are cheap here.
3. **One finished piece** of each kind, approved, then the rest of the set. Then compare all pieces on one page (`look.py sheet`).
4. Final colour and glow come last. If it does not read in grey, colour will not save it.

## Reading at a glance

- Order of attention: player, enemies and danger, things to use, background. Give the strongest contrast to the first, the least to the last.
- Outline first, then light and dark, then colour. Two things with different meaning need different outlines.
- Save strong colour for what matters. Riot keeps environments muted, and gives effects the widest range [1].
- Rest areas: put detail in one or two places, leave the rest calm.
- Contrast of HUD parts and important objects with what is behind them: 4.5:1, for large ones 3:1 [2]. On changing backgrounds use a plate or an outline.
- Never colour alone: add an icon, a shape or a text [3].
- Smallest text: 26 px on a TV at 1080p, 18 px on a PC at 1080p; on phones 18 px for each 100 DPI, so 72 px at 400 DPI [4].

Check: `uv run scripts/readable.py look sprites/ --back level.png --height 64 -o read.png` and `readable.py text "#front" "#back"`.
Use the real height on screen and a real screenshot. A dark object on a dark level gets a WARN: decide if it should stand out.

## Effects

- Main part: bright, sharp outline, shows the true hit area. Second part: dimmer, softer, only flavour [1].
- Size, brightness and colour follow the importance of the action. A weak hit must not look like the final blow [1].
- Time curve: short warning, peak within the first quarter, then a clean fade. Never linear [1].
- No pure black, and white only in the flash of the peak. Few layers of transparency [1].
- A flying thing is brightest and sharpest at its front edge [1].
- **Flashes can cause seizures.** Not more than 3 a second when they cover 20% of the screen or more; a flash is a change of 10% of full brightness. Strong red
  is worse [5]. Check: `readable.py flash sheet.png --frames 12 --fps 24 --screen 0.3 --loop`. It is a first test, not a certificate.

## Building sets (from the Skyrim team) [6]

- Fix the footprint first. Other footprints are multiples of it, or a loop does not close: 512 and 256 fit, 384 does not.
- The snap step is as large as possible, usually half the footprint.
- A piece stays inside its footprint and touches the edge only where it joins.
- One rule for the origin in the whole kit: normally on the ground in the middle; for pipes and roads at the joint.
- Test before adding detail: close a loop, stack two pieces, put two side by side, build something the kit was not made for.
- Name variants `_01`, `_02` from the start. Hide repetition with loose pieces, light and different props, not with more kit pieces.

## Cost, mainly on phones

- Triangles go where they change the outline, and to near things. No tiny or long thin triangles. Under 65,535 vertices a mesh [7].
- Put small textures in one atlas and share materials: things with one material can be drawn together. Plan the atlas before the UVs [8].
- Texture sizes are powers of two, with mipmaps for 3D (33% more memory); none for UI or for things at a fixed distance [8].
- See-through layers on top of each other are drawn again and again: small quads, few layers, trim the empty border *(ours)*.
- One texture density in the whole set. A sharp crate beside a blurred wall looks like two games *(ours)*.

## Handing over

- File names: `kind_name_variant_state`, lower case. Real size in metres, transform applied, origin by the rule, forward direction written down *(ours)*.
- Deliver empty UI plates. Text belongs to the game, so it can be translated and enlarged *(ours)*.
- Keep the source and the spec beside the export. Never edit an export *(ours)*.

## Sources

1. League of Legends VFX style guide, read in the summary by [VFX Apprentice](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips); the original PDF could not be opened
2. Xbox Accessibility Guideline [102, contrast](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/102)
3. Xbox Accessibility Guideline [103, more than one channel](https://learn.microsoft.com/en-gb/gaming/accessibility/xbox-accessibility-guidelines/103)
4. Xbox Accessibility Guideline [101, text](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/101)
5. Xbox Accessibility Guideline [118, photosensitivity](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/118)
6. J. Burgess, N. Purkeypile, [Skyrim's modular level design, GDC 2013](http://blog.joelburgess.com/2013/04/skyrims-modular-level-design-gdc-2013.html)
7. Android, [geometry](https://developer.android.com/games/optimize/geometry)
8. Android, [textures](https://developer.android.com/games/optimize/textures)
