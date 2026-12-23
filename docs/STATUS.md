# STATUS — AI Artist

_Last updated: 2026-12-22 · branch `main` · 0 uncommitted files_

## Next action
Rebuild one game's prompt pack, put its Prompt 1 in a ChatGPT Project, send the BASE prompts and note what ChatGPT gets wrong.

## State
- One private repository with the skill, 8 helper skills, `setup.sh`, `selftest.sh`, README and HTML guide.
- README lists all prompts by topic and all commands; `tests/readme.py` fails when a named tool, option or link does not exist.
- HD painting works: `paint.py hd`, `--kind effect`, `assets.py cutout --soft`, `check.py --hd`.
- Prompt pack writes orders for ChatGPT with lettered attachments, a no-redesign rule and `EDIT:` messages.
- Few sends: Prompt 1 goes in a ChatGPT Project once; one FIX prompt per character and one for the rest.
- Godot is optional: work and judge in Blender and with GIFs.
- Not built: jointed 2D characters, light maps, layered HD backgrounds, a check for mixed pixel density in a set.

## In flight
Nothing in flight.

## Verify
```bash
bash selftest.sh
```
PASS 2026-12-22 (all parts, about 1 minute). Before a commit: `python3 skills/ai-artist/scripts/publish.py release -m "message"`.

## Open questions
- Next HD step: `rig2d.py` and `maps2d.py`, parts 2 and 3 of `docs/REVIEW-HD-2026-12.md`. The owner has not decided.
- Four games still have packs in the old format. The owner decides when to update them; each needs a new chat, because Prompt 1 changed.
- The 2026-12-22 pack commits are not pushed.
- `PART = 8` in `build-pack.py` would cut `next` messages; try it on one real catalog first (6 images proven).
- Not tested: the new pack wording in ChatGPT, catalogs over 6 images, the ChatGPT Project setup (instruction length limit unknown), real Homebrew installs through `setup.sh`, a second Mac.

## Do not redo
- Relying on images stored in a ChatGPT Project: users report they are not read. Attach them to each message.
- `paint.py --size 2048`: it only stretched the picture. Use `hd`.
- "Transparent, or magenta" for sheets: every sheet measured in one game came back on a flat colour. Sheets now order magenta directly.
- Words with two meanings in paint prompts: "tuxedo" and "suit" gave a business jacket. Describe what is visible.
- Pushing with a short time limit: it cut git and left an `ssh` process. Push in the background, then compare the commit on GitHub.
