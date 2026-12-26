#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""Neon-toy 3D sets from a short spec: chunky dark models with pale edges and a few glowing lines. Look and rules: references/neon-toy.md.

  uv run neon3d.py example > spec.json              a full set: ship, tunnel, roads, gate, mine, truck, pickups, planets, station, props
  uv run neon3d.py spec.json -o out/                models/*.glb, views/*.png (transparent), kit.json (triangles, size, where pieces join)
  uv run neon3d.py spec.json -o out/ --only ship,gate

Kinds: ship police road tube gate toll mine hauler pickup planet tower portal rock crate barrel beacon. A new kind is a function in neon_build.py.
Needs Blender. About 6 seconds for each piece, up to 4 pieces at once."""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

HERE = Path(__file__).resolve().parent
COLOURS = {"navy": "#2b2d4c", "navy_light": "#3f4270", "dark": "#1c1b2e", "ink": "#0d0c18", "road": "#272b48", "white": "#e8e6f2", "accent": "#ee3f98", "canopy": "#3d6cb4",
           "steel": "#8f8cab", "steel_dark": "#4d4a68", "frame": "#7fbf9f", "frame_edge": "#b9ecd0", "amber": "#eda020", "amber_light": "#ffc24a", "red": "#9c3b52", "red_dark": "#6d2a44",
           "crimson": "#b02a50", "rock": "#4f4862", "ring": "#5d92dc", "ring_light": "#a9c9f5",
           "glow_pink": "#ff3d9e", "glow_mint": "#3dffa0", "glow_blue": "#2fb4ff", "glow_red": "#ff3434", "glow_amber": "#ffab2e",
           "core_pink": "#ffc4e2", "core_mint": "#d2ffe6", "core_blue": "#cdeeff", "core_red": "#ffb9a8", "core_amber": "#ffecc0"}
LIGHT = {"sky": "#7c80a8", "ground": "#3a3654", "rims": ["#e88ab8", "#7fd0ee"], "sun": 4.0, "power": 1.05}
EXAMPLE = [
    {"name": "ship", "kind": "ship", "span": 5.4, "sweep": 1.3, "engines": 1, "views": ["nose", "back", "side", "top"]},
    {"name": "tube_straight", "kind": "tube", "path": "straight", "length": 8}, {"name": "tube_curve", "kind": "tube", "path": "curve", "radius": 8, "views": ["high"]},
    {"name": "tube_ribbed", "kind": "tube", "path": "straight", "length": 8, "rib": True, "views": ["low"]},
    {"name": "road_straight", "kind": "road", "path": "straight", "length": 8, "views": ["high"]}, {"name": "road_curve", "kind": "road", "path": "curve", "radius": 8, "views": ["high"]},
    {"name": "road_ramp", "kind": "road", "path": "ramp", "length": 8, "rise": 2, "arrows": "pink", "views": ["high"]},
    {"name": "gate", "kind": "gate", "views": ["face", "side", "hero"]}, {"name": "mine", "kind": "mine", "views": ["face", "hero"]},
    {"name": "hauler", "kind": "hauler", "views": ["back", "hero", "front"]},
    {"name": "boost", "kind": "pickup", "icon": "gem", "glow": "pink", "views": ["face"]}, {"name": "repair", "kind": "pickup", "icon": "plus", "glow": "mint", "views": ["face"]},
    {"name": "planet_green", "kind": "planet", "look": "bands", "colours": ["#2c8a62", "#58bd78", "#a9e27f"], "seed": 3},
    {"name": "planet_pink", "kind": "planet", "look": "craters", "colours": ["#a8336a", "#d9568f", "#f28db6"], "seed": 5},
    {"name": "planet_ring", "kind": "planet", "look": "bands", "bands": 4, "colours": ["#2a62bd", "#3f86dd", "#79b6f5"], "seed": 8, "ring": True},
    {"name": "planet_gold", "kind": "planet", "look": "craters", "colours": ["#a86a1c", "#dc9b34", "#f6c763"], "seed": 11},
    {"name": "tower", "kind": "tower", "views": ["face"]}, {"name": "portal", "kind": "portal", "views": ["hero"]},
    {"name": "rock_a", "kind": "rock", "seed": 2}, {"name": "rock_b", "kind": "rock", "seed": 7}, {"name": "rock_c", "kind": "rock", "seed": 12},
    {"name": "police_ship", "kind": "police", "views": ["nose", "back"]}, {"name": "toll_gate", "kind": "toll", "open": 0, "views": ["hero", "face"]},
    {"name": "crate", "kind": "crate"}, {"name": "barrel", "kind": "barrel"}, {"name": "beacon", "kind": "beacon", "views": ["face"]}]


def light(f, power):
    """Put the soft light of the lamps around them, also over the transparent background. Then cut the empty border away."""
    g = f.with_suffix(".glow.png")
    a, m = (np.asarray(Image.open(p).convert("RGBA"), np.float32) / 255 for p in (f, g))
    lamp = m[..., :3] * m[..., 3:]
    grey = lamp.mean(2, keepdims=True)
    lamp = np.clip(grey + (lamp - grey) * 1.25, 0, 1)         # the light is a little stronger in colour than the lamp
    s, halo = a.shape[0], 0
    for r, k in ((.008, .6), (.025, .7), (.06, .6)):
        halo = halo + k * gaussian_filter(lamp, (r * s, r * s, 0))
    e = np.minimum(np.arange(s), np.arange(s)[::-1]) / (s * .06)
    halo = np.clip(halo * power * np.minimum(1, np.minimum(e[:, None], e[None]))[..., None], 0, 1)      # nothing may end in a straight line at the border
    halo = halo * (1 - .85 * np.clip(lamp.max(2, keepdims=True), 0, 1))      # the lamp keeps its own colour
    solid = a[..., :3] * a[..., 3:]
    rgb = 1 - (1 - solid) * (1 - halo)
    al = np.clip(1 - (1 - a[..., 3:]) * (1 - halo.max(2, keepdims=True)), 0, 1)
    out = np.dstack([np.where(al > 0, rgb / np.maximum(al, 1e-4), 0).clip(0, 1), al])
    im = Image.fromarray((out * 255 + .5).astype("uint8"))
    x0, y0, x1, y1 = im.getchannel("A").point(lambda v: 255 * (v > 0)).getbbox()
    w = Image.new("RGBA", (x1 - x0 + 8, y1 - y0 + 8))
    w.paste(im.crop((x0, y0, x1, y1)), (4, 4))
    w.save(f), g.unlink()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("spec"), p.add_argument("-o", "--out"), p.add_argument("--only", default=""), p.add_argument("--glow", type=float, default=1, help="0 = no soft light in the pictures")
    o = p.parse_args()
    if o.spec == "example":
        return print(json.dumps({"size": 640, "light": LIGHT, "colours": COLOURS, "pieces": EXAMPLE}, indent=1))
    if not o.out:
        sys.exit("-o is needed")
    blender = shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"
    if not Path(blender).exists():
        sys.exit("Blender was not found")
    spec = json.loads(Path(o.spec).read_text())
    spec["colours"], spec["light"] = COLOURS | spec.get("colours", {}), LIGHT | spec.get("light", {})
    names = [q["name"] for q in spec["pieces"]]
    todo = o.only.split(",") if o.only else names
    known = set(__doc__.split("Kinds: ")[1].split(". A new")[0].split())
    bad = [f"no piece called {n}" for n in todo if n not in names] + [f"{q['name']}: unknown kind {q['kind']}" for q in spec["pieces"] if q["kind"] not in known] + [f"two pieces are called {n}" for n in set(names) if names.count(n) > 1]
    if bad:
        sys.exit("\n".join(bad))
    out = Path(o.out).resolve()
    for d in ("models", "views"):
        (out / d).mkdir(parents=True, exist_ok=True)
    views, n = {q["name"]: q.get("views", ["hero"]) for q in spec["pieces"]}, min(4, len(todo))
    with tempfile.NamedTemporaryFile("w", suffix=".json") as t:
        t.write(json.dumps(spec)), t.flush()

        def run(part):
            r = subprocess.run([blender, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(HERE / "neon_build.py"), "--", t.name, str(out), ",".join(part)], capture_output=True, text=True, timeout=600)
            line = [x for x in r.stdout.splitlines() if x.startswith("NEON ")]
            if r.returncode or not line:
                return "\n".join((r.stderr or r.stdout).strip().splitlines()[-4:])
            for q in part:
                for v in views[q]:
                    light(out / "views" / f"{q}_{v}.png", o.glow)
            return json.loads(line[0][5:])
        with ThreadPoolExecutor(n) as x:
            res = list(x.map(run, [todo[i::n] for i in range(n)]))
    if any(isinstance(r, str) for r in res):
        sys.exit("\n".join(r for r in res if isinstance(r, str)))
    f = out / "kit.json"
    kit = (json.loads(f.read_text()) if f.exists() else {}) | {k: v for r in res for k, v in r.items()}
    f.write_text(json.dumps(kit, indent=1))
    for k in todo:
        v = kit[k]
        print(f"{k}: {v['triangles']} triangles, {v['materials']} materials, {' x '.join(map(str, v['size_m']))} m" + (f", next piece at {v['next']['at']} heading {v['next']['heading']}" if "next" in v else ""))


if __name__ == "__main__":
    main()
