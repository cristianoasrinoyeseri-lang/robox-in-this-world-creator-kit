"""ROBOX IN THIS WORLD — Poolrooms (Backrooms Level 2), modeled procedurally from the owner's three concept images.
exec() after v03_base + v04_realism (+ backrooms.py for _bl/mat helpers).

    vault_hall(origin, bays=(6, 6), bay=4.0)     -> A: flooded hall, pointed groin vaults, square pillars, ceiling hole + ladder
    pool_hall(origin, size=(22, 16))             -> B: bright hall, round columns, curved pool cut into the floor, chrome rails
    tile_corridor(origin, length=18, width=1.5)  -> C: narrow flooded corridor, rounded corners, round wall lamps
All surfaces: glossy white ceramic tiles (procedural, tri-planar so nothing stretches) with grey grout; water = clear
chlorinated pool water (refraction + reflections + soft ripples). Each returns useful points (spawns, lights).
"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

PCOL = bpy.data.collections.get("POOLROOMS") or bpy.data.collections.new("POOLROOMS")
if PCOL.name not in sc.collection.children:
    sc.collection.children.link(PCOL)


def _pl(o):
    for c in list(o.users_collection): c.objects.unlink(o)
    PCOL.objects.link(o); return o


# ------------------------------------------------------------------ materials
TILE_TEX = os.path.join(KITR, "assets", "maps", "tex", "poolrooms")


def mat_tile(name="PR_tile", tile=0.14, color=(1.0, 1.0, 1.0), grout=None, dirty=0.15):
    """The owner's Poolrooms tile texture (8x8 rounded square tiles per image), box-projected in object space so it never
    stretches on floors, walls, pillars or vaults. Glossy tiles, matte grout (from the height map), light grime."""
    m = bpy.data.materials.get(name)
    if m: return m
    m, nt = _mat(name)
    out = _n(nt, "ShaderNodeOutputMaterial", (1100, 0)); b = _n(nt, "ShaderNodeBsdfPrincipled", (800, 0))
    tc = _n(nt, "ShaderNodeTexCoord", (-900, 0)); mp = _n(nt, "ShaderNodeMapping", (-700, 0))
    sc_ = 1.0 / (8 * tile); mp.inputs["Scale"].default_value = (sc_, sc_, sc_)
    nt.links.new(tc.outputs["Object"], mp.inputs[0])
    def img(fname, non_color=False, loc=(-400, 0)):
        t = _n(nt, "ShaderNodeTexImage", loc); t.image = bpy.data.images.load(os.path.join(TILE_TEX, fname), check_existing=True)
        t.projection = "BOX"; t.projection_blend = 0.08
        if non_color: t.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs[0], t.inputs[0]); return t
    dif = img("pool_tile_diff.png", loc=(-400, 200)); hgt = img("pool_tile_height.png", True, (-400, -200))
    tint = _n(nt, "ShaderNodeMix", (0, 250)); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.inputs[0].default_value = 1.0
    nt.links.new(dif.outputs["Color"], tint.inputs[6]); tint.inputs[7].default_value = (*color, 1)
    nz = _n(nt, "ShaderNodeTexNoise", (-400, 450)); nz.inputs["Scale"].default_value = 1.1; nz.inputs["Detail"].default_value = 8
    nt.links.new(tc.outputs["Object"], nz.inputs[0])
    gr = _n(nt, "ShaderNodeMapRange", (-150, 450)); gr.inputs[1].default_value = 0.45; gr.inputs[2].default_value = 0.85; gr.inputs[4].default_value = dirty
    nt.links.new(nz.outputs["Fac"], gr.inputs[0])
    dark = _n(nt, "ShaderNodeMix", (250, 250)); dark.data_type = "RGBA"; dark.blend_type = "MULTIPLY"
    nt.links.new(gr.outputs[0], dark.inputs[0]); nt.links.new(tint.outputs[2], dark.inputs[6]); dark.inputs[7].default_value = (0.62, 0.66, 0.58, 1)
    nt.links.new(dark.outputs[2], b.inputs["Base Color"])
    rr = _n(nt, "ShaderNodeMapRange", (250, -100)); rr.inputs[3].default_value = 0.75; rr.inputs[4].default_value = 0.05      # grout matte, tile glossy
    nt.links.new(hgt.outputs["Color"], rr.inputs[0]); nt.links.new(rr.outputs[0], b.inputs["Roughness"])
    try: b.inputs["Coat Weight"].default_value = 0.4; b.inputs["Coat Roughness"].default_value = 0.03
    except Exception: pass
    bp = _n(nt, "ShaderNodeBump", (550, -250)); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.004
    nt.links.new(hgt.outputs["Color"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return m


def mat_pool_water(name="PR_water", tint=(0.55, 0.85, 0.80), murky=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m, nt = _mat(name)
    out = _n(nt, "ShaderNodeOutputMaterial", (900, 0)); b = _n(nt, "ShaderNodeBsdfPrincipled", (600, 100))
    b.inputs["Base Color"].default_value = (*tint, 1); b.inputs["Roughness"].default_value = 0.015; b.inputs["IOR"].default_value = 1.333
    b.inputs["Transmission Weight"].default_value = 1.0
    tc = _n(nt, "ShaderNodeTexCoord", (-700, 0))
    nz = _n(nt, "ShaderNodeTexNoise", (-450, -100)); nz.noise_dimensions = "4D"; nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 3
    nz.inputs["W"].driver_add("default_value").driver.expression = "frame/48"; nt.links.new(tc.outputs["Object"], nz.inputs[0])
    bp = _n(nt, "ShaderNodeBump", (300, -150)); bp.inputs["Strength"].default_value = 0.18; bp.inputs["Distance"].default_value = 0.02
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    vol = _n(nt, "ShaderNodeVolumeAbsorption", (600, -200)); vol.inputs["Color"].default_value = (*tint, 1); vol.inputs["Density"].default_value = 0.6 + murky * 3
    nt.links.new(b.outputs[0], out.inputs["Surface"]); nt.links.new(vol.outputs[0], out.inputs["Volume"])
    try: m.surface_render_method = "DITHERED"; m.use_raytrace_refraction = True
    except Exception: pass
    return m


def mat_chrome():
    return mat_simple("PR_chrome", (0.9, 0.9, 0.92), 0.08, metal=1.0)


def _water_slab(name, center, size, z_top, depth=0.6):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(center[0], center[1], z_top - depth / 2))
    o = _pl(bpy.context.active_object); o.name = name; o.scale = (size[0], size[1], depth)
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat_pool_water()); o.visible_shadow = False
    return o


def _grid_mesh(name, xs, ys, zfun, mat):
    bm = bmesh.new(); vs = {}
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            vs[i, j] = bm.verts.new((x, y, zfun(x, y)))
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            bm.faces.new((vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _pl(bpy.data.objects.new(name, me)); o.data.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    return o


# ------------------------------------------------------------------ A: flooded vault hall (gothic groin vaults, no straight walls)
def vault_hall(origin=(0, 420, 0), bays=(10, 10), bay=5.0, peak=8.0, pillar=0.10, water=0.35, res=40, **_old):
    """Endless flooded hall like the owner's reference: pointed (gothic) groin vaults that rise straight out of the
    water from thin pointed piers and meet in diagonal creases — no vertical walls, no box pillars. Surface =
    max of two pointed barrel vaults per bay. Tiles follow the curves (box-projected tile material)."""
    for o in list(PCOL.objects):
        if o.name.startswith("PRA_"): bpy.data.objects.remove(o)
    o0 = Vector(origin); nx, ny = bays; W, D = nx * bay, ny * bay
    tile = mat_tile("PR_tile_big", tile=0.32)
    s_eff = bay / 2 - pillar; R = 1.5 * s_eff
    raw_peak = math.sqrt(R * R - (R - s_eff) ** 2); k = peak / raw_peak
    def prof(t):                     # t = distance from the pier line (0..bay/2) -> height (vertical tangent at the pier)
        t = max(0.0, t - pillar); t = min(t, s_eff)
        return k * math.sqrt(max(0.0, R * R - (R - t) ** 2))
    def z(x, y):
        lx = (x - o0.x) % bay; ly = (y - o0.y) % bay
        tx = min(lx, bay - lx); ty = min(ly, bay - ly)
        return o0.z + max(prof(tx), prof(ty))
    # cosine-clustered samples: dense close to the piers where the vault is steep
    one = sorted(set([bay / 2 * (1 - math.cos(math.pi / 2 * i / (res // 2))) for i in range(res // 2 + 1)] +
                     [bay - bay / 2 * (1 - math.cos(math.pi / 2 * i / (res // 2))) for i in range(res // 2 + 1)]))
    xs = sorted(set(round(o0.x + i * bay + u, 5) for i in range(nx) for u in one))
    ys = sorted(set(round(o0.y + j * bay + u, 5) for j in range(ny) for u in one))
    ceil = _grid_mesh("PRA_vault", xs, ys, z, tile)
    for p in ceil.data.polygons: p.flip()
    _grid_mesh("PRA_floor", [o0.x, o0.x + W], [o0.y, o0.y + D], lambda x, y: o0.z, tile)
    # far boundary: the outer arches open onto a dark tiled wall far away (lost in the dark like the reference)
    for kk, (pp, ss) in enumerate(((Vector((W / 2, -0.1, peak / 2)), (W, 0.2, peak)), (Vector((W / 2, D + 0.1, peak / 2)), (W, 0.2, peak)),
                                   (Vector((-0.1, D / 2, peak / 2)), (0.2, D, peak)), (Vector((W + 0.1, D / 2, peak / 2)), (0.2, D, peak)))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=o0 + pp)
        w = _pl(bpy.context.active_object); w.name = f"PRA_wall{kk}"; w.scale = ss; w.data.materials.append(tile)
    _water_slab("PRA_water", (o0.x + W / 2, o0.y + D / 2), (W, D), o0.z + water, depth=water + 0.05)
    # ceiling hole (glowing oculus) at the apex of the middle bay + a ladder hanging down from it
    mid = o0 + Vector(((nx // 2 + 0.5) * bay, (ny // 2 + 0.5) * bay, 0))
    top = z(mid.x, mid.y) - o0.z
    sky = mat_simple("PR_skylight", (0.8, 0.9, 1.0), 0.5, emit=(0.75, 0.9, 1.0), strength=5)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.75, depth=0.4, location=mid + Vector((0, 0, top + 0.05)))
    hole = _pl(bpy.context.active_object); hole.name = "PRA_oculus"; hole.data.materials.append(sky)
    chrome = mat_chrome(); lad_y = 0.45; lad_top = top - 0.4
    for sx in (-0.22, 0.22):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.018, depth=lad_top - 0.2, location=mid + Vector((sx, lad_y, (lad_top + 0.2) / 2)))
        r = _pl(bpy.context.active_object); r.name = f"PRA_ladder{sx}"; r.data.materials.append(chrome)
    for kk in range(int((lad_top - 1.2) / 0.3)):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=0.44, location=mid + Vector((0, lad_y, 1.2 + kk * 0.3)), rotation=(0, math.pi / 2, 0))
        r = _pl(bpy.context.active_object); r.name = f"PRA_rung{kk}"; r.data.materials.append(chrome)
    ld = bpy.data.lights.new("PRA_sun", "SPOT"); ld.energy = 6000; ld.color = (0.75, 0.9, 1.0); ld.spot_size = math.radians(95); ld.shadow_soft_size = 0.6
    lo = _pl(bpy.data.objects.new("PRA_sun", ld)); lo.location = mid + Vector((0, 0, top - 0.1))
    fill = bpy.data.lights.new("PRA_fill", "AREA"); fill.size = W * 0.6; fill.energy = 1800; fill.color = (0.40, 0.62, 0.66)
    fo = _pl(bpy.data.objects.new("PRA_fill", fill)); fo.location = mid + Vector((0, 0, peak * 0.55))
    return {"origin": o0, "size": (W, D), "mid": mid, "bay": bay, "water_z": o0.z + water, "lights": [lo, fo], "peak": peak,
            "bays": [[o0 + Vector(((i + 0.5) * bay, (j + 0.5) * bay, 0)) for j in range(ny)] for i in range(nx)]}


# ------------------------------------------------------------------ B: bright pool hall
def pool_hall(origin=(0, 470, 0), size=(22.0, 16.0), height=4.2, depth=1.1):
    for o in list(PCOL.objects):
        if o.name.startswith("PRB_"): bpy.data.objects.remove(o)
    o0 = Vector(origin); W, D = size; tile = mat_tile()
    def inside(x, y):   # curved pool: a superellipse lagoon shifted left + a round bay
        u = (x - (o0.x + W * 0.45)) / (W * 0.32); v = (y - (o0.y + D * 0.45)) / (D * 0.28)
        a = abs(u) ** 2.6 + abs(v) ** 2.6
        u2 = (x - (o0.x + W * 0.72)) / (W * 0.13); v2 = (y - (o0.y + D * 0.68)) / (D * 0.16)
        return min(a, u2 * u2 + v2 * v2)
    def zf(x, y):
        s = inside(x, y)
        if s < 0.85: return o0.z - depth
        if s < 1.0:
            u = (s - 0.85) / 0.15; return o0.z - depth * (1.0 - u * u * (3 - 2 * u))   # smooth curved pool wall
        return o0.z
    step = 0.05                                                           # fine grid + smoothing: no stair-step pool edge
    xs = [o0.x + i * step for i in range(int(W / step) + 1)]; ys = [o0.y + j * step for j in range(int(D / step) + 1)]
    fl = _grid_mesh("PRB_floor", xs, ys, zf, tile)
    sm = fl.modifiers.new("smooth", "SMOOTH"); sm.factor = 0.8; sm.iterations = 6
    _grid_mesh("PRB_ceiling", [o0.x, o0.x + W], [o0.y, o0.y + D], lambda x, y: o0.z + height, tile)
    for p in bpy.data.objects["PRB_ceiling"].data.polygons: p.flip()
    for k, (p, s) in enumerate(((Vector((W / 2, -0.1, height / 2)), (W, 0.2, height)), (Vector((W / 2, D + 0.1, height / 2)), (W, 0.2, height)),
                                (Vector((-0.1, D / 2, height / 2)), (0.2, D, height)), (Vector((W + 0.1, D / 2, height / 2)), (0.2, D, height)))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=o0 + p)
        w = _pl(bpy.context.active_object); w.name = f"PRB_wall{k}"; w.scale = s; w.data.materials.append(tile)
    r = random.Random(4); cols = []
    for pos in ((0.28, 0.25), (0.62, 0.22), (0.86, 0.45), (0.2, 0.7), (0.5, 0.82), (0.8, 0.85), (0.38, 0.5)):
        p = o0 + Vector((pos[0] * W, pos[1] * D, 0)); base = zf(p.x, p.y)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.38, depth=height - base + o0.z, location=(p.x, p.y, (base + o0.z + height) / 2), vertices=48)
        cl = _pl(bpy.context.active_object); cl.name = f"PRB_col{len(cols)}"; cl.data.materials.append(tile); bpy.ops.object.shade_smooth(); cols.append(cl)
    _water_slab("PRB_water", (o0.x + W / 2, o0.y + D / 2), (W - 0.1, D - 0.1), o0.z - 0.12, depth=depth)
    chrome = mat_chrome()     # pool ladder rails (bent tubes) at the lagoon edge
    cx_, cy_ = o0.x + W * 0.45, o0.y + D * 0.45                             # walk from the pool centre to the rim (-Y side)
    yy = cy_
    while yy > o0.y and inside(cx_, yy) < 1.0: yy -= 0.01
    edge = Vector((cx_, yy + 0.02, o0.z))                                   # rails start on the deck, go down into the water (+Y)
    for sx in (-0.25, 0.25):
        # real pool ladder: anchored in the deck, up, over the rim, down into the water
        pts = [Vector((sx, -0.5, 0.0)), Vector((sx, -0.45, 0.85)), Vector((sx, -0.15, 1.0)), Vector((sx, 0.12, 0.55)), Vector((sx, 0.2, -0.9))]
        cu = bpy.data.curves.new(f"PRB_rail{sx}", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.022; cu.bevel_resolution = 4
        sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1)
        for bpnt, pnt in zip(sp.bezier_points, pts):
            bpnt.co = pnt; bpnt.handle_left_type = bpnt.handle_right_type = "AUTO"
        ro = _pl(bpy.data.objects.new(f"PRB_rail{sx}", cu)); ro.location = edge; ro.data.materials.append(chrome)
    for k in range(3):                                                    # ladder steps down into the pool (owner's request)
        z = -0.15 - k * 0.3; y = 0.2 + 0.03 * k
        bpy.ops.mesh.primitive_cube_add(size=1, location=edge + Vector((0, y, z)))
        st = _pl(bpy.context.active_object); st.name = f"PRB_step{k}"; st.scale = (0.5, 0.07, 0.025)
        bv = st.modifiers.new("bevel", "BEVEL"); bv.width = 0.01; bv.segments = 2; st.data.materials.append(chrome)
    sun = bpy.data.lights.new("PRB_sun", "SUN"); sun.energy = 3.0; sun.angle = math.radians(2); sun.color = (1.0, 0.96, 0.88)
    so = _pl(bpy.data.objects.new("PRB_sun", sun)); so.rotation_euler = (math.radians(55), 0, math.radians(35))
    win = mat_simple("PR_window", (1, 1, 1), 0.5, emit=(1.0, 0.97, 0.9), strength=12)
    for k in range(4):   # high windows on the left wall make the bright patches
        bpy.ops.mesh.primitive_plane_add(size=1, location=o0 + Vector((0.01, D * (0.2 + 0.2 * k), height - 0.6)), rotation=(0, math.pi / 2, 0))
        wd = _pl(bpy.context.active_object); wd.name = f"PRB_win{k}"; wd.scale = (0.8, 1.6, 1); wd.data.materials.append(win)
    fill = bpy.data.lights.new("PRB_fill", "AREA"); fill.size = W; fill.energy = 1600; fill.color = (1.0, 0.98, 0.94)
    fo = _pl(bpy.data.objects.new("PRB_fill", fill)); fo.location = o0 + Vector((W / 2, D / 2, height - 0.1))
    return {"origin": o0, "size": (W, D), "columns": cols, "edge": edge, "lights": [fo], "deck": o0 + Vector((W * 0.15, D * 0.12, 0))}


# ------------------------------------------------------------------ C: narrow flooded tile corridor
def tile_corridor(origin=(0, 520, 0), length=18.0, width=1.5, height=2.6, water=0.4, lamp_every=3.0):
    for o in list(PCOL.objects):
        if o.name.startswith("PRC_"): bpy.data.objects.remove(o)
    o0 = Vector(origin); tile = mat_tile("PR_tile_warm", color=(0.95, 0.92, 0.80), dirty=0.3)
    bm = bmesh.new()    # a box tube (floor, walls, ceiling), inside faces, then rounded with bevel
    bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new("PRC_tube"); bm.to_mesh(me); bm.free()
    o = _pl(bpy.data.objects.new("PRC_tube", me)); o.location = o0 + Vector((0, length / 2, height / 2)); o.scale = (width, length, height)
    for p in me.polygons: p.flip()
    bpy.context.view_layer.update()
    bv = o.modifiers.new("round", "BEVEL"); bv.width = 0.35; bv.segments = 8; bv.limit_method = "ANGLE"
    o.data.materials.append(tile)
    for p in me.polygons: p.use_smooth = True
    _water_slab("PRC_water", (o0.x, o0.y + length / 2), (width - 0.02, length - 0.02), o0.z + water, depth=water + 0.05)
    lamp = mat_simple("PR_lamp", (1, 0.95, 0.8), 0.3, emit=(1.0, 0.93, 0.75), strength=25)
    rim = mat_chrome(); lights = []
    for k in range(int(length / lamp_every)):
        side = 1 if k % 2 else -1; y = o0.y + 1.5 + k * lamp_every
        p = Vector((o0.x + side * (width / 2 - 0.02), y, o0.z + 1.75))
        bpy.ops.mesh.primitive_cylinder_add(radius=0.16, depth=0.04, location=p, rotation=(0, math.pi / 2, 0), vertices=32)
        d = _pl(bpy.context.active_object); d.name = f"PRC_lamp{k}"; d.data.materials.append(lamp)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.17, minor_radius=0.018, location=p, rotation=(0, math.pi / 2, 0))
        t = _pl(bpy.context.active_object); t.name = f"PRC_rim{k}"; t.data.materials.append(rim)
        ld = bpy.data.lights.new(f"PRC_L{k}", "POINT"); ld.energy = 45; ld.color = (1.0, 0.9, 0.7); ld.shadow_soft_size = 0.15
        lo = _pl(bpy.data.objects.new(f"PRC_L{k}", ld)); lo.location = p - Vector((side * 0.15, 0, 0)); lights.append(lo)
    return {"origin": o0, "length": length, "width": width, "water_z": o0.z + water, "lights": lights,
            "start": o0 + Vector((0, 1.0, 0)), "end": o0 + Vector((0, length - 1.0, 0))}


# ------------------------------------------------------------------ wading: water pushed aside + splashes + ripples + sound
WADE_SFX = []          # (frame, wav path) — the final mix adds these water-step sounds


def _ripple_mat():
    m = bpy.data.materials.get("PR_ripple")
    if m: return m
    m, nt = _mat("PR_ripple")
    out = _n(nt, "ShaderNodeOutputMaterial", (700, 0)); g = _n(nt, "ShaderNodeBsdfPrincipled", (300, 100))
    g.inputs["Base Color"].default_value = (0.92, 0.98, 1.0, 1); g.inputs["Roughness"].default_value = 0.03
    g.inputs["Specular IOR Level"].default_value = 1.0
    tr = _n(nt, "ShaderNodeBsdfTransparent", (300, -150)); ob = _n(nt, "ShaderNodeObjectInfo", (0, -300))
    mx = _n(nt, "ShaderNodeMixShader", (500, 0))
    nt.links.new(ob.outputs["Alpha"], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(g.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    try: m.surface_render_method = "DITHERED"
    except Exception: pass
    return m


def _ring(name, loc, major=0.5, minor=0.03):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=40, minor_segments=6, location=loc)
    o = _pl(bpy.context.active_object); o.name = name; o.data.materials.append(_ripple_mat())
    o.visible_shadow = False
    try: o.visible_volume_scatter = False
    except Exception: pass
    return o


def ripple(name, loc, f0, dur=30, size=0.9):
    """An expanding, fading ring on the water surface."""
    o = _ring(name, loc)
    o.scale = (0.06, 0.06, 0.3); o.color = (1, 1, 1, 0); kf(o, "scale", f0 - 1); kf(o, "color", f0 - 1)
    o.color = (1, 1, 1, 0.85); kf(o, "color", f0, "LINEAR"); kf(o, "scale", f0, "LINEAR")
    o.scale = (size, size, 0.12); o.color = (1, 1, 1, 0); kf(o, "scale", f0 + dur, "LINEAR"); kf(o, "color", f0 + dur)
    return o


def water_splash(name, origin, f0, count=6, power=0.35, water_z=0.0, push=Vector((0, 0, 0))):
    r = random.Random(sum(map(ord, name)))
    m = mat_simple("PR_waterdrop", (0.85, 0.95, 1.0), 0.02)
    g = 9.8
    for i in range(count):
        ang = r.uniform(0, 6.283); up = r.uniform(0.5, 1.3) * power * 3; sp = r.uniform(0.2, 0.8) * power * 2
        v = Vector((math.cos(ang) * sp, math.sin(ang) * sp, up)) + push * 0.6
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=5, radius=r.uniform(0.008, 0.02), location=origin)
        d = _pl(bpy.context.active_object); d.name = f"{name}_{i}"; d.data.materials.append(m); d.visible_shadow = False
        t_land = (v.z + math.sqrt(v.z ** 2 + 2 * g * max(0.0, origin.z - water_z))) / g; frames = max(3, int(t_land * 24))
        d.hide_render = True; kf(d, "hide_render", f0 - 1); d.hide_render = False; kf(d, "hide_render", f0)
        for k in range(frames + 1):
            t = k / 24.0
            d.location = origin + Vector((v.x * t, v.y * t, v.z * t - 0.5 * g * t * t)); kf(d, "location", f0 + k, "LINEAR")
        d.hide_render = True; kf(d, "hide_render", f0 + frames + 1)


def _shin(arm, side):
    pb = arm.pose.bones.get(f"Lowerleg.{side}")
    return arm.matrix_world @ (pb.tail if pb else arm.pose.bones[f"IkFeet.{side}"].head)


def wade(n, f0, f1, water_z, sfx_dir=None, min_speed=0.35):
    """Avatar n walking/running through water (f0..f1): a bow-wave ring hugs each leg and grows with speed (water
    pushed aside), every step throws droplets + a ripple ring, and a splash sound goes into WADE_SFX.
    Reads the real leg motion every frame, so it follows any walk/run/stumble."""
    arm = O.get(f"IK_{n}")
    if not arm: return 0
    import glob as _g
    sfx_dir = sfx_dir or os.path.join(KITR, "assets", "sfx_backrooms", "water")
    snd = sorted(_g.glob(os.path.join(sfx_dir, "splash_*.wav"))) or sorted(_g.glob(os.path.join(sfx_dir, "*.wav")))
    wake = {s: _ring(f"PRK_{n}_{s}", (0, 0, water_z), major=0.12, minor=0.025) for s in ("R", "L")}
    prev_root = None; prev_sign = None; count = 0; last = -99
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        root = arm.matrix_world.translation.copy()
        vel = Vector((0, 0, 0)) if prev_root is None else (root - prev_root) * 24
        vel.z = 0; spd = vel.length
        fwd = vel.normalized() if spd > 1e-3 else (arm.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()
        legs = {s: _shin(arm, s) for s in ("R", "L")}
        for s, p in legs.items():           # bow wave around the leg, only when the leg is in the water
            o = wake[s]; inw = p.z < water_z + 0.25
            k = min(1.0, spd / 2.5) if inw else 0.0
            o.location = (p.x + fwd.x * 0.04, p.y + fwd.y * 0.04, water_z + 0.004)
            o.scale = (1.0 + 0.6 * k, 1.0 + 1.1 * k, 0.6 + 0.8 * k); o.color = (1, 1, 1, 0.25 + 0.55 * k if inw else 0.0)
            kf(o, "location", f, "LINEAR"); kf(o, "scale", f, "LINEAR"); kf(o, "color", f, "LINEAR")
            o.rotation_euler = (0, 0, math.atan2(fwd.y, fwd.x) - math.pi / 2); kf(o, "rotation_euler", f, "LINEAR")
        d = (legs["R"] - legs["L"]).dot(fwd); sign = d > 0
        if prev_sign is not None and sign != prev_sign and spd > min_speed and f - last > 5:
            s = "R" if sign else "L"; p = legs[s]
            if p.z < water_z + 0.3:
                pos = Vector((p.x, p.y, water_z + 0.005)); kk = min(2.0, spd)
                ripple(f"PRW_{n}_{s}_{f}", pos, f, size=0.55 + 0.35 * kk)
                water_splash(f"PRS_{n}_{s}_{f}", pos + Vector((0, 0, 0.04)), f, count=4 + int(3 * kk),
                             power=0.18 + 0.12 * kk, water_z=water_z, push=fwd * spd * 0.3)
                if snd: WADE_SFX.append((f, snd[(f * 7 + count) % len(snd)]))
                last = f; count += 1
        prev_sign = sign; prev_root = root
    for o in wake.values():
        o.color = (1, 1, 1, 0); kf(o, "color", f1 + 1)
    return count


print("poolrooms loaded")
