#!/usr/bin/env python3
"""Finish a piece of work: prompt files, guide, checks, local commit. Needs only Python and Chrome.

  python3 publish.py prompt <folder> --request ask.txt --commands cmd.txt [--message "the user's words"] [--model "none"]
        writes prompt.txt in the standard form and updates ALL_PROMPTS.md
  python3 publish.py prompts                 rebuilds ALL_PROMPTS.md from every prompt.txt
  python3 publish.py example example.json    adds an example section to the guide (see EXAMPLE below)
  python3 publish.py guide [--show "Heading"]     checks the guide in Chrome; --show also saves that section at 1200 and 500 px
  python3 publish.py release -m "message"    all checks, then a local commit of this repository. Never pushes.

Names that must never appear in the skill are read from ~/Documents/ArtReferences/private_names.txt, one per line."""
import argparse
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
REPO = SKILL.parents[1]
MADE = Path.home() / "Documents/ArtReferences/made-by-ai-artist"
NAMES = Path.home() / "Documents/ArtReferences/private_names.txt"
GUIDE = SKILL / "guide/index.html"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
TRAILER = "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"
EXAMPLE = {"id": "exkitchen", "title": "Section heading", "lead": "One or two sentences.", "folder": "drawn_by_claude/kitchen", "prompt_name": "Wizard kitchen",
           "pictures": [["preview_scene.png", "What a blind reader needs to know", "Caption"]], "asks": [["Card title", "", "/ai-artist make ..."]]}


def sh(*a, cwd=None, t=100):
    return subprocess.run([str(x) for x in a], capture_output=True, text=True, timeout=t, cwd=cwd)


def prompts():
    """One file with every prompt. Known folders keep their order, new ones go last."""
    out = MADE / "ALL_PROMPTS.md"
    old = out.read_text() if out.exists() else ""
    order = re.findall(r"^#{1,2} (\S+)$", re.sub(r"(?ms)^(`{3,})[^\n]*\n.*?^\1$", "", old), re.M)
    found = {p.parent.relative_to(MADE).as_posix(): p.read_text().rstrip() for p in sorted(MADE.rglob("prompt.txt"))}
    names = [n for n in dict.fromkeys(order) if n in found]
    names += [n for n in found if n not in names]
    head = "# All prompts\n\nThe full prompt, commands and image-model text for every example. Each folder has its own copy in `prompt.txt`.\n\n"
    text = head + "\n".join(f"- [{n}](#{i})" for i, n in enumerate(names)) + "\n"
    for i, n in enumerate(names):
        text += f'\n<a id="{i}"></a>\n\n## {n}\n\n````text\n{found[n]}\n````\n'
    out.write_text(text)
    print(f"{len(names)} prompts in {out}")


def prompt(a):
    f = Path(a.folder)
    parts = [f.name.replace("_", " ").upper()]
    if a.message:
        parts += ["YOUR MESSAGE, WORD FOR WORD", a.message]
    parts += ["FULL PROMPT TO ASK FOR IT AGAIN (written afterwards; never run as typed)", Path(a.request).read_text().strip(),
              "COMMANDS THAT RAN", Path(a.commands).read_text().strip(), f"IMAGE MODEL: {a.model}"]
    p = f / "prompt.txt"
    if p.exists() and not a.replace:
        sys.exit(f"{p} exists: add --replace")
    p.write_text("\n\n".join(parts) + "\n")
    prompts()


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.copy, self.ids = [], 0, set()

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        self.links += [d[k] for k in ("src", "href") if d.get(k)]
        self.ids.add(d.get("id"))

    def handle_data(self, t):
        self.copy += t.strip() == "Copy all"


