# Dog in the manner of a late 1990s console game. blender -b --python retro_model.py -- texture.png file.glb
import bpy, bmesh, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from shape import SPEC, NAME
from mathutils import Vector as V, Matrix, Quaternion
tex, out = sys.argv[-2:]
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.fps = 24
X, Y = V((1, 0, 0)), V((0, 1, 0))
bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UV"); W = {}      # vertex -> bone weights
BODY, FACE, BACK = (0, 0, 64, 32), (0, 32, 32, 32), (32, 32, 16, 16)
def strip(x, y, w=8, h=16): return (x, y, w, h)
def put(l, r, u, v):                                               # half a texel of space, so filtering does not reach the neighbour
    x, y, w, h = r; l[uvl].uv = ((x + .6 + u * (w - 1.2)) / 64, 1 - (y + .6 + v * (h - 1.2)) / 64)
def headuv(l, back=False):
    c = l.vert.co
    if back == "muzzle": return put(l, FACE, min(1, max(0, (c.x + .215) / .43)), .70 + .27 * min(1, max(0, (.64 - c.z) / .16)))     # below the eyes
    u, v = (c.x + .215) / .43, (.835 - c.z) / .43; put(l, BACK if back else FACE, min(1, max(0, u)), min(1, max(0, v)))
def loft(rings, n, rect, weight, side=X, project=False, spin=0):
    """rings: (centre, radius to the side, radius up). A closed tube; u runs around it, v along it."""
    P = [V(r[0]) for r in rings]; loops = []; made = []
    for i, (c, a, b) in enumerate(rings):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); s = (side - t * side.dot(t)).normalized(); up = s.cross(t)
        if up.z < -.01 or abs(up.z) <= .01 and up.y > 0: up = -up
        vs = []
        for k in range(n):
            q = math.tau * (k + spin) / n; w = bm.verts.new(V(c) + s * math.sin(q) * a - up * math.cos(q) * b); W[w] = weight(i); vs.append(w)
        loops.append(vs)
    F = []
    for i in range(len(rings) - 1):
        for k in range(n):
            f = bm.faces.new((loops[i][k], loops[i][(k + 1) % n], loops[i + 1][(k + 1) % n], loops[i + 1][k])); F.append(f)
            for l, (u, v) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))): put(l, rect, u / n, v / (len(rings) - 1))
    for vs, v in ((loops[0], 0), (loops[-1], 1)):
        f = bm.faces.new(vs); F.append(f)
        for k, l in enumerate(f.loops): put(l, rect, k / n, v)
    bmesh.ops.recalc_face_normals(bm, faces=F)
    if project:
        for f in F:
            for l in f.loops: headuv(l, "muzzle" if project == "muzzle" else f.normal.y > .25)
    for f in F: f.smooth = True
one = lambda b: lambda i: {b: 1}
# body, neck, head
loft([((0, -.27, .385), .06, .07), ((0, -.21, .375), .125, .135), ((0, -.09, .36), .150, .155), ((0, .07, .368), .132, .130), ((0, .20, .375), .142, .142), ((0, .285, .39), .07, .08)], 8, BODY,
     lambda i: {"chest": 1} if i < 3 else {"chest": .5, "hips": .5} if i == 3 else {"hips": 1})
loft([((0, -.14, .43), .10, .10), ((0, -.24, .545), .105, .10), ((0, -.27, .60), .10, .10)], 7, strip(48, 58, 8, 6) if SPEC["collar"] else strip(56, 48, 8, 4), lambda i: {"chest": 1} if i == 0 else {"head": .5, "chest": .5} if i == 1 else {"head": 1})
if SPEC["collar"]:
  loft([((0, -.195, .475), .127, .120), ((0, -.222, .508), .130, .122)], 8, strip(56, 48, 8, 4), one("chest"))
  loft([((0, -.300, .44), .006, .006), ((0, -.318, .415), .034, .012), ((0, -.318, .375), .006, .006)], 4, strip(56, 52, 8, 4), one("chest"), spin=.5)
