# Pictures from the finished .glb. blender -b --python preview.py -- file.glb frames_folder turn|face|idle|walk|trot|run
import bpy, sys, math
from mathutils import Vector as V
glb, F, what = sys.argv[-3:]
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.fps = 30; bpy.ops.import_scene.gltf(filepath=glb); rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
for o in list(bpy.data.objects):
    if o.name.startswith("Icosphere"): bpy.data.objects.remove(o)
S.world = bpy.data.worlds.new("w"); S.world.use_nodes = True; w = S.world.node_tree.nodes["Background"]; w.inputs[0].default_value, w.inputs[1].default_value = (.78, .87, 1, 1), .55
def area(loc, e, size, col):
    l = bpy.data.lights.new("a", "AREA"); l.energy, l.size, l.color = e, size, col; o = bpy.data.objects.new("a", l); o.location = loc; o.rotation_euler = (V((0, 0, .35)) - V(loc)).to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(o)
area((1.6, -2.0, 2.2), 95, .9, (1, .95, .88)); area((-2.2, -.8, 1.2), 28, 2, (.8, .9, 1)); area((-1.0, 2.2, 1.9), 85, .8, (1, .97, .92)); area((1.8, 1.6, .9), 25, 1, (.85, .92, 1))
c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(c); S.camera = c; S.render.engine = "BLENDER_EEVEE"; S.render.film_transparent = True; S.render.image_settings.color_mode = "RGBA"; S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"
def cam(a, h, r, t, lens, size):
    t = V(t); c.data.lens = lens; c.location = (t.x + r * math.sin(math.radians(a)), t.y - r * math.cos(math.radians(a)), h); c.rotation_euler = (t - c.location).to_track_quat("-Z", "Y").to_euler(); S.render.resolution_x, S.render.resolution_y = size
def shot(n): S.render.filepath = f"{F}/{n}.png"; bpy.ops.render.render(write_still=True)
def play(n):
    for t in rig.animation_data.nla_tracks: t.mute = True
    a = next(a for a in bpy.data.actions if a.name.split("_")[0] == n); rig.animation_data.action = a
    if rig.animation_data.action_slot is None: rig.animation_data.action_slot = rig.animation_data.action_suitable_slots[0]
if what in ("turn", "face"):
    S.eevee.taa_render_samples = 48; play("idle"); S.frame_set(0)
    for i, a in enumerate((0, 40, 90, 180, 270, 320) if what == "turn" else (52, 6, -48)): cam(a, .62, 2.6, (0, -.03, .34), 70, (960, 840)) if what == "turn" else cam(a, .66, 1.05, (0, -.40, .585), 75, (960, 840)); shot(f"{what}_{i}")
else:
    S.eevee.taa_render_samples = 16; play(what); n = {"idle": 120, "walk": 30, "trot": 18, "run": 14}[what]; cam(62, .55, 2.6, (0, -.03, .34), 70, (640, 480))
    if what == "idle": cam(28, .62, 2.6, (0, -.03, .34), 70, (640, 480))
    for f in range(0, n, 3 if what == "idle" else 1): S.frame_set(f); shot(f"{what}_{f:03d}")
