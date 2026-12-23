# Step 4: eyes, lids, claws, collar, hair cards, skeleton, skin weights, clips, export.
# blender -b --python assemble.py -- work_folder texture_folder file.glb
import bpy, bmesh, sys, math, os, numpy as np
from mathutils import Vector as V, Matrix, Quaternion
W, O, GLB = sys.argv[-3:]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shape import flow, head, ss, C, K, OFF, SPEC, NAME, rgb
bpy.ops.wm.open_mainfile(filepath=f"{W}/low.blend"); S = bpy.context.scene; S.render.fps = 30; body = bpy.data.objects["dog"]; body.name = body.data.name = NAME; me = body.data; rng = np.random.default_rng(6)
place = lambda p: C + K * (np.array(p, float) - C) + OFF
def img(f, data=False):
    i = bpy.data.images.load(f"{O}/{f}"); i.colorspace_settings.name = "Non-Color" if data else "sRGB"; return i
def material(name, colour=None, rough=.6, metal=0, base=None, normal=None, orm=None, spec=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value, b.inputs["Specular IOR Level"].default_value = rough, metal, spec
    if colour: b.inputs["Base Color"].default_value = (*colour, 1)
    def tex(f, d): n = t.nodes.new("ShaderNodeTexImage"); n.image = img(f, d); return n
    if base:
        n = tex(base, False); t.links.new(n.outputs[0], b.inputs["Base Color"])
        if base.endswith("cards.png"): t.links.new(n.outputs[1], b.inputs["Alpha"])
    if normal: n = t.nodes.new("ShaderNodeNormalMap"); t.links.new(tex(normal, True).outputs[0], n.inputs[1]); t.links.new(n.outputs[0], b.inputs["Normal"])
    if orm:
        n = t.nodes.new("ShaderNodeSeparateColor"); t.links.new(tex(orm, True).outputs[0], n.inputs[0]); t.links.new(n.outputs[1], b.inputs["Roughness"]); t.links.new(n.outputs[2], b.inputs["Metallic"])
        g = bpy.data.node_groups.get("glTF Material Output") or bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        if not g.interface.items_tree: g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
        q = t.nodes.new("ShaderNodeGroup"); q.node_tree = g; t.links.new(n.outputs[0], q.inputs[0])
    return m
mats = [material("dog_body", base=f"{NAME}_basecolor.jpg", normal=f"{NAME}_normal.png", orm=f"{NAME}_orm.jpg", spec=.35), material("dog_hair", base=f"{NAME}_cards.png", rough=.62, spec=.3), material("dog_eye", base=f"{NAME}_eye.png", rough=.04, spec=.8),
        material("collar", tuple(rgb(SPEC["collar"] or "#000000") ** 2.2), .7), material("brass", (.80, .52, .20), .28, 1), material("claw", (.05, .035, .03), .4)]
me.materials.append(mats[0]); uvname = me.uv_layers[0].name; dep = bpy.context.evaluated_depsgraph_get(); from mathutils.bvhtree import BVHTree
tree = BVHTree.FromObject(body, dep)
# ---- skeleton
rig = bpy.data.objects.new("rig", bpy.data.armatures.new("rig")); S.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
B = {"root": (None, (0, 0, 0), (0, -.15, 0)), "pelvis": ("root", (0, .10, .43), (0, .26, .43)), "spine": ("pelvis", (0, .10, .43), (0, -.02, .42)), "chest": ("spine", (0, -.02, .42), (0, -.18, .43)),
     "neck_1": ("chest", (0, -.18, .44), (0, -.26, .52)), "neck_2": ("neck_1", (0, -.26, .52), (0, -.325, .59)), "head": ("neck_2", (0, -.325, .59), (0, -.53, .585))}
TL = [(0, .285, .457), (0, .345, .463), (0, .405, .489), (0, .452, .535), (0, .482, .610)]
for i in range(4): B[f"tail_{i + 1}"] = (f"tail_{i}" if i else "pelvis", TL[i], TL[i + 1])
HIND = [("thigh", (.060, .185, .37)), ("shin", (.068, .135, .275)), ("hock", (.062, .275, .158)), ("hind_paw", (.062, .250, .045)), (None, (.062, .200, .012))]
FRONT = [("scapula", (.050, -.115, .455)), ("upper_arm", (.064, -.215, .362)), ("forearm", (.064, -.128, .290)), ("wrist", (.061, -.150, .125)), ("front_paw", (.061, -.174, .040)), (None, (.061, -.220, .012))]
ER, EC, GZ = .0134 * K, place((.0315, -.441, .6595)), np.array([.42, -.90, .06]); GZ /= np.linalg.norm(GZ); EAR = [place(p) for p in ((.054, -.376, .680), (.0690, -.381, .630), (.0735, -.388, .555))]
for s, n in ((1, "l"), (-1, "r")):
    f = lambda p: (p[0] * s, p[1], p[2])
    for ch, par in ((HIND, "pelvis"), (FRONT, "chest")):
        for (b, a), (_, c) in zip(ch, ch[1:]): B[f"{b}_{n}"] = (par, f(a), f(c)); par = f"{b}_{n}"
    B[f"ear_1_{n}"] = ("head", f(EAR[0]), f(EAR[1])); B[f"ear_2_{n}"] = (f"ear_1_{n}", f(EAR[1]), f(EAR[2]))
    B[f"eye_{n}"] = ("head", f(EC), f(EC + GZ * .03)); B[f"lid_{n}"] = ("head", f(EC), f(EC + np.array([.03, 0, 0])))
for n, (p, h, t) in B.items():
    e = rig.data.edit_bones.new(n); e.head, e.tail = h, t; e.parent = rig.data.edit_bones[p] if p else None; e.use_deform = n.split("_")[0] not in ("root", "eye", "lid")
bpy.ops.object.mode_set(mode="OBJECT"); bpy.ops.object.select_all(action="DESELECT"); body.select_set(True); rig.select_set(True); bpy.ops.object.parent_set(type="ARMATURE_AUTO")
gn = [g.name for g in body.vertex_groups]; nv = len(me.vertices); WT = np.zeros((nv, len(gn)), np.float32)
for v in me.vertices:
    for g in v.groups: WT[v.index, g.group] = g.weight
co = np.array([v.co for v in me.vertices]); hd = head(co)
def region(k, allowed):                                       # keep the influence of a bone inside its own part of the body
    bad = [i for i, n in enumerate(gn) if not allowed(n)]; WT[np.ix_(k, bad)] = 0
for s, n in ((1, "l"), (-1, "r")): region((co[:, 0] * s > .003) & (co[:, 2] < .34), lambda b, n=n: not b.endswith("_" + ("r" if n == "l" else "l")))
isear = (np.abs(hd[:, 0]) > .058) & (co[:, 1] < -.30) & (co[:, 2] > .44)
region((hd[:, 1] < -.41) & (co[:, 2] > .53), lambda b: b == "head"); region((co[:, 1] < -.30) & (co[:, 2] > .52) & ~isear, lambda b: b in ("head", "neck_1", "neck_2")); region(isear, lambda b: b.startswith(("ear", "head")))
zero = WT.sum(1) < 1e-4; print("vertices without weight", int(zero.sum()))
if zero.any():
    good = np.nonzero(~zero)[0]
    for i in np.nonzero(zero)[0]: WT[i] = WT[good[np.argmin(((co[good] - co[i]) ** 2).sum(1))]]
def four(w):
    w = w / w.sum(1, keepdims=True); cut = np.sort(w, 1)[:, -4][:, None]; w = np.where(w >= cut, w, 0); return w / w.sum(1, keepdims=True)
WT = four(WT)
def skin(ob, w, names):
    ob.vertex_groups.clear()
    for j, n in enumerate(names):
        k = np.nonzero(w[:, j] > .004)[0]
        if len(k):
            g = ob.vertex_groups.new(name=n)
            for i in k: g.add([int(i)], float(w[i, j]), "REPLACE")
skin(body, WT, gn)
def add(name, verts, faces, uvs, mat, w=None, bone=None, normals=None, smooth=True):
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(map(float, v)) for v in verts], [], faces); m.materials.append(mat); u = m.uv_layers.new(name=uvname)
    for p in m.polygons:
        p.use_smooth = smooth
        for li, vi in zip(p.loop_indices, p.vertices): u.data[li].uv = uvs[vi] if uvs is not None else (.5, .5)
    if normals is not None: m.normals_split_custom_set_from_vertices([tuple(map(float, q)) for q in normals])
    o = bpy.data.objects.new(name, m); S.collection.objects.link(o); o.parent = rig; o.modifiers.new("rig", "ARMATURE").object = rig
    skin(o, *((np.ones((len(verts), 1)), [bone]) if bone else (w, gn))); return o
