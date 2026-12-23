#!/usr/bin/env python3
"""An animated 3D dog from a small spec: any coat on a hound with hanging ears, realistic (76,000 triangles, fur, 2K maps) or late-1990s style (about 800).

  python3 dog3d.py example > dog.json                    a calico dog; --look chocolate, tan, grey
  python3 dog3d.py dog.json -o out/                      realistic: idle, walk, trot, run. About 1 minute
  python3 dog3d.py dog.json -o out/ --retro              64x64 texture, 16 colours: idle, walk, run. About 10 seconds
  python3 dog3d.py dog.json -o out/ --no-preview         only the model
  python3 dog3d.py dog.json -o out/ --only coat          after a change of colours: keeps the shape of the last run in out/work

Needs Blender and uv. Makes <name>.glb, textures/, preview/ (transparent) and spec.json. See references/creatures.md."""
import argparse
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent / "dog3d"
CALICO = {
    "name": "calico_dog", "colours": {"base": "#e6dfd3", "second": "#ab6933", "third": "#2b2726"},
    "patches": [{"colour": c, "at": a, "size": s} for c, a, s in (
        ("second", [.09, -.12, .43], [.09, .13, .12]), ("second", [.09, .21, .43], [.10, .10, .10]), ("second", [-.08, .205, .31], [.06, .10, .10]),
        ("second", [.075, -.15, .30], [.05, .07, .11]), ("second", [.02, .05, .30], [.05, .07, .04]),
        ("third", [-.06, .02, .46], [.10, .17, .10]), ("third", [-.075, -.17, .33], [.05, .075, .15]), ("third", [.085, .19, .27], [.06, .09, .11]),
        ("third", [.03, .10, .475], [.05, .05, .03]), ("third", [0, .47, .53], [.06, .17, .13]), ("third", [-.05, -.235, .52], [.045, .06, .05]))],
    "retro_spots": [[.40, .30, .17, .27, "second"], [.63, .66, .16, .27, "third"], [.27, .92, .13, .22, "second"], [.80, .16, .09, .20, "third"], [.16, .62, .10, .22, "second"]],
    "face": {"left": "second", "right": "third", "blaze": True, "muzzle": True}, "socks": .15, "tail_tip": True,
    "eyes": "#45220f", "collar": "#1d7c7c", "hair": 1.0, "head": 1.2, "muzzle": .8}
PLAIN = {**{k: v for k, v in CALICO.items() if k != "retro_spots"}, "patches": [], "face": {"left": "base", "right": "base", "blaze": False, "muzzle": False}, "socks": 0, "tail_tip": False}
LOOKS = {"calico": CALICO,
         "chocolate": {**PLAIN, "name": "chocolate_dog", "colours": {"base": "#5a3826"}, "hair": .6, "head": 1.24, "eyes": "#5a3414", "collar": "#b03030"},
         "tan": {**PLAIN, "name": "tan_dog", "colours": {"base": "#c39a63"}, "hair": .8, "collar": "#2d5fa8"},
         "grey": {**PLAIN, "name": "grey_dog", "colours": {"base": "#e8e8e6", "second": "#4a4d52"}, "hair": 1.4, "eyes": "#6fa3c4", "collar": None, "socks": .20, "tail_tip": True,
                   "patches": [{"colour": "second", "at": a, "size": s} for a, s in (([0, .03, .48], [.13, .30, .10]), ([0, -.21, .50], [.11, .10, .06]), ([0, .47, .53], [.06, .17, .13]))],
                   "face": {"left": "second", "right": "second", "blaze": True, "muzzle": True}}}


