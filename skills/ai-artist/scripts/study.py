#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""Measure the drawing style of reference pictures, so ink.py can use the same numbers.

  uv run study.py folder-or-pictures... -o style/         writes style.md, style.json and figures/

Splits every sheet into single figures (transparent or on one flat colour) and measures, per picture:
figure size, ink colour, line width, main colours with their shadow and light tones and grain. Judge the light direction by eye.
A full picture (scene, menu, HUD) gets ink line, brightness, accent share, edge density and palette instead."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as N
from scipy.cluster.vq import kmeans2

LUM = np.array([.3, .59, .11])


def split(f):
    im = Image.open(f).convert("RGBA")
    a = np.asarray(im).astype(float)
    if a[..., 3].min() > 250:
        e = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])[:, :3]
        bg = np.median(e, axis=0)
        if (np.abs(e - bg).max(1) < 40).mean() < .9:
            return a, []                                    # a full scene, not a figure on a flat colour
        m = np.abs(a[..., :3] - bg).max(2) > 70
    else:
        m = a[..., 3] > 128
    lab, n = N.label(N.binary_dilation(m, iterations=2))
    out = []
    for i, s in enumerate(N.find_objects(lab), 1):
        k = (lab[s] == i) & m[s]
        if k.sum() > max(400, m.sum() * .01):
            out.append((s, k))
    if any(k.sum() > .5 * m.size for _, k in out):
        return a, []                                        # one shape fills the picture: a scene
    return a, out


def measure(rgb, m, colours):
    L = rgb @ LUM
    d = N.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1]
    r = {"size": [int(m.shape[1]), int(m.shape[0])]}
    ring = (d > 1) & (d < 3)
    edge = np.median(rgb[ring if ring.any() else m], axis=0)      # very thin figures have no ring
    r["edge_colour"] = "#%02x%02x%02x" % tuple(int(v) for v in edge)
    dark = m & (L < 55)
    r["ink_share"] = round(float(dark.sum() / m.sum()), 2)
    t = N.distance_transform_edt(np.pad(dark, 1))[1:-1, 1:-1]
    ridge = (t == N.maximum_filter(t, 5)) & (t > .7)
    h = m.shape[0]
    for name, z in (("outer_line", ridge & (d < h * .03)), ("inner_line", ridge & (d > h * .045) & (t < h * .03))):
        r[name + "_percent_of_height"] = round(float(200 * np.median(t[z]) / h), 1) if z.sum() > 15 else None
    fill = N.binary_erosion(m & (L >= 55))
    px = rgb[fill]
    if len(px) < 200:
        return r
    c, lab = kmeans2(px, colours, seed=1, minit="++")
    full = np.full(m.shape, -1)
    full[fill] = lab
    tone, soft = [], L - N.gaussian_filter(L, 2)
    for k in np.argsort(-np.bincount(lab, minlength=colours)):
        g = full == k
        if g.sum() < len(px) * .03:
            continue
        v, l = rgb[g], L[g]
        q = np.percentile(l, [12, 88])
        core = N.binary_erosion(g, iterations=2)
        hx = lambda z: "#%02x%02x%02x" % tuple(int(x) for x in np.median(z, axis=0))
        tone.append({"share": round(float(g.sum() / len(px)), 2), "shadow": hx(v[l <= q[0]]), "base": hx(v), "light": hx(v[l >= q[1]]), "grain": round(float(soft[core].std()), 1) if core.sum() > 40 else None})
    r["tones"] = tone
    return r


def scene(rgb):
    """Numbers for a full picture: line, light, accents, depth."""
    h, w = rgb.shape[:2]
    L = rgb @ LUM
    sat = (rgb.max(2) - rgb.min(2)) / np.maximum(rgb.max(2), 1)
    dark = N.black_tophat(L, size=max(5, h // 60)) > 28     # thin dark lines on something lighter
    t = N.distance_transform_edt(dark)
    ridge = (t == N.maximum_filter(t, 5)) & (t > .7)
    accent = (sat > .65) & (rgb.max(2) > 190)
    c, lab = kmeans2(rgb[::3, ::3].reshape(-1, 3), 9, seed=1, minit="++")
    n = np.bincount(lab, minlength=9) / len(lab)
    return {"size": [w, h], "ink_line_percent_of_height": round(float(200 * np.median(t[ridge]) / h), 2) if ridge.sum() > 50 else None,
            "brightness_10_50_90": [int(v) for v in np.percentile(L, [10, 50, 90])], "saturation_median": round(float(np.median(sat)), 2),
            "accent_share": round(float(accent.mean()), 3), "white_share": round(float((rgb.min(2) > 215).mean()), 3),
            "edge_density": round(float((np.hypot(N.sobel(L, 0), N.sobel(L, 1)) > 120).mean()), 3),
            "palette": [["#%02x%02x%02x" % tuple(int(v) for v in c[k]), round(float(n[k]), 2)] for k in np.argsort(-n)]}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("pictures", nargs="+"), p.add_argument("-o", "--out", required=True), p.add_argument("--colours", type=int, default=7)
    o = p.parse_args()
    files = [f for q in map(Path, o.pictures) for f in (sorted(q.rglob("*")) if q.is_dir() else [q]) if f.suffix.lower() in {".png", ".webp", ".jpg", ".jpeg"}]
    out = Path(o.out)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    res, md = {}, ["# Measured style", "", "Line widths are a percentage of the figure's height. Tones are shadow, base, light.", ""]
    for f in files:
        a, figs = split(f)
        if not figs:
            x = res[f"{f.parent.name}/{f.name}"] = scene(a[..., :3])
            print(f"{f.name}: full picture, " + ", ".join(f"{k} {v}" for k, v in x.items() if k not in ("palette", "size")))
            md += [f"## {f.parent.name}/{f.name}", "", "Full picture.", ""] + [f"- {k}: {v}" for k, v in x.items() if k != "palette"]
            md += ["- palette: " + ", ".join(f"{h} {n:.0%}" for h, n in x["palette"]), ""]
            continue
        rows = []
        for i, (s, m) in enumerate(figs):
            rgb = a[s][..., :3]
            Image.fromarray(np.dstack([rgb, m * 255.]).astype("uint8")).save(out / "figures" / f"{f.parent.name}_{f.stem}_{i:02d}.png")
            if m.sum() > .35 * max(k.sum() for _, k in figs):
                rows.append(measure(rgb, m, o.colours))
        big = max(rows, key=lambda r: r["size"][0] * r["size"][1])
        med = lambda k: (lambda v: round(float(np.median(v)), 1) if v else None)([r[k] for r in rows if r.get(k) is not None])
        res[f"{f.parent.name}/{f.name}"] = {"figures": len(figs), "outer_line": med("outer_line_percent_of_height"), "inner_line": med("inner_line_percent_of_height"), "ink_share": med("ink_share"), "largest": big}
        x = res[f"{f.parent.name}/{f.name}"]
        print(f"{f.name}: {len(figs)} figures, outer line {x['outer_line']}%, inner {x['inner_line']}%, ink {x['ink_share']}")
        md += [f"## {f.parent.name}/{f.name}", "", f"{len(figs)} figures. Outer line {x['outer_line']}%, inner line {x['inner_line']}%, ink share {x['ink_share']}, edge {big['edge_colour']}.", "", "| Share | Shadow | Base | Light | Grain |", "|---|---|---|---|---|"]
        md += [f"| {t['share']:.0%} | {t['shadow']} | {t['base']} | {t['light']} | {t['grain']} |" for t in big.get("tones", [])] + [""]
    (out / "style.md").write_text("\n".join(md))
    (out / "style.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
