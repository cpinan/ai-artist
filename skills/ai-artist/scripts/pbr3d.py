"""Glossy stylised 3D with drawn textures, built by script in Blender and exported as .glb.

    blender -b --factory-startup --python-exit-code 1 --python my_models.py -- textures/ out/
    # my_models.py: sys.path.insert(0, "<this folder>"); from pbr3d import *

Few smooth main shapes, detail from textures (draw them with vec.py), lacquer coat, small lamps, glass and energy fields.
Metres, +Y forward (-Z in Godot), Z up. Every shape gets UVs in metres divided by the texture size, so rivets have one size everywhere."""
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from toon3d import lin, reset as _reset, export, shoot, PARTS, MATS  # noqa: F401


def reset():
    _reset()


def skin(name, colour="#ffffff", tex=None, metal=0, rough=.5, coat=0, normal=None, bump=1, glow=None, power=1, alpha=1, unlit=False, tint=None, repeat=(1, 1), both=False, coat_rough=.1):
    """Material. tex and normal are PNG paths. glow = colour or PNG path of the lamp parts. alpha < 1 or alpha='tex' = see-through.

    tint = multiply tex by this colour, so one white plate sheet serves every part. repeat = tile tex. both = visible from both sides: energy fields, planet rings.
    Colours are "#rrggbb" or a linear (r, g, b).
    Lacquer: metal .3 rough .3 coat 1. Bare metal: metal .9 rough .25. Glass: metal .1 rough .05 coat 1 alpha .9. Rock: rough .9."""
    if name in MATS:
        return MATS[name]
    m = MATS[name] = bpy.data.materials.new(name)
    m.use_nodes = True
    t, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]

    def image(p, data=False):
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(p), check_existing=True)
        if tuple(repeat) != (1, 1):
            u, g = t.nodes.new("ShaderNodeUVMap"), t.nodes.new("ShaderNodeMapping")
            g.inputs["Scale"].default_value = (*repeat, 1)
            t.links.new(u.outputs[0], g.inputs[0]), t.links.new(g.outputs[0], n.inputs[0])
        if data:
            n.image.colorspace_settings.name = "Non-Color"
        return n
    rgb = lambda c: lin(c) if isinstance(c, str) else (*c[:3], 1)
    b.inputs["Base Color"].default_value = rgb(colour)
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metal, rough
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = coat, coat_rough
    if tex:
        n = image(tex)
        if tint:
            x = t.nodes.new("ShaderNodeMix")
            x.data_type, x.blend_type = "RGBA", "MULTIPLY"
            x.inputs[0].default_value, x.inputs[7].default_value = 1, rgb(tint)
            t.links.new(n.outputs[0], x.inputs[6]), t.links.new(x.outputs[2], b.inputs["Base Color"])
        else:
            t.links.new(n.outputs[0], b.inputs["Base Color"])
        if alpha == "tex":
            t.links.new(n.outputs[1], b.inputs["Alpha"])
    if normal:
        n, k = image(normal, True), t.nodes.new("ShaderNodeNormalMap")
        k.inputs[0].default_value = bump
        t.links.new(n.outputs[0], k.inputs[1]), t.links.new(k.outputs[0], b.inputs["Normal"])
    if glow:
        b.inputs["Emission Strength"].default_value = power
        if isinstance(glow, tuple) or str(glow).startswith("#"):
            b.inputs["Emission Color"].default_value = rgb(glow)
        else:
            t.links.new(image(glow).outputs[0], b.inputs["Emission Color"])
    if unlit:
        b.inputs["Base Color"].default_value, b.inputs["Specular IOR Level"].default_value = (0, 0, 0, 1), 0
    if alpha != 1:
        m.surface_render_method = "BLENDED"
        if alpha != "tex":
            b.inputs["Alpha"].default_value = alpha
    m.use_backface_culling = not both
    return m


def lamp(colour, power=1.1):
    """Power 1 keeps the colour. Far above 1 it turns white or shifts: amber to yellow, mint to cyan."""
    return skin(f"lamp_{colour.lstrip('#')}", colour, glow=colour, power=power, unlit=True)


def add(verts, faces, uvs, mat, at=(0, 0, 0), turn=(0, 0, 0), sharp=35, name="part"):
    me = bpy.data.meshes.new(name)
    me.from_pydata([Vector(v) for v in verts], [], faces)
    layer = me.uv_layers.new(name="UVMap")
    for p, q in zip(me.polygons, uvs):
        for l, uv in zip(p.loop_indices, q):
            layer.data[l].uv = uv
    me.transform(Matrix.Translation(at) @ Euler([math.radians(v) for v in turn]).to_matrix().to_4x4())
    me.materials.append(mat)
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(sharp))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    PARTS.append(o)
    return o