def bad(spec):
    """Every fault in the spec, in words. Checked before anything starts."""
    e = [f"unknown key {k!r}: use {', '.join(CALICO)}" for k in spec if k not in CALICO]
    e += [f"missing key {k!r}" for k in CALICO if k not in spec and k != "retro_spots"]
    if e:
        return e
    hexa = lambda v: isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v)
    if not re.fullmatch(r"[a-z0-9_]+", str(spec["name"])):
        e.append("name: only a-z, 0-9 and _")
    cols = spec["colours"]
    e += [f"colours: {k!r} is not base, second or third" for k in cols if k not in ("base", "second", "third")]
    e += [f"colours.{k}: write it as #rrggbb" for k, v in cols.items() if not hexa(v)]
    e += ["colours: base is missing"] * ("base" not in cols)
    e += [f"{k}: write it as #rrggbb" for k in ("eyes", "collar") if not hexa(spec[k]) and not (k == "collar" and spec[k] is None)]
    e += [f"{k}: {spec[k]} is outside {a} to {b}" for k, a, b in (("hair", .4, 1.6), ("head", 1.1, 1.3), ("muzzle", .65, 1.0), ("socks", 0, .28)) if not a <= float(spec[k] or 0) <= b]
    for i, q in enumerate(spec["patches"]):
        if q.get("colour") not in cols:
            e.append(f"patches[{i}]: colour {q.get('colour')!r} is not in colours")
        if len(q.get("at", [])) != 3 or len(q.get("size", [])) != 3 or min(q["size"]) <= 0:
            e.append(f"patches[{i}]: at and size need three numbers, size above 0")
    e += [f"face.{k}: {spec['face'].get(k)!r} is not in colours" for k in ("left", "right") if spec["face"].get(k) not in cols]
    e += [f"face.{k}: write true or false" for k in ("blaze", "muzzle") if not isinstance(spec["face"].get(k), bool)]
    return e


def run(cmd, env):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, env=env)
    text = r.stdout + r.stderr
    if r.returncode:
        raise SystemExit(f"{Path(str(cmd[-1])).name}: a step failed\n" + "\n".join(text.strip().splitlines()[-15:]))
    return [q for q in text.splitlines() if re.match(r"TRIANGLES|LEG|hair cards|texels|PAWS|colours", q)]


