#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow"]
# ///
"""Measure every art style in the library, so new assets can be made to match it.

  uv run style_profiles.py [--root ~/Documents/ArtReferences/library]

Reads catalog.tsv (made by library.py index). Writes styles/STYLES.md, styles/profiles.json and one example sheet per style."""
import argparse, colorsys, json, random, statistics as st, struct
from collections import Counter, defaultdict
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
import hashlib

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--root", type=Path, default=Path.home() / "Documents/ArtReferences/library")
p.add_argument("--sample", type=int, default=400)
root = p.parse_args().root
if not (root / "catalog.tsv").exists():
    raise SystemExit(f"no art library in {root}: run library.py fetch (2 GB, CC0)")
SKIP2D = ("2d/ui", "2d/icons", "2d/spritesheets", "2d/boardgames", "2d/textures", "2d/vfx", "2d/backgrounds")
DULL = ("preview", "sample", "colormap", "tilemap", "sheet", "license")
rnd, by = random.Random(1), defaultdict(lambda: defaultdict(list))
for line in (root / "catalog.tsv").read_text().splitlines()[1:]:
    cat, style, pack, f = line.split("\t")[:4]
    if not any(d in Path(f).stem.lower() for d in DULL):
        by[style][pack].append((cat, f))


def image(path):
    with Image.open(path) as im:
        im = im.convert("RGBA")
    if max(im.size) > 1024:
        return None
    w, h = im.size
    raw = im.tobytes()
    px = [raw[i:i + 4] for i in range(0, len(raw), 4)]
    solid = [q for q in px if q[3] > 200]
    if len(solid) < 12:
        return None
    part = sum(0 < q[3] <= 200 for q in px)
    lum = lambda q: (0.3 * q[0] + 0.59 * q[1] + 0.11 * q[2]) / 255
    edge = [q for i, q in enumerate(px) if q[3] > 200 and any(
        not (0 <= x < w and 0 <= y < h) or px[y * w + x][3] < 40 for x, y in ((i % w - 1, i // w), (i % w + 1, i // w), (i % w, i // w - 1), (i % w, i // w + 1)))]
    see = len(solid) < 0.97 * len(px)
    return {"w": w, "h": h, "colours": len({q[:3] for q in solid}), "soft": part / (part + len(solid)),
            "outline": sum(lum(q) < 0.25 for q in edge) / len(edge) if edge and see else None,
            "sat": st.mean(colorsys.rgb_to_hsv(*(c / 255 for c in q[:3]))[1] for q in solid[::max(1, len(solid) // 200)]),
            "light": st.mean(lum(q) for q in solid[::max(1, len(solid) // 200)]),
            "pal": Counter(tuple(c // 24 * 24 + 12 for c in q[:3]) for q in solid[::max(1, len(solid) // 300)])}


def model(path):
    raw = path.read_bytes()
    g = json.loads(raw[20:20 + struct.unpack("<I", raw[12:16])[0]] if raw[:4] == b"glTF" else raw)
    acc, tri = g.get("accessors", []), 0
    for m in g.get("meshes", []):
        for q in m["primitives"]:
            tri += acc[q.get("indices", q["attributes"]["POSITION"])]["count"] // 3
    return {"tris": tri, "materials": len(g.get("materials", [])), "textured": bool(g.get("images")), "rigged": bool(g.get("skins")), "clips": len(g.get("animations", []))}


def mid(rows, k):
    v = [r[k] for r in rows if r[k] is not None]
    return st.median(v) if v else None


out, md = {}, ["# Style profiles", "", "Measured from the library by `style_profiles.py`. Match these numbers when making new assets in a style.",
               "Palettes are the most common colours across the packs, rounded; a game still needs its own palette in the art bible.", ""]
(root / "styles").mkdir(exist_ok=True)
for style in sorted(by):
    packs = by[style]
    each = max(4, p.parse_args().sample // len(packs))
    files = [x for fs in packs.values() for x in rnd.sample(sorted(set(fs)), min(each, len(set(fs))))]
    two, three, ex = [], [], []
    for cat, f in files:
        path, e = root / f, Path(f).suffix.lower()
        try:
            if e == ".png" and cat.startswith("2d/") and cat not in SKIP2D:
                r = image(path)
                if r:
                    two.append(r)
                    ex.append(path)
            elif e in (".glb", ".gltf"):
                three.append(model(path))
        except Exception as err:
            print("skip", f, err)
        t = root / ".thumbs" / (hashlib.md5(f.encode()).hexdigest() + ".png")
        if e in (".glb", ".gltf", ".fbx", ".obj") and t.exists() or e == ".jpg" and "diff" in f:
            ex.append(t if t.exists() else path)
    if not ex and not two and not three:
        continue
    d = {"packs": sorted(packs), "files": len({f for fs in packs.values() for _, f in fs}), "categories": sorted({c for fs in packs.values() for c, _ in fs})}
    md += [f"## {style}", "", f"{len(packs)} packs, {d['files']} files. Categories: {', '.join(d['categories'])}.", "", f"![examples]({style}.png)", ""]
    if two:
        sizes = Counter((r["w"], r["h"]) for r in two).most_common(3)
        pal = Counter()
        for r in two:
            tot = sum(r["pal"].values())
            for c, n in r["pal"].items():
                pal[c] += n / tot
        d["2d"] = {"sizes": [f"{w}x{h}" for (w, h), _ in sizes], "colours_per_sprite": mid(two, "colours"), "soft_edge": round(mid(two, "soft"), 3),
                   "dark_outline": mid(two, "outline"), "saturation": round(mid(two, "sat"), 2), "lightness": round(mid(two, "light"), 2),
                   "palette": ["#%02x%02x%02x" % c for c, _ in pal.most_common(16)], "measured": len(two)}
        z = d["2d"]
        o = z["dark_outline"]
        md += [f"- Usual sizes: {', '.join(z['sizes'])} px. Colours in one sprite: about {z['colours_per_sprite']:.0f}.",
               f"- Edges: {'hard, no half-transparent pixels' if z['soft_edge'] < 0.005 else f'smooth, {z['soft_edge']:.0%} half-transparent pixels'}." + (f" Dark outline on {o:.0%} of the edge{' (outlined)' if o > 0.6 else ' (partly)' if o > 0.25 else ' (no outline)'}." if o is not None else ""),
               f"- Saturation {z['saturation']}, lightness {z['lightness']} (0 to 1).", f"- Common colours: {' '.join(z['palette'])}", f"- Measured on {len(two)} images."]
    if three:
        d["3d"] = {"triangles": mid(three, "tris"), "materials": mid(three, "materials"), "textured": sum(r["textured"] for r in three) / len(three), "rigged": sum(r["rigged"] for r in three), "measured": len(three)}
        z, q = d["3d"], sorted(r["tris"] for r in three)
        md += [f"- Triangles: usually {z['triangles']:.0f}; middle half {q[len(q) // 4]} to {q[3 * len(q) // 4]}. Materials per model: {z['materials']:.0f}.",
               f"- {z['textured']:.0%} use an image texture. {z['rigged']} of {z['measured']} measured models are rigged."]
    md.append("")
    out[style] = d
    rnd.shuffle(ex)
    im = Image.new("RGB", (8 * 130, 4 * 130), (58, 62, 70))
    for i, f in enumerate(ex[:32]):
        with Image.open(f) as t:
            t = t.convert("RGBA")
            k = 120 // max(t.size)
            t = t.resize((t.width * k, t.height * k), Image.NEAREST) if k > 1 else ImageOps.contain(t, (120, 120))
        im.paste(t, (i % 8 * 130 + (130 - t.width) // 2, i // 8 * 130 + (130 - t.height) // 2), t)
    im.save(root / "styles" / f"{style}.png")
(root / "styles/STYLES.md").write_text("\n".join(md))
(root / "styles/profiles.json").write_text(json.dumps(out, indent=1))
print(f"{len(out)} styles")
