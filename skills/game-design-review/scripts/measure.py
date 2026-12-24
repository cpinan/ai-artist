#!/usr/bin/env python3
"""Objective checks for a game design review. Needs ffmpeg; no Python packages."""
import argparse, itertools, subprocess, sys
from pathlib import Path

W, H = 64, 36
CVD = {  # approximate colour-vision simulation matrices (rr:rg:rb:gr:gg:gb:br:bg:bb)
    "protan": (0.152, 1.053, -0.205, 0.115, 0.786, 0.099, -0.004, -0.048, 1.052),
    "deutan": (0.367, 0.861, -0.228, 0.280, 0.673, 0.047, -0.012, 0.043, 0.969),
    "tritan": (1.256, -0.077, -0.179, -0.078, 0.931, 0.148, 0.005, 0.691, 0.304),
}


def ff(*args):
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", *args], capture_output=True)
    if p.returncode:
        sys.exit("ffmpeg: " + p.stderr.decode(errors="replace").strip())
    return p.stdout


def probe(path):
    """Width and nominal frame rate of the first video stream."""
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,r_frame_rate", "-of", "csv=p=0", path], capture_output=True, text=True)
    if p.returncode or not p.stdout.strip():
        sys.exit("ffprobe: cannot read " + path)
    width, rate = p.stdout.strip().splitlines()[0].split(",")[:2]
    num, den = rate.split("/")
    return int(width), int(num) / max(1, int(den))


