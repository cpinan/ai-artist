# References and the CC0 library

Three different things live in `~/Documents/ArtReferences/`:

| Folder | Holds | Who fills it |
|---|---|---|
| `style/ characters/ environments/ animation/ ui/ vfx/ materials/ models/ avoid/` | the look to aim for | the user drops files in |
| `library/` | CC0 packs that may go straight into a game | `library.py` |
| `sounds/` | CC0 sounds and music | `sounds.py`; see `sounds.md` |

A project can have its own set: `uv run scripts/refs.py init art/references`. Project references win over
shared ones. The folder has a `.gdignore`, so Godot does not import it.

## References: `refs.py`

`uv run scripts/refs.py scan <folder>` writes `INDEX.md`, contact sheets in `_sheets/`, and adds new files to
`references.csv`. The user edits the `use` column:

- `mood` (default): look only.
- `input`: may be given to a generator or traced. Needs a licence.
- `ship`: may go into the game. Needs a licence.

Use the `use` value printed in `INDEX.md`: it falls back to `mood` when the licence is missing. Moving a file
starts a new row; copy its notes across.

## Library: `library.py`

    uv run scripts/library.py fetch      # downloads the packs in library_sources.json, skips those present
    uv run scripts/library.py index      # rebuilds by-category/, previews/ and LIBRARY.md
    uv run scripts/library.py isometric kaykit-city/addons/kaykit_city_builder_bits/Assets/gltf --ppu 64
    uv run scripts/library.py add ~/Downloads/kenney_tiny-town.zip --id kenney-tiny-town \
        --cat 2d/tiles --author Kenney --licence CC0 --source https://kenney.nl/assets/tiny-town

    uv run scripts/library.py find "knight" --cat 2d --style pixel
    uv run scripts/library.py inbox      # zips the user dropped in ArtReferences/inbox, with their licence text
    uv run scripts/style_profiles.py     # measures each style again; run after adding packs
    python3 scripts/ui_refs.py --styles pixel-art --each 5

- Mirrored packs (Kenney, Quaternius) come from a GitHub copy. Each is kept only if its own licence file says CC0
  and its files match the copy's checksums. A pack without a licence file is refused.
- `packs/` holds each pack once, with its licence and `SOURCE.json`. `by-category/`, `by-style/` and `by-theme/` are
  links only and are rebuilt by `index`, so never put files there.
- Sorting comes from the rules in `scripts/library_sources.json` (`rules`, `styles`, `themes`). A pack in the wrong
  place is fixed there, then `index`.
- `pack-previews/<pack>.png` shows a whole pack. `catalog.tsv` lists every file with category, style and themes.
- GitHub packs are pinned to a commit and kept only if their licence file says CC0. Poly Haven files are
  checked against its checksums.
- Realistic models come from Poly Haven. To add one, put its name (the last part of its page address) under
  `polyhaven`, `models` and a category in `scripts/library_sources.json`, then run `fetch`.
- `isometric` renders every model of a pack in 4 views. One pack uses one `--ppu`, so its pieces fit together.
  Kenney city tiles are 1 unit wide and KayKit's are 2, so use `--ppu 128` and `--ppu 64` to match them.
- `add` does not check the licence text. Read it first. Pack licences other than CC0 are allowed there, but the
  terms then apply to the game.

## Sites to download by hand

| Site | Why by hand |
|---|---|
| itch.io | its robots.txt blocks automatic downloads; the licence differs per page |
| gamedevmarket.net | shop that blocks bots; free items need an account; read each licence |
| kenney.nl | CC0, but downloads go through a donation dialog. Most packs are already in the library |
| opengameart.org | its robots.txt refuses AI agents; licence differs per entry |
| quaternius.com | each kit is CC0 or QAL; QAL forbids reselling the assets |
| anokolisa.itch.io | terms are in a linked document; read them before `input` or `ship` |

The user saves the zip in `~/Documents/ArtReferences/inbox/`. Run `inbox`, read the licence there and on the
page, then `add` with the right category. `inbox/DOWNLOADS.md` lists checked packs.

**Never use opengameasset.net.** It hosts paid Unity Asset Store products as free downloads, and its own terms
forbid commercial use. Art from it can get a game removed from a store.

## Teach a style and keep it

"Learn this style", "study my pictures" or "train on my art" means this, unless the user asks for a trained model:

1. The pictures are in a folder such as `~/Documents/ArtReferences/training/<name>/`. Ask who made them, if it is not written there.
2. `uv run scripts/study.py <folder> -o ~/Documents/ArtReferences/my-styles/<name>/` measures line, tones, colours and grain.
3. View the pictures and write `my-styles/<name>/STYLE.md`, in the form of `style-profiles.md`: shapes, line, tones, light, faces,
   materials, colours, and what to avoid. For 3D add triangles, materials and bevels.
4. Make 2 or 3 practice pieces with a new design, compare them with the pictures, and correct `STYLE.md` where they differ.
   Three rounds at most.
5. Later requests read `STYLE.md` first, in every project on this computer.

For painted art, end `STYLE.md` with one tested `--look` line for `paint.py`. Learned from a test with 5 subjects:

- **No colour names in `--look`.** "Rust red" turned every subject red. Name line, shading, light and wear there, and write the colours
  of each thing in its own description.
- **A character as `--ref` copies its design,** not only its style: a badger became a fox in the same armour. Use `--ref` for the same
  character, or for a thing of the same kind.
- **Describe the subject in 10 to 20 words.** Three words gave black shapes and an empty bottle.
- **Rim light can leave a pink rim** from the backdrop, `paint.py` clears it and `check.py` warns about it. Write "no glow outside the outline",
  paint two takes, and look at them on grey.

The model itself does not change: these are written rules and measurements. Art that is not the user's gives only its rules.
