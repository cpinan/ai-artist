#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.15"
# dependencies = ["pillow", "numpy"]
# ///
"""Rigged 3D model in, finished animated game character out: one sprite sheet, Godot scene, JSON and GIF previews.

  uv run character.py Knight.glb --list
  uv run character.py Knight.glb -o art/generated/knight --name knight --view topdown4 --height 32
  uv run character.py Slime.fbx  -o art/generated/slime  --name slime  --view side --height 40 --style smooth
  uv run character.py Knight.glb -o out --name knight --clips "idle=Idle:4,attack=1H_Melee_Attack_Chop:6" \\
        --hide "2H_Sword|Offhand" --hue 220      # --hue makes a colour variant, such as an enemy team
  uv run character.py Body.gltf --anims UAL1_Standard.glb -o out --name hero      # clips from another file with the same skeleton
  uv run character.py Knight.glb -o out --name knight --height 128 --style smooth --double      # 16 frames for HD

Rows are clip and direction, columns are frames. Every frame has the same size and the same ground point, so feet do not
slide between animations. Without --clips it picks idle, walk, run, attack, hit, jump and death from the clip names.
"""
import argparse, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
R8 = ["down", "down_left", "left", "up_left", "up", "up_right", "right", "down_right"]
VIEWS = {  # directions, start turn, camera elevation, names
    "side": (1, 270, 0, ["right"]), "topdown4": (4, 0, 40, R8[::2]), "topdown8": (8, 0, 40, R8),
    "iso4": (4, 45, 30, R8[1::2]), "iso8": (8, 0, 30, R8)}
# frame counts: the median of nine professional sprite packs
AUTO = [("idle", r"^(?!.*(sit|lie|jump|2h|unarmed|attack|crouch|talk|torch|pistol|spell|swim|sword|driv)).*idle", 8), ("walk", r"walk(?!.*(back|slow|formal))", 8), ("run", r"^(?!.*strafe).*run", 8), ("run", r"^jog|sprint", 8),
        ("attack", r"^(?!.*(idle|hit|2h|block|jump)).*(1h_melee.*chop|attack|bite)", 8), ("hit", r"^(?!block|.*attack).*(^|_)(hit|recievehit|receivehit|hitreact|hitrec|damage)", 4),
        ("jump", r"^(?!.*attack).*jump(?!.*(idle|land|start))", 6), ("death", r"death(?!.*pose)|die", 8)]


