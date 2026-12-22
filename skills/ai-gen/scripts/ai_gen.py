#!/usr/bin/env python3
"""Generate game art via a local ComfyUI install, with locked style and seed.

Works with your own exported ComfyUI workflow (API format) or a built-in FLUX
template. Chains into pixel-post / sprite-atlas / tileset-forge / iso-forge.
"""
import argparse
import copy
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request


def _allow_pipe_to_head():
    """Exit quietly when stdout is closed early (e.g. `| head`). No SIGPIPE on Windows."""
    try:
        import signal
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    except (ImportError, AttributeError, ValueError):
        pass


_allow_pipe_to_head()


__version__ = "1.4.0"

BG = "#FF00FF"


def say(m=""):
    print(m, flush=True)

NEGATIVE_BASE = ("drop shadow, gradient background, multiple views, cropped, "
                 "text, watermark, signature, frame, border, photorealistic, "
                 "blurry, jpeg artifacts")

PRESETS = {
    "character": {
        "framing": "full body game sprite of",
        "extra": "standing idle, facing viewer, full body visible, feet visible",
        "size": (768, 768),
        "chain": "pixel-post",
    },
    "character-8dir": {
        "framing": "full body game sprite of",
        "extra": "standing, {dir_phrase}, full body visible, feet visible",
        "size": (768, 768),
        "chain": "pixel-post + sprite-atlas",
    },
    "anim": {
        "framing": "full body game sprite of",
        "extra": "{action_phrase}, full body visible, feet visible",
        "size": (768, 768),
        "chain": "pixel-post --uniform + sprite-atlas godot-spriteframes",
    },
    "prop": {
        "framing": "game object sprite of",
        "extra": "resting on flat ground, three-quarter view",
        "size": (640, 640),
        "chain": "pixel-post",
    },
    "item": {
        "framing": "small game pickup icon of",
        "extra": "single object, centred, no ground",
        "size": (512, 512),
        "chain": "pixel-post --pivot center",
    },
    "icon": {
        "framing": "flat UI icon of",
        "extra": "single symbol, centred, bold simple silhouette, no background scene",
        "size": (512, 512),
        "chain": "pixel-post --pivot center",
    },
    "tile": {
        "framing": "seamless top-down ground texture of",
        "extra": "flat overhead view, even lighting, no distinct objects, "
                 "uniform texture filling the frame",
        "size": (512, 512),
        "chain": "tileset-forge --seamless --autotile blob47",
        "no_bg": True,
    },
    "iso-tile": {
        "framing": "isometric diamond ground tile of",
        "extra": "2:1 isometric projection, flat top surface, even lighting",
        "size": (512, 256),
        "chain": "iso-forge --ground",
    },
    "iso-block": {
        "framing": "isometric cube block of",
        "extra": "2:1 isometric projection, visible top left and right faces, "
                 "each face clearly different brightness",
        "size": (512, 512),
        "chain": "iso-forge --block",
    },
    "portrait": {
        "framing": "character portrait bust of",
        "extra": "head and shoulders, facing viewer, neutral expression",
        "size": (640, 640),
        "chain": "pixel-post",
    },
}

DIRECTIONS = [
    ("e", "facing right in profile"),
    ("se", "facing right and toward viewer, three-quarter view"),
    ("s", "facing viewer directly"),
    ("sw", "facing left and toward viewer, three-quarter view"),
    ("w", "facing left in profile"),
    ("nw", "facing left and away from viewer, back three-quarter view"),
    ("n", "facing directly away from viewer, seen from behind"),
    ("ne", "facing right and away from viewer, back three-quarter view"),
]

ACTIONS = {
    "idle": ["standing still, weight settled",
             "standing still, slight upward breath",
             "standing still, weight settled",
             "standing still, slight downward settle"],
    "walk": ["mid stride, left leg forward",
             "passing pose, legs together",
             "mid stride, right leg forward",
             "passing pose, legs together"],
    "run": ["running, left leg extended forward, leaning",
            "running, airborne between strides",
            "running, right leg extended forward, leaning",
            "running, airborne between strides"],
    "attack": ["winding up an attack, arm drawn back",
               "swinging forward, arm extended",
               "follow through, arm across body",
               "recovering to neutral stance"],
    "jump": ["crouching to jump", "launching upward, legs extended",
             "airborne at apex, legs tucked", "landing, knees bent"],
    "hurt": ["recoiling backward from a hit", "staggered, off balance"],
    "death": ["falling backward", "collapsing to the ground", "lying still"],
}


# ------------------------------------------------------------ art bible

