"""Blender: import Studio OBJ of Avatars30, group per avatar, name R6 parts, rig with joint empties.
exec(open(...).read()) inside Blender.
"""
import bpy, re
from mathutils import Vector

OBJ = r"C:\RoboxKit\assets\av30\avatars30.obj"
RIG = r"C:\RoboxKit\tools\blender_rig.py"
OFFSET = Vector((-500, 0, 0))
sc = bpy.context.scene

cast = bpy.data.collections.get("CAST")
if cast:
    for o in list(cast.objects): bpy.data.objects.remove(o)
else:
    cast = bpy.data.collections.new("CAST"); sc.collection.children.link(cast)
bpy.ops.outliner.orphans_purge(do_recursive=True)

before = set(bpy.data.objects)
bpy.ops.wm.obj_import(filepath=OBJ, global_scale=0.3, forward_axis='NEGATIVE_Z', up_axis='Y', use_split_groups=True)
new = [o for o in bpy.data.objects if o not in before]
for o in new:
    for c in o.users_collection: c.objects.unlink(o)
    cast.objects.link(o)
    if not re.match(r"(Avatar|Hair)\d\d\d$", o.name.split(".")[0]):
        bpy.data.objects.remove(o)
new = [o for o in cast.objects]
# move geometry to the offset (bake into mesh so origins stay at world 0 + offset)
for o in new:
    o.location += OFFSET
bpy.context.view_layer.update()


def bb(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


groups = {}
for o in new:
    n = o.name.split(".")[0]
    av = n[4:6] if n.startswith("Hair") else n[6:8]
    groups.setdefault(av, []).append(o)

for av, lst in sorted(groups.items()):
    name = f"Avatar{av}"
    e = bpy.data.objects.new(name, None); cast.objects.link(e)
    body = [o for o in lst if o.name.startswith("Avatar")]
    hair = [o for o in lst if o.name.startswith("Hair")]
    info = [(o, *(lambda a: ((a[0] + a[1]) / 2, a[1] - a[0]))(bb(o))) for o in body]
    head = max(info, key=lambda t: t[1].z)
    rest = [t for t in info if t is not head]
    torso = max(rest, key=lambda t: t[2].x * t[2].y * t[2].z)
    rest = [t for t in rest if t is not torso]
    arms = sorted(rest, key=lambda t: -t[1].z)[:2]
    legs = [t for t in rest if t not in arms]
    tx = torso[1].x
    side = lambda t: "Left" if t[1].x > tx else "Right"
    head[0].name = f"{name}_Head"; torso[0].name = f"{name}_Torso"
    for t in arms: t[0].name = f"{name}_{side(t)} Arm"
    for t in legs: t[0].name = f"{name}_{side(t)} Leg"
    for i, h in enumerate(hair): h.name = f"{name}_Acc{i}"
    for o in lst:
        mw = o.matrix_world.copy(); o.parent = e; o.matrix_world = mw
bpy.context.view_layer.update()

g = {}
exec(open(RIG, encoding="utf-8").read(), g)


def find_part(children, key):
    for c in children:
        if c.name.split("_", 1)[-1].split(".")[0] == key: return c
    return None


def empty(name, loc, parent=None, size=0.2):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "SPHERE"; e.empty_display_size = size
    cast.objects.link(e)
    e.location = loc
    bpy.context.view_layer.update()
    if parent:
        mw = e.matrix_world.copy(); e.parent = parent; e.matrix_world = mw
        bpy.context.view_layer.update()
    return e


def reparent(obj, parent):
    bpy.context.view_layer.update()
    mw = obj.matrix_world.copy(); obj.parent = parent; obj.matrix_world = mw


g["find_part"] = find_part; g["empty"] = empty; g["reparent"] = reparent
res = [g["rig"](bpy.data.objects[f"Avatar{i:02d}"]) for i in range(1, 31)]
bpy.context.view_layer.update()
print(sum("rigged" in r for r in res), res[0])
