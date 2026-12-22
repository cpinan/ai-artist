#!/usr/bin/env python3
# /// script
# dependencies = ["numpy"]
# ///
"""Compose a looping game track from code. Same seed, same track; another seed, another tune.

  uv run make_music.py --list
  uv run make_music.py adventure --seed 3 --out raw/          # writes raw/mus_adventure.wav
  uv run make_music.py battle --bpm 150 --key 2 --bars 16 --name boss --out raw/
  uv run master_loop.py raw/mus_adventure.wav --out assets/audio

--stems also writes drums, bass, chords and lead apart, for music that builds up during play.
"""
import argparse, sys, wave
from pathlib import Path
import numpy as np

R = 44100
MAJ, MIN, DOR, PHR = (0, 2, 4, 5, 7, 9, 11), (0, 2, 3, 5, 7, 8, 10), (0, 2, 3, 5, 7, 9, 10), (0, 1, 3, 5, 7, 8, 10)
# mood: bpm, scale, chord degrees per bar (A part, B part), lead, chords, bass pattern, drums, melody density
MOODS = {
    "adventure": (118, MAJ, (0, 4, 5, 3), (3, 0, 1, 4), "horn", "strings", "drive", "march", 0.6),
    "battle": (148, MIN, (0, 5, 6, 0), (3, 5, 6, 4), "saw", "stab", "gallop", "rock", 0.7),
    "calm": (78, MAJ, (0, 3, 0, 4), (5, 3, 1, 4), "bell", "pad", "long", None, 0.35),
    "dungeon": (84, PHR, (0, 1, 0, 6), (0, 5, 1, 0), "flute", "pad", "long", "sparse", 0.3),
    "shop": (104, DOR, (0, 3, 0, 4), (2, 3, 1, 4), "pluck", "offbeat", "walk", "soft", 0.6),
    "title": (92, MAJ, (0, 5, 3, 4), (5, 3, 0, 4), "bell", "strings", "long", "soft", 0.5),
    "retro": (140, MAJ, (0, 5, 3, 4), (3, 4, 0, 5), "square", "arp", "drive", "chip", 0.75),
    "puzzle": (96, MAJ, (0, 1, 4, 0), (5, 1, 3, 4), "pluck", "arp", "long", "soft", 0.5),
    "horror": (60, PHR, (0, 0, 1, 0), (0, 6, 1, 0), "glass", "drone", "long", None, 0.18),
}


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def tone(f, n, amps, vib=0.0, detune=()):
    t = np.arange(n) / R
    out = np.zeros(n)
    for d in detune or (0,):
        ph = 2 * np.pi * f * 2 ** (d / 1200) * t + (vib * np.sin(2 * np.pi * 5.2 * t) * np.minimum(1, t / 0.4) if vib else 0)
        for k, a in enumerate(amps, 1):
            if a and f * k < 15000:
                out += a * np.sin(k * ph + d)
    return out


def shape(n, a, r, hold=1.0, fall=0.0):
    """Attack, a held part that may fall, then release after the note's length."""
    m = n - round(r * R)
    t = np.arange(n) / R
    e = np.minimum(1, t / a) * np.exp(-fall * t) * hold
    e[m:] *= np.linspace(1, 0, n - m) ** 2
    return e


SAW, SQ = [1 / k for k in range(1, 15)], [1 / k if k % 2 else 0 for k in range(1, 16)]


