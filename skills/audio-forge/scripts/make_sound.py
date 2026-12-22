#!/usr/bin/env python3
# /// script
# dependencies = ["numpy"]
# ///
"""Make game sounds from code: no samples, no licence. Same seed, same file.

  uv run make_sound.py --list
  uv run make_sound.py coin jump explosion --out assets/audio
  uv run make_sound.py step_stone --variants 4 --out assets/audio
  uv run make_sound.py laser --style 8bit --pitch -3 --length 1.4 --name boss_laser --out assets/audio
  uv run make_sound.py rain --seconds 12 --out raw/        # ambience: a seamless loop, then run master_loop.py

Writes sfx_<name>.wav (44.1 kHz, mono, 16-bit) or amb_<name>.wav (stereo loop).
"""
import argparse, sys, wave, zlib
from pathlib import Path
import numpy as np

R = 44100
rng = np.random.default_rng(0)
P = L = 1.0                                           # pitch factor and length factor of the current sound


def T(d):
    return np.arange(round(d * L * R)) / R


def env(t, a, d, curve=5.0):
    """Quick attack, then an exponential fall that reaches zero at the end."""
    x = np.clip(t / t[-1], 0, 1)
    e = (np.exp(-curve * x) - np.exp(-curve)) / (1 - np.exp(-curve))
    return np.minimum(1, t / max(a, 1e-4)) * e * d


def glide(t, *hz):
    """Pitch that moves through the given frequencies, evenly in pitch."""
    return np.exp(np.interp(t / t[-1], np.linspace(0, 1, len(hz)), np.log(hz))) * P


def osc(f, shape="sin", duty=0.5):
    ph = np.cumsum(np.broadcast_to(f, f.shape)) / R
    if shape == "sin":
        return np.sin(2 * np.pi * ph)
    out, top = np.zeros(len(f)), 24                    # sums of sines below 16 kHz, so nothing aliases
    for k in range(1, top + 1):
        amp = {"saw": 1 / k, "sq": np.sin(np.pi * k * duty) / k, "tri": (k % 2) * (-1) ** (k // 2) / k ** 2}[shape]
        if amp:
            out += amp * np.sin(2 * np.pi * k * ph) * (f * k < 16000)
    return out


def band(n, lo, hi, x=None, slope=2.0):
    """Noise (or x) through a band whose edges may move: lo and hi are numbers or (start, end)."""
    x = rng.standard_normal(n) if x is None else x
    N, H = 1024, 256
    x = np.concatenate([np.zeros(N), x, np.zeros(2 * N)])
    w = np.hanning(N + 1)[:-1]
    idx = np.arange(0, len(x) - N, H)
    f = np.fft.rfftfreq(N, 1 / R) + 1
    p = np.clip((idx - N) / max(n, 1), 0, 1)[:, None]
    move = lambda v: (np.exp(np.log(v[0]) + (np.log(v[1]) - np.log(v[0])) * p) if isinstance(v, tuple) else v) * P
    gain = 1 / (1 + (move(lo) / f) ** (2 * slope)) / (1 + (f / move(hi)) ** (2 * slope))
    S = np.fft.irfft(np.fft.rfft(x[idx[:, None] + np.arange(N)] * w) * gain, N) * w
    out = np.zeros(len(x))
    for i, s in zip(idx, S):
        out[i:i + N] += s
    out = out[N:N + n]
    return out / (np.abs(out).max() + 1e-9)


def ring(d, base, ratios, decay, spread=0.0):
    """A struck object: each partial fades on its own, high ones faster."""
    t = T(d)
    out = np.zeros(len(t))
    for i, r in enumerate(ratios):
        f = base * r * P * (1 + rng.uniform(-spread, spread))
        if f < 18000:
            out += np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t * decay * (1 + 0.6 * i) / L) / (1 + 0.5 * i)
    return out * np.minimum(1, t / 0.001) * np.minimum(1, (t[-1] - t) / 0.01)


def mix(*parts):
    """parts: (start seconds, gain, signal)"""
    n = max(round(s * L * R) + len(x) for s, _, x in parts)
    out = np.zeros(n)
    for s, g, x in parts:
        i = round(s * L * R)
        out[i:i + len(x)] += g * x
    return out


def room(x, secs=0.3, wet=0.2, dark=4000):
    n = round(secs * R)
    ir = band(n, 150, dark / P) * np.exp(-6 * np.arange(n) / n)
    m = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)
    return np.concatenate([x, np.zeros(n)]) + wet * y / (np.abs(y).max() + 1e-9) * np.abs(x).max()


