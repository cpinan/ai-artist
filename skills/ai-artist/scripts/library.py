#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow"]
# ///
"""Shared library of CC0 game art, sorted by category.

  uv run library.py fetch                       download every source in library_sources.json (pinned)
  uv run library.py add FILE.zip --id kenney-tiny-town --cat 2d/tiles --cat 2d/spritesheets \\
        --author Kenney --licence CC0 --source https://kenney.nl/assets/tiny-town
  uv run library.py isometric kenney-city-builder/models --ppu 96
                                                render every model as 2:1 isometric sprites, 4 views each
  uv run library.py find "knight walk" --cat 2d --style pixel     search file names, packs and categories
  uv run library.py inbox                       list the zips you dropped in ../inbox, with their licence text
  uv run library.py index                       rebuild links, previews and LIBRARY.md

--root defaults to ~/Documents/ArtReferences/library. Files live once in packs/; the by-* folders hold links.
"""
import argparse, hashlib, io, json, os, re, shutil, subprocess, sys, tarfile, tempfile, time, urllib.error, urllib.parse, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

HERE = Path(__file__).resolve().parent
UA = {"User-Agent": "game-asset-library/1.0"}
IMG, MODEL = {".png", ".jpg", ".gif", ".webp"}, {".glb", ".gltf", ".fbx", ".obj"}
PREFER = (".glb", ".gltf", ".fbx", ".obj")          # one format per pack is enough
KEEP = re.compile(r"(^|/)(licen[cs]e|credits|readme)[^/]*$", re.I)
CC0 = re.compile(r"cc0|creative commons zero|publicdomain/zero", re.I)
LIMIT = 1_500_000_000


def get(url, tries=3):
    for left in range(tries - 1, -1, -1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError:
            raise
        except OSError:                # a short network fault must not cost a whole pack
            if not left:
                raise
            time.sleep(2)


def write(base, rel, data):
    p = (base / rel).resolve()
    if not p.is_relative_to(base.resolve()):
        raise ValueError(f"unsafe path {rel}")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)


