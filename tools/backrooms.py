"""ROBOX IN THIS WORLD — Backrooms sets (procedural, realistic PBR-style shaders, fast in EEVEE). exec() after v03_base + v04_realism.

    level0(origin, cells=(9, 9), seed=6)   -> endless yellow rooms: wallpaper, damp carpet, ceiling tiles, humming fluorescent panels
    pipe_rooms(origin, cells=(6, 5), seed=3) -> darker concrete rooms with pipes, steam, water, mud
    school_hall(origin)                    -> night school corridor: lockers, tiles, red EXIT signs, gym + janitor doors
    bedroom(origin)                        -> Leo's bedroom at night (bed, lamp) for the ending
    yellow_door(name, loc, yaw)            -> THE door (opens: door_open(name, f0, f1))
    exit_door(name, loc, yaw)              -> grey metal door + glowing red EXIT sign
    flicker(lights, f0, f1, seed)          -> fluorescent flicker (lights + emissive panels), blackout(f0, f1)
    steam(name, loc, f0, f1), gas(name, loc, f0, f1, color)  -> volume puffs (steam / green gas)
    mud(name, loc, size)                   -> glossy brown mud patch
    hollow(name="Hollow", base="Avatar01") -> the tall black entity (IK rig, 2.6 m, long arms, white eyes)
Every builder returns dict with useful points (spawn points, door positions, light objects).
"""
import math
import random

import bpy
from mathutils import Euler, Matrix, Vector

BR = bpy.data.collections.get("BACKROOMS") or bpy.data.collections.new("BACKROOMS")
if BR.name not in sc.collection.children:
    sc.collection.children.link(BR)
H_ROOM = 2.75


def _bl(o):
    for c in list(o.users_collection): c.objects.unlink(o)
    BR.objects.link(o); return o


def _box(name, loc, size, mat, rot_z=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = _bl(bpy.context.active_object); o.name = name; o.scale = size; o.rotation_euler = (0, 0, rot_z)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat); return o


def _plane(name, loc, size, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    o = _bl(bpy.context.active_object); o.name = name; o.scale = (size[0], size[1], 1); o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat); return o


def _m(name):
    m = bpy.data.materials.get(name)
    if m: return m, None
    m, nt = _mat(name); return m, nt


