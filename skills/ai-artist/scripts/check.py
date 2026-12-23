#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""One check for a folder of finished game assets. Exit 1 when something is wrong.

  uv run check.py out/                       pictures, sheets, tiles and models; needs no game engine
  uv run check.py out/ --godot               also loads everything in Godot; only when the user wants it
  uv run check.py out/ --demo demo.gif       also shows every piece moving in a small lit Godot room and records it
  uv run check.py out/ --pixel               pixel art: also hard edges, few colours
  uv run check.py out/ --hd                  HD art: also refuses small pictures that were stretched

FAIL means broken: exit 1. WARN means look at it: it can be on purpose, and the exit code stays 0.

Looks for: empty pictures, art cut off at the edge, magenta left over, green or magenta edges, tiles with a visible seam (names with "tile"), sheets whose
frames do not fit or touch (names like fire_8_frames), feet that leave the ground line in idle and walk, loops that jump, pixel art
with two pixel sizes, models with too many surfaces (each one is a draw call), without tangents or far from their origin, pictures over 4096 px, models with missing files or too many triangles, and
with --godot anything Godot cannot load. Palette and feet position for pixel art: sprite-forge verify_assets.py. Sound: audio-forge."""
import argparse
import itertools
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

GODOT = os.environ.get("GODOT_BIN", "/Applications/Godot.app/Contents/MacOS/Godot")
FULL = ("scene", "background", "bg", "tile", "texture", "preview", "panorama", "sky")      # these may fill the whole picture
LOAD = {".png", ".webp", ".jpg", ".svg", ".glb", ".wav", ".ogg", ".mp3"}


STANDS = re.compile("idle|walk|stand|breath")               # the feet stay on one line in these
FREE = re.compile("fly|float|hop|jump|fall|death|die|attack|hit|hurt|run|spin|appear|fire|flame|smoke|spark|explo|burst|splash|magic|wave|beam")


def changes(rgba):
    """Where the colour changes from one pixel to the next: downwards, and across."""
    a = rgba.astype(int) * (rgba[..., 3:] > 0)
    return (a[1:] != a[:-1]).any(2), (a[:, 1:] != a[:, :-1]).any(2)


def grid_of(lines):
    """The largest step, up to 8, that every line fits on. Needs 8 different lines, so chance cannot give a false answer."""
    n = np.nonzero(lines)[0]
    if len(n) < 8:
        return 1
    return next((k for k in range(8, 1, -1) if len(set((n % k).tolist())) == 1 and np.ptp(n) >= 7 * k), 1)


def mixed_pixels(a):
    """Position of a part drawn with larger pixels than the rest, or None."""
    down, across = changes(a)
    k = min(grid_of(down.any(1)), grid_of(across.any(0)))
    if k > 1:                                               # the whole picture is enlarged: that is one size, so go back to 1x
        y, x = np.nonzero(down.any(1))[0][0] + 1, np.nonzero(across.any(0))[0][0] + 1
        a = a[y % k::k, x % k::k]
        down, across = changes(a)
    z = 32
    for y in range(0, a.shape[0] - z + 1, 8):
        for x in range(0, a.shape[1] - z + 1, 8):
            u, v = down[y:y + z - 1, x:x + z], across[y:y + z, x:x + z - 1]
            if min(grid_of(u.any(1)), grid_of(v.any(0))) > 1:
                return x * k, y * k
    return None


def pixel_art(p, a, strict):
    al = a[..., 3]
    seen = a[al > 0][:, :3]
    colours = len(np.unique(seen, axis=0)) if len(seen) else 0
    soft = ((al > 0) & (al < 255)).sum() / max(1, (al > 0).sum())
    if not strict and (soft or colours > 64):
        return []                                           # not pixel art
    bad = []
    if soft > .001:
        bad.append(f"blurred: {soft:.1%} of the pixels are half transparent")
    if colours > 64:
        bad.append(f"{colours} colours, too many for pixel art: enlarged with blur, or never reduced")
    if not bad and (at := mixed_pixels(a)):
        bad.append(f"{'' if strict else 'WARN '}two pixel sizes in one picture, near x {at[0]} y {at[1]}")
    return bad


def tinted_edge(a):
    """Share of the edge that is green or magenta while the inside is not: a rest of the background colour."""
    al = a[..., 3]
    if al.min() > 0 or min(al.shape) < 64:
        return 0, ""
    n = max(2, round(max(al.shape) / 340))
    gone = (al == 0).astype(np.uint8) * 255
    wide = np.asarray(Image.fromarray(gone).filter(ImageFilter.MaxFilter(2 * n + 1))) > 0
    edge, inside = wide & (al > 60), ~wide & (al > 60)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    worst = 0, ""
    for name, t in (("green", g - np.maximum(r, b)), ("magenta", np.minimum(r, b) - g)):
        x, y = (t[edge] > 40).mean() if edge.any() else 0, (t[inside] > 40).mean() if inside.any() else 1
        if x > .004 and x > 4 * y and x > worst[0]:
            worst = x, name
    return worst


def glow_left(a):
    """Name of the background colour that is left as a bright patch outside the outline, or ''."""
    from assets import halo
    if a[..., 3].min() > 0 or min(a.shape[:2]) < 128:
        return ""
    px, reach = a.astype(np.float32), max(4, max(a.shape[:2]) // 80)
    return next((n for n, bg in (("magenta", (255, 0, 255)), ("green", (0, 255, 0))) if halo(px, np.array(bg, np.float32), reach).any()), "")


def sharpness(im):
    """Detail at the finest step, compared with coarse detail. Real HD art gives .19 or more, art stretched to twice its size about .08."""
    c = Image.new("RGBA", im.size, (128, 128, 128, 255))
    c.alpha_composite(im)
    g = c.convert("L")
    a = np.asarray(g, float)
    fine, coarse = (abs(a - np.asarray(g.resize((max(1, g.width // k), max(1, g.height // k)), Image.LANCZOS).resize(g.size, Image.BICUBIC), float)) for k in (2, 8))
    m = np.asarray(im)[..., 3] > 250
    if m.sum() < 1000 or (t := np.quantile(coarse[m], .9)) < 2:
        return None                                         # too small or too plain to judge
    q = m & (coarse >= t)
    return fine[q].mean() / coarse[q].mean()


def motion(p, a):
    """Feet and loops, for sheets with a .json beside them and for names like hero_walk_8_frames."""
    h, w = a.shape[:2]
    clips, view = [], ""
    for j in (p.with_suffix(".json"), *sorted(p.parent.glob("*.json"))):
        try:
            d = json.loads(j.read_text())
            if j != p.with_suffix(".json") and d.get("image") != p.name:
                continue
            fw, fh = d["frame"]
            clips = [(n, [a[c["row"] * fh:(c["row"] + 1) * fh, i * fw:(i + 1) * fw] for i in range(c["frames"])], c.get("loop"), n in d.get("leaves_ground", [])) for n, c in d["animations"].items()]
            view = d.get("view", "")
            break
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue                                        # another kind of .json
    m = re.search(r"_(\d+)_frames$", p.stem)
    if not clips and m and w % int(m[1]) == 0:
        clips = [(p.stem, np.split(a, int(m[1]), axis=1), None, False)]
    bad = []
    for name, frames, loop, up in clips:
        rows = [np.nonzero((f[..., 3] > 128).any(1))[0] for f in frames]
        if len(frames) < 3 or not all(len(r) for r in rows):
            continue
        stands = bool(STANDS.search(name.lower()))
        low = [int(r.max()) for r in rows]
        body = max(low) - min(int(r.min()) for r in rows)
        drift = max(low) - min(low)
        # seen from above, a foot in front is lower in the picture than a foot behind
        if not up and not FREE.search(name.lower()) and drift > max(1, body * (.08 if view.startswith(("top", "iso")) else .03)):
            bad.append(f"{'' if stands else 'WARN '}{name}: the lowest point moves {drift} px (feet leave the ground line)")
        if stands or loop:
            flat = [f[..., :3].astype(int) * (f[..., 3:] > 0) for f in frames]
            step = [abs(x - y).mean() for x, y in itertools.pairwise(flat)]
            back = abs(flat[-1] - flat[0]).mean()
            if back > 2 * max(step) and back > .5:
                bad.append(f"{name}: the loop jumps from the last frame to the first ({back / max(max(step), .01):.1f} times the largest step)")
    return bad


def picture(p, pixel=False, hd=False):
    im = Image.open(p).convert("RGBA")
    a = np.asarray(im).astype(int)
    al, bad = a[..., 3], []
    h, w = al.shape
    if al.max() < 8:
        return ["is empty"]
    if max(h, w) > 4096:
        bad.append(f"{w}x{h}: over 4096 px, too big for many phones")
    mg = ((np.minimum(a[..., 0], a[..., 2]) - a[..., 1] > 150) & (abs(a[..., 0] - a[..., 2]) < 40) & (al > 40)).mean()
    if mg > .0005:
        bad.append(f"magenta left over ({mg:.1%} of the picture)")
    elif (e := tinted_edge(a))[0]:
        bad.append(f"WARN {e[1]} edge: {e[0]:.1%} of the edge still has the background colour")
    elif not re.search(r"sheet|atlas", p.stem.lower()) and (g := glow_left(a)):
        bad.append(f"WARN bright {'pink' if g == 'magenta' else g} patch at the outline: maybe a glow in the background colour. Look at it; paint again with another --seed or --bg")
    if hd and (s := sharpness(im)) is not None and s < .15:
        bad.append(f"{'' if s < .11 else 'WARN '}stretched: a small picture was enlarged to {w}x{h}, or it is blurred on purpose (sharpness {s:.2f}, HD art has .19 or more)")
    full = any(k in p.stem.lower() for k in FULL)
    if not full:
        if al.min() > 250:
            bad.append("no transparent background")
        else:
            cut = [n for n, e in (("top", al[0]), ("bottom", al[-1]), ("left", al[:, 0]), ("right", al[:, -1])) if (e > 200).mean() > .02]
            if cut:
                bad.append("art is cut off at the " + ", ".join(cut))
    if "tile" in p.stem.lower() and al.min() > 250:
        c = a[..., :3].astype(float)
        for x, n in ((c, "top and bottom"), (c.transpose(1, 0, 2), "left and right")):
            inside = abs(np.diff(x, axis=0)).mean((1, 2))
            seam = abs(x[0] - x[-1]).mean()
            if seam > max(inside.max(), 1.5):
                bad.append(f"visible seam between {n} ({seam:.1f}, inside at most {inside.max():.1f})")
    m = re.search(r"_(\d+)_frames$", p.stem)
    if m:
        k = int(m[1])
        if w % k:
            bad.append(f"{w} px cannot be divided into {k} frames")
        else:
            q = w // k
            if any((al[:, q * i - 1] > 200).any() or (al[:, q * i] > 200).any() for i in range(1, k)):
                bad.append("a frame touches the next one")
    return bad + pixel_art(p, a, pixel or "pixel" in p.stem.lower()) + motion(p, a)


def bounds(j):
    """Lowest and highest corner of the model in the scene, with every node's place, turn and size."""
    def local(n):
        if "matrix" in n:
            return np.array(n["matrix"], float).reshape(4, 4).T
        x, y, z, w = n.get("rotation", (0, 0, 0, 1))
        m = np.eye(4)
        m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                              [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * n.get("scale", (1, 1, 1))
        m[:3, 3] = n.get("translation", (0, 0, 0))
        return m
    nodes, out = j.get("nodes", []), []
    children = {c for n in nodes for c in n.get("children", [])}
    todo = [(i, np.eye(4)) for i in range(len(nodes)) if i not in children]
    while todo:
        i, up = todo.pop()
        m = up @ local(nodes[i])
        todo += [(c, m) for c in nodes[i].get("children", [])]
        for q in j["meshes"][nodes[i]["mesh"]]["primitives"] if "mesh" in nodes[i] else []:
            c = j["accessors"][q["attributes"]["POSITION"]]
            if "min" in c:
                out += [(m @ [*v, 1])[:3] for v in itertools.product(*zip(c["min"], c["max"]))]
    return (np.min(out, 0), np.max(out, 0)) if out else None


def model(p, most, surfaces=8):
    b = p.read_bytes()
    if b[:4] != b"glTF":
        return ["is not a .glb file"]
    j = json.loads(b[20:20 + struct.unpack("<I", b[12:16])[0]])
    n = sum(j["accessors"][q["indices"] if "indices" in q else q["attributes"]["POSITION"]]["count"] // 3 for m in j.get("meshes", []) for q in m["primitives"])
    bad = [f"needs the missing file {x['uri']}" for x in j.get("images", []) + j.get("buffers", []) if x.get("uri") and not x["uri"].startswith("data:") and not (p.parent / x["uri"]).exists()]
    parts = [q for m in j.get("meshes", []) for q in m["primitives"]]
    if len(parts) > surfaces:
        bad.append(f"{len(parts)} surfaces, more than {surfaces}: each one is a draw call, so join materials")
    bumpy = {i for i, m in enumerate(j.get("materials", [])) if "normalTexture" in m}
    if any(q.get("material") in bumpy and "TANGENT" not in q["attributes"] for q in parts):
        bad.append("WARN normal map without tangents: export them, or keep Ensure Tangents on in Godot")
    if not j.get("skins") and (b := bounds(j)):
        lo, hi = b
        size = max(hi - lo)
        # the origin belongs at the bottom centre, or in the middle for things that hang, turn or fly
        if size > 0 and (min(abs(lo[1]), abs(lo[1] + hi[1]) / 2) > .1 * size or max(abs(lo[0] + hi[0]), abs(lo[2] + hi[2])) / 2 > .25 * size):
            bad.append(f"WARN the origin is neither at the bottom nor in the middle (lowest point {lo[1]:.2f} m, highest {hi[1]:.2f} m)")
    return bad + ([f"{n} triangles, more than {most}"] if n > most else []) + ([] if n else ["has no triangles"])


LOADER = '''extends SceneTree
func _init() -> void:
	var bad := 0
	for n: String in FileAccess.get_file_as_string("res://list.txt").split("\\n", false):
		var r: Resource = load("res://" + n)
		var ok := r != null
		if r is PackedScene:
			var made := (r as PackedScene).instantiate()
			ok = made != null
			if ok: made.free()
		if not ok:
			print("CANNOT LOAD ", n); bad += 1
	print("LOADED ", bad)
	quit()
'''
ROOM = '''extends Node2D
var t := 0.0
var fires: Array[PointLight2D] = []
var movers: Array[AnimatedSprite2D] = []
func lamp(p: Vector2, r: float, c: Color, e: float) -> PointLight2D:
	var g := GradientTexture2D.new()
	g.fill = GradientTexture2D.FILL_RADIAL; g.fill_from = Vector2(.5, .5); g.fill_to = Vector2(1, .5)
	g.width = 256; g.height = 256; g.gradient = Gradient.new(); g.gradient.colors = PackedColorArray([Color.WHITE, Color.BLACK])
	var l := PointLight2D.new()
	l.texture = g; l.texture_scale = r / 128; l.color = c; l.energy = e; l.position = p
	add_child(l)
	return l
func _ready() -> void:
	var m := CanvasModulate.new()
	m.color = Color(.62, .66, .78); add_child(m)
	for d: Dictionary in JSON.parse_string(FileAccess.get_file_as_string("res://room.json")):
		var x: Texture2D = load("res://" + str(d.file))
		if d.kind == "fill":
			var q := TextureRect.new()
			q.texture = x; q.stretch_mode = TextureRect.STRETCH_TILE; q.scale = Vector2(.5, .5); q.position = Vector2(d.x, d.y); q.size = Vector2(d.w, d.h) * 2
			add_child(q)
			continue
		var k: float = d.h / x.get_height()
		var at := Vector2(d.x + d.w / 2, d.y + d.h / 2)
		if d.frames > 1:
			var f := SpriteFrames.new()
			f.set_animation_speed("default", 12)
			for i in int(d.frames):
				var a := AtlasTexture.new()
				a.atlas = x; a.region = Rect2(i * x.get_width() / d.frames, 0, x.get_width() / d.frames, x.get_height()); f.add_frame("default", a)
			var s := AnimatedSprite2D.new()
			s.sprite_frames = f; s.scale = Vector2(k, k); s.position = at; add_child(s); s.play()
		else:
			var s := Sprite2D.new()
			s.texture = x; s.scale = Vector2(k, k); s.position = at; add_child(s)
		if d.light: fires.append(lamp(at - Vector2(0, d.h * .15), d.h * 1.3, Color("ffb062"), 1.3))
func _process(dt: float) -> void:
	t += dt
	for i in fires.size(): fires[i].energy = 1.3 + .12 * sin(t * 11.0 + i) + .08 * sin(t * 17.3)
'''


def layout(files):
    """Pack the pictures in rows on a wall and a floor, 1280x720."""
    W, H, out, things = 1280, 720, [], []
    for p in files:
        im = Image.open(p)
        m = re.search(r"_(\d+)_frames$", p.stem)
        k = int(m[1]) if m else 1
        if "tile" in p.stem or any(q in p.stem for q in ("scene", "background", "preview")):
            continue
        things.append([p.name, im.width / k / im.height, k])
    wall = next((p.name for p in files if "wall" in p.stem and "tile" in p.stem), None)
    floor = next((p.name for p in files if "tile" in p.stem and "wall" not in p.stem), None)
    for n, y, h in ((wall or floor, 0, 460), (floor or wall, 460, 260)):
        if n:
            out.append(dict(file=n, kind="fill", x=0, y=y, w=W, h=h, frames=1, light=False))
    rh = 200
    while things:                                            # largest row height that still fits
        rows, x = [[]], 16
        for t in things:
            w = rh * t[1]
            if x + w > W - 16 and rows[-1]:
                rows.append([])
                x = 16
            rows[-1].append((t, x, w))
            x += w + 14
        if len(rows) * (rh + 12) <= H - 12 or rh < 40:
            break
        rh -= 8
    for i, r in enumerate(rows if things else []):
        for (n, _, k), x, w in r:
            f = min(1, (W - 32) / w)
            out.append(dict(file=n, kind="sprite", x=x, y=12 + i * (rh + 12), w=w * f, h=rh * f, frames=k, light=bool(re.search("fire|_lit|lantern|lamp|torch|flame", n)) and "unlit" not in n))
    return out


def godot(folder, files, demo):
    if not Path(GODOT).exists():
        return ["Godot was not found: set GODOT_BIN"]
    bad = []
    with tempfile.TemporaryDirectory(prefix="check_") as tmp:
        g = Path(tmp)
        names = []
        for p in files:
            n = p.relative_to(folder)
            (g / n).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(p, g / n)
            names.append(n.as_posix())
        (g / "project.godot").write_text('config_version=5\n[application]\nconfig/name="check"\nrun/main_scene="res://main.tscn"\n[display]\nwindow/size/viewport_width=1280\nwindow/size/viewport_height=720\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n')
        (g / "main.tscn").write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://main.gd" id="1"]\n[node name="Main" type="Node2D"]\nscript = ExtResource("1")\n')
        (g / "main.gd").write_text(ROOM)
        (g / "load.gd").write_text(LOADER)
        (g / "list.txt").write_text("\n".join(names))
        top = [p for p in files if p.parent == folder and p.suffix == ".png"]
        (g / "room.json").write_text(json.dumps(layout(top)))

        def run(*a, t=90):
            try:
                r = subprocess.run([GODOT, "--path", str(g), *a], capture_output=True, text=True, timeout=t)
                return r.stdout + r.stderr
            except subprocess.TimeoutExpired:
                return "ERROR: Godot took too long"
        log = run("--headless", "--import") + (o := run("--headless", "--script", "res://load.gd"))
        bad += sorted({x.strip()[:200] for x in log.splitlines() if x.startswith(("ERROR", "CANNOT LOAD", "SCRIPT ERROR"))})
        if "LOADED 0" not in o and not bad:
            bad.append("Godot did not finish loading")
        if demo and not bad:
            (g / "shot").mkdir()
            (g / "shot/.gdignore").write_text("")
            log = run("--write-movie", str(g / "shot/f.png"), "--fixed-fps", "12", "--quit-after", "26", t=60)
            bad += sorted({x.strip()[:200] for x in log.splitlines() if x.startswith(("ERROR", "SCRIPT ERROR"))})
            f = sorted((g / "shot").glob("f*.png"))[1:25]
            if f:
                Image.open(f[len(f) // 2]).convert("RGB").save(demo.with_suffix(".png"))
                r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "12", "-start_number", f[0].stem[1:], "-i", str(g / "shot/f%08d.png"), "-frames:v", str(len(f)), "-vf",
                                    "scale=800:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=220[p];[b][p]paletteuse=dither=sierra2_4a", str(demo)], capture_output=True, text=True)
                if r.returncode:
                    return bad + ["the demo GIF failed: " + r.stderr[-200:]]
                print(f"demo: {demo} and {demo.with_suffix('.png')}")
            else:
                bad.append("Godot recorded nothing")
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--demo", type=Path)
    ap.add_argument("--godot", action="store_true", help="also load every file in Godot; --demo includes this")
    ap.add_argument("--no-godot", action="store_true", help="the default since 1.1.0; kept for old commands")
    ap.add_argument("--triangles", type=int, default=20000)
    ap.add_argument("--surfaces", type=int, default=8, help="most surfaces (materials) in one model")
    ap.add_argument("--pixel", action="store_true", help="every picture is pixel art")
    ap.add_argument("--hd", action="store_true", help="also refuse pictures that were stretched")
    a = ap.parse_args()
    files = sorted(p for p in a.folder.rglob("*") if p.suffix.lower() in LOAD)
    if not files:
        sys.exit(f"NOT CHECKED: no assets in {a.folder}")
    bad = warn = 0
    for p in files:
        for e in picture(p, a.pixel, a.hd) if p.suffix.lower() in (".png", ".webp") else model(p, a.triangles, a.surfaces) if p.suffix.lower() == ".glb" else []:
            soft = e.startswith("WARN ")
            print(f"{'WARN' if soft else 'FAIL'} {p.relative_to(a.folder)}: {e.removeprefix('WARN ')}")
            warn += soft
            bad += not soft
    engine = (a.godot or a.demo) and not a.no_godot
    if engine:
        for e in godot(a.folder, files, a.demo):
            print("FAIL Godot:", e)
            bad += 1
    print(f"{len(files)} files, {bad} problems, {warn} warnings" + ("" if not engine else ", all loaded in Godot" if not bad else ""))
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
