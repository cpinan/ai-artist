# Tables in `art/ASSET_INDEX.md`

`build-pack.py` reads these four tables and one line. Status is `MISSING`, `REDO` or `DONE`; `DONE` gets no prompt.

**Assets** (one row per key pattern; `//` separates the poses of a multi-frame row; start Notes with `Edit:` for an edit of the base)

| Key | Master | Game | Pivot | Prio | Status | Base | Notes |
|---|---|---|---|---|---|---|---|
| player_idle_down_00 | 1024x1024 | 160x160 | feet | P0 | DONE | ref_gameplay | The player, full description. Calm standing pose |
| player_walk_down_00..03 | 1024x1024 | 160x160 | feet | P1 | MISSING | player_idle_down_00 | Left foot forward // Right foot passing // Right foot forward // Left foot passing |

**`## Sheets`** (keys in cell order, row by row; `-` is an empty cell)

| Sheet | Master | Cols x rows | Attach | Step | Status | Keys |
|---|---|---|---|---|---|---|
| player_walk_sheet | 1536x1024 | 4x3 | player_idle_down_00, player_idle_up_00, player_idle_right_00 | 1 | MISSING | player_walk_down_00..03, player_walk_up_00..03, player_walk_right_00..03 |

`Singles: ref_gameplay, player_idle_down_00, env_floor` is one line with every key that is its own image.

**`## Batches`** (one prompt per row; When is `BASE`, `CATALOG` or `LATER`; Attach `-` means nothing)

To redo a sheet, set its row in `Sheets` and the rows of all its keys to `REDO`. The script stops when they disagree.

`REDO` images leave their row and go into a FIX prompt by themselves. Accepted images that another image needs are attached
automatically, also when they are not in the Attach column.

| Prompt | When | Images, in order | Attach |
|---|---|---|---|
| 1 | BASE | ref_gameplay, player_idle_down_00, player_idle_up_00, player_idle_right_00, env_floor | - |
| 2 | CATALOG | player_walk_sheet, player_attack_sheet, player_extra_sheet | player_idle_down_00, player_idle_up_00, player_idle_right_00 |
| 3 | CATALOG | env_wall, env_props_sheet, fx_sheet | ref_gameplay, env_floor |

**`## Expected results`** (one row per image, plus `setup`; size and background are added by the script)

| Prompt | Makes | Expected |
|---|---|---|
| player_walk_sheet | player walking, 12 figures | 12 figures in 4 columns and 3 rows: front, back, right side. Reject if figures touch or the legs barely change. |