def drive(x, k):
    x = x / (np.abs(x).max() + 1e-9)
    return np.tanh(k * x) / np.tanh(k)


def notes(ns, step, d, shape="tri", bright=0.3):
    out = []
    for i, m in enumerate(ns):
        t = T(d)
        f = np.full(len(t), 440 * 2 ** ((m - 69) / 12) * P)
        out.append((i * step, 1, (osc(f, shape) + bright * osc(f * 2) + bright / 2 * osc(f * 3.01)) * env(t, 0.003, 1, 4)))
    return mix(*out)


def thump(d, hi, lo, curve=6):
    t = T(d)
    return osc(glide(t, hi, lo, lo * 0.9)) * env(t, 0.002, 1, curve)


def puff(d, lo, hi, a=0.002, curve=6):
    t = T(d)
    return band(len(t), lo, hi) * env(t, a, 1, curve)


def swell(d, lo, hi, peak=0.4):
    t = T(d)
    x = t / t[-1]
    return band(len(t), lo, hi) * np.where(x < peak, (x / peak) ** 2, np.maximum(0, 1 - (x - peak) / (1 - peak)) ** 1.5)


def step(lo, hi, body, grit):
    parts = [(0, 1, puff(0.07, lo, hi, 0.002, 7)), (0, 0.8, thump(0.08, body * 1.5, body))]
    parts += [(0.03 + rng.uniform(0, 0.09), rng.uniform(0.2, 0.5), puff(0.03, lo, hi)) for _ in range(grit)]
    return mix(*parts)


