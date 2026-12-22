---
name: ai-artist-pack
description: "Build a copy-paste prompt pack for an external AI artist (2D or 3D game art). Use to brief or prompt an AI artist, or when the artist replies BLOCKED."
---

# AI artist pack

Output: one `art/AI_ARTIST_PACK.md` that the owner pastes, prompt by prompt, into an external image or 3D
AI. That AI cannot read the repo, so the pack is self-contained. The owner does this by hand: **few prompts
matter as much as good prompts.** One prompt per image grew to 150 prompts and was rejected (2026-12-22);
the same art fits in about ten.

## Step 1: pick the track
- **2D** (sprites, tiles, UI, FX): needs `art/ART_BIBLE.md` and `art/ASSET_INDEX.md`. Missing bible
  -> read `../sprite-forge/SKILL.md` (owns the bible template and asset verification), then return here. This
  skill owns only the prompt pack format.
- **3D** (models, rigs, textures): same two files, using `references/3d-bible-sections.md` as the
  required bible sections. Same stages, but no sheets: one model per file, up to three files per prompt.
Both missing -> create the bible and index first. Do not invent style in the pack. Ask for the look of the
main character before writing prompts: clothes, colours, headgear. A wrong guess costs a full round.

## Step 2: the stages
| Section | Prompts | Holds |
|---|---|---|
| **SETUP** | exactly one, Prompt 1 | role (`references/role-prompt.md`), project brief, whole art bible. Reply: `Ready.` New chat only |
| **BASE** | 2 to 4 | the images every other image copies |
| **NOW** | 1, or a few | the next batches to run |
| **LATER** | the rest | batches that wait until the owner accepts what is above |

No asset list and no template prompts: every order already carries its file names, sizes and subjects.

**BASE, in this order:**
1. Look targets: one mock gameplay screen and, if there is a menu, one mock menu screen. Never shipped.
2. Anchors: each main character standing, one image per drawn view (front, back, right; left is a mirror),
   the main floor tile, and the main menu or UI piece.
3. Motion test: one walk sheet of the main character in all views.

Then stop. The owner judges whether the look can hold for the whole game. Only the owner passes this gate.
A character that is wrong in the first look target is fixed there, before any anchor.

**Production, NOW and LATER: sheets inside batches.**
- **Sheet:** one image with many sprites. One sheet per action with every view: rows are views, columns are
  frames. Also group icons, props, effects, button states and loose pieces. At most 16 cells, and each cell
  at least twice the size used in the game.
- **Single image:** whatever tiles, fills the screen or must line up with another image (floors, walls,
  backgrounds, a rope on a door, one changed pane in a window).
- **Batch:** one prompt that orders 3 or 4 separate images, 6 at most, sharing the same attachments. An image
  may build on an earlier image of its batch: write `IMAGE 1 of this message`.
- Order batches by what the game needs first. Do not order art for levels that may still change.

## Step 3: format rules
- File order: header, summary table, then the sections. `## Prompt N: 3 images`, one fenced block per prompt.
- **Summary table** at the top, one row per prompt: # | When | Makes | Attach | Save as.
- **Header:** which prompt to run now; write `next` if the AI stops early; ask for one image at a time if it
  merges images; the approval line for `BLOCKED:`. The AI must have an image or 3D tool switched on.
- **Around each block, outside the fence:** `Attach:` with exact file names and where each came from,
  `Save as:`, and one `**Expected result (`name`):**` line per image: count, grid, views, size, background,
  and the most likely fault to reject. Then `- [ ] done`.
- **Order text** starts `MAKE: generate N separate images now, one after another. Do not reply Ready. Do not
  combine them into one image. Do not wait for me between images. If you can only make one image per reply,
  make image 1 now, and make the next one each time I write "next".` Then the approved anchors and which
  image uses each, the shared rules once, and a section `IMAGE n: name` per image.
- **Sheet text:** columns, rows and figure count; what rows and columns mean; the pose of every cell; which
  hand holds what; `equal cells, one figure centred in each cell, the same ground line across each row, clear
  empty space between figures`; no grid lines or frames.
- **Walk frames:** name the planted leg and the lifted leg in every cell. The AI tends to swap or repeat the
  passing frames; swapped ones can be reordered when cutting.
- **Size and background (2D):** order sizes the tool really makes (1024x1024, 1536x1024, 1024x1536) and give the
  game size too. Transparent, or flat magenta `#FF00FF`; for glowing images flat black. The real size can differ
  (1254x1254 was seen), so scale by ratio.
- **3D:** tri budget, scale in metres, up axis, pivot, texture size, file format.
- Every order ends with one notes block for all images: tool, model, date, licence or plan terms that allow
  commercial use. The licence list needs it.
