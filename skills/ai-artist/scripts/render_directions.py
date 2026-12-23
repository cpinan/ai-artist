"""Blender: render a 3D model as 2D sprite frames from N directions, with one shared framing.

  blender -b --factory-startup --python-exit-code 1 --python render_directions.py -- model.glb \
      --out art/generated/hero --name hero --size 128 --dirs 8 --elevation 30 [--action Walk --frames 8]

Writes <name>_<action>_<dir>_<nn>.png (transparent) and <name>_<action>.json with the pivot.
Direction 0 is the model's front, toward the camera; the rest turn clockwise seen from above.
--ppu 64 fixes the scale at 64 pixels per metre and picks the canvas size itself: use it for
tiles and buildings that must match each other. Elevation 30 gives the 2:1 isometric look, 0 a side view, 90 top-down.
"""
import argparse, json, math, re, sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

p = argparse.ArgumentParser()
p.add_argument("model", type=Path)
p.add_argument("--out", type=Path)
p.add_argument("--name")
p.add_argument("--size", type=int, default=128)
p.add_argument("--ppu", type=float, help="pixels per metre; overrides --size")
p.add_argument("--dirs", type=int, default=8)
p.add_argument("--start", type=float, default=0, help="turn of direction 0 in degrees; 45 with --dirs 4 gives isometric views")
p.add_argument("--elevation", type=float, default=30)
p.add_argument("--action", help="animation clip, or several as Idle:6,Walk:8 (frames each) with one shared framing; leave out for a still")
p.add_argument("--anims", type=Path, help="another model file whose clips are used, when both have the same skeleton")
p.add_argument("--hide", default="", help="meshes to leave out, as regular expression")
p.add_argument("--list", action="store_true", help="print meshes and clips, then stop")
p.add_argument("--frames", type=int, default=8)
p.add_argument("--margin", type=float, default=1.06)
p.add_argument("--engine", choices=["eevee", "workbench"], default="eevee")
a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
if not a.model.exists():
    sys.exit(f"no such file: {a.model}")

name = a.name or a.model.stem
if a.model.suffix.lower() == ".blend":
    bpy.ops.wm.open_mainfile(filepath=str(a.model.resolve()))
    for o in [o for o in bpy.data.objects if o.type in {"CAMERA", "LIGHT"}]:
        bpy.data.objects.remove(o)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if a.model.suffix.lower() in {".glb", ".gltf"}:
        bpy.ops.import_scene.gltf(filepath=str(a.model.resolve()))
    elif a.model.suffix.lower() == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(a.model.resolve()))
    else:
        sys.exit("use .glb, .gltf, .fbx or .blend")
scene = bpy.context.scene
if a.anims:                                          # keep only the clips of the second file
    if not a.anims.exists():
        sys.exit(f"no such file: {a.anims}")
    mine, own = set(bpy.data.objects), set(bpy.data.actions)
    path = str(a.anims.resolve())
    bpy.ops.import_scene.gltf(filepath=path) if a.anims.suffix.lower() in {".glb", ".gltf"} else bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in mine]
    bones = [{b.name for o in group if o.type == "ARMATURE" for b in o.data.bones} for group in (mine, new)]
    both = len(bones[0] & bones[1])
    if not bones[1] or both < 0.8 * len(bones[1]):
        sys.exit(f"the skeletons differ: {both} of {len(bones[1])} bones of {a.anims.name} are in {a.model.name}")
    for x in own:
        bpy.data.actions.remove(x)
    for o in new:
        bpy.data.objects.remove(o)
meshes = [o for o in scene.objects if o.type == "MESH" and not o.hide_render]
shapes = {b.custom_shape for o in scene.objects if o.type == "ARMATURE" for b in o.pose.bones if b.custom_shape}
for o in [o for o in meshes if o in shapes or a.hide and re.search(a.hide, o.name)]:   # bone gizmos and unwanted parts
    o.hide_render = True
    meshes.remove(o)
