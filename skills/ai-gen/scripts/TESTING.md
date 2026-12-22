# Testing ai-gen

Six stages, cheapest first. Each isolates one failure surface.

## Stage 0 — prompts only, no ComfyUI
```bash
python ai_gen.py --preset character --name hero --desc "andean girl" --dry-run
```
Prints prompt + seed. Confirms the Art Bible loaded and the style suffix is applied.

## Stage 1 — is ComfyUI up?
```bash
curl -s http://127.0.0.1:8188/system_stats
```
Nothing back → ComfyUI isn't running or is on another port. In Stability Matrix,
check the package's launch args for `--port`.

## Stage 2 — does your workflow work by hand?
In the ComfyUI web UI, run your workflow once with Queue Prompt. If it fails
there, no tooling will fix it. Then: Workflow → Export **(API)**. The plain
"Export" format will NOT work — it must be API format.

## Stage 3 — preflight
```bash
python ai_gen.py --workflow ~/flux_api.json --doctor
```
Checks connection, VRAM, node detection, custom nodes installed, and that every
model filename in the workflow actually exists on your install. That last check
catches the most common real failure. Must print `PASS`.

## Stage 4 — is the patching right? (still no GPU spend)
```bash
python ai_gen.py --workflow ~/flux_api.json --preset item \
    --name potion --desc "red healing potion" --dry-run --emit-workflow test.json
```
Load `test.json` in ComfyUI and Queue Prompt. If it renders, patching is correct
and any remaining problem is the HTTP client, not the prompt.

## Stage 5 — one real generation
```bash
python ai_gen.py --workflow ~/flux_api.json --preset item \
    --name potion --desc "red healing potion in a glass vial" -o art/generated/
```
Expect one PNG named `potion.png`. Check it has a flat magenta background —
if the model added a shadow or gradient, strengthen the negative prompt before
generating a whole set.

## Stage 6 — the whole chain
See PIPELINE.md. Generate 3 items, run pixel-post, pack an atlas, open the
`.tres` in Godot.

---

## Offline test with the mock server

`mock_comfy.py` implements the same endpoint contracts (`/system_stats`,
`/object_info`, `/prompt`, `/history/<id>`, `/view`). Use it to verify the tool
without a GPU:

```bash
python mock_comfy.py &            # listens on 127.0.0.1:8199
python ai_gen.py --workflow my_flux.json --doctor --port 8199
python ai_gen.py --workflow my_flux.json --preset item \
    --name potion --desc "test" --port 8199 -o /tmp/gen/
```
It returns flat magenta 64×64 images, so downstream `pixel-post` will correctly
cut everything away and report `colors=0`. That is the expected result and
proves the cutout stage works.

## Common failures

| Symptom | Cause |
|---|---|
| `cannot reach ComfyUI` | not running, wrong port, or bound to a different interface |
| `no CLIPTextEncode-like node found` | exported in UI format, not API format |
| doctor: `MISS <node type>` | custom node not installed; install via ComfyUI Manager |
| doctor: `MISS ckpt_name=...` | model filename in workflow doesn't match your files |
| Images generate but all look identical | no seed node detected — check `--doctor` |
| `no images returned` | workflow has no SaveImage node, or it's muted |
| Subject has a shadow/gradient bg | strengthen negatives before batch generating |
