#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# ///
"""Library of CC0 game sounds and music, sorted by category. Needs ffmpeg for `use`.

  python3 sounds.py fetch                       download the packs in sound_sources.json (pinned)
  python3 sounds.py find "door" --cat objects-actions
  python3 sounds.py use FILE --as sfx_door --out assets/audio
                                                game-ready copy: trimmed, mono 44.1 kHz WAV, safe level, licence recorded
  python3 sounds.py use FILE --as mus_title --out assets/audio --loop
                                                music: OGG at the right loudness (through audio-forge)
  python3 sounds.py add FILE.zip --id name --author A --licence CC0 --source URL [--cat music]
  python3 sounds.py index                       rebuild by-category/, catalog.tsv and LISTEN.html
"""
import argparse, html, io, json, os, re, shutil, subprocess, sys, tarfile, tempfile, urllib.parse, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import urllib.request

HERE = Path(__file__).resolve().parent
CONF = json.loads((HERE / "sound_sources.json").read_text())
AUDIO = {".ogg", ".wav", ".mp3", ".flac"}
LIC = re.compile(r"licen[cs]e", re.I)
CC0 = re.compile(r"cc0|creative commons zero|publicdomain/zero", re.I)
FORGE = HERE.parents[2] / "audio/audio-forge/scripts"
LIMIT = 1_500_000_000
SEAM = 0.02          # seconds


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "game-asset-library/1.0"}), timeout=120) as r:
        return r.read()