def play(kind, m, secs, rng):
    f = hz(m)
    if kind == "drum":
        raise ValueError
    r = {"strings": 0.5, "pad": 0.9, "drone": 1.2, "bell": 1.4, "glass": 2.0, "horn": 0.18, "flute": 0.2}.get(kind, 0.08)
    n = round((secs + r) * R)
    if kind in ("pluck", "offbeat"):                          # string model: a filtered echo of a short noise burst
        n = round((secs + 0.5) * R)
        k = np.arange(1, max(2, int(9000 / f)) + 1)
        t = np.arange(n) / R
        x = sum(np.sin(np.pi * j * 0.23) / j * np.exp(-t * (2.2 + 0.35 * j)) * np.sin(2 * np.pi * f * j * t) for j in k[:18])
        return x * np.minimum(1, t / 0.002) * np.minimum(1, (n - np.arange(n)) / 2000) * 0.9
    if kind == "bell":
        t = np.arange(n) / R
        return sum(a * np.sin(2 * np.pi * f * q * t) * np.exp(-t * d) for q, a, d in ((1, 1, 2.2), (2, 0.5, 3.2), (3.01, 0.22, 5), (5.4, 0.1, 9))) * shape(n, 0.003, r) * 0.6
    if kind == "glass":
        return tone(f, n, [1, 0, 0.3, 0, 0.1], 0.03) * shape(n, 0.5, r) * 0.5
    if kind == "strings":
        return tone(f, n, [a * 0.9 ** i for i, a in enumerate(SAW[:10])], 0.04, (-7, 0, 6)) * shape(n, 0.12, r) * 0.22
    if kind in ("pad", "drone"):
        return tone(f, n, [1, 0.45, 0.2, 0.08], 0.02, (-5, 5)) * shape(n, 0.5, r) * 0.3
    if kind == "stab":
        return tone(f, n, SAW[:12], 0, (-9, 9)) * shape(n, 0.004, r, 1, 7) * 0.3
    if kind == "arp":
        return tone(f, n, SQ[:9]) * shape(n, 0.003, r, 1, 9) * 0.4
    if kind == "horn":
        return tone(f, n, [1, 0.8, 0.55, 0.35, 0.2, 0.1, 0.05], 0.05, (-3, 3)) * shape(n, 0.04, r) * 0.3
    if kind == "flute":
        return (tone(f, n, [1, 0.25, 0.08], 0.09) + 0.02 * rng.standard_normal(n)) * shape(n, 0.07, r) * 0.6
    if kind == "saw":
        return tone(f, n, SAW, 0.06, (-6, 6)) * shape(n, 0.006, r) * 0.3
    if kind == "square":
        return tone(f, n, SQ, 0.06) * shape(n, 0.003, r, 1, 1.5) * 0.45
    if kind == "bass":
        return np.tanh(1.6 * tone(f, n, [1, 0.5, 0.3, 0.12, 0.06])) * shape(n, 0.005, r, 1, 1.8) * 0.8
    raise ValueError(kind)


def drum(kind, rng):
    n = round({"kick": 0.28, "snare": 0.22, "hat": 0.05, "open": 0.22, "tom": 0.3, "shaker": 0.07}[kind] * R)
    t = np.arange(n) / R
    end = np.minimum(1, (n - np.arange(n)) / 300)
    noise = rng.standard_normal(n)
    high = np.diff(noise, prepend=0) * 0.6
    if kind == "kick":
        return np.sin(2 * np.pi * (46 * t + 9 * (1 - np.exp(-t * 32)))) * np.exp(-t * 13) * end * 1.2
    if kind == "tom":
        return np.sin(2 * np.pi * (95 * t + 4 * (1 - np.exp(-t * 20)))) * np.exp(-t * 11) * end
    if kind == "snare":
        return (0.5 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 28) + 0.35 * (noise * 0.4 + high) * np.exp(-t * 20)) * end
    return high * np.exp(-t * {"hat": 80, "open": 16, "shaker": 45}[kind]) * np.minimum(1, t / (0.02 if kind == "shaker" else 0.0005)) * end * 0.35


BEATS = {  # 16 steps per bar
    "march": {"kick": "x.......x.......", "snare": "....x..x....x.xx", "hat": "x.x.x.x.x.x.x.x."},
    "rock": {"kick": "x..x..x.x..x..x.", "snare": "....x.......x...", "hat": "x.x.x.x.x.x.x.x."},
    "sparse": {"tom": "x.........x.....", "shaker": "....x.......x..."},
    "soft": {"kick": "x.........x.....", "shaker": "..x...x...x...x.", "hat": "....x.......x..."},
    "chip": {"kick": "x...x...x...x...", "snare": "....x.......x...", "hat": "..x...x...x...x."},
}


