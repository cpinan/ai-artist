"""Low-poly toon models with an ink outline, built by script in Blender and exported as .glb.

    blender -b --factory-startup --python-exit-code 1 --python my_models.py -- out/
    # my_models.py: sys.path.insert(0, "<this folder>"); from toon3d import *

Units are metres, +Y is forward (-Z in Godot), Z is up. Build parts, then finish("name") joins them, adds the
outline and returns one object. The outline is a black shell with its faces turned inwards: it works in every engine
that hides back faces, with no shader."""
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Vector

PARTS, MATS = [], {}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    PARTS.clear(), MATS.clear()


def lin(c):
    v = [int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v] + [1]


def mat(colour, glow=0, alpha=1):
    """One flat colour. glow > 0 makes a lamp."""
    k = (colour, glow, alpha)
    if k not in MATS:
        m = MATS[k] = bpy.data.materials.new(f"{'glow' if glow else 'flat'}_{colour.lstrip('#')}")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = lin(colour) if not glow else (0, 0, 0, 1)
        b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = 1, 0
        if glow:
            b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = lin(colour), glow
        if alpha < 1:
            b.inputs["Alpha"].default_value, m.surface_render_method = alpha, "BLENDED"
        m.diffuse_color, m.use_backface_culling = lin(colour), True
    return MATS[k]


def put(bm, at, turn, colour, bevel, line, glow, name, alpha=1):
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, affect="EDGES", profile=.5, clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me), bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.transform(Euler([math.radians(v) for v in turn]).to_matrix().to_4x4())
    o.location = at
    me.materials.append(mat(colour, glow, alpha))
    o["line"] = line
    PARTS.append(o)
    return o


def block(size, at=(0, 0, 0), colour="#888888", turn=(0, 0, 0), bevel=.03, line=1, glow=0, taper=(1, 1)):
    """Box. taper = size of the top (+Z) face compared with the bottom, in x and y."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        k = taper if v.co.z > 0 else (1, 1)
        v.co = Vector((v.co.x * size[0] * k[0], v.co.y * size[1] * k[1], v.co.z * size[2]))
    return put(bm, at, turn, colour, bevel, line, glow, "block")


def tube(r1, r2, length, at=(0, 0, 0), colour="#888888", turn=(0, 0, 0), sides=12, bevel=0, line=1, glow=0):
    """Cylinder or cone along Z. r1 = bottom radius, r2 = top radius."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=r1, radius2=r2, depth=length)
    return put(bm, at, turn, colour, bevel, line, glow, "tube")


def ball(r, at=(0, 0, 0), colour="#888888", scale=(1, 1, 1), turn=(0, 0, 0), detail=2, line=1, glow=0, rough=0, seed=1):
    """Sphere of triangles. rough > 0 makes a rock."""
    import random
    bm, rnd = bmesh.new(), random.Random(seed)
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=r)
    for v in bm.verts:
        v.co = Vector(a * b for a, b in zip(v.co, scale)) * (1 + rough * rnd.uniform(-1, 1))
    return put(bm, at, turn, colour, 0, line, glow, "ball")


def ring(r, thick, at=(0, 0, 0), colour="#888888", turn=(0, 0, 0), sides=24, tube_sides=6, line=1, glow=0, alpha=1):
    """Ring lying flat (around Z)."""
    bm, g = bmesh.new(), []
    for i in range(sides):
        a = 2 * math.pi * i / sides
        g.append([bm.verts.new(((r + thick * math.cos(b)) * math.cos(a), (r + thick * math.cos(b)) * math.sin(a), thick * math.sin(b))) for b in (2 * math.pi * j / tube_sides for j in range(tube_sides))])
    for i in range(sides):
        for j in range(tube_sides):
            bm.faces.new((g[i][j], g[(i + 1) % sides][j], g[(i + 1) % sides][(j + 1) % tube_sides], g[i][(j + 1) % tube_sides]))
    return put(bm, at, turn, colour, 0, line, glow, "ring", alpha)


def plate(points, thick, at=(0, 0, 0), colour="#888888", turn=(90, 0, 0), bevel=0, line=1, glow=0):
    """Flat shape from 2D points (x, height), standing up and seen from the back (-Y): wings, signs, icons, stripes."""
    bm = bmesh.new()
    lo, hi = [bm.verts.new((x, y, -thick / 2)) for x, y in points], [bm.verts.new((x, y, thick / 2)) for x, y in points]
    bm.faces.new(lo[::-1]), bm.faces.new(hi)
    for i in range(len(points)):
        j = (i + 1) % len(points)
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return put(bm, at, turn, colour, bevel, line, glow, "plate")