def load_art_bible(start="."):
    """Find and parse art/ART_BIBLE.md — a fenced yaml block of simple keys."""
    for cand in (os.path.join(start, "art", "ART_BIBLE.md"),
                 os.path.join(start, "ART_BIBLE.md")):
        if os.path.exists(cand):
            txt = open(cand, encoding="utf-8").read()
            m = re.search(r"```ya?ml\s*(.*?)```", txt, re.S)
            body = m.group(1) if m else txt
            cfg = {}
            for line in body.splitlines():
                if ":" not in line or line.strip().startswith("#"):
                    continue
                k, v = line.split(":", 1)
                # Strip trailing inline comments, but not '#' inside hex colours.
                v = re.sub(r"\s+#.*$", "", v)
                cfg[k.strip()] = v.strip().strip('"').strip("'")
            cfg["_path"] = cand
            return cfg
    return {}


ART_BIBLE_TEMPLATE = '''# Art Bible

Single source of truth for this project's art. Every generator reads this.

```yaml
style: "{style}"
palette: {palette}
base_resolution: {res}
base_seed: {seed}
light_direction: {light}
negative: "{negative}"   # project-specific extras only; base negatives are always applied
```

## Conventions
- Pivot: bottom-center for characters, center for items and icons
- Light direction is fixed and never varies between assets
- All colours are quantised to the palette above in pixel-post
- Generation background is always {bg} for reliable cutout
'''


def derive_seed(base_seed, name):
    h = hashlib.sha256(name.encode("utf-8")).hexdigest()[:8]
    return (int(base_seed) + int(h, 16)) % (2 ** 31 - 1)


# ------------------------------------------------------------ prompts

def build_prompt(preset_key, desc, bible, dir_phrase="", action_phrase=""):
    p = PRESETS[preset_key]
    extra = p["extra"].format(dir_phrase=dir_phrase, action_phrase=action_phrase)
    parts = [f"{p['framing']} {desc}", extra]
    style = bible.get("style")
    if style:
        parts.append(style)
    if not p.get("no_bg"):
        parts.append(f"solid {BG} background, no shadow, centred")
    light = bible.get("light_direction")
    if light:
        parts.append(f"{light} lighting")
    return ", ".join(x for x in parts if x)


def build_negative(bible):
    """Base negatives plus any project extras, de-duplicated and order-stable."""
    terms, seen = [], set()
    for t in (NEGATIVE_BASE + ", " + bible.get("negative", "")).split(","):
        t = t.strip()
        if t and t.lower() not in seen:
            seen.add(t.lower())
            terms.append(t)
    return ", ".join(terms)


# ------------------------------------------------------------ workflow

DEFAULT_FLUX_WORKFLOW = {
    "1": {"class_type": "CheckpointLoaderSimple",
          "inputs": {"ckpt_name": "flux1-schnell.safetensors"}},
    "2": {"class_type": "CLIPTextEncode",
          "inputs": {"text": "POSITIVE", "clip": ["1", 1]}},
    "3": {"class_type": "CLIPTextEncode",
          "inputs": {"text": "NEGATIVE", "clip": ["1", 1]}},
    "4": {"class_type": "EmptyLatentImage",
          "inputs": {"width": 768, "height": 768, "batch_size": 1}},
    "5": {"class_type": "KSampler",
          "inputs": {"seed": 0, "steps": 20, "cfg": 1.0,
                     "sampler_name": "euler", "scheduler": "simple",
                     "denoise": 1.0, "model": ["1", 0],
                     "positive": ["2", 0], "negative": ["3", 0],
                     "latent_image": ["4", 0]}},
    "6": {"class_type": "VAEDecode",
          "inputs": {"samples": ["5", 0], "vae": ["1", 2]}},
    "7": {"class_type": "SaveImage",
          "inputs": {"filename_prefix": "asset", "images": ["6", 0]}},
}

SEED_KEYS = ("seed", "noise_seed")
PROMPT_NODES = ("CLIPTextEncode", "CLIPTextEncodeSDXL", "CLIPTextEncodeFlux")
LATENT_NODES = ("EmptyLatentImage", "EmptySD3LatentImage", "EmptyLatentImagePresets")


def detect_nodes(wf):
    """Find which node ids carry prompt / seed / latent / save."""
    found = {"prompt": [], "seed": [], "latent": [], "save": []}
    for nid, node in wf.items():
        ct = node.get("class_type", "")
        ins = node.get("inputs", {})
        if ct in PROMPT_NODES or ("text" in ins and "clip" in ins):
            found["prompt"].append(nid)
        if any(k in ins for k in SEED_KEYS):
            found["seed"].append(nid)
        if ct in LATENT_NODES or ("width" in ins and "height" in ins):
            found["latent"].append(nid)
        if ct.startswith("SaveImage") or "filename_prefix" in ins:
            found["save"].append(nid)
    for k in found:
        found[k].sort(key=lambda x: int(x) if x.isdigit() else 0)
    return found