def lin(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lum(rgb):
    return 0.2126 * lin(rgb[0]) + 0.7152 * lin(rgb[1]) + 0.0722 * lin(rgb[2])


def contrast(a, b):
    def parse(s):
        s = s.lstrip("#")
        return [int(s[i:i + 2], 16) for i in (0, 2, 4)]
    hi, lo = sorted((lum(parse(a)), lum(parse(b))), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def stills(img, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    ff("-i", img, "-vf", "format=gray", str(out / "gray.png"))
    sigma = probe(img)[0] / 100  # same visual blur at any resolution
    ff("-i", img, "-vf", f"gblur=sigma={sigma},format=gray", str(out / "squint.png"))
    ff("-i", img, "-vf", "split[a][b];[a]palettegen=max_colors=8:reserve_transparent=0[p];"
       "[p]crop=8:1:0:0,scale=256:32:flags=neighbor[s];[b]nullsink;[s]null", str(out / "palette.png"))
    for name, m in CVD.items():
        keys = "rr rg rb gr gg gb br bg bb".split()
        mix = ":".join(f"{k}={v}" for k, v in zip(keys, m))
        ff("-i", img, "-vf", f"format=rgb24,colorchannelmixer={mix}", str(out / f"{name}.png"))
    print("wrote", ", ".join(sorted(p.name for p in out.glob("*.png"))), "in", out)


def max_flashes(frames, fps, step, allowed, area=0.2):
    """frames: lists of (value, flag) per pixel. A flash is a pair of opposing changes >= step,
    where allowed(old, new) holds, over >= area of the screen. Returns the worst count in any 1 s."""
    ref = list(frames[0])
    direction = [0] * len(ref)
    events, last = [], 0
    for n, frame in enumerate(frames[1:], 1):
        up = down = 0
        for i, px in enumerate(frame):
            d = px[0] - ref[i][0]
            if abs(d) >= step and allowed(ref[i], px):
                s = 1 if d > 0 else -1
                if s != direction[i]:
                    if s > 0:
                        up += 1
                    else:
                        down += 1
                    direction[i] = s
                ref[i] = px
            elif d * direction[i] > 0:
                ref[i] = px
        for s, count in ((1, up), (-1, down)):
            if count >= area * len(frame) and s != last:
                events.append(n)
                last = s
    return max((sum(1 for e in events if t <= e < t + fps) // 2 for t in events), default=0)


def flash(video):
    # Native rate: resampling lower hides fast strobes. Capped for odd variable-rate files.
    fps = min(max(probe(video)[1], 1), 120)
    raw = ff("-i", video, "-vf", f"fps={fps},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-")
    table = [lin(c) for c in range(256)]
    size = W * H * 3
    luma, red = [], []
    for o in range(0, len(raw) - size + 1, size):
        lf, rf = [], []
        for i in range(o, o + size, 3):
            r, g, b = table[raw[i]], table[raw[i + 1]], table[raw[i + 2]]
            lf.append((0.2126 * r + 0.7152 * g + 0.0722 * b, None))
            rf.append((max(0, r - g - b) * 320, r > 0 and r / (r + g + b) >= 0.8))
        luma.append(lf)
        red.append(rf)
    if len(luma) < 2:
        sys.exit("need a video with at least 2 frames")
    results = {
        "luminance": max_flashes(luma, fps, 0.1, lambda a, b: min(a[0], b[0]) < 0.8),
        "red": max_flashes(red, fps, 20, lambda a, b: a[1] or b[1]),
    }
    for name, worst in results.items():
        print(f"{name}: {'FAIL' if worst > 3 else 'no failure found'}, worst {worst} flashes in 1 s "
              "over >=20% of screen")
    print(f"{len(luma)} frames at {fps:g} fps. Stripe patterns not checked; this is not a certification.")


def sheet(video, out, start, dur, fps):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    cols = 5
    count = max(1, round(dur * fps))
    rows = -(-count // cols)
    target = out / f"sheet_{start:g}s.png"
    target.unlink(missing_ok=True)
    ff("-ss", str(start), "-t", str(dur), "-i", video, "-vf",
       f"fps={fps},scale=320:-1,tile={cols}x{rows}:padding=10:margin=10:color=magenta",
       "-frames:v", "1", str(target))
    if not target.exists():
        sys.exit(f"no frames at {start:g}s: past the end of the video?")
    print(f"wrote {target}: left to right, {1000 / fps:.0f} ms per cell; rows start at",
          ", ".join(f"{start + r * cols / fps:.2f}s" for r in range(rows)))


def captures(images):
    """Flag captures that are duplicates of each other or nearly empty."""
    thumbs = {p: ff("-i", p, "-vf", f"scale={W}:{H},format=gray", "-frames:v", "1",
                    "-f", "rawvideo", "-") for p in images}
    for p, t in thumbs.items():
        flat = max(sum(1 for v in t if abs(v - c) <= 4) for c in set(t)) / len(t)
        print(f"{'CHECK mostly one tone' if flat > 0.7 else 'ok'} ({flat:.0%}): {p}")
    for a, b in itertools.combinations(images, 2):
        if sum(abs(x - y) for x, y in zip(thumbs[a], thumbs[b])) / (W * H) < 1:
            print(f"DUPLICATE: {a} = {b}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("stills"); s.add_argument("image"); s.add_argument("out")
    c = sub.add_parser("contrast"); c.add_argument("fg"); c.add_argument("bg")
    f = sub.add_parser("flash"); f.add_argument("video")
    m = sub.add_parser("frames"); m.add_argument("video"); m.add_argument("out")
    m.add_argument("--start", type=float, default=0); m.add_argument("--dur", type=float, default=1)
    m.add_argument("--fps", type=float, default=20)
    k = sub.add_parser("captures"); k.add_argument("images", nargs="+")
    a = ap.parse_args()
    if a.cmd == "stills":
        stills(a.image, a.out)
    elif a.cmd == "contrast":
        r = contrast(a.fg, a.bg)
        print(f"{r:.2f}:1  text {'PASS' if r >= 4.5 else 'FAIL'}, large {'PASS' if r >= 3 else 'FAIL'}")
    elif a.cmd == "flash":
        flash(a.video)
    elif a.cmd == "captures":
        captures(a.images)
    else:
        sheet(a.video, a.out, a.start, a.dur, a.fps)


if __name__ == "__main__":
    main()
