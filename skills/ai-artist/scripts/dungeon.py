#!/usr/bin/env python3
"""TinyKeep-style dungeon generator. Standard library only, same seed = same map.

  dungeon.py --seed 7 --out art/generated/dungeon_7      writes .json, .txt and .png
  dungeon.py --sweep 200                                 checks 200 seeds, exit 1 on any failure

Steps: spawn overlapping rooms, push apart, pick main rooms, Delaunay, spanning tree plus
loops, carve corridors (small rooms they cross become part of the map), validate by flood fill.
Grid values: 0 wall, 1 main room, 2 side room, 3 corridor.
"""
import argparse, json, math, random, struct, sys, zlib
from pathlib import Path


def separate(rooms, gap):
    """Push overlapping rooms apart on whole tiles until none are closer than `gap`."""
    for _ in range(5000):
        moved = False
        for i, a in enumerate(rooms):
            for b in rooms[i + 1:]:
                ox = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]) + gap
                oy = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]) + gap
                if ox <= 0 or oy <= 0:
                    continue
                moved = True
                k, o = (0, ox) if ox <= oy else (1, oy)      # shortest way out
                low, high = (a, b) if 2 * a[k] + a[k + 2] <= 2 * b[k] + b[k + 2] else (b, a)
                low[k] -= o // 2
                high[k] += o - o // 2
        if not moved:
            return
    raise RuntimeError("rooms did not separate")


def delaunay(pts):
    """Bowyer-Watson. Returns a sorted list of index pairs."""
    n = len(pts)
    if n < 2:
        return []
    m = max(max(abs(x), abs(y)) for x, y in pts) * 50 + 50
    p = [*pts, (-m, -m), (m, -m), (0, m)]
    tris = [(n, n + 1, n + 2)]

    def inside(t, q):
        (ax, ay), (bx, by), (cx, cy) = (p[i] for i in t)
        d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
        if abs(d) < 1e-12:
            return True
        a, b, c = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy
        ux = (a * (by - cy) + b * (cy - ay) + c * (ay - by)) / d
        uy = (a * (cx - bx) + b * (ax - cx) + c * (bx - ax)) / d
        return math.hypot(q[0] - ux, q[1] - uy) < math.hypot(ax - ux, ay - uy) - 1e-9

    for i in range(n):
        bad = [t for t in tris if inside(t, p[i])]
        count = {}
        for t in bad:
            for e in ((t[0], t[1]), (t[1], t[2]), (t[0], t[2])):
                e = tuple(sorted(e))
                count[e] = count.get(e, 0) + 1
        tris = [t for t in tris if t not in bad]
        tris += [tuple(sorted((*e, i))) for e, c in count.items() if c == 1]
    edges = {tuple(sorted(e)) for t in tris for e in ((t[0], t[1]), (t[1], t[2]), (t[0], t[2]))}
    return sorted(e for e in edges if e[1] < n)


def spanning_tree(n, edges, dist):
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x

    tree = []
    for e in sorted(edges, key=lambda e: (dist(e), e)):
        a, b = find(e[0]), find(e[1])
        if a != b:
            parent[a] = b
            tree.append(e)
    return tree