def ball(c, r, ax_, side, n=24, m=14, lim=math.pi):
    a = V(ax_).normalized(); s = (V(side) - a * V(side).dot(a)).normalized(); t = a.cross(s); vs, fs, uv = [V(c) + a * r], [], [(.5, .5)]
    for i in range(1, m + 1):
        q = lim * i / m
        for j in range(n): p = math.tau * j / n; d = s * math.cos(p) * math.sin(q) + t * math.sin(p) * math.sin(q); vs.append(V(c) + (a * math.cos(q) + d) * r); uv.append((.5 + .5 * math.cos(p) * math.sin(min(q, math.pi / 2)), .5 - .5 * math.sin(p) * math.sin(min(q, math.pi / 2))))
    for j in range(n): fs.append((0, 1 + j, 1 + (j + 1) % n))
    for i in range(m - 1):
        for j in range(n): a0, b0 = 1 + i * n + j, 1 + i * n + (j + 1) % n; fs.append((a0, a0 + n, b0 + n, b0))
    return vs, fs, uv
uvl = me.uv_layers[0].data; vuv = {}
for l in me.loops: vuv.setdefault(l.vertex_index, tuple(uvl[l.index].uv))
parts = []
for s, n in ((1, "l"), (-1, "r")):
    c = EC * (s, 1, 1); g = GZ * (s, 1, 1); side = V(g).cross(V((0, 0, 1)))
    v, f, u = ball(c, ER * .985, g, side); parts.append(add(f"eye_{n}", v, f, u, mats[2], bone=f"eye_{n}"))
    k = int(np.argmin(((co - (c + np.array([s * .004, .004, .030]))) ** 2).sum(1))); up = V(g).lerp(V((0, 0, 1)), .5)
    v, f, u = ball(c, ER * 1.035, V((0, 0, 1)) * .85 - V(g) * .60, side, 20, 6, 1.45); parts.append(add(f"lid_{n}", v, f, [vuv[k]] * len(v), mats[0], bone=f"lid_{n}"))
