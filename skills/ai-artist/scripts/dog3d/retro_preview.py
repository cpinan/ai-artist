# Pictures from the finished .glb: blender -b --factory-startup --python retro_preview.py -- dog.glb frames_folder
import bpy, math, sys
from mathutils import Vector as V
glb, out = sys.argv[-2:]
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.fps = 24; bpy.ops.import_scene.gltf(filepath=glb)
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
S.world = bpy.data.worlds.new("w"); S.world.use_nodes = True; w = S.world.node_tree.nodes["Background"]; w.inputs[0].default_value, w.inputs[1].default_value = (.42, .66, .95, 1), .75
d = bpy.data.lights.new("sun", "SUN"); d.energy, d.use_shadow = 2.6, False; o = bpy.data.objects.new("sun", d); o.rotation_euler = (math.radians(42), 0, math.radians(-32)); S.collection.objects.link(o)
c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); S.collection.objects.link(c); S.camera = c; c.data.lens = 48
S.render.film_transparent = True; S.render.image_settings.color_mode = "RGBA"      # only the dog: no floor, no sky
S.render.engine = "BLENDER_EEVEE"; S.eevee.taa_render_samples = 8; S.view_settings.view_transform = "Standard"; S.render.resolution_x, S.render.resolution_y = 320, 240      # the console's picture size
def cam(a, h=.85, r=2.35):
    c.location = (r * math.sin(math.radians(a)), -r * math.cos(math.radians(a)), h); c.rotation_euler = (V((0, -.04, .40)) - c.location).to_track_quat("-Z", "Y").to_euler()
def shot(n): S.render.filepath = f"{out}/{n}.png"; bpy.ops.render.render(write_still=True)
def play(n):
    ad = rig.animation_data; [setattr(t, "mute", True) for t in ad.nla_tracks]; a = next((a for a in bpy.data.actions if a.name.split("_")[0] == n), None); ad.action = a
    if ad.action_slot is None: ad.action_slot = ad.action_suitable_slots[0]
play("idle"); S.frame_set(0)
for i, a in enumerate((0, 40, 90, 180, 270, 320)): cam(a); shot(f"turn_{i}")
for n, k, a in (("idle", 48, 32), ("walk", 24, 62), ("run", 14, 62)):
    play(n); cam(a)
    for f in range(0, k, 2): S.frame_set(f); shot(f"{n}_{f:02d}")