def finish(tmp, dest, meta):
    (tmp / "SOURCE.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    tmp.rename(dest)
    return f"ok    {meta['id']}"


def github(s, packs):
    dest = packs / s["id"]
    if dest.exists():
        return f"have  {s['id']}"
    raw = get(f"https://codeload.github.com/{s['repo']}/tar.gz/{s['commit']}")
    tmp = Path(tempfile.mkdtemp(prefix=".new-", dir=packs))
    lic, total, ext = "", 0, {"." + e for e in s["ext"]}
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as t:
        for m in t:
            rel = m.name.partition("/")[2]
            if not m.isfile() or not (KEEP.search(rel) or Path(rel).suffix.lower() in ext):
                continue
            total += m.size
            if total > LIMIT:
                raise ValueError("pack is too big")
            data = t.extractfile(m).read()
            if rel == s["licence_file"]:
                lic = data.decode("utf-8", "replace")
            write(tmp, rel, data)
    if not lic:                        # some repos leave the licence out of their archives
        data = get(f"https://raw.githubusercontent.com/{s['repo']}/{s['commit']}/{s['licence_file']}")
        write(tmp, s["licence_file"], data)
        lic = data.decode("utf-8", "replace")
    if not CC0.search(lic):
        shutil.rmtree(tmp)
        return f"FAIL  {s['id']}: {s['licence_file']} does not say CC0, not kept"
    gone = [p for _, p in s["map"] if not (tmp / p.partition("/*")[0]).is_dir()]
    msg = finish(tmp, dest, {"id": s["id"], "author": s["author"], "licence": "CC0-1.0", "source": f"https://github.com/{s['repo']}/tree/{s['commit']}",
                             "archive_sha256": hashlib.sha256(raw).hexdigest(), "map": s["map"]})
    return msg + (f"  MISSING FOLDERS {gone}" if gone else "")


def first(rules, name):
    return next(v for k, v in rules if re.search(k, name))


def pack_id(s, folder):
    return f"{s['prefix']}-" + re.sub(r"[^a-z0-9]+", "-", urllib.parse.unquote(folder).lower().replace("\u00d7", "x")).strip("-")


def accept(d, stage, sums, s, packs):
    """Move one downloaded folder into the library. Returns why not, or None."""
    files = [f for f in d.rglob("*") if f.is_file()]
    texts = [f.read_text("utf-8", "replace") for f in files if re.search("licen[cs]e", f.name, re.I) and f.suffix.lower() in {".txt", ".md", ""}]
    if not texts or not all(CC0.search(x) for x in texts):
        return "licence is not CC0" if texts else "no licence file"
    if any(sums.get(f.relative_to(stage).as_posix()) != hashlib.sha256(f.read_bytes()).hexdigest() for f in files):
        return "checksum"
    pid = pack_id(s, d.name)
    best = next((e for e in PREFER if any(f.suffix.lower() == e for f in files)), None)
    for f in files:
        e = f.suffix.lower()
        if (e in MODEL and e != best) or (e == ".mtl" and best != ".obj") or (e == ".bin" and best != ".gltf"):
            f.unlink()
    finish(d, packs / pid, {"id": pid, "author": s["author"], "licence": "CC0-1.0", "source": f"https://github.com/{s['repo']}/tree/{s['commit']}/{d.name}",
                            "mirror": s["repo"], "folder": d.name, "map": [[c, "."] for c in first(s["rules"], d.name)]})


def from_mirror(s, pid, packs):
    """One pack out of a mirror, file by file, without the rest of it. None when this mirror does not have it."""
    raw = f"https://raw.githubusercontent.com/{s['repo']}/{s['commit']}/"
    sums = {c[0]: c[2] for c in (x.split("\t") for x in get(raw + "MANIFEST.tsv").decode().splitlines()[1:])}
    mine = [f for f in sums if "/" in f and pack_id(s, f.partition("/")[0]) == pid]
    if not mine:
        return None
    best = next((e for e in PREFER if any(Path(f).suffix.lower() == e for f in mine)), None)
    want = [f for f in mine if KEEP.search(f) or Path(f).suffix.lower() in IMG | {".bin", ".mtl", best}]
    stage = Path(tempfile.mkdtemp(prefix=".new-", dir=packs))
    try:
        with ThreadPoolExecutor(8) as x:
            list(x.map(lambda f: write(stage, f, get(raw + urllib.parse.quote(f))), want))
        why = accept(stage / mine[0].partition("/")[0], stage, sums, s, packs)
    finally:
        shutil.rmtree(stage)
    return f"FAIL  {pid}: {why}, not kept" if why else f"ok    {pid}"


def mirror(s, packs):
    """A repo with one pack per top folder. A pack is kept only if its own licence file says CC0 and its files match the manifest."""
    name = s["repo"].split("/")[1]
    mark = packs / f".done-{name}-{s['commit'][:10]}"
    if mark.exists():
        return f"have  {name}"
    with tempfile.TemporaryFile() as tmpf:
        with urllib.request.urlopen(urllib.request.Request(f"https://codeload.github.com/{s['repo']}/tar.gz/{s['commit']}", headers=UA), timeout=120) as resp:
            shutil.copyfileobj(resp, tmpf, 1 << 20)
        tmpf.seek(0)
        stage = Path(tempfile.mkdtemp(prefix=".new-", dir=packs))
        sums, total = {}, 0
        with tarfile.open(fileobj=tmpf, mode="r:gz") as t:
            for m in t:
                rel = m.name.partition("/")[2]
                if not m.isfile():
                    continue
                if rel == "MANIFEST.tsv":
                    for line in t.extractfile(m).read().decode().splitlines()[1:]:
                        c = line.split("\t")
                        sums[c[0]] = c[2]
                elif "/" in rel and not rel.startswith((".", "previews/")) and (KEEP.search(rel) or Path(rel).suffix.lower() in IMG | MODEL | {".bin", ".mtl"}):
                    total += m.size
                    if total > 4 * LIMIT:
                        raise ValueError("mirror is too big")
                    write(stage, rel, t.extractfile(m).read())
    kept, no = 0, []
    for d in sorted(p for p in stage.iterdir() if p.is_dir()):
        if (packs / pack_id(s, d.name)).exists():
            continue
        why = accept(d, stage, sums, s, packs)
        if why:
            no.append(f"{d.name} ({why})")
            continue
        kept += 1
    shutil.rmtree(stage)
    mark.write_text("\n".join(no))
    return f"ok    {name}: {kept} packs" + (f"; refused {len(no)}: " + ", ".join(no) if no else "")


def polyhaven(name, kind, packs):
    dest = packs / f"polyhaven-{name}"
    if dest.exists():
        return f"have  polyhaven-{name}"
    files = json.loads(get(f"https://api.polyhaven.com/files/{name}"))
    want = [files["hdri"]["1k"]["hdr"]] if kind == "hdris" else [files[k]["1k"]["jpg"] for k in ("Diffuse", "nor_gl", "arm") if k in files]
    tmp = Path(tempfile.mkdtemp(prefix=".new-", dir=packs))
    for f in want:
        data = get(f["url"])
        if hashlib.md5(data).hexdigest() != f["md5"]:
            shutil.rmtree(tmp)
            return f"FAIL  polyhaven-{name}: checksum differs"
        write(tmp, f["url"].rsplit("/", 1)[1], data)
    return finish(tmp, dest, {"id": f"polyhaven-{name}", "author": "Poly Haven", "licence": "CC0-1.0", "source": f"https://polyhaven.com/a/{name}",
                              "map": [["3d/hdri" if kind == "hdris" else "3d/textures", "."]]})


def polymodels(cat, names, packs):
    """Realistic models: one pack per category, one folder per model, 1k textures. New names are added to an existing pack."""
    pack = packs / f"polyhaven-models-{cat}"
    new = [n for n in names if not (pack / n).exists()]
    if not new:
        return f"have  {pack.name}"
    pack.mkdir(exist_ok=True)
    no = []

    def one(n):
        tmp = Path(tempfile.mkdtemp(prefix=".new-", dir=packs))
        try:
            g = json.loads(get(f"https://api.polyhaven.com/files/{n}"))["gltf"]["1k"]["gltf"]
            for rel, f in {g["url"].rsplit("/", 1)[1]: g, **g.get("include", {})}.items():
                data = get(f["url"])
                if hashlib.md5(data).hexdigest() != f["md5"]:
                    raise ValueError("checksum differs")
                write(tmp, rel, data)
            tmp.rename(pack / n)
        except Exception as e:
            shutil.rmtree(tmp, ignore_errors=True)
            no.append(f"{n} ({e})")
    with ThreadPoolExecutor(3) as x:
        list(x.map(one, new))
    (pack / "LICENSE.txt").write_text("CC0 1.0 Universal. Models by Poly Haven, https://polyhaven.com/license\n")
    (pack / "SOURCE.json").write_text(json.dumps({"id": pack.name, "author": "Poly Haven", "licence": "CC0-1.0", "source": "https://polyhaven.com/models", "map": [[f"3d/{cat}", "."]]}, indent=1))
    return f"{'FAIL ' if no else 'ok   '} {pack.name}: {len(new) - len(no)} new models" + (f"; failed: {', '.join(no)}" if no else "")


def fetch(root, only=()):
    packs = root / "packs"
    packs.mkdir(parents=True, exist_ok=True)
    src = json.loads((HERE / "library_sources.json").read_text())
    jobs = [(github, (s, packs), s["id"]) for s in src["github"]]
    jobs += [(mirror, (s, packs), s["repo"]) for s in src.get("mirrors", [])]
    jobs += [(polyhaven, (n, k, packs), n) for k, v in src["polyhaven"].items() if k != "models" for n in v]
    jobs += [(polymodels, (c, v, packs), c) for c, v in src["polyhaven"].get("models", {}).items()]
    if only:
        named = {f"polyhaven-{j[2]}": j for j in jobs if j[0] is polyhaven} | {f"polyhaven-models-{j[2]}": j for j in jobs if j[0] is polymodels} | {j[2]: j for j in jobs if j[0] is github}

        def one(pid, packs):
            if (packs / pid).exists() and pid not in named:
                return f"have  {pid}"
            hits = (from_mirror(m, pid, packs) for m in src.get("mirrors", []) if pid.startswith(m["prefix"] + "-"))
            return next((h for h in hits if h), f"FAIL  {pid}: no such pack")
        jobs = [named.get(pid, (one, (pid, packs), pid)) for pid in only]

    def run(j):
        try:
            return j[0](*j[1])
        except Exception as e:
            return f"FAIL  {j[2]}: {e}"
    with ThreadPoolExecutor(4) as x:
        res = list(x.map(run, jobs))
    print("\n".join(res))
    return any(r.startswith("FAIL") or "MISSING" in r for r in res)


def add(root, a):
    packs = root / "packs"
    packs.mkdir(parents=True, exist_ok=True)
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", a.id) or not all(re.fullmatch(r"(2d|3d)/[a-z-]+", c) for c in a.cat):
        sys.exit("--id is lower-case words with dashes; --cat looks like 2d/tiles")
    if (packs / a.id).exists():
        sys.exit(f"{a.id} is already in the library")
    tmp = Path(tempfile.mkdtemp(prefix=".new-", dir=packs))
    with zipfile.ZipFile(a.file) as z:
        if sum(i.file_size for i in z.infolist()) > LIMIT:
            sys.exit("pack is too big")
        for i in z.infolist():
            if not i.is_dir() and not i.filename.startswith("__MACOSX"):
                write(tmp, i.filename, z.read(i))
    print(finish(tmp, packs / a.id, {"id": a.id, "author": a.author, "licence": a.licence, "source": a.source, "map": [[c, "."] for c in a.cat]}))


def isometric(root, a):
    packs = root / "packs"
    pack, _, sub = a.folder.partition("/")
    src = packs / pack / sub
    models = [f for f in sorted(src.rglob("*")) if f.suffix.lower() in {".glb", ".gltf"}]
    if not models:
        sys.exit(f"no .glb or .gltf files in {src}")
    meta = json.loads((packs / pack / "SOURCE.json").read_text())
    new = f"iso-{pack}" + (f"-{a.tag}" if a.tag else "")
    if (packs / new).exists():
        sys.exit(f"{new} is already in the library")
    tmp = Path(tempfile.mkdtemp(prefix=".new-", dir=packs))

    def one(f):
        out = tmp / f.parent.relative_to(src) / f.stem
        r = subprocess.run(["blender", "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(HERE / "render_directions.py"), "--",
                            str(f), "--out", str(out), "--name", f.stem, "--ppu", str(a.ppu), "--dirs", "4", "--start", "45", "--elevation", "30"],
                           capture_output=True, text=True, timeout=300)
        return None if r.returncode == 0 else f"FAIL {f.name}: {(r.stderr or r.stdout).strip().splitlines()[-1][:140]}"
    with ThreadPoolExecutor(4) as x:
        bad = [b for b in x.map(one, models) if b]
    print("\n".join(bad), end="\n" if bad else "")
    if len(bad) == len(models):
        shutil.rmtree(tmp)
        return True
    print(finish(tmp, packs / new, {"id": new, "author": f"{meta['author']} (models); rendered locally", "licence": meta["licence"], "source": meta["source"],
                                    "pixels_per_metre": a.ppu, "map": [[c, "."] for c in a.cat]}))
    return bool(bad)


def spread(items, n):
    return items if len(items) <= n else [items[i * len(items) // n] for i in range(n)]


PROMO = re.compile(r"^(previews?|samples?|cover)(?![a-z])[^/]*\.(png|jpg)$", re.I)
DULL = re.compile(r"^(preview|sample|colormap|license)", re.I)


def sheets(pack):
    """Folders of a pack that hold tile or sprite sheets, with the file name ending to link."""
    return sorted({(f.parent, f.name) for f in pack.rglob("*.png") if re.search(r"tilemap|sheet", f.stem, re.I)})


def repair(pack):
    """Some packs keep textures in another folder than the one their .gltf files name. Hard-link them into place."""
    lost, where = set(), {}
    for f in pack.rglob("*.gltf"):
        for i in json.loads(f.read_text()).get("images", []):
            rel = urllib.parse.unquote(i.get("uri", ""))
            want = f.parent / rel
            if not rel or rel.startswith("data:") or want.exists() or not want.resolve().is_relative_to(pack.resolve()):
                continue
            if not where:
                where = {p.name: p for p in sorted(pack.rglob("*"), reverse=True) if p.suffix.lower() in IMG and "Unreal" not in str(p)}
            if want.name in where:
                want.parent.mkdir(parents=True, exist_ok=True)
                os.link(where[want.name], want)
            else:
                lost.add(want.name)
    if lost:
        print(f"note  {pack.name}: textures missing from the pack itself: {', '.join(sorted(lost)[:6])}")


def index(root):
    packs, by, prev, cards = root / "packs", root / "by-category", root / "previews", root / "pack-previews"
    metas = [json.loads(p.read_text()) for p in sorted(packs.glob("*/SOURCE.json"))]
    for m in metas:
        repair(packs / m["id"])
    for d in (by, prev, cards):
        d.mkdir(parents=True, exist_ok=True)
    for view in ("by-category", "by-style", "by-theme"):   # rebuild the links; only links and empty folders go
        for x in sorted((root / view).rglob("*"), key=lambda p: -len(p.parts)):
            if x.is_symlink():
                x.unlink()
            elif x.is_dir() and not any(x.iterdir()):
                x.rmdir()
    cats, themes = {}, {}

    def link(view, group, name, src):
        d = root / view / group
        d.mkdir(parents=True, exist_ok=True)
        if not (d / name).is_symlink():
            (d / name).symlink_to(os.path.relpath(src, d))
    conf = json.loads((HERE / "library_sources.json").read_text())
    gh, mi = {g["id"]: g for g in conf["github"]}, {x["repo"]: x for x in conf.get("mirrors", [])}
    for m in metas:
        todo = gh.get(m["id"], m)["map"]
        m["style"] = gh.get(m["id"], m).get("style") or ("realistic-pbr" if m["id"].startswith("polyhaven") else "prerendered-isometric" if m["id"].startswith("iso-") else "unsorted")
        if m.get("mirror") in mi:
            x = mi[m["mirror"]]
            todo = [[c, "."] for c in first(x["rules"], m["folder"])]
            m["style"] = first(x["styles"], m["folder"])
            if x["dim"] == "2d":
                todo += [["2d/spritesheets", f"{p.relative_to(packs / m['id']).as_posix()}/*{p2}"] for p, p2 in sheets(packs / m["id"])]
        for cat, sub in todo:
            sub, _, only = ("./" + sub).partition("/*")              # "folder/*.png" takes only the files directly in folder
            sub = sub.removeprefix("./") or "."
            src = packs / m["id"] / sub
            if not src.is_dir():
                continue
            d = by / cat
            d.mkdir(parents=True, exist_ok=True)
            name = m["id"] if sub == "." or only and "mirror" in m else f"{m['id']}__{sub.replace('/', '_')}"
            if sub.startswith("addons/"):
                name = f"{m['id']}__{sub.rsplit('/', 1)[1]}"
            files = [f for f in sorted(src.glob("*" + only) if only else src.rglob("*")) if f.is_file()]
            if only:
                (d / name).mkdir(exist_ok=True)
                for f in [f for f in files if not (d / name / f.name).is_symlink()]:
                    (d / name / f.name).symlink_to(os.path.relpath(f, d / name))
            else:
                (d / name).symlink_to(os.path.relpath(src, d))
            art = [f for f in files if f.suffix.lower() in MODEL] if cat.startswith("3d/") else []
            art = art or [f for f in files if f.suffix.lower() in IMG | {".hdr"}]
            art = [f for f in art if not PROMO.search(f.name)] or art
            cats.setdefault(cat, []).append((m, name, art))
            if only and "mirror" in m:                      # the sheets of a pack that is already linked
                continue
            link("by-style", m["style"], f"{cat.replace('/', '-')}__{name}", src)
            found = [t for t, rx in conf.get("themes", []) if re.search(rx, f"{m['id']}/{sub}", re.I)] or ["general"]
            themes[m["id"], name] = found
            for t in found:
                link("by-theme", t, f"{cat.replace('/', '-')}__{name}", src)
    cache = root / ".thumbs"
    cache.mkdir(exist_ok=True)
    picks, jobs = {}, []
    for cat, groups in cats.items():
        some = spread([g for g in groups if g[2]], 80)
        picks[cat] = [f for _, _, fs in some for f in spread([x for x in fs if not DULL.search(x.name)] or fs, max(1, 40 // len(some)))]
        for f in picks[cat]:
            if f.suffix.lower() in MODEL:
                t = cache / (hashlib.md5(str(f.relative_to(root)).encode()).hexdigest() + ".png")
                if not t.exists():
                    jobs.append([str(f), str(t)])
    own = {}
    for m in metas:                                         # one picture per pack: its own preview, or a small sheet
        shots = sorted((p for p in (packs / m["id"]).rglob("*") if re.match(r"(previews?|cover)(?![a-z])[^/]*\.(png|jpg)$", p.name, re.I)), key=lambda p: (len(p.parts), p.name))
        fs = sorted({f for gs in cats.values() for x, _, v in gs if x is m for f in v})
        own[m["id"]] = shots[:1] or spread([f for f in fs if not DULL.search(f.name)] or fs, 24)
        for f in own[m["id"]]:
            if f.suffix.lower() in MODEL:
                t = cache / (hashlib.md5(str(f.relative_to(root)).encode()).hexdigest() + ".png")
                if not t.exists() and [str(f), str(t)] not in jobs:
                    jobs.append([str(f), str(t)])
    if jobs and shutil.which("blender"):
        parts = [jobs[i::4] for i in range(4) if jobs[i::4]]

        def run(i):
            j = cache / f"jobs{i}.json"
            j.write_text(json.dumps(parts[i]))
            r = subprocess.run(["blender", "-b", "--factory-startup", "--python", str(HERE / "thumbs.py"), "--", str(j)], capture_output=True, text=True, timeout=600)
            return [x for x in r.stdout.splitlines() if x.startswith("THUMB FAIL")]
        with ThreadPoolExecutor(4) as x:
            for lines in x.map(run, range(len(parts))):
                print("\n".join(lines), end="\n" if lines else "")
    for cat, fs in picks.items():
        im = Image.new("RGB", (8 * 130, -(-len(fs) // 8) * 146 or 146), (58, 62, 70))
        d = ImageDraw.Draw(im)
        for i, f in enumerate(fs):
            p = cache / (hashlib.md5(str(f.relative_to(root)).encode()).hexdigest() + ".png") if f.suffix.lower() in MODEL else f
            x, y = i % 8 * 130, i // 8 * 146
            try:
                with Image.open(p) as t:
                    t = t.convert("RGBA")
                    k = 124 // max(t.size)
                    t = t.resize((t.width * k, t.height * k), Image.NEAREST) if k > 1 else ImageOps.contain(t, (124, 124))
                    im.paste(t, (x + (130 - t.width) // 2, y + (128 - t.height) // 2), t)
            except Exception:
                d.text((x + 40, y + 56), f.suffix, fill=(200, 200, 200))
            d.text((x + 3, y + 131), f.stem[:20], fill=(225, 225, 225))
        im.save(prev / (cat.replace("/", "_") + ".png"))
    for pid, fs in own.items():
        if len(fs) == 1 and fs[0].suffix.lower() not in MODEL | {".hdr"}:
            with Image.open(fs[0]) as t:
                im = t.convert("RGBA")
            im.thumbnail((800, 600))
            bg = Image.new("RGB", im.size, (58, 62, 70))
            bg.paste(im, (0, 0), im)
            bg.save(cards / f"{pid}.png")
            continue
        im = Image.new("RGB", (6 * 130, max(1, -(-len(fs) // 6)) * 130), (58, 62, 70))
        for i, f in enumerate(fs):
            p = cache / (hashlib.md5(str(f.relative_to(root)).encode()).hexdigest() + ".png") if f.suffix.lower() in MODEL else f
            try:
                with Image.open(p) as t:
                    t = t.convert("RGBA")
                    k = 120 // max(t.size)
                    t = t.resize((t.width * k, t.height * k), Image.NEAREST) if k > 1 else ImageOps.contain(t, (120, 120))
                    im.paste(t, (i % 6 * 130 + (130 - t.width) // 2, i // 6 * 130 + (130 - t.height) // 2), t)
            except Exception:
                pass
        im.save(cards / f"{pid}.png")
    L = ["# Art library", "", "Generated by `library.py index`. Every pack keeps its licence file and a `SOURCE.json`.",
         "Files are in `packs/`; the `by-` folders hold links to them, so nothing is stored twice.", "",
         "| Open | To see |", "|---|---|", "| `previews/` | one picture sheet per category |", "| `pack-previews/` | one picture per pack |",
         "| `styles/` | measured numbers and examples per art style |", "| `by-category/` | sprites, tiles, houses, characters and so on |",
         "| `by-style/` | pixel art, flat, low-poly and so on |", "| `by-theme/` | medieval, city, space, horror and so on |", "| `catalog.tsv` | every file, for searching |", "",
         "Add packs with `library.py add`, not by hand: links and previews are rebuilt from `packs/`.", "",
         "| Category | Files | Packs | Preview |", "|---|---|---|---|"]
    for cat in sorted(cats):
        n = sum(len(fs) for _, _, fs in cats[cat])
        L.append(f"| [`{cat}`](by-category/{cat}) | {n} | {len({m['id'] for m, _, _ in cats[cat]})} | [sheet](previews/{cat.replace('/', '_')}.png) |")
    count = {}
    for v in themes.values():
        for t in v:
            count[t] = count.get(t, 0) + 1
    L += ["", "| Theme | Sets |", "|---|---|"] + [f"| [`{t}`](by-theme/{t}) | {n} |" for t, n in sorted(count.items())]
    L += ["", "## Packs", "", "| Pack | Style | Author | Licence | Source |", "|---|---|---|---|---|"]
    L += [f"| {m['id']} | {m['style']} | {m['author']} | {m['licence']} | {m['source']} |" for m in metas]
    with (root / "catalog.tsv").open("w") as out:
        out.write("category\tstyle\tpack\tfile\tthemes\n")
        for cat in sorted(cats):
            for m, name, fs in cats[cat]:
                th = ",".join(themes.get((m["id"], name), []))
                out.writelines(f"{cat}\t{m['style']}\t{m['id']}\t{f.relative_to(root).as_posix()}\t{th}\n" for f in fs)
    (root / "LIBRARY.md").write_text("\n".join(L) + "\n")
    print(f"{len(metas)} packs, {len(cats)} categories, {sum(len(fs) for g in cats.values() for _, _, fs in g)} entries")


def find(root, a):
    if not (root / "catalog.tsv").exists():
        sys.exit(f"no art library in {root}: run library.py fetch (2 GB, CC0), or fetch --only PACK for one small pack from references/style-profiles.md")
    rows = [x.split("\t") for x in (root / "catalog.tsv").read_text().splitlines()[1:]]
    words, hit = a.words.lower().split(), {}
    for cat, style, pack, f, theme in rows:
        text = f"{cat} {style} {f}".lower()
        if cat.startswith(a.cat) and a.style in style and a.theme in theme and all(w in text for w in words):
            hit.setdefault((pack, style), {}).setdefault(f, set()).add(cat)
    for (pack, style), fs in sorted(hit.items(), key=lambda x: -len(x[1]))[:a.limit]:
        print(f"{pack}  [{style}]  {len(fs)} files  {', '.join(sorted(set().union(*fs.values())))}")
        print(f"    look: {root / 'pack-previews' / pack}.png")
        print("\n".join(f"    {root / f}" for f in spread(sorted(fs), 3)))
    print(f"{len(hit)} packs, {sum(map(len, hit.values()))} files")


def inbox(root):
    box = root.parent / "inbox"
    box.mkdir(parents=True, exist_ok=True)
    zips = sorted(box.glob("*.zip"))
    for z in zips:
        with zipfile.ZipFile(z) as f:
            names = [n for n in f.namelist() if not n.endswith("/") and "__MACOSX" not in n]
            kinds = {}
            for n in names:
                kinds[Path(n).suffix.lower()] = kinds.get(Path(n).suffix.lower(), 0) + 1
            print(f"== {z.name}: {kinds}")
            lic = [n for n in names if re.search(r"licen[cs]e|terms|readme|credit", n, re.I) and Path(n).suffix.lower() in {".txt", ".md", ""}]
            for n in lic[:3]:
                print(f"   {n}: " + " ".join(f.read(n)[:1500].decode("utf-8", "replace").split())[:600])
            if not lic:
                print("   NO LICENCE FILE: read the download page before adding")
    print(f"{len(zips)} zips in {box}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", type=Path, default=Path.home() / "Documents/ArtReferences/library")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("fetch").add_argument("--only", nargs="+", default=[], metavar="PACK", help="only these packs, for example kaykit-dungeon")
    s.add_parser("index")
    s.add_parser("inbox")
    q = s.add_parser("find")
    q.add_argument("words")
    q.add_argument("--cat", default="")
    q.add_argument("--style", default="")
    q.add_argument("--theme", default="")
    q.add_argument("--limit", type=int, default=12)
    z = s.add_parser("add")
    z.add_argument("file", type=Path)
    for o in ("--id", "--author", "--licence", "--source"):
        z.add_argument(o, required=True)
    z.add_argument("--cat", action="append", required=True)
    i = s.add_parser("isometric")
    i.add_argument("folder", help="pack id, then the folder inside it")
    i.add_argument("--ppu", type=float, default=64)
    i.add_argument("--tag", default="")
    i.add_argument("--cat", action="append")
    a = p.parse_args()
    if a.cmd == "isometric":
        a.cat = a.cat or ["2d/isometric"]
    if a.cmd in ("find", "inbox"):
        return find(a.root, a) if a.cmd == "find" else inbox(a.root)
    bad = fetch(a.root, a.only) if a.cmd == "fetch" else add(a.root, a) if a.cmd == "add" else isometric(a.root, a) if a.cmd == "isometric" else False
    index(a.root)
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
