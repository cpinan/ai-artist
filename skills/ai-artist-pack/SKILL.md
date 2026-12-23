---
name: ai-artist-pack
description: "Build a copy-paste prompt pack for an external AI artist (2D or 3D game art). Use to brief or prompt an AI artist, or when the artist replies BLOCKED."
---

# AI artist pack

Output: one `art/AI_ARTIST_PACK.md` that the owner pastes, prompt by prompt, into an external image or 3D
AI. That AI cannot read the repo, so the pack is self-contained. The owner does this by hand: **few prompts
matter as much as good prompts.** One prompt per image grew to 150 prompts and was rejected (2026-12-22);
the same art fits in a base and a few catalogs.

## Step 1: pick the track
- **2D** (sprites, tiles, UI, FX): needs `art/ART_BIBLE.md` and `art/ASSET_INDEX.md`. Missing bible
  -> read `../sprite-forge/SKILL.md` (owns the bible template and asset verification), then return here. This
  skill owns only the prompt pack format.
- **3D** (models, rigs, textures): same two files, using `references/3d-bible-sections.md` as the
  required bible sections. Same stages, but no sheets: one model per file, up to three files per prompt.
Both missing -> create the bible and index first. Do not invent style in the pack. Ask for the look of the
main character before writing prompts: clothes, colours, headgear. A wrong guess costs a full round.

## Step 2: the stages
Setup once, approve a base, then order everything else as a catalog. The owner should paste about five prompts per
game, plus one for each extra main character.

| Section | Prompts | Holds |
|---|---|---|
| **SETUP** | exactly one, Prompt 1 | role (`references/role-prompt.md`), project brief, whole art bible. Pasted once into a ChatGPT Project |
| **BASE** | 1 or 2 | the images every other image copies. The owner accepts them |
| **FIX** | only when needed | faulty images from the `REDO` rows: the script makes one per character and one for the rest |
| **CATALOG** | one per main character, one for the world, one for the interface | every other image, in one long order each |
| **LATER** | the rest | catalogs for parts of the game that may still change |

No asset list and no template prompts: every order already carries its file names, sizes and subjects.
The owner puts Prompt 1 in a ChatGPT Project (instructions, or a project file if too long: not tested yet), so no
new chat needs it again. Images are still attached to each message: project files may not reach the image tool.

**BASE.** In this order:
1. Look targets: one mock gameplay screen and, if there is a menu, one mock menu screen. Never shipped.
2. Anchors: each main character standing, one image per drawn view (front, back, right; left is a mirror),
   the main floor tile, and the main menu or UI piece.

At most 6 images per prompt. The rest, such as the menu screen, the UI piece and a second main character, go into a second
BASE prompt. Then stop. The owner judges whether
the look can hold for the whole game. Only the owner passes this gate. If the character is wrong in the look
target, the anchors made from it are wrong too: correct the text and run that BASE prompt again. No main character is animated before its standing views are accepted.

**CATALOG.** One prompt, many images, always the same attachments: the accepted base.
- **One catalog per main character**, with that character's pictures only. A character lost its look when pictures of
  another one were attached to the same order (2026-12-22). Figures without a base picture (villagers, animals, simple
  enemies) can share a catalog. The script warns about mixed characters.
- **World:** tiles, walls, props, doors, effects. **Interface:** buttons, icons, menu pictures, how-to pictures.
- The script divides an order of more than 6 images into parts of 5. The AI stops after each part and the owner writes `next`.
  Six images from one prompt are proven; longer catalogs are not yet, so say that to the owner the first time.
- Put a walk sheet first in a character catalog: it shows soonest whether the look holds in motion.
- An image that shows a character, enemy or object needs that thing's picture attached, or the AI invents another one.
- Order parts by what the game needs first.

**What is one image:**
- **Sheet:** one image with many sprites. One sheet per action with every view: rows are views, columns are
  frames. Also group icons, props, effects, button states and loose pieces. At most 16 cells, and each cell
  at least twice the size used in the game.
- **Single image:** whatever tiles, fills the screen or must line up with another image (floors, walls,
  backgrounds, a rope on a door, one changed pane in a window).
- An image may build on an earlier image of its prompt: the script writes `IMAGE 1 of this message`.

## Step 3: format rules
- File order: header, summary table, then the sections. `## Prompt N: 12 images`, one fenced block per prompt.
- **Summary table** at the top, one row per prompt: # | When | Makes | Attach | Save as.
- **Header:** which prompt to run now; write `next` if the AI stops early; ask for one image at a time if it
  merges images; the approval line for `BLOCKED:`. The AI must have an image or 3D tool switched on.
