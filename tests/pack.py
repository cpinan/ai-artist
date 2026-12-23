"""Test for ai-artist-pack: builds packs for a small invented game, and faulty tables that the script must refuse."""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REF = HERE.parent / "skills/ai-artist-pack/references"
OUT = Path(sys.argv[1])
(OUT / "art").mkdir(parents=True)
(OUT / "tools").mkdir()
(OUT / "tools/build.py").write_text((REF / "build-pack.py").read_text())
(OUT / "art/ARTIST_PROMPT_00.md").write_text("# Role\n\n" + (REF / "role-prompt.md").read_text().split("\n\n", 1)[1])
(OUT / "art/ART_BIBLE.md").write_text("# Art bible\n\nThick outline.\n")

BASE = ["ref_gameplay", "player_idle_down_00", "player_idle_up_00", "player_idle_right_00", "env_floor"]
WORLD = ["env_wall", *(f"env_door{i}" for i in range(6))]
KEYS = [f"player_attack_{v}_00..02" for v in ("down", "up", "right")]


def build(status, base=BASE, world=WORLD, sheet="MISSING"):
    """Runs the script. status: key -> DONE or REDO; everything else is MISSING. Returns (worked, message, pack)."""
    get = lambda k: status.get(k, "MISSING")                # noqa: E731
    parent = {"player_idle_down_00": "ref_gameplay", "player_idle_up_00": "player_idle_down_00", "player_idle_right_00": "player_idle_down_00", "env_floor": "ref_gameplay", "ref_gameplay": "-"}
    t = "| Key | Master | Game | Pivot | Prio | Status | Base | Notes |\n|---|---|---|---|---|---|---|---|\n"
    for k in BASE + WORLD:
        t += f"| {k} | 1024x1024 | 160x160 | {'feet' if 'player' in k else 'base'} | P1 | {get(k)} | {parent.get(k, 'env_floor')} | Picture of {k} |\n"
    for k in KEYS:
        t += f"| {k} | 1024x1024 | 160x160 | feet | P1 | {get(k)} | player_idle_down_00 | Wind-up // Strike // Recover |\n"
    t += f"\n## Sheets\n\n| player_attack_sheet | 1536x1024 | 3x3 | player_idle_down_00 | 1 | {sheet} | {', '.join(KEYS)} |\n\nSingles: {', '.join(BASE + WORLD)}\n"
    t += f"\n## Batches\n\n| 1 | BASE | {', '.join(base)} | - |\n| 2 | CATALOG | player_attack_sheet | player_idle_down_00 |\n| 3 | CATALOG | {', '.join(world)} | env_floor |\n"
    t += "\n## Expected results\n\n" + "".join(f"| {k} | {k} | Looks right. |\n" for k in ["setup", "player_attack_sheet", *BASE, *WORLD])
    (OUT / "art/ASSET_INDEX.md").write_text(t)
    r = subprocess.run([sys.executable, OUT / "tools/build.py"], capture_output=True, text=True)
    return r.returncode == 0, r.stdout + r.stderr, (OUT / "art/AI_ARTIST_PACK.md").read_text() if r.returncode == 0 else ""


def sections(pack):
    return re.findall(r"^# (BASE|FIX|CATALOG|LATER)$", pack, re.M)


done, sheet_done = dict.fromkeys(BASE, "DONE"), dict.fromkeys(KEYS, "DONE")
ok, msg, pack = build({})
assert ok and sections(pack) == ["BASE", "CATALOG"] and "Run now: Prompt 2." in pack and "ChatGPT Project" in pack, msg
assert "7 separate images in 2 parts" in pack and "PART 2: images 6 to 7" in pack, "a long catalog must have parts"
order = pack.split("## Prompt 3")[1].split("## Prompt 4")[0]
for text in ("Attach: A `player_idle_down_00.png`", "- Attachment A, `player_idle_down_00.png`: the approved design of this character. Use it for IMAGE 1.",
             "Do not redesign an attached character", "5 (row 2, column 2): Strike.", "Size: landscape 3:2, 1536x1024 px.",
             "Background: one flat colour, pure magenta #FF00FF"):
    assert text in order, f"missing in the sheet order: {text}"
assert "real alpha channel" in pack.split("## Prompt 2")[1].split("## Prompt 3")[0], "single images must ask for real transparency"

ok, msg, pack = build({**done, "env_wall": "REDO"})
assert ok and sections(pack) == ["FIX", "CATALOG"] and "I approve replacing the existing env_wall.png." in pack, msg
ok, msg, pack = build({**done, "env_wall": "REDO", "env_door0": "REDO", "env_floor": "REDO"},
                      base=BASE[:-1], world=["env_floor", *WORLD])
assert ok and pack.count("I approve replacing the existing env_") == 3 and "pack: 1 setup + 3 batch prompts" in msg, msg
# redos of two catalog rows and a character: one FIX prompt for the character, one for everything else
ok, msg, pack = build({**done, **dict.fromkeys(KEYS, "REDO"), "env_wall": "REDO", "player_idle_up_00": "REDO"},
                      sheet="REDO", base=["ref_gameplay", "player_idle_down_00", "player_idle_right_00", "env_floor"],
                      world=[*WORLD, "player_idle_up_00"])
fix = pack.split("# FIX\n")[1].split("# CATALOG\n")[0]
assert ok and fix.count("## Prompt") == 2, f"two FIX prompts expected: {msg}"
first, second = fix.split("## Prompt")[1:]
assert "`player_attack_sheet.png`" in first and "`player_idle_up_00.png`" in first and "env_wall" not in first, first
assert "`env_wall.png`" in second and "player_" not in second.split("~~~~text")[0].split("Save as:")[1], second
ok, msg, pack = build({**done, **dict.fromkeys(KEYS, "REDO")}, sheet="REDO")
assert ok and "I approve replacing the existing player_attack_sheet.png." in pack, msg
ok, msg, pack = build({**done, **sheet_done}, sheet="DONE")
assert ok and "player_attack_sheet" not in pack.split("# All prompts")[1], msg

for why, args in {
    "but these keys are not": dict(status={**done, **sheet_done, KEYS[1]: "REDO"}, sheet="DONE"),
    "in a BASE prompt": dict(status={}, base=BASE + WORLD[:2], world=WORLD[2:]),
    "in no batch": dict(status=done, world=WORLD[:-1]),
    "made before it": dict(status={}, base=BASE[1:] + BASE[:1]),
}.items():
    ok, msg, _ = build(**args)
    assert not ok and why in msg, f"the script must stop with '{why}', but it said: {msg}"
print("prompt pack: 4 good and 4 faulty tables, all as expected")