def surface(rings, mat, at=(0, 0, 0), turn=(0, 0, 0), uv=(1, 1), wrap=None, caps=True, closed=True, sharp=35, sides_uv=False):
    """Skin over a list of rings with the same number of points. wrap = how often the texture goes around; uv = texture size in metres.

    sides_uv = the texture stands upright on the left and on the right side, so words read correctly on both. Rings must start at the bottom.
    Without caps the outside must be listed with growing y; a profile that then goes back in y is an inside wall."""
    n, V, F, U = len(rings[0]), [tuple(p) for r in rings for p in r], [], []
    around = max(sum(math.dist(r[j], r[(j + 1) % n]) for j in range(n)) for r in rings)
    k, y = wrap or max(1, round(around / uv[0])), [0]
    for a, b in zip(rings, rings[1:]):
        y.append(y[-1] + sum(math.dist(p, q) for p, q in zip(a, b)) / n / uv[1])
    for i in range(len(rings) - 1):
        for j in range(n if closed else n - 1):
            q = (j + 1) % n
            F.append((i * n + j, (i + 1) * n + j, (i + 1) * n + q, i * n + q))
            if sides_uv:
                left = j >= n / 2
                h = [abs(1 - abs(2 * e / n - 1)) for e in (j, j + 1)]
                d = -1 if left else 1
                U.append([(d * y[i], h[0]), (d * y[i + 1], h[0]), (d * y[i + 1], h[1]), (d * y[i], h[1])])
            else:
                U.append([(j / n * k, y[i]), (j / n * k, y[i + 1]), ((j + 1) / n * k, y[i + 1]), ((j + 1) / n * k, y[i])])
    if caps and closed:
        for i, order in ((0, -1), (len(rings) - 1, 1)):
            r = rings[i]
            if max(math.dist(p, r[0]) for p in r) > 1e-4:
                c = Vector(map(sum, zip(*r))) / n
                F.append(tuple(range(i * n, i * n + n))[::order])
                U.append([((r[j][0] - c[0]) / uv[0], (r[j][2] - c[2]) / uv[1]) for j in range(n)][::order])
    o = add(V, F, U, mat, sharp=sharp)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-5)
    if closed and caps:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data), bm.free()
    o.data.transform(Matrix.Translation(at) @ Euler([math.radians(v) for v in turn]).to_matrix().to_4x4())
    return o


def hull(sections, mat, sides=28, square=2.6, steps=5, **k):
    """Smooth body along Y. sections = [(y, half width, half height, z centre)]; square 2 = round, 4 = almost a box."""
    out = []
    for i in range(len(sections) - 1):
        p = [sections[max(0, min(len(sections) - 1, i + d))] for d in (-1, 0, 1, 2)]
        for s in range(steps + (i == len(sections) - 2)):
            t = s / steps
            out.append([.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(*p)])
    rings = []
    for y, w, h, z in out:
        r = []
        for j in range(sides):
            a = 2 * math.pi * j / sides - math.pi / 2
            c, s = math.cos(a), math.sin(a)
            r.append((max(w, 0) * math.copysign(abs(c) ** (2 / square), c), y, z + max(h, 0) * math.copysign(abs(s) ** (2 / square), s)))
        rings.append(r)
    return surface(rings, mat, **k)


def lathe(profile, mat, at=(0, 0, 0), turn=(0, 0, 0), sides=24, **k):
    """Turned part around Y. profile = [(y, radius)]. For engines go back inside: the last points may have a smaller y again."""
    return surface([[(r * math.sin(2 * math.pi * j / sides), y, -r * math.cos(2 * math.pi * j / sides)) for j in range(sides)] for y, r in profile], mat, at, turn, **k)


