"""Blender: build 'true shadow' silhouettes for video 03 (exec after v02 header so helpers exist).

Each SIL_* is one joined mesh standing at the origin (feet at 0, facing -Y), height ~1.5.
Placed later by put_shadow(): laid flat on the ground (or a wall), stretched, semi-transparent black.
"""
import math

import bpy
from mathutils import Matrix, Vector

O = bpy.data.objects
SHCOL = bpy.data.collections.get("SHADOWS") or bpy.data.collections.new("SHADOWS")
if SHCOL.name not in bpy.context.scene.collection.children:
    bpy.context.scene.collection.children.link(SHCOL)
for o in list(SHCOL.objects):
    bpy.data.objects.remove(o)
for me in list(bpy.data.meshes):
    if me.name.startswith(("SIL_", "SHX_")) and me.users == 0:
        bpy.data.meshes.remove(me)

SHMAT = bpy.data.materials.get("V3_shadow") or bpy.data.materials.new("V3_shadow")
SHMAT.use_nodes = True
_b = next(n for n in SHMAT.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
_b.inputs["Base Color"].default_value = (0.012, 0.014, 0.028, 1); _b.inputs["Roughness"].default_value = 1.0
_b.inputs["Alpha"].default_value = 0.8
try: _b.inputs["Specular IOR Level"].default_value = 0.0
except Exception: pass
try: SHMAT.surface_render_method = "DITHERED"
except Exception: pass


def _prim(kind, **kw):
    getattr(bpy.ops.mesh, f"primitive_{kind}_add")(**kw)
    o = bpy.context.active_object
    for c in o.users_collection: c.objects.unlink(o)
    SHCOL.objects.link(o)
    return o


def build_sil(name, avatar, pose, extras=(), scale=1.0):
    """Freeze avatar in `pose` (deg, X positive = forward), copy meshes, add extras, join -> SIL_name."""
    root = O[f"{avatar}_ROOT"]
    saved = {j: O[f"{avatar}_{j}"].rotation_euler.copy() for j in ("RSH", "LSH", "RHIP", "LHIP", "NECK", "HIP")}
    rl, rr = root.location.copy(), root.rotation_euler.copy()
    root.location = Vector((0, 0, 0)); root.rotation_euler = (0, 0, 0)
    for j in saved:
        O[f"{avatar}_{j}"].rotation_euler = (-math.radians(pose.get(j, 0)), math.radians(pose.get(j + "y", 0)), math.radians(pose.get(j + "z", 0)))
    bpy.context.view_layer.update()
    parts = [o for o in root.children_recursive if o.type == "MESH" and not o.name.startswith(("TAG_", "SIL_"))]
    copies = []
    for p in parts:
        c = p.copy(); c.data = p.data.copy(); c.animation_data_clear()
        c.parent = None; c.matrix_world = p.matrix_world.copy(); c.constraints.clear()
        SHCOL.objects.link(c); copies.append(c)
    for j, v in saved.items(): O[f"{avatar}_{j}"].rotation_euler = v
    root.location, root.rotation_euler = rl, rr
    bpy.context.view_layer.update()
    for fn in extras:
        copies.extend(fn())
    bpy.ops.object.select_all(action="DESELECT")
    for c in copies: c.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    bpy.ops.object.join()
    sil = bpy.context.active_object; sil.name = "SIL_" + name; sil.data.name = "SIL_" + name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    sil.data.materials.clear(); sil.data.materials.append(SHMAT)
    if scale != 1.0:
        sil.data.transform(Matrix.Diagonal((scale, scale, scale, 1)))
    sil.visible_shadow = False; sil.hide_render = True; sil.hide_viewport = True
    sil.location = (0, 0, -200)
    return sil


# ---------- extras (built in the avatar's rest frame: feet at origin, facing -Y, head top ~1.5) ----------
def cape():
    o = _prim("plane", size=1)
    me = o.data
    v = [(-0.42, 0.0, 1.22), (0.42, 0.0, 1.22), (0.78, 0.0, 0.05), (-0.78, 0.0, 0.05)]
    for vert, co in zip(me.vertices, [(-0.42, 0, 1.22), (0.42, 0, 1.22), (-0.78, 0, 0.05), (0.78, 0, 0.05)]):
        vert.co = Vector(co)
    o.location = (0, 0.18, 0); o.rotation_euler = (0, 0, 0)
    return [o]


def crown():
    out = []
    base = _prim("cylinder", vertices=12, radius=0.2, depth=0.08, location=(0, 0, 1.55)); out.append(base)
    for i in range(5):
        a = -0.16 + i * 0.08
        c = _prim("cone", vertices=4, radius1=0.05, depth=0.16, location=(a, -0.12, 1.66)); out.append(c)
    return out


def wings():
    out = []
    for s in (-1, 1):
        w = _prim("uv_sphere", segments=10, ring_count=6, radius=0.5, location=(s * 0.62, 0.15, 1.0))
        w.scale = (0.75, 0.08, 0.42); w.rotation_euler = (0, s * math.radians(-25), 0); out.append(w)
    return out


def pencil_up():
    p = _prim("cylinder", vertices=6, radius=0.04, depth=0.9, location=(-0.78, 0, 1.95)); t = _prim("cone", vertices=6, radius1=0.04, depth=0.12, location=(-0.78, 0, 2.46))
    return [p, t]


def horns_claws():
    out = []
    for s in (-1, 1):
        h = _prim("cone", vertices=6, radius1=0.08, depth=0.34, location=(s * 0.22, 0, 1.62)); h.rotation_euler = (0, s * math.radians(28), 0); out.append(h)
        for k in range(3):
            c = _prim("cone", vertices=4, radius1=0.035, depth=0.22, location=(s * (0.9 + k * 0.05), 0, 1.36 - k * 0.07))
            c.rotation_euler = (0, s * math.radians(-70 + k * 20), 0); out.append(c)
        sp = _prim("cone", vertices=4, radius1=0.07, depth=0.25, location=(s * 0.6, 0, 1.32)); sp.rotation_euler = (0, s * math.radians(-50), 0); out.append(sp)
    return out


def comic_hand():
    b = _prim("cube", size=1, location=(-0.72, 0, 0.62)); b.scale = (0.3, 0.04, 0.4)
    return [b]


def comic_hand_l():
    b = _prim("cube", size=1, location=(0.72, 0, 0.62)); b.scale = (0.3, 0.04, 0.4)
    return [b]


# ---------- poses ----------
P_STAND = {}
P_HERO = {"RSHy": 28, "LSHy": -28}
P_PENCIL = {"RSHy": 150}
P_MONSTER = {"RSHy": 115, "LSHy": -115, "RHIPy": 12, "LHIPy": -12}
P_KID = {"RHIP": 90, "LHIP": 90, "RSHy": 165, "LSHy": -165, "NECK": 18}
P_COMIC = {"RSHy": 25}
P_HAND_L = {"LSHy": -22}
P_HAND_R = {"RSHy": 22}

SIL = {}
SIL["mom_cape"] = build_sil("mom_cape", MOM, P_HERO, [cape])
SIL["crown"] = build_sil("crown", "Avatar21", P_STAND, [crown])
SIL["wings"] = build_sil("wings", "Avatar18", P_STAND, [wings])
SIL["leo_pencil"] = build_sil("leo_pencil", LEO, P_PENCIL, [pencil_up])
SIL["monster"] = build_sil("monster", "Avatar24", P_MONSTER, [horns_claws], scale=2.3)
SIL["kid"] = build_sil("kid", "Avatar24", P_KID, [], scale=0.72)
SIL["jake_comic"] = build_sil("jake_comic", "Avatar24", P_COMIC, [comic_hand])
SIL["leo_plain"] = build_sil("leo_plain", LEO, P_STAND)
SIL["jake_plain"] = build_sil("jake_plain", "Avatar24", P_STAND)
SIL["leo_hand"] = build_sil("leo_hand", LEO, P_HAND_L)
SIL["jake_hand"] = build_sil("jake_hand", "Avatar24", dict(P_HAND_R, LSHy=-25), [comic_hand_l])
# dinosaur silhouette from the Sketchfab T-rex
_dino_root = O.get("Sketchfab_model") or O.get("DINO")
if _dino_root:
    _dino_root.name = "DINO"
    bpy.context.view_layer.update()
    parts = [o for o in _dino_root.children_recursive if o.type == "MESH"]
    copies = []
    for p in parts:
        c = p.copy(); c.data = p.data.copy(); c.parent = None; c.matrix_world = p.matrix_world.copy(); SHCOL.objects.link(c); copies.append(c)
    bpy.ops.object.select_all(action="DESELECT")
    for c in copies: c.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]; bpy.ops.object.join()
    d = bpy.context.active_object; d.name = "SIL_dino"; d.data.name = "SIL_dino"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # stand it facing -X (side profile reads best as a shadow): rotate so length runs along X
    _mn = Vector([min(v.co[i] for v in d.data.vertices) for i in range(3)])
    _mx = Vector([max(v.co[i] for v in d.data.vertices) for i in range(3)])
    if (_mx.y - _mn.y) > (_mx.x - _mn.x):
        d.data.transform(Matrix.Rotation(math.radians(90), 4, "Z"))
    mn = Vector([min(v.co[i] for v in d.data.vertices) for i in range(3)])
    mx = Vector([max(v.co[i] for v in d.data.vertices) for i in range(3)])
    d.data.transform(Matrix.Translation(Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))))
    d.data.materials.clear(); d.data.materials.append(SHMAT)
    d.visible_shadow = False; d.hide_render = True; d.hide_viewport = True; d.location = (0, 0, -200)
    SIL["dino"] = d
    _dino_root.location = (0, 0, -300)