# claws
vs, fs, bn = [], [], []
for s, n in ((1, "l"), (-1, "r")):
    for y, x0, b in ((-.180, .061, "front_paw"), (.240, .062, "hind_paw")):
        for dx, dy in ((-.0195, -.022), (-.0068, -.033), (.0068, -.033), (.0195, -.022)):
            i0 = len(vs); c = V((s * (x0 + dx), y + dy - .0135, .0165))
            for d, dz, r in ((0, 0, .0030), (-.0060, -.0022, .0023), (-.0105, -.0075, .0004)):
                for j in range(6): p = math.tau * j / 6; vs.append(c + V((math.cos(p) * r * .8, d, dz + math.sin(p) * r))); bn.append(f"{b}_{n}")
            for q in range(2):
                for j in range(6): a, b_ = i0 + q * 6 + j, i0 + q * 6 + (j + 1) % 6; fs.append((a, b_, b_ + 6, a + 6))
names = sorted(set(bn)); w = np.array([[float(b == q) for q in names] for b in bn]); o = add("claws", vs, fs, None, mats[5], bone="root"); skin(o, w, names); parts.append(o)
# collar: a band that follows the neck, a ring and a tag
A0, A1 = V((0, -.18, .42)), V((0, -.322, .582)); axis = (A1 - A0).normalized(); cc = A0.lerp(A1, .70); up = V((1, 0, 0)).cross(axis); n = 40; rad = []
for j in range(n):
    p = math.tau * j / n; d = V((1, 0, 0)) * math.cos(p) + up * math.sin(p); rad.append(max((tree.ray_cast(cc + axis * h + d * .25, -d)[0] - cc - axis * h).dot(d) for h in (-.011, 0, .011)))
rad = np.array(rad); rad = np.convolve(np.r_[rad[-3:], rad, rad[:3]], np.ones(7) / 7, "valid"); rad = np.convolve(np.r_[rad[-5:], rad, rad[:5]], np.ones(11) / 11, "valid") + .0045; prof = [(-.011, -.004), (-.011, .0012), (-.0095, .0024), (.0095, .0024), (.011, .0012), (.011, -.004)]; vs, fs = [], []
for j in range(n):
    p = math.tau * j / n; d = V((1, 0, 0)) * math.cos(p) + up * math.sin(p); vs += [cc + axis * h + d * (rad[j] + e) for h, e in prof]