def patch_workflow(wf, positive, negative, seed, width, height, prefix,
                   override=None):
    wf = copy.deepcopy(wf)
    f = detect_nodes(wf)
    if override:
        for k, v in override.items():
            f[k] = [v]

    if not f["prompt"]:
        raise SystemExit("no CLIPTextEncode-like node found; pass --map prompt=<id>")
    wf[f["prompt"][0]]["inputs"]["text"] = positive
    if len(f["prompt"]) > 1:
        wf[f["prompt"][1]]["inputs"]["text"] = negative

    for nid in f["seed"]:
        for k in SEED_KEYS:
            if k in wf[nid]["inputs"]:
                wf[nid]["inputs"][k] = int(seed)

    for nid in f["latent"]:
        wf[nid]["inputs"]["width"] = int(width)
        wf[nid]["inputs"]["height"] = int(height)

    for nid in f["save"]:
        wf[nid]["inputs"]["filename_prefix"] = prefix

    return wf


# ------------------------------------------------------------ comfy client

class Comfy:
    def __init__(self, host, port, timeout=600):
        self.base = f"http://{host}:{port}"
        self.timeout = timeout

    def _req(self, path, data=None):
        url = self.base + path
        body = json.dumps(data).encode() if data is not None else None
        req = urllib.request.Request(
            url, data=body,
            headers={"Content-Type": "application/json"} if body else {})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except urllib.error.URLError as e:
            raise SystemExit(f"cannot reach ComfyUI at {url}\n  {e}\n"
                             "  Is ComfyUI running? Try --host/--port, or "
                             "--dry-run --emit-workflow to load it manually.")

    def stats(self):
        return self._req("/system_stats")

    def object_info(self):
        return self._req("/object_info")

    def submit(self, wf):
        return self._req("/prompt", {"prompt": wf})["prompt_id"]

    def wait(self, pid, poll=1.5):
        deadline = time.time() + self.timeout
        while time.time() < deadline:
            h = self._req(f"/history/{pid}")
            if pid in h:
                return h[pid]
            time.sleep(poll)
        raise SystemExit(f"timed out after {self.timeout}s waiting for {pid}")

    @staticmethod
    def check_status(hist):
        """Raise with ComfyUI's own error text when the graph failed."""
        st = hist.get("status", {}) or {}
        sstr = str(st.get("status_str", "")).lower()
        msgs = st.get("messages") or []
        errors = []
        for m in msgs:
            if not (isinstance(m, (list, tuple)) and len(m) >= 2):
                continue
            kind, payload = m[0], m[1]
            if "error" not in str(kind).lower():
                continue
            if isinstance(payload, dict):
                bits = [str(payload.get(k)) for k in
                        ("node_type", "exception_type", "exception_message")
                        if payload.get(k)]
                if payload.get("node_id"):
                    bits.append(f'node {payload["node_id"]}')
                errors.append("  " + " | ".join(bits) if bits else "  " + str(payload))
            else:
                errors.append("  " + str(payload))
        if errors or sstr == "error":
            raise SystemExit(
                "ComfyUI failed to execute the workflow:\n"
                + ("\n".join(errors) if errors else f"  status: {sstr or 'error'}")
                + "\n\nFix the node above, or use a workflow exported from a\n"
                  "ComfyUI built-in template (Workflow -> Browse Templates,\n"
                  "then Workflow -> Export (API)).")

    def fetch_images(self, hist, out_dir, name):
        os.makedirs(out_dir, exist_ok=True)
        written = []
        outs = hist.get("outputs", {})
        for _, node_out in outs.items():
            for i, img in enumerate(node_out.get("images", [])):
                q = urllib.parse.urlencode({
                    "filename": img["filename"], "subfolder": img.get("subfolder", ""),
                    "type": img.get("type", "output")})
                with urllib.request.urlopen(f"{self.base}/view?{q}",
                                            timeout=60) as r:
                    data = r.read()
                suffix = "" if i == 0 else f"_{i}"
                p = os.path.join(out_dir, f"{name}{suffix}.png")
                with open(p, "wb") as fh:
                    fh.write(data)
                written.append(p)
        return written


# ------------------------------------------------------------ jobs

def _opts(info, node, key):
    """Available choices for a node input, e.g. installed checkpoint names."""
    spec = info.get(node, {}).get("input", {})
    for group in ("required", "optional"):
        val = (spec.get(group) or {}).get(key)
        if isinstance(val, list) and val and isinstance(val[0], list):
            return val[0]
    return []


