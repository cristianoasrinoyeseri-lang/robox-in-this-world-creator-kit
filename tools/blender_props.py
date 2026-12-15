"""Blender prop builders (run inside Blender). All sizes in metres (1 stud = 0.3 m)."""
import math

import bpy
from mathutils import Matrix, Vector

ST = 0.3
PROPS = bpy.data.collections.get("PROPS") or bpy.data.collections.new("PROPS")
if PROPS.name not in bpy.context.scene.collection.children:
    bpy.context.scene.collection.children.link(PROPS)


def mat(name, rgb, rough=0.5, metal=0.0, alpha=1.0, emit=0.0, transmission=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    lin = tuple((c / 255) ** 2.2 for c in rgb)
    b.inputs['Base Color'].default_value = (*lin, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    if emit:
        b.inputs['Emission Color'].default_value = (*lin, 1); b.inputs['Emission Strength'].default_value = emit
    if transmission:
        b.inputs['Transmission Weight'].default_value = transmission
    return m


def _new(prim, name, parent, mtl, **kw):
    getattr(bpy.ops.mesh, prim)(**kw)
    o = bpy.context.active_object; o.name = name
    for c in o.users_collection: c.objects.unlink(o)
    PROPS.objects.link(o)
    if mtl: o.data.materials.append(mtl)
    for p in o.data.polygons: p.use_smooth = prim != "primitive_cube_add"
    if parent:
        o.parent = parent
    return o


def root(name, loc, yaw=0.0):
    e = bpy.data.objects.new(name, None); PROPS.objects.link(e)
    e.location = loc; e.rotation_euler = (0, 0, math.radians(yaw)); e.empty_display_size = 0.2
    return e


def box(name, parent, size, loc, mtl, rot=(0, 0, 0), bevel=0.01):
    o = _new("primitive_cube_add", name, parent, mtl, size=1, location=loc, rotation=rot)
    o.scale = size
    if bevel:
        md = o.modifiers.new("b", 'BEVEL'); md.width = bevel; md.segments = 2
    return o


def ball(name, parent, r, loc, mtl, scale=(1, 1, 1)):
    o = _new("primitive_uv_sphere_add", name, parent, mtl, radius=r, location=loc, segments=24, ring_count=12)
    o.scale = scale
    return o


def cyl(name, parent, r, depth, loc, mtl, rot=(0, 0, 0)):
    return _new("primitive_cylinder_add", name, parent, mtl, radius=r, depth=depth, location=loc, rotation=rot, vertices=28)


def gift(name, loc, yaw=0, s=1.6, col=(220, 50, 60), rib=(255, 215, 80), opened=False):
    r = root(name, loc, yaw); S = s * ST
    mc, mr = mat(f"gift_{col}", col, 0.45), mat(f"rib_{rib}", rib, 0.35)
    box(name + "_b", r, (S, S, S * .85), (0, 0, S * .425), mc)
    box(name + "_r1", r, (S * .18, S * 1.01, S * .86), (0, 0, S * .425), mr, bevel=0)
    box(name + "_r2", r, (S * 1.01, S * .18, S * .86), (0, 0, S * .425), mr, bevel=0)
    if opened:
        box(name + "_lid", r, (S * 1.08, S * 1.08, S * .18), (0, S * .75, S * .25), mc, rot=(math.radians(-70), 0, 0))
    else:
        box(name + "_lid", r, (S * 1.08, S * 1.08, S * .18), (0, 0, S * .94), mc)
        for sx in (-1, 1):
            box(name + f"_bow{sx}", r, (S * .5, S * .16, S * .3), (sx * S * .2, 0, S * 1.12), mr, rot=(0, math.radians(-30 * sx), 0))
    return r


def bike(name, loc, yaw=0, col=(225, 65, 60)):
    r = root(name, loc, yaw); mc = mat(f"bike_{col}", col, 0.35, 0.2); blk = mat("bike_black", (30, 30, 34), 0.6); chrome = mat("chrome", (210, 210, 215), 0.2, 1.0)
    for i, y in enumerate((-0.57, 0.57)):
        cyl(name + f"_w{i}", r, 0.36, 0.1, (0, y, 0.36), blk, rot=(0, math.radians(90), 0))
        cyl(name + f"_h{i}", r, 0.24, 0.11, (0, y, 0.36), chrome, rot=(0, math.radians(90), 0))
    box(name + "_top", r, (0.09, 0.96, 0.09), (0, 0, 0.66), mc)
    box(name + "_down", r, (0.09, 0.09, 0.55), (0, 0.2, 0.48), mc, rot=(math.radians(20), 0, 0))
    box(name + "_fork", r, (0.09, 0.09, 0.62), (0, -0.48, 0.55), mc, rot=(math.radians(-15), 0, 0))
    box(name + "_seat", r, (0.18, 0.3, 0.07), (0, 0.3, 0.83), blk)
    box(name + "_bar", r, (0.54, 0.06, 0.06), (0, -0.55, 0.9), blk)
    plate = box(name + "_plate", r, (0.33, 0.04, 0.33), (0, -0.6, 0.78), mc)
    return r, plate


def teapot(name, loc, yaw=0, col=(150, 110, 200)):
    r = root(name, loc, yaw); mc = mat(f"teapot_{col}", col, 0.3); gold = mat("gold", (255, 205, 70), 0.3, 0.8)
    ball(name + "_body", r, 0.33, (0, 0, 0.33), mc)
    cyl(name + "_lid", r, 0.15, 0.08, (0, 0, 0.66), mc)
    ball(name + "_knob", r, 0.05, (0, 0, 0.72), gold)
    box(name + "_spout", r, (0.07, 0.07, 0.3), (0.38, 0, 0.38), mc, rot=(0, math.radians(45), 0))
    box(name + "_hand", r, (0.05, 0.05, 0.3), (-0.4, 0, 0.36), mc)
    return r


def dog(name, loc, yaw=0, col=(200, 150, 90), wood=False, scale=1.0):
    r = root(name, loc, yaw); r.scale = (scale,) * 3
    mc = mat(f"dog_{col}_{wood}", col, 0.8 if wood else 0.6); dark = mat("dog_dark", (40, 30, 28), 0.5)
    box(name + "_body", r, (0.42, 0.66, 0.33), (0, 0.09, 0.38), mc)
    head = box(name + "_head", r, (0.39, 0.33, 0.36), (0, -0.33, 0.6), mc)
    box(name + "_snout", r, (0.21, 0.15, 0.15), (0, -0.55, 0.53), mc)
    box(name + "_nose", r, (0.07, 0.05, 0.06), (0, -0.63, 0.58), dark, bevel=0)
    for sx in (-1, 1):
        box(name + f"_ear{sx}", r, (0.09, 0.09, 0.21), (sx * 0.14, -0.32, 0.8), mat("dog_ear", tuple(int(c * .75) for c in col)), rot=(0, math.radians(15 * sx), 0))
    for i, (x, y) in enumerate(((-0.13, -0.15), (0.13, -0.15), (-0.13, 0.3), (0.13, 0.3))):
        box(name + f"_leg{i}", r, (0.1, 0.1, 0.23), (x, y, 0.11), mc)
    box(name + "_tail", r, (0.06, 0.24, 0.06), (0, 0.45, 0.53), mc, rot=(math.radians(-35), 0, 0))
    return r, head


def rocket(name, loc, yaw=0, s=1.6):
    r = root(name, loc, yaw); S = s * ST; w = mat("rocket_white", (240, 240, 245), 0.3); red = mat("rocket_red", (220, 50, 60), 0.35); blue = mat("rocket_glass", (90, 170, 240), 0.1)
    cyl(name + "_body", r, S * .6, S * 3.2, (0, 0, S * 2.0), w)
    _new("primitive_cone_add", name + "_nose", r, red, radius1=S * .6, depth=S * 1.2, location=(0, 0, S * 4.2), vertices=28)
    for i in range(3):
        a = i * 2 * math.pi / 3
        box(name + f"_fin{i}", r, (S * .12, S * .8, S * 1.0), (math.sin(a) * S * .75, math.cos(a) * S * .75, S * .8), red, rot=(0, 0, -a))
    cyl(name + "_win", r, S * .28, S * .1, (0, -S * .6, S * 2.6), blue, rot=(math.radians(90), 0, 0))
    return r


def socks(name, loc, yaw=0):
    r = root(name, loc, yaw)
    for i, x in enumerate((-0.11, 0.11)):
        m = mat("sock_red" if i == 0 else "sock_white", (230, 60, 70) if i == 0 else (250, 250, 250), 0.9)
        box(name + f"_l{i}", r, (0.15, 0.15, 0.36), (x, 0, 0.27), m)
        box(name + f"_f{i}", r, (0.15, 0.24, 0.13), (x, -0.06, 0.07), m)
    return r


def rock(name, loc):
    r = root(name, loc); ball(name + "_r", r, 0.17, (0, 0, 0.12), mat("rock", (130, 130, 138), 0.9), (1.1, 0.95, 0.75)); return r


def spoon(name, loc, yaw=0):
    r = root(name, loc, yaw); m = mat("spoon", (205, 205, 215), 0.2, 1.0)
    box(name + "_h", r, (0.045, 0.02, 0.39), (0, 0, 0.2), m, bevel=0); ball(name + "_b", r, 0.07, (0, 0, 0.43), m, (1, 0.35, 1.2)); return r


def globe(name, loc, s=1.0, cracked=False):
    r = root(name, loc); S = s * ST
    wood = mat("globe_wood", (120, 75, 45), 0.6); gold = mat("gold", (255, 205, 70), 0.3, 0.8)
    glass = mat("globe_glass_c" if cracked else "globe_glass", (220, 240, 255), 0.05, alpha=0.28 if not cracked else 0.18)
    snow = mat("snow", (250, 250, 255), 0.9)
    cyl(name + "_base", r, S * 1.3, S * .9, (0, 0, S * .45), wood)
    cyl(name + "_ring", r, S * 1.33, S * .12, (0, 0, S * .9), gold)
    ball(name + "_glass", r, S * 1.3, (0, 0, S * 2.0), glass)
    cyl(name + "_snowfloor", r, S * .95, S * .1, (0, 0, S * .98), snow)
    box(name + "_h1", r, (S * .45, S * .4, S * .4), (-S * .45, -S * .3, S * 1.25), mat("tiny_house", (240, 200, 150)))
    box(name + "_r1", r, (S * .5, S * .45, S * .2), (-S * .45, -S * .3, S * 1.55), mat("tiny_roof", (200, 60, 60)))
    box(name + "_h2", r, (S * .35, S * .35, S * .5), (S * .5, -S * .4, S * 1.3), mat("tiny_house2", (180, 220, 240)))
    _new("primitive_cone_add", name + "_tree", r, mat("tiny_tree", (40, 140, 70)), radius1=S * .2, depth=S * .6, location=(S * .1, S * .55, S * 1.35))
    for i in range(16):
        a = i * 2.4; rr = S * .9 * math.sqrt((i % 7) / 7)
        ball(name + f"_fl{i}", r, S * .04, (math.cos(a) * rr, math.sin(a) * rr, S * (1.3 + (i % 5) * .25)), snow)
    if cracked:
        neon = mat("crack", (255, 255, 255), 0.2, emit=3.0)
        for i in range(7):
            o = box(name + f"_cr{i}", r, (S * .03, S * .03, S * .9), (0, 0, S * 2.0), neon, bevel=0)
            o.rotation_euler = (math.radians(i * 37), math.radians(i * 61), 0)
            o.location = Vector((0, 0, S * 2.0)) + Matrix.Rotation(math.radians(i * 37), 4, 'X') @ Matrix.Rotation(math.radians(i * 61), 4, 'Y') @ Vector((0, -S * 1.25, 0))
    return r


def snowburst(name, center, radius, n=140, seed=7):
    import random
    rnd = random.Random(seed)
    r = root(name, center); m = mat("snow", (250, 250, 255), 0.9)
    for i in range(n):
        v = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.2, 1)))
        v = v.normalized() * rnd.uniform(0.1, radius)
        ball(name + f"_s{i}", r, rnd.uniform(0.012, 0.035), v, m)
    return r


