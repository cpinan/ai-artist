"""Idle, walk and fly for the black dragon: sheet, Godot files and GIFs.
uv run --with pillow --with numpy --with scipy python animate_dragon.py"""
import json, sys
from math import cos, pi, radians, sin
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from PIL import Image
from dragon import CX, GY, IDLE, add, dragon
from ink import joint

OUT = Path(__file__).resolve().parent.parent
FPS = dict(idle=8, walk=10, fly=12)
N = 8


def shift(pts, d): return [add(p, d) for p in pts]
def turn(pts, o, a):
    c, s = cos(radians(a)), sin(radians(a))
    return [(o[0] + (x - o[0]) * c - (y - o[1]) * s, o[1] + (x - o[0]) * s + (y - o[1]) * c) for x, y in pts]
def sway(tail, amp, ph): return [add(p, (amp * .25 * k * cos(ph - k * .7), amp * k * sin(ph - k * .7))) for p, k in zip(tail, (0, .25, .6, 1))]


def idle(i):
    t = 2 * pi * i / N
    b = sin(t)                                               # breath in and out
    P = dict(IDLE)
    up = (0, 2.9 * b)
    P["chest"] = add(IDLE["chest"], (.9 * b, 2.9 * b))
    P["head"] = add(IDLE["head"], (.4 * sin(t - .7), 3.2 * sin(t - .7)))
    P["head_rot"] = -1.5 * sin(t - .7)
    P["jaw"] = 7 * max(0, sin(t + pi))                       # breathes out through the mouth
    P["fist"] = 18 * max(0, sin(t - .4))
    for k, lag in (("near_arm", .3), ("far_arm", .5)):
        a = IDLE[k]
        P[k] = [add(a[0], up), add(a[1], (-1.6 * sin(t - lag) * (1 if k == "near_arm" else -.6), 1.4 * sin(t - lag))), add(a[2], (0, 1.8 * sin(t - lag - .3)))]
    P["tail"] = sway(IDLE["tail"], 7, t + 1)
    for k, m in (("near_wing", 1), ("far_wing", .8)):
        w = shift(IDLE[k], up)
        P[k] = turn(w, w[0], 3.6 * m * sin(t - .5))
    return P


STRIDE, L1, L2 = 32, 16.5, 19.5
def foot(p, x0):
    """Half the cycle the foot stands and slides back with the ground at a constant speed. Then it swings forward."""
    p %= 1
    if p < .5:
        return (x0 + STRIDE * (.5 - 2 * p), 11), 0
    q = (p - .5) * 2
    e = q * q * (3 - 2 * q)
    return (x0 + STRIDE * (e - .5), 11 + 13 * sin(pi * q) ** .8), -26 * sin(pi * min(q * 1.5, 1)) + 16 * max(0, q - .5) * 2 * (1 - q) * 2