def _sampler_profile(name):
    """Steps/cfg/sampler that suit the detected model family.

    Step count is not a preference here — it is architectural. Distilled models
    are trained for a fixed tiny number of steps and running more produces
    overcooked, waxy output. Base models need the full count.
    """
    n = name.lower()

    # FLUX.2 klein. "base" in the filename means the non-distilled variant.
    if "klein" in n or "flux-2" in n or "flux2" in n:
        if "base" in n:
            return {"steps": 24, "cfg": 4.0, "sampler": "euler",
                    "sched": "simple", "note": "FLUX.2 base"}
        return {"steps": 4, "cfg": 1.0, "sampler": "euler", "sched": "simple",
                "note": "FLUX.2 distilled — 4 steps is required, "
                        "more will look overcooked"}

    if "schnell" in n or "turbo" in n or "lightning" in n:
        return {"steps": 4, "cfg": 1.0, "sampler": "euler", "sched": "simple",
                "note": "distilled — 4 steps"}
    if "flux" in n:
        return {"steps": 20, "cfg": 3.5, "sampler": "euler", "sched": "simple",
                "note": "FLUX.1 dev"}
    if "xl" in n or "sdxl" in n:
        return {"steps": 25, "cfg": 7.0, "sampler": "dpmpp_2m",
                "sched": "karras", "note": "SDXL"}
    return {"steps": 20, "cfg": 7.0, "sampler": "euler", "sched": "normal",
            "note": "generic"}


