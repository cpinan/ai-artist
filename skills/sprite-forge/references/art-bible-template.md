# Art Bible

Single source of truth for this project's art. Every generator reads this.
Copy to `art/ART_BIBLE.md` and edit. Change it only on purpose, with a dated note below.

Scripts read the `yaml` block: simple `key: value` lines only. `palette` is a named
palette (`sweetie16`, `pico8`, `endesga8`, `gameboy`) or a quoted hex list with no
spaces, e.g. `"#1a1c2c,#b13e53,#f4f4f4"`. Unquoted hex is read as a comment and lost.

```yaml
style: "flat pixel art, chunky readable shapes, 1px dark outline"
palette: sweetie16
base_resolution: 48
base_seed: 20260816
light_direction: top-left
projection: side-on
outline_rule: 1px dark
pivot_convention: bottom-center characters, center items
animation_fps: 12
negative: "photorealistic, blurry, text, watermark, drop shadow"
```

## Semantic colours

Fill in the palette entry for each. Never reuse one for another meaning.

| Meaning | Colour |
|---|---|
| danger / enemy attack | |
| correct / safe / go | |
| timer / warning | |
| reward / celebration | |

## Readability

- Silhouette first, colour second, detail last.
- Background is calmer (less contrast, less saturation) than the playfield.
- Background never contains shapes that look like obstacles or pickups.

## Changes

- YYYY-MM-DD: created.
