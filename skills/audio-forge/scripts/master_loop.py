#!/usr/bin/env python3
# /// script
# dependencies = ["numpy"]
# ///
"""Loudness-match a seamless loop and encode it to tagged OGG Vorbis."""
import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from verify_audio import RATE, decode, loudness

TARGET_LUFS = -16.0
STEM_LUFS = -29.0
PEAK_CEILING = -1.6  # headroom for Vorbis overshoot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--stem", action="store_true", help="additive layer, mixed lower")
    args = parser.parse_args()
    for tool, get in (("ffmpeg", "ffmpeg"), ("oggenc", "vorbis-tools")):
        if not shutil.which(tool):
            raise SystemExit(f"{tool} is not installed: brew install {get}")

    args.out.mkdir(parents=True, exist_ok=True)
    dest = args.out / f"{args.source.stem}.ogg"
    if dest.resolve() == args.source.resolve():
        raise SystemExit("refusing to overwrite the source file")

    first = loudness(args.source)
    target = STEM_LUFS if args.stem else TARGET_LUFS
    wanted = target - float(first["input_i"])
    gain = min(wanted, PEAK_CEILING - float(first["input_tp"]))
    if gain < wanted - 0.5 and not args.stem:
        print(f"warning: peaks limit gain to {gain:.1f} dB, {wanted - gain:.1f} dB short of target; "
              "compress or limit the source")

    with tempfile.TemporaryDirectory() as tmp:
        scaled = Path(tmp) / "scaled.wav"
        subprocess.run(("ffmpeg", "-v", "error", "-i", str(args.source), "-af", f"volume={gain}dB",
                        "-ar", str(RATE), "-ac", "2", "-c:a", "pcm_s16le", str(scaled)), check=True)
        samples = len(decode(scaled, 2))
        subprocess.run(("oggenc", "-Q", "-q", "6", "-c", "LOOPSTART=0", "-c", f"LOOPEND={samples}",
                        "-o", str(dest), str(scaled)), check=True)

    measured = loudness(dest)
    index = args.out / "loops.json"
    data = json.loads(index.read_text()) if index.exists() else {}
    data[dest.name] = {
        "sample_rate": RATE, "loop_start": 0, "loop_end_exclusive": samples,
        "lufs_i": float(measured["input_i"]), "dbtp": float(measured["input_tp"]),
        "mode": "additive stem" if args.stem else "standalone",
    }
    index.write_text(json.dumps(data, indent=2) + "\n")
    print(dest, data[dest.name])


if __name__ == "__main__":
    main()