- **Around each block, outside the fence:** `Attach:` with exact file names and where each came from,
  `Save as:`, and one `**Expected result (`name`):**` line per image: count, grid, views, size, background,
  and the most likely fault to reject. Then `- [ ] done`.
- **Order text** starts `MAKE: generate N separate images now, one after another. Do not reply Ready. Do not
  combine them into one image. Do not wait for me between images. If you can only make one image per reply,
  make image 1 now, and make the next one each time I write "next".` Then the approved anchors and which
  image uses each, the shared rules once, and a section `IMAGE n: name` per image. Orders of more than 6 images start with
  the catalog text of the script instead, and have `PART n` lines.
- **Attachments** get letters (`Attachment A, B`) in the order the owner attaches them, each with its job: the design of a
  character, or the paint style. The rule `Do not redesign an attached character` names what stays the same.
- **Sheet text:** columns, rows and figure count; what rows and columns mean; the pose of every cell; which
  hand holds what; `equal cells, one figure centred in each cell, the same ground line across each row, clear
  empty space between figures`; no grid lines or frames.
- **Walk frames:** name the planted leg and the lifted leg in every cell, by the viewer's left and right. Say that columns 1
  and 3, and columns 2 and 4, are opposite steps. The AI tends to swap or repeat the passing frames; swapped ones can be
  reordered when cutting. No two cells of one view may have the same pose text; the script stops if they do.
- Start a pose with `same` only when it changes the cell before it: the script turns that into `As cell n`.
- **Size and background (2D):** order sizes the tool really makes (1024x1024, 1536x1024, 1024x1536) and give the
  game size too. Name the shape too: `landscape 3:2`.
  Sheets: order flat magenta `#FF00FF` directly, black for glowing images. Single images: ask for transparent, with the flat colour
  as the way out. In one finished game (2026-12-22) every sheet had a flat colour, and only square single images had real transparency.
  A drawn checkerboard is not transparency: check the file. The real size can differ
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
  `I approve replacing the existing <file>.` inside the block, in a FIX prompt. Set `REDO` for a fault the owner agrees with,
  and write the correction into the row's notes: the same text gives the same fault.
- Prompts that depend on an anchor state `I approve the attached ... as the anchor`. Tell the owner not
  to send them before accepting the anchor.
- Approval lets the artist generate. It does not overwrite the repo file: look at the old file and keep
  a copy before replacing it.

## ChatGPT: what its maker says
From OpenAI's image guide and help page (read 2026-12-22). They do not cover sprite sheets, several images from one message, or
flat colour backgrounds: those rules here come from our own rounds.
- Short labelled lines work better than one long paragraph. Give every attached image its number or letter and its job.
- Separate what changes from what stays, and name both. Repeat the important rules when the look drifts.
- Small fault: attach the image, `EDIT:` with one change, `Keep everything else the same.` An edit can also change other places.
- Real, visible words: material, light, colour. Say `no text, no logo, no watermark`.
- The app has a menu for the shape of the image. The number of images per day depends on the plan.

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
   a loop. Measure sizes, foot lines and tile seams: `uv run ../ai-artist/scripts/check.py <cut sprites>` finds most faults. Say what is good, what to redo, and what the owner must judge.
3. Keep two folders: the owner saves new images in `output/generated/`; after the check, move accepted ones to
   `output/approved/`, one latest copy per name. Attachments always come from `approved`. No folder per round.
4. Set accepted images to `DONE` and faults to `REDO`, and rebuild without being asked. Wait until a catalog is finished
   before you list its faults, unless the look is lost: then stop it and fix the base. The pack holds only work still to
   do, and numbers restart at 2.
5. Keep Prompt 1 byte-identical while a chat is in use. If it must change, tell the owner to replace it in the Project
   and start a new chat.

Seen to work (2026-12-22): one setup prompt, single anchors, a 12-figure walk sheet on magenta, and one order for
three separate sheets, and one order for six separate images. Judge props in a mock scene at game size with the
character, floor and light. For doors and other upright objects say `flat, straight-on view, no perspective, no
tapering`: the three-quarter camera line gave a door shaped like a coffin. Body size and small proportions drift between sheets,
so scale each sheet to the anchor when cutting. Before you write "right hand" or "left arm" rules for an attached
image, check every view: a side view may show the other arm. Do not claim that an artist obeys the rules until the owner shows its replies:
behaviour differs per tool.