def stripes(w, h, thick, at, colour="#f6c619", dark="#17172a", n=6):
    """Warning board: a yellow plate with real dark stripes, on both faces."""
    block((w, thick, h), at, colour, bevel=0)
    k = w / n
    for i in range(-1, n + 1):
        q = []
        for x, y in ((i * k, 0), (i * k + k / 2, 0), (i * k + k / 2 + h * .6, h), (i * k + h * .6, h)):
            q.append((x, y))
        q = clip(clip(q, 0, 1), w, -1)
        if len(q) > 2:
            plate([(x - w / 2, y - h / 2) for x, y in q], thick + .012, at, dark, line=0)


def clip(poly, x0, side):
    out = []
    for i, a in enumerate(poly):
        b = poly[(i + 1) % len(poly)]
        ia, ib = (a[0] - x0) * side >= 0, (b[0] - x0) * side >= 0
        if ia:
            out.append(a)
        if ia != ib:
            t = (x0 - a[0]) / (b[0] - a[0])
            out.append((x0, a[1] + t * (b[1] - a[1])))
    return out


def finish(name, line=.035, ink="#0b0a14"):
    """Join all parts since the last finish() into one object, with an ink outline of this width in metres."""
    black, shells = mat(ink), []
    for o in PARTS:
        if not o["line"]:
            continue
        me = o.data.copy()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
        bm.normal_update()
        moves = []
        for v in bm.verts:                                  # move every face outwards by the same distance, so corners stay sharp
            f = [x.normal for x in v.link_faces]
            n = v.normal
            k = max(.45, min((n.dot(x) for x in f), default=1))
            moves.append(n * line * o["line"] / k)
        for v, m in zip(bm.verts, moves):
            v.co += m
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        bm.to_mesh(me), bm.free()
        me.materials.clear(), me.materials.append(black)
        s = bpy.data.objects.new("shell", me)
        s.location = o.location
        bpy.context.scene.collection.objects.link(s)
        shells.append(s)
    bpy.ops.object.select_all(action="DESELECT")
    for o in PARTS + shells:
        o.select_set(True)
    bpy.context.view_layer.objects.active = PARTS[0]
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.name = o.data.name = name
    PARTS.clear()
    return o


def export(objects, out):
    """One .glb per object, placed at 0,0,0. Prints size and triangles."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for o in objects:
        at, o.location = o.location.copy(), (0, 0, 0)
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(out / f"{o.name}.glb"), use_selection=True, export_apply=True)
        o.location = at
        o.data.calc_loop_triangles()
        print(f"MODEL {o.name}: {len(o.data.loop_triangles)} triangles, {' x '.join(f'{v:.2f}' for v in o.dimensions)} m, {len(o.data.materials)} materials")


def light(sun=2.6, sky=.95, turn=(48, -14, -28), sky_colour="#dfe2ff"):
    """Flat toon light: one hard sun without shadows, and even light from everywhere."""
    s = bpy.context.scene
    d = bpy.data.lights.new("sun", "SUN")
    d.energy, d.use_shadow = sun, False
    o = bpy.data.objects.new("sun", d)
    o.rotation_euler = [math.radians(v) for v in turn]
    s.collection.objects.link(o)
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    b = s.world.node_tree.nodes.get("Background")
    b.inputs[0].default_value, b.inputs[1].default_value = lin(sky_colour), sky


def shoot(path, at, look, size=(1280, 720), lens=35, ortho=None, clear=True):
    s = bpy.context.scene
    c = bpy.data.cameras.new("cam")
    o = bpy.data.objects.new("cam", c)
    s.collection.objects.link(o)
    o.location, c.lens, c.clip_end = at, lens, 5000
    if ortho:
        c.type, c.ortho_scale = "ORTHO", ortho
    o.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    s.camera, s.render.resolution_x, s.render.resolution_y = o, *size
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples = 32
    s.view_settings.view_transform, s.render.film_transparent = "Standard", clear
    s.render.image_settings.file_format, s.render.image_settings.color_mode = "PNG", "RGBA"
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def fade(colour, start, end):
    """Distance: every material turns into the air colour between start and end metres from the camera."""
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        t = m.node_tree
        out = next((n for n in t.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if not out or not out.inputs[0].links:
            continue
        was = out.inputs[0].links[0].from_socket
        cam, r, e, x = t.nodes.new("ShaderNodeCameraData"), t.nodes.new("ShaderNodeMapRange"), t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeMixShader")
        r.inputs[1].default_value, r.inputs[2].default_value, e.inputs[0].default_value = start, end, lin(colour)
        t.links.new(cam.outputs["View Distance"], r.inputs[0]), t.links.new(r.outputs[0], x.inputs[0])
        t.links.new(was, x.inputs[1]), t.links.new(e.outputs[0], x.inputs[2]), t.links.new(x.outputs[0], out.inputs[0])