for j in range(n):
    for i in range(5): a, b = j * 6 + i, ((j + 1) % n) * 6 + i; fs.append((a, b, b + 1, a + 1))
near = [tree.find_nearest(v)[2] for v in vs]; cw = np.mean([WT[list(me.polygons[i].vertices)].mean(0) for i in near], 0); parts.append(add("collar", vs, fs, None, mats[3], w=np.tile(four(cw[None]), (len(vs), 1))))
j = min(range(n), key=lambda q: (cc + up * math.sin(math.tau * q / n)).y + 0 * q); dn = up * math.sin(math.tau * j / n) + V((1, 0, 0)) * math.cos(math.tau * j / n); p0 = cc + dn * (rad[j] + .006); vs, fs = [], []
def torus(c, R, r, e1, e2, N=18, M=8):
    i0 = len(vs); e3 = e1.cross(e2)
    for a in range(N):
        q = e1 * math.cos(math.tau * a / N) + e2 * math.sin(math.tau * a / N)
        for b in range(M): h = math.tau * b / M; vs.append(c + q * (R + r * math.cos(h)) + e3 * r * math.sin(h))
    for a in range(N):
        for b in range(M): fs.append((i0 + a * M + b, i0 + ((a + 1) % N) * M + b, i0 + ((a + 1) % N) * M + (b + 1) % M, i0 + a * M + (b + 1) % M))
X_, Z_ = V((1, 0, 0)), V((0, 0, 1)); fw = V((0, -1, .25)).normalized(); dv = fw.cross(X_); dv = dv if dv.z < 0 else -dv; torus(p0 + dv * .004, .0085, .0014, X_, dv)
i0 = len(vs); tc = p0 + dv * .0265 + fw * .002
for h, r in ((-.0011, .0128), (-.0011, .0140), (.0011, .0140), (.0011, .0128), (.0005, .0118), (.0005, .0)):
    for a in range(28): vs.append(tc + fw * h + (X_ * math.cos(math.tau * a / 28) + dv * math.sin(math.tau * a / 28)) * r)
for q in range(5):
    for a in range(28): fs.append((i0 + q * 28 + a, i0 + q * 28 + (a + 1) % 28, i0 + q * 28 + 28 + (a + 1) % 28, i0 + q * 28 + 28 + a))
fs.append(tuple(i0 + a for a in range(28))); parts.append(add("tag", vs, fs, None, mats[4], w=np.tile(four(cw[None]), (len(vs), 1))))
if not SPEC["collar"]:
    for o in parts[-2:]: bpy.data.objects.remove(o)
    parts = parts[:-2]
