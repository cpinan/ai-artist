#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""One check for a folder of finished game assets. Exit 1 when something is wrong.

  uv run check.py out/                       pictures, sheets, tiles, models, then loads everything in Godot
  uv run check.py out/ --demo demo.gif       also shows every piece moving in a small lit Godot room and records it
  uv run check.py out/ --no-godot

Looks for: empty pictures, art cut off at the edge, magenta left over, tiles with a visible seam (names with "tile"), sheets whose
frames do not fit or touch (names like fire_8_frames), pictures over 4096 px, models with missing files or too many triangles, and
anything Godot cannot load. Palette and feet position for pixel art: sprite-forge verify_assets.py. Sound: audio-forge."""
import argparse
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
from PIL import Image

GODOT = os.environ.get("GODOT_BIN", "/Applications/Godot.app/Contents/MacOS/Godot")
FULL = ("scene", "background", "bg", "tile", "texture", "preview", "panorama", "sky")      # these may fill the whole picture
LOAD = {".png", ".webp", ".jpg", ".svg", ".glb", ".wav", ".ogg", ".mp3"}


def picture(p):
    a = np.asarray(Image.open(p).convert("RGBA")).astype(int)
    al, bad = a[..., 3], []
    h, w = al.shape
    if al.max() < 8:
        return ["is empty"]
    if max(h, w) > 4096:
        bad.append(f"{w}x{h}: over 4096 px, too big for many phones")
    mg = ((np.minimum(a[..., 0], a[..., 2]) - a[..., 1] > 150) & (abs(a[..., 0] - a[..., 2]) < 40) & (al > 40)).mean()
    if mg > .0005:
        bad.append(f"magenta left over ({mg:.1%} of the picture)")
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
    return bad


def model(p, most):
    b = p.read_bytes()
    if b[:4] != b"glTF":
        return ["is not a .glb file"]
    j = json.loads(b[20:20 + struct.unpack("<I", b[12:16])[0]])
    n = sum(j["accessors"][q["indices"] if "indices" in q else q["attributes"]["POSITION"]]["count"] // 3 for m in j.get("meshes", []) for q in m["primitives"])
    bad = [f"needs the missing file {x['uri']}" for x in j.get("images", []) + j.get("buffers", []) if x.get("uri") and not x["uri"].startswith("data:") and not (p.parent / x["uri"]).exists()]
    return bad + ([f"{n} triangles, more than {most}"] if n > most else []) + ([] if n else ["has no triangles"])


LOADER = '''extends SceneTree
func _init() -> void:
	var bad := 0
	for n: String in FileAccess.get_file_as_string("res://list.txt").split("\\n", false):
		var r: Resource = load("res://" + n)
		if r == null or (r is PackedScene and (r as PackedScene).instantiate() == null):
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
    ap.add_argument("--no-godot", action="store_true")
    ap.add_argument("--triangles", type=int, default=20000)
    a = ap.parse_args()
    files = sorted(p for p in a.folder.rglob("*") if p.suffix.lower() in LOAD)
    if not files:
        sys.exit(f"NOT CHECKED: no assets in {a.folder}")
    bad = 0
    for p in files:
        for e in picture(p) if p.suffix.lower() in (".png", ".webp") else model(p, a.triangles) if p.suffix.lower() == ".glb" else []:
            print(f"FAIL {p.relative_to(a.folder)}: {e}")
            bad += 1
    if not a.no_godot:
        for e in godot(a.folder, files, a.demo):
            print("FAIL Godot:", e)
            bad += 1
    print(f"{len(files)} files, {bad} problems" + (" (Godot skipped)" if a.no_godot else ", all loaded in Godot" if not bad else ""))
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
