#!/usr/bin/env python3
# /// script
# dependencies = ["numpy"]
# ///
"""Synthesize sfx_*.wav from an audio event matrix. Same seed, same bytes."""
import argparse
import json
import wave
from pathlib import Path

import numpy as np

RATE = 44100
WAVES = {"tri", "sq", "fm", "noise"}


def midi(note):
    return 440 * 2 ** ((note - 69) / 12)


def voice(duration, lo, hi, shape, rng, attack=0.004):
    n = round(duration * RATE)
    t = np.arange(n) / RATE
    progress = t / duration
    freq = midi(lo + (hi - lo) * progress)
    phase = 2 * np.pi / RATE * np.cumsum(freq)
    if shape == "noise":
        # Interpolate seeded random control points: band-limited noise.
        points = np.cumsum(freq * 5 / RATE)
        size = int(points[-1]) + 2
        signal = np.interp(points, np.arange(size), rng.uniform(-1, 1, size))
    elif shape == "fm":
        signal = np.sin(phase + 0.73 * np.exp(-4 * progress) * np.sin(phase * 2.002))
    elif shape == "sq":
        signal = np.sin(phase) + np.sin(3 * phase) / 4 + np.sin(5 * phase) / 10
    else:
        signal = np.sin(phase) - np.sin(3 * phase) / 9 + np.sin(5 * phase) / 25
    release = np.minimum(1, (duration - t) / min(duration / 3, 0.09))
    env = np.minimum(1, t / attack) * release * np.exp(-3.2 * progress)
    env[-1] = 0
    return signal * env


def render(event, variation, rng):
    scale = 1 + variation * 0.055
    layers = event["recipe"]
    length = max((start + dur) * scale for start, dur, *_ in layers)
    mix = np.zeros(round(length * RATE) + 2)
    for start, dur, lo, hi, shape, amp in layers:
        if shape not in WAVES:
            raise SystemExit(f"{event['id']}: unknown wave {shape!r}")
        part = amp * voice(dur * scale, lo + variation * 0.65, hi + variation * 0.65, shape, rng)
        at = round(start * scale * RATE)
        mix[at:at + len(part)] += part
    return mix * 10 ** (event.get("peak_db", -11) / 20) / np.max(np.abs(mix))


def write_wav(path, samples):
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, RATE, 0, "NONE", ""))
        stream.writeframes(np.round(samples * 32767).astype("<i2").tobytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("events", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=104)
    parser.add_argument("--force", action="store_true", help="overwrite existing files")
    args = parser.parse_args()

    events = json.loads(args.events.read_text())["events"]
    args.out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(args.seed)
    for event in events:
        if "recipe" not in event:
            print(f"skip {event['id']}: no recipe (external audio)")
            continue
        count = event.get("variants", 1)
        for index in range(count):
            suffix = f"_{'abcdefgh'[index]}" if count > 1 else ""
            path = args.out / f"sfx_{event['id']}{suffix}.wav"
            # Always render, so skipping a file does not shift the noise of later ones.
            samples = render(event, index - (count - 1) / 2, rng)
            if path.exists() and not args.force:
                print(f"keep {path} (use --force to overwrite)")
                continue
            write_wav(path, samples)
            print(f"wrote {path}")


if __name__ == "__main__":
    main()