def autowire(client, prefer=None):
    """Build an API workflow from the models actually installed on this ComfyUI."""
    info = client.object_info()

    ckpts = _opts(info, "CheckpointLoaderSimple", "ckpt_name")
    unets = _opts(info, "UNETLoader", "unet_name")
    clips = _opts(info, "DualCLIPLoader", "clip_name1")
    vaes = _opts(info, "VAELoader", "vae_name")

    def pick(names):
        if not names:
            return None
        if prefer:
            for n in names:
                if prefer.lower() in n.lower():
                    return n
        return names[0]

    if ckpts:
        ck = pick(ckpts)
        pr = _sampler_profile(ck)
        say(f"  using checkpoint: {ck}")
        say(f"  profile: {pr['steps']} steps, cfg {pr['cfg']}, "
            f"{pr['sampler']}/{pr['sched']}  [{pr['note']}]")
        wf = {
            "1": {"class_type": "CheckpointLoaderSimple",
                  "inputs": {"ckpt_name": ck}},
            "2": {"class_type": "CLIPTextEncode",
                  "inputs": {"text": "POSITIVE", "clip": ["1", 1]}},
            "3": {"class_type": "CLIPTextEncode",
                  "inputs": {"text": "NEGATIVE", "clip": ["1", 1]}},
            "4": {"class_type": "EmptyLatentImage",
                  "inputs": {"width": 768, "height": 768, "batch_size": 1}},
            "5": {"class_type": "KSampler",
                  "inputs": {"seed": 0, "steps": pr["steps"], "cfg": pr["cfg"],
                             "sampler_name": pr["sampler"],
                             "scheduler": pr["sched"], "denoise": 1.0,
                             "model": ["1", 0], "positive": ["2", 0],
                             "negative": ["3", 0], "latent_image": ["4", 0]}},
            "6": {"class_type": "VAEDecode",
                  "inputs": {"samples": ["5", 0], "vae": ["1", 2]}},
            "7": {"class_type": "SaveImage",
                  "inputs": {"filename_prefix": "asset", "images": ["6", 0]}},
        }
        return wf, ck

    if unets and clips and vaes:
        un, va = pick(unets), vaes[0]
        pr = _sampler_profile(un)

        # Pick the encoder type the install actually offers, matched to the model.
        is_flux2 = any(k in un.lower() for k in ("klein", "flux-2", "flux2"))
        want = "flux2" if is_flux2 else "flux"

        dual_types = _opts(info, "DualCLIPLoader", "type")
        single_types = _opts(info, "CLIPLoader", "type")

        # FLUX.2 uses ONE text encoder. If DualCLIPLoader cannot express this
        # architecture, prefer the single CLIPLoader rather than mis-wiring.
        use_single = False
        if want not in dual_types:
            if want in single_types:
                use_single = True
                ctype = want
            else:
                raise SystemExit(
                    f"This install cannot be wired automatically for {un}.\n\n"
                    f"  wanted encoder type : {want}\n"
                    f"  DualCLIPLoader types: {dual_types or 'none'}\n"
                    f"  CLIPLoader types    : {single_types or 'none'}\n\n"
                    "Run --probe and share the output, or use a ComfyUI built-in\n"
                    "template: Workflow -> Browse Templates, pick the one for your\n"
                    "model, then Workflow -> Export (API) and pass --workflow.")
        else:
            ctype = want

        # FLUX.2 uses one Qwen encoder; FLUX.1 pairs T5 with clip_l.
        if want == "flux2":
            c1 = next((c for c in clips if "qwen" in c.lower()), clips[0])
            c2 = c1
        else:
            c1 = next((c for c in clips if "t5" in c.lower()), clips[0])
            c2 = next((c for c in clips if "clip_l" in c.lower()), clips[-1])

        say(f"  using diffusion model: {un}")
        say(f"  clip: {c1}" + (f" + {c2}" if not use_single and c2 != c1
                               else " (single encoder)"))
        say(f"  vae: {va}   encoder type: {ctype}"
            + ("  via CLIPLoader" if use_single else "  via DualCLIPLoader"))
        say(f"  profile: {pr['steps']} steps, cfg {pr['cfg']}, "
            f"{pr['sampler']}/{pr['sched']}  [{pr['note']}]")
        if "overcooked" in pr["note"]:
            say("  (do not raise the step count on a distilled model)")
        wf = {
            "1": {"class_type": "UNETLoader",
                  "inputs": {"unet_name": un, "weight_dtype": "default"}},
            "2": ({"class_type": "CLIPLoader",
                   "inputs": {"clip_name": c1, "type": ctype}} if use_single
                  else {"class_type": "DualCLIPLoader",
                        "inputs": {"clip_name1": c1, "clip_name2": c2,
                                   "type": ctype}}),
            "3": {"class_type": "VAELoader", "inputs": {"vae_name": va}},
            "4": {"class_type": "CLIPTextEncode",
                  "inputs": {"text": "POSITIVE", "clip": ["2", 0]}},
            "5": {"class_type": "CLIPTextEncode",
                  "inputs": {"text": "NEGATIVE", "clip": ["2", 0]}},
            "6": {"class_type": "EmptySD3LatentImage",
                  "inputs": {"width": 768, "height": 768, "batch_size": 1}},
            "7": {"class_type": "KSampler",
                  "inputs": {"seed": 0, "steps": pr["steps"], "cfg": pr["cfg"],
                             "sampler_name": pr["sampler"],
                             "scheduler": pr["sched"], "denoise": 1.0,
                             "model": ["1", 0], "positive": ["4", 0],
                             "negative": ["5", 0], "latent_image": ["6", 0]}},
            "8": {"class_type": "VAEDecode",
                  "inputs": {"samples": ["7", 0], "vae": ["3", 0]}},
            "9": {"class_type": "SaveImage",
                  "inputs": {"filename_prefix": "asset", "images": ["8", 0]}},
        }
        return wf, un

    raise SystemExit(
        "No usable models found on this ComfyUI install.\n\n"
        "Checked CheckpointLoaderSimple, UNETLoader, DualCLIPLoader, VAELoader "
        "and all came back empty.\n\n"
        "Download a model into ComfyUI's models/checkpoints/ folder. Good\n"
        "starting points for game sprites on Apple Silicon:\n"
        "  - FLUX.1 schnell (fp8)  — fast, 4-8 steps, permissive licence\n"
        "  - SDXL base 1.0         — widely supported, lots of LoRAs\n"
        "Then restart ComfyUI and run --autowire again.")


def load_workflow(path):
    """Read a ComfyUI API-format workflow, failing with useful advice."""
    path = os.path.expanduser(path)
    if not os.path.exists(path):
        msg = [f"workflow not found: {path}", ""]
        folder = os.path.dirname(path) or "."
        try:
            near = sorted(f for f in os.listdir(folder) if f.endswith(".json"))
        except OSError:
            near = []
        if near:
            msg.append(f"JSON files in {folder}:")
            msg += [f"  {f}" for f in near[:12]]
            if len(near) > 12:
                msg.append(f"  ... and {len(near) - 12} more")
        else:
            msg.append(f"no .json files in {folder}")
        msg += ["",
                "Export one from ComfyUI: Workflow -> Export (API).",
                "The plain 'Export' produces UI format, which will not work.",
                "",
                "Or omit --workflow to use the built-in FLUX template."]
        raise SystemExit("\n".join(msg))

    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except json.JSONDecodeError as e:
        raise SystemExit(f"{path} is not valid JSON (line {e.lineno}): {e.msg}")

    if not isinstance(doc, dict):
        raise SystemExit(f"{path}: expected a JSON object at the top level")

    # ComfyUI sometimes wraps the graph as {"prompt": {...}}.
    if "prompt" in doc and isinstance(doc["prompt"], dict):
        doc = doc["prompt"]

    # UI-format exports have a "nodes" array; API format is keyed by node id.
    if isinstance(doc.get("nodes"), list):
        raise SystemExit(
            f"{path} is a UI-format workflow, not API format.\n\n"
            "In ComfyUI: Workflow -> Export (API)   (not plain 'Export').\n"
            "The API export is keyed by node id and has a 'class_type' per node.")

    if not any(isinstance(v, dict) and "class_type" in v for v in doc.values()):
        raise SystemExit(
            f"{path} does not look like a ComfyUI API workflow.\n"
            "Expected node objects each carrying a 'class_type'.\n"
            "Re-export with: Workflow -> Export (API)")

    return doc