def party(name, loc, yaw=0):
    r = root(name, loc, yaw)
    white = mat("table_white", (250, 250, 250), 0.6); wood = mat("table_wood", (150, 110, 80), 0.7)
    box(name + "_top", r, (1.8, 0.95, 0.09), (0, 0, 0.78), white)
    for i, (x, y) in enumerate(((-0.8, -0.38), (0.8, -0.38), (-0.8, 0.38), (0.8, 0.38))):
        box(name + f"_leg{i}", r, (0.07, 0.07, 0.75), (x, y, 0.38), wood)
    cyl(name + "_cake", r, 0.26, 0.27, (0, 0, 0.96), mat("cake", (255, 180, 200), 0.5))
    cyl(name + "_candle", r, 0.02, 0.15, (0, 0, 1.17), mat("candle", (100, 180, 255)))
    ball(name + "_flame", r, 0.03, (0, 0, 1.27), mat("flame", (255, 200, 60), emit=6.0))
    cols = [(255, 90, 110), (90, 170, 255), (255, 210, 80), (140, 220, 120), (200, 130, 255)]
    for i in range(7):
        x = -0.9 + i * 0.3; h = 1.9 + (i % 3) * 0.24; y = 0.55 + (i % 2) * 0.18
        ball(name + f"_bal{i}", r, 0.16, (x, y, h), mat(f"balloon{i % 5}", cols[i % 5], 0.25), (1, 1, 1.18))
        box(name + f"_str{i}", r, (0.006, 0.006, h - 0.8), (x, y, (h + 0.8) / 2 - 0.18), white, bevel=0)
    return r


def shelf(name, loc, yaw=0):
    r = root(name, loc, yaw); box(name + "_p", r, (1.8, 0.48, 0.09), (0, 0, 0), mat("shelf", (160, 110, 70), 0.7)); return r
