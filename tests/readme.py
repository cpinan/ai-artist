"""The README must only name scripts, options and choices that exist. usage: readme.py README.md"""
import re
import sys
from pathlib import Path

repo = Path(__file__).resolve().parents[1]
text = Path(sys.argv[1]).read_text()
K = repo / "skills"
where = {"$A": K / "ai-artist/scripts", "$F": K / "audio-forge/scripts", "$K": K, "~/Documents/ai-artist": repo}
bad, n = [], 0
for line in "\n".join(re.findall(r"```bash\n(.*?)```", text, re.S)).splitlines():
    m = re.search(r"(\$[AFK]|~/Documents/ai-artist)(/\S+\.(?:py|sh|html))", line)
    if not m:
        continue
    n += 1
    script = Path(str(where[m[1]]) + m[2])
    if not script.exists():
        bad.append(f"no such file: {line}")
        continue
    source, rest = script.read_text(), line[m.end():]
    source += (script.parent / "render_directions.py").read_text() if script.name == "library.py" else ""
    for o in re.findall(r"(?<![\w-])--[a-z][a-z-]+", rest):
        if o != "--help" and o not in source:
            bad.append(f"{script.name} has no {o}: {line}")
    word = re.match(r"\s+([a-z]+)\s", rest + " ")
    if script.name in ("assets.py", "paint.py", "look.py", "library.py", "sounds.py", "refs.py") and word and f'"{word[1]}"' not in source:
        bad.append(f"{script.name} has no command {word[1]}: {line}")
for link in re.findall(r"\]\((?!https?:|#)([^)\s]+)\)", text):
    if not (repo / link).exists():
        bad.append(f"dead link: {link}")
heads = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", text, re.M)}
bad += [f"no heading for #{a}" for a in re.findall(r"\]\(#([^)]+)\)", text) if a not in heads]
print(*bad, sep="\n") if bad else print(f"{n} commands and all links exist")
sys.exit(bool(bad) or n < 40)