for m in bpy.data.materials:                         # some old FBX files say alpha 0 for solid materials
    for n in m.node_tree.nodes if m.node_tree else []:
        if n.type == "BSDF_PRINCIPLED" and not n.inputs["Alpha"].is_linked and n.inputs["Alpha"].default_value == 0:
            n.inputs["Alpha"].default_value = 1
        if n.type == "BSDF_PRINCIPLED" and not n.inputs["Base Color"].is_linked and min(n.inputs["Base Color"].default_value[:3]) > 0.79:
            stem = re.sub(r"\.\d+$", "", m.name).lower()   # plain white: the pack may keep the texture beside the model
            near = [f for d in (a.model.parent, a.model.parent.parent) for f in sorted(d.glob("*.png")) + sorted(d.glob("*/*.png")) if f.stem.lower() in (stem, stem + "_texture", stem.removesuffix("_texture"))]
            if near:
                t = m.node_tree.nodes.new("ShaderNodeTexImage")
                t.image = bpy.data.images.load(str(near[0].resolve()))
                m.node_tree.links.new(t.outputs["Color"], n.inputs["Base Color"])
if a.list:
    print("MESHES", ", ".join(sorted(o.name for o in meshes)))
    print("CLIPS", ", ".join(sorted(f"{x.name.rsplit('|', 1)[-1]} ({(x.frame_range[1] - x.frame_range[0]) / scene.render.fps:.1f}s)" for x in bpy.data.actions)))
    zs = [(o.matrix_world @ Vector(c)).z for o in meshes for c in o.bound_box]
    print(f"HEIGHT {max(zs) - min(zs):.4f}")
    sys.exit(0)
if not a.out:
    sys.exit("--out is missing")
if not meshes:
    sys.exit("the model has no visible mesh")

rigs = [o for o in scene.objects if o.type == "ARMATURE"] or [o for o in scene.objects if o.animation_data]
clips = []                                           # (clip name, action or None, sample times, seconds)
for spec in a.action.split(",") if a.action else []:
    want, _, n = spec.partition(":")
    n = int(n or a.frames)
    act = bpy.data.actions.get(want) or next((x for x in bpy.data.actions if x.name.rsplit("|", 1)[-1] == want), None)
    if not act:
        sys.exit(f"no action '{want}'. Found: {sorted(x.name.rsplit('|', 1)[-1] for x in bpy.data.actions)}")
    s, e = act.frame_range
    # the last frame of a loop repeats the first, so it is left out; a one-shot clip must show its end
    once = re.search(r"death|die|attack|hit|jump|punch|kick|shoot|throw|chop|slice|stab|spawn|roll|dodge|cast|pickup|interact", want, re.I)
    clips.append((want.lower().replace(" ", "_"), act, [s + (e - s) * k / max(1, n - 1 if once else n) for k in range(n)], (e - s) / scene.render.fps, not once))
clips = clips or [("still", None, [float(scene.frame_current)], 0, False)]


def play(act):
    for o in rigs if act else []:
        ad = o.animation_data or o.animation_data_create()
        for t in ad.nla_tracks:
            t.mute = True
        if o.type == "ARMATURE":                     # a clip that skips a bone must not keep the last clip's pose
            for b in o.pose.bones:
                b.matrix_basis.identity()
        ad.action = act
        if hasattr(ad, "action_slot") and ad.action_slot is None and ad.action_suitable_slots:
            ad.action_slot = ad.action_suitable_slots[0]


def go(t):
    scene.frame_set(int(t), subframe=t - int(t))


pts = []
for _, act, times, _, _ in clips:
    play(act)
    for t in times:
        go(t)
        dg = bpy.context.evaluated_depsgraph_get()
        for o in meshes:
            ev = o.evaluated_get(dg)
            pts += [ev.matrix_world @ Vector(c) for c in ev.bound_box]
