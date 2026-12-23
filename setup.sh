#!/bin/bash
# Sets up everything for AI Artist with one command. Safe to run again: it skips what is already there and replaces no file.
#   bash setup.sh              shows what is missing, with sizes, and asks: everything, basic or nothing
#   bash setup.sh --all        everything, without asking
#   bash setup.sh --basic      only what drawing, image tools and sounds need
#   bash setup.sh --links      only link the skill into Claude Code; downloads nothing
#   bash setup.sh --godot      add Godot 4, for Godot games only. Works alone or with --all or --basic
#   bash setup.sh --dry-run    only show what would happen. Works with every option
#   bash setup.sh --remove     remove the links; tools, libraries and this folder stay
set -u
A="$(cd -P "$(dirname "$0")" && pwd)"
S="$A/skills/ai-artist/scripts"
C="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
R="$HOME/Documents/ArtReferences"
P="$HOME/.local/share/ai-artist"
MODE="" GODOT=0 DRY=0 failed=""
for x in "$@"; do
  case "$x" in
    --all|--basic|--links|--remove) [ -z "$MODE" ] || { echo "use one of --all, --basic, --links, --remove"; exit 2; }; MODE="${x#--}" ;;
    --godot) GODOT=1 ;;
    --dry-run) DRY=1 ;;
    -h|--help) sed -n '2,9p' "$0" | cut -c3-; exit 0 ;;
    *) echo "unknown option $x"; sed -n '2,9p' "$0" | cut -c3-; exit 2 ;;
  esac
done
[ "$GODOT" = 1 ] && [ -z "$MODE" ] && MODE=links
has() { command -v "$1" >/dev/null 2>&1; }