SFX = {
    "jump": lambda: mix((0, 1, osc(glide(T(0.22), 260, 620), "tri") * env(T(0.22), 0.004, 1, 3)), (0, 0.25, swell(0.18, 900, 4000, 0.3))),
    "land": lambda: mix((0, 1, thump(0.16, 150, 60)), (0, 0.5, puff(0.12, 200, 2200))),
    "coin": lambda: mix((0, 0.8, ring(0.12, 988, [1, 2, 3.01], 14)), (0.07, 1, ring(0.5, 1319, [1, 2, 3.01, 4.2], 8))),
    "pickup": lambda: notes([72, 79], 0.06, 0.16),
    "gem": lambda: room(notes([84, 88, 91, 96], 0.045, 0.3, "sin", 0.4), 0.3, 0.25, 9000),
    "powerup": lambda: room(notes([60, 64, 67, 72, 76, 79], 0.06, 0.2, "sq", 0.2), 0.2, 0.12),
    "levelup": lambda: room(mix((0, 1, notes([67, 71, 74], 0.09, 0.22, "saw", 0.2)), (0.27, 1.1, sum(notes([n], 1, 0.6, "saw", 0.2) for n in (67, 74, 79, 83)) / 3)), 0.35, 0.2, 7000),
    "heal": lambda: room(mix((0, 1, notes([76, 79, 83, 88], 0.08, 0.4, "sin", 0.25)), (0, 0.2, swell(0.6, 3000, 9000))), 0.4, 0.3, 8000),
    "hurt": lambda: drive(mix((0, 1, osc(glide(T(0.2), 520, 210), "sq") * env(T(0.2), 0.003, 1, 3)), (0, 0.6, puff(0.1, 300, 3000))), 1.5),
    "death": lambda: drive(mix((0, 1, osc(glide(T(0.8), 440, 300, 90), "saw") * env(T(0.8), 0.005, 1, 2.5)), (0.1, 0.4, puff(0.6, (200, 80), (3000, 400), 0.02, 3))), 1.4),
    "hit": lambda: drive(mix((0, 1, thump(0.15, 220, 70)), (0, 0.9, puff(0.09, 500, 5000)), (0.01, 0.4, puff(0.14, 150, 900))), 2),
    "punch": lambda: drive(mix((0, 0.35, swell(0.09, 400, 2500, 0.8)), (0.08, 1.2, thump(0.16, 180, 60)), (0.08, 0.7, puff(0.05, 800, 4000))), 1.8),
    "critical": lambda: drive(room(mix((0, 1, thump(0.3, 260, 45)), (0, 0.9, puff(0.12, 600, 7000)), (0.02, 0.35, ring(0.4, 1500, [1, 1.51, 2.32, 3.1], 9))), 0.3, 0.2), 2),
    "swing": lambda: swell(0.24, (500, 1100), (1800, 5200), 0.55),
    "sword_hit": lambda: mix((0, 0.8, puff(0.03, 2000, 12000)), (0, 1, ring(0.6, 1730, [1, 1.47, 2.09, 2.56, 3.39, 4.08], 9, 0.02)), (0, 0.4, thump(0.08, 300, 120))),
    "block": lambda: mix((0, 1, ring(0.35, 420, [1, 1.7, 2.6, 3.9, 5.2], 16, 0.02)), (0, 0.6, puff(0.06, 400, 5000)), (0, 0.6, thump(0.12, 160, 80))),
    "arrow": lambda: mix((0, 0.7, ring(0.12, 190, [1, 2.02, 3.1], 30)), (0.02, 1, swell(0.22, (1500, 700), (6000, 2500), 0.15))),
    "gun": lambda: room(drive(mix((0, 1.3, puff(0.05, 300, 9000, 0.0005, 5)), (0, 1, puff(0.25, (200, 80), (4000, 700), 0.001, 6)), (0, 1, thump(0.16, 190, 45))), 3), 0.45, 0.25, 3000),
    "laser": lambda: drive(osc(glide(T(0.25), 2400, 700, 240), "saw") * env(T(0.25), 0.002, 1, 3.5) + 0.3 * puff(0.25, 2000, 8000), 1.3),
    "explosion": lambda: drive(mix((0, 1.2, puff(0.08, 200, 9000, 0.0005, 4)), (0, 1.4, puff(1.1, (60, 25), (2400, 140), 0.004, 3)), (0, 1.2, thump(0.6, 130, 30, 4)),
                                   *[(rng.uniform(0.1, 0.7), rng.uniform(0.05, 0.2), puff(0.05, 500, 5000)) for _ in range(12)]), 2.4),
    "step_grass": lambda: mix((0, 1, swell(0.13, 350, 2600, 0.25)), (0.05, 0.4, swell(0.1, 900, 4500, 0.3)), (0, 0.9, thump(0.1, 120, 65))),
    "step_stone": lambda: step(700, 5000, 150, 1),
    "step_wood": lambda: mix((0, 1, ring(0.14, 175, [1, 2.3, 3.9, 5.5], 38, 0.05)), (0, 0.5, puff(0.04, 500, 3500))),
    "step_snow": lambda: mix(*[(i * 0.013, rng.uniform(0.4, 1), puff(0.035, 900, 4200, 0.004)) for i in range(9)], (0, 0.6, thump(0.09, 100, 60))),
    "step_metal": lambda: mix((0, 1, ring(0.3, 310, [1, 1.9, 3.3, 4.7, 6.8], 17, 0.04)), (0, 0.5, puff(0.04, 900, 6000))),
    "door_open": lambda: room(mix((0, 0.7, ring(0.08, 900, [1, 1.7, 2.9], 40)), *[(0.1 + i * 0.03 + rng.uniform(0, 0.01), 0.3 + 0.03 * i, ring(0.05, 240 + 14 * i, [1, 2.1, 3.3, 4.6], 45)) for i in range(14)]), 0.3, 0.2, 2500),
    "door_close": lambda: room(mix((0, 1, thump(0.22, 140, 55)), (0, 0.8, ring(0.25, 130, [1, 2.2, 3.7, 5.1], 22, 0.03)), (0.03, 0.4, ring(0.08, 1100, [1, 1.6, 2.7], 40))), 0.4, 0.25, 2200),
    "chest": lambda: room(mix((0, 0.8, ring(0.1, 1300, [1, 1.6, 2.4], 35)), (0.08, 0.9, ring(0.3, 160, [1, 2.2, 3.6], 20)), (0.22, 0.8, notes([72, 76, 79, 84], 0.07, 0.3, "sin", 0.4))), 0.35, 0.2, 6000),
    "break_wood": lambda: drive(mix((0, 1, ring(0.2, 210, [1, 2.2, 3.4, 5.3], 24, 0.05)), (0, 1, puff(0.08, 500, 6000)), *[(rng.uniform(0.03, 0.3), rng.uniform(0.2, 0.6), ring(0.07, rng.uniform(250, 700), [1, 2.3, 3.7], 45)) for _ in range(9)]), 1.4),
    "break_glass": lambda: mix((0, 1, puff(0.05, 3000, 14000)), *[(rng.uniform(0, 0.35), rng.uniform(0.15, 0.6), ring(0.25, rng.uniform(2200, 6500), [1, 1.5, 2.3], 22)) for _ in range(18)]),
    "splash": lambda: mix((0, 1, puff(0.4, (900, 400), (6000, 1800), 0.01, 4)), (0, 0.6, thump(0.12, 200, 90)), *[(rng.uniform(0.1, 0.5), rng.uniform(0.1, 0.3), osc(glide(T(0.05), 500 * (z := rng.uniform(0.8, 2)), 1100 * z)) * env(T(0.05), 0.004, 1, 4)) for _ in range(10)]),
    "magic": lambda: room(mix((0, 0.5, swell(0.6, (800, 3000), (3000, 10000), 0.6)), *[(i * 0.035, 0.5, ring(0.35, 880 * 2 ** (n / 12), [1, 2.01, 3.02], 9)) for i, n in enumerate((0, 3, 7, 10, 12, 15, 19, 22, 24))]), 0.5, 0.35, 9000),
    "fireball": lambda: drive(mix((0, 1, swell(0.7, (150, 90), (2600, 900), 0.2)), (0, 0.7, thump(0.4, 170, 50, 4)), (0.02, 0.4, puff(0.5, 1200, 6000, 0.03, 4))), 1.6),
    "ice": lambda: room(mix((0, 0.6, puff(0.25, 4000, 14000, 0.002, 4)), *[(i * 0.03 + rng.uniform(0, 0.02), 0.6, ring(0.3, rng.uniform(1800, 4200), [1, 1.51, 2.77], 12)) for i in range(9)]), 0.4, 0.3, 11000),
    "lightning": lambda: drive(mix(*[(rng.uniform(0, 0.25), rng.uniform(0.5, 1), puff(rng.uniform(0.02, 0.07), 800, 12000, 0.0005, 3)) for _ in range(14)], (0.05, 1, puff(0.8, (90, 40), (2500, 300), 0.01, 4))), 2),
    "teleport": lambda: room(mix((0, 1, osc(glide(T(0.4), 200, 1800, 3600)) * swell(0.4, 100, 15000, 0.7).__abs__().clip(0.25, 1) * env(T(0.4), 0.02, 1, 1.5)), (0, 0.4, swell(0.4, (400, 3000), (2000, 12000), 0.8))), 0.35, 0.3, 9000),
    "click": lambda: mix((0, 1, ring(0.05, 1500, [1, 2.4], 90)), (0, 0.5, puff(0.012, 1500, 9000))),
    "hover": lambda: ring(0.06, 1050, [1, 2], 70),
    "confirm": lambda: notes([76, 83], 0.07, 0.2, "sin", 0.35),
    "cancel": lambda: notes([74, 67], 0.07, 0.2, "sin", 0.35),
    "error": lambda: drive(notes([52, 52], 0.12, 0.11, "sq", 0.1), 1.2),
    "notify": lambda: room(notes([81, 88, 85], 0.09, 0.35, "sin", 0.3), 0.3, 0.2, 8000),
    "tick": lambda: ring(0.04, 2100, [1, 1.6], 110),
    "alarm": lambda: drive(osc(np.where((T(0.8) * 5 / L).astype(int) % 2 == 0, 880.0, 660.0) * P, "sq") * np.minimum(1, (T(0.8)[-1] - T(0.8)) / 0.02), 1.2),
    "victory": lambda: room(mix((0, 1, notes([67, 67, 67], 0.11, 0.14, "saw", 0.2)), (0.33, 1, sum(notes([n], 1, 0.9, "saw", 0.2) for n in (60, 67, 72, 76)) / 3)), 0.4, 0.25, 6000),
    "game_over": lambda: room(notes([67, 64, 60, 55], 0.22, 0.45, "tri", 0.25), 0.5, 0.3, 4000),
}
QUIET = {"hover", "tick", "swing"} | {k for k in SFX if k.startswith("step_")}
LOUD = {"alarm", "critical", "explosion"}