# ------------------------------------------------------------------ materials (procedural, world-space so nothing stretches)
def mat_wallpaper():
    m, nt = _m("BR_wallpaper")
    if nt is None: return m
    out = _n(nt, "ShaderNodeOutputMaterial", (1100, 0)); b = _n(nt, "ShaderNodeBsdfPrincipled", (800, 0))
    b.inputs["Roughness"].default_value = 0.82
    tc = _n(nt, "ShaderNodeTexCoord", (-1200, 0)); geo = tc.outputs["Object"]
    # chevron-ish wallpaper pattern: two faint wave stripes
    wv = _n(nt, "ShaderNodeTexWave", (-900, 200)); wv.wave_type = "BANDS"; wv.bands_direction = "X"; wv.inputs["Scale"].default_value = 18
    wv.inputs["Distortion"].default_value = 2.0; nt.links.new(geo, wv.inputs[0])
    base = _n(nt, "ShaderNodeMix", (-600, 200)); base.data_type = "RGBA"
    base.inputs[6].default_value = (0.66, 0.56, 0.24, 1); base.inputs[7].default_value = (0.60, 0.50, 0.20, 1)
    nt.links.new(wv.outputs["Fac"], base.inputs[0])
    # water stains / mould
    st = _n(nt, "ShaderNodeTexNoise", (-900, -100)); st.inputs["Scale"].default_value = 1.6; st.inputs["Detail"].default_value = 10
    st.inputs["Roughness"].default_value = 0.65; nt.links.new(geo, st.inputs[0])
    sr = _n(nt, "ShaderNodeValToRGB", (-600, -100)); sr.color_ramp.elements[0].position = 0.55; sr.color_ramp.elements[1].position = 0.75
    nt.links.new(st.outputs["Fac"], sr.inputs[0])
    stain = _n(nt, "ShaderNodeMix", (-300, 100)); stain.data_type = "RGBA"; stain.blend_type = "MULTIPLY"
    nt.links.new(sr.outputs[0], stain.inputs[0]); nt.links.new(base.outputs[2], stain.inputs[6]); stain.inputs[7].default_value = (0.62, 0.52, 0.32, 1)
    # grime near the floor
    sep = _n(nt, "ShaderNodeSeparateXYZ", (-900, -350)); nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    gr = _n(nt, "ShaderNodeMapRange", (-600, -350)); gr.inputs[1].default_value = 0.0; gr.inputs[2].default_value = 0.25
    gr.inputs[3].default_value = 1.0; gr.inputs[4].default_value = 0.0; nt.links.new(sep.outputs["Z"], gr.inputs[0])
    grime = _n(nt, "ShaderNodeMix", (0, 0)); grime.data_type = "RGBA"; grime.blend_type = "MULTIPLY"
    nt.links.new(gr.outputs[0], grime.inputs[0]); nt.links.new(stain.outputs[2], grime.inputs[6]); grime.inputs[7].default_value = (0.55, 0.47, 0.30, 1)
    nt.links.new(grime.outputs[2], b.inputs["Base Color"])
    bp = _n(nt, "ShaderNodeBump", (500, -250)); bp.inputs["Strength"].default_value = 0.08
    nt.links.new(st.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return m


def mat_carpet(wet=0.35):
    m, nt = _m("BR_carpet")
    if nt is None: return m
    out = _n(nt, "ShaderNodeOutputMaterial", (900, 0)); b = _n(nt, "ShaderNodeBsdfPrincipled", (600, 0))
    tc = _n(nt, "ShaderNodeTexCoord", (-900, 0)); geo = tc.outputs["Object"]
    fib = _n(nt, "ShaderNodeTexNoise", (-600, 200)); fib.inputs["Scale"].default_value = 220; fib.inputs["Detail"].default_value = 6; nt.links.new(geo, fib.inputs[0])
    col = _n(nt, "ShaderNodeValToRGB", (-300, 200)); col.color_ramp.elements[0].color = (0.30, 0.24, 0.11, 1); col.color_ramp.elements[1].color = (0.46, 0.38, 0.19, 1)
    nt.links.new(fib.outputs["Fac"], col.inputs[0])
    wetn = _n(nt, "ShaderNodeTexNoise", (-600, -150)); wetn.inputs["Scale"].default_value = 0.9; wetn.inputs["Detail"].default_value = 4; nt.links.new(geo, wetn.inputs[0])
    wr = _n(nt, "ShaderNodeValToRGB", (-300, -150)); wr.color_ramp.elements[0].position = 1 - wet; wr.color_ramp.elements[1].position = min(1, 1 - wet + 0.12)
    nt.links.new(wetn.outputs["Fac"], wr.inputs[0])
    dark = _n(nt, "ShaderNodeMix", (100, 150)); dark.data_type = "RGBA"; dark.blend_type = "MULTIPLY"
    nt.links.new(wr.outputs[0], dark.inputs[0]); nt.links.new(col.outputs[0], dark.inputs[6]); dark.inputs[7].default_value = (0.55, 0.5, 0.42, 1)
    nt.links.new(dark.outputs[2], b.inputs["Base Color"])
    rough = _n(nt, "ShaderNodeMapRange", (100, -150)); rough.inputs[3].default_value = 0.95; rough.inputs[4].default_value = 0.45
    nt.links.new(wr.outputs[0], rough.inputs[0]); nt.links.new(rough.outputs[0], b.inputs["Roughness"])
    bp = _n(nt, "ShaderNodeBump", (300, -300)); bp.inputs["Strength"].default_value = 0.35; nt.links.new(fib.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs[0], b.inputs["Normal"]); nt.links.new(b.outputs[0], out.inputs["Surface"])
    return m


def mat_ceiling():
    m, nt = _m("BR_ceiling")
    if nt is None: return m
    out = _n(nt, "ShaderNodeOutputMaterial", (900, 0)); b = _n(nt, "ShaderNodeBsdfPrincipled", (600, 0)); b.inputs["Roughness"].default_value = 0.9
    tc = _n(nt, "ShaderNodeTexCoord", (-900, 0))
    br = _n(nt, "ShaderNodeTexBrick", (-500, 100)); br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.012; br.inputs["Brick Width"].default_value = 0.6; br.inputs["Row Height"].default_value = 0.6
    br.offset = 0.0
    br.inputs["Color1"].default_value = (0.70, 0.66, 0.52, 1); br.inputs["Color2"].default_value = (0.66, 0.62, 0.48, 1); br.inputs["Mortar"].default_value = (0.42, 0.38, 0.30, 1)
    nt.links.new(tc.outputs["Object"], br.inputs[0]); nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    bp = _n(nt, "ShaderNodeBump", (300, -200)); bp.inputs["Strength"].default_value = 0.3; nt.links.new(br.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs[0], b.inputs["Normal"]); nt.links.new(b.outputs[0], out.inputs["Surface"])
    return m


def mat_simple(name, col, rough=0.6, metal=0.0, emit=None, strength=0.0):
    m, nt = _m(name)
    if nt is None: return m
    out = _n(nt, "ShaderNodeOutputMaterial", (500, 0)); b = _n(nt, "ShaderNodeBsdfPrincipled", (200, 0))
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = strength
    nt.links.new(b.outputs[0], out.inputs["Surface"]); return m


def mat_concrete(dirty=0.5):
    m, nt = _m("BR_concrete")
    if nt is None: return m
    out = _n(nt, "ShaderNodeOutputMaterial", (900, 0)); b = _n(nt, "ShaderNodeBsdfPrincipled", (600, 0))
    tc = _n(nt, "ShaderNodeTexCoord", (-900, 0)); geo = tc.outputs["Object"]
    nz = _n(nt, "ShaderNodeTexNoise", (-600, 100)); nz.inputs["Scale"].default_value = 6; nz.inputs["Detail"].default_value = 12; nt.links.new(geo, nz.inputs[0])
    cr = _n(nt, "ShaderNodeValToRGB", (-300, 100)); cr.color_ramp.elements[0].color = (0.16, 0.16, 0.15, 1); cr.color_ramp.elements[1].color = (0.34, 0.33, 0.30, 1)
    nt.links.new(nz.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs["Base Color"])
    rg = _n(nt, "ShaderNodeMapRange", (0, -100)); rg.inputs[3].default_value = 0.35; rg.inputs[4].default_value = 0.9
    nt.links.new(nz.outputs["Fac"], rg.inputs[0]); nt.links.new(rg.outputs[0], b.inputs["Roughness"])
    bp = _n(nt, "ShaderNodeBump", (300, -250)); bp.inputs["Strength"].default_value = 0.25; nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs[0], b.inputs["Normal"]); nt.links.new(b.outputs[0], out.inputs["Surface"]); return m


