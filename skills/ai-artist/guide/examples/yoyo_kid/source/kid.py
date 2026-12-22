"""Original low-poly kid with a cap, a backpack and a yo-yo. Rigid parts, one surface, flat colours from one small swatch picture.

    blender -b --factory-startup --python-exit-code 1 --python kid.py -- views/ still"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path.home() / ".claude/skills/ai-artist/scripts"))
import toon3d as T                                          # noqa: E402

CAP, CREAM, HAIR, SKIN, INK = "#f07f23", "#fbeecb", "#4a2c1c", "#f3bd8b", "#16121c"
TEAL, MUSTARD, WHITE, RED, PURPLE, PURPLE2, WOOD = "#1fa39b", "#dda52c", "#ffffff", "#d8362f", "#7a4bb5", "#5b3590", "#b9763a"
BONES = ["body", "head", "arm_r", "arm_l", "leg_r", "leg_l", "foot_r", "foot_l", "yoyo"]
LINE = .011
BLUSH, SHADE = "#ee9a78", "#d9762a"


def tag(o, bone, colours, smooth=False):
    """Remember colour and bone in the mesh itself: both survive joining and the outline copy."""
    me = o.data
    c = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    for p in me.polygons:
        p.use_smooth = smooth
        k = T.lin(colours if isinstance(colours, str) else colours[p.index])
        for i in p.loop_indices:
            c.data[i].color = k
    a = me.attributes.new("bone", "INT", "POINT")
    for d in a.data:
        d.value = BONES.index(bone)
    return o


def loft(rings, colours, bone, sides=12, at=(0, 0, 0), turn=(0, 0, 0), line=1, smooth=False, square=2.0):
    """Rings (z, rx, ry, dx, dy) from bottom to top. One colour, or one per band. square > 2 makes the rings boxier."""
    bm, g = bmesh.new(), []
    for z, rx, ry, *d in rings:
        dx, dy = d or (0, 0)
        row = []
        for i in range(sides):
            a = 2 * math.pi * (i + .5) / sides
            c, s = math.cos(a), math.sin(a)
            row.append(bm.verts.new((dx + rx * math.copysign(abs(c) ** (2 / square), c), dy + ry * math.copysign(abs(s) ** (2 / square), s), z)))
        g.append(row)
    n = len(rings) - 1
    cols = [colours] * n if isinstance(colours, str) else colours
    out = []
    bm.faces.new(g[0][::-1]), out.append(cols[0])
    for k in range(n):
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((g[k][i], g[k][j], g[k + 1][j], g[k + 1][i])), out.append(cols[k])
    bm.faces.new(g[-1]), out.append(cols[-1])
    return tag(T.put(bm, at, turn, INK, 0, line, 0, "loft"), bone, out, smooth)


def egg(r, at, colour, bone, scale=(1, 1, 1), turn=(0, 0, 0), sides=10, bands=6, line=1, smooth=True):
    rings = []
    for k in range(bands + 1):
        a = math.pi * (.06 + .88 * k / bands) - math.pi / 2
        rings.append((r * math.sin(a) * scale[2], r * math.cos(a) * scale[0], r * math.cos(a) * scale[1]))
    return loft(rings, colour, bone, sides, at, turn, line, smooth)


def ribbon(points, wide, thick, colour, bone, line=1):
    """Flat band along points; wide runs along x."""
    bm, g = bmesh.new(), []
    P = [Vector(p) for p in points]
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        n = d.cross(Vector((1, 0, 0))).normalized() * thick / 2
        x = Vector((wide / 2, 0, 0))
        g.append([bm.verts.new(p + v) for v in (-x - n, x - n, x + n, -x + n)])
    bm.faces.new(g[0][::-1]), bm.faces.new(g[-1])
    for a, b in zip(g, g[1:]):
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((a[i], a[j], b[j], b[i]))
    return tag(T.put(bm, (0, 0, 0), (0, 0, 0), INK, 0, line, 0, "ribbon"), bone, colour)


HEAD, HR = Vector((0, .01, .86)), (.235, .215, .205)        # centre and half sizes of the head


def on_face(x, z, lift=0.0):
    """Point on the front of the head."""
    u, w = x / HR[0], (z - HEAD.z) / HR[2]
    return Vector((x, HEAD.y + HR[1] * math.sqrt(max(0, 1 - u * u - w * w)) + lift, z))


def spot(p, rx, rz, colour):
    """Flat oval on the face, bent to the shape of the head."""
    bm = bmesh.new()
    vs = []
    for i in range(12):
        a = 2 * math.pi * i / 12
        vs.append(bm.verts.new(on_face(p.x + rx * math.cos(a), p.z + rz * math.sin(a), .006)))
    mid = bm.verts.new(on_face(p.x, p.z, .008))
    for i in range(12):
        bm.faces.new((mid, vs[(i + 1) % 12], vs[i]))
    o = T.put(bm, (0, 0, 0), (0, 0, 0), INK, 0, 0, 0, "spot")
    if o.data.polygons[0].normal.y < 0:
        o.data.flip_normals()
    return tag(o, "head", colour)


def build():
    T.reset()
    # head
    egg(1, HEAD, SKIN, "head", HR, sides=12, bands=7)
    for s in (-1, 1):
        egg(.05, HEAD + Vector((s * .232, -.012, -.035)), SKIN, "head", (.7, .8, 1.1), sides=6, bands=3)
        p = on_face(s * .082, .848)
        spot(p, .023, .046, INK)
        p = on_face(s * .142, .782)
        spot(p, .032, .018, BLUSH)
    egg(.021, on_face(0, .812, .004), SKIN, "head", (1.1, .9, .8), sides=6, bands=3, line=.55)
    bm = bmesh.new()                                        # smile: a flat curved strip
    row = [[bm.verts.new(on_face(x, .757 + 8 * x * x + d * (1.2 - 14 * abs(x)), .006)) for d in (-.0065, .0065)] for x in (-.052, -.03, 0, .03, .052)]
    for p, q in zip(row, row[1:]):
        bm.faces.new((q[0], p[0], p[1], q[1]))
    o = T.put(bm, (0, 0, 0), (0, 0, 0), INK, 0, 0, 0, "smile")
    if o.data.polygons[0].normal.y < 0:
        o.data.flip_normals()
    tag(o, "head", INK)
    # hair: a larger egg moved back, so the face comes out in front, and tufts below the cap
    egg(1, HEAD + Vector((0, -.045, .012)), HAIR, "head", (.248, .215, .2), sides=10, bands=5, smooth=False)
    for x, y, z, r, l, tx, ty in ((-.222, .055, .86, .042, .13, 176, 6), (.222, .055, .86, .042, .13, 176, -6),
                                  (-.155, -.165, .71, .06, .12, 190, 10), (-.055, -.2, .69, .06, .13, 190, 4), (.055, -.2, .7, .06, .12, 190, -4), (.155, -.165, .71, .06, .12, 190, -10),
                                  (-.135, .168, .925, .04, .085, 172, 10), (-.06, .2, .93, .04, .08, 170, -10), (.1, .185, .925, .04, .095, 172, -12)):
        tag(T.tube(r, .004, l, (x, y, z), HAIR, (tx, ty, 0), sides=4), "head", HAIR)
    # cap, turned sideways
    turn = 32
    c = Vector((0, -.012, .955))
    loft([(0, .262, .25), (.055, .262, .25), (.15, .208, .2), (.218, .075, .072)], [SHADE, CAP, CAP], "head", 11, c, (5, 0, turn))
    egg(.024, c + Matrix.Rotation(math.radians(5), 3, "X") @ Vector((0, 0, .221)), CREAM, "head", (1, 1, .7), sides=4, bands=2, line=0)
    pts = [(.2 * math.cos(a), .2 * math.sin(a) * .95) for a in (math.pi * k / 7 for k in range(8))]
    brim = [(x, y + .15) for x, y in pts] + [(-.2, .06), (.2, .06)]
    o = T.plate(brim, .022, (0, 0, 0), CREAM, (0, 0, 0))
    for v in o.data.vertices:                               # the brim bends down at the sides
        v.co.z -= 1.1 * v.co.x ** 2 + .1 * max(0, v.co.y - .2)
    o.data.transform(Matrix.Translation(c + Vector((0, 0, .02))) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(5), 4, "X"))
    tag(o, "head", CREAM)
    # shirt with stripes, neck, shorts
    loft([(.62, .06, .055), (.7, .06, .055)], SKIN, "body", 6, line=0)
    loft([(.335, .152, .118), (.385, .16, .124), (.435, .16, .124), (.485, .156, .12), (.535, .148, .114), (.585, .134, .104), (.64, .098, .08)],
         [TEAL, CREAM, TEAL, CREAM, TEAL, CREAM], "body", 10, square=2.5)
    loft([(.265, .15, .118), (.35, .156, .122)], MUSTARD, "body", 10, square=2.5)
    for s, n in ((1, "r"), (-1, "l")):
        leg, foot, arm = f"leg_{n}", f"foot_{n}", f"arm_{n}"
        x = s * .078
        loft([(.185, .074, .084), (.3, .07, .08)], MUSTARD, leg, 8, (x, 0, 0), square=2.4)
        loft([(.1, .041, .041), (.2, .044, .044)], SKIN, leg, 6, (x, 0, 0), line=.8, smooth=True)
        loft([(.06, .046, .046), (.135, .048, .048)], WHITE, foot, 6, (x, 0, 0), line=.8)
        loft([(0, .062, .108, 0, .03), (.022, .064, .11, 0, .03)], WHITE, foot, 8, (x, 0, 0), square=2.6)
        loft([(.022, .06, .105, 0, .03), (.055, .058, .098, 0, .026), (.085, .05, .062, 0, .0)], RED, foot, 8, (x, 0, 0), square=2.5)
        # arm: built hanging down from the shoulder, then turned outwards
        q = Matrix.Translation((s * .125, 0, .6)) @ Matrix.Rotation(math.radians(-s * 24), 4, "Y")
        for o in (loft([(-.12, .058, .058), (-.08, .058, .058), (-.02, .054, .054), (.025, .03, .032)], [TEAL, CREAM, TEAL], arm, 8),
                  loft([(-.21, .034, .034), (-.1, .037, .037)], SKIN, arm, 6, line=.8, smooth=True),
                  egg(.05, (0, .005, -.235), SKIN, arm, (.9, 1, 1.05), sides=8, bands=3),
                  egg(.021, (-s * .035, .036, -.222), SKIN, arm, (.9, 1, 1.3), (30, 0, 0), sides=6, bands=2, line=0)):
            o.data.transform(q @ Matrix.Translation(o.location))
            o.location = (0, 0, 0)
        # strap: from the pack, over the shoulder and back under the arm
        ribbon([(s * .092, -.12, .6), (s * .092, -.035, .665), (s * .093, .055, .645), (s * .098, .118, .555), (s * .108, .13, .45), (s * .12, .1, .39)], .036, .014, PURPLE, "body")
    # yo-yo on a string, below the right hand
    hand = Matrix.Translation((.125, 0, .6)) @ Matrix.Rotation(math.radians(-24), 4, "Y") @ Vector((0, .02, -.27))
    y = hand + Vector((.012, .01, -.15))
    tag(T.tube(.0045, .0045, .15, (hand + y) / 2, CREAM, sides=3, line=0), "yoyo", CREAM)
    for s in (-1, 1):
        tag(T.tube(.05, .042, .022, y + Vector((s * .017, 0, 0)), WOOD, (0, s * 90, 0), sides=8), "yoyo", WOOD)
        tag(T.tube(.02, .02, .006, y + Vector((s * .03, 0, 0)), RED, (0, 90, 0), sides=5, line=0), "yoyo", RED)
    # backpack
    tag(T.block((.25, .11, .23), (0, -.178, .465), PURPLE, bevel=.03), "body", PURPLE)
    tag(T.block((.27, .13, .1), (0, -.182, .575), PURPLE2, bevel=0, taper=(.84, .74)), "body", PURPLE2)
    tag(T.block((.17, .05, .11), (0, -.243, .425), PURPLE2, bevel=0, line=0, taper=(.85, .8)), "body", PURPLE2)
    tag(T.block((.04, .02, .05), (0, -.25, .525), CREAM, bevel=0, line=0), "body", CREAM)

    paper = T.mat("#ffffff")                                 # parts get a white material, so only outline faces keep the ink one
    for o in T.PARTS:
        o.data.materials.clear(), o.data.materials.append(paper)
    count = {}
    for o in T.PARTS:
        o.data.calc_loop_triangles()
        k = BONES[o.data.attributes["bone"].data[0].value]
        count[k] = count.get(k, 0) + len(o.data.loop_triangles) * (2 if o["line"] else 1)
    kid = T.finish("yoyo_kid", LINE, INK)
    me = kid.data
    ink = next(i for i, m in enumerate(me.materials) if m == T.mat(INK))
    c = me.color_attributes["Col"]
    for p in me.polygons:
        if p.material_index == ink:
            p.use_smooth = False
            for i in p.loop_indices:
                c.data[i].color = T.lin(INK)
    kid["parts"] = str(count)
    return kid


def drop_hidden(kid):
    """Delete faces that no camera can see. Each moving part is tested alone, so nothing opens when the limbs move."""
    bm = bmesh.new()
    bm.from_mesh(kid.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bone = bm.verts.layers.int["bone"]
    dirs = [Vector((math.cos(i * 2.39996) * math.sqrt(1 - z * z), math.sin(i * 2.39996) * math.sqrt(1 - z * z), z)) for i in range(160) for z in (1 - (2 * i + 1) / 160,)]
    dead = []
    for b in range(len(BONES)):
        faces = [f for f in bm.faces if f.verts[0][bone] == b]
        index, pts = {}, []
        for f in faces:
            for v in f.verts:
                if v not in index:
                    index[v] = len(pts)
                    pts.append(v.co.copy())
        tree = BVHTree.FromPolygons(pts, [[index[v] for v in f.verts] for f in faces])

        def seen(f):
            c = f.calc_center_median()
            x, y, z = (c.lerp(v.co, .97) for v in f.verts)
            for p in (x * (i / 6) + y * (j / 6) + z * (1 - (i + j) / 6) for i in range(7) for j in range(7 - i)):
                for d in dirs:
                    if d.dot(f.normal) < .02:
                        continue
                    at = p + f.normal * 1e-5
                    for _ in range(12):                     # faces seen from behind are not drawn, so they hide nothing
                        hit, n, _i, _d = tree.ray_cast(at, d)
                        if hit is None:
                            return True
                        if n.dot(d) > 0:
                            break
                        at = hit + d * 1e-5
            return False
        dead += [f for f in faces if not seen(f)]
    print(f"HIDDEN {len(dead)} triangles removed")
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    bm.to_mesh(kid.data)
    bm.free()


def one_surface(kid):
    """One material for everything: a 64x64 picture of flat colour squares. Godot ignores vertex colours unless a switch is set by hand."""
    me = kid.data
    c = me.color_attributes["Col"]
    of = [tuple(round(v, 4) for v in c.data[p.loop_start].color) for p in me.polygons]
    names = {tuple(round(v, 4) for v in T.lin(h)): h for h in (CAP, CREAM, HAIR, SKIN, INK, TEAL, MUSTARD, WHITE, RED, PURPLE, PURPLE2, WOOD, BLUSH, SHADE)}
    order = list(names)
    im = bpy.data.images.new("yoyo_kid_colours", 64, 64)
    px = []
    for y in range(64):
        for x in range(64):
            i = y // 16 * 4 + x // 16
            h = names[order[i]].lstrip("#") if i < len(order) else "000000"
            px += [int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)] + [1]
    im.pixels = px
    im.pack()
    uv = me.uv_layers.new(name="UVMap").data
    for p, k in zip(me.polygons, of):
        i = order.index(k)
        for n in p.loop_indices:
            uv[n].uv = ((i % 4 + .5) / 4, (i // 4 + .5) / 4)
        p.material_index = 0
    me.color_attributes.remove(c)
    m = bpy.data.materials.new("kid")
    m.use_nodes, m.use_backface_culling = True, True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = 1, 0
    t = m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image, t.interpolation = im, "Closest"
    m.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
    me.materials.clear()
    me.materials.append(m)


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--") + 1])
    kid = build()
    parts = kid["parts"]
    drop_hidden(kid)
    one_surface(kid)
    print("PARTS " + parts)
    kid.data.calc_loop_triangles()
    z = [v.co.z for v in kid.data.vertices]
    print(f"KID {len(kid.data.loop_triangles)} triangles, height {min(z):.3f} to {max(z):.3f}")
    bpy.ops.object.select_all(action="DESELECT")
    kid.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(out / "yoyo_kid_still.glb"), use_selection=True)
    T.light(turn=(52, 0, 152))
    for n, a in (("1_front", 0), ("2_three_quarter", 38), ("3_side", 90), ("4_back", 180), ("5_back_quarter", 215)):
        a = math.radians(a)
        T.shoot(out / f"{n}.png", (4 * math.sin(a), 4 * math.cos(a), 1.15), (0, 0, .6), (560, 760), ortho=1.4)