def flow(n, speeds, low, high):
    """Slow random movement that also loops."""
    t = np.arange(n) / n
    x = sum(np.sin(2 * np.pi * (k * t + rng.uniform())) / k ** 0.5 for k in speeds)
    x = (x - x.min()) / (x.max() - x.min())
    return low + (high - low) * x


def hiss(n, lo, hi, tilt=0.0):
    """Noise shaped in one FFT over the whole length: it repeats without a seam."""
    f = np.fft.rfftfreq(n, 1 / R) + 1
    g = 1 / (1 + (lo * P / f) ** 4) / (1 + (f / (hi * P)) ** 4) * (f / 1000) ** tilt
    x = np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) * g, n)
    return x / x.std() / 4


def sprinkle(n, count, make, lo, hi):
    out = np.zeros(n)
    for _ in range(count):
        x = make()
        np.add.at(out, (rng.integers(n) + np.arange(len(x))) % n, rng.uniform(lo, hi) * x)
    return out


def ambience(kind, secs):
    n = round(secs * R)
    s = int(secs)

    def side():
        return {
            "rain": lambda: hiss(n, 900, 9000, -0.3) * flow(n, (1, 2, 3), 0.8, 1) + sprinkle(n, s * 45, lambda: puff(0.012, 1500, 8000), 0.1, 0.7),
            "wind": lambda: hiss(n, 120, 500, -0.5) * flow(n, (1, 2, 3, 5), 0.25, 1) + 0.5 * hiss(n, 500, 1300) * flow(n, (1, 3, 4, 7), 0.02, 0.7) ** 2,
            "fire": lambda: 0.6 * hiss(n, 60, 500, -0.4) * flow(n, (3, 5, 8, 13), 0.5, 1) + sprinkle(n, s * 9, lambda: puff(rng.uniform(0.004, 0.02), 900, 7000, 0.0005), 0.2, 1),
            "sea": lambda: hiss(n, 150, 2500, -0.5) * flow(n, (max(1, s // 7),), 0.12, 1) ** 1.6 + 0.15 * hiss(n, 60, 300),
            "cave": lambda: 0.35 * hiss(n, 50, 220, -0.6) * flow(n, (1, 2), 0.6, 1) + sprinkle(n, max(2, s // 2), lambda: room(osc(glide(T(0.05), 1100 * (z := rng.uniform(0.8, 1.5)), 1700 * z)) * env(T(0.05), 0.002, 1, 5), 1.2, 0.5, 3500), 0.2, 0.6),
            "night": lambda: 0.08 * hiss(n, 200, 1500, -0.4) + sprinkle(n, s * 2, lambda: mix(*[(i * 0.045, 1, osc(np.full(len(T(0.03)), 4300.0 * rng.uniform(0.98, 1.02))) * np.hanning(len(T(0.03)))) for i in range(4)]), 0.05, 0.3),
            "machine": lambda: 0.4 * hiss(n, 60, 700, -0.5) + 0.3 * sum(np.sin(2 * np.pi * round(f * secs) / n * np.arange(n) + rng.uniform(0, 6)) / (i + 1) for i, f in enumerate((55, 110, 165, 220))) * flow(n, (s, 2 * s), 0.7, 1),
        }[kind]()
    a, b, m = side(), side(), side()                      # two sides that share a middle
    x = np.stack([0.6 * a + 0.6 * m, 0.6 * b + 0.6 * m], 1)
    jump = np.abs(x - np.roll(x, 1, 0)).max(1)            # it repeats everywhere, so start where neighbours are closest
    return np.roll(x, -int(jump.argmin()), 0) / np.abs(x).max() * 0.7


AMB = ("rain", "wind", "fire", "sea", "cave", "night", "machine")


def crush(x):
    """8-bit look: about 11 kHz and 5 bits."""
    x = x / np.abs(x).max()
    k = 4
    x = np.pad(x, (0, -len(x) % k)).reshape(-1, k).mean(1)
    return np.repeat(np.round(x * 15) / 15, k)


def save(path, x):
    with wave.open(str(path), "wb") as w:
        w.setparams((1 if x.ndim == 1 else 2, 2, R, 0, "NONE", ""))
        w.writeframes(np.round(np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    print(f"{path}  {len(x) / R:.2f}s")


def main():
    global rng, P, L
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("sounds", nargs="*")
    p.add_argument("--list", action="store_true")
    p.add_argument("--out", type=Path)
    p.add_argument("--name", help="file name, when making one sound")
    p.add_argument("--style", choices=["natural", "8bit"], default="natural")
    p.add_argument("--pitch", type=float, default=0, help="semitones up or down")
    p.add_argument("--length", type=float, default=1, help="1.5 is half longer")
    p.add_argument("--variants", type=int, default=1)
    p.add_argument("--seed", type=int, default=1, help="another number gives another take")
    p.add_argument("--peak", type=float, help="peak level in dB; default -11, -17 for repeating sounds, -9 for loud ones")
    p.add_argument("--seconds", type=float, default=12, help="length of an ambience loop")
    a = p.parse_args()
    if a.list or not a.sounds:
        return print("sounds:   " + " ".join(SFX) + "\nambience: " + " ".join(AMB))
    bad = [s for s in a.sounds if s not in SFX and s not in AMB]
    if bad or not a.out or a.name and len(a.sounds) > 1:
        sys.exit(f"unknown: {', '.join(bad)}. Use --list" if bad else "--out is missing" if not a.out else "--name works with one sound")
    if not 1 <= a.variants <= 26 or not 0.2 <= a.length <= 5 or not 2 <= a.seconds <= 120:
        sys.exit("--variants 1-26, --length 0.2-5, --seconds 2-120")
    a.out.mkdir(parents=True, exist_ok=True)
    for s in a.sounds:
        for v in range(1 if s in AMB else a.variants):
            rng = np.random.default_rng([a.seed, zlib.crc32(s.encode()), v])
            nudge = (v - (a.variants - 1) / 2) * 0.7 if a.variants > 1 else 0
            P, L = 2 ** ((a.pitch + nudge) / 12), a.length * (1 + 0.04 * nudge)
            dest = a.out / f"{'amb' if s in AMB else 'sfx'}_{a.name or s}{'_' + chr(97 + v) if a.variants > 1 and s in SFX else ''}.wav"
            if dest.exists():
                print(f"keep {dest}")
                continue
            if s in AMB:
                L = 1.0
                save(dest, ambience(s, a.seconds))
                continue
            x = SFX[s]()
            x = crush(x) if a.style == "8bit" else x
            x = x - x.mean()
            loud = np.flatnonzero(np.abs(x) > np.abs(x).max() * 0.002)
            x = x[loud[0]:loud[-1] + 1]
            k = min(200, len(x) // 4)
            x[-k:] *= np.linspace(1, 0, k)
            x[:20] *= np.linspace(0, 1, 20)
            save(dest, x / np.abs(x).max() * 10 ** ((a.peak if a.peak is not None else -17 if s in QUIET else -9 if s in LOUD else -11) / 20))


if __name__ == "__main__":
    main()
