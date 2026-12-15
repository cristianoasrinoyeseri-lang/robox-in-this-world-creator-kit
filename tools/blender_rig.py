"""Blender: rig imported Roblox R6 characters with empties at the joints.

Exec inside Blender. Expects one top-level object/empty per character whose children
include meshes named like Head, Torso, Left Arm, Right Arm, Left Leg, Right Leg (+ accessories).
Creates per character:
  <Name>_ROOT  (empty at the feet; move/rotate this to walk the character)
  <Name>_HIP   (torso pivot, child of ROOT)
  <Name>_NECK, _LSH, _RSH, _LHIP, _RHIP  (joint empties; rotate X to swing)
"""
import bpy
from mathutils import Vector

PARTS = ["Head", "Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg"]


def world_bbox(obj):
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def find_part(children, key):
    for c in children:
        base = c.name.split(".")[0]
        if base == key:
            return c
    return None


def empty(name, loc, parent=None, size=0.2):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "SPHERE"; e.empty_display_size = size
    bpy.context.scene.collection.objects.link(e)
    e.location = loc
    if parent:
        e.parent = parent
        e.matrix_parent_inverse = parent.matrix_world.inverted()
    return e


def reparent(obj, parent):
    mw = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_world = mw


def rig(char_obj):
    name = char_obj.name
    kids = list(char_obj.children_recursive)
    parts = {k: find_part(kids, k) for k in PARTS}
    if not all(parts.values()):
        return f"{name}: missing {[k for k, v in parts.items() if not v]}"
    tmn, tmx = world_bbox(parts["Torso"])
    lmn, lmx = world_bbox(parts["Left Leg"])
    tc = (tmn + tmx) / 2
    th = tmx.z - tmn.z
    feet = Vector((tc.x, tc.y, lmn.z))
    root = empty(f"{name}_ROOT", feet, size=0.4)
    hip = empty(f"{name}_HIP", tc, root)
    neck = empty(f"{name}_NECK", Vector((tc.x, tc.y, tmx.z)), hip)
    j = {}
    for key, jname in (("Left Arm", "LSH"), ("Right Arm", "RSH"), ("Left Leg", "LHIP"), ("Right Leg", "RHIP")):
        mn, mx = world_bbox(parts[key])
        c = (mn + mx) / 2
        top = Vector((c.x, c.y, mx.z - (0.25 * th if "Arm" in key else 0.0)))
        j[jname] = empty(f"{name}_{jname}", top, hip)
        reparent(parts[key], j[jname])
    reparent(parts["Torso"], hip)
    # head + every accessory (anything not a limb / torso) follows the neck
    for c in kids:
        if c in parts.values() or c.type not in {"MESH", "EMPTY"}:
            continue
        if c.parent in (char_obj,) or (c.parent and c.parent.name.split(".")[0] not in PARTS):
            if c.name.split(".")[0] in ("HumanoidRootPart",):
                c.hide_render = True; c.hide_viewport = True; continue
    reparent(parts["Head"], neck)
    for c in kids:
        if c.type == "MESH" and c not in parts.values():
            b = c.name.split(".")[0]
            if b == "HumanoidRootPart":
                c.hide_render = True; c.hide_viewport = True
                continue
            mn, mx = world_bbox(c)
            if (mn.z + mx.z) / 2 > tmx.z - 0.05 * th:  # above shoulders -> hair/hat
                reparent(c, neck)
            else:
                reparent(c, hip)
    for e in (root, hip, neck, *j.values()):
        e.rotation_mode = "XYZ"
    return f"{name}: rigged (torso h={th:.3f})"
