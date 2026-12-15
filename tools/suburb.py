"""Last level: the liminal pastel suburb — an empty curved street, identical pastel houses with gray gable roofs,
white garage doors, green lawns, concrete curb + sidewalk, a clear blue sky and long low-sun shadows. Everything is
modeled procedurally here (no downloads). exec after v03_base + v04_realism (+ backrooms for mat_simple).
    S = suburb((0, 700, 0)); suburb_world()
S["road"](t) -> point on the road centre (t 0..1), S["houses"] = [{"door": Vector, "front": Vector, "yaw": .., "color": ..}]"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

SCOL = bpy.data.collections.get("SUBURB") or bpy.data.collections.new("SUBURB")
if SCOL.name not in sc.collection.children:
    sc.collection.children.link(SCOL)

PASTELS = [(0.90, 0.42, 0.55), (0.92, 0.72, 0.22), (0.52, 0.72, 0.34), (0.42, 0.60, 0.82), (0.94, 0.55, 0.36),
           (0.44, 0.78, 0.66), (0.80, 0.46, 0.72), (0.94, 0.84, 0.40)]


def _sl(o):
    for c in list(o.users_collection): c.objects.unlink(o)
    SCOL.objects.link(o); return o


def _sbox(name, loc, size, mat, rot_z=0.0, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = _sl(bpy.context.active_object); o.name = name; o.scale = size; o.rotation_euler = (0, 0, rot_z)
    o.data.materials.append(mat)
    if bevel:
        m = o.modifiers.new("bev", "BEVEL"); m.width = bevel; m.segments = 2; m.limit_method = "ANGLE"
    return o


# ------------------------------------------------------------------ materials
def _pbr(name, col, rough, noise=0.08, scale=6.0, bump=0.15):
    m = bpy.data.materials.get(name)
    if m: return m
    m, nt = _mat(name)
    out = _n(nt, "ShaderNodeOutputMaterial", (900, 0)); b = _n(nt, "ShaderNodeBsdfPrincipled", (600, 0))
    tc = _n(nt, "ShaderNodeTexCoord", (-600, 0)); nz = _n(nt, "ShaderNodeTexNoise", (-350, 0)); nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 8
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = _n(nt, "ShaderNodeValToRGB", (-100, 100)); e = ramp.color_ramp.elements
    e[0].color = (col[0] * (1 - noise), col[1] * (1 - noise), col[2] * (1 - noise), 1); e[1].color = (*col, 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    bm = _n(nt, "ShaderNodeBump", (300, -200)); bm.inputs["Strength"].default_value = bump
    nt.links.new(nz.outputs["Fac"], bm.inputs["Height"]); nt.links.new(bm.outputs[0], b.inputs["Normal"])
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return m


def mat_siding(col):
    """Horizontal lap siding: stripes in object Z + slight noise."""
    name = "SB_siding_%02d%02d%02d" % tuple(int(c * 99) for c in col)
    m = bpy.data.materials.get(name)
    if m: return m
    m, nt = _mat(name)
    out = _n(nt, "ShaderNodeOutputMaterial", (900, 0)); b = _n(nt, "ShaderNodeBsdfPrincipled", (600, 0))
    tc = _n(nt, "ShaderNodeTexCoord", (-700, 0)); sp = _n(nt, "ShaderNodeSeparateXYZ", (-500, 0))
    nt.links.new(tc.outputs["Object"], sp.inputs[0])
    mul = _n(nt, "ShaderNodeMath", (-300, 0)); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 5.5   # boards ~18 cm (object is unit cube scaled)
    nt.links.new(sp.outputs["Z"], mul.inputs[0])
    fr = _n(nt, "ShaderNodeMath", (-120, 0)); fr.operation = "FRACT"; nt.links.new(mul.outputs[0], fr.inputs[0])
    bm = _n(nt, "ShaderNodeBump", (300, -200)); bm.inputs["Strength"].default_value = 0.35
    nt.links.new(fr.outputs[0], bm.inputs["Height"]); nt.links.new(bm.outputs[0], b.inputs["Normal"])
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = 0.7
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return m


def mat_roof():
    return _pbr("SB_roof", (0.20, 0.20, 0.22), 0.85, noise=0.35, scale=60, bump=0.4)


def mat_grass(tile=1.3):
    """Bright manicured lawn: the generated blade texture (assets/maps/tex/lawn) in world XY, large soft colour patches."""
    m = bpy.data.materials.get("SB_grass")
    if m: return m
    d = os.path.join(KITR, "assets", "maps", "tex", "lawn")
    m, nt = _mat("SB_grass")
    out = _n(nt, "ShaderNodeOutputMaterial", (1000, 0)); b = _n(nt, "ShaderNodeBsdfPrincipled", (700, 0))
    tc = _n(nt, "ShaderNodeTexCoord", (-900, 0)); mp = _n(nt, "ShaderNodeMapping", (-700, 0))
    mp.inputs["Scale"].default_value = (1 / tile, 1 / tile, 1 / tile); nt.links.new(tc.outputs["Object"], mp.inputs[0])
    td = _n(nt, "ShaderNodeTexImage", (-450, 150)); td.image = bpy.data.images.load(os.path.join(d, "lawn_diff.png"), check_existing=True)
    th = _n(nt, "ShaderNodeTexImage", (-450, -200)); th.image = bpy.data.images.load(os.path.join(d, "lawn_height.png"), check_existing=True)
    th.image.colorspace_settings.name = "Non-Color"
    nt.links.new(mp.outputs[0], td.inputs[0]); nt.links.new(mp.outputs[0], th.inputs[0])
    nz = _n(nt, "ShaderNodeTexNoise", (-450, 400)); nz.inputs["Scale"].default_value = 0.08; nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    hs = _n(nt, "ShaderNodeHueSaturation", (200, 150)); nt.links.new(td.outputs[0], hs.inputs["Color"])
    mr = _n(nt, "ShaderNodeMapRange", (0, 400)); mr.inputs[3].default_value = 0.78; mr.inputs[4].default_value = 1.05
    nt.links.new(nz.outputs["Fac"], mr.inputs[0]); nt.links.new(mr.outputs[0], hs.inputs["Value"])
    nt.links.new(hs.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.92
    bm = _n(nt, "ShaderNodeBump", (400, -200)); bm.inputs["Strength"].default_value = 0.6; bm.inputs["Distance"].default_value = 0.02
    nt.links.new(th.outputs[0], bm.inputs["Height"]); nt.links.new(bm.outputs[0], b.inputs["Normal"])
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return m


def _blade_clump():
    """A small clump of 7 curved tapered blades (8-14 cm) used as the 3D grass instance."""
    o = bpy.data.objects.get("SB_blades")
    if o: return o
    r = random.Random(3); bm_ = bmesh.new()
    for k in range(7):
        a = r.uniform(0, 6.283); off = Vector((math.cos(a), math.sin(a), 0)) * r.uniform(0, 0.025)
        h = r.uniform(0.08, 0.14); w = r.uniform(0.006, 0.01); lean = r.uniform(0.02, 0.05); ya = r.uniform(0, 6.283)
        side = Vector((math.cos(ya), math.sin(ya), 0)); fwd = Vector((-side.y, side.x, 0)); prev = None
        for i in range(4):
            t = i / 3; c = off + fwd * lean * t * t + Vector((0, 0, h * t)); ww = w * (1 - t) + 0.0005
            v = (bm_.verts.new(c - side * ww), bm_.verts.new(c + side * ww))
            if prev: bm_.faces.new((prev[0], prev[1], v[1], v[0]))
            prev = v
    me = bpy.data.meshes.new("SB_blades"); bm_.to_mesh(me); bm_.free()
    o = bpy.data.objects.new("SB_blades", me); SCOL.objects.link(o); o.hide_render = True; o.hide_viewport = True
    m, nt = _mat("SB_blade")
    out = _n(nt, "ShaderNodeOutputMaterial", (700, 0)); b = _n(nt, "ShaderNodeBsdfPrincipled", (400, 0))
    tc = _n(nt, "ShaderNodeTexCoord", (-400, 0)); sp = _n(nt, "ShaderNodeSeparateXYZ", (-200, 0)); nt.links.new(tc.outputs["Object"], sp.inputs[0])
    ramp = _n(nt, "ShaderNodeValToRGB", (100, 0)); e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.05, 0.16, 0.02, 1); e[1].position = 0.9; e[1].color = (0.22, 0.58, 0.08, 1)
    mr = _n(nt, "ShaderNodeMapRange", (-50, 0)); mr.inputs[2].default_value = 0.14
    nt.links.new(sp.outputs["Z"], mr.inputs[0]); nt.links.new(mr.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.6
    nt.links.new(b.outputs[0], out.inputs["Surface"]); me.materials.append(m)
    return o


def grass_3d(objs, focus, radius=16.0, density=520.0):
    """Real 3D grass blades on the lawns, only within `radius` of the focus empty (move it with the action/camera),
    fading out with distance; the texture carries the far lawn. Geometry Nodes instancing (cheap in EEVEE)."""
    blades = _blade_clump()
    ng = bpy.data.node_groups.get("SB_grass3d")
    if not ng:
        ng = bpy.data.node_groups.new("SB_grass3d", "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        N = ng.nodes; L = ng.links
        gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
        dist = N.new("GeometryNodeDistributePointsOnFaces"); dist.inputs["Density"].default_value = density
        foc = N.new("GeometryNodeObjectInfo"); foc.name = "focus"; foc.transform_space = "RELATIVE"
        pos = N.new("GeometryNodeInputPosition")
        dd = N.new("ShaderNodeVectorMath"); dd.operation = "DISTANCE"
        L.new(pos.outputs[0], dd.inputs[0]); L.new(foc.outputs["Location"], dd.inputs[1])
        mr = N.new("ShaderNodeMapRange"); mr.name = "fade"; mr.inputs[1].default_value = radius * 0.6; mr.inputs[2].default_value = radius
        mr.inputs[3].default_value = 1.0; mr.inputs[4].default_value = 0.0
        L.new(dd.outputs["Value"], mr.inputs[0])
        cmp = N.new("FunctionNodeCompare"); cmp.data_type = "FLOAT"; cmp.operation = "LESS_THAN"
        L.new(dd.outputs["Value"], cmp.inputs[0]); cmp.inputs[1].default_value = radius
        L.new(gi.outputs[0], dist.inputs["Mesh"]); L.new(cmp.outputs[0], dist.inputs["Selection"])
        inst = N.new("GeometryNodeInstanceOnPoints"); bo = N.new("GeometryNodeObjectInfo"); bo.name = "blades"
        L.new(dist.outputs["Points"], inst.inputs["Points"]); L.new(bo.outputs["Geometry"], inst.inputs["Instance"])
        rv = N.new("FunctionNodeRandomValue"); rv.data_type = "FLOAT_VECTOR"; rv.inputs["Max"].default_value = (0.15, 0.15, 6.283)
        L.new(rv.outputs["Value"], inst.inputs["Rotation"])
        rs = N.new("FunctionNodeRandomValue"); rs.data_type = "FLOAT"
        fin = [i for i in rs.inputs if i.type == "VALUE" and i.name in ("Min", "Max")]; fin[0].default_value = 0.6; fin[1].default_value = 1.3
        mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
        L.new(next(o for o in rs.outputs if o.type == "VALUE"), mul.inputs[0]); L.new(mr.outputs[0], mul.inputs[1]); L.new(mul.outputs[0], inst.inputs["Scale"])
        join = N.new("GeometryNodeJoinGeometry")
        L.new(gi.outputs[0], join.inputs[0]); L.new(inst.outputs[0], join.inputs[0]); L.new(join.outputs[0], go.inputs[0])
    ng.nodes["focus"].inputs[0].default_value = focus
    ng.nodes["blades"].inputs[0].default_value = blades
    for o in objs:
        md = o.modifiers.get("grass3d") or o.modifiers.new("grass3d", "NODES"); md.node_group = ng
    return ng


def mat_concrete_sb():
    return _pbr("SB_concrete", (0.66, 0.64, 0.60), 0.75, noise=0.15, scale=14, bump=0.12)


def mat_asphalt():
    m = bpy.data.materials.get("SB_asphalt")
    if m: return m
    d = os.path.join(KITR, "assets", "maps", "tex", "asphalt_02")
    diff = os.path.join(d, "asphalt_02_diff_2k.jpg")
    if not os.path.exists(diff):
        return _pbr("SB_asphalt", (0.12, 0.12, 0.13), 0.8, noise=0.3, scale=30, bump=0.2)
    m, nt = _mat("SB_asphalt")
    out = _n(nt, "ShaderNodeOutputMaterial", (900, 0)); b = _n(nt, "ShaderNodeBsdfPrincipled", (600, 0))
    tc = _n(nt, "ShaderNodeTexCoord", (-700, 0)); mp = _n(nt, "ShaderNodeMapping", (-500, 0)); mp.inputs["Scale"].default_value = (0.4, 0.4, 0.4)
    nt.links.new(tc.outputs["Generated" if False else "Object"], mp.inputs[0])
    def tex(fn, nonc, y):
        t = _n(nt, "ShaderNodeTexImage", (-250, y)); t.image = bpy.data.images.load(fn, check_existing=True); t.projection = "BOX"
        if nonc: t.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs[0], t.inputs[0]); return t
    td = tex(diff, False, 200)
    gam = _n(nt, "ShaderNodeHueSaturation", (150, 200)); gam.inputs["Value"].default_value = 0.55
    nt.links.new(td.outputs[0], gam.inputs["Color"]); nt.links.new(gam.outputs[0], b.inputs["Base Color"])
    rf = os.path.join(d, "asphalt_02_rough_2k.jpg"); nf = os.path.join(d, "asphalt_02_nor_2k.jpg")
    if os.path.exists(rf): nt.links.new(tex(rf, True, -50).outputs[0], b.inputs["Roughness"])
    if os.path.exists(nf):
        nm = _n(nt, "ShaderNodeNormalMap", (300, -250)); nt.links.new(tex(nf, True, -300).outputs[0], nm.inputs["Color"])
        nt.links.new(nm.outputs[0], b.inputs["Normal"])
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return m


def mat_glass():
    m = bpy.data.materials.get("SB_window")
    if m: return m
    m, nt = _mat("SB_window")
    out = _n(nt, "ShaderNodeOutputMaterial", (600, 0)); b = _n(nt, "ShaderNodeBsdfPrincipled", (300, 0))
    b.inputs["Base Color"].default_value = (0.08, 0.10, 0.12, 1); b.inputs["Roughness"].default_value = 0.04
    b.inputs["Metallic"].default_value = 0.0; b.inputs["Specular IOR Level"].default_value = 1.0
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return m


# ------------------------------------------------------------------ geometry
def _strip(name, pts, w_in, w_out, z_in, z_out, mat, side_z=None):
    """A strip along a polyline: from offset w_in to w_out (left of the travel direction), heights z_in / z_out."""
    me = bpy.data.meshes.new(name); bm_ = bmesh.new(); prev = None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]); d.z = 0; d.normalize()
        left = Vector((-d.y, d.x, 0))
        a = bm_.verts.new(p + left * w_in + Vector((0, 0, z_in))); b = bm_.verts.new(p + left * w_out + Vector((0, 0, z_out)))
        if prev: bm_.faces.new((prev[0], prev[1], b, a))
        prev = (a, b)
    bm_.to_mesh(me); bm_.free()
    o = _sl(bpy.data.objects.new(name, me)); o.data.materials.append(mat)
    for poly in o.data.polygons: poly.use_smooth = True
    return o


def _curb(name, pts, w, mat, height=0.15):
    """Curb = top + face (rounded via bevel-like 3 bands)."""
    _strip(name + "_face", pts, w, w, 0.0, height, mat)
    _strip(name + "_top", pts, w, w + 0.18, height, height, mat)


def house(name, front, yaw, color, garage_left=True, seed=0):
    """A single-storey suburban house: pastel siding box, gray gable roof with overhang, white garage door,
    front door, windows, white trim + a short driveway. front = middle of the façade on the ground; the house
    looks along -Y rotated by yaw (towards the street)."""
    r = random.Random(seed)
    root = _sl(bpy.data.objects.new(f"SBH_{name}", None)); root.location = front; root.rotation_euler = (0, 0, yaw)
    W, Dp, Hh = 7.2, 8.0, 2.9
    wall = mat_siding(color); trim = mat_simple("SB_trim", (0.93, 0.93, 0.90), 0.5)
    def child(o): o.parent = root; return o
    child(_sbox(f"SBH_{name}_body", (0, Dp / 2, Hh / 2 + 0.15), (W, Dp, Hh), wall))
    child(_sbox(f"SBH_{name}_base", (0, Dp / 2, 0.08), (W + 0.06, Dp + 0.06, 0.16), mat_concrete_sb()))
    # front-gable roof like the reference: ridge runs front-to-back (Y), the triangular gable faces the street
    rise = 1.7; ov = 0.45; zb = Hh + 0.15 - 0.06; half = W / 2 + ov
    ang = math.atan2(rise, half); Ls = math.hypot(half, rise) + 0.06
    for sx in (-1, 1):
        sl = child(_sbox(f"SBH_{name}_roof{sx}", (sx * half / 2, Dp / 2, zb + rise / 2 + 0.06), (Ls, Dp + 2 * ov, 0.12), mat_roof()))
        sl.rotation_euler = (0, sx * ang, 0)
        for y, tag in ((-ov - 0.01, "f"), (Dp + ov + 0.01, "b")):          # white fascia boards on the gable edges
            fb = child(_sbox(f"SBH_{name}_fascia{sx}{tag}", (sx * half / 2, y, zb + rise / 2 - 0.02), (Ls, 0.05, 0.2), trim))
            fb.rotation_euler = (0, sx * ang, 0)
        gt = child(_sbox(f"SBH_{name}_gutter{sx}", (sx * (half - 0.03), Dp / 2, zb - 0.02), (0.1, Dp + 2 * ov, 0.12), trim))
    # gable triangles (front + back) in wall colour, a small attic vent in the front one
    me = bpy.data.meshes.new(f"SBH_{name}_gable"); bm_ = bmesh.new()
    zw = Hh + 0.15; ztop = zb + rise - (ov * math.tan(ang)) * 0 + 0.0
    for y in (-0.001, Dp + 0.001):
        a = bm_.verts.new((-W / 2, y, zw)); b = bm_.verts.new((W / 2, y, zw)); c = bm_.verts.new((0, y, zb + rise * (W / 2) / half + (rise - rise * (W / 2) / half) * 0 + ov * math.tan(ang)))
        bm_.faces.new((a, b, c))
    bm_.to_mesh(me); bm_.free()
    g = child(_sl(bpy.data.objects.new(f"SBH_{name}_gable", me))); g.data.materials.append(wall)
    child(_sbox(f"SBH_{name}_vent", (0, -0.03, zw + rise * 0.45), (0.55, 0.05, 0.4), trim))
    for sx in (-1, 1):                                                       # white corner boards
        child(_sbox(f"SBH_{name}_corner{sx}", (sx * (W / 2 - 0.04), -0.03, Hh / 2 + 0.15), (0.12, 0.08, Hh), trim))
    # garage door + driveway
    gx = -1.6 if garage_left else 1.6
    child(_sbox(f"SBH_{name}_garage", (gx, -0.02, 1.2), (2.9, 0.06, 2.1), mat_simple("SB_garage", (0.94, 0.94, 0.92), 0.4), bevel=0.01))
    for k in range(4):
        child(_sbox(f"SBH_{name}_gl{k}", (gx, -0.055, 0.35 + k * 0.52), (2.8, 0.02, 0.02), mat_simple("SB_gline", (0.78, 0.78, 0.76), 0.5)))
    child(_sbox(f"SBH_{name}_gtrim", (gx, -0.03, 2.3), (3.1, 0.07, 0.12), trim))
    dx = 1.9 if garage_left else -1.9
    # front door (key prop: S["houses"][i]["door"]) and windows
    door = child(_sbox(f"SBH_{name}_door", (dx, -0.03, 1.2), (0.95, 0.06, 2.05), mat_simple("SB_door", (0.95, 0.95, 0.93), 0.35), bevel=0.01))
    child(_sbox(f"SBH_{name}_dtrim", (dx, -0.035, 2.28), (1.15, 0.07, 0.1), trim))
    wx = dx + (1.45 if garage_left else -1.45)
    if abs(wx) < W / 2 - 0.6:
        child(_sbox(f"SBH_{name}_win", (wx, -0.02, 1.55), (1.1, 0.05, 1.15), mat_glass()))
        child(_sbox(f"SBH_{name}_wtrim", (wx, -0.035, 1.55), (1.25, 0.04, 1.3), trim))
    child(_sbox(f"SBH_{name}_step", (dx, -0.45, 0.08), (1.3, 0.8, 0.16), mat_concrete_sb()))
    child(_sbox(f"SBH_{name}_drive", (gx, -3.2, 0.02), (3.0, 6.3, 0.04), mat_concrete_sb()))
    child(_sbox(f"SBH_{name}_walk", (dx, -3.2, 0.025), (1.0, 6.0, 0.05), mat_concrete_sb()))
    # side windows
    for sx in (-1, 1):
        child(_sbox(f"SBH_{name}_sw{sx}", (sx * (W / 2 + 0.01), Dp * 0.55, 1.6), (0.05, 1.0, 1.0), mat_glass()))
    bpy.context.view_layer.update()
    return {"root": root, "door": root.matrix_world @ Vector((dx, -0.6, 0)), "door_obj": door,
            "front": front.copy(), "yaw": yaw, "color": color}


# ------------------------------------------------------------------ the owner's Sketchfab house, recoloured pastel
USH_FILE = os.path.join(KITR, "assets", "maps", "sketchfab", "american_house", "us_house_ext.blend")
USH_CREDIT = '"American House" by AleixoAlonso (Sketchfab), CC-BY 4.0'
SIDING = ("PaintedPlaster017_2K_Walls",)


def _ush_src():
    col = bpy.data.collections.get("USH")
    if col: return col
    with bpy.data.libraries.load(USH_FILE, link=False) as (src, dst):
        dst.collections = ["USH"]
    col = bpy.data.collections["USH"]
    return col


def _tinted(m, color):
    key = f"{m.name}_tint_%02d%02d%02d" % tuple(int(c * 99) for c in color)
    if key in bpy.data.materials: return bpy.data.materials[key]
    m2 = m.copy(); m2.name = key; nt = m2.node_tree
    b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not b: return m2
    inp = b.inputs["Base Color"]
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 1.0
    mix.inputs[7].default_value = (*[min(1.0, c * 1.08) for c in color], 1)
    if inp.links:
        nt.links.new(inp.links[0].from_socket, mix.inputs[6])
    else:
        mix.inputs[6].default_value = inp.default_value
    nt.links.new(mix.outputs[2], inp)
    return m2


def house_real(name, front, yaw, color, mirror=False, scale=0.8):
    """One copy of the Sketchfab house (meshes shared, only the siding material is a per-colour copy)."""
    src = _ush_src()
    root = _sl(bpy.data.objects.new(f"SBH_{name}", None)); root.location = front; root.rotation_euler = (0, 0, yaw)
    root.scale = (-scale if mirror else scale, scale, scale)
    door = None; copies = {}
    for o in src.objects:
        c = o.copy(); SCOL.objects.link(c); copies[o.name] = c
        for i, sl in enumerate(c.material_slots):
            orig = sl.material
            if orig and (orig.name in SIDING or (o.name == "US-Home-Main_Walls" and orig.name == "Wood058_2K")):
                tm = _tinted(orig, color); c.material_slots[i].link = "OBJECT"; c.material_slots[i].material = tm
        if o.name == "US-Home-Door_Front": door = c
    for o in src.objects:
        c = copies[o.name]
        if o.parent is not None and o.parent.name in copies:
            c.parent = copies[o.parent.name]; c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        else:
            c.parent = root
    bpy.context.view_layer.update()
    dw = door.matrix_world.translation.copy() if door else root.matrix_world @ Vector((0, 4, 0))
    out = (root.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized(); out.z = 0; out.normalize()
    ground_pt = Vector((dw.x, dw.y, front.z)) + out * 0.55
    return {"root": root, "door": ground_pt, "door_obj": door, "front": front.copy(), "yaw": yaw, "color": color, "real": True}


def suburb(origin=(0, 700, 0), houses=6, radius=70.0, arc_deg=55.0, seed=4):
    """Curved empty street (houses on the outer side of the bend), curb + sidewalk, lawns, a far row of roofs on the
    inner side, a big lawn ground. Returns road(t) etc."""
    o0 = Vector(origin); r = random.Random(seed)
    ctr = o0 + Vector((0, radius, 0))         # bend centre; road runs along the arc, houses OUTSIDE (towards -y)
    a0, a1 = math.radians(-90 - arc_deg / 2 - 25), math.radians(-90 + arc_deg / 2 + 25)
    def road(t):
        a = a0 + (a1 - a0) * t; return ctr + Vector((math.cos(a), math.sin(a), 0)) * radius
    pts = [road(i / 120) for i in range(121)]
    asp = mat_asphalt(); con = mat_concrete_sb(); grass = mat_grass()
    # pts run counter-clockwise -> "left" points to the centre; negative offsets are the outer (house) side
    _strip("SB_road", pts, -4.2, 4.2, 0.0, 0.0, asp)
    _curb("SB_curb_out", list(reversed(pts)), 4.2, con)          # reversed: left = outer side
    _curb("SB_curb_in", pts, 4.2, con)
    _strip("SB_lawn_strip_out", list(reversed(pts)), 4.38, 5.6, 0.15, 0.15, grass)
    _strip("SB_walk_out", list(reversed(pts)), 5.6, 7.0, 0.15, 0.15, con)
    _strip("SB_lawn_out", list(reversed(pts)), 7.0, 26.0, 0.15, 0.15, grass)
    _strip("SB_lawn_in", pts, 4.38, 30.0, 0.15, 0.15, grass)
    # base ground far below everything, so the horizon is lawn not void
    bpy.ops.mesh.primitive_plane_add(size=600, location=o0 + Vector((0, 0, -0.06)))
    gp = _sl(bpy.context.active_object); gp.name = "SB_ground"; gp.data.materials.append(grass)
    hs = []
    for i in range(houses):
        t = 0.12 + 0.76 * i / max(1, houses - 1)
        p = road(t); d = (road(min(1, t + 0.01)) - road(max(0, t - 0.01))).normalized()
        outward = (p - ctr).normalized(); front = p + outward * 12.5; front.z = 0.15
        yaw = math.atan2(-outward.x, outward.y)       # façade (-Y local) faces the street
        if os.path.exists(USH_FILE):
            hs.append(house_real(f"h{i}", front, yaw, PASTELS[i % len(PASTELS)], mirror=bool(i % 2)))
        else:
            hs.append(house(f"h{i}", front, yaw, PASTELS[i % len(PASTELS)], garage_left=(i % 2 == 0), seed=i))
    # far roofs on the inner side (seen across the street)
    for i in range(5):
        t = 0.08 + 0.84 * i / 4; p = road(t); inward = (ctr - p).normalized(); front = p + inward * 34.0; front.z = 0.15
        yaw = math.atan2(-(-inward).x, (-inward).y) + math.pi
        if os.path.exists(USH_FILE):
            house_real(f"far{i}", front, yaw, PASTELS[(i + 3) % len(PASTELS)], mirror=bool(i % 2))
        else:
            house(f"far{i}", front, yaw, PASTELS[(i + 3) % len(PASTELS)], garage_left=bool(i % 2), seed=20 + i)
    focus = bpy.data.objects.get("SB_grass_focus") or bpy.data.objects.new("SB_grass_focus", None)
    if focus.name not in SCOL.objects: SCOL.objects.link(focus)
    focus.location = road(0.4)
    grass_3d([o for o in SCOL.objects if o.name.startswith("SB_lawn")], focus)
    return {"road": road, "houses": hs, "center": ctr, "radius": radius, "pts": pts, "grass_focus": focus}


def suburb_world(sun_elev=16.0, sun_az=200.0, strength=0.9):
    """Clear liminal sky: deep blue at the top fading to a pale haze at the horizon, a warm low sun with long sharp shadows."""
    w = bpy.data.worlds.get("SB_world") or bpy.data.worlds.new("SB_world"); w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sp.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.50, 0.68, 0.92, 1)        # horizon haze
    e[1].position = 0.45; e[1].color = (0.03, 0.17, 0.72, 1)       # deep blue zenith
    nt.links.new(sp.outputs["Z"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength; nt.links.new(bg.outputs[0], out.inputs["Surface"])
    sc.world = w
    sun = bpy.data.objects.get("SB_sun")
    if not sun:
        ld = bpy.data.lights.new("SB_sun", "SUN"); sun = bpy.data.objects.new("SB_sun", ld); SCOL.objects.link(sun)
    sun.data.energy = 5.5; sun.data.color = (1.0, 0.92, 0.80); sun.data.angle = math.radians(0.6)
    sun.rotation_euler = (math.radians(90 - sun_elev), 0, math.radians(sun_az))
    old = bpy.data.objects.get("Sun")
    if old: old.hide_render = True; old.data.energy = 0
    unkey_view(0.0)
    try: sc.view_settings.look = "AgX - Punchy"
    except Exception: pass


print("suburb loaded")