def blender(*args):
    r = subprocess.run(["blender", "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(HERE / "render_directions.py"), "--", *map(str, args)],
                       capture_output=True, text=True)
    if r.returncode:
        lines = [x for x in (r.stdout + r.stderr).strip().splitlines() if x.strip() and not x.startswith("Blender quit")]
        sys.exit("\n".join(lines[-3:]))
    return r.stdout


def shrink(im, size):
    """Area average with weighted alpha, so transparent pixels do not darken the edge."""
    a = np.asarray(im, np.float32) / 255
    a[..., :3] *= a[..., 3:]
    ch = [np.asarray(Image.fromarray(a[..., i]).resize(size, Image.BOX)) for i in range(4)]
    al = np.maximum(ch[3], 1e-6)
    return np.stack([np.clip(c / al, 0, 1) for c in ch[:3]] + [ch[3]], -1)


def hue(a, deg):
    """Turn the hue of coloured pixels; greys and skin stay."""
    h = np.asarray(Image.fromarray((a[..., :3] * 255).astype(np.uint8)).convert("HSV"), np.float32).copy()
    m = (h[..., 1] > 110) & ~((h[..., 0] > 8) & (h[..., 0] < 32) & (h[..., 2] > 150))
    h[..., 0] = np.where(m, (h[..., 0] + deg / 360 * 256) % 256, h[..., 0])
    a[..., :3] = np.asarray(Image.fromarray(h.astype(np.uint8), "HSV").convert("RGB"), np.float32) / 255
    return a


def vivid(frames):
    """Colour like hand-made pixel art: more contrast, tinted greys, shadows turn to blue and lights to yellow. One setting for all frames."""
    solid = [f[..., 3] > .5 for f in frames]
    px = np.concatenate([f[m][:, :3] for f, m in zip(frames, solid)])
    h = np.asarray(Image.fromarray((px[None] * 255).round().astype(np.uint8)).convert("HSV"), np.float32)[0] / 255
    lo, hi = np.percentile(h[:, 2], (4, 97))
    v = np.clip((h[:, 2] - lo) / max(hi - lo, .05), 0, 1)
    v = .45 * v + .55 * v * v * (3 - 2 * v)
    power = min((.5, .6, .7, .8, .9, 1, 1.15, 1.3, 1.5, 1.8), key=lambda g: abs((.13 + .85 * v ** g).mean() - np.clip((.13 + .85 * v).mean(), .53, .62)))
    v = .13 + .85 * v ** power                                                           # neither a dark nor a pale figure as a whole
    hue_, s = h[:, 0], h[:, 1] * 1.35
    grey = np.clip((.14 - h[:, 1]) / .08, 0, 1)                                          # greys become blue steel: clear in the shadow, almost white in the light
    hue_ = np.where(grey > .5, 222 / 360, hue_)
    s = s * (1 - grey) + grey * (.34 - .28 * v)
    s = np.clip(s * np.clip(.37 / max(s.mean(), .01), .75, 1.5), 0, .85)
    goal, turn = np.where(v < .5, 250 / 360, 55 / 360), np.where(v < .5, (.5 - v) * 28, (v - .5) * 10) / 360     # lights turn less, or skin gets yellow
    turn = turn * (1 - grey)
    way = (goal - hue_ + .5) % 1 - .5                                                    # the short way round the colour circle
    hue_ = (hue_ + np.clip(way, -turn, turn)) % 1
    px = np.asarray(Image.fromarray((np.stack([hue_, s, v], -1)[None] * 255).round().astype(np.uint8), "HSV").convert("RGB"), np.float32)[0] / 255
    at = 0
    for f, m in zip(frames, solid):
        f[m, :3] = px[at:at + m.sum()]
        at += m.sum()


def spread(pal, count, least):
    """Few clear tones in place of many similar ones: drop close colours, and keep at most 5 tones of one hue, from dark to light."""
    order = [np.array(c, np.float32) for c, _ in sorted(zip(pal.tolist(), count), key=lambda x: -x[1])]
    h = lambda c: np.asarray(Image.fromarray((c[None, None] * 255).round().astype(np.uint8)).convert("HSV"))[0, 0]
    for gap in (.10, .08, .065, .05, .04, .03):
        keep = []
        for c in order:
            if all(np.abs((c - k) * (.55, .77, .33)).sum() > gap for k in keep):
                keep.append(c)
        family = {}
        for c in keep:
            q = h(c)
            family.setdefault(int(q[0] / 32 + .5) % 8 if q[1] > 38 else "grey", []).append(c)
        keep = []
        for tones in family.values():
            tones.sort(key=lambda c: c.max())
            keep += [tones[i] for i in sorted({round(k * (len(tones) - 1) / 4) for k in range(5)})]
        if len(keep) >= least:
            break
    return np.array(keep, np.float32)


def outline(a, colour, px):
    solid = a[..., 3] > 0.5
    ring = solid.copy()
    for _ in range(px):
        g = np.pad(ring, 1)
        ring = g[1:-1, 1:-1] | g[:-2, 1:-1] | g[2:, 1:-1] | g[1:-1, :-2] | g[1:-1, 2:]
    edge = ring & ~solid
    if a[..., 3][~solid].any():                       # smooth edges: put the line under the sprite
        al = a[..., 3:4]
        base = np.zeros_like(a)
        base[ring] = (*colour, 1)
        out = base.copy()
        out[..., :3] = a[..., :3] * al + base[..., :3] * (1 - al)
        out[..., 3] = np.maximum(al[..., 0], base[..., 3])
        return out
    a[edge] = (*colour, 1)
    return a


def rgb(x):
    x = x.strip().lstrip("#")
    if not re.fullmatch("[0-9a-fA-F]{6}", x):
        sys.exit(f"not a colour: {x}")
    return tuple(int(x[i:i + 2], 16) / 255 for i in (0, 2, 4))


def export(out, name, rows, ground, nearest, extra, side=1):
    """rows: (animation, [float RGBA frames], fps, loop). Writes the sheet, SpriteFrames, scene, JSON and one GIF per `side` rows."""
    H, W = rows[0][1][0].shape[:2]
    cols = max(len(r[1]) for r in rows)
    if cols * W > 4096 or len(rows) * H > 4096:
        print(f"warning: the sheet is {cols * W}x{len(rows) * H}; some phones stop at 4096")
    sheet, subs, anims, index = Image.new("RGBA", (cols * W, len(rows) * H)), [], [], {}
    pic = lambda f: Image.fromarray((np.clip(f, 0, 1) * 255).round().astype(np.uint8))
    for r, (an, frames, fps, loop) in enumerate(rows):
        for i, f in enumerate(frames):
            sheet.paste(pic(f), (i * W, r * H))
            subs.append(f'[sub_resource type="AtlasTexture" id="f{r}_{i}"]\natlas = ExtResource("1")\nregion = Rect2({i * W}, {r * H}, {W}, {H})\n')
        index[an] = {"row": r, "frames": len(frames), "fps": fps, "loop": loop}
        fr = ", ".join(f'{{\n"duration": 1.0,\n"texture": SubResource("f{r}_{i}")\n}}' for i in range(len(frames)))
        anims.append(f'{{\n"frames": [{fr}],\n"loop": {str(loop).lower()},\n"name": &"{an}",\n"speed": {fps}\n}}')
    out.mkdir(parents=True, exist_ok=True)
    sheet.save(out / f"{name}.png", optimize=True)
    (out / f"{name}.tres").write_text(f'[gd_resource type="SpriteFrames" load_steps={len(subs) + 2} format=3]\n\n[ext_resource type="Texture2D" path="{name}.png" id="1"]\n\n'
                                      + "\n".join(subs) + "\n[resource]\nanimations = [" + ", ".join(anims) + "]\n")
    one = rows[0][0]
    (out / f"{name}.tscn").write_text(f'[gd_scene load_steps=2 format=3]\n\n[ext_resource type="SpriteFrames" path="{name}.tres" id="1"]\n\n[node name="{name.title().replace("_", "")}" type="AnimatedSprite2D"]\n'
                                      + f'texture_filter = {1 if nearest else 2}\nsprite_frames = ExtResource("1")\nanimation = &"{one}"\nautoplay = "{one}"\noffset = Vector2({W / 2 - ground[0]:g}, {H / 2 - ground[1]:g})\n')
    (out / f"{name}.json").write_text(json.dumps({"image": f"{name}.png", "frame": [W, H], "ground_point": list(ground), "animations": index, **extra}, indent=1) + "\n")
    (out / "preview").mkdir(exist_ok=True)
    z = max(1, 160 // H)
    for k in range(0, len(rows), side):
        group, fs = rows[k:k + side], []
        for i in range(len(group[0][1])):
            im = Image.new("RGBA", (W * side, H), (96, 108, 118, 255))
            for d, row in enumerate(group):
                im.alpha_composite(pic(row[1][i]), (d * W, 0))
            fs.append(im.convert("RGB").resize((im.width * z, im.height * z), Image.NEAREST))
        gif = group[0][0] if side == 1 else group[0][0].removesuffix("_" + group[0][0].split("_", 1)[1]) if "_" in group[0][0] else group[0][0]
        fs[0].save(out / "preview" / f"{gif}.gif", save_all=True, append_images=fs[1:], duration=max(20, int(1000 / group[0][2])), loop=0)
    print(f"{out / name}.png  {sheet.width}x{sheet.height}, frame {W}x{H}, {len(index)} animations, {len(subs)} frames")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("model", type=Path)
    p.add_argument("-o", "--out", type=Path)
    p.add_argument("--name")
    p.add_argument("--list", action="store_true", help="show meshes and clips")
    p.add_argument("--view", choices=VIEWS, default="topdown4")
    p.add_argument("--turn", type=float, default=0, help="turn the model first, when its front is not where the preview shows it")
    p.add_argument("--height", type=int, default=32, help="height of the standing character in pixels")
    p.add_argument("--style", choices=["pixel", "smooth"], default="pixel")
    p.add_argument("--clips", help="game name=clip name:frames, separated by commas")
    p.add_argument("--anims", type=Path, help="take the clips from this model file; it needs the same skeleton")
    p.add_argument("--double", action="store_true", help="twice the frames, as HD characters have; only without --clips")
    p.add_argument("--hide", default="", help="meshes to leave out, regular expression")
    p.add_argument("--colours", type=int, default=24, help="pixel style: shared palette size")
    p.add_argument("--vivid", action="store_true", help="pixel style: strong contrast, clear tones and coloured shadows, as in hand-made pixel art")
    p.add_argument("--palette", help="pixel style: fixed palette, hex colours separated by commas, or a .hex file")
    p.add_argument("--outline", default="", help="hex colour, or none (default: dark for pixel, none for smooth)")
    p.add_argument("--hue", type=float, default=0, help="turn the colours by this many degrees")
    a = p.parse_args()
    if not shutil.which("blender"):
        sys.exit("blender is not on the PATH")
    if not a.model.exists():
        sys.exit(f"no such file: {a.model}")
    more = ["--anims", a.anims.resolve()] if a.anims else []
    info = blender(a.model, "--list", *more)
    if a.list:
        return print("\n".join(x for x in info.splitlines() if x.startswith(("MESHES", "CLIPS", "HEIGHT"))))
    if not a.out:
        sys.exit("-o is missing")
    if not 8 <= a.height <= 1024:
        sys.exit("--height is 8 to 1024 pixels")
    if a.out.exists() and any(a.out.iterdir()):
        sys.exit(f"{a.out} is not empty; choose a new folder")
    name = re.sub(r"[^a-z0-9]+", "_", (a.name or a.model.stem).lower()).strip("_")
    have = re.findall(r"(?:^CLIPS |, )(.+?) \([\d.]+s\)", re.search(r"^CLIPS.*$", info, re.M)[0], re.M)
    if a.clips:
        pick = [(g.strip(), c.partition(":")[0], int(c.partition(":")[2] or 6)) for g, _, c in (x.partition("=") for x in a.clips.split(","))]
    else:
        pick = [(g, next(c for c in have if re.search(rx, c, re.I)), n) for g, rx, n in AUTO if any(re.search(rx, c, re.I) for c in have)]
        pick = [(g, c, n * (1 + a.double)) for i, (g, c, n) in enumerate(pick) if g not in [x[0] for x in pick[:i]]]
    if not pick:
        sys.exit(f"this model has no clips I recognise. Use --clips. Found: {', '.join(have) or 'none'}")
    if len({c for _, c, _ in pick}) < len(pick):
        sys.exit(f"the same clip is used twice: {pick}")
    dirs, start, elev, names = VIEWS[a.view]
    tall = float(re.search(r"^HEIGHT ([\d.]+)", info, re.M)[1])
    over = 4 if a.height <= 128 else 2
    a.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        t = Path(t) / "r"
        blender(a.model, "--out", t, "--name", "c", "--ppu", a.height * over / tall, "--dirs", dirs, "--start", start + a.turn, "--elevation", elev,
                "--action", ",".join(f"{c}:{n}" for _, c, n in pick), *(["--hide", a.hide] if a.hide else []), *more)
        meta = {g: json.loads((t / f"c_{c.lower().replace(' ', '_')}.json").read_text()) for g, c, _ in pick}
        raw = {(g, d, i): Image.open(t / f"c_{meta[g]['clip']}_{d}_{i:02d}.png").convert("RGBA").copy() for g, _, n in pick for d in range(dirs) for i in range(n)}
    first = next(iter(meta.values()))
    boxes = [im.getchannel("A").point(lambda v: 255 * (v > 40)).getbbox() for im in raw.values()]
    if boxes[0] is None:
        sys.exit("the first frame is empty: check --hide")
    boxes = [b for b in boxes if b]                                      # some models vanish at the end of a death clip
    px, py = (v * first["size"] for v in first["pivot"])
    b0 = boxes[0]
    k = (b0[3] - b0[1]) / a.height                                       # source pixels per final pixel, measured on the first pose
    pad = 2
    left, right = int(np.ceil((px - min(b[0] for b in boxes)) / k)) + pad, int(np.ceil((max(b[2] for b in boxes) - px) / k)) + pad
    up, down = int(np.ceil((py - min(b[1] for b in boxes)) / k)) + pad, int(np.ceil((max(b[3] for b in boxes) - py) / k)) + pad
    left = right = max(left, right)                                      # the ground point stays in the middle, so flipping works
    W, H = left + right, up + down
    H += H % 2
    done = {}
    for key, im in raw.items():
        crop = im.transform((round(W * 4), round(H * 4)), Image.AFFINE, (k / 4, 0, px - left * k, 0, k / 4, py - up * k), Image.BILINEAR)
        f = shrink(crop, (W, H))
        done[key] = hue(f, a.hue) if a.hue else f
    line = a.outline or ("#1b1826" if a.style == "pixel" else "none")
    if a.style == "pixel":
        for f in done.values():
            f[..., 3] = f[..., 3] > 0.5
        if a.vivid:
            vivid(list(done.values()))
        if a.palette:
            text = Path(a.palette).read_text() if Path(a.palette).is_file() else a.palette
            pal = np.array([rgb(x) for x in re.split(r"[\s,]+", text.strip())], np.float32)
        else:
            some = np.concatenate([f[f[..., 3] > 0][:, :3] for f in done.values()])
            q = Image.fromarray((some[None] * 255).astype(np.uint8)).quantize(a.colours * (1 + a.vivid), Image.MEDIANCUT, kmeans=3)
            pal = np.array(q.getpalette()[:3 * a.colours * (1 + a.vivid)], np.float32).reshape(-1, 3)[sorted(set(np.asarray(q).ravel()))] / 255
            if a.vivid:
                pal = spread(pal, np.unique(np.asarray(q), return_counts=True)[1], 17 if a.height >= 28 else 12)
        w = np.array([0.55, 0.77, 0.33], np.float32)
        for f in done.values():
            m = f[..., 3] > 0
            f[m, :3] = pal[((f[m][:, None, :3] - pal[None]) * w).__pow__(2).sum(-1).argmin(1)]
            f[~m] = 0
    if line != "none":
        done = {key: outline(f, rgb(line), 1 if a.style == "pixel" else max(1, a.height // 64)) for key, f in done.items()}
    rows = []
    for g, _, n in pick:
        m = meta[g]
        fps = round((n if m["loop"] else max(1, n - 1)) / max(m["seconds"], 0.05), 2)
        rows += [(g if dirs == 1 else f"{g}_{names[d]}", [done[g, d, i] for i in range(n)], fps, m["loop"]) for d in range(dirs)]
    export(a.out, name, rows, (left, up), a.style == "pixel", {"view": a.view, "source": a.model.name}, dirs)
    print("clips: " + ", ".join(f"{g}={c}:{n}" for g, c, n in pick))


if __name__ == "__main__":
    main()
