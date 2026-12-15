"""ROBOX IN THIS WORLD VFX — a personal rain cloud that follows a character (video07 "When You're LONELY, It RAINS On You").
exec after v04_realism + ikrig + anim_pro (uses root_at-style fcurve reads, no per-frame scene evaluation = fast).
    c = rain_cloud("leo", LEO, f0, f1, height=2.5, radius=0.5)      # cloud + rain + floor ripples following LEO
    rain_intensity(c, [(f, 1.0), (f2, 0.3), (f3, 0.0)])               # keyed rain amount 0..1 (0 = no drops, cloud thins)
    cloud_grow(c, [(f, 0.0), (f2, 1.0)])                              # cloud size 0..1 (a cloud forming above a head)
    puddle("p1", loc, f0, grow=60, radius=0.7)                         # glossy water puddle on the floor
    u = umbrella("umb", owner, side, f_open, color)                    # pink umbrella in an IK hand, opens with overshoot
All objects start with V7C_ so the anim script can delete and rebuild them."""
import math
import random

import bpy
import bmesh
from mathutils import Vector

if "mat_simple" not in globals():          # backrooms.py has it; normal videos don't load backrooms.py
    def mat_simple(name, col, rough=0.6, metal=0.0, emit=None, strength=0.0):
        m = bpy.data.materials.get(name)
        if m: return m
        m, nt = _mat(name)
        out = _n(nt, "ShaderNodeOutputMaterial", (500, 0)); b = _n(nt, "ShaderNodeBsdfPrincipled", (200, 0))
        b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
        if emit:
            b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = strength
        nt.links.new(b.outputs[0], out.inputs["Surface"]); return m
VCOL = bpy.data.collections.get("V7C") or bpy.data.collections.new("V7C")
if VCOL.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(VCOL)


def _vl(o):
    for c in list(o.users_collection): c.objects.unlink(o)
    VCOL.objects.link(o); return o


def _root_loc(n, f):
    r = bpy.data.objects[f"{n}_ROOT"]; loc = Vector(r.location)
    for fc in all_fcurves(r):
        if fc.data_path == "location": loc[fc.array_index] = fc.evaluate(f)
    return loc


def _cloud_mat():
    m = bpy.data.materials.get("V7C_cloud")
    if m: return m
    m, nt = _mat("V7C_cloud")
    out = _n(nt, "ShaderNodeOutputMaterial", (800, 0)); vol = _n(nt, "ShaderNodeVolumePrincipled", (500, 0))
    vol.inputs["Color"].default_value = (0.30, 0.32, 0.36, 1); vol.inputs["Density"].default_value = 0
    tc = _n(nt, "ShaderNodeTexCoord", (-600, 0)); nz = _n(nt, "ShaderNodeTexNoise", (-400, 0))
    nz.inputs["Scale"].default_value = 3.2; nz.inputs["Detail"].default_value = 6; nz.inputs["Roughness"].default_value = 0.6
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    # density = noise * spherical falloff (soft edges)
    ln = _n(nt, "ShaderNodeVectorMath", (-400, -250)); ln.operation = "LENGTH"; nt.links.new(tc.outputs["Object"], ln.inputs[0])
    fall = _n(nt, "ShaderNodeMapRange", (-200, -250)); fall.inputs[1].default_value = 0.55; fall.inputs[2].default_value = 1.0
    fall.inputs[3].default_value = 1.0; fall.inputs[4].default_value = 0.0; nt.links.new(ln.outputs["Value"], fall.inputs[0])
    nm = _n(nt, "ShaderNodeMapRange", (-200, 0)); nm.inputs[1].default_value = 0.42; nm.inputs[2].default_value = 0.7
    nt.links.new(nz.outputs["Fac"], nm.inputs[0])
    mul = _n(nt, "ShaderNodeMath", (50, -100)); mul.operation = "MULTIPLY"
    nt.links.new(nm.outputs[0], mul.inputs[0]); nt.links.new(fall.outputs[0], mul.inputs[1])
    amt = _n(nt, "ShaderNodeAttribute", (50, -300)); amt.attribute_type = "OBJECT"; amt.attribute_name = "color"
    sep = _n(nt, "ShaderNodeSeparateColor", (200, -300)); nt.links.new(amt.outputs["Color"], sep.inputs[0])
    m2 = _n(nt, "ShaderNodeMath", (300, -100)); m2.operation = "MULTIPLY"; m2.inputs[1].default_value = 9.0
    m3 = _n(nt, "ShaderNodeMath", (400, -100)); m3.operation = "MULTIPLY"
    nt.links.new(mul.outputs[0], m2.inputs[0]); nt.links.new(m2.outputs[0], m3.inputs[0]); nt.links.new(sep.outputs[0], m3.inputs[1])
    nt.links.new(m3.outputs[0], vol.inputs["Density"])
    nt.links.new(vol.outputs[0], out.inputs["Volume"])
    return m