loft([((0, -.125, .64), .08, .08), ((0, -.175, .645), .160, .150), ((0, -.27, .645), .205, .180), ((0, -.37, .635), .200, .175), ((0, -.445, .622), .145, .135), ((0, -.475, .61), .07, .07)], 10, FACE, one("head"), project="both")
loft([((0, -.40, .565), .110, .085), ((0, -.50, .560), .098, .073), ((0, -.565, .560), .070, .052)], 8, FACE, one("head"), project="muzzle")
loft([((0, -.535, .605), .030, .020), ((0, -.578, .604), .036, .026), ((0, -.598, .600), .016, .013)], 6, strip(56, 56, 8, 4), one("head"))
for s, r, b in ((1, strip(32, 48), "ear_l"), (-1, strip(40, 48), "ear_r")):
    loft([((s * .12, -.25, .795), .045, .018), ((s * .20, -.265, .800), .072, .024), ((s * .262, -.285, .725), .085, .024), ((s * .275, -.30, .62), .070, .020), ((s * .268, -.31, .555), .026, .012)], 6, r, one(b), side=V((-s * .62, .78, 0)))
# legs: one tube with a bent knee, and a paw
for s, n in ((1, "l"), (-1, "r")):
    f, h = strip(48, 32) if s > 0 else strip(56, 32), strip(56, 32) if s > 0 else strip(48, 32)
    for leg, y, r, rect in (("front", -.165, .058, f), ("hind", .185, .078, h)):
        up, lo = f"{leg}_up_{n}", f"{leg}_low_{n}"; k = .02 if leg == "front" else -.03
        loft([((s * .085, y, .37), r, r * 1.15), ((s * .095, y - k, .20), r * .78, r * .8), ((s * .095, y, .06), .044, .046)], 6, rect, lambda i, a=up, b=lo: ({a: 1}, {a: .5, b: .5}, {b: 1})[i])
        loft([((s * .095, y + .055, .035), .036, .030), ((s * .095, y - .02, .042), .058, .042), ((s * .095, y - .092, .030), .042, .028)], 6, (rect[0], rect[1] + 12, 8, 4), one(lo))