print("silhouettes:", sorted(SIL))


def sun_dir(f):
    bpy.context.scene.frame_set(f)
    d = SUN.matrix_world.to_3x3() @ Vector((0, 0, -1))
    d.z = 0
    return d.normalized() if d.length > 1e-4 else Vector((1, 0, 0))


SHD_N = [0]


def put_shadow(key, owner, f0, f1, length=1.7, d=None, offset=(0, 0, 0), wall_yaw=None, z=0.012, scale=1.0):
    """Instance SIL[key] as the fake shadow of `owner` between f0..f1. Ground: lies flat away from the sun.
    wall_yaw: stand it upright on a wall facing that yaw (radians) instead."""
    SHD_N[0] += 1
    src = SIL[key]
    o = src.copy(); o.name = f"SHD_{key}_{SHD_N[0]}"; o.animation_data_clear(); SHCOL.objects.link(o)
    o.visible_shadow = False
    o.rotation_mode = "XYZ"
    if owner:
        c = o.constraints.new("COPY_LOCATION"); c.target = O[f"{owner}_ROOT"]; c.use_offset = True
        c.use_z = False
    if wall_yaw is None:
        d = d or sun_dir(f0)
        o.rotation_euler = (math.radians(-90), 0, math.atan2(-d.x, d.y))
        o.scale = (scale, 0.01, length * scale)
        o.location = Vector(offset) + Vector((0, 0, z))
    else:
        o.rotation_euler = (0, 0, wall_yaw); o.scale = (scale, 0.01, scale)
        o.location = Vector(offset)
    if owner:
        o.location.z = O[f"{owner}_ROOT"].location.z * 0 + o.location.z
    for fr, hide in ((0, True), (f0, False), (f1, True)):
        o.hide_render = hide; o.hide_viewport = hide
        o.keyframe_insert("hide_render", frame=fr); o.keyframe_insert("hide_viewport", frame=fr)
    return o


def no_real_shadow(avatar, off=True):
    for p in O[f"{avatar}_ROOT"].children_recursive:
        if p.type == "MESH" and not p.name.startswith(("TAG_", "SIL_", "SHD_")):
            p.visible_shadow = not off
