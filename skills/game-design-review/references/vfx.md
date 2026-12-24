# Particles and VFX

Scope: `riot-summary` rules come from a MOBA with many overlapping effects. Apply them fully to crowded combat; elsewhere use them only where effects compete with gameplay. Timing leads apply to effects the player must notice or react to.

## Readability
- [S riot-summary] Primary element: high value, clear silhouette, opaque, one focal point. Secondary: dimmer, more transparent, simpler, calmer.
- [S riot-summary] Size and punch match importance: a basic hit never reads like an ultimate.
- [S riot-summary] Avoid pure black and pure white in the body; keep the value spike for the instant of impact.
- [S riot-summary] Environment muted, VFX gets the highest saturation. One dominant hue plus a restrained accent.
- [S riot-summary] Colour meaning consistent (heal, frost, fire) and never the only cue [S xag102].
- [S riot-summary] Clear shapes, no pile of stacked soft alpha or noisy detail.

## Timing
- [S 80lv, vfxapprentice] Three phases: anticipation, impact (peak value and saturation early), dissipation (fades, does not linger).
- [S vfxdoc] To be noticed: 0.25 s lead or more. If the player must react: 0.65 s or more.
- [S vfxdoc] Mix 3 sizes, 3 speeds, 3 rhythms.
- [S vfxdoc] Repeated effects vary; identical repeats read as fake.
- [S gameanalytics] The more common the action, the simpler the juice.

## Performance
- [S 80lv] Low overdraw, short lifetimes, small flipbooks, reused grayscale textures. Check particle count at the busiest moment.
- [H] No emitter left running off screen or after its cause ends.

## Safety
- [S xag118] No more than 3 flashes per second over about 20% of the screen (`measure.py flash`). Failure is a Blocker.