def chrome(tmp, *a):
    return sh(CHROME, "--headless", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", f"--user-data-dir={tmp}", "--virtual-time-budget=4000", *a, t=60)


def guide(show=None):
    """Problems in the finished page: script errors, missing files, dead jumps."""
    bad = []
    with tempfile.TemporaryDirectory(prefix="guide_") as tmp:
        spy = '<script>addEventListener("error",e=>{const m=document.createElement("i");m.id="script-error";m.title=(e.message||"")+" line "+e.lineno;document.documentElement.append(m)})</script>'
        s = GUIDE.read_text().replace("<head>", f'<head><base href="{GUIDE.parent.as_uri()}/">{spy}', 1)
        page = Path(tmp) / "page.html"
        page.write_text(s)
        dom = chrome(f"{tmp}/c", "--dump-dom", page.as_uri()).stdout
        if "</html>" not in dom:
            return ["Chrome did not load the guide"]
        bad += ["script error: " + html.unescape(m) for m in re.findall(r'<i id="script-error" title="([^"]*)"', dom)]
        q = Links()
        q.feed(dom)
        for u in sorted(set(q.links)):
            if u.startswith("#"):
                if u[1:] and u[1:] not in q.ids:
                    bad.append(f"jump to a missing place: {u}")
            elif not re.match(r"[a-z]+:", u) and not (GUIDE.parent / re.sub(r"[?#].*", "", u)).exists():
                bad.append(f"missing file: {u}")
        if len(q.links) < 20:
            bad.append("almost no links: the page did not render")
        print(f"guide: {len(set(q.links))} links, {q.copy} full prompts, {len(bad)} problems")
        if show:
            if not re.search(r"<h[23][^>]*>\s*" + re.escape(html.escape(show, quote=False)), dom):
                return bad + [f"no heading starts with {show!r}"]
            move = '<script>addEventListener("load",()=>{const h=[...document.querySelectorAll("h2,h3")].find(x=>x.textContent.startsWith(%s));document.body.style.marginTop=(80-h.getBoundingClientRect().top)+"px"})</script></body>' % json.dumps(show)
            page.write_text(s.replace("</body>", move))
            out = Path(tempfile.mkdtemp(prefix="guide_view_"))
            for w, h in ((1200, 2400), (500, 2000)):
                chrome(f"{tmp}/c", f"--window-size={w},{h}", f"--screenshot={out}/{w}.png", page.as_uri())
                print(out / f"{w}.png")
    return bad


def example(path):
    e = EXAMPLE | json.loads(Path(path).read_text())
    s = GUIDE.read_text()
    if f'id="{e["id"]}"' in s:
        sys.exit(f"{e['id']} is already in the guide")
    src, dst = MADE / e["folder"], SKILL / "guide/examples" / e["id"].removeprefix("ex")
    text = (src / "prompt.txt").read_text()
    text = text[text.index("FULL PROMPT"):].rstrip()
    missing = [p for p, *_ in e["pictures"] if not (src / p).exists()]
    if missing:
        sys.exit("missing: " + ", ".join(missing))
    dst.mkdir(parents=True, exist_ok=True)
    figs = ""
    for p, alt, cap in e["pictures"]:
        if p.endswith(".gif"):
            n = Path(p).name
            shutil.copy(src / p, dst / n)
        else:
            n = Path(p).stem + ".jpg"
            r = sh("sips", "-s", "format", "jpeg", "-s", "formatOptions", "82", "--resampleWidth", "1200", src / p, "--out", dst / n)
            if r.returncode:
                sys.exit(r.stderr)
        figs += f'<figure class="scene" style="margin-top:14px"><img src="examples/{dst.name}/{n}" alt="{html.escape(alt)}"><figcaption>{html.escape(cap)}</figcaption></figure>\n'
    cards = "\n".join(f'<div class="card"><h3>{html.escape(t)}</h3>' + (f"<p>{html.escape(n)}</p>" if n else "") + f'<div class="ask"><code>{html.escape(c)}</code></div></div>' for t, n, c in e["asks"])
    sec = f'<h3 class="gap">{html.escape(e["title"])}</h3><p class="lead">{html.escape(e["lead"])}</p>\n{figs}<div class="grid" style="margin-top:14px">{cards}</div><div id="{e["id"]}"></div>\n'
    code = f"document.getElementById('{e['id']}').append(fullPrompt({json.dumps(text, ensure_ascii=False).replace('</', '<' + chr(92) + '/')},{json.dumps(e['prompt_name'])}));\n"
    a, b = '<h3 class="gap">Painted cartoon places', "document.getElementById('exworld').append("
    if s.count(a) != 1 or s.count(b) != 1:
        sys.exit("the guide changed: update the two anchors in publish.py")
    GUIDE.write_text(s.replace(a, sec + a).replace(b, code + b))
    print("added", e["title"])


def release(a):
    bad = []
    if not NAMES.exists():
        bad.append(f"{NAMES} is missing, so private names cannot be checked")
    else:
        names = [n.strip().lower() for n in NAMES.read_text().splitlines() if n.strip()]
        for p in REPO.rglob("*"):
            if p.is_file() and not {"__pycache__", ".git"} & set(p.parts):
                t = (str(p.relative_to(REPO)) + "\n" + p.read_bytes().decode("utf-8", "ignore")).lower() if p.suffix in (".md", ".py", ".html", ".json", ".sh", ".gd", ".txt", ".csv") else p.name.lower()
                if any(re.search(r"(?<![a-z])" + re.escape(n), t) for n in names):
                    bad.append(f"a private name is in {p.relative_to(REPO)}")
        if any(re.search(r"(?<![a-z])" + re.escape(n), a.m.lower()) for n in names):
            bad.append("a private name is in the commit message")
    for p in sorted((REPO / "skills").glob("*/scripts/*.py")):
        try:
            compile(p.read_text(), str(p), "exec")
        except SyntaxError as e:
            bad.append(f"{p.name}: {e}")
    docs = "".join(p.read_text() for p in [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md")])
    bad += [f"the docs name a missing file: {n}" for n in sorted(set(re.findall(r"(?<![\w/-])(?:scripts|references)/[\w-]+\.(?:py|sh|md|json)", docs))) if not (SKILL / n).exists() and not (SKILL.parent / "audio-forge" / n).exists()]
    readme = (REPO / "README.md").read_text()
    bad += [f"README links to a missing file: {u}" for u in re.findall(r"(?:\]\(|src=\"|href=\")([^)\"#]+)", readme) if not re.match(r"[a-z]+:", u) and not (REPO / u).exists()]
    v = json.loads((REPO / ".claude-plugin/plugin.json").read_text())["version"]          # users get an update only when this changes
    top = re.search(r"^## \[(\d[^\]]*)\]", (REPO / "CHANGELOG.md").read_text(), re.M)[1]
    page = re.search(r"<footer>AI Artist (\d+\.\d+\.\d+)", GUIDE.read_text())[1]
    if len({v, top, page}) > 1:
        bad.append(f"versions differ: plugin.json {v}, CHANGELOG {top}, guide {page}")
    bad += guide()
    own = Path.home() / ".claude/tools/verify.sh"             # the author's check of the whole Claude Code setup
    v = sh("bash", own) if own.exists() else None
    if v and v.returncode:
        bad += [x.strip() for x in v.stdout.splitlines() if "FAIL" in x]
    for b in bad:
        print("FAIL", b)
    if bad:
        sys.exit("Nothing was committed.")
    print("all checks passed")
    if a.dry_run:
        return
    sh("git", "add", "-A", cwd=REPO)
    r = sh("git", "commit", "-q", "-m", f"{a.m}\n\n{TRAILER}", cwd=REPO)
    if r.returncode:
        sys.exit("not committed: " + (r.stdout + r.stderr).strip()[-300:])
    print(sh("git", "log", "--oneline", "-1", cwd=REPO).stdout.strip())
    print("Local only, not pushed.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="what", required=True)
    p = s.add_parser("prompt")
    p.add_argument("folder")
    p.add_argument("--request", required=True)
    p.add_argument("--commands", required=True)
    p.add_argument("--message")
    p.add_argument("--model", default="none")
    p.add_argument("--replace", action="store_true")
    s.add_parser("prompts")
    s.add_parser("example").add_argument("json")
    s.add_parser("guide").add_argument("--show")
    p = s.add_parser("release")
    p.add_argument("-m", required=True)
    p.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.what == "prompt":
        prompt(a)
    elif a.what == "prompts":
        prompts()
    elif a.what == "example":
        example(a.json)
    elif a.what == "guide":
        bad = guide(a.show)
        print("\n".join("FAIL " + b for b in bad))
        sys.exit(bool(bad))
    else:
        release(a)


if __name__ == "__main__":
    main()
