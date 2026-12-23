"""Every style in the library has a profile, and every pack that a profile names can be fetched."""
import json
import re
import sys
from pathlib import Path

K = Path(__file__).resolve().parents[1] / "skills/ai-artist"
text = (K / "references/style-profiles.md").read_text()
src = json.loads((K / "scripts/library_sources.json").read_text())
styles = {g["style"] for g in src["github"] if g.get("style")} | {x for m in src["mirrors"] for _, x in m["styles"]} | {"realistic-pbr", "prerendered-isometric"}
bad = [f"no profile for {s}" for s in sorted(styles) if f"| {s} |" not in text or f"**{s}.**" not in text]
exact = {g["id"] for g in src["github"]} | {f"polyhaven-models-{c}" for c in src["polyhaven"]["models"]}
packs = set(re.findall(r"`([a-z0-9-]+)` \(\d+ MB\)", text))
bad += [f"unknown pack {p}" for p in sorted(packs) if p not in exact and not any(p.startswith(m["prefix"] + "-") for m in src["mirrors"])]
print(*bad, sep="\n") if bad else print(f"{len(styles)} styles, {len(packs)} packs")
sys.exit(bool(bad) or len(packs) < 12)