lo = Vector(min(v[i] for v in pts) for i in range(3))
hi = Vector(max(v[i] for v in pts) for i in range(3))
# turn around the model origin: that is the pivot, so feet do not slide between directions
el = math.radians(a.elevation)
r = max(math.hypot(v.x, v.y) for v in pts)
up_top, up_bot = hi.z * math.cos(el) + r * math.sin(el), lo.z * math.cos(el) - r * math.sin(el)
span = max(2 * r, up_top - up_bot, 1e-6) * a.margin
mid = (up_top + up_bot) / 2
if a.ppu:
    a.size = math.ceil(span * a.ppu / 16) * 16
    if a.size > 4096:
        sys.exit(f"canvas would be {a.size}px; lower --ppu")
    span = a.size / a.ppu

cam = bpy.data.objects.new("dir_cam", bpy.data.cameras.new("dir_cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.type, cam.data.ortho_scale = "ORTHO", span
dist = 4 * span + r + abs(hi.z) + abs(lo.z)
cam.data.clip_start, cam.data.clip_end = dist / 1000, dist * 3
rot = Matrix.Rotation(math.pi / 2 - el, 4, "X")
cam_local = Matrix.Translation(Vector((0, -math.cos(el), math.sin(el))) * dist) @ rot @ Matrix.Translation((0, mid, 0))
pivot = [0.5, 0.5 + mid / span]                      # 0..1 from the top-left corner

lights = []
for energy, x, z in ((3.0, 50, -35), (1.0, 60, 120)):
    o = bpy.data.objects.new("dir_sun", bpy.data.lights.new("dir_sun", "SUN"))
    o.data.energy = energy
    scene.collection.objects.link(o)
    lights.append((o, Matrix.Rotation(math.radians(z), 4, "Z") @ Matrix.Rotation(math.radians(x), 4, "X")))
if not scene.world:
    scene.world = bpy.data.worlds.new("w")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value, bg.inputs[1].default_value = (1, 1, 1, 1), 0.35

R = scene.render
engines = [i.identifier for i in R.bl_rna.properties["engine"].enum_items]
R.engine = "BLENDER_WORKBENCH" if a.engine == "workbench" else next(
    (x for x in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if x in engines), "BLENDER_WORKBENCH")
R.resolution_x = R.resolution_y = a.size
R.resolution_percentage, R.film_transparent = 100, True
R.image_settings.file_format, R.image_settings.color_mode = "PNG", "RGBA"
scene.view_settings.view_transform = "Standard"      # keeps palette colours close to the source

todo = [(act, t, d, a.out / f"{name}_{clip}_{d}_{i:02d}.png") for clip, act, times, _, _ in clips for d in range(a.dirs) for i, t in enumerate(times)]
metas = [a.out / f"{name}_{c[0]}.json" for c in clips]
if any(f.exists() for *_, f in todo) or any(m.exists() for m in metas):
    sys.exit(f"{a.out} already has {name} files; choose a new folder")
a.out.mkdir(parents=True, exist_ok=True)
now = None
for act, t, d, f in todo:
    if act is not now:
        play(act)
        now = act
    turn = Matrix.Rotation(math.radians(a.start) + math.tau * d / a.dirs, 4, "Z")
    cam.matrix_world = turn @ cam_local
    for o, m in lights:                              # light stays fixed on screen
        o.matrix_world = turn @ m
    go(t)
    R.filepath = str(f.resolve())
    bpy.ops.render.render(write_still=True)
for (clip, _, times, secs, loop), m in zip(clips, metas):
    m.write_text(json.dumps({"name": name, "clip": clip, "directions": a.dirs, "frames": len(times), "size": a.size, "elevation": a.elevation,
                             "pivot": [round(v, 4) for v in pivot], "seconds": round(secs, 3), "loop": loop, "source": a.model.name}, indent=2) + "\n")
print(f"OK {len(todo)} frames in {a.out}, pivot {pivot[0]:.3f},{pivot[1]:.3f}")