MODEL_KEYS = ("ckpt_name", "unet_name", "vae_name", "clip_name",
              "clip_name1", "clip_name2", "lora_name")


def doctor(client, wf):
    """Check the install and the workflow before spending GPU time."""
    ok = True
    print("== connection ==")
    st = client.stats()
    dev = (st.get("devices") or [{}])[0]
    print(f"  reachable at {client.base}")
    print(f"  comfyui {st.get('system', {}).get('comfyui_version', '?')}  "
          f"python {st.get('system', {}).get('python_version', '?').split()[0]}")
    if dev:
        free = dev.get("vram_free")
        total = dev.get("vram_total")
        if free and total:
            print(f"  device  {dev.get('name', '?')}  "
                  f"vram {free // 2**20}MB free / {total // 2**20}MB")

    print("\n== workflow nodes ==")
    f = detect_nodes(wf)
    for k, v in f.items():
        mark = "ok  " if v else "MISS"
        print(f"  {mark} {k:8} -> {v or 'none found'}")
    if not f["prompt"]:
        print("  prompt node is required; pass --map prompt=<node_id>")
        ok = False
    if not f["seed"]:
        print("  no seed node found -> every generation will be identical")
        ok = False

    print("\n== node types installed ==")
    info = client.object_info()
    for nid, node in sorted(wf.items(), key=lambda x: x[0]):
        ct = node.get("class_type", "")
        if ct and ct not in info:
            print(f"  MISS {ct} (node {nid}) — custom node not installed")
            ok = False
    if ok:
        print(f"  ok   all {len({n.get('class_type') for n in wf.values()})} "
              "node types present")

    print("\n== model files referenced ==")
    checked = 0
    for nid, node in sorted(wf.items(), key=lambda x: x[0]):
        ct = node.get("class_type", "")
        spec = info.get(ct, {}).get("input", {})
        avail = {}
        for group in ("required", "optional"):
            for key, val in (spec.get(group) or {}).items():
                if isinstance(val, list) and val and isinstance(val[0], list):
                    avail[key] = val[0]
        for key, val in node.get("inputs", {}).items():
            if key not in MODEL_KEYS or not isinstance(val, str):
                continue
            checked += 1
            names = avail.get(key)
            if names is None:
                print(f"  ?    {key}={val} (node {nid}) — could not verify")
            elif val in names:
                print(f"  ok   {key}={val}")
            else:
                print(f"  MISS {key}={val} (node {nid}) — not on this install")
                sample = ", ".join(names[:3]) if names else "none installed"
                print(f"       available: {sample}")
                ok = False
    if not checked:
        print("  (no model filenames in this workflow)")

    print("\n" + ("PASS — safe to generate" if ok else
                   "FAIL — fix the items above before generating"))
    return ok