case "$A" in */plugins/cache/*) PLUGIN=1 ;; *) PLUGIN=0 ;; esac   # installed with /plugin: Claude Code finds the skill itself
link() {   # target, link
  if [ "$PLUGIN" = 1 ]; then return; fi
  if [ "$MODE" = remove ]; then
    if [ -L "$2" ] && [ "$(readlink "$2")" = "$1" ]; then
      if [ "$DRY" = 1 ]; then echo "would remove $2"; else rm "$2" && echo "removed  $2"; fi
    else echo "kept     $2 (not a link to this folder)"; fi
    return
  fi
  if [ ! -e "$1" ]; then echo "MISSING  $1: clone the whole repository"; failed="$failed links"; return; fi
  if [ -L "$2" ] && [ "$(readlink "$2")" = "$1" ]; then echo "ok       $2"; return; fi
  if [ -e "$2" ]; then echo "EXISTS   $2: move it away, then run this again"; failed="$failed links"; return; fi
  if [ "$DRY" = 1 ]; then echo "would link $2"; return; fi
  if [ -L "$2" ]; then rm "$2"; fi                          # a dead link, from an earlier place
  mkdir -p "$(dirname "$2")" && ln -s "$1" "$2" && echo "linked   $2" || failed="$failed links"
}

# One part: is it there (have_x), and how to get it (get_x). Sizes are downloads.
have_uv() { has uv; };                    get_uv() { brew install uv; }
have_ffmpeg() { has ffmpeg; };            get_ffmpeg() { brew install ffmpeg; }
have_oggenc() { has oggenc; };            get_oggenc() { brew install vorbis-tools; }
have_blender() { has blender; };          get_blender() { brew install --cask blender; }
have_node() { has node; };                get_node() { brew install node; }
have_material_maker() { [ -d "/Applications/Material Maker.app" ]; }; get_material_maker() { brew install --cask material-maker; }
have_godot() { [ -x "${GODOT_BIN:-/Applications/Godot.app/Contents/MacOS/Godot}" ]; }; get_godot() { brew install --cask godot; }
have_gltfpack() { has gltfpack || [ -x "$HOME/.local/bin/gltfpack" ]; }
get_gltfpack() {
  t="$(mktemp -d)" && curl -fsSL -o "$t/g.zip" https://github.com/zeux/meshoptimizer/releases/download/v1.3/gltfpack-macos.zip || return 1
  echo "1002fe6a437aa005eca541502c27b8d2b184f91f4ad0c6d282e3614a1e35e75a  $t/g.zip" | shasum -a 256 -c - >/dev/null || { echo "the download is not the expected file"; return 1; }
  mkdir -p "$HOME/.local/bin" && unzip -q -o "$t/g.zip" gltfpack -d "$t" && chmod +x "$t/gltfpack" && mv "$t/gltfpack" "$HOME/.local/bin/gltfpack"
  case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) echo "Add ~/.local/bin to your PATH to use gltfpack" ;; esac
}
repo() {   # address, commit: a fixed version, so an update by its owner cannot change what Claude reads
  d="$HOME/Skills/$(basename "$1")"
  if [ -e "$d" ]; then echo "$d exists but is not complete: move it away, then run this again"; return 1; fi
  git init -q "$d" && git -C "$d" remote add origin "$1" && git -C "$d" fetch -q --depth 1 origin "$2" && git -C "$d" checkout -q FETCH_HEAD
}
have_pixelfx() { [ -f "$HOME/Skills/pixelfx/tools/render.mjs" ]; }; get_pixelfx() { repo https://github.com/patch-gg/pixelfx 5294518ce7c72e48b6100a744596e0acf57f2826; }
have_guides() { [ -d "$HOME/Skills/blender-game-skills/skills" ] && [ -d "$HOME/Skills/awesome-gamedev-agent-skills/skills" ]; }
get_guides() {
  [ -d "$HOME/Skills/blender-game-skills/skills" ] || repo https://github.com/majidmanzarpour/blender-game-skills f5a1a73aad4a75911185df76dcafd60b1a506c6d || return 1
  [ -d "$HOME/Skills/awesome-gamedev-agent-skills/skills" ] || repo https://github.com/gamedev-skills/awesome-gamedev-agent-skills 2edd54a2af7234030770e862b155057df79988be
}
have_sounds() { [ -d "$R/sounds/packs" ]; };       get_sounds() { uv run -q "$S/sounds.py" fetch; }
have_library() { ls "$R"/library/packs/.done-* >/dev/null 2>&1 && [ -f "$R/library/styles/STYLES.md" ]; }   # single packs from fetch --only do not count
get_library() { uv run -q "$S/library.py" fetch; uv run -q "$S/style_profiles.py"; }
have_painter() { [ -x "$P/venv/bin/mflux-generate-flux2" ] && [ -d "$P/models/flux2-klein-4b-q4" ]; }; get_painter() { uv run -q "$S/paint.py" setup; }

BASIC="uv ffmpeg oggenc"
EXTRA="blender node gltfpack pixelfx guides material_maker sounds library"
[ "$(uname -sm)" = "Darwin arm64" ] && EXTRA="$EXTRA painter"
about() {
  case "$1" in
    uv) echo "runs the Python tools";; ffmpeg) echo "sounds and GIFs";; oggenc) echo "game sound files";;
    blender) echo "3D models and animated characters, about 400 MB";; node) echo "needed by the pixel effects";; gltfpack) echo "makes 3D files smaller, 1 MB";;
    pixelfx) echo "pixel effects";; guides) echo "guides for 3D from a picture and for engines";; material_maker) echo "surface textures";;
    sounds) echo "free sound library (CC0), 160 MB";; library) echo "free art library (CC0), 2 GB";; painter) echo "paints pictures on this Mac, 4.6 GB";;
    godot) echo "only for Godot games";;
  esac
}
missing() { for x in "$@"; do "have_$x" || printf '%s ' "$x"; done; }
show() { for x in "$@"; do printf '  %-15s %s\n' "$x" "$(about "$x")"; done; }

if [ -z "$MODE" ]; then
  b="$(missing $BASIC)" e="$(missing $EXTRA)"
  [ -z "$b" ] || { echo "Basic, missing:"; show $b; }
  [ -z "$e" ] || { echo "Extra, missing:"; show $e; }
  if [ -z "$b$e" ]; then MODE=links; echo "All tools are here already."
  elif [ "$DRY" = 1 ]; then MODE=all
  elif [ ! -t 0 ]; then echo "Choose: --all, --basic or --links"; exit 2
  else
    printf 'Install [a]ll, only [b]asic, or [n]othing? '; read -r answer
    case "$answer" in a|A|all) MODE=all;; b|B|basic) MODE=basic;; *) echo "Nothing was changed."; exit 0;; esac
  fi
fi

link "$A/skills/ai-artist" "$C/skills/ai-artist"
link "$A/skills/audio-forge" "$C/skills/audio-forge"
link "$A/commands/ai-artist-prompt.md" "$C/commands/ai-artist-prompt.md"
[ "$MODE" = remove ] && exit 0

case "$MODE" in all) want="$BASIC $EXTRA";; basic) want="$BASIC";; *) want="";; esac
[ "$GODOT" = 1 ] && want="$want godot"
want="$(missing $want)"
if [ -n "$want" ] && [ "$DRY" = 0 ]; then
  case " $want" in *" uv "*|*" ffmpeg "*|*" oggenc "*|*" blender "*|*" node "*|*" material_maker "*|*" godot "*)
    has brew || { echo "Homebrew is needed first. Install it from https://brew.sh, then run this again."; exit 1; } ;; esac
  case " $want" in *" library "*|*" painter "*)
    free=$(df -g "$HOME" | awk 'NR==2 {print $4}')
    [ "$free" -ge 12 ] || { echo "Only $free GB free. Everything needs about 12 GB. Use --basic, or free some space."; exit 1; } ;; esac
fi
for x in $want; do
  if [ "$DRY" = 1 ]; then echo "would get $x: $(about "$x")"; continue; fi
  echo; echo "== $x: $(about "$x")"
  if "get_$x" && hash -r && "have_$x"; then echo "ok       $x"; else echo "FAILED   $x"; failed="$failed $x"; fi
done
[ "$DRY" = 1 ] && exit 0
if [ "$MODE" != links ] && has uv; then echo; echo "== test"; bash "$A/selftest.sh" || failed="$failed selftest"; fi
echo; bash "$S/doctor.sh" || true
if [ -n "$failed" ]; then echo; echo "Not finished:$failed. Read the lines above, then run this again. It continues where it stopped."; exit 1; fi
echo; echo "Start a new Claude Code session and type /ai-artist"