def walk(i):
    p, P = i / N, dict(IDLE)
    t = 2 * pi * p
    drop = 1.9 * cos(2 * t - .5)                             # the body is lowest just after each foot lands
    hipd = (0, -2.2 - drop)
    roll = sin(t + pi / 4)
    P["hip"] = add(IDLE["hip"], hipd)
    P["chest"] = add(IDLE["chest"], (2 + 1.2 * roll, -2.2 - drop * 1.15))
    P["head"] = add(IDLE["head"], (3 + .8 * roll, -3 - 1.9 * cos(2 * t - 1.2)))
    P["head_rot"] = -3 + 1.5 * cos(2 * t - 1)
    for k, x0, ph in (("near", -5, p), ("far", 2, p + .5)):
        hip = add(IDLE[k + "_leg"][0], hipd)
        a, rot = foot(ph, x0)
        knee, ank = joint(hip, a, L1, L2, 1)
        assert np.hypot(ank[0] - a[0], ank[1] - a[1]) < .4, "the leg is too short: the foot would slide"
        P[k + "_leg"], P[k + "_foot"] = [hip, knee, ank], rot
    s = cos(t)                                               # arms swing against the legs
    n, f = IDLE["near_arm"], IDLE["far_arm"]
    d = (2 + 1.2 * roll, -2.2 - drop * 1.1)
    P["near_arm"] = [add(n[0], (d[0] - 2.5 * s, d[1] + 1.5 * s)), add(n[1], (d[0] - 5 * s + 2, d[1] + 2.5 * s)), add(n[2], (d[0] - 12 * s + 4, d[1] + 3 + 4 * abs(s)))]
    P["far_arm"] = [add(f[0], (d[0] + 2 * s, d[1] - s)), add(f[1], (d[0] + 4 * s, d[1] - 1)), add(f[2], (d[0] + 6 * s - 2, d[1] - 3 * s - 2))]
    P["tail"] = shift(sway(IDLE["tail"], 6, t + .5), hipd)
    for k, m in (("near_wing", 1), ("far_wing", .8)):
        w = shift(IDLE[k], d)
        P[k] = turn(w, w[0], 4 * m * cos(2 * t - 1.6))
    return P


# upper arm, forearm, three fingers (degrees), finger length, body height
BEAT = [(112, 92, 118, 146, 172, 1.0, -3), (150, 142, 160, 190, 218, 1.05, -1), (203, 208, 222, 250, 277, 1.0, 3), (208, 190, 228, 254, 280, .9, 5),
        (184, 146, 224, 250, 272, .8, 4), (162, 118, 206, 234, 258, .8, 2), (140, 104, 176, 206, 232, .85, 0), (122, 96, 142, 170, 196, .95, -2)]
def spread(root, b, off=0, size=1.0):
    pol = lambda o, a, l: (o[0] + l * size * cos(radians(a + off)), o[1] + l * size * sin(radians(a + off)))
    e = pol(root, b[0], 24)
    w = pol(e, b[1], 32)
    return [root, e, w] + [pol(w, a, l * b[5]) for a, l in zip(b[2:5], (50, 58, 58))]


def fly(i):
    b, t, P = BEAT[i], 2 * pi * i / N, dict(IDLE)
    y = 30 + b[6]
    d = (2, y)
    late = BEAT[(i - 1) % N][6]                              # legs, tail and head follow one frame later
    P["hip"] = add(IDLE["hip"], (-3, y + 1))
    P["chest"] = add(IDLE["chest"], (4, y - 1))
    P["head"] = add(IDLE["head"], (7, 30 + late * .7 - 2))
    P["head_rot"] = -4 - late * .6
    P["jaw"] = 9 if i in (1, 2, 3) else 2
    hn, hf = add(IDLE["near_leg"][0], (-3, y + 1)), add(IDLE["far_leg"][0], (-3, y + 1))
    k = late * .9
    P["near_leg"] = [hn, add(hn, (9, -13 - k * .3)), add(hn, (-7, -26 - k))]
    P["far_leg"] = [hf, add(hf, (15, -9 - k * .3)), add(hf, (5, -25 - k))]
    P["near_foot"], P["far_foot"] = -38 + k * 2, -30 + k * 2
    n, f = IDLE["near_arm"], IDLE["far_arm"]
    P["near_arm"] = [add(n[0], (4, y - 1)), add(n[1], (7, y - 2 + k * .5)), add(n[2], (17, y + 2 + k * .7))]
    P["far_arm"] = [add(f[0], (4, y - 1)), add(f[1], (5, y - 3 + k * .4)), add(f[2], (3, y - 6 + k * .6))]
    tail = [(-15, 39), (-33, 31), (-51, 21), (-66, 20)]
    P["tail"] = shift(sway(tail, 6, -t + 2), (0, y))
    P["near_wing"] = spread(add(IDLE["near_wing"][0], (4, y - 1)), b)
    P["far_wing"] = spread(add(IDLE["far_wing"][0], (5, y - 1)), b, -9, .95)
    P["wing_front"] = i in (2, 3)
    return P