- Outer fence `~~~~text`, because the bible may contain ``` fences. No repo paths, hand-off steps or owner questions
  inside. No named game, studio or artist. No placeholders such as `[key]`: they cause `BLOCKED:`.
- Bible and orders must agree, or the AI blocks its own orders. Exempt sheets from "one image, one object" and
  from single-sprite sizes; exempt blank buttons from "no label plates"; let shards and windows use reserved colours.
- Story secrets stay out of the pack.

## `BLOCKED:` replies
A `BLOCKED:` line means the artist obeys the bible. Do not resend the same prompt and do not edit the
bible to dodge it. Find the cause:

| Reply says | Cause | Owner does |
| --- | --- | --- |
| `already exists`, `overwriting ... without explicit replacement approval` (seen 2026-12-21) | never-overwrite rule | send approval A, or skip the asset if no redo is wanted |
| anchor or frame 00 not approved (not seen yet; bibles that say "stop for the owner's approval" can cause it) | anchor gate | review the anchor, then send approval B |
| `unfilled placeholders`, `exact asset key` (seen 2026-12-21) | `[key]` was pasted as is | send the prompt again with the real names filled in; approval does not help |
| any other rule | the prompt conflicts with the bible | fix the prompt; approve an exception only if the owner wants it, and name the rule and the file |

Approval A, replace (the owner's working text, generalised):
```
I approve replacing the existing <key>.png. Generate it now with the same <W>x<H> canvas, <pivot/feet rule>, <facing/pose>, <must-have detail>. Follow the art bible. PNG only, then the notes block.
```
Approval B, anchor:
```
I approve <anchor key>.png as the anchor. Generate <next key> now. Follow the art bible. PNG only, then the notes block.
```
For 3D, use the real file name (`<key>.glb`) and replace the canvas with tri budget, scale and pivot.
Fill every `<...>` before giving the text to the owner. If the reply is still `BLOCKED:` for the same
reason, start a new chat with the current role prompt (rule 7 makes approvals binding), then resend.

**Prevent it when building the pack:**
- Copy role rule 7 as live text, never inside an HTML comment.
- The Status column of the index decides: `DONE` gets no prompt, `MISSING` gets one, `REDO` gets one with
  `I approve replacing the existing <file>.` inside the block. Set `REDO` only when the owner asked for it.
- Prompts that depend on an anchor state `I approve the attached ... as the anchor`. Tell the owner not
  to send them before accepting the anchor.
- Approval lets the artist generate. It does not overwrite the repo file: look at the old file and keep
  a copy before replacing it.

## Step 4: build it by script
Do not hand-paste. Copy `references/build-pack.py` to `tools/build_artist_pack.py` and adapt the parts named at its
top. It reads the role from `art/ARTIST_PROMPT_00.md` (a title line, a blank line, then the filled role text without
its first paragraph, which the script adds), the bible, and the tables described in `references/index-tables.md`.
It stops with a message when an image is lost, listed twice, ordered before its attachment, or has no expected
result. Mark the output "Do not edit" and rebuild after every bible or index edit.

## Step 5: finish, then refresh after every round
1. Run the script twice (same output), `open` the pack, and tell the owner only: which prompt to run, what to
   attach, what should come back, and where to save it.
2. When images arrive, look at each one, and at game size on the real background. Cut a walk sheet and play it as
   a loop. Measure sizes, foot lines and tile seams. Say what is good, what to redo, and what the owner must judge.
3. Keep two folders: the owner saves new images in `output/generated/`; after the check, move accepted ones to
   `output/approved/`, one latest copy per name. Attachments always come from `approved`. No folder per round.
4. Set accepted images to `DONE` and faults to `REDO`, move the next batch to NOW, and rebuild without being
   asked. The pack holds only work still to do, and numbers restart at 2.
5. Keep Prompt 1 byte-identical while a chat is in use. If it must change, tell the owner to start a new chat.

Seen to work (2026-12-22): one setup prompt, single anchors, a 12-figure walk sheet on magenta, and one order for
three separate sheets, and one order for five separate images. Judge props in a mock scene at game size with the
character, floor and light. For doors and other upright objects say `flat, straight-on view, no perspective, no
tapering`: the three-quarter camera line gave a door shaped like a coffin. Body size and small proportions drift between sheets,
so scale each sheet to the anchor when cutting. Before you write "right hand" or "left arm" rules for an attached
image, check every view: a side view may show the other arm. Do not claim that an artist obeys the rules until the owner shows its replies:
behaviour differs per tool.
