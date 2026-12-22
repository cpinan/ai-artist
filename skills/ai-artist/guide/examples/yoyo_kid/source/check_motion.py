"""Opens the finished .glb again and measures it: feet on the ground, no sliding, closed loops.

    blender -b --factory-startup --python-exit-code 1 --python check_motion.py -- yoyo_kid.glb 0.5"""
import sys

import bpy

f, speed = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = 30
bpy.ops.import_scene.gltf(filepath=f)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
mesh = next(o for o in bpy.data.objects if o.type == "MESH" and o.vertex_groups)
names = [g.name for g in mesh.vertex_groups]
part = [names[v.groups[0].group] for v in mesh.data.vertices]
assert all(len(v.groups) == 1 for v in mesh.data.vertices), "a point follows two bones"
for tr in arm.animation_data.nla_tracks:
    tr.mute = True
bad = 0
for a in sorted(bpy.data.actions, key=lambda x: x.name):
    arm.animation_data.action = a
    arm.animation_data.action_slot = a.slots[0]
    lo, hi = (round(x) for x in a.frame_range)
    seq = []
    for k in range(lo, hi + 1):
        bpy.context.scene.frame_set(k)
        e = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        seq.append([e.matrix_world @ v.co for v in e.data.vertices])
    loop = max((p - q).length for p, q in zip(seq[0], seq[-1]))
    low = min(p.z for s in seq for p in s)
    moved = max((p - q).length for s in seq for p, q in zip(seq[0], s))
    slide = 0
    for foot in ("foot_r", "foot_l"):
        ids = [i for i, n in enumerate(part) if n == foot]
        down = [min(s[i].z for i in ids) < .002 for s in seq]
        want = float(speed) / 30 if a.name == "walk" else 0
        slide = max([slide] + [abs(p[i].y - q[i].y - want) for p, q in zip(seq, seq[1:]) for i in ids if p[i].z < .002 and q[i].z < .002])
        if a.name != "walk" and not all(down):
            bad += 1
            print(foot, "leaves the ground in", a.name)
    ok = loop < .001 and low > -.002 and slide < .002 and moved > .01
    bad += not ok
    print(f"CLIP {a.name}: {hi - lo} frames, loop gap {loop * 1000:.2f} mm, lowest point {low * 1000:.1f} mm, foot slides {slide * 1000:.2f} mm per frame, moves {moved * 100:.0f} cm  {'ok' if ok else 'BAD'}")
sys.exit(bool(bad))