def one(job):
    a, i = job
    return a, i, dragon(dict(idle=idle, walk=walk, fly=fly)[a](i))


def main():
    jobs = [(a, i) for a in FPS for i in range(N)]
    with Pool(5) as p:
        fr = {(a, i): im for a, i, im in p.map(one, jobs)}
    bb = [im.getbbox() for im in fr.values()]
    W, H = next(iter(fr.values())).size
    if any(b[0] < 1 or b[1] < 1 or b[2] > W - 1 or b[3] > H - 1 for b in bb):
        sys.exit("a frame is cut off: make the canvas larger")
    x0, y0, x1, y1 = min(b[0] for b in bb) - 2, min(b[1] for b in bb) - 2, max(b[2] for b in bb) + 2, max(b[3] for b in bb) + 2
    w, h = x1 - x0, y1 - y0
    piv = (CX - x0, GY - y0)
    sheet = Image.new("RGBA", (w * N, h * len(FPS)))
    subs, anims, info = [], [], {}
    for r, a in enumerate(FPS):
        refs = []
        for i in range(N):
            sheet.paste(fr[a, i].crop((x0, y0, x1, y1)), (i * w, r * h))
            subs.append(f'[sub_resource type="AtlasTexture" id="{a}_{i}"]\natlas = ExtResource("1")\nregion = Rect2({i * w}, {r * h}, {w}, {h})\n')
            refs.append('{\n"duration": 1.0,\n"texture": SubResource("%s_%d")\n}' % (a, i))
        anims.append('{\n"frames": [%s],\n"loop": true,\n"name": &"%s",\n"speed": %.1f\n}' % (", ".join(refs), a, FPS[a]))
        info[a] = dict(row=r, frames=N, fps=FPS[a])
        for name, bg in (("dark", (30, 30, 40)), ("light", (150, 170, 190))):
            g = []
            for i in range(N):
                o = Image.new("RGB", (w, h), bg)
                c = fr[a, i].crop((x0, y0, x1, y1))
                o.paste(c, (0, 0), c)
                g.append(o.resize((w * 3, h * 3), 0).quantize(32, dither=0))
            g[0].save(OUT / f"preview/{a}_{name}.gif", save_all=True, append_images=g[1:], duration=round(1000 / FPS[a]), loop=0, disposal=1)
    sheet.save(OUT / "black_dragon.png", optimize=True)
    (OUT / "black_dragon.tres").write_text(f'[gd_resource type="SpriteFrames" load_steps={len(subs) + 2} format=3]\n\n[ext_resource type="Texture2D" path="black_dragon.png" id="1"]\n\n' + "\n".join(subs) + "\n[resource]\nanimations = [" + ", ".join(anims) + "]\n")
    (OUT / "black_dragon.tscn").write_text('[gd_scene load_steps=2 format=3]\n\n[ext_resource type="SpriteFrames" path="black_dragon.tres" id="1"]\n\n[node name="BlackDragon" type="AnimatedSprite2D"]\ntexture_filter = 1\nsprite_frames = ExtResource("1")\nanimation = &"idle"\nautoplay = "idle"\ncentered = false\n' + f'offset = Vector2({-piv[0]}, {-piv[1]})\n')
    json.dump(dict(frame=[w, h], pivot=piv, walk_speed_px_per_s=STRIDE / (N / 2) * FPS["walk"], animations=info), open(OUT / "black_dragon.json", "w"), indent=1)
    print("cell", w, h, "sheet", sheet.size, "pivot", piv, "colours", len(sheet.getcolors(999)) - 1)
    o = Image.new("RGB", sheet.size, (92, 104, 122))
    o.paste(sheet, (0, 0), sheet)
    o.save(sys.argv[1] if len(sys.argv) > 1 else "/dev/null", "PNG")


if __name__ == "__main__":
    main()