def generate(seed, count=60, main_ratio=0.3, loops=0.15, radius=14, rmin=4, rmax=13, corridor=2, gap=1):
    if count < 4 or rmin < 2 or rmax < rmin or corridor < 1:
        raise ValueError("need count >= 4, rmin >= 2, rmax >= rmin, corridor >= 1")
    rng = random.Random(seed)
    rooms = []
    for _ in range(count):
        # the mean of two rolls favours middle sizes, so few rooms are very big
        w, h = ((rng.randint(rmin, rmax) + rng.randint(rmin, rmax)) // 2 for _ in range(2))
        ang, r = rng.random() * math.tau, radius * math.sqrt(rng.random())
        rooms.append([round(r * math.cos(ang) - w / 2), round(r * math.sin(ang) - h / 2), w, h])
    separate(rooms, gap)
    dx, dy = 2 - min(r[0] for r in rooms), 2 - min(r[1] for r in rooms)
    for r in rooms:
        r[0] += dx
        r[1] += dy
    W, H = max(r[0] + r[2] for r in rooms) + 2, max(r[1] + r[3] for r in rooms) + 2

    order = sorted(range(count), key=lambda i: (-rooms[i][2] * rooms[i][3], i))
    main = sorted(order[:max(3, round(count * main_ratio))])
    centre = [(rooms[i][0] + rooms[i][2] // 2, rooms[i][1] + rooms[i][3] // 2) for i in main]

    def dist(e):
        return math.dist(centre[e[0]], centre[e[1]])

    edges = delaunay(centre)
    tree = spanning_tree(len(main), edges, dist)
    rest = [e for e in edges if e not in tree]
    extra = sorted(rng.sample(rest, min(len(rest), max(1, round(len(rest) * loops))))) if rest and loops > 0 else []

    grid = [[0] * W for _ in range(H)]
    hall = set()
    for a, b in tree + extra:
        (x0, y0), (x1, y1) = centre[a], centre[b]
        kx, ky = (x1, y0) if rng.random() < 0.5 else (x0, y1)
        for ax, ay, bx, by in ((x0, y0, kx, ky), (kx, ky, x1, y1)):
            for y in range(min(ay, by), max(ay, by) + corridor):
                for x in range(min(ax, bx), max(ax, bx) + corridor):
                    if 0 < x < W - 1 and 0 < y < H - 1:
                        hall.add((x, y))
    for x, y in hall:
        grid[y][x] = 3
    out = []
    for i, (x, y, w, h) in enumerate(rooms):
        cells = [(cx, cy) for cy in range(y, y + h) for cx in range(x, x + w)]
        kind = "main" if i in main else "side" if any(c in hall for c in cells) else None
        if kind:
            for cx, cy in cells:
                grid[cy][cx] = 1 if kind == "main" else 2
            out.append({"x": x, "y": y, "w": w, "h": h, "kind": kind})
    # start and exit: the two main rooms farthest apart
    s, e = max(((a, b) for a in range(len(main)) for b in range(a + 1, len(main))), key=lambda p: (dist(p), p))
    return {"seed": seed, "width": W, "height": H, "start": list(centre[s]), "exit": list(centre[e]),
            "rooms": out, "links": [[list(centre[a]), list(centre[b])] for a, b in tree + extra],
            "loops": len(extra), "grid": grid}


def problems(d):
    g, W, H = d["grid"], d["width"], d["height"]
    out = []
    if any(g[0]) or any(g[-1]) or any(r[0] or r[-1] for r in g):
        out.append("border is open")
    seen, todo = {tuple(d["start"])}, [tuple(d["start"])]
    while todo:
        x, y = todo.pop()
        for c in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if c not in seen and 0 <= c[0] < W and 0 <= c[1] < H and g[c[1]][c[0]]:
                seen.add(c)
                todo.append(c)
    floor = sum(v > 0 for r in g for v in r)
    if len(seen) != floor:
        out.append(f"{floor - len(seen)} floor tiles cannot be reached")
    if tuple(d["exit"]) not in seen:
        out.append("exit cannot be reached")
    if d["start"] == d["exit"]:
        out.append("start equals exit")
    return out


def png(d, path, scale=6):
    col = {0: (24, 22, 34), 1: (214, 120, 82), 2: (92, 128, 168), 3: (150, 146, 160)}
    marks = {tuple(d["start"]): (90, 220, 120), tuple(d["exit"]): (250, 220, 80)}
    raw = b""
    for y, row in enumerate(d["grid"]):
        line = b"".join(bytes(marks.get((x, y), col[v])) * scale for x, v in enumerate(row))
        raw += (b"\0" + line) * scale

    def chunk(t, b):
        return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))
    head = struct.pack(">IIBBBBB", d["width"] * scale, d["height"] * scale, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--rooms", type=int, default=60)
    p.add_argument("--main-ratio", type=float, default=0.3)
    p.add_argument("--loops", type=float, default=0.15, help="share of unused links added back")
    p.add_argument("--room-min", type=int, default=4)
    p.add_argument("--room-max", type=int, default=13)
    p.add_argument("--corridor", type=int, default=2, help="corridor width in tiles")
    p.add_argument("--out", type=Path, help="path without extension")
    p.add_argument("--sweep", type=int, metavar="N")
    a = p.parse_args()
    kw = dict(count=a.rooms, main_ratio=a.main_ratio, loops=a.loops, rmin=a.room_min, rmax=a.room_max, corridor=a.corridor)
    if a.sweep:
        bad = 0
        for s in range(a.sweep):
            d = generate(s, **kw)
            why = problems(d) + ([] if s % 20 or d == generate(s, **kw) else ["not deterministic"])
            if why:
                bad += 1
                print(f"seed {s}: {'; '.join(why)}")
        print(f"{a.sweep - bad}/{a.sweep} seeds pass")
        sys.exit(bool(bad))
    d = generate(a.seed, **kw)
    why = problems(d)
    text = "\n".join("".join("#.,:"[v] for v in r) for r in d["grid"])
    if a.out:
        files = [a.out.with_name(a.out.name + e) for e in (".json", ".txt", ".png")]
        if any(f.exists() for f in files):
            sys.exit(f"{a.out}.* exists; choose a new name")
        a.out.parent.mkdir(parents=True, exist_ok=True)
        files[0].write_text(json.dumps(d))
        files[1].write_text(text + "\n")
        png(d, files[2])
    else:
        print(text)
    kinds = [r["kind"] for r in d["rooms"]]
    print(f"seed {a.seed}: {d['width']}x{d['height']}, {kinds.count('main')} main, {kinds.count('side')} side, "
          f"{d['loops']} loops: {'; '.join(why) or 'PASS'}")
    sys.exit(bool(why))


if __name__ == "__main__":
    main()