def mat_panel(strength=9.0):
    return mat_simple("BR_panel", (0.95, 0.93, 0.85), 0.4, emit=(1.0, 0.96, 0.82), strength=strength)


# ------------------------------------------------------------------ maze
def _maze(cw, ch, seed, open_frac=0.42):
    """walls on a grid: random spanning tree (always connected) then knock out extra walls (Backrooms = open, irregular)."""
    r = random.Random(seed)
    walls = {("v", x, y) for x in range(cw + 1) for y in range(ch)} | {("h", x, y) for x in range(cw) for y in range(ch + 1)}
    seen = {(0, 0)}; stack = [(0, 0)]
    while stack:
        x, y = stack[-1]
        nb = [(x + dx, y + dy, dx, dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + dx < cw and 0 <= y + dy < ch and (x + dx, y + dy) not in seen]
        if not nb: stack.pop(); continue
        nx, ny, dx, dy = r.choice(nb); seen.add((nx, ny)); stack.append((nx, ny))
        walls.discard(("v", max(x, nx), y) if dx else ("h", x, max(y, ny)))
    inner = [w for w in walls if not ((w[0] == "v" and w[1] in (0, cw)) or (w[0] == "h" and w[2] in (0, ch)))]
    for w in r.sample(inner, int(len(inner) * open_frac)): walls.discard(w)
    return walls


def level0(origin=(0, 300, 0), cells=(9, 9), cell=3.2, seed=6, lights_every=2, doorway=1.1, corridor=True, shadow_every=4):
    """Level 0. Returns {"center", "cells": [[world centre of each cell]], "lights": [...], "panels": [...]}"""
    o0 = Vector(origin); cw, ch = cells
    W, D = cw * cell, ch * cell
    for ob in list(BR.objects):
        if ob.name.startswith("BR0_"): bpy.data.objects.remove(ob)
    _plane("BR0_floor", o0 + Vector((W / 2, D / 2, 0)), (W, D), mat_carpet())
    _plane("BR0_ceiling", o0 + Vector((W / 2, D / 2, H_ROOM)), (W, D), mat_ceiling(), rot=(math.pi, 0, 0))
    wp = mat_wallpaper(); trim = mat_simple("BR_trim", (0.32, 0.24, 0.12), 0.5)
    r = random.Random(seed)
    walls = _maze(cw, ch, seed)
    cx = cw // 2
    if corridor:   # one long straight hallway (the "something standing at the end of the hall" shots)
        for y in range(1, ch): walls.discard(("h", cx, y))
        for y in range(ch): walls.add(("v", cx, y)); walls.add(("v", cx + 1, y))
    for kind, x, y in sorted(walls):
        if kind == "v":
            p = o0 + Vector((x * cell, (y + 0.5) * cell, H_ROOM / 2)); ln, rotz = cell, math.pi / 2
        else:
            p = o0 + Vector(((x + 0.5) * cell, y * cell, H_ROOM / 2)); ln, rotz = cell, 0.0
        border = (kind == "v" and x in (0, cw)) or (kind == "h" and y in (0, ch))
        gap = 0 if border or r.random() < 0.35 else doorway                # many inner walls get a doorway
        segs = [(-(ln) / 2, ln / 2)] if not gap else [(-ln / 2, -gap / 2), (gap / 2, ln / 2)]
        for i, (a, b) in enumerate(segs):
            L = b - a; c = (a + b) / 2
            off = Vector((c, 0, 0)) if rotz == 0 else Vector((0, c, 0))
            _box(f"BR0_w{kind}{x}_{y}_{i}", p + off, (L if rotz == 0 else 0.16, 0.16 if rotz == 0 else L, H_ROOM), wp)
            _box(f"BR0_t{kind}{x}_{y}_{i}", p + off + Vector((0, 0, -H_ROOM / 2 + 0.06)), ((L if rotz == 0 else 0.18), (0.18 if rotz == 0 else L), 0.12), trim)
        if gap:   # header above the doorway
            _box(f"BR0_hd{kind}{x}_{y}", p + Vector((0, 0, H_ROOM / 2 - 0.25)), (gap if rotz == 0 else 0.16, 0.16 if rotz == 0 else gap, 0.5), wp)
    lights, panels = [], []
    pm = mat_panel()
    for x in range(cw):
        for y in range(ch):
            if (x + y) % lights_every: continue
            c = o0 + Vector(((x + 0.5) * cell, (y + 0.5) * cell, H_ROOM - 0.01))
            pan = _box(f"BR0_panel{x}_{y}", c, (1.2, 0.6, 0.02), pm); panels.append(pan)
            ld = bpy.data.lights.new(f"BR0_L{x}_{y}", "AREA"); ld.shape = "RECTANGLE"; ld.size = 1.2; ld.size_y = 0.6
            ld.energy = 55; ld.color = (1.0, 0.95, 0.80)
            try: ld.use_shadow = ((x * 7 + y * 3) % shadow_every == 0) or (corridor and x == cx)   # few shadow casters (speed)
            except Exception: pass
            lo = _bl(bpy.data.objects.new(f"BR0_L{x}_{y}", ld)); lo.location = c - Vector((0, 0, 0.03)); lights.append(lo)
    centres = [[o0 + Vector(((x + 0.5) * cell, (y + 0.5) * cell, 0)) for y in range(ch)] for x in range(cw)]
    corr = [o0 + Vector(((cx + 0.5) * cell, (y + 0.5) * cell, 0)) for y in range(ch)] if corridor else []
    return {"center": o0 + Vector((W / 2, D / 2, 0)), "cells": centres, "lights": lights, "panels": panels, "cell": cell, "origin": o0,
            "corridor": corr, "corridor_x": cx}


def pipe_rooms(origin=(0, 340, 0), cells=(6, 5), cell=3.2, seed=3):
    """Darker 'pipe' level: concrete, pipes along the ceiling, puddles + mud, a few dying lights."""
    o0 = Vector(origin); cw, ch = cells; W, D = cw * cell, ch * cell
    for ob in list(BR.objects):
        if ob.name.startswith("BR1_"): bpy.data.objects.remove(ob)
    con = mat_concrete(); pipe = mat_simple("BR_pipe", (0.12, 0.11, 0.10), 0.35, metal=0.9)
    _plane("BR1_floor", o0 + Vector((W / 2, D / 2, 0)), (W, D), con)
    _plane("BR1_ceiling", o0 + Vector((W / 2, D / 2, H_ROOM)), (W, D), con, rot=(math.pi, 0, 0))
    r = random.Random(seed)
    for kind, x, y in sorted(_maze(cw, ch, seed, 0.5)):
        if kind == "v": p = o0 + Vector((x * cell, (y + 0.5) * cell, H_ROOM / 2)); size = (0.25, cell, H_ROOM)
        else: p = o0 + Vector(((x + 0.5) * cell, y * cell, H_ROOM / 2)); size = (cell, 0.25, H_ROOM)
        border = (kind == "v" and x in (0, cw)) or (kind == "h" and y in (0, ch))
        if border or r.random() < 0.55: _box(f"BR1_w{kind}{x}_{y}", p, size, con)
    for i in range(14):   # pipes
        y = o0.y + r.uniform(0.4, D - 0.4); rad = r.uniform(0.05, 0.12); z = H_ROOM - rad - r.uniform(0.05, 0.3)
        bpy.ops.mesh.primitive_cylinder_add(radius=rad, depth=W, location=(o0.x + W / 2, y, z), rotation=(0, math.pi / 2, 0), vertices=20)
        pp = _bl(bpy.context.active_object); pp.name = f"BR1_pipe{i}"; pp.data.materials.append(pipe); bpy.ops.object.shade_smooth()
    lights = []
    for i in range(cw * ch // 2):
        x, y = r.randrange(cw), r.randrange(ch)
        c = o0 + Vector(((x + 0.5) * cell, (y + 0.5) * cell, H_ROOM - 0.35))
        ld = bpy.data.lights.new(f"BR1_L{i}", "POINT"); ld.energy = 60; ld.color = (1.0, 0.85, 0.6); ld.shadow_soft_size = 0.1
        lo = _bl(bpy.data.objects.new(f"BR1_L{i}", ld)); lo.location = c; lights.append(lo)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=c + Vector((0, 0, 0.06)))
        bulb = _bl(bpy.context.active_object); bulb.name = f"BR1_bulb{i}"; bulb.data.materials.append(mat_simple("BR_bulb", (1, 0.9, 0.7), 0.3, emit=(1, 0.8, 0.5), strength=25))
    centres = [[o0 + Vector(((x + 0.5) * cell, (y + 0.5) * cell, 0)) for y in range(ch)] for x in range(cw)]
    return {"center": o0 + Vector((W / 2, D / 2, 0)), "cells": centres, "lights": lights, "cell": cell, "origin": o0}


def school_hall(origin=(0, 260, 0), length=24.0, width=3.4):
    """Night school corridor along +Y: tiled floor, painted walls, lockers, red EXIT signs (the only light), gym + janitor doors."""
    o0 = Vector(origin)
    for ob in list(BR.objects):
        if ob.name.startswith("BRS_"): bpy.data.objects.remove(ob)
    tile = mat_simple("BR_tile", (0.42, 0.42, 0.40), 0.25)
    wall = mat_simple("BR_schoolwall", (0.55, 0.58, 0.60), 0.75)
    locker = mat_simple("BR_locker", (0.10, 0.22, 0.42), 0.4, metal=0.6)
    _plane("BRS_floor", o0 + Vector((0, length / 2, 0)), (width, length), tile)
    _plane("BRS_ceiling", o0 + Vector((0, length / 2, 3.0)), (width, length), wall, rot=(math.pi, 0, 0))
    for sx in (-1, 1):
        _box(f"BRS_wall{sx}", o0 + Vector((sx * width / 2, length / 2, 1.5)), (0.2, length, 3.0), wall)
    _box("BRS_end0", o0 + Vector((0, 0, 1.5)), (width, 0.2, 3.0), wall); _box("BRS_end1", o0 + Vector((0, length, 1.5)), (width, 0.2, 3.0), wall)
    for i in range(int(length / 0.42)):
        y = 0.6 + i * 0.42
        if 9.0 < y < 13.0: continue                    # gap for the doors (gym / yellow door / janitor) on the left wall
        _box(f"BRS_lockL{i}", o0 + Vector((-width / 2 + 0.25, y, 0.95)), (0.3, 0.38, 1.8), locker)
        _box(f"BRS_lockR{i}", o0 + Vector((width / 2 - 0.25, y, 0.95)), (0.3, 0.38, 1.8), locker)
    sign = mat_simple("BR_exitsign", (0.6, 0.02, 0.02), 0.4, emit=(1, 0.05, 0.03), strength=18)
    lights = []
    for i, y in enumerate((2.0, length - 2.0)):
        _box(f"BRS_exit{i}", o0 + Vector((0, y, 2.75)), (0.45, 0.08, 0.18), sign)
        ld = bpy.data.lights.new(f"BRS_exitL{i}", "POINT"); ld.energy = 25; ld.color = (1, 0.08, 0.05); ld.shadow_soft_size = 0.2
        lo = _bl(bpy.data.objects.new(f"BRS_exitL{i}", ld)); lo.location = o0 + Vector((0, y, 2.5)); lights.append(lo)
    moon = bpy.data.lights.new("BRS_moon", "AREA"); moon.energy = 60; moon.size = 6; moon.color = (0.45, 0.55, 0.9)
    mo = _bl(bpy.data.objects.new("BRS_moon", moon)); mo.location = o0 + Vector((0, length / 2, 2.9)); lights.append(mo)
    return {"door_left_x": o0.x - width / 2 + 0.11, "door_y": o0.y + 11.0, "origin": o0, "lights": lights, "length": length, "width": width}


def bedroom(origin=(0, 230, 0)):
    o0 = Vector(origin)
    for ob in list(BR.objects):
        if ob.name.startswith("BRB_"): bpy.data.objects.remove(ob)
    wall = mat_simple("BR_bedwall", (0.32, 0.36, 0.42), 0.8); wood = mat_simple("BR_wood", (0.25, 0.15, 0.08), 0.5)
    sheet = mat_simple("BR_sheet", (0.75, 0.75, 0.78), 0.9)
    _plane("BRB_floor", o0 + Vector((0, 0, 0)), (4.2, 4.2), wood)
    for i, (p, s) in enumerate(((Vector((0, 2.1, 1.4)), (4.2, 0.15, 2.8)), (Vector((-2.1, 0, 1.4)), (0.15, 4.2, 2.8)), (Vector((2.1, 0, 1.4)), (0.15, 4.2, 2.8)))):
        _box(f"BRB_wall{i}", o0 + p, s, wall)
    bed = _box("BRB_bed", o0 + Vector((-1.2, 0.6, 0.25)), (1.0, 2.0, 0.5), wood)
    mattress = _box("BRB_mattress", o0 + Vector((-1.2, 0.6, 0.58)), (0.95, 1.95, 0.16), sheet)
    ld = bpy.data.lights.new("BRB_lamp", "POINT"); ld.energy = 30; ld.color = (1, 0.7, 0.4); ld.shadow_soft_size = 0.15
    lo = _bl(bpy.data.objects.new("BRB_lamp", ld)); lo.location = o0 + Vector((-0.4, 1.7, 0.9))
    return {"origin": o0, "bed": bed, "mattress": mattress, "lamp": lo, "door_wall_y": o0.y + 2.02}


# ------------------------------------------------------------------ doors
def yellow_door(name, loc, yaw=0.0):
    paint = mat_simple("BR_yellowdoor", (0.78, 0.62, 0.12), 0.45)
    frame = mat_simple("BR_doorframe", (0.2, 0.15, 0.08), 0.5); metal = mat_simple("BR_handle", (0.8, 0.75, 0.6), 0.25, metal=1)
    root = _bl(bpy.data.objects.new(f"BRD_{name}", None)); root.location = loc; root.rotation_euler = (0, 0, yaw)
    for i, (p, s) in enumerate(((Vector((-0.5, 0, 1.08)), (0.08, 0.14, 2.16)), (Vector((0.5, 0, 1.08)), (0.08, 0.14, 2.16)), (Vector((0, 0, 2.2)), (1.08, 0.14, 0.08)))):
        fo = _box(f"BRD_{name}_frame{i}", p, s, frame); fo.parent = root
    hinge = _bl(bpy.data.objects.new(f"BRD_{name}_hinge", None)); hinge.parent = root; hinge.location = (-0.46, 0, 0)
    slab = _box(f"BRD_{name}_slab", (0.46, 0, 1.06), (0.9, 0.05, 2.1), paint); slab.parent = hinge
    hd = _box(f"BRD_{name}_handle", (0.82, -0.05, 1.0), (0.12, 0.03, 0.03), metal); hd.parent = hinge
    return root


def door_open(name, f0, f1, angle=95.0):
    h = O[f"BRD_{name}_hinge"]
    h.rotation_euler = (0, 0, 0); kf(h, "rotation_euler", f0, "BEZIER")
    h.rotation_euler = (0, 0, math.radians(angle)); kf(h, "rotation_euler", f1, "BEZIER")


def door_close(name, f0, f1, angle=95.0):
    h = O[f"BRD_{name}_hinge"]
    h.rotation_euler = (0, 0, math.radians(angle)); kf(h, "rotation_euler", f0, "BEZIER")
    h.rotation_euler = (0, 0, 0); kf(h, "rotation_euler", f1, "BEZIER")


def exit_door(name, loc, yaw=0.0):
    root = yellow_door(name, loc, yaw)
    O[f"BRD_{name}_slab"].data.materials[0] = mat_simple("BR_metaldoor", (0.28, 0.29, 0.30), 0.35, metal=0.8)
    sign = mat_simple("BR_exitsign", (0.6, 0.02, 0.02), 0.4, emit=(1, 0.05, 0.03), strength=18)
    s = _box(f"BRD_{name}_sign", (0, -0.06, 2.42), (0.5, 0.06, 0.2), sign); s.parent = root
    ld = bpy.data.lights.new(f"BRD_{name}_red", "POINT"); ld.energy = 40; ld.color = (1, 0.06, 0.04); ld.shadow_soft_size = 0.2
    lo = _bl(bpy.data.objects.new(f"BRD_{name}_red", ld)); lo.parent = root; lo.location = (0, -0.4, 2.3)
    return root


# ------------------------------------------------------------------ light behaviour
def flicker(lights, f0, f1, seed=1, rate=0.06, panels=()):
    """Fluorescent flicker: short random dips/blinks (lights + their emissive panels)."""
    r = random.Random(seed)
    base = {lo.name: lo.data.energy for lo in lights}
    for f in range(f0, f1, 2):
        on = 1.0
        if r.random() < rate: on = r.choice([0.0, 0.15, 0.4])
        for lo in lights:
            lo.data.energy = base[lo.name] * on; kf(lo.data, "energy", f, "CONSTANT")


def blackout(lights, f0, f1, panels=()):
    """All lights off from f0 to f1 (panels go dark too)."""
    base = {lo.name: lo.data.energy for lo in lights}
    for lo in lights:
        kf(lo.data, "energy", f0 - 1, "CONSTANT")
        lo.data.energy = 0; kf(lo.data, "energy", f0, "CONSTANT")
        lo.data.energy = base[lo.name]; kf(lo.data, "energy", f1, "CONSTANT")
    pm = bpy.data.materials.get("BR_panel")
    if pm:
        b = next(n for n in pm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); inp = b.inputs["Emission Strength"]; v = inp.default_value
        kf(pm.node_tree, f'nodes["{b.name}"].inputs[{list(b.inputs).index(inp)}].default_value', f0 - 1, "CONSTANT")
        inp.default_value = 0; kf(pm.node_tree, f'nodes["{b.name}"].inputs[{list(b.inputs).index(inp)}].default_value', f0, "CONSTANT")
        inp.default_value = v; kf(pm.node_tree, f'nodes["{b.name}"].inputs[{list(b.inputs).index(inp)}].default_value', f1, "CONSTANT")


# ------------------------------------------------------------------ steam / gas / mud
def _puff_material(name, color, density):
    m, nt = _mat(name)
    out = _n(nt, "ShaderNodeOutputMaterial", (800, 0)); pv = _n(nt, "ShaderNodeVolumePrincipled", (500, 0))
    pv.inputs["Color"].default_value = (*color, 1)
    tc = _n(nt, "ShaderNodeTexCoord", (-800, 0)); mp = _n(nt, "ShaderNodeMapping", (-600, 0)); nt.links.new(tc.outputs["Generated"], mp.inputs[0])
    mp.inputs["Location"].driver_add("default_value", 2).driver.expression = "-frame/90"
    nz = _n(nt, "ShaderNodeTexNoise", (-400, 0)); nz.noise_dimensions = "4D"; nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 6
    nz.inputs["W"].driver_add("default_value").driver.expression = "frame/60"; nt.links.new(mp.outputs[0], nz.inputs[0])
    gr = _n(nt, "ShaderNodeTexGradient", (-400, -250)); gr.gradient_type = "SPHERICAL"
    m2 = _n(nt, "ShaderNodeMapping", (-600, -250)); m2.inputs["Location"].default_value = (-0.5, -0.5, -0.5); m2.inputs["Scale"].default_value = (2, 2, 2)
    nt.links.new(tc.outputs["Generated"], m2.inputs[0]); nt.links.new(m2.outputs[0], gr.inputs[0])
    mul = _n(nt, "ShaderNodeMath", (-150, -100)); mul.operation = "MULTIPLY"; nt.links.new(nz.outputs["Fac"], mul.inputs[0]); nt.links.new(gr.outputs["Fac"], mul.inputs[1])
    ramp = _n(nt, "ShaderNodeMapRange", (100, -100)); ramp.inputs[1].default_value = 0.12; ramp.inputs[2].default_value = 0.5; ramp.inputs[4].default_value = density
    nt.links.new(mul.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], pv.inputs["Density"])
    nt.links.new(pv.outputs[0], out.inputs["Volume"]); return m


