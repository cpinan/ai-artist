#!/bin/bash
# Makes one small asset with every main tool and checks the result. About 20 seconds after the first run. Writes only to a new temp folder.
#   bash selftest.sh
R="$(cd -P "$(dirname "$0")" && pwd)"; S="$R/skills/ai-artist/scripts"; AF="$R/skills/audio-forge/scripts"
G="${GODOT_BIN:-/Applications/Godot.app/Contents/MacOS/Godot}"
T="$(mktemp -d "${TMPDIR:-/tmp}/ai-artist-test.XXXXXX")"
t() {      # name, command
  if (cd "$T" && eval "$2") >"$T/$1.log" 2>&1; then echo "ok    $1"; else echo "FAIL  $1: $(tail -1 "$T/$1.log" | cut -c1-160)"; touch "$T/failed"; fi
}
[ -x "$G" ] && NG="" || { NG="--no-godot"; echo "skip  Godot was not found, so nothing is loaded in an engine"; }
painted() {
  uv run -q "$S/world_set.py" example >spec.json && uv run -q "$S/world_set.py" spec.json -o set --only crate,door,floor_tile,fire && uv run -q "$S/check.py" set $NG &&
  uv run -q "$S/look.py" sheet set -o set.png && [ -s set.png ]
}
fault() {   # the check must refuse a picture that is cut off
  mkdir -p broken && uv run -q --with pillow python -c "
from PIL import Image
Image.new('RGBA', (64, 64), (90, 60, 30, 255)).crop((0, 0, 64, 64)).save('broken/crate.png')" && ! uv run -q "$S/check.py" broken --no-godot
}
still() { uv run -q --with pillow python -c "
from PIL import Image, ImageDraw
i = Image.new('RGBA', (128, 128)); ImageDraw.Draw(i).ellipse((24, 24, 104, 104), (200, 60, 60, 255), (20, 10, 20, 255), 5); i.save('ball.png')" && uv run -q "$S/animate.py" ball.png -o ball --moves idle,attack --size 64 && [ -n "$(find ball -name '*.tres')" ]; }
t painted-set painted &
t check-finds-faults fault &
t animate-a-still still &
t dungeon "python3 '$S/dungeon.py' --seed 7 --out map && [ -s map.png ]" &
t sound "uv run -q '$AF/make_sound.py' coin jump --out snd && uv run -q '$AF/verify_audio.py' snd --max-sfx 1.6" &
wait
if [ -e "$T/failed" ]; then echo "Failed. Logs: $T"; exit 1; fi
echo "All parts work. Results: $T"
