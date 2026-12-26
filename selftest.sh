#!/bin/bash
# Makes one small asset with the main tools and checks it, and gives the checks broken assets that they must refuse.
# Under a minute after the first run. Writes only to a new temp folder. Not tested here: painting with the image model, library.py, pbr3d.py, vec.py.
#   bash selftest.sh
R="$(cd -P "$(dirname "$0")" && pwd)"; K="$R/skills"; S="$K/ai-artist/scripts"; NP="uv run -q --with pillow --with numpy python"; AF="$R/skills/audio-forge/scripts"
G="${GODOT_BIN:-/Applications/Godot.app/Contents/MacOS/Godot}"
T="$(mktemp -d "${TMPDIR:-/tmp}/ai-artist-test.XXXXXX")"
t() {      # name, command
  if (cd "$T" && eval "$2") >"$T/$1.log" 2>&1; then echo "ok    $1"; else echo "FAIL  $1: $(tail -1 "$T/$1.log" | cut -c1-160)"; touch "$T/failed"; fi
}
[ -x "$G" ] && NG="--godot" || { NG="--no-godot"; echo "skip  Godot was not found, so nothing is loaded in an engine"; }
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
refused() {   # every file in the folder must fail on its own and for the right reason, or a check has stopped working
  for f in "$1"/*; do
    d="one_$(basename "$f")"; mkdir "$d" && cp "$f" "$d/"
    case "$(basename "$f")" in
      feet*) why="ground line";; loop*) why="loop jumps";; blur*) why="half transparent";; mixed*) why="two pixel sizes";;
      cut*) why="cut off";; empty*) why="is empty";; seam*) why="visible seam";; many*) why="surfaces";; *) echo "no reason known for $f"; return 1;;
    esac
    if uv run -q "$S/check.py" "$d" --no-godot >"$d.txt" 2>&1 || ! grep -q "^FAIL.*$why" "$d.txt"; then
      cat "$d.txt"; echo "$(basename "$f") is broken, but check.py did not report: $why"; return 1
    fi
  done
}
pictures() { $NP "$R/tests/pictures.py" pics && uv run -q "$S/check.py" pics/good $NG && refused pics/broken; }
thin() {   # a figure two pixels wide has no inner ring to measure: study.py must still describe it
  mkdir thin && uv run -q --with pillow python -c "
from PIL import Image
i = Image.new('RGBA', (80, 340)); i.paste((200, 60, 40, 255), (39, 20, 41, 320)); i.save('thin/spear.png')"
  uv run -q "$S/study.py" thin -o thinstyle >thin.txt 2>&1 && grep -q "spear.png: 1 figures" thin.txt && grep -q '"edge_colour": "#c83c28"' thinstyle/style.json || { tail -3 thin.txt; return 1; }
}
hd() {   # stretched art and coloured edges must be reported, and cut-outs must come close to the known answer
  $NP "$R/tests/pictures.py" hdpics && uv run -q "$S/check.py" hdpics/hd --hd | grep -q " 0 problems, 0 warnings" || return 1
  ! uv run -q "$S/check.py" hdpics/stretched --hd >st.txt && grep -q "^FAIL.*stretched" st.txt || { cat st.txt; echo "stretched art was not refused"; return 1; }
  uv run -q "$S/check.py" hdpics/edge | grep -q "WARN.*green edge" || { echo "a green edge was not reported"; return 1; }
  uv run -q "$S/assets.py" cutout hdpics/key/hair.png -o cut --soft && uv run -q "$S/assets.py" cutout hdpics/key/glow.png -o cut --glow &&
  $NP -c "
import numpy as np, sys
from PIL import Image
for n in ('hair', 'glow'):
    a, b = (np.asarray(i, float) for i in (Image.open(f'cut/{n}.png').getchannel('A'), Image.open(f'hdpics/{n}_answer.png')))
    e = abs(a - b)[b > 12].mean() / 255
    print(n, f'opacity error {e:.1%}')
    if e > .06: sys.exit(f'{n}: opacity error {e:.1%}, at most 6% allowed')" &&
  uv run -q --with pillow --with numpy --with scipy python -c "
import sys; sys.path.insert(0, '$S')
import numpy as np
from PIL import Image, ImageDraw
from assets import key
from paint import no_shadow
im = Image.new('RGBA', (400, 400), (122, 217, 88, 255)); d = ImageDraw.Draw(im)
d.ellipse((60, 330, 340, 380), (73, 130, 53, 255)); d.rectangle((120, 60, 280, 350), (62, 70, 60, 255), (20, 20, 24, 255), 6)
al = np.asarray(no_shadow(key(im, 48, 60)[0], im.convert('RGB')))[..., 3]
if (al[70:340, 130:270] < 255).any(): sys.exit('grey metal was removed as if it were a shadow')
if al[355:375, 80:110].any(): sys.exit('the shadow on the ground is still there')
from assets import halo
bg = np.array([255, 0, 255.])
def shield(body):                # a shield with an outline, and a painted glow outside it
    i = Image.new('RGBA', (400, 400)); q = ImageDraw.Draw(i)
    q.ellipse((150, 100, 330, 280), (247, 115, 193, 255))
    q.ellipse((80, 80, 310, 310), body, (20, 20, 24, 255), 8); return i
lit = halo(np.asarray(shield((70, 110, 190, 255)), np.float32), bg)
if not lit[190, 324] or lit[190, 200]: sys.exit('the pink glow outside the outline was not found')
pink = Image.new('RGBA', (400, 400)); ImageDraw.Draw(pink).ellipse((80, 80, 310, 310), (247, 115, 193, 255))
if halo(np.asarray(pink, np.float32), bg).any(): sys.exit('a pink subject was taken for a glow')
import os; os.makedirs('halo'); from assets import despill      # as after a cutout: the outermost pixels are clean
Image.fromarray(despill(np.asarray(shield((70, 110, 190, 255)), np.float32), bg, 3).clip(0, 255).astype(np.uint8)).save('halo/shield.png')" &&
  uv run -q "$S/check.py" halo | grep -q "WARN.*pink patch"
}
engine() { "$G" --headless --path "$1" --import >/dev/null 2>&1; }
tiles() {   # Godot must choose the right tile for every cell, and must fail when the peering bits are removed
  mkdir -p tiles && printf 'config_version=5\n' >tiles/project.godot && cp "$R/tests/tiles.gd" tiles/ && $NP "$R/tests/pictures.py" tilepics
  for k in blob47 bitmask16; do
    $NP "$K/tileset-forge/scripts/tileset_forge.py" --base tilepics/base.png --autotile $k --variants 3 -o tiles/$k --godot || return 1
  done
  [ "$NG" = --godot ] || return 0
  sed '/peering_bit/d' tiles/blob47.tres >tiles/nobits.tres
  engine tiles
  "$G" --headless --path tiles --script res://tiles.gd -- blob47.tres 7 blob47 && "$G" --headless --path tiles --script res://tiles.gd -- bitmask16.tres 5 bitmask16 || return 1
  ! "$G" --headless --path tiles --script res://tiles.gd -- nobits.tres 7 blob47
}
iso() {
  I="$K/iso-forge/scripts/iso_forge.py"
  $NP "$I" --ground --tile 64x32 --color "#6a8f4f" -o iso.png && $NP "$I" --check iso.png --tile 64x32 &&
  $NP -c "from PIL import Image, ImageChops; ImageChops.offset(Image.open('iso.png'), 3, 0).save('iso_moved.png')" && ! $NP "$I" --check iso_moved.png --tile 64x32
}
sheets() {   # frames to a Godot sheet, and a packed atlas for other engines
  $NP "$R/tests/pictures.py" sheetpics && mkdir -p sheets && printf 'config_version=5\n' >sheets/project.godot &&
  uv run -q "$S/assets.py" sheet sheetpics/frames -o sheets/hero --anim walk && uv run -q "$S/assets.py" atlas sheetpics/frames -o sheets/pack --json &&
  [ -s sheets/hero.tres ] && [ -s sheets/pack.json ] || return 1
  [ "$NG" = --godot ] || return 0
  engine sheets
  printf 'extends SceneTree\nfunc _init() -> void:\n\tvar f: SpriteFrames = load("res://hero.tres")\n\tquit(0 if f and f.get_frame_count("walk") == 8 and f.get_frame_texture("walk", 7).get_size() == Vector2(48, 48) else 1)\n' >sheets/s.gd
  "$G" --headless --path sheets --script res://s.gd
}
models() {   # 3D props, then a rigged figure turned into a sprite sheet
  blender -b --factory-startup --python-exit-code 1 --python "$R/tests/models.py" -- models &&
  uv run -q "$S/check.py" models/good $NG && refused models/broken &&
  uv run -q "$S/character.py" models/walker.glb -o walker --name walker --view side --height 32 --clips walk=Walk:4 && uv run -q "$S/check.py" walker $NG || return 1
  ! uv run -q "$S/character.py" models/body.glb -o noclip --view side --height 32 || { echo "a model without clips was accepted"; return 1; }
  uv run -q "$S/character.py" models/body.glb --anims models/walker.glb -o borrowed --name walker --view side --height 32 --clips walk=Walk:4 &&
  $NP -c "
import numpy as np, sys
from PIL import Image
a, b = (np.asarray(Image.open(d + '/walker.png'))[..., 3] > 0 for d in ('walker', 'borrowed'))
w = a.shape[1] // 4
same = a.shape == b.shape and (a & b).sum() / (a | b).sum()      # one pixel of difference in height is allowed
sys.exit(int(not same or same < .85 or (b[:, :w] == b[:, w:2 * w]).all()))" || { echo "borrowed clips give another result"; return 1; }
  uv run -q "$S/character.py" models/walker.glb -o vivid --name walker --view side --height 32 --clips walk=Walk:4 --vivid && $NP -c "
import numpy as np, sys
from PIL import Image
def look(d):      # range of brightness without the outline, and the shape
    a = np.asarray(Image.open(d + '/walker.png')).astype(int); m = (a[..., 3] > 0) & (abs(a[..., :3] - (27, 24, 38)).sum(-1) > 6)
    return np.ptp(np.percentile(a[m][:, :3].max(1), (5, 95))), a[..., 3]
(plain, s), (strong, t) = look('walker'), look('vivid')
print('brightness range', plain, strong)
sys.exit(int(strong < 1.3 * plain or (s != t).any()))" || { echo "--vivid does not add contrast, or it changes the shape"; return 1; }
  ! uv run -q "$S/character.py" models/other.glb --anims models/walker.glb -o wrong --view side --height 32 >wrong.txt 2>&1 && grep -q "skeletons differ" wrong.txt
}
dog() {   # both dogs must build and pass; a faulty spec must be refused in words
  D="$S/dog3d.py"; python3 "$D" example >dog.json && python3 "$D" example --look grey >grey.json || return 1
  sed 's/"base": "#e6dfd3"/"base": "white"/' dog.json >bad.json
  ! python3 "$D" bad.json -o bad >bad.txt 2>&1 && grep -q "colours.base: write it as" bad.txt && [ ! -e bad ] || { echo "a faulty spec was accepted"; return 1; }
  python3 "$D" grey.json -o retro --retro & R1=$!
  python3 "$D" dog.json -o real --size 512 --no-preview >real.txt || { cat real.txt; return 1; }
  wait $R1 && grep -q "'idle': 0, 'walk': 0, 'trot': 0, 'run': 0" real.txt || { echo "the legs are too short for a clip"; return 1; }
  [ -s retro/preview/walk.gif ] && uv run -q "$S/check.py" retro && mkdir realglb && cp real/calico_dog.glb realglb/ && uv run -q "$S/check.py" realglb --triangles 90000
}
neon() {   # road pieces must end on the grid, the arm of the toll gate must lift, HUD text must be readable, effects must be safe, and the checks must refuse bad input
  N="$S/neon3d.py"; uv run -q "$N" example >neon.json && uv run -q "$N" neon.json -o neon --only road_curve,road_ramp,boost,police_ship && uv run -q "$S/check.py" neon/models &&
  python3 -c "
import json
k = json.load(open('neon/kit.json')); got = [(k[n]['next']['at'], k[n]['next']['heading']) for n in ('road_curve', 'road_ramp')]
assert got == [([8, 8, 0], 90), ([0, 8, 2], 0)], got" || return 1
  echo '{"size": 64, "pieces": [{"name": "arm", "kind": "toll", "part": "arm", "open": 80}, {"name": "bad", "kind": "toll", "open": 120}]}' >toll.json
  uv run -q "$N" toll.json -o toll --only arm && ! uv run -q "$N" toll.json -o toll --only bad >/dev/null 2>&1 || return 1
  python3 -c "
import json, struct
b = open('toll/models/arm.glb', 'rb').read(); g = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]])
a = g['accessors'][g['meshes'][0]['primitives'][0]['attributes']['POSITION']]
assert a['max'][1] > 4.5 and a['min'][1] > -1, ('the arm does not lift', a['min'], a['max'])" || return 1
  ! uv run -q "$N" neon.json -o neon --only nothing || return 1
  uv run -q "$S/neon2d.py" fx -o fx --effects burst --size 96 && uv run -q "$S/readable.py" flash fx/burst_pink.png --frames 12 || return 1
  uv run -q --with pillow python -c "
from PIL import Image
i = Image.new('RGBA', (96, 8), 'black')
for k in range(0, 12, 2): i.paste('white', (k * 8, 0, k * 8 + 8, 8))
i.save('strobe.png'); d = Image.new('RGBA', (40, 40)); d.paste((30, 40, 70, 255), (8, 8, 32, 32)); d.save('dark.png')"
  ! uv run -q "$S/readable.py" flash strobe.png --frames 12 --loop >fl.txt && grep -q '^FAIL light' fl.txt || { echo "a strobe was accepted"; return 1; }
  uv run -q "$S/readable.py" look dark.png --back "#1b2440" | grep -q '^WARN dark' || { echo "dark on dark was accepted"; return 1; }
  uv run -q "$S/readable.py" text "#12203a" "#e3f7ea" && ! uv run -q "$S/readable.py" text "#8888aa" "#9999bb"
}
t readme "python3 '$R/tests/readme.py' '$R/README.md'" &
t style-profiles "python3 '$R/tests/styles.py'" &
t prompt-pack "python3 '$R/tests/pack.py' pack" &
if command -v blender >/dev/null; then t models-and-character models & t dog-3d dog & t neon-and-readable neon & else echo "skip  Blender was not found, so models, characters, dogs and neon sets are not tested"; fi
t pictures-good-and-broken pictures &
t tileset tiles &
t study-thin-figure thin &
t hd-and-soft-edges hd &
t isometric iso &
wait
t sheet-and-atlas sheets &
t painted-set painted &
t check-finds-faults fault &
t animate-a-still still &
t dungeon "python3 '$S/dungeon.py' --seed 7 --out map && [ -s map.png ]" &
t sound "uv run -q '$AF/make_sound.py' coin jump --out snd && uv run -q '$AF/verify_audio.py' snd --max-sfx 1.6" &
wait
if [ -e "$T/failed" ]; then echo "Failed. Logs: $T"; exit 1; fi
echo "All parts work. Results: $T"
