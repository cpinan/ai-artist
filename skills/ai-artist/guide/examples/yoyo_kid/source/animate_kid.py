"""Skeleton with rigid parts and three clips (idle, walk, wave) for the kid. Everything happens in Blender.

    blender -b --factory-startup --python-exit-code 1 --python animate_kid.py -- yoyo_kid.glb frames/ [clip]"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kid as K                                             # noqa: E402

T, UP, FPS = K.T, K.LINE, 30                                # UP: the outline of the soles stands on the ground, not in it
HAND = Matrix.Translation((.125, 0, .6)) @ Matrix.Rotation(math.radians(-24), 4, "Y") @ Vector((0, .02, -.27))
PIVOT = {"root": ((0, 0, 0), None), "body": ((0, 0, .28), "root"), "head": ((0, 0, .66), "body"), "arm_r": ((.125, 0, .6), "body"), "arm_l": ((-.125, 0, .6), "body"),
         "leg_r": ((.078, 0, .3), "root"), "leg_l": ((-.078, 0, .3), "root"), "foot_r": ((.078, 0, .1), "leg_r"), "foot_l": ((-.078, 0, .1), "leg_l"), "yoyo": (tuple(HAND), "arm_r")}
SHIN, REACH, WALK = .2, .1, 24                              # hip to ankle, half a step, frames in one walk cycle
SPEED = 4 * REACH / (WALK / FPS)                            # metres per second at which the feet do not slide
CLIPS = {"idle": 36, "walk": WALK, "wave": 36}
TAU = 2 * math.pi


def rot(x=0, y=0, z=0):
    return Euler([math.radians(v) for v in (x, y, z)]).to_quaternion()


def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def leg(p):
    """Place of one foot at phase p: (forward, up, pitch). First half on the ground at constant speed, second half in the air."""
    p %= 1
    if p < .5:
        return REACH * (1 - 4 * p), 0, 0
    s = (p - .5) * 2
    y = REACH * (-1 - 2 * s + 12 * s * s - 8 * s ** 3)      # starts and ends with the speed of the ground, so the shoe does not slip
    h = math.sin(math.pi * s)
    return y, .055 * h, (12 * s - 26 * (1 - s)) * h * h


def pose(clip, t):
    """t from 0 to 1. Returns bone -> (rotation, move). All bones have the axes of the world: x right, y forward, z up."""
    q, m, swing = {}, {}, rot()
    s, c = math.sin(TAU * t), math.cos(TAU * t)
    if clip == "idle":
        m["body"] = (0, 0, .007 * s)
        q.update(body=rot(1.2 * s), head=rot(-1.5 * s, 4 * math.sin(TAU * t - .7), 0), arm_r=rot(2 * s, -3 - 3 * s), arm_l=rot(2 * s, 3 + 3 * s))
        swing = rot(0, 5 * math.sin(TAU * t - 1.1))
    elif clip == "walk":
        b = math.cos(2 * TAU * t)                           # 1 when a foot lands, -1 when the legs pass
        m["body"] = (0, 0, -.012 - .02 * b)
        q.update(body=rot(-3, 2.5 * s, 7 * c), head=rot(2 - 2 * math.cos(2 * TAU * t - .8), -2.5 * s, -5 * c), arm_r=rot(-34 * c, -2), arm_l=rot(34 * c, 2))
        swing = rot(-13 * math.cos(TAU * t - 1.2))
        for n, ph in (("r", 0), ("l", .5)):
            y, z, pitch = leg(t + ph)
            a = math.asin(y / SHIN)
            q[f"leg_{n}"] = rot(math.degrees(a))
            q[f"foot_{n}"] = rot(math.degrees(-a) + pitch)
            m[f"leg_{n}"] = (0, 0, z - SHIN + SHIN * math.cos(a))
    else:
        up = ease(t / .25) * ease((1 - t) / .25)
        w = math.sin(TAU * 3 * (t - .22) / .6) * ease((t - .16) / .1) * ease((.86 - t) / .1)
        m["body"] = (0, 0, .01 * up)
        q.update(body=rot(0, -3 * up), head=rot(0, -7 * up + 1.5 * w, 0), arm_l=rot(8 * up, 97 * up + 17 * w), arm_r=rot(0, -3 * up))
        swing = rot(0, 4 * math.sin(TAU * t) * up)
    held = q.get("body", rot()) @ q.get("arm_r", rot())
    q["yoyo"] = held.inverted() @ swing                     # the string always hangs down
    return q, m


def rig(mesh):
    for v in mesh.data.vertices:
        v.co.z += UP
    ids = [d.value for d in mesh.data.attributes["bone"].data]
    for i, n in enumerate(K.BONES):
        mesh.vertex_groups.new(name=n).add([k for k, b in enumerate(ids) if b == i], 1, "REPLACE")
    mesh.data.attributes.remove(mesh.data.attributes["bone"])
    arm = bpy.data.objects.new("yoyo_kid_rig", bpy.data.armatures.new("yoyo_kid_rig"))
    bpy.context.scene.collection.objects.link(arm)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (at, up) in PIVOT.items():
        b = arm.data.edit_bones.new(n)
        b.head = Vector(at) + Vector((0, 0, UP if n != "root" else 0))
        b.tail = b.head + Vector((0, .08, 0))
        b.roll = 0
        b.parent = arm.data.edit_bones[up] if up else None
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh.parent = arm
    mesh.modifiers.new("rig", "ARMATURE").object = arm
    return arm


def put(arm, clip, t, frame=None):
    q, m = pose(clip, t)
    for b in arm.pose.bones:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion, b.location = q.get(b.name, Quaternion()), m.get(b.name, (0, 0, 0))
        if frame is not None:
            b.keyframe_insert("rotation_quaternion", frame=frame)
            b.keyframe_insert("location", frame=frame)


if __name__ == "__main__":
    out, frames, *only = sys.argv[sys.argv.index("--") + 1:]
    mesh = K.build()
    K.drop_hidden(mesh)
    K.one_surface(mesh)
    arm = rig(mesh)
    scene = bpy.context.scene
    scene.render.fps = FPS
    arm.animation_data_create()
    for clip, n in CLIPS.items():
        a = bpy.data.actions.new(clip)
        arm.animation_data.action = a
        for f in range(n + 1):                              # the last key equals the first, so the loop closes
            put(arm, clip, f / n, f)
        arm.animation_data.action = None
        track = arm.animation_data.nla_tracks.new()
        track.name = clip
        track.strips.new(clip, 0, a)
        track.mute = True
    put(arm, "idle", 0)
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True), mesh.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out, use_selection=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_optimize_animation_size=False)
    mesh.data.calc_loop_triangles()
    print(f"KID {len(mesh.data.loop_triangles)} triangles, walk speed {SPEED:.2f} m/s")
    T.light(turn=(52, 0, 152))
    floor = []
    for i in range(-8, 9):                                # floor stripes that move with the walk, to show that the feet do not slide
        o = T.block((1.5, 2 * REACH, .01), (0, i * 2 * REACH, -.0055), "#6f9a86" if i % 2 else "#7fab95", bevel=0, line=0)
        floor.append((o, o.location.y))
    for tr in list(arm.animation_data.nla_tracks):
        arm.animation_data.nla_tracks.remove(tr)
    for clip in only or CLIPS:
        a = math.radians({"wave": -14, "idle": 30}.get(clip, 50))
        n = CLIPS[clip]
        for f in range(0, n):
            put(arm, clip, f / n)
            for o, y in floor:
                o.location.y = y - (SPEED * f / FPS % (4 * REACH) if clip == "walk" else 0)
            T.shoot(Path(frames) / f"{clip}_{f:02d}.png", (4 * math.sin(a), 4 * math.cos(a), 1.35), (0, 0, .6), (420, 500), ortho=1.5)
