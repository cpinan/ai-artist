#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""Compare a drawing with a reference picture by its pixels.

  uv run art_compare.py reference.png mine.png [--box x0,y0,x1,y1] [--side out.png]

One figure per picture, transparent or on one flat colour. --box cuts one figure out of a reference sheet.
Prints outline overlap, line darkness by depth, and for each main colour of the reference: its share,
its colour in both pictures, light range and grain. Numbers find errors; also look at the --side picture."""
import argparse

import numpy as np
from PIL import Image
from scipy import ndimage as N
from scipy.cluster.vq import kmeans2

H = 300


def load(f, box=None):
    im = Image.open(f).convert("RGBA")
    im = im.crop(box) if box else im
    a = np.asarray(im).astype(float)
    if a[..., 3].min() > 250:
        bg = np.median(np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]), axis=0)[:3]
        m = np.abs(a[..., :3] - bg).max(2) > 60
    else:
        m = a[..., 3] > 128
    y, x = np.where(m)
    s = np.s_[y.min():y.max() + 1, x.min():x.max() + 1]
    a, m = a[s][..., :3] * m[s][..., None], m[s]
    size = (round(a.shape[1] * H / a.shape[0]), H)
    return np.asarray(Image.fromarray(a.astype("uint8")).resize(size, Image.LANCZOS)).astype(float), np.asarray(Image.fromarray((m * 255).astype("uint8")).resize(size)) > 128


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("reference"), p.add_argument("mine"), p.add_argument("--box"), p.add_argument("--side")
    p.add_argument("--colours", type=int, default=6)
    o = p.parse_args()
    pics = [load(o.reference, tuple(map(int, o.box.split(","))) if o.box else None), load(o.mine)]
    W = max(a.shape[1] for a, _ in pics)
    pics = [tuple(np.pad(q, ((0, 0), ((W - q.shape[1]) // 2, W - q.shape[1] - (W - q.shape[1]) // 2)) + ((0, 0),) * (q.ndim - 2)) for q in pic) for pic in pics]
    (ra, rm), (ma, mm) = pics
    print(f"outline overlap {(rm & mm).sum() / (rm | mm).sum():.3f}   (0.90 or more: same pose and proportions)")
    lum = [a @ [.3, .59, .11] for a, _ in pics]
    for name, L, m in (("reference", lum[0], rm), ("mine", lum[1], mm)):
        d = N.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1]
        print(f"{name:10} dark share {(m & (L < 45)).sum() / m.sum():.2f}   light by depth from the edge", [int(L[(d > k) & (d <= k + 1)].mean()) for k in range(10)])
    fill = [N.binary_erosion(m & (L > 45), iterations=1) for L, m in ((lum[0], rm), (lum[1], mm))]
    c, _ = kmeans2(ra[fill[0]], o.colours, seed=1, minit="++")
    lab = [np.argmin(((a[f][:, None] - c) ** 2).sum(2), 1) for (a, _), f in zip(pics, fill)]
    for k in np.argsort(-np.bincount(lab[0], minlength=len(c))):
        r = []
        for (a, _), f, l, L in zip(pics, fill, lab, lum):
            g = np.zeros(f.shape, bool)
            g[f] = l == k
            core = N.binary_erosion(g, iterations=2)
            fine = L - N.gaussian_filter(L, 2)
            r.append(f"{g.sum() / f.sum():4.0%} rgb {np.median(a[g], 0).astype(int) if g.any() else '-'} light {np.percentile(L[g], [5, 95]).astype(int) if g.any() else '-'} grain {fine[core].std() if core.sum() > 20 else 0:.1f}")
        print("reference", r[0], "\n     mine", r[1])
    if o.side:
        Image.fromarray(np.concatenate([np.where(m[..., None], a, 105) for a, m in pics], 1).clip(0, 255).astype("uint8")).resize((W * 4, H * 2), Image.LANCZOS).save(o.side)


if __name__ == "__main__":
    main()