loft([((0, .25, .44), .030, .030), ((0, .325, .505), .045, .045), ((0, .375, .605), .052, .052), ((0, .345, .705), .046, .046), ((0, .275, .745), .014, .014)], 6, strip(48, 48), lambda i: {"tail_a": 1} if i < 2 else {"tail_a": .5, "tail_b": .5} if i == 2 else {"tail_b": 1})
bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.verts.index_update(); weights = [W[v] for v in bm.verts]
me = bpy.data.meshes.new(NAME); bm.to_mesh(me); ob = bpy.data.objects.new(NAME, me); S.collection.objects.link(ob)
m = bpy.data.materials.new("dog"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(tex); t.interpolation = "Linear"
m.node_tree.links.new(t.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 1; b.inputs["Specular IOR Level"].default_value = 0; me.materials.append(m)
# skeleton
rig = bpy.data.objects.new("rig", bpy.data.armatures.new("rig")); S.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
B = {"root": (None, (0, 0, 0), (0, 0, .15)), "hips": ("root", (0, .10, .37), (0, .24, .37)), "chest": ("root", (0, .06, .37), (0, -.2, .38)), "head": ("chest", (0, -.23, .53), (0, -.35, .64)),
     "ear_l": ("head", (.15, -.26, .80), (.27, -.30, .62)), "ear_r": ("head", (-.15, -.26, .80), (-.27, -.30, .62)), "tail_a": ("hips", (0, .25, .44), (0, .37, .60)), "tail_b": ("tail_a", (0, .37, .60), (0, .28, .75))}
for s, n in ((1, "l"), (-1, "r")):
    for leg, y, par, k in (("front", -.165, "chest", .02), ("hind", .185, "hips", -.03)):
        B[f"{leg}_up_{n}"] = (par, (s * .09, y, .36), (s * .095, y - k, .20)); B[f"{leg}_low_{n}"] = (f"{leg}_up_{n}", (s * .095, y - k, .20), (s * .095, y, .03))
for n, (p, h, t) in B.items():
    e = rig.data.edit_bones.new(n); e.head, e.tail = h, t; e.parent = rig.data.edit_bones[p] if p else None
bpy.ops.object.mode_set(mode="OBJECT")
for n in B: ob.vertex_groups.new(name=n)
for i, w in enumerate(weights):
    for n, k in w.items(): ob.vertex_groups[n].add([i], k, "REPLACE")
ob.parent = rig; ob.modifiers.new("rig", "ARMATURE").object = rig
for p in rig.pose.bones: p.rotation_mode = "QUATERNION"
def turn(n, x=0, y=0, z=0):                                          # degrees around the axes of the world
    r = rig.data.bones[n].matrix_local.to_quaternion(); q = Quaternion((0, 0, 1), math.radians(z)) @ Quaternion((0, 1, 0), math.radians(y)) @ Quaternion((1, 0, 0), math.radians(x)); rig.pose.bones[n].rotation_quaternion = r.inverted() @ q @ r
sin, cos = lambda a: math.sin(math.tau * a), lambda a: math.cos(math.tau * a)
PH = {"hind_l": 0, "front_l": .25, "hind_r": .5, "front_r": .75}
def idle(t):
    turn("chest", x=1.2 * sin(2 * t)); turn("head", x=2 * sin(2 * t + .1), y=9 * max(0, sin(t)) ** 2, z=6 * sin(t)); turn("tail_a", z=22 * sin(4 * t)); turn("tail_b", z=20 * sin(4 * t - .12))
    for n, s in (("ear_l", 1), ("ear_r", -1)): turn(n, y=s * 3 * sin(2 * t + .2))
def gait(t, swing, bend, ph, bob, nod):
    for n, p in ph.items():
        a = t + p; turn(f"{n[:-2]}_up{n[-2:]}", x=swing * cos(a)); up = max(0, -sin(a)); turn(f"{n[:-2]}_low{n[-2:]}", x=(bend if "front" in n else -bend * .8) * up)
    turn("chest", x=bob * sin(2 * t), z=2 * sin(t)); turn("hips", x=-bob * sin(2 * t), z=-3 * sin(t)); turn("head", x=nod * sin(2 * t + .15), z=-2 * sin(t)); turn("tail_a", x=-6, z=14 * sin(2 * t)); turn("tail_b", z=14 * sin(2 * t - .15))
    for n, s in (("ear_l", 1), ("ear_r", -1)): turn(n, y=-s * (6 + 10 * sin(2 * t + .35)) * (swing / 26))
walk = lambda t: gait(t, 26, 42, PH, 1.5, 3)
run = lambda t: gait(t, 44, 70, {"hind_l": 0, "hind_r": .08, "front_l": .5, "front_r": .58}, 7, 5)
dg = bpy.context.evaluated_depsgraph_get
rig.animation_data_create()
for name, fn, n, hop in (("idle", idle, 48, 0), ("walk", walk, 24, 0), ("run", run, 14, .05)):
    act = bpy.data.actions.new(name); rig.animation_data.action = act
    for f in range(0, n + 1, 2):
        t = f / n; S.frame_set(f); [setattr(p, "rotation_quaternion", (1, 0, 0, 0)) for p in rig.pose.bones]; root = rig.pose.bones["root"]; root.location = (0, 0, 0)
        fn(t); bpy.context.view_layer.update(); low = min(v.co.z for v in ob.evaluated_get(dg()).data.vertices)
        root.location = rig.data.bones["root"].matrix_local.to_quaternion().inverted() @ V((0, 0, -low + hop * max(0, sin(t + .2))))     # paws stay on the ground
        for p in rig.pose.bones:
            p.keyframe_insert("rotation_quaternion", frame=f)
        root.keyframe_insert("location", frame=f)
    tr = rig.animation_data.nla_tracks.new(); tr.name = name; tr.strips.new(name, 0, act); tr.mute = True
rig.animation_data.action = None
[setattr(p, "rotation_quaternion", (1, 0, 0, 0)) for p in rig.pose.bones]; rig.pose.bones["root"].location = (0, 0, 0)
bpy.ops.export_scene.gltf(filepath=out, export_animation_mode="NLA_TRACKS")
print("TRIANGLES", len(me.polygons), "VERTS", len(me.vertices), "SIZE", [round(v, 2) for v in ob.dimensions])