def sphere(r, mat, at=(0, 0, 0), turn=(0, 0, 0), sides=32, wrap=1, scale=(1, 1, 1)):
    """Ball with poles up and down, so banded planet textures (2:1) fit."""
    m, V, F, U = sides // 2, [], [], []
    for i in range(m + 1):
        b = math.pi * i / m
        V += [(r * scale[0] * math.sin(b) * math.cos(2 * math.pi * j / sides), r * scale[1] * math.sin(b) * math.sin(2 * math.pi * j / sides), -r * scale[2] * math.cos(b)) for j in range(sides)]
    for i in range(m):
        for j in range(sides):
            q, u, w = (j + 1) % sides, j / sides * wrap, (j + 1) / sides * wrap
            f, g = [i * sides + j, i * sides + q, (i + 1) * sides + q, (i + 1) * sides + j], [(u, i / m), (w, i / m), (w, (i + 1) / m), (u, (i + 1) / m)]
            if i == 0:
                f, g = [f[0], f[2], f[3]], [g[0], g[2], g[3]]
            elif i == m - 1:
                f, g = f[:3], g[:3]
            F.append(tuple(f)), U.append(g)
    return add(V, F, U, mat, at, turn, 80)


def torus(r, thick, mat, at=(0, 0, 0), turn=(0, 0, 0), sides=40, tube=12, wrap=12, flat=1):
    """Ring around Z. flat < 1 makes a band."""
    V = [((r + thick * math.cos(b)) * math.cos(a), (r + thick * math.cos(b)) * math.sin(a), thick * flat * math.sin(b)) for a in (2 * math.pi * i / sides for i in range(sides)) for b in (2 * math.pi * j / tube for j in range(tube))]
    F, U = [], []
    for i in range(sides):
        for j in range(tube):
            p, q = (i + 1) % sides, (j + 1) % tube
            F.append((i * tube + j, p * tube + j, p * tube + q, i * tube + q))
            U.append([(i / sides * wrap, j / tube), ((i + 1) / sides * wrap, j / tube), ((i + 1) / sides * wrap, (j + 1) / tube), (i / sides * wrap, (j + 1) / tube)])
    return add(V, F, U, mat, at, turn, 50)


def box(size, mat, at=(0, 0, 0), turn=(0, 0, 0), bevel=.03, uv=(1, 1), fit=False, taper=(1, 1)):
    """Bevelled box. Texture by metres (uv), or fit=True = the whole texture once on every side: labels, signs."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        k = taper if v.co.z > 0 else (1, 1)
        v.co = Vector((v.co.x * size[0] * k[0], v.co.y * size[1] * k[1], v.co.z * size[2]))
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES", profile=.7, clamp_overlap=True)
    layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = [abs(x) for x in f.normal]
        ax = n.index(max(n))
        for l in f.loops:
            c = l.vert.co
            p, w = ((c.y * (1 if f.normal.x > 0 else -1), c.z), (size[1], size[2])) if ax == 0 else ((c.x * (-1 if f.normal.y > 0 else 1), c.z), (size[0], size[2])) if ax == 1 else ((c.x, c.y), (size[0], size[1]))
            l[layer].uv = (p[0] / w[0] + .5, p[1] / w[1] + .5) if fit else (p[0] / uv[0] + .5, p[1] / uv[1] + .5)
    me = bpy.data.meshes.new("box")
    bm.to_mesh(me), bm.free()
    me.transform(Matrix.Translation(at) @ Euler([math.radians(v) for v in turn]).to_matrix().to_4x4())
    me.materials.append(mat), me.shade_smooth(), me.set_sharp_from_angle(angle=math.radians(50))
    o = bpy.data.objects.new("box", me)
    bpy.context.scene.collection.objects.link(o)
    PARTS.append(o)
    return o


def wing(root, tip, mat, thick=(.16, .06), uv=(1, 1), mirror=True):
    """Wing or fin. root and tip = [(x, y, z) back edge, (x, y, z) front edge]. Thin rounded edges."""
    for side in ((1, -1) if mirror else (1,)):
        rings = []
        for (a, b), t in ((root, thick[0]), (tip, thick[1])):
            a, b = Vector(a), Vector(b)
            up = (b - a).cross(Vector(tip[0]) - Vector(root[0])).normalized() * t / 2
            rings.append([a + up * .2, a.lerp(b, .3) + up, a.lerp(b, .75) + up * .9, b + up * .2, b - up * .2, a.lerp(b, .75) - up * .9, a.lerp(b, .3) - up, a - up * .2])
        surface([[(p.x * side, p.y, p.z) for p in r] for r in rings], mat, uv=uv, sharp=40)


def sheet(w, h, mat, at=(0, 0, 0), turn=(0, 0, 0)):
    """One picture on a flat plate that faces -Y: energy field, screen, decal."""
    return add([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [(0, 1, 2, 3)], [[(0, 0), (1, 0), (1, 1), (0, 1)]], mat, at, turn)


def disc(r0, r1, mat, at=(0, 0, 0), turn=(0, 0, 0), sides=64):
    """Flat ring with the texture from the inner to the outer edge: planet rings."""
    V = [(r * math.cos(2 * math.pi * j / sides), r * math.sin(2 * math.pi * j / sides), 0) for r in (r0, r1) for j in range(sides)]
    F = [(j, sides + j, sides + (j + 1) % sides, (j + 1) % sides) for j in range(sides)]
    return add(V, F, [[(0, j / sides), (1, j / sides), (1, (j + 1) / sides), (0, (j + 1) / sides)] for j in range(sides)], mat, at, turn)


def rock(r, mat, at=(0, 0, 0), detail=3, rough=.16, chips=9, seed=1, scale=(1, 1, 1), flat=True):
    """Rock with flat cut sides. UVs wrap around, so crater and lava textures work."""
    rnd, bm = random.Random(seed), bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=r)
    cuts = [(Vector([rnd.gauss(0, 1) for _ in range(3)]).normalized(), rnd.uniform(.68, .9) * r) for _ in range(chips)]
    for v in bm.verts:
        for n, d in cuts:
            v.co -= n * max(0, v.co.dot(n) - d)
        v.co = Vector(a * b for a, b in zip(v.co, scale)) * (1 + rnd.uniform(-rough, rough) * .35)
    layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        c = f.calc_center_median()
        base = math.atan2(c.y, c.x)
        for l in f.loops:
            p = l.vert.co
            a = math.atan2(p.y, p.x)
            a += 2 * math.pi * round((base - a) / (2 * math.pi))
            l[layer].uv = (a / math.pi, p.z / r * .5 + .5)
    me = bpy.data.meshes.new("rock")
    bm.to_mesh(me), bm.free()
    me.transform(Matrix.Translation(at)), me.materials.append(mat)
    me.shade_flat() if flat else me.shade_smooth()
    o = bpy.data.objects.new("rock", me)
    bpy.context.scene.collection.objects.link(o)
    PARTS.append(o)
    return o


def finish(name, ground=False):
    """Join all parts since the last finish() into one mesh with one surface per material. ground = put its lowest point at 0."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in PARTS:
        o.select_set(True)
    bpy.context.view_layer.objects.active = PARTS[0]
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    if ground:
        o.data.transform(Matrix.Translation((0, 0, -min(v.co.z for v in o.data.vertices))))
    o.name = o.data.name = name
    PARTS.clear()
    return o


