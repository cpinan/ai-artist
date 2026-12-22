#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow"]
# ///
"""Look at your sprites. Upscales with NEAREST so pixels stay crisp.

A 32x32 PNG in an OS image viewer is an unjudgeable dot, and most viewers
smooth it. This upscales without interpolation and can tile many sprites into
one contact sheet.

    python preview.py hero.png --scale 8 --open
    python preview.py frames/ --scale 6 --open              # contact sheet
    python preview.py sheet.png --grid 32x32 --open         # show cell borders
    python preview.py tile.png --tile 4 --open              # check it repeats
"""
import argparse
import os
import subprocess
import sys

from PIL import Image, ImageDraw


def _allow_pipe_to_head():
    """Exit quietly when stdout is closed early (e.g. `| head`). No SIGPIPE on Windows."""
    try:
        import signal
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    except (ImportError, AttributeError, ValueError):
        pass


_allow_pipe_to_head()


CHECKER = ((90, 90, 100), (110, 110, 122))


def checkerboard(w, h, cell=8):
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            d.rectangle([x, y, x + cell - 1, y + cell - 1],
                        fill=CHECKER[((x // cell) + (y // cell)) % 2] + (255,))
    return img


def load_all(path):
    if os.path.isdir(path):
        files = sorted(f for f in os.listdir(path)
                       if f.lower().endswith((".png", ".webp")))
        if not files:
            sys.exit(f"no PNGs in {path}")
        return [(f, Image.open(os.path.join(path, f)).convert("RGBA"))
                for f in files]
    return [(os.path.basename(path), Image.open(path).convert("RGBA"))]


def up(img, scale):
    return img.resize((img.width * scale, img.height * scale), Image.NEAREST)


def compose(items, scale, bg, cols, grid, pad=8, label=True):
    ups = [(n, up(i, scale)) for n, i in items]
    cw = max(i.width for _, i in ups)
    ch = max(i.height for _, i in ups)
    lab = 14 if label and len(ups) > 1 else 0
    cols = cols or min(len(ups), max(1, int(len(ups) ** 0.5 + 0.999)))
    rows = (len(ups) + cols - 1) // cols
    W = cols * (cw + pad) + pad
    H = rows * (ch + pad + lab) + pad

    if bg == "checker":
        canvas = checkerboard(W, H)
    elif bg == "magenta":
        canvas = Image.new("RGBA", (W, H), (255, 0, 255, 255))
    elif bg == "white":
        canvas = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    else:
        canvas = Image.new("RGBA", (W, H), (28, 28, 36, 255))

    d = ImageDraw.Draw(canvas)
    for k, (name, im) in enumerate(ups):
        r, c = divmod(k, cols)
        x = pad + c * (cw + pad) + (cw - im.width) // 2
        y = pad + r * (ch + pad + lab)
        canvas.alpha_composite(im, (x, y))
        if grid:
            gw, gh = grid
            for gx in range(x, x + im.width + 1, gw * scale):
                d.line([(gx, y), (gx, y + im.height)], fill=(255, 0, 255, 160))
            for gy in range(y, y + im.height + 1, gh * scale):
                d.line([(x, gy), (x + im.width, gy)], fill=(255, 0, 255, 160))
        if lab:
            d.text((pad + c * (cw + pad), y + ch + 2), name[:28],
                   fill=(200, 200, 210, 255))
    return canvas


def tile_preview(img, n, scale):
    """Repeat the image n x n to reveal seams."""
    w, h = img.size
    sheet = Image.new("RGBA", (w * n, h * n), (0, 0, 0, 0))
    for y in range(n):
        for x in range(n):
            sheet.alpha_composite(img, (x * w, y * h))
    return up(sheet, scale)


def open_file(path):
    try:
        if sys.platform == "win32":
            os.startfile(path)  # noqa: S606
        elif sys.platform == "darwin":
            subprocess.run(["open", path], check=False)
        else:
            subprocess.run(["xdg-open", path], check=False)
        return True
    except Exception as e:
        print(f"  (could not auto-open: {e})")
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", help="PNG file or a directory of PNGs")
    ap.add_argument("--scale", type=int, default=6)
    ap.add_argument("--bg", choices=["dark", "checker", "magenta", "white"],
                    default="checker",
                    help="checker shows transparency; magenta shows leftover bg")
    ap.add_argument("--cols", type=int, default=0)
    ap.add_argument("--grid", help="draw cell borders, e.g. 32x32")
    ap.add_argument("--tile", type=int, default=0,
                    help="repeat NxN to check for seams")
    ap.add_argument("--no-label", action="store_true")
    ap.add_argument("-o", "--out", help="where to write (default: alongside input)")
    ap.add_argument("--open", dest="do_open", action="store_true",
                    help="open in the default image viewer")
    args = ap.parse_args()

    items = load_all(args.input)
    grid = tuple(int(v) for v in args.grid.lower().split("x")) if args.grid else None

    if args.tile:
        if len(items) != 1:
            sys.exit("--tile needs a single image")
        canvas = tile_preview(items[0][1], args.tile, args.scale)
    else:
        canvas = compose(items, args.scale, args.bg, args.cols, grid,
                         label=not args.no_label)

    if args.out:
        out = args.out
    else:
        base = (args.input.rstrip(os.sep + "/")
                if os.path.isdir(args.input)
                else os.path.splitext(args.input)[0])
        out = base + "_preview.png"
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    canvas.save(out)

    src = f"{len(items)} image{'s' if len(items) > 1 else ''}"
    print(f"{src} -> {out}  ({canvas.width}x{canvas.height}, {args.scale}x)")
    for n, i in items[:8]:
        vis = i.getbbox()
        empty = " EMPTY (fully transparent)" if vis is None else ""
        print(f"  {n:28} {i.width}x{i.height}{empty}")
    if len(items) > 8:
        print(f"  ... and {len(items) - 8} more")

    if args.do_open:
        open_file(out)


if __name__ == "__main__":
    main()