def steam(name, loc, f0, f1, size=(1.2, 1.2, 1.8), color=(0.85, 0.85, 0.85), density=2.5, rise=0.9):
    """A puff of white steam (pipe leak) from f0 to f1, rising and growing."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = _bl(bpy.context.active_object); o.name = f"BRV_{name}"; o.data.materials.append(_puff_material(f"BRV_{name}", color, density))
    o.visible_shadow = False
    o.scale = (0.01, 0.01, 0.01); kf(o, "scale", f0 - 1, "CONSTANT")
    o.scale = (size[0] * 0.5, size[1] * 0.5, size[2] * 0.4); kf(o, "scale", f0, "BEZIER")
    o.scale = size; o.location = Vector(loc) + Vector((0, 0, rise * 0.5)); kf(o, "scale", f0 + int((f1 - f0) * 0.6), "BEZIER"); kf(o, "location", f0 + int((f1 - f0) * 0.6), "BEZIER")
    o.location = Vector(loc); kf(o, "location", f0 - 1, "CONSTANT")
    o.scale = (0.01, 0.01, 0.01); kf(o, "scale", f1, "CONSTANT")
    return o


def gas(name, loc, f0, f1, color=(0.35, 0.7, 0.4), size=(4.0, 4.0, 2.4), density=3.5):
    """Thick green gas cloud (vent burst) that fills a room from f0 to f1."""
    return steam(name, loc, f0, f1, size=size, color=color, density=density, rise=0.4)


def mud(name, loc, size=(1.6, 1.1), seed=0):
    """Glossy brown mud patch (thick, a bit raised, wet highlights)."""
    m, nt = _m("BR_mud")
    if nt is not None:
        out = _n(nt, "ShaderNodeOutputMaterial", (700, 0)); b = _n(nt, "ShaderNodeBsdfPrincipled", (400, 0))
        b.inputs["Base Color"].default_value = (0.08, 0.05, 0.025, 1); b.inputs["Roughness"].default_value = 0.18
        try: b.inputs["Coat Weight"].default_value = 0.5
        except Exception: pass
        tc = _n(nt, "ShaderNodeTexCoord", (-500, 0)); nz = _n(nt, "ShaderNodeTexNoise", (-300, 0)); nz.inputs["Scale"].default_value = 14; nz.inputs["Detail"].default_value = 8
        nt.links.new(tc.outputs["Object"], nz.inputs[0]); bp = _n(nt, "ShaderNodeBump", (150, -150)); bp.inputs["Strength"].default_value = 0.5
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"]); nt.links.new(b.outputs[0], out.inputs["Surface"])
    p = Vector(loc); p.z = ground(p.x, p.y, p.z + 1.0) + 0.01
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=0.5, fill_type="NGON", location=p)
    o = _bl(bpy.context.active_object); o.name = f"BRM_{name}"; o.scale = (size[0], size[1], 1)
    r = random.Random(seed)
    for v in o.data.vertices:
        if v.co.length > 0.3: v.co *= r.uniform(0.75, 1.15)
    sd = o.modifiers.new("sub", "SUBSURF"); sd.levels = 2; sd.render_levels = 2
    so = o.modifiers.new("thick", "SOLIDIFY"); so.thickness = 0.02
    o.data.materials.append(m); bpy.ops.object.shade_smooth()
    return o


# ------------------------------------------------------------------ the Hollow (tall black entity)
def hollow(name="Hollow", base="Avatar01", height_scale=1.7, arm_scale=1.45):
    """Builds the monster from a copy of an IK avatar: black tar skin, no hair/face, long thin arms, two white glowing eyes.
    Afterwards it is animated like any IK avatar: key_root(name, ...), key_pose / ik_hand / body ... (name is its key)."""
    if O.get(f"IK_{name}"): return O[f"IK_{name}"]
    src_arm = O[f"IK_{base}"]
    root = _bl(bpy.data.objects.new(f"{name}_ROOT", None)); root.location = (0, 0, -100)
    arm = src_arm.copy(); arm.data = src_arm.data.copy(); arm.name = f"IK_{name}"; BR.objects.link(arm)
    if src_arm.animation_data: arm.animation_data_clear()
    arm.parent = root; arm.matrix_parent_inverse = Matrix.Identity(4)
    arm.location = (0, 0, 0); arm.rotation_euler = (0, 0, math.pi); s = 0.3 * height_scale; arm.scale = (s * 0.8, s * 0.8, s)
    tar = mat_simple("BR_tar", (0.008, 0.008, 0.01), 0.28)
    try:
        b = next(n for n in tar.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Coat Weight"].default_value = 0.6
    except Exception: pass
    for ch in [c for c in src_arm.children if c.type == "MESH" and c.name.startswith(f"IK_{base}_")]:
        c2 = ch.copy(); c2.data = ch.data.copy(); c2.name = ch.name.replace(f"IK_{base}_", f"IK_{name}_"); BR.objects.link(c2)
        c2.parent = arm
        for md in c2.modifiers:
            if md.type == "ARMATURE": md.object = arm
        c2.data.materials.clear(); c2.data.materials.append(tar)
        if c2.name.endswith("_Head"):
            hm = bpy.data.materials.new(f"{name}_HeadMat2"); hm.use_nodes = True
            hb = next(n for n in hm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); hb.inputs["Base Color"].default_value = (0.008, 0.008, 0.01, 1); hb.inputs["Roughness"].default_value = 0.3
            fs = hm.node_tree.nodes.new("ShaderNodeTexImage"); fs.name = "FaceSeq"      # empty: key_face is harmless on the Hollow
            c2.data.materials[0] = hm
    pb = arm.pose.bones
    for bn in ("Upperarm.R", "Upperarm.L", "Lowerarm.R", "Lowerarm.L"):
        pb[bn].scale = (0.8, arm_scale, 0.8)
    for bn in ("Upperleg.R", "Upperleg.L", "Lowerleg.R", "Lowerleg.L"): pb[bn].scale = (0.85, 1.1, 0.85)
    eye = mat_simple("BR_eye", (1, 1, 1), 0.2, emit=(1, 1, 1), strength=30)
    bpy.context.view_layer.update()
    head = O[f"IK_{name}_Head"]; dg = bpy.context.evaluated_depsgraph_get(); he = head.evaluated_get(dg)
    pts = [he.matrix_world @ Vector(c) for c in he.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ctr = (mn + mx) / 2; half_w = (mx.x - mn.x) / 2
    for sx in (-1, 1):                                   # the Hollow faces -Y like the cast: eyes on the -Y face of the head
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045 * height_scale / 1.7, location=(ctr.x + sx * half_w * 0.38, mn.y - 0.004, ctr.z + (mx.z - mn.z) * 0.08))
        e = _bl(bpy.context.active_object); e.name = f"{name}_eye{sx}"; e.data.materials.append(eye); e.scale = (1, 0.35, 1)
        mw = e.matrix_world.copy(); e.parent = arm; e.parent_type = "BONE"; e.parent_bone = "Head"
        bpy.context.view_layer.update(); e.matrix_world = mw
    arm["leos_ik"] = name
    return arm


def unkey_view(exposure=0.0):
    """The town scene keys view_settings (exposure/look per shot); levels need their own fixed exposure."""
    ad = sc.animation_data; act = ad.action if ad else None
    if act:
        bags = [act] if (hasattr(act, "fcurves") and len(getattr(act, "layers", [])) == 0) else                [cb for ly in act.layers for st in ly.strips for cb in st.channelbags]
        for bag in bags:
            for fc in [f for f in bag.fcurves if f.data_path.startswith("view_settings")]:
                bag.fcurves.remove(fc)
    sc.view_settings.exposure = exposure


def backrooms_world(strength=0.22, color=(0.55, 0.45, 0.25)):
    """Closed Backrooms rooms: switch the town off, black world (no sky light leaking through walls), no sun."""
    keep = ("Avatar", "IK_", "TAG_", "V4", "FX_", "MAP_", "BR", "Hollow", "V3_")
    def walk(lc):
        for c in lc.children:
            if c.name in ("BACKROOMS", "POOLROOMS", "SUBURB", "REALISM", "PROPS", "MAP", "CAST", "CITY"): walk(c); continue
            if c.name == "SHADOWS" or not any(o.name.startswith(keep) for o in c.collection.all_objects):
                c.exclude = True
            else:
                walk(c)
    walk(bpy.context.view_layer.layer_collection)
    w = bpy.data.worlds.get("BR_world") or bpy.data.worlds.new("BR_world"); w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (*color, 1); bg.inputs[1].default_value = strength   # = light bouncing off the yellow walls
    sc.world = w
    if "LOOKS" in globals():
        for k, v in list(LOOKS.items()): LOOKS[k] = (v[0], v[1], 0.0, v[3], v[4], 0.0)
    sun = O.get("Sun")
    if sun: sun.data.energy = 0; sun.hide_render = True
    for o in O:
        if o.name.startswith(("V3_", "PIZZA", "TEDDY", "BUS")): o.hide_render = True
    unkey_view(0.0)


print("backrooms loaded")