def studio(path, sky="#5a5f9c", ground="#2a2148", key="#ffffff", rim=("#ff7a5a", "#4ff0d0"), sun=2.4, power=1.0):
    """Light for glossy models: an environment picture with soft boxes to reflect, one warm and one cool rim, and a sun.

    Writes the picture to `path` (.hdr), so Godot can use the same one as a panorama sky."""
    import numpy as np
    W, H = 1024, 512
    y, x = np.mgrid[0:H, 0:W]
    t = (y / H)[..., None]                                   # 0 = down, 1 = up
    a = np.array(lin(ground)) * (1 - t) + np.array(lin(sky)) * t
    s = lambda v, a0, a1, e: 1 / (1 + np.exp(-(v - a0) / e)) * 1 / (1 + np.exp((v - a1) / e))
    for x0, x1, y0, y1, c, k in ((90, 330, 390, 470, key, 7), (560, 700, 330, 400, key, 3.5), (400, 440, 190, 400, rim[0], 2.6), (890, 930, 190, 400, rim[1], 2.2), (0, 1024, 258, 264, key, .8)):
        a = a + (s(x, x0, x1, 5) * s(y, y0, y1, 5))[..., None] * np.array(lin(c)) * k
    a[..., 3] = 1
    im = bpy.data.images.new("studio", W, H, float_buffer=True)
    im.pixels.foreach_set(a.astype("float32").ravel())
    im.filepath_raw, im.file_format = str(path), "HDR"
    im.save()
    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new("studio")
    sc.world.use_nodes = True
    n = sc.world.node_tree
    e = n.nodes.new("ShaderNodeTexEnvironment")
    e.image = im
    n.links.new(e.outputs[0], n.nodes["Background"].inputs[0])
    n.nodes["Background"].inputs[1].default_value = power
    d = bpy.data.lights.new("sun", "SUN")
    d.energy, d.angle = sun, .05
    o = bpy.data.objects.new("sun", d)
    o.rotation_euler = [math.radians(v) for v in (48, -10, -32)]
    sc.collection.objects.link(o)
