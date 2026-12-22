#!/usr/bin/env python3
# /// script
# dependencies = ["numpy"]
# ///
"""Gate game audio: format, level, loop seam, event coverage. Exit 1 on any failure."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

RATE = 44100


def decode(path, channels, rate=None):
    resample = ("-ar", str(rate)) if rate else ()
    raw = subprocess.run(("ffmpeg", "-v", "error", "-i", str(path), *resample, "-f", "f32le",
                          "-c:a", "pcm_f32le", "-"), capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype="<f4").reshape(-1, channels)


def loudness(path):
    report = subprocess.run(("ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af",
                             "loudnorm=I=-16:TP=-1.2:LRA=11:print_format=json", "-f", "null", "-"),
                            capture_output=True, text=True, check=True).stderr
    return json.loads(re.findall(r"\{[^{}]+\}", report)[-1])


def probe(path):
    out = subprocess.check_output(("ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)))
    return json.loads(out)["streams"][0]


def check_sfx(path, max_seconds):
    stream = probe(path)
    fmt = (stream["codec_name"], int(stream["sample_rate"]), stream["channels"])
    if fmt != ("pcm_s16le", RATE, 1):
        return [f"format {fmt}, want pcm_s16le {RATE} mono"]
    errors = []
    seconds = float(stream["duration"])
    if seconds >= max_seconds:
        errors.append(f"{seconds:.2f}s, limit {max_seconds}s")
    # 4x oversampled peak approximates true peak.
    peak = float(np.max(np.abs(decode(path, 1, RATE * 4))))
    if peak > 10 ** (-1 / 20):
        errors.append(f"peak {20 * np.log10(peak):.2f} dBTP, limit -1")
    elif peak < 0.01:
        errors.append("silent")
    return errors


def check_loop(path, loops):
    stream = probe(path)
    fmt = (stream["codec_name"], int(stream["sample_rate"]), stream["channels"])
    if fmt != ("vorbis", RATE, 2):
        return [f"format {fmt}, want vorbis {RATE} stereo"]
    entry = loops.get(path.name)
    if entry is None:
        return ["missing from loops.json"]
    errors = []
    audio = decode(path, 2)
    if len(audio) != entry["loop_end_exclusive"]:
        errors.append(f"{len(audio)} samples, loops.json says {entry['loop_end_exclusive']}")
    seam = float(np.max(np.abs(audio[0] - audio[-1])))
    if seam >= 0.025:
        errors.append(f"loop seam step {seam:.3f}, limit 0.025")
    measured = loudness(path)
    if float(measured["input_tp"]) > -1:
        errors.append(f"true peak {measured['input_tp']} dBTP, limit -1")
    if entry["mode"] == "standalone" and abs(float(measured["input_i"]) + 16) > 0.5:
        errors.append(f"{measured['input_i']} LUFS, want -16 +/-0.5")
    return errors


def check_events(events_path, folder):
    errors = []
    for event in json.loads(events_path.read_text())["events"]:
        name, count = event["id"], event.get("variants", 1)
        suffixes = [f"_{c}" for c in "abcdefgh"[:count]] if count > 1 else [""]
        for suffix in suffixes:
            if not (folder / f"sfx_{name}{suffix}.wav").exists():
                errors.append(f"{name}: missing sfx_{name}{suffix}.wav")
        if event.get("critical") and not event.get("visual_cue"):
            errors.append(f"{name}: critical sound without visual_cue")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--events", type=Path)
    parser.add_argument("--max-sfx", type=float, default=1.0)
    args = parser.parse_args()

    sfx = sorted(args.folder.rglob("sfx_*.wav"))
    music = sorted([*args.folder.rglob("mus_*.ogg"), *args.folder.rglob("amb_*.ogg")])
    if not sfx and not music:
        print(f"NOT ASSESSED: no sfx_*.wav, mus_*.ogg or amb_*.ogg in {args.folder}")
        return 1

    failures = []
    for path in sfx:
        failures += [f"{path.name}: {e}" for e in check_sfx(path, args.max_sfx)]
    for path in music:
        index = path.parent / "loops.json"
        loops = json.loads(index.read_text()) if index.exists() else {}
        failures += [f"{path.name}: {e}" for e in check_loop(path, loops)]
    if args.events:
        failures += check_events(args.events, args.folder)

    for line in failures:
        print("FAIL", line)
    events = "checked" if args.events else "not checked (no --events)"
    print(f"{len(sfx)} sfx, {len(music)} loops, events {events}, {len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
