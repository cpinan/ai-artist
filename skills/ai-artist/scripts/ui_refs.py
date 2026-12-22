#!/usr/bin/env python3
"""Game UI screens for reference, by art style, from the OpenGame Game UI Database (open API, no key).

  python3 ui_refs.py [--root ~/Documents/ArtReferences] [--styles pixel-art,voxel] [--each 3]

Saves screens to ui/opengame/<style>/ and marks them `mood` in references.csv: its licence allows wider use,
but every set is inspired by a named commercial game, so they are for layout and mood only."""
import argparse, csv, json, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

API = "https://gui.opengame.io/v1/"
FIELDS = ["file", "kind", "use", "licence", "source", "notes"]


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "game-asset-library/1.0"}), timeout=30) as r:
        return r.read()


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--root", type=Path, default=Path.home() / "Documents/ArtReferences")
p.add_argument("--styles")
p.add_argument("--types", default="title,main-menu,hud,inventory,settings,results")
p.add_argument("--each", type=int, default=3, help="screens per style and type")
a = p.parse_args()
styles = a.styles.split(",") if a.styles else [s["style"] for s in json.loads(get(API + "types"))["styles"]]


def one(job):
    style, kind = job
    q = urllib.parse.urlencode({"style": style, "type": kind, "limit": a.each})
    out = []
    for r in json.loads(get(API + "search?" + q))["results"]:
        url = r["image"].replace(".1920.", ".960.")
        rel = f"ui/opengame/{style}/{kind}__{r['set']}__{url.rsplit('/', 1)[1].split('.')[0]}.webp"
        f = a.root / rel
        if not f.exists():
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(get(url))
        out.append({"file": rel, "kind": "ui", "use": "mood", "licence": "OpenGame Game UI Database License", "source": r.get("page", url), "notes": f"{style} {kind}"})
    return out


with ThreadPoolExecutor(4) as x:
    new = [r for rs in x.map(one, [(s, t) for s in styles for t in a.types.split(",")]) for r in rs]
(a.root / "ui/opengame/_LICENSE.md").write_bytes(get("https://raw.githubusercontent.com/opengamehq/game-ui-database/main/LICENSE.md"))
table = a.root / "references.csv"
rows = list(csv.DictReader(table.open(newline="", encoding="utf-8-sig"))) if table.exists() else []
seen = {r["file"] for r in rows}
rows += [r for r in {r["file"]: r for r in new}.values() if r["file"] not in seen]
with table.open("w", newline="") as f:
    w = csv.DictWriter(f, FIELDS, extrasaction="ignore")
    w.writeheader()
    w.writerows(rows)
print(f"{len(new)} screens in {len(styles)} styles; now run refs.py scan")
