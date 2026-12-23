"""Small models for selftest.sh, made in Blender: two good props, a walking figure, and three broken props."""
import sys
from pathlib import Path

import bpy

out = Path(sys.argv[sys.argv.index("--") + 1])
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills/ai-artist/scripts"))
import toon3d as toon                                       # noqa: E402

toon.reset()
toon.block((1, 1, 1), (0, 0, .5), "#8a5a34")
toon.block((1.1, 1.1, .12), (0, 0, .5), "#3c3f4a")
crate = toon.finish("crate")
for i in range(12):
    toon.block((.2, .2, .2), (i * .25 - 1.4, 0, .1), f"#{i * 20:02x}80{255 - i * 20:02x}")
many = toon.finish("many_materials")
toon.export([crate], out / "good")
toon.export([many], out / "broken")

# a figure with two legs and a clip called Walk, to test character.py without the library
toon.reset()
bpy.ops.object.armature_add(location=(0, 0, 0))
rig = bpy.context.object
bpy.ops.object.mode_set(mode="EDIT")
bones = rig.data.edit_bones
bones[0].name, bones[0].head, bones[0].tail = "body", (0, 0, .8), (0, 0, 1.6)
for side in (-1, 1):
    b = bones.new(f"leg{side}")
    b.head, b.tail, b.parent = (side * .15, 0, .8), (side * .15, 0, 0), bones["body"]
bpy.ops.object.mode_set(mode="OBJECT")
for name, size, at, colour in (("body", (.6, .35, .8), (0, 0, 1.2), (.7, .15, .1, 1)), ("leg-1", (.2, .25, .8), (-.15, 0, .4), (.1, .15, .5, 1)), ("leg1", (.2, .25, .8), (.15, 0, .4), (.15, .3, .7, 1))):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at)
    o = bpy.context.object
    o.name, o.scale = "part_" + name, size
    bpy.ops.object.transform_apply(scale=True)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs[0].default_value = colour
    o.data.materials.append(m)
    o.vertex_groups.new(name=name).add(range(len(o.data.vertices)), 1, "REPLACE")
    o.modifiers.new("rig", "ARMATURE").object = rig
    o.parent = rig
rig.animation_data_create()
rig.animation_data.action = bpy.data.actions.new("Walk")
for side in (-1, 1):
    p = rig.pose.bones[f"leg{side}"]
    p.rotation_mode = "XYZ"
    for frame, turn in ((1, .5), (13, -.5), (25, .5)):
        p.rotation_euler = (turn * side, 0, 0)
        p.keyframe_insert("rotation_euler", frame=frame)
bpy.context.scene.frame_end = 25
bpy.ops.export_scene.gltf(filepath=str(out / "walker.glb"))
rig.animation_data_clear()                                  # the same figure without clips, to test --anims
bpy.ops.export_scene.gltf(filepath=str(out / "body.glb"), export_animations=False)
for b in rig.data.bones:                                    # another skeleton: --anims must refuse it
    b.name = "other_" + b.name
bpy.ops.export_scene.gltf(filepath=str(out / "other.glb"), export_animations=False)