def build_jobs(args, bible):
    """Expand the request into a list of (name, prompt_kwargs) generations."""
    jobs = []
    if args.batch:
        for line in open(args.batch, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "|" in line:
                nm, dsc = (x.strip() for x in line.split("|", 1))
            else:
                nm, dsc = re.sub(r"\W+", "_", line.lower())[:40], line
            jobs.append((nm, {"desc": dsc}))
        return jobs

    if args.preset == "character-8dir":
        for d, phrase in DIRECTIONS:
            jobs.append((f"{args.name}_{d}",
                         {"desc": args.desc, "dir_phrase": phrase}))
        return jobs

    if args.preset == "anim":
        phrases = ACTIONS.get(args.action)
        if not phrases:
            raise SystemExit(f"unknown --action {args.action}. "
                             f"choose from: {', '.join(ACTIONS)}")
        n = args.frames or len(phrases)
        for i in range(n):
            jobs.append((f"{args.name}_{args.action}_{i:02d}",
                         {"desc": args.desc,
                          "action_phrase": phrases[i % len(phrases)]}))
        return jobs

    for i in range(args.variants):
        nm = args.name if args.variants == 1 else f"{args.name}_v{i}"
        jobs.append((nm, {"desc": args.desc}))
    return jobs


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--preset", choices=list(PRESETS), default="character")
    ap.add_argument("--name", default="asset")
    ap.add_argument("--desc", default="", help="what the asset depicts")
    ap.add_argument("--batch", help="file of 'name | description' lines")
    ap.add_argument("--action", default="walk", help=f"for --preset anim: "
                    f"{', '.join(ACTIONS)}")
    ap.add_argument("--frames", type=int, default=0)
    ap.add_argument("--variants", type=int, default=1)
    ap.add_argument("-o", "--out", default="art/generated")
    ap.add_argument("--workflow", help="your exported ComfyUI API workflow JSON")
    ap.add_argument("--map", dest="node_map", default="",
                    help="override detection, e.g. 'prompt=6,seed=25,latent=5'")
    ap.add_argument("--size", help="WxH override, e.g. 768x768")
    ap.add_argument("--seed", type=int, help="override the derived seed")
    ap.add_argument("--host", default=os.environ.get("COMFYUI_HOST", "127.0.0.1"))
    ap.add_argument("--port", default=os.environ.get("COMFYUI_PORT", "8188"))
    ap.add_argument("--dry-run", action="store_true",
                    help="print prompts and seeds, generate nothing")
    ap.add_argument("--emit-workflow", help="write the patched workflow JSON here")
    ap.add_argument("--probe", action="store_true",
                    help="print the loader nodes and options this ComfyUI offers")
    ap.add_argument("--version", action="store_true",
                    help="print the installed pack version and exit")
    ap.add_argument("--autowire", action="store_true",
                    help="build a workflow from the models installed on your "
                         "ComfyUI, save it, and preflight it")
    ap.add_argument("--prefer", default="",
                    help="with --autowire, prefer models matching this substring")
    ap.add_argument("--doctor", action="store_true",
                    help="check ComfyUI connection, nodes and model files")
    ap.add_argument("--inspect", action="store_true",
                    help="show which workflow nodes were detected, then exit")
    ap.add_argument("--init-bible", action="store_true",
                    help="write art/ART_BIBLE.md and exit")
    ap.add_argument("--style", default="", help="style string when no Art Bible")
    ap.add_argument("--timeout", type=int, default=600)
    args = ap.parse_args()

    if args.version:
        say(f"ai-gen {__version__}")
        say(f"  running: {os.path.abspath(__file__)}")
        for up in (os.path.join(os.path.dirname(__file__), "..", "..", "..",
                                "VERSION"),
                   os.path.join(os.path.dirname(__file__), "..", "..",
                                "VERSION")):
            if os.path.exists(up):
                say(f"  pack VERSION file: {open(up).read().strip()}")
                break
        say()
        say("If this is older than the zip you downloaded, re-run setup:")
        say("  cd <unzipped pack> && ./setup.sh      (macOS/Linux)")
        say("  cd <unzipped pack> && setup.bat       (Windows)")
        return
    bible = load_art_bible()

    if args.init_bible:
        os.makedirs("art", exist_ok=True)
        with open("art/ART_BIBLE.md", "w", encoding="utf-8") as f:
            f.write(ART_BIBLE_TEMPLATE.format(
                style=args.style or "flat pixel art, chunky readable shapes",
                palette="sweetie16", res=48,
                seed=args.seed or 20260816, light="top-left",
                negative="", bg=BG))
        print("wrote art/ART_BIBLE.md — edit it, then generate. "
              "Every asset from now on locks to it.")
        return

    if args.style:
        bible["style"] = args.style

    wf_src = DEFAULT_FLUX_WORKFLOW
    if args.workflow:
        wf_src = load_workflow(args.workflow)

    if args.probe:
        client = Comfy(args.host, args.port, args.timeout)
        info = client.object_info()
        say(f"ComfyUI at {client.base}")
        say(f"total node types: {len(info)}")
        say()
        interesting = ["CheckpointLoaderSimple", "UNETLoader", "DiffusionModelLoader",
                       "CLIPLoader", "DualCLIPLoader", "TripleCLIPLoader",
                       "QwenImageTextEncode", "VAELoader", "EmptyLatentImage",
                       "EmptySD3LatentImage", "KSampler", "SamplerCustomAdvanced",
                       "ModelSamplingFlux", "CLIPTextEncode", "SaveImage"]
        for node in interesting:
            if node not in info:
                say(f"  --  {node}: NOT INSTALLED")
                continue
            spec = info[node].get("input", {})
            say(f"  ok  {node}")
            for group in ("required", "optional"):
                for key, val in (spec.get(group) or {}).items():
                    if isinstance(val, list) and val and isinstance(val[0], list):
                        opts = val[0]
                        if not opts:
                            say(f"        {key}: (none installed)")
                            continue
                        # Never truncate architecture enums — the whole point of
                        # probing is to see whether a specific type is supported.
                        cap = len(opts) if key in ("type", "weight_dtype",
                                                   "scheduler") else 14
                        shown = ", ".join(map(str, opts[:cap]))
                        more = (f"  (+{len(opts) - cap} more)"
                                if len(opts) > cap else "")
                        say(f"        {key}: [{shown}]{more}")
        say()
        say("Paste this output if the wiring needs adjusting.")
        return

    if args.autowire:
        client = Comfy(args.host, args.port, args.timeout)
        say("== detecting installed models ==")
        wf, chosen = autowire(client, args.prefer or None)
        out = args.emit_workflow or os.path.abspath("comfy_workflow_auto.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(wf, f, indent=2)
        say(f"\nwrote {out}")
        say()
        ok = doctor(client, wf)
        if ok:
            say()
            say("Generate your first asset with:")
            say(f'  --workflow "{out}" --preset item --name potion \\')
            say('      --desc "red healing potion in a glass vial"')
        sys.exit(0 if ok else 1)

    if args.doctor:
        sys.exit(0 if doctor(Comfy(args.host, args.port, args.timeout), wf_src)
                 else 1)

    if args.inspect:
        f = detect_nodes(wf_src)
        print(f"workflow: {args.workflow or '(built-in FLUX template)'}")
        for k, v in f.items():
            print(f"  {k:8} -> nodes {v or 'NONE FOUND'}")
        if not f["prompt"]:
            print("\nno prompt node detected; pass --map prompt=<node_id>")
        return

    override = {}
    if args.node_map:
        for pair in args.node_map.split(","):
            k, v = pair.split("=")
            override[k.strip()] = v.strip()

    w, h = PRESETS[args.preset]["size"]
    if args.size:
        w, h = (int(v) for v in args.size.lower().split("x"))

    base_seed = args.seed if args.seed is not None else int(
        bible.get("base_seed", 20260816))
    negative = build_negative(bible)
    jobs = build_jobs(args, bible)

    if args.preset == "character-8dir":
        print("NOTE: diffusion will not hold a character design across 8 angles "
              "reliably.\n      If it drifts, model once in Blender and render "
              "8 orthographic views.\n", file=sys.stderr)
    if args.preset == "anim" and len(jobs) > 4:
        print("NOTE: independently generated frames rarely animate cleanly past "
              "~4.\n      Consider generating one base pose and deriving frames, "
              "or use ControlNet poses.\n", file=sys.stderr)

    print(f"preset={args.preset}  jobs={len(jobs)}  size={w}x{h}  "
          f"base_seed={base_seed}")
    if bible.get("_path"):
        print(f"art bible: {bible['_path']}  style=\"{bible.get('style','')}\"")
    else:
        print("art bible: NONE — run --init-bible to lock a style for the project")
    print()

    client = None if args.dry_run else Comfy(args.host, args.port, args.timeout)
    emitted = False

    for nm, kw in jobs:
        pos = build_prompt(args.preset, kw["desc"], bible,
                           kw.get("dir_phrase", ""), kw.get("action_phrase", ""))
        seed = args.seed if (args.seed is not None and len(jobs) == 1) \
            else derive_seed(base_seed, nm)
        wf = patch_workflow(wf_src, pos, negative, seed, w, h, nm, override)

        if args.emit_workflow and not emitted:
            with open(args.emit_workflow, "w", encoding="utf-8") as f:
                json.dump(wf, f, indent=2)
            print(f"wrote patched workflow -> {args.emit_workflow}\n")
            emitted = True

        if args.dry_run:
            print(f"[{nm}]  seed={seed}")
            print(f"  + {pos}")
            print(f"  - {negative}\n")
            continue

        pid = client.submit(wf)
        hist = client.wait(pid)
        client.check_status(hist)
        files = client.fetch_images(hist, args.out, nm)
        if not files:
            raise SystemExit(
                f"[{nm}] the graph ran but returned no images.\n"
                "  The workflow has no SaveImage node, or it is muted/bypassed.\n"
                "  Check with: --inspect")
        print(f"[{nm}]  seed={seed}  -> {', '.join(files)}")

    print(f"\nnext: {PRESETS[args.preset]['chain']}")
    if args.dry_run:
        print("(dry run — nothing was generated)")


if __name__ == "__main__":
    main()
