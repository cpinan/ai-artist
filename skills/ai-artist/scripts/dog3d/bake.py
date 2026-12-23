# Step 2: the game mesh, its UVs, and maps baked from the dense sculpt. blender -b --python bake.py -- hi.npz work_folder size
import bpy, sys, numpy as np
hi, W, size = sys.argv[-3:]; size = int(size)
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; d = np.load(hi)
def mesh(n, v, f):
    me = bpy.data.meshes.new(n); me.from_pydata(v.tolist(), [], f.tolist()); me.shade_smooth(); o = bpy.data.objects.new(n, me); S.collection.objects.link(o); return o
H = mesh("high", d["v"], d["f"]); L = mesh("dog", d["v"], d["f"])
bpy.context.view_layer.objects.active = L; L.select_set(True)
g = L.vertex_groups.new(name="keep"); y, z, x = d["v"][:, 1], d["v"][:, 2], np.abs(d["v"][:, 0])       # more triangles for face and paws
w = np.where((y < -.33) & (z > .52), .85, np.where(z < .06, .7, .01))
for q in np.unique(w): g.add(np.nonzero(w == q)[0].tolist(), float(q), "REPLACE")
m = L.modifiers.new("d", "DECIMATE"); m.ratio = 22000 / len(d["f"]); m.vertex_group = "keep"; m.vertex_group_factor = 1; m.invert_vertex_group = True
bpy.ops.object.modifier_apply(modifier="d"); L.vertex_groups.clear(); me = L.data; me.validate()
# the head gets more texture: enlarge it while unwrapping
co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); c = co.reshape(-1, 3); q = c.copy(); k = 1 + .9 * np.clip((-.26 - c[:, 1]) / .10, 0, 1)[:, None] * (c[:, 2:] > .45); q = np.array([0, -.30, .55]) + (c - [0, -.30, .55]) * k
me.vertices.foreach_set("co", q.ravel()); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=1.25, island_margin=.004, area_weight=.3); bpy.ops.uv.pack_islands(margin=.004); bpy.ops.object.mode_set(mode="OBJECT"); me.vertices.foreach_set("co", co); me.update()
mat = bpy.data.materials.new("bake"); mat.use_nodes = True; nt = mat.node_tree; me.materials.append(mat); T = nt.nodes.new("ShaderNodeTexImage"); nt.nodes.active = T
S.render.engine = "CYCLES"; S.cycles.device = "CPU"; b = S.render.bake; b.margin = 12
S.world = bpy.data.worlds.new("w")
def run(name, kind, samples, fl=False, sel=False, **kw):
    im = bpy.data.images.new(name, size, size, float_buffer=fl, alpha=True); im.colorspace_settings.name = "Non-Color"; im.generated_color = (0, 0, 0, 0); T.image = im; S.cycles.samples = samples
    H.hide_render = not sel; H.select_set(sel); L.select_set(True); bpy.context.view_layer.objects.active = L
    bpy.ops.object.bake(type=kind, use_selected_to_active=sel, cage_extrusion=.004, max_ray_distance=.012, **kw)
    a = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(a); np.save(f"{W}/{name}.npy", a.reshape(size, size, 4)[::-1])      # row 0 is the top
run("normal", "NORMAL", 1, sel=True); H.hide_render = False
e = nt.nodes.new("ShaderNodeEmission"); geo = nt.nodes.new("ShaderNodeNewGeometry"); nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs[0])
b.margin = 0; nt.links.new(geo.outputs["Position"], e.inputs[0]); run("position", "EMIT", 1, True)
nt.links.new(geo.outputs["Normal"], e.inputs[0]); run("surface", "EMIT", 1, True)
b.margin = 12; nt.links.new(nt.nodes["Principled BSDF"].outputs[0], nt.nodes["Material Output"].inputs[0]); run("ao", "AO", 24)
bpy.data.objects.remove(H); me.materials.clear(); bpy.ops.wm.save_as_mainfile(filepath=f"{W}/low.blend")
print("TRIANGLES", len(me.polygons), "OPEN EDGES", sum(1 for e_ in np.unique(np.sort(np.array([ed for p in me.polygons for ed in p.edge_keys]), 1), axis=0, return_counts=True)[1] if e_ != 2))