def compose(a):
    bpm, scale, A, B, lead, chords, bass, beat, busy = MOODS[a.mood]
    bpm = a.bpm or bpm
    rng = np.random.default_rng(a.seed)
    key = 57 + (a.key if a.key is not None else int(rng.integers(-3, 5)))
    beat_n = round(60 / bpm * R)
    bar = 4 * beat_n
    total = a.bars * bar
    part = {k: np.zeros((total, 2)) for k in ("drums", "bass", "chords", "lead")}

    def deg(d, base):
        return base + 12 * (d // 7) + scale[d % 7]

    def put(where, at, x, gain, pan=0.0):                      # tails wrap to the start, so the loop has no gap
        i = (round(at) + np.arange(len(x))) % total
        for c, g in enumerate((np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4))):
            np.add.at(part[where][:, c], i, x * gain * g)

    def rhythm():
        """One bar of melody: starts on the beat, in steps of an eighth."""
        hits = [0] + [s for s in range(1, 8) if rng.random() < busy * (0.95 if s % 2 == 0 else 0.5)]
        return list(zip(hits, np.diff(hits + [8])))

    form = [A, A, B, A] if a.bars >= 16 else [A, B]
    prog = [form[(b // 4) % len(form)][b % 4] for b in range(a.bars)]
    motifs = {s: ([rhythm(), rhythm()], [rng.integers(-2, 3, 8), rng.integers(-2, 3, 8)]) for s in (A, B)}
    pos = 7
    for b, root in enumerate(prog):
        at = b * bar
        tri = [root + k for k in (0, 2, 4)]
        voiced = sorted(min((deg(d + 7 * o, key) for o in (-1, 0, 1)), key=lambda m: abs(m - key - 4)) for d in tri)   # nearest chord shape
        if chords in ("pad", "strings", "drone"):
            for i, m in enumerate(voiced):
                put("chords", at, play(chords, m - (12 if chords == "drone" else 0), 4 * 60 / bpm, rng), 0.55, (i - 1) * 0.5)
        elif chords == "arp":
            for s in range(16):
                put("chords", at + s * bar / 16, play("arp", [*voiced, voiced[0] + 12][s % 4] + 12, 0.1, rng), 0.3, 0.4 * (-1) ** s)
        else:
            for s in ((2, 6, 10, 14) if chords == "offbeat" else (0, 3, 6, 10, 12)):
                for i, m in enumerate(voiced):
                    put("chords", at + s * bar / 16, play(chords, m, 0.14, rng), 0.4, (i - 1) * 0.4)
        low = deg(root, key - 24)
        low += 12 if low < 34 else 0
        pats = {"long": [(0, 12, 0), (12, 4, 0)], "drive": [(s, 2, 12 * (s == 14)) for s in range(0, 16, 2)], "gallop": [(s, 1, 0) for s in (0, 2, 3, 4, 6, 7, 8, 10, 11, 12, 14, 15)],
                "walk": [(0, 3, 0), (4, 3, scale[2]), (8, 3, 7), (12, 3, 9 if scale[5] == 9 else 7)]}
        for s, d, up in pats[bass]:
            put("bass", at + s * bar / 16, play("bass", low + up, d * 60 / bpm / 4 * 0.9, rng), 0.5)
        sect = form[(b // 4) % len(form)]
        rh, mv = motifs[sect][0][b % 2], motifs[sect][1][(b // 2) % 2]
        if not (a.bars >= 16 and b // 4 == 0 and a.bars > 16):
            for i, (s, d) in enumerate(rh):
                strong = s % 4 == 0
                pos = int(np.clip(pos + mv[i], 3, 13))
                if strong:                                         # strong beats land on a chord note
                    pos = min((p for p in range(2, 15) if (p - root) % 7 in (0, 2, 4)), key=lambda p: (abs(p - pos), p))
                if b == a.bars - 1 and i == len(rh) - 1:
                    pos = 4 if sect[b % 4] == 4 else pos              # end on the fifth, which leads back to the start
                put("lead", at + s * bar / 8, play(lead, deg(pos, key + (0 if lead in ("horn", "flute", "saw") else 12)), d * 60 / bpm / 2 * 0.92, rng), 0.55 * (1 if strong else 0.8), 0.12)
        if beat:
            for k, pat in BEATS[beat].items():
                for s, c in enumerate(pat):
                    if c == "x" and not (k == "hat" and b % 8 == 7 and s > 11):
                        put("drums", at + s * bar / 16, drum(k, rng), (0.9 if s % 4 == 0 else 0.65) * rng.uniform(0.9, 1), {"hat": 0.3, "shaker": -0.3, "tom": -0.2}.get(k, 0))
            if b % 8 == 7 and beat != "sparse":                     # a fill before the form turns around
                for s in (12, 13, 14, 15):
                    put("drums", at + s * bar / 16, drum("tom" if s < 14 else "snare", rng), 0.7)
    n = round(1.6 * R)                                             # shared room, applied in a circle
    for k, wet in (("lead", 0.3), ("chords", 0.25), ("drums", 0.08)):
        ir = np.zeros((total, 2))
        m = min(n, total)
        w = rng.standard_normal((m, 2))
        w = np.cumsum(w - np.roll(w, 8, 0), 0) / 3                    # softer highs
        ir[:m] = w * np.exp(-5 * np.arange(m) / m)[:, None]
        y = np.fft.irfft(np.fft.rfft(part[k], axis=0) * np.fft.rfft(ir, axis=0), total, axis=0)
        part[k] += wet * y / (y.std() + 1e-9) * part[k].std()
    level = {"drums": 0.8, "bass": 0.75, "chords": 0.6, "lead": 0.8}
    for k, x in part.items():
        s = np.sqrt((x ** 2).mean())
        part[k] = x / s * 0.09 * level[k] if s > 1e-6 else x
    return part, bpm


def save(path, x):
    if path.exists():
        return print(f"keep {path}")
    with wave.open(str(path), "wb") as w:
        w.setparams((2, 2, R, 0, "NONE", ""))
        w.writeframes(np.round(np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    print(f"{path}  {len(x) / R:.1f}s")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mood", nargs="?")
    p.add_argument("--list", action="store_true")
    p.add_argument("--out", type=Path)
    p.add_argument("--name")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--bpm", type=int)
    p.add_argument("--key", type=int, help="semitones above A; default depends on the seed")
    p.add_argument("--bars", type=int, default=16)
    p.add_argument("--stems", action="store_true")
    a = p.parse_args()
    if a.list or not a.mood:
        return print("moods: " + " ".join(MOODS))
    if a.mood not in MOODS or not a.out or a.bars % 8 or not 8 <= a.bars <= 64 or a.bpm and not 40 <= a.bpm <= 220:
        sys.exit("mood from --list, --out folder, --bars 8 to 64 in steps of 8, --bpm 40-220")
    a.out.mkdir(parents=True, exist_ok=True)
    part, bpm = compose(a)
    full = sum(part.values())
    near = np.abs(full - np.roll(full, 1, 0)).max(1)[-600:]       # start up to 14 ms before the beat, where the wave is calm
    full = np.roll(full, 600 - int(near.argmin()), 0)
    part = {k: np.roll(x, 600 - int(near.argmin()), 0) for k, x in part.items()}
    k = 1.35 / np.abs(full).max()
    soft = np.tanh(full * k)                                       # gentle limiter: evens out peaks for the loudness step
    save(a.out / f"mus_{a.name or a.mood}.wav", soft / np.abs(soft).max() * 0.85)
    for n, x in part.items() if a.stems else []:
        save(a.out / f"mus_{a.name or a.mood}_{n}.wav", x * k * 0.6)
    print(f"{bpm} bpm, {a.bars} bars, seed {a.seed}")


if __name__ == "__main__":
    main()
