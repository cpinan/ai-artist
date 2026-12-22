# Work with less effort

Measured on the long session that built this skill: about 690,000 tokens written, 85 throw-away scripts that only put pictures side by side,
24 guide screenshots and 23 Godot runs written by hand, 34 commit steps. The tools below replace that. Use them, do not write them again.

## Which tool

| Step | Command |
|---|---|
| See a folder, compare, zoom, read coordinates, read colours | `uv run scripts/look.py sheet / pair / crop / grid / overlay / tones` |
| Measure a new style | `uv run scripts/study.py folder -o study/` |
| Make a painted cartoon set | `uv run scripts/world_set.py spec.json -o out/`; new kinds of prop with `inkworld.py` |
| Score practice, and learn which lines to move | `uv run scripts/art_set_score.py originals/ mine/ sheet.png` |
| Check finished assets | `uv run scripts/check.py out/` |
| Load them in Godot and record a demo, only when asked | `uv run scripts/check.py out/ --demo demo.gif` |
| Save the prompt, update the list of all prompts | `python3 scripts/publish.py prompt ...` |
| Add an example to the guide, look at one section | `python3 scripts/publish.py example ...`, `guide --show "Heading"` |
| All checks and the local commit of this skill | `python3 scripts/publish.py release -m "..."` |

## Rules

1. **Spec before code.** A set is a 1 KB JSON file. Write Python only for a shape no tool has, about 20 to 40 lines for each prop.
2. **Reuse a new prop.** If it could serve another game, add it to `world_set.py` as a named piece.
3. **Snapshot the references** into a work folder first. Another session may change them while you work.
4. **Text before pictures.** Read the scores, hints and tones first. View one combined picture a round, at most 1400 px wide.
   Zoom in only where a number or the picture looks wrong.
5. **Three rounds at most** on one reference set. Round 1: shapes and colours. Round 2: the printed hints. Round 3: the worst two pictures.
   Stop earlier when a round gains less than 1 point. Then report the score, also when it is under the target.
6. **Do not chase the detail score.** Random brush marks never line up. Shape and colour show if the drawing is right.
7. **Only redraw what changed.** Use `--only` in `world_set.py`, or names after the script. Draw pieces in parallel, at most 5 at a time.
8. **Edit the source file.** After a failed text replacement, read that part of the file again instead of guessing.
9. **Stop on bad input before starting workers.** An exit inside a worker process hangs the whole run.
10. **A finished job has** the assets, one preview, `prompt.txt`, the output of `check.py`, and one commit. Nothing else is needed.

## A normal job

    uv run scripts/world_set.py example > spec.json        # change colours, motifs, icons and scene
    uv run scripts/world_set.py spec.json -o sprites/
    uv run scripts/check.py sprites/                    # Godot demo, if asked: --demo demo.gif
    uv run scripts/look.py sheet sprites/                   # view this one picture
    python3 scripts/publish.py prompt . --request request.txt --commands commands.txt