def store(packs, meta, files):
    """files: {relative path: bytes}. Written to a temporary folder first, so a failed pack leaves nothing behind."""
    tmp = Path(tempfile.mkdtemp(prefix=".new-", dir=packs))
    try:
        for rel, data in files.items():
            p = (tmp / rel).resolve()
            if not p.is_relative_to(tmp.resolve()):
                raise ValueError(f"unsafe path {rel}")
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        (tmp / "SOURCE.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
        tmp.rename(packs / meta["id"])
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise


def unzip(data):
    with zipfile.ZipFile(data) as z:
        infos = [i for i in z.infolist() if not i.is_dir() and not i.filename.startswith("__MACOSX")]
        if sum(i.file_size for i in infos) > LIMIT:
            raise ValueError("pack is too big")
        return {i.filename: z.read(i) for i in infos if Path(i.filename).suffix.lower() in AUDIO or LIC.search(Path(i.filename).name)}


def fetch(root):
    packs = root / "packs"
    packs.mkdir(parents=True, exist_ok=True)

    def one(s):
        want = {**s.get("folders", {}), **s.get("zips", {})}
        if all((packs / i).exists() for i in want):
            return [f"have  {i}" for i in want]
        out, tree = [], {}
        with tarfile.open(fileobj=io.BytesIO(get(f"https://codeload.github.com/{s['repo']}/tar.gz/{s['commit']}")), mode="r:gz") as t:
            for m in t:
                rel = m.name.partition("/")[2]
                if m.isfile() and (Path(rel).suffix.lower() in AUDIO | {".zip"} or LIC.search(Path(rel).name)):
                    tree[rel] = t.extractfile(m).read()
        for pid, where in want.items():
            if (packs / pid).exists():
                out.append(f"have  {pid}")
                continue
            if where.endswith(".zip"):
                files = unzip(io.BytesIO(tree[where]))
            else:
                pre = where + "/" if where else ""
                files = {k[len(pre):]: v for k, v in tree.items() if k.startswith(pre) and not k.endswith(".zip")}
            lic = [v.decode("utf-8", "replace") for k, v in files.items() if LIC.search(Path(k).name)]
            n = sum(Path(k).suffix.lower() in AUDIO for k in files)
            if not n or not lic or not all(CC0.search(x) for x in lic):
                out.append(f"FAIL  {pid}: {n} sounds, licence {'is not CC0' if lic else 'file missing'}; not kept")
                continue
            store(packs, {"id": pid, "author": s["author"], "licence": "CC0-1.0", "source": f"https://github.com/{s['repo']}/tree/{s['commit']}/{urllib.parse.quote(where)}"}, files)
            out.append(f"ok    {pid}: {n} sounds")
        return out

    def safe(s):
        try:
            return one(s)
        except Exception as e:
            return [f"FAIL  {s['repo']}: {e}"]
    with ThreadPoolExecutor(4) as x:
        res = [r for rs in x.map(safe, CONF["packs"]) for r in rs]
    print("\n".join(res))
    return any(r.startswith("FAIL") for r in res)


def add(root, a):
    packs = root / "packs"
    packs.mkdir(parents=True, exist_ok=True)
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", a.id) or a.cat and not re.fullmatch(r"[a-z][a-z-]*", a.cat):
        sys.exit("--id and --cat are lower-case words with dashes")
    if (packs / a.id).exists():
        sys.exit(f"{a.id} is already in the library")
    files = unzip(a.file)
    if not any(Path(k).suffix.lower() in AUDIO for k in files):
        sys.exit("no sounds in this zip")
    store(packs, {"id": a.id, "author": a.author, "licence": a.licence, "source": a.source, **({"cat": a.cat} if a.cat else {})}, files)
    print(f"ok    {a.id}")


def index(root):
    by, rows, metas = root / "by-category", [], []
    for x in sorted(by.rglob("*"), key=lambda p: -len(p.parts)) if by.exists() else []:   # only links and empty folders go
        if x.is_symlink():
            x.unlink()
        elif x.is_dir() and not any(x.iterdir()):
            x.rmdir()
    for sj in sorted((root / "packs").glob("*/SOURCE.json")):
        m = json.loads(sj.read_text())
        metas.append(m)
        for f in sorted(sj.parent.rglob("*")):
            if f.suffix.lower() not in AUDIO:
                continue
            rel = f.relative_to(root / "packs").as_posix()
            cat = m.get("cat") or next(c for rx, c in CONF["rules"] if re.search(rx, rel, re.I))
            rows.append((cat, m["id"], "packs/" + rel, m["licence"]))
            d = by / cat / m["id"]
            d.mkdir(parents=True, exist_ok=True)
            ln = d / f.name
            if ln.is_symlink():
                ln = d / f.relative_to(sj.parent).as_posix().replace("/", "_")
            ln.symlink_to(os.path.relpath(f, d))
    (root / "catalog.tsv").write_text("category\tpack\tfile\tlicence\n" + "".join("\t".join(r) + "\n" for r in sorted(rows)))
    count = {c: sum(r[0] == c for r in rows) for c in sorted({r[0] for r in rows})}
    L = ["# Sound library", "", "Generated by `sounds.py index`. Open `LISTEN.html` to hear everything.", "", "| Category | Sounds |", "|---|---|"]
    L += [f"| [`{c}`](by-category/{c}) | {n} |" for c, n in count.items()] + ["", "| Pack | Author | Licence | Source |", "|---|---|---|---|"]
    L += [f"| {m['id']} | {m['author']} | {m['licence']} | {m['source']} |" for m in metas]
    (root / "SOUNDS.md").write_text("\n".join(L) + "\n")
    data = json.dumps([[c, p, f] for c, p, f, _ in sorted(rows)]).replace("<", "\\u003c")
    opts = "".join(f"<option value='{html.escape(c)}'>{html.escape(c)} ({n})</option>" for c, n in count.items())
    (root / "LISTEN.html").write_text(PAGE.replace("%OPTS%", opts).replace("%DATA%", data))
    print(f"{len(metas)} packs, {len(count)} categories, {len(rows)} sounds: {count}")


PAGE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Sound library</title>
<style>:root{color-scheme:light dark}body{font:16px/1.5 system-ui,sans-serif;max-width:900px;margin:auto;padding:24px 18px}
.bar{position:sticky;top:0;background:Canvas;padding:10px 0;display:flex;gap:10px;flex-wrap:wrap}input,select,button{font:inherit;padding:7px 11px}input{flex:1;min-width:180px}
.row{display:flex;gap:12px;align-items:center;padding:6px 0;border-top:1px solid #8884}.row div{flex:1;min-width:0;overflow-wrap:anywhere}small{opacity:.7;display:block}</style>
<h1>Sound library</h1><p>Press Play to listen. Copy gives the full path to paste into a request.</p>
<div class="bar"><input id="q" type="search" placeholder="Search: door, coin, laser" aria-label="Search"><select id="c" aria-label="Category"><option value="">All categories</option>%OPTS%</select></div>
<p id="n" role="status"></p><div id="l"></div><script>
const D=%DATA%,A=new Audio(),q=document.getElementById('q'),c=document.getElementById('c'),l=document.getElementById('l'),n=document.getElementById('n');let on=null;
const url=f=>f.split('/').map(encodeURIComponent).join('/'),off=()=>{if(on)on.textContent='Play';on=null};A.onended=off;
function show(){A.pause();off();const w=q.value.toLowerCase().split(/\\s+/),h=D.filter(d=>(!c.value||d[0]==c.value)&&w.every(x=>d.join(' ').toLowerCase().includes(x)));
n.textContent=h.length+' sounds'+(h.length>200?', first 200 shown':'');l.replaceChildren(...h.slice(0,200).map(d=>{const r=document.createElement('div');r.className='row';
const p=document.createElement('button');p.textContent='Play';p.onclick=()=>{const same=on===p;A.pause();off();if(!same){A.src=url(d[2]);A.play();on=p;p.textContent='Stop'}};
const t=document.createElement('div');t.textContent=d[2].split('/').pop();const s=document.createElement('small');s.textContent=d[0]+' / '+d[1];t.append(s);
const k=document.createElement('button');k.textContent='Copy';k.onclick=async()=>{await navigator.clipboard.writeText(decodeURIComponent(new URL(url(d[2]),location).pathname));k.textContent='Copied';setTimeout(()=>k.textContent='Copy',1200)};
r.append(p,t,k);return r}))}q.oninput=c.onchange=show;show()</script></html>"""


def find(root, a):
    if not (root / "catalog.tsv").exists():
        sys.exit(f"no sound library in {root}: run sounds.py fetch (160 MB, CC0)")
    words = a.words.lower().split()
    hit = [r for r in (x.split("\t") for x in (root / "catalog.tsv").read_text().splitlines()[1:]) if r[0].startswith(a.cat) and all(w in " ".join(r).lower() for w in words)]
    for cat, _, f, lic in hit[:a.limit]:
        print(f"{cat:16} {lic:8} {root / f}")
    print(f"{len(hit)} sounds")


def use(root, a):
    src = a.file.resolve()
    pack = next((p for p in src.parents if (p / "SOURCE.json").exists()), None)
    m = json.loads((pack / "SOURCE.json").read_text()) if pack else None
    if not m:
        sys.exit("this file is not in the sound library, so its licence is unknown; add its pack first")
    if not re.fullmatch(r"(mus|amb)_[a-z0-9_]+" if a.loop else r"sfx_[a-z0-9_]+", a.name):
        sys.exit("--as is sfx_name for a sound, or mus_name / amb_name with --loop")
    for tool, get in (("ffmpeg", "ffmpeg"), ("oggenc", "vorbis-tools"))[:2 if a.loop else 1]:
        if not shutil.which(tool):
            sys.exit(f"{tool} is not installed: brew install {get}")
    a.out.mkdir(parents=True, exist_ok=True)
    dest = a.out / f"{a.name}.{'ogg' if a.loop else 'wav'}"
    if dest.exists():
        sys.exit(f"{dest} exists; choose another name")
    if a.loop:
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t) / f"{a.name}.wav"             # blend the end into the start, so the loop point does not click
            seam = f"[0:a]asplit[x][y];[x]atrim=start={SEAM},asetpts=PTS-STARTPTS[body];[y]atrim=end={SEAM}[head];[body][head]acrossfade=d={SEAM}:c1=tri:c2=tri"
            subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-filter_complex", seam, "-ar", "44100", "-ac", "2", str(tmp)], check=True)
            subprocess.run(["uv", "run", "-q", str(FORGE / "master_loop.py"), str(tmp), "--out", str(a.out)], check=True)
    else:
        trim = "silenceremove=start_periods=1:start_threshold=-55dB,areverse,silenceremove=start_periods=1:start_threshold=-55dB,areverse"
        chain = f"aresample=44100,aformat=channel_layouts=mono,{trim}"
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(src), "-af", chain + ",volumedetect", "-f", "null", "-"], capture_output=True, text=True)
        peak = re.search(r"max_volume: (-?[\d.]+) dB", r.stderr)
        if not peak:
            sys.exit(f"cannot read {src.name}, or it is silent")
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-af", f"{chain},volume={a.peak - float(peak[1])}dB", "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(dest)], check=True)
    note = a.out / "LICENSES.md"
    if not note.exists():
        note.write_text("# Sound licences\n\n| File | From | Author | Licence | Source |\n|---|---|---|---|---|\n")
    with note.open("a") as f:
        f.write(f"| {dest.name} | {src.name} | {m['author']} | {m['licence']} | {m['source']} |\n")
    print(dest)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", type=Path, default=Path.home() / "Documents/ArtReferences/sounds")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("fetch")
    s.add_parser("index")
    q = s.add_parser("find")
    q.add_argument("words")
    q.add_argument("--cat", default="")
    q.add_argument("--limit", type=int, default=20)
    z = s.add_parser("add")
    z.add_argument("file", type=Path)
    for o in ("--id", "--author", "--licence", "--source"):
        z.add_argument(o, required=True)
    z.add_argument("--cat", help="one category for the whole pack; without it, file names decide")
    u = s.add_parser("use")
    u.add_argument("file", type=Path)
    u.add_argument("--as", dest="name", required=True)
    u.add_argument("--out", type=Path, required=True)
    u.add_argument("--loop", action="store_true")
    u.add_argument("--peak", type=float, default=-11, help="peak level in dB (default -11; -17 for fast repeats, -9 for alerts)")
    a = p.parse_args()
    if a.cmd in ("find", "use"):
        return find(a.root, a) if a.cmd == "find" else use(a.root, a)
    bad = fetch(a.root) if a.cmd == "fetch" else add(a.root, a) if a.cmd == "add" else False
    index(a.root)
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