def finish(glb):
    """Hair must be cut out, not blended, or its cards sort wrongly in a game."""
    b = glb.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    g = json.loads(b[20:20 + n])
    for m in g["materials"]:
        m.pop("alphaMode", None)
        m["doubleSided"] = m["name"] == "dog_hair"
        if m["name"] == "dog_hair":
            m["alphaMode"], m["alphaCutoff"] = "MASK", .4
    j = json.dumps(g, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    rest = b[20 + n:]
    glb.write_bytes(b[:8] + struct.pack("<II", 20 + len(j) + len(rest), len(j)) + b"JSON" + j + rest)


PICTURES = """
import sys, glob, os
from PIL import Image
F, O, retro = sys.argv[1], sys.argv[2], sys.argv[3] == "1"
soft = lambda f, k: (lambda i: i.convert("RGBa").resize((int(i.width * k), int(i.height * k)), Image.BILINEAR).convert("RGBA"))(Image.open(f))
def sheet(name, n, cols, k):
    p = [soft(f"{F}/{name}_{i}.png", k) for i in range(n)]; w, h = p[0].size; s = Image.new("RGBA", (w * cols, h * -(-n // cols)))
    for i, q in enumerate(p): s.paste(q, (i % cols * w, i // cols * h))
    s.save(f"{O}/{'turnaround' if name == 'turn' else name}.png")
sheet("turn", 6, 3, 1.5 if retro else .5)
if not retro: sheet("face", 3, 3, .5)
def gif(im):
    p = im.convert("RGB").quantize(255, dither=Image.Dither.NONE); p.paste(255, mask=im.getchannel("A").point(lambda v: 255 * (v < 128))); return p
for n in ("idle", "walk", "trot", "run"):
    f = [gif(soft(q, 2 if retro else 1)) for q in sorted(glob.glob(f"{F}/{n}_*.png"))]
    if f: f[0].save(f"{O}/{n}.gif", save_all=True, append_images=f[1:], duration=83 if retro else 100 if n == "idle" else 30, loop=0, transparency=255, disposal=2)
"""


def main():
    if sys.argv[1:2] == ["example"]:
        ap = argparse.ArgumentParser(prog="dog3d.py example")
        ap.add_argument("--look", choices=LOOKS, default="calico")
        print(json.dumps(LOOKS[ap.parse_args(sys.argv[2:]).look], indent=1))
        return
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", type=Path)
    ap.add_argument("-o", "--out", type=Path, required=True)
    ap.add_argument("--retro", action="store_true", help="late-1990s console style")
    ap.add_argument("--size", type=int, default=2048, choices=(512, 1024, 2048, 4096), help="size of the body maps")
    ap.add_argument("--only", choices=("coat",), help="use the shape in out/work again")
    ap.add_argument("--no-preview", action="store_true")
    a = ap.parse_args()
    try:
        spec = json.loads(a.spec.read_text())
    except (OSError, ValueError) as e:
        sys.exit(f"{a.spec}: {e}")
    if e := bad(spec):
        sys.exit(f"{a.spec} has faults:\n- " + "\n- ".join(e))
    for tool, how in (("blender", "brew install --cask blender"), ("uv", "brew install uv")):
        if not shutil.which(tool):
            sys.exit(f"{tool} is not installed: {how}")
    out = a.out.resolve()
    glb, work, tex, pre = out / f"{spec['name']}.glb", out / "work", out / "textures", out / "preview"
    if a.only and not (work / "low.blend").exists():
        sys.exit(f"{work}/low.blend is missing: run once without --only")
    if glb.exists() and not a.only:
        sys.exit(f"{glb} exists: choose another folder, or --only coat for new colours")
    for d in (work, tex, pre):
        d.mkdir(parents=True, exist_ok=True)
    (out / "spec.json").write_text(json.dumps(spec, indent=1) + "\n")
    env = {**os.environ, "DOG_SPEC": str(out / "spec.json"), "PYTHONDONTWRITEBYTECODE": "1"}
    py = lambda s, *q: run(["uv", "run", "-q", "--with", "numpy", "--with", "scipy", "--with", "pillow", "--with", "scikit-image", "python", HERE / s, *q], env)
    bl = lambda s, *q: run(["blender", "-b", "--factory-startup", "--python-exit-code", "1", "--python", HERE / s, "--", *q], env)
    log, n = [], spec["name"]
    if a.retro:
        log += py("retro_texture.py", tex / f"{n}_texture.png") + bl("retro_model.py", tex / f"{n}_texture.png", glb)
    else:
        with ThreadPoolExecutor(2) as pool:
            hair = pool.submit(py, "cards.py", tex / f"{n}_cards.png", tex / f"{n}_eye.png")
            if not a.only:
                print("shape and maps ...", flush=True)
                py("sculpt.py", work / "hi.npz")
                bl("bake.py", work / "hi.npz", work, a.size)
            print("coat, hair, skeleton and clips ...", flush=True)
            log += py("coat.py", work, tex)
            hair.result()
        log += bl("assemble.py", work, tex, glb)
        finish(glb)
        log += bl("paws.py", glb)
    if not a.no_preview:
        print("previews ...", flush=True)
        with tempfile.TemporaryDirectory() as f, ThreadPoolExecutor(3) as pool:
            jobs = [pool.submit(bl, "retro_preview.py", glb, f)] if a.retro else [pool.submit(bl, "preview.py", glb, f, w) for w in ("idle", "walk", "turn", "trot", "run", "face")]
            for j in jobs:
                j.result()
            run(["uv", "run", "-q", "--with", "pillow", "python", "-c", PICTURES, f, pre, int(a.retro)], env)
    if a.retro:
        shutil.rmtree(work)
    print("\n".join(log))
    print(f"{glb}  {glb.stat().st_size / 1e6:.1f} MB\nLook at: {pre if not a.no_preview else 'no previews made'}\nCheck: uv run {HERE.parent}/check.py {out}" + ("" if a.retro else " --triangles 90000"))


if __name__ == "__main__":
    main()