for o in parts[4:]:
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
# ---- hair cards
d = np.load(f"{W}/coat.npz"); pick = rng.choice(len(d["P"]), min(120000, len(d["P"])), replace=False); TP, TK, TF = d["P"][pick], d["kind"][pick], d["fur"][pick]
from mathutils.kdtree import KDTree
kd = KDTree(len(TP)); [kd.insert(p, i) for i, p in enumerate(TP)]; kd.balance()
tri = np.array([p.vertices[:] for p in me.polygons]); area = np.array([p.area for p in me.polygons]); fc = co[tri].mean(1); fh = head(fc); vn = np.array([v.normal for v in me.vertices])
inh = (fc[:, 1] < -.29) & (fc[:, 2] > .52); fe = (np.abs(fh[:, 0]) > .058) & (fc[:, 1] < -.30) & (fc[:, 2] > .44)
dens = np.ones(len(tri)); dens[inh] = 1.5; dens[fe] = 1.6; dens[(fc[:, 1] > .30) & (fc[:, 2] > .43)] = 3.2; dens[fc[:, 2] < .15] = 1.3; dens[fc[:, 2] < .05] = 0; dens[inh & (fh[:, 1] < -.462)] = 0
eye = np.linalg.norm(np.stack([np.abs(fh[:, 0]), fh[:, 1], fh[:, 2]], 1) - [.0315, -.441, .6595], axis=1); dens[inh & (eye < .029)] = 0
prob = area * dens; N = 13000; T = rng.choice(len(tri), N, p=prob / prob.sum()); r1, r2 = np.sqrt(rng.random(N)), rng.random(N); bc = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)
P = (co[tri[T]] * bc[..., None]).sum(1); Nn = (vn[tri[T]] * bc[..., None]).sum(1); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True); CW = four((WT[tri[T]] * bc[..., None]).sum(1)); D = flow(P.astype(np.float32)); D = D + rng.normal(0, .13, D.shape); D -= Nn * (D * Nn).sum(1, keepdims=True); D /= np.linalg.norm(D, axis=1, keepdims=True)
x, y, z = P.T; hh = head(P); ih = ss(-.28, -.31, y) * ss(.52, .55, z); L = .025 + .006 * ss(.36, .30, z) * ss(.24, .28, z); L = L * (1 - .45 * ss(.26, .14, z)); L = L * (1 - ih) + ih * (.010 + .006 * ss(-.42, -.36, hh[:, 1])); ie = fe[T]; L[ie] = .020
tail = (y > .30) & (z > .43); L[tail] = .034 + .012 * ss(.33, .45, y[tail]); L *= rng.uniform(.8, 1.2, N); wide = np.where(ih > .5, .0085, np.where(z < .2, .009, .0135)); wide[ie] = .013; wide[tail] = .014
lift = np.where(ih > .5, .17, .24); lift[tail] = .34; ok = np.abs((P - np.array(cc)) @ np.array(axis)) > .012
nc = (P - np.array(cc)) @ np.array(axis); ok |= ~((y < -.17) & (z > .42)); low = (nc > .010) & (nc < .040) & (y < -.17) & (z > .42)
if SPEC["collar"]: L[low] *= .6
else: ok[:] = True
L *= SPEC["hair"]
vs, fs, uv, nrm, ws = [], [], [], [], []
for i in np.nonzero(ok)[0]:
    _, q, _ = kd.find(P[i])
    if TF[q] < .5: continue
    k = int(TK[q]); col = k * 2 + (rng.random() < .5); u0, u1 = (2 + col * 170 + 3) / 1024, (2 + col * 170 + 167) / 1024
    if rng.random() < .5: u0, u1 = u1, u0
    s = np.cross(D[i], Nn[i]) * wide[i] / 2; b = i0 = len(vs)
    for t, a in ((0, 0), (.5, .5 * lift[i] + .02), (1, lift[i] * .85)):
        c = P[i] + D[i] * L[i] * t + Nn[i] * (L[i] * a - .0008); vs += [c - s, c + s]; uv += [(u0, t * .97 + .01), (u1, t * .97 + .01)]; nn = Nn[i] + D[i] * .15 * t; nrm += [nn / np.linalg.norm(nn)] * 2; ws += [CW[i]] * 2
    fs += [(b, b + 1, b + 3, b + 2), (b + 2, b + 3, b + 5, b + 4)]
