---
name: game-design-review
description: "Review a game's art, scenes, animation, particles, game feel and UX against its own style, and write an improvement report. Use to critique look and feel or asset quality."
---

# Game Design Review

Judge the game against **its own** style and pillars, not against your taste. Never edit game files.

## 1. Build the profile (before judging anything)
Read README, design docs, store copy and a few screens. Write down:
- genre, platform, input (touch / pad / mouse), audience
- art style (see `references/art-style.md`), then its row in `references/style-matrix.md`
- genre row in `references/genres.md`; camera and projection
- 2 to 4 design pillars, specific ones (`references/design-pillars.md`)

If the project states no pillars, propose them, label them "inferred", and say the report depends on them.

**Precedence when rules conflict:** safety and accessibility, then stated pillars, then style, then genre, then general rules.
A deliberate break that serves a pillar is not a finding; put it under "Keep". A rule outside its scope (see the scope line in each reference) is not a finding either.

## 2. Gather evidence
No finding without evidence: a screenshot, a video timestamp, or `file:line`.
- Stills: main menu, core gameplay (calm and busiest moment), win/lose, settings.
- Motion: a screen recording of 20 to 60 s with real play. Stills cannot judge animation, particles or feel.
- Code and data: tween durations, easing, shake, hit-stop, particle counts and lifetimes, font sizes, button sizes.

Android: use an emulator, never a physical phone. Pick its serial from `adb devices` (`emulator-NNNN`) and pass it every time:
`adb -s SERIAL exec-out screencap -p > shot.png`, `adb -s SERIAL shell screenrecord --time-limit 30 /sdcard/r.mp4`, then `adb -s SERIAL pull`.
Web: browser screenshots. Desktop or engine: ask the user for captures if you cannot run it.

**Validate captures before judging them.** Run `measure.py captures *.png`, open each one, and confirm that it:
- shows real gameplay from the current build (compare its date with the last change to scenes and code);
- is not a duplicate, a loading frame, a broken render or a debug view;
- is a capture, not a marketing composite. Trailers and store art count only for style, not for feel or UI.
A capture that fails goes under "Not reviewed", never into the scores. If the game itself renders broken, that is the finding.
Never claim to have seen motion you only inferred from code.

## 3. Measure (needs ffmpeg and python3, no packages)
`S` is this skill's folder. Write output outside the game repo.
```bash
python3 S/scripts/measure.py stills shot.png OUT/        # grayscale, squint blur, palette, colorblind views
python3 S/scripts/measure.py contrast '#ffffff' '#3a6ea5'
python3 S/scripts/measure.py captures a.png b.png        # duplicates and near-empty captures
python3 S/scripts/measure.py flash run.mp4               # luminance and red flashes (not a certification)
python3 S/scripts/measure.py frames run.mp4 OUT/ --start 3 --dur 1 --fps 20   # contact sheet of a moment
```
Open every image produced and look at it.

## 4. Review by area
Read only the references the game needs.

| Area | Reference |
|---|---|
| Style consistency, assets | `references/art-style.md` |
| Composition, value, colour, lighting | `references/scene.md` |
| How this style changes animation, VFX, UI, light, feel | `references/style-matrix.md` (always) |
| What this genre needs | `references/genres.md` (always) |
| Animation | `references/animation.md` |
| Particles and VFX | `references/vfx.md` |
| Game feel, audio feedback | `references/game-feel.md` |
| UI, onboarding, accessibility | `references/ux-accessibility.md` |
| Core loop, pillars | `references/design-pillars.md` |

For missing, unused, oversized or unlicensed asset files use the `asset-audit` skill if it is installed; do not redo it here.

Rule tags: **[S]** comes from a published source (`references/sources.md`). **[H]** is a starting heuristic, not a standard: report it as a suggestion and say so.

## 5. Report
Write `docs/design-review/YYYY-MM-DD.md` in the game repo (or where the user says).

```markdown
# Design review: <game>, <date>
## Profile            genre, platform, style, pillars (stated or inferred)
## Verdict            3 lines: strongest thing, weakest thing, first change to make
## Top 5 changes      ranked by player impact / effort
## Scores             area | 0-3 or "not reviewed" | one-line reason
## Findings           per area, table: id | severity | evidence | problem | fix | effort | rule [S/H]
## Keep               what already works for this style
## Not reviewed       what had no evidence, and what to capture next
```
Severity: **Blocker** (accessibility harm, unreadable gameplay, seizure risk), **Major** (player notices and it hurts), **Minor** (polish).
Scores: 0 broken, 1 weak, 2 solid, 3 strong for its style.
Each fix is concrete: a value, colour, duration or asset change, not "improve the feedback".
If a fix needs new art or sound, name the `ai-artist` skill as the route.
