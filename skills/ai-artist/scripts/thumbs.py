"""Blender: quick thumbnails for many models. blender -b --factory-startup --python thumbs.py -- jobs.json
jobs.json is a list of [model path, output png]. A model that fails is reported and skipped."""
import json, math, sys
import bpy
from mathutils import Vector
for src, out in json.load(open(sys.argv[-1])):
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if src.lower().endswith(".obj"):
            bpy.ops.wm.obj_import(filepath=src)
        elif src.lower().endswith(".fbx"):
            bpy.ops.wm.fbx_import(filepath=src)
        else:
            bpy.ops.import_scene.gltf(filepath=src)
        for m in bpy.data.materials:                 # workbench shows the active image: make it the base colour
            for n in m.node_tree.nodes if m.node_tree else []:
                if n.type == "BSDF_PRINCIPLED" and n.inputs["Base Color"].links:
                    c = n.inputs["Base Color"].links[0].from_node
                    while c.type != "TEX_IMAGE" and any(i.links for i in c.inputs):
                        c = next(i for i in c.inputs if i.links).links[0].from_node
                    if c.type == "TEX_IMAGE":
                        m.node_tree.nodes.active = c
        s = bpy.context.scene
        bpy.context.view_layer.update()
        v = [o.matrix_world @ Vector(c) for o in s.objects if o.type == "MESH" for c in o.bound_box]
        lo, hi = (Vector(f(p[i] for p in v) for i in range(3)) for f in (min, max))
        size = (hi - lo).length or 1
        c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
        s.collection.objects.link(c)
        s.camera = c
        c.data.type, c.data.ortho_scale = "ORTHO", size * 1.02
        c.data.clip_start, c.data.clip_end = size / 100, size * 10
        c.rotation_euler = (math.radians(60), 0, math.radians(30))
        c.location = (lo + hi) / 2 + c.rotation_euler.to_matrix() @ Vector((0, 0, size * 3))
        R = s.render
        R.engine, R.resolution_x, R.resolution_y, R.film_transparent = "BLENDER_WORKBENCH", 160, 160, True
        s.display.shading.color_type, s.display.shading.light = "TEXTURE", "STUDIO"
        s.view_settings.view_transform = "Standard"
        R.image_settings.file_format, R.filepath = "PNG", out
        bpy.ops.render.render(write_still=True)
    except Exception as e:
        print("THUMB FAIL", src, str(e).splitlines()[-1][:120])
