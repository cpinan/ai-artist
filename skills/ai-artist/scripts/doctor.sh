#!/bin/bash
# Shows which AI artist routes work on this machine. Installs nothing. Exit 1 when a basic tool is missing.
need=0
say() { printf '%-5s %-20s %s\n' "$1" "$2" "$3"; }
has() { command -v "$1" >/dev/null 2>&1; }
must() { say MISS "$1" "$2"; need=1; }
A="$(cd -P "$(dirname "$0")/.." && pwd)"
G="${GODOT_BIN:-/Applications/Godot.app/Contents/MacOS/Godot}"
R="$HOME/Documents/ArtReferences"
echo "Basic: drawing, image tools, sounds"
has uv && say ok uv "$(uv --version 2>/dev/null)" || must uv "brew install uv"
if has ffmpeg && has oggenc; then say ok sound-tools "ffmpeg, oggenc"; else must sound-tools "brew install ffmpeg vorbis-tools"; fi
[ -f "$A/../audio-forge/scripts/make_sound.py" ] && say ok audio-forge "" || must audio-forge "clone the whole repository, not only this folder"
echo "Extra: each one opens more routes"
if has blender; then say ok blender "$(blender --version 2>/dev/null | head -1)"; else say MISS blender "animated characters and 3D: brew install --cask blender"; fi
[ -x "$G" ] && say ok godot "$("$G" --version 2>/dev/null | head -1)" || say "-" godot "not needed; only for Godot games: bash setup.sh --godot"
[ -d "$R/library/packs" ] && say ok art-library "$(ls "$R/library/packs" | wc -l | tr -d ' ') packs" || say MISS art-library "uv run scripts/library.py fetch"
[ -d "$R/sounds/packs" ] && say ok sound-library "$(ls "$R/sounds/packs" | wc -l | tr -d ' ') packs" || say MISS sound-library "uv run scripts/sounds.py fetch"
[ -x ~/.local/share/ai-artist/venv/bin/mflux-generate-flux2 ] && [ -d ~/.local/share/ai-artist/models/flux2-klein-4b-q4 ] && say ok painter "FLUX.2 klein 4B" || say MISS painter "painted art, Apple Silicon only: uv run scripts/paint.py setup (4.6 GB)"
if has node && [ -f ~/Skills/pixelfx/tools/render.mjs ]; then say ok pixelfx "$(git -C ~/Skills/pixelfx rev-parse --short HEAD)"; else say MISS pixelfx "pixel effects, needs node 18+: git clone https://github.com/patch-gg/pixelfx ~/Skills/pixelfx"; fi
[ -d "/Applications/Material Maker.app" ] && say ok material-maker "" || say MISS material-maker "surface textures: brew install --cask material-maker"
has gltfpack && say ok gltfpack "$(gltfpack -v 2>&1 | head -1)" || say MISS gltfpack "smaller 3D files: github.com/zeux/meshoptimizer/releases, put it in ~/.local/bin"
[ -d ~/Skills/blender-game-skills ] && say ok blender-image-to-3d "" || say MISS blender-image-to-3d "guide for 3D from a picture: git clone https://github.com/majidmanzarpour/blender-game-skills ~/Skills/blender-game-skills"
[ -d ~/Skills/awesome-gamedev-agent-skills ] && say ok gamedev-skills "$(git -C ~/Skills/awesome-gamedev-agent-skills rev-parse --short HEAD)" || say MISS gamedev-skills "engine guides: git clone https://github.com/gamedev-skills/awesome-gamedev-agent-skills ~/Skills/awesome-gamedev-agent-skills"
echo
[ "$need" = 0 ] && echo "Ready. Lines with MISS are optional. To get them all: bash $(cd "$A/../.." && pwd)/setup.sh" || echo "Not ready. Run: bash $(cd "$A/../.." && pwd)/setup.sh"
exit $need