hair = add("hair", vs, fs, uv, mats[1], w=np.array(ws), normals=nrm); print("hair cards", len(fs) // 2)
# ---- movement. All leg work is solved in the side plane, so planted paws do not slide
for p in rig.pose.bones: p.rotation_mode = "QUATERNION"
rest = {b.name: b.matrix_local.to_quaternion() for b in rig.data.bones}; kids = {n: v[0] for n, v in B.items()}
R = lambda a, v: (v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a)); yz = lambda p: (p[1], p[2]); sub2 = lambda a, b: (a[0] - b[0], a[1] - b[1]); add2 = lambda a, b: (a[0] + b[0], a[1] + b[1]); ang = lambda v: math.atan2(v[1], v[0]); wrap = lambda a: (a + math.pi) % math.tau - math.pi
rad_ = math.radians; sm = lambda t: t * t * (3 - 2 * t); sin, cos = lambda t: math.sin(math.tau * t), lambda t: math.cos(math.tau * t); short = [0]
def pose(pitch, legs, extra, lift=0, sway=0):
    """pitch: world pitch of pelvis, spine, chest, neck_1, neck_2, head. legs: name -> (pad y, pad z, pastern pitch, paw pitch, scapula). extra: bone -> (x, y, z) degrees"""
    G = {"root": 0.}
    for b, a in pitch.items(): G[b] = rad_(a)
    rt = (0, lift); piv = add2(yz(B["pelvis"][1]), rt); at = lambda j, base, base0, a: add2(base, R(a, sub2(yz(j), yz(base0))))
    chest0 = at(B["chest"][1], piv, B["spine"][1], G["spine"])
    for leg, (py, pz, past, paw, sc) in legs.items():
        s = leg[-1]; hind = leg.startswith("hind"); ch = HIND if hind else FRONT; J = [yz(p) for _, p in ch]; nm = [f"{b}_{s}" for b, _ in ch[:-1]]
        if not hind:
            top = at(ch[0][1], chest0, B["chest"][1], G["chest"]); G[nm[0]] = G["chest"] + rad_(sc); top = add2(top, R(G[nm[0]], sub2(J[1], J[0]))); J, nm = J[1:], nm[1:]
        else: top = at(ch[0][1], piv, B["pelvis"][1], G["pelvis"])
        pad0 = (J[3][0] - .052, .0027); pad = (pad0[0] + py, pz); G[nm[3]] = rad_(paw); foot = add2(pad, R(G[nm[3]], sub2(J[3], pad0))); G[nm[2]] = rad_(past); ank = add2(foot, R(G[nm[2]], sub2(J[2], J[3])))
        l1, l2 = math.dist(J[0], J[1]), math.dist(J[1], J[2]); t = sub2(ank, top); d = math.hypot(*t); short[0] = max(short[0], d - (l1 + l2) * .998); d = min(max(d, abs(l1 - l2) * 1.05), (l1 + l2) * .998)
        a = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))); bend = -1 if hind else 1; w1 = ang(t) + bend * a; knee = add2(top, (l1 * math.cos(w1), l1 * math.sin(w1))); u = (t[0] / math.hypot(*t) * d, t[1] / math.hypot(*t) * d); w2 = ang(sub2(add2(top, u), knee))
        G[nm[0]] = wrap(w1 - ang(sub2(J[1], J[0]))); G[nm[1]] = wrap(w2 - ang(sub2(J[2], J[1])))
    for n in B:
        p = rig.pose.bones[n]; par = kids[n]; g = G.get(n, G.get(par, 0) if n not in G else 0); G.setdefault(n, g); e = extra.get(n, (0, 0, 0)); a = wrap(G[n] - (G[par] if par else 0)) + rad_(e[0])
        q = Quaternion((0, 0, 1), rad_(e[2])) @ Quaternion((0, 1, 0), rad_(e[1])) @ Quaternion((1, 0, 0), a); p.rotation_quaternion = rest[n].inverted() @ q @ rest[n]; p.location = (0, 0, 0)
    rig.pose.bones["root"].location = rest["root"].inverted() @ V((sway, 0, lift))
def step(p, duty, stride, height, hind, reach=0.):
    p %= 1; fold, toe = (38, 62) if hind else (78, 58)
    if p < duty:
        t = p / duty; off = sm(max(0, (t - .72) / .28)); return (-stride / 2 + stride * t + reach, 0, (-8 if hind else -4) + (30 if hind else 22) * t ** 1.5, 44 * off, 13 - 26 * t)
    t = (p - duty) / (1 - duty); lift = math.sin(math.pi * t ** .8) ** 1.2; a, b = (22, 18)[not hind], (-8 if hind else -4); return (stride / 2 - stride * sm(t) + reach, height * lift, a + (b - a) * sm(t) + fold * lift, 44 * (1 - sm(min(1, t * 1.15))) + toe * lift * (1 - t) ** .5, -13 + 26 * sm(t))
def tailwag(t, base, amp, f): return {f"tail_{i}": (base * (i == 1), 0, amp * (.5 + .25 * i) * sin(f * t - .09 * i)) for i in range(1, 5)}
def blink(t, at, dur): k = max(0, 1 - abs((t - at) / dur)); return 82 * sm(min(1, k * 1.6))
def ears(a, b): return {q: v for s, n in ((1, "l"), (-1, "r")) for q, v in ((f"ear_1_{n}", (a, 0, 0)), (f"ear_2_{n}", (b, 0, 0)))}
def lids(e, a):
    for n in "lr": e[f"lid_{n}"] = (a, 0, 0)
    return e
def idle(t):
    br = sin(3 * t); look = 20 * (sm(min(1, max(0, (t - .30) / .09))) - sm(min(1, max(0, (t - .62) / .10)))); tilt = 9 * (sm(min(1, max(0, (t - .36) / .07))) - sm(min(1, max(0, (t - .58) / .08))))
    e = {**tailwag(t, 0, 9, 8), **ears(-1.5 * br, 2 * br), "neck_1": (0, 0, look * .3), "neck_2": (0, 0, look * .3), "head": (0, tilt, look * .4)}; e = lids(e, max(blink(t, .29, .035), blink(t, .72, .035))); ey = look * .5
    for n in "lr": e[f"eye_{n}"] = (0, 0, ey * (1 if t < .5 else .6))
    pose({"pelvis": .3 * br, "spine": .4 * br, "chest": -.7 * br, "neck_1": -1.2 * br, "neck_2": 0, "head": 1.0 * br}, {f"{l}_{s}": (0, 0, 0, 0, .8 * br) for l in ("hind", "front") for s in "lr"}, e, -.004 + .0012 * br, .003 * sin(t))
