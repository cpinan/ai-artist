#!/bin/bash
# Links the skill into Claude Code. Downloads nothing, changes no existing file. Run it again after moving the folder.
#   bash install.sh             install
#   bash install.sh --remove    remove the links again
set -u
A="$(cd -P "$(dirname "$0")" && pwd)"
C="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
bad=0
link() {   # target, link
  if [ "${MODE:-}" = --remove ]; then
    if [ -L "$2" ] && [ "$(readlink "$2")" = "$1" ]; then rm "$2" && echo "removed  $2"; else echo "kept     $2 (not a link to this folder)"; fi
    return
  fi
  if [ ! -e "$1" ]; then echo "MISSING  $1: clone the whole repository"; bad=1; return; fi
  if [ -L "$2" ] && [ "$(readlink "$2")" = "$1" ]; then echo "ok       $2"; return; fi
  if [ -L "$2" ] && [ ! -e "$2" ]; then rm "$2"; fi      # a dead link, from an earlier place
  if [ -e "$2" ]; then echo "EXISTS   $2: move it away, then run this again"; bad=1; return; fi
  mkdir -p "$(dirname "$2")" && ln -s "$1" "$2" && echo "linked   $2" || bad=1
}
MODE="${1:-}"
case "$MODE" in ""|--remove) ;; *) echo "use: install.sh [--remove]"; exit 2 ;; esac
link "$A/skills/ai-artist" "$C/skills/ai-artist"
link "$A/skills/audio-forge" "$C/skills/audio-forge"
link "$A/commands/ai-artist-prompt.md" "$C/commands/ai-artist-prompt.md"
[ "$bad" = 0 ] || exit 1
[ "$MODE" = --remove ] || { echo; bash "$A/skills/ai-artist/scripts/doctor.sh"; }