def _drop_mesh():
    me = bpy.data.meshes.get("V7C_drop")
    if me: return me
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.004, radius2=0.004, depth=0.14)
    me = bpy.data.meshes.new("V7C_drop"); bm.to_mesh(me); bm.free()
    me.materials.append(mat_simple("V7C_water", (0.75, 0.85, 0.95), 0.03))
    return me


def _ring_mesh():
    me = bpy.data.meshes.get("V7C_ring")
    if me: return me
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=False, segments=24, radius=0.5)
    ret = bmesh.ops.extrude_edge_only(bm, edges=bm.edges[:]); verts = [v for v in ret["geom"] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.scale(bm, vec=(0.9, 0.9, 1), verts=verts)
    me = bpy.data.meshes.new("V7C_ring"); bm.to_mesh(me); bm.free()
    m, nt = _mat("V7C_ripple")
    out = _n(nt, "ShaderNodeOutputMaterial", (600, 0)); g = _n(nt, "ShaderNodeBsdfPrincipled", (300, 100))
    g.inputs["Base Color"].default_value = (0.9, 0.95, 1, 1); g.inputs["Roughness"].default_value = 0.02
    tr = _n(nt, "ShaderNodeBsdfTransparent", (300, -100)); ob = _n(nt, "ShaderNodeObjectInfo", (0, -250)); mx = _n(nt, "ShaderNodeMixShader", (450, 0))
    nt.links.new(ob.outputs["Alpha"], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(g.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    try: m.surface_render_method = "DITHERED"
    except Exception: pass
    me.materials.append(m)
    return me


def _cycle(obj, path):
    for fc in all_fcurves(obj):
        if fc.data_path == path and not any(md.type == "CYCLES" for md in fc.modifiers): fc.modifiers.new("CYCLES")


def rain_cloud(name, n, f0, f1, height=2.5, radius=0.5, drops=70, lag=4, seed=1, z_end=0.07, puffs_on=True, rings_on=True):
    """Cloud + rain + ripples that follow avatar n from f0 to f1 (keyed every 2 frames from n's root curve, `lag` frames
    behind so it trails softly when he walks). Returns a dict for rain_intensity / cloud_grow."""
    r = random.Random(seed)
    fol = _vl(bpy.data.objects.new(f"V7C_{name}_follow", None))
    for f in range(f0, f1 + 1, 2):
        p = _root_loc(n, max(f0, f - lag)); fol.location = p; kf(fol, "location", f, "BEZIER")
    cloud = _vl(bpy.data.objects.new(f"V7C_{name}_cloud", None)); cloud.parent = fol; cloud.location = (0, 0, height)
    puffs = []
    for i in range(7 if puffs_on else 0):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0)
        o = _vl(bpy.context.active_object); o.name = f"V7C_{name}_puff{i}"; o.parent = cloud
        a = 6.283 * i / 7; d = radius * (0.0 if i == 0 else 0.55)
        o.location = (math.cos(a) * d, math.sin(a) * d, r.uniform(-0.05, 0.12)); s = radius * r.uniform(0.62, 0.85) * (1.25 if i == 0 else 1.0)
        o.scale = (s, s, s * 0.7); o.data.materials.append(_cloud_mat()); o.color = (1, 1, 1, 1)
        o.visible_shadow = False; puffs.append(o)
    me = _drop_mesh(); dlist = []
    for i in range(drops):
        d = _vl(bpy.data.objects.new(f"V7C_{name}_drop{i}", me)); d.parent = fol; d.visible_shadow = False
        ang = r.uniform(0, 6.283); rr = radius * 0.85 * math.sqrt(r.random())
        x, y = math.cos(ang) * rr, math.sin(ang) * rr; per = r.randint(7, 9); ph = r.randint(0, per - 1)
        d.location = (x, y, height - 0.15); kf(d, "location", f0 + ph, "LINEAR")
        d.location = (x, y, z_end); kf(d, "location", f0 + ph + per, "LINEAR"); _cycle(d, "location")
        dlist.append(d)
    rings = []; rme = _ring_mesh()
    for i in range(10 if rings_on else 0):
        g = _vl(bpy.data.objects.new(f"V7C_{name}_ring{i}", rme)); g.parent = fol; g.visible_shadow = False
        ang = r.uniform(0, 6.283); rr = radius * 0.9 * math.sqrt(r.random()); g.location = (math.cos(ang) * rr, math.sin(ang) * rr, 0.006)
        per = r.randint(14, 22); ph = r.randint(0, per)
        g.scale = (0.02, 0.02, 1); g.color = (1, 1, 1, 0.8); kf(g, "scale", f0 + ph, "LINEAR"); kf(g, "color", f0 + ph, "LINEAR")
        g.scale = (0.35, 0.35, 1); g.color = (1, 1, 1, 0.0); kf(g, "scale", f0 + ph + per, "LINEAR"); kf(g, "color", f0 + ph + per, "LINEAR")
        _cycle(g, "scale"); _cycle(g, "color"); rings.append(g)
    c = {"follow": fol, "cloud": cloud, "puffs": puffs, "drops": dlist, "rings": rings, "f0": f0, "f1": f1}
    rain_intensity(c, [(f0, 1.0)]); cloud_grow(c, [(f0, 1.0)])
    for o in [*puffs, *dlist, *rings]:
        o.hide_render = True; kf(o, "hide_render", f0 - 1); o.hide_render = False; kf(o, "hide_render", f0)
        o.hide_render = True; kf(o, "hide_render", f1 + 1)
    return c


def rain_intensity(c, pairs):
    """pairs = [(frame, 0..1)]: share of drops/ripples that fall (drops switch on/off = rain gets softer / stops)."""
    dl, rl = c["drops"], c["rings"]
    for f, amt in pairs:
        for i, d in enumerate(dl):
            d.hide_render = not (i < round(len(dl) * amt)); kf(d, "hide_render", f)
        for i, g in enumerate(rl):
            g.hide_render = not (i < round(len(rl) * amt)); kf(g, "hide_render", f)


def cloud_grow(c, pairs, interp="BEZIER"):
    """pairs = [(frame, 0..1)] cloud size + density (0 = gone, 1 = full)."""
    for f, s in pairs:
        cl = c["cloud"]; cl.scale = (max(0.001, s),) * 3; kf(cl, "scale", f, interp)
        for o in c["puffs"]:
            o.color = (max(0.0, s), 1, 1, 1); kf(o, "color", f, interp)


def puddle(name, loc, f0, grow=60, radius=0.7):
    bpy.ops.mesh.primitive_circle_add(vertices=40, radius=1.0, fill_type="NGON", location=(loc[0], loc[1], loc[2] + 0.004))
    o = _vl(bpy.context.active_object); o.name = f"V7C_{name}_puddle"
    bm = bmesh.new(); bm.from_mesh(o.data); r = random.Random(len(name))
    for v in bm.verts:
        if v.co.length > 0.5: v.co *= 1.0 + r.uniform(-0.18, 0.12)
    bm.to_mesh(o.data); bm.free()
    m, nt = _mat("V7C_puddle")
    out = _n(nt, "ShaderNodeOutputMaterial", (400, 0)); b = _n(nt, "ShaderNodeBsdfPrincipled", (100, 0))
    b.inputs["Base Color"].default_value = (0.05, 0.05, 0.055, 1); b.inputs["Roughness"].default_value = 0.02
    b.inputs["Alpha"].default_value = 0.75; nt.links.new(b.outputs[0], out.inputs["Surface"])
    try: m.surface_render_method = "DITHERED"
    except Exception: pass
    o.data.materials.append(m); o.visible_shadow = False
    o.scale = (0.001, 0.001, 1); kf(o, "scale", f0, "BEZIER"); o.scale = (radius, radius * 0.8, 1); kf(o, "scale", f0 + grow, "BEZIER")
    return o


def umbrella(name, owner, side, f_show, f_open, color=(0.95, 0.42, 0.62), f_hide=None, radius=0.58):
    """A real-proportion umbrella (8 ribs, canopy 0.55 m) in owner's IK hand (side). Closed at f_show, opens with a little
    overshoot at f_open (BACK easing)."""
    arm = bpy.data.objects[f"IK_{owner}"]
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=radius, radius2=0.02, depth=0.28 * radius / 0.58, end_fill_type="NOTHING")
    can = _vl(bpy.context.active_object); can.name = f"V7C_{name}_canopy"
    can.data.materials.append(mat_simple("V7C_umb", color, 0.45))
    sol = can.modifiers.new("solid", "SOLIDIFY"); sol.thickness = 0.008
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.008, depth=0.95)
    rod = _vl(bpy.context.active_object); rod.name = f"V7C_{name}_rod"; rod.data.materials.append(mat_simple("V7C_rod", (0.1, 0.1, 0.1), 0.3, metal=0.6))
    root = _vl(bpy.data.objects.new(f"V7C_{name}", None))
    can.parent = root; can.location = (0, 0, 0.82); rod.parent = root; rod.location = (0, 0, 0.42)
    hb = f"Hand.{side}"
    sc_ = bpy.context.scene; sc_.frame_set(f_show); bpy.context.view_layer.update()
    hand = arm.matrix_world @ arm.pose.bones[hb].tail
    root.location = hand; bpy.context.view_layer.update()
    mw = root.matrix_world.copy(); root.parent = arm; root.parent_type = "BONE"; root.parent_bone = hb
    bpy.context.view_layer.update(); root.matrix_world = mw
    can.scale = (0.12, 0.12, 1.6); kf(can, "scale", f_open - 1, "CONSTANT")
    can.scale = (1, 1, 1); ease_key(can, "scale", f_open + 7, None, kind="BACK", ease="EASE_OUT")
    for o in (root, can, rod):
        o.hide_render = True; kf(o, "hide_render", 0); o.hide_render = False; kf(o, "hide_render", f_show)
        if f_hide: o.hide_render = True; kf(o, "hide_render", f_hide)
    return root


print("rain_cloud loaded")