def gait(t, ph, duty, stride, h, lift, bob, sway, spine, headp, tail, earf):
    legs = {k: step(t - p, duty, stride, h * (1 if k[0] == "f" else .8), k[0] == "h", .004) for k, p in ph.items()}; b2 = cos(2 * t + .1)
    e = {**tailwag(t, tail, 9, 2), **ears(earf * sin(2 * t), earf * sin(2 * t - .15)), "pelvis": (0, sway * sin(t), sway * cos(t)), "spine": (0, 0, -sway * cos(t)), "chest": (0, -sway * .8 * sin(t), -sway * .5 * cos(t)), "neck_1": (0, 0, sway * .5 * cos(t))}
    pose({"pelvis": spine * b2, "spine": 0, "chest": -spine * b2, "neck_1": headp + 2 * b2, "neck_2": headp - b2, "head": headp * .3 - 1.5 * b2}, legs, lids(e, blink(t, .5, .08) if stride < .3 else 0), lift + bob * b2)
walk = lambda t: gait(t, {"hind_l": 0, "front_l": .25, "hind_r": .5, "front_r": .75}, .62, .235, .045, -.016, .003, 2.2, .8, 6, 4, 3)
trot = lambda t: gait(t, {"hind_l": 0, "front_r": .02, "hind_r": .5, "front_l": .52}, .46, .27, .070, -.019, .009, 1.2, .8, 2, -6, 8)
def run(t):
    f = cos(t + .02); legs = {"hind_l": step(t - .02, .30, .33, .085, True, -.02 ), "hind_r": step(t - .12, .30, .33, .085, True, -.02), "front_l": step(t - .50, .28, .33, .10, False, -.01), "front_r": step(t - .62, .28, .33, .10, False, -.01)}
    e = {**ears(16 * sin(t + .1), 20 * sin(t - .05)), **{f"tail_{i}": ((-14 if i == 1 else 0) + 8 * sin(t - .1 * i), 0, 5 * sin(t - .08 * i)) for i in range(1, 5)}}
    pose({"pelvis": 13 * f, "spine": 4 * f, "chest": -10 * f, "neck_1": 12 - 5 * f, "neck_2": 10 - 2 * f, "head": 3 + 3 * f}, legs, e, -.020 + .016 * sin(2 * t + .12))
rig.animation_data_create(); report = {}
for name, fn, n in (("idle", idle, 120), ("walk", walk, 30), ("trot", trot, 18), ("run", run, 14)):
    act = bpy.data.actions.new(name); rig.animation_data.action = act; short[0] = 0; last = {}
    for f in range(n + 1):
        fn(f / n)
        for p in rig.pose.bones:
            q = p.rotation_quaternion
            if p.name in last and last[p.name].dot(q) < 0: p.rotation_quaternion = -q
            last[p.name] = p.rotation_quaternion.copy(); p.keyframe_insert("rotation_quaternion", frame=f)
        rig.pose.bones["root"].keyframe_insert("location", frame=f)
    report[name] = round(short[0] * 1000, 1); tr = rig.animation_data.nla_tracks.new(); tr.name = name; tr.strips.new(name, 0, act); tr.mute = True
print("LEG TOO SHORT BY mm", report); rig.animation_data.action = None
for p in rig.pose.bones: p.rotation_quaternion = (1, 0, 0, 0); p.location = (0, 0, 0)
bpy.ops.object.select_all(action="DESELECT")
for o in parts: o.select_set(True)                                   # one body object, so fewer draw calls
body.select_set(True); bpy.context.view_layer.objects.active = body; bpy.ops.object.join()
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3]); bm.to_mesh(me); bm.free()      # tangents need triangles
S.world = None; bpy.ops.wm.save_as_mainfile(filepath=f"{W}/dog.blend"); bpy.ops.export_scene.gltf(filepath=GLB, export_animation_mode="NLA_TRACKS", export_tangents=True, export_image_format="AUTO", export_force_sampling=False)
print("TRIANGLES", {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH"}, "BONES", len(B))
