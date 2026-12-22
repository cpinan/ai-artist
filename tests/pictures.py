"""Small pictures for selftest.sh: good/ must pass check.py, and every file in broken/ must be refused."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

out = Path(sys.argv[1])
for d in ("good", "broken", "frames"):
    (out / d).mkdir(parents=True, exist_ok=True)


def hero(step=0, lift=0):
    """A small figure on a 48x48 canvas. step moves the legs, lift moves everything up."""
    im = Image.new("RGBA", (48, 48))
    d = ImageDraw.Draw(im)
    for x, c in ((18 + step, "#2b3a67"), (27 - step, "#3f5796")):
        d.rectangle((x, 30, x + 4, 43), c, "#101018")
    d.rectangle((15, 16, 34, 31), "#c8453b", "#101018")
    d.polygon([(20, 16), (24, 24), (30, 16)], "#f0c674", "#101018")
    d.ellipse((17, 4, 32, 18), "#e9b48a", "#101018")
    d.line((20, 40, 34, 28), "#8b9bb4")
    d.point([(22, 10), (28, 10), (24, 14), (25, 14), (26, 13)], "#101018")
    o = Image.new("RGBA", (48, 48))
    o.paste(im, (0, -lift))
    return o


def sheet(frames):
    o = Image.new("RGBA", (48 * len(frames), 48))
    for i, f in enumerate(frames):
        o.paste(f, (48 * i, 0))
    return o


steps = [0, 1, 2, 1, 0, -1, -2, -1]
walk = [hero(s) for s in steps]
sheet(walk).save(out / "good/hero_pixel_walk_8_frames.png")
hero().resize((192, 192), Image.NEAREST).save(out / "good/hero_pixel_4x.png")
for i, f in enumerate(walk):
    f.save(out / f"frames/walk_{i:02d}.png")

sheet([hero(s, i % 3 * 2) for i, s in enumerate(steps)]).save(out / "broken/feet_walk_8_frames.png")
sheet([hero(i - 3) for i in range(8)]).save(out / "broken/loop_idle_8_frames.png")
hero().resize((96, 96), Image.BILINEAR).save(out / "broken/blur_pixel.png")
big = hero().resize((144, 144), Image.NEAREST)
mixed = Image.new("RGBA", (192, 144))
mixed.paste(big, (0, 0))
mixed.paste(hero(), (140, 60))
mixed.save(out / "broken/mixed_pixel.png")
hero().crop((0, 0, 48, 36)).save(out / "broken/cut_off.png")
Image.new("RGBA", (32, 32)).save(out / "broken/empty.png")
tile = Image.linear_gradient("L").rotate(90).resize((32, 32)).convert("RGB")      # dark on one side, light on the other
tile.save(out / "broken/seam_tile.png")
rock = Image.effect_noise((32, 32), 30).convert("RGB")
rock.save(out / "base.png")


# HD: detailed art passes, the same art stretched is refused; a green rest around the edge is reported
noise = Image.effect_noise((600, 600), 90).filter(ImageFilter.GaussianBlur(.6))
art = Image.merge("RGB", (noise, noise.point(lambda v: v * 3 // 4), noise.point(lambda v: v // 2)))
mask = Image.new("L", (600, 600))
ImageDraw.Draw(mask).ellipse((60, 40, 540, 560), 255)
for d in ("hd", "stretched", "key"):
    (out / d).mkdir(exist_ok=True)
orb = art.copy()
orb.putalpha(mask)
orb.save(out / "hd/orb.png")
orb.resize((240, 240), Image.LANCZOS).resize((600, 600), Image.LANCZOS).save(out / "stretched/orb.png")
ring = Image.new("RGBA", (600, 600))
ring.paste((60, 220, 40, 255), (0, 0), mask)
inner = orb.resize((592, 592))
ring.alpha_composite(inner, (4, 4))
(out / "edge").mkdir(exist_ok=True)
ring.save(out / "edge/orb.png")

# cut-outs with a known answer: thin hair on green, a glow on black
hair = Image.new("L", (1200, 1200))
for i in range(40):
    ImageDraw.Draw(hair).line((150 + 22 * i, 1050, 150 + 22 * i + (i * 37 % 160) - 80, 150), 255, 3)
hair = hair.resize((600, 600), Image.LANCZOS)
light = Image.radial_gradient("L").resize((600, 600)).point(lambda v: max(0, 200 - v))
for name, al, colour, bg in (("hair", hair, (90, 50, 30), (0, 255, 0)), ("glow", light, (255, 210, 90), (0, 0, 0))):
    pic = Image.new("RGB", (600, 600), bg)
    pic.paste(colour, (0, 0), al)
    pic.save(out / f"key/{name}.png")
    al.save(out / f"{name}_answer.png")
