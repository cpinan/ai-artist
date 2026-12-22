#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Reference folder for the AI artist.

  uv run refs.py init art/references     create the folder and its sub-folders
  uv run refs.py scan art/references     update references.csv, INDEX.md and the contact sheets

Drop files into any sub-folder, then scan. Edit references.csv by hand: scan keeps your edits.
"""
import csv, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

KINDS = {"style": "the look to match", "characters": "people, enemies, turnarounds", "environments": "places, tiles, props",
         "animation": "pose sheets, GIFs, sprite sheets", "ui": "menus, HUD, icons", "vfx": "effects",
         "materials": "surfaces and textures", "models": "3D files, blueprints", "avoid": "what it must NOT look like"}
USES = ("mood", "input", "ship")
IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tga"}
FIELDS = ["file", "kind", "use", "licence", "source", "notes"]
README = """# Art references

Drop files into a sub-folder, then say "scan my references" or run `refs.py scan`.

| Folder | For |
|---|---|
{rows}

Then fill in `references.csv`. The `use` column decides what the AI artist may do:

- `mood` (default): look only. Never copied, never given to a generator, never in the game.
- `input`: may be given to an AI generator or traced. You made it, or its licence allows it.
- `ship`: may go into the game. Needs a `licence`.

Bought and downloaded packs have terms: read them first. Do not commit them to a public repo.
"""


def init(root):
    for k in KINDS:
        (root / k).mkdir(parents=True, exist_ok=True)
        keep = root / k / ".gitkeep"
        keep.touch()
    (root / ".gdignore").touch()                      # Godot must not import references
    if not (root / "README.md").exists():
        (root / "README.md").write_text(README.format(rows="\n".join(f"| `{k}/` | {v} |" for k, v in KINDS.items())))
    print(f"ready: {root}")


def palette(im, n=6):
    im = im.convert("RGBA")
    im.thumbnail((96, 96))
    raw = im.tobytes()
    px = [tuple(raw[i:i + 3]) for i in range(0, len(raw), 4) if raw[i + 3] > 128]
    if not px:
        return []
    flat = Image.new("RGB", (len(px), 1))
    flat.putdata(px)
    q = flat.quantize(n)
    pal = q.getpalette()
    return ["#%02x%02x%02x" % tuple(pal[i * 3:i * 3 + 3]) for _, i in sorted(q.getcolors(), reverse=True)]


def scan(root):
    if not root.is_dir():
        sys.exit(f"no folder {root}; run init first")
    table, old = root / "references.csv", {}
    if table.exists():
        with table.open(newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                if r.get("file"):
                    old[r["file"]] = {k: (r.get(k) or "").strip() for k in FIELDS}
    skip = {"README.md", "INDEX.md", "references.csv"}
    files = sorted(p for p in root.rglob("*") if p.is_file() and p.name not in skip
                   and not any(x.startswith((".", "_")) for x in p.relative_to(root).parts)
                   and p.relative_to(root).parts[0] not in ("library", "inbox"))   # library.py handles those
    rows, info, allowed, warn, thumbs = [], {}, {}, [], {}
    for p in files:
        rel = p.relative_to(root).as_posix()
        kind = rel.split("/")[0] if "/" in rel else ""
        r = old.pop(rel, None) or dict.fromkeys(FIELDS, "") | {"file": rel, "use": "mood"}
        r["kind"] = r["kind"] or (kind if kind in KINDS else "style")
        r["use"] = r["use"].lower() or "mood"
        allowed[rel] = r["use"]
        if r["use"] not in USES:
            allowed[rel] = "mood"
            warn.append(f"{rel}: use '{r['use']}' is not one of {', '.join(USES)}; treat as mood")
        if r["use"] in ("input", "ship") and not r["licence"]:
            allowed[rel] = "mood"
            warn.append(f"{rel}: use '{r['use']}' without a licence; treat as mood")
        rows.append(r)
        info[rel] = ("", [])
        if p.suffix.lower() in IMAGES:
            try:
                with Image.open(p) as im:
                    frames = getattr(im, "n_frames", 1)
                    info[rel] = (f"{im.width}x{im.height}" + (f", {frames} frames" if frames > 1 else ""), palette(im))
                    t = im.convert("RGBA")
                    k = 200 // max(t.size)               # whole steps keep pixel art sharp
                    t = t.resize((t.width * k, t.height * k), Image.NEAREST) if k > 1 else ImageOps.contain(t, (200, 200))
                    thumbs.setdefault(r["kind"], []).append((rel, t))
            except Exception as e:
                warn.append(f"{rel}: cannot open ({e})")
    for rel in old:                                   # keep typed notes if a file was moved or removed
        rows.append(old[rel])
        warn.append(f"{rel}: listed in references.csv but the file is gone")
    with table.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)
    sheets = root / "_sheets"
    sheets.mkdir(exist_ok=True)
    for f in sheets.glob('*.png'):                    # only sheets this script made
        f.unlink()
    made = []
    for kind, items in thumbs.items():
        for page in range(0, len(items), 20):
            part = items[page:page + 20]
            cols = min(5, len(part))
            im = Image.new("RGB", (cols * 220, -(-len(part) // cols) * 236), (52, 52, 58))
            d = ImageDraw.Draw(im)
            for i, (rel, t) in enumerate(part):
                x, y = i % cols * 220, i // cols * 236
                im.paste(t, (x + (220 - t.width) // 2, y + (212 - t.height) // 2), t)
                d.text((x + 6, y + 216), Path(rel).name[:34], fill=(230, 230, 230))
            out = sheets / f"{kind}_{page // 20 + 1}.png"
            im.save(out)
            made.append(out)
    L = ["# Reference index", "", "Generated by `refs.py scan`. Edit `references.csv`, not this file.", ""]
    for kind in [k for k in KINDS if any(r["kind"] == k for r in rows)]:
        L += [f"## {kind}: {KINDS[kind]}", "", "| File | Use | Size | Main colours | Notes |", "|---|---|---|---|---|"]
        for r in (r for r in rows if r["kind"] == kind and r["file"] in info):
            size, pal = info[r["file"]]
            L.append(f"| `{r['file']}` | {allowed[r['file']]} | {size} | {' '.join(pal)} | {r['notes'].replace('|', '/')} |")
        L.append("")
    if warn:
        L += ["## Fix", ""] + [f"- {w}" for w in warn] + [""]
    (root / "INDEX.md").write_text("\n".join(L), encoding="utf-8")
    n = {u: sum(v == u for v in allowed.values()) for u in USES}
    print(f"{len(files)} files: " + ", ".join(f"{v} {k}" for k, v in n.items()))
    print("\n".join(f"sheet: {m}" for m in made))
    print("\n".join(f"FIX  {w}" for w in warn))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("init", "scan"):
        sys.exit(__doc__)
    {"init": init, "scan": scan}[sys.argv[1]](Path(sys.argv[2]).expanduser())
