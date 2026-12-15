"""Video 02 animation: 'My Best Friend's Price Was Never'. Exec inside Blender (video02.blend).

Re-runnable: clears its own animation / tags / lights first.
Joint angles: X positive = FORWARD (arm raises in front, leg forward, head nods down).
"""
import json
import math
import random

import bpy
from mathutils import Vector

FPS = 24
sc = bpy.context.scene
O = bpy.data.objects
idx = json.load(open(r"C:\RoboxKit\assets\faceseq\expr_index.json"))
rnd = random.Random(7)
F = lambda t: int(round(t * FPS)) + 1

LEO, MAX, JAKE, C2, C3, MOM, DAD = "Avatar29", "Avatar27", "Avatar28", "Avatar24", "Avatar06", "Avatar23", "Avatar13"
CROWD = [f"Avatar{i:02d}" for i in range(1, 31) if f"Avatar{i:02d}" not in (LEO, MAX, JAKE, C2, C3, MOM, DAD)]
ALL = [f"Avatar{i:02d}" for i in range(1, 31)]
PARK = Vector((-2000, 0, -60))
JOINTS = ("RSH", "LSH", "RHIP", "LHIP", "NECK", "HIP")

# ---------------------------------------------------------------- cleanup
for n in ALL:
    for j in ("ROOT",) + JOINTS:
        o = O[f"{n}_{j}"]; o.animation_data_clear(); o.rotation_euler = (0, 0, 0)
    m = bpy.data.materials[f"{n}_HeadMat2"]
    if m.node_tree.animation_data: m.node_tree.animation_data_clear()
for o in list(O):
    if o.name.startswith(("TAG_", "V2L_", "PIZZA", "VOL_")):
        bpy.data.objects.remove(o)
for o in (O["TEDDY"], O["BUS"]):
    o.animation_data_clear()
for c in list(bpy.data.curves):
    if c.name.startswith("TAG_") and c.users == 0: bpy.data.curves.remove(c)


# ---------------------------------------------------------------- keyframe utils
def all_fcurves(idb):
    ad = idb.animation_data
    if not ad or not ad.action: return []
    act = ad.action
    if hasattr(act, "fcurves") and len(getattr(act, "layers", [])) == 0:
        return list(act.fcurves)
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags: out.extend(cb.fcurves)
    return out


def set_interp(idb, prefix, f, interp):
    for fc in all_fcurves(idb):
        if fc.data_path.startswith(prefix):
            for kp in fc.keyframe_points:
                if abs(kp.co.x - f) < 0.01: kp.interpolation = interp


def kf(idb, path, f, interp="CONSTANT"):
    idb.keyframe_insert(path, frame=f); set_interp(idb, path, f, interp)


def yaw_to(d):
    return math.atan2(d.x, -d.y)


def key_root(n, f, loc, yaw=0.0, interp="CONSTANT", pitch=0.0):
    r = O[f"{n}_ROOT"]; r.location = loc; r.rotation_euler = (pitch, 0, yaw)
    kf(r, "location", f, interp); kf(r, "rotation_euler", f, interp)


def key_pose(n, f, pose, interp="BEZIER"):
    for j in JOINTS:
        o = O[f"{n}_{j}"]
        o.rotation_euler = (-math.radians(pose.get(j, 0)), math.radians(pose.get(j + "y", 0)), math.radians(pose.get(j + "z", 0)))
        kf(o, "rotation_euler", f, interp)


def key_face(n, f, expr):
    m = bpy.data.materials[f"{n}_HeadMat2"]
    m.node_tree.nodes["FaceSeq"].image_user.frame_offset = idx[expr] - 1
    kf(m.node_tree, 'nodes["FaceSeq"].image_user.frame_offset', f)


def faces(n, f0, f1, expr, blink=True):
    key_face(n, f0, expr)
    c = expr + "_c"
    if not blink or c not in idx: return
    f = f0 + rnd.randint(18, 40)
    while f + 4 < f1:
        key_face(n, f, c); key_face(n, f + 3, expr); f += rnd.randint(45, 80)


def act(n, kind, f0, f1, base=None, amp=1.0):
    base = dict(base or {})
    key_pose(n, f0, base)
    ph = (hash(n) % 10) / 3.0
    for f in range(f0 + 2, f1, 2):
        t = (f - f0) / FPS; p = dict(base)
        if kind == "idle":
            s = math.sin(t * 2.0 + ph)
            p["RSH"] = p.get("RSH", 0) + 3 * s; p["LSH"] = p.get("LSH", 0) - 3 * s; p["NECK"] = p.get("NECK", 0) + 2 * math.sin(t * 1.3 + ph)
        elif kind == "walk":
            s = math.sin(t * 9.0 * amp + ph)
            p["RHIP"] = 28 * s; p["LHIP"] = -28 * s; p["RSH"] = p.get("RSH", 0) - 24 * s; p["LSH"] = p.get("LSH", 0) + 24 * s
        elif kind == "sadwalk":
            s = math.sin(t * 6.0 + ph)
            p["RHIP"] = 18 * s; p["LHIP"] = -18 * s; p["RSH"] = -8 * s; p["LSH"] = 8 * s; p["NECK"] = 22
        elif kind == "wave":
            p["RSH"] = 160; p["RSHy"] = 0; p["RSHz"] = 0; p["RSHy"] = 22 * math.sin(t * 10)
        elif kind == "laugh":
            s = math.sin(t * 15 + ph)
            p["HIP"] = 4 * s; p["NECK"] = -14 + 6 * s; p["RSH"] = 25 + 6 * s; p["LSH"] = 25 - 6 * s
        elif kind == "point":
            p["RSH"] = 88; p["RSHz"] = 0; p["NECK"] = 4 * math.sin(t * 6)
            p["LSH"] = 20 + 5 * math.sin(t * 12)
        elif kind == "talk":
            p["RSH"] = 30 + 12 * math.sin(t * 5 + ph); p["NECK"] = 4 * math.sin(t * 7 + ph); p["NECKz"] = p.get("NECKz", 0)
        elif kind == "shrug":
            k = min(1.0, t * 3)
            p["RSH"] = 30 * k; p["LSH"] = 30 * k; p["RSHy"] = -35 * k; p["LSHy"] = 35 * k; p["NECKz"] = 12 * k * math.sin(t * 3)
        elif kind == "shake":
            p["RSH"] = 75 + 10 * math.sin(t * 16); p["LSH"] = 0
        elif kind == "eat":
            s = max(0.0, math.sin(t * 5 + ph)); p["RSH"] = 70 + 40 * s; p["NECK"] = 6 * s
        elif kind == "whisper":
            p["NECK"] = 8; p["NECKz"] = p.get("NECKz", 0); p["RSH"] = 75; p["RSHz"] = 0
        elif kind == "breath":
            p["NECK"] = p.get("NECK", 0) + 1.5 * math.sin(t * 1.6 + ph)
        key_pose(n, f, p)
    key_pose(n, f1 - 1, base, "CONSTANT")


def walk_path(n, f0, f1, a, b, kind="walk", amp=1.0, bob=0.03):
    yaw = yaw_to(b - a)
    for f in range(f0, f1, 2):
        u = (f - f0) / max(1, f1 - 1 - f0)
        t = (f - f0) / FPS
        key_root(n, f, a.lerp(b, u) + Vector((0, 0, abs(math.sin(t * 9.0 * amp)) * bob)), yaw, "LINEAR")
    key_root(n, f1 - 1, b, yaw, "CONSTANT")
    act(n, kind, f0, f1, amp=amp)


# ---------------------------------------------------------------- ground
def ground(x, y, z0=30.0):
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, nrm, i, o, m = sc.ray_cast(dg, Vector((x, y, z0)), Vector((0, 0, -1)))
    return loc.z if hit else 0.0


TOWN_Z = ground(0, -7)


def T(x, y):  # town point on the ground
    return Vector((x, y, TOWN_Z))


# ---------------------------------------------------------------- tags
TAG_MATS = {}


def tag_mat(name, col, strength):
    if name in TAG_MATS: return TAG_MATS[name]
    m = bpy.data.materials.get("V2_" + name) or bpy.data.materials.new("V2_" + name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = strength
    nt.links.new(em.outputs[0], out.inputs[0]); TAG_MATS[name] = m; return m


def plate_mat():
    m = bpy.data.materials.get("V2_plate") or bpy.data.materials.new("V2_plate")
    m.use_nodes = True; nt = m.node_tree; b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.012, 0.012, 0.016, 1); b.inputs["Alpha"].default_value = 0.72
    b.inputs["Roughness"].default_value = 0.4
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    return m


TAG_STYLES = {"gold": ((1.0, 0.72, 0.18), 7.0), "green": ((0.35, 1.0, 0.45), 6.0), "red": ((1.0, 0.16, 0.12), 8.0),
              "white": ((1.0, 1.0, 1.0), 4.0), "pink": ((1.0, 0.45, 0.75), 6.0)}


def make_tag(key, text, style, owner, z=1.95, size=0.17):
    col, st = TAG_STYLES[style]
    cu = bpy.data.curves.new("TAG_" + key, "FONT"); cu.body = text; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    cu.size = size; cu.extrude = 0.004
    try: cu.font = bpy.data.fonts.load(r"C:\Windows\Fonts\ariblk.ttf", check_existing=True)
    except Exception: pass
    txt = O.new("TAG_" + key + "_txt", cu); txt.data.materials.append(tag_mat(style, col, st))
    bpy.data.collections["PROPS"].objects.link(txt)
    bpy.context.view_layer.update()
    w = max(txt.dimensions.x, 0.25) + 0.12; h = size * 1.05 + 0.08
    bpy.ops.mesh.primitive_plane_add(size=1)
    pl = bpy.context.active_object; pl.name = "TAG_" + key + "_plate"; pl.scale = (w, h, 1); pl.location = (0, 0, -0.01)
    for c in pl.users_collection: c.objects.unlink(pl)
    bpy.data.collections["PROPS"].objects.link(pl); pl.data.materials.append(plate_mat())
    root = O.new("TAG_" + key, None); bpy.data.collections["PROPS"].objects.link(root)
    txt.parent = root; pl.parent = root
    root.parent = O[f"{owner}_ROOT"]; root.location = (0, 0, z)
    con = root.constraints.new("TRACK_TO"); con.target = sc.camera; con.track_axis = "TRACK_Z"; con.up_axis = "UP_Y"
    for o in (root, txt, pl):
        o.hide_render = True; o.hide_viewport = True; kf(o, "hide_render", 0); kf(o, "hide_viewport", 0)
    return root


def tag_on(root, f0, f1):
    for o in [root] + list(root.children):
        for fr, hide in ((f0, False), (f1, True)):
            o.hide_render = hide; o.hide_viewport = hide; kf(o, "hide_render", fr); kf(o, "hide_viewport", fr)


def tag_scale_pop(root, f0):
    root.scale = (0.01, 0.01, 0.01); kf(root, "scale", f0, "BEZIER")
    root.scale = (1.12, 1.12, 1.12); kf(root, "scale", f0 + 5, "BEZIER")
    root.scale = (1, 1, 1); kf(root, "scale", f0 + 9, "BEZIER")


# ---------------------------------------------------------------- camera
CAM = sc.camera
if sc.animation_data: sc.animation_data_clear()
CAM.animation_data_clear(); CAM.data.animation_data_clear(); CAM.rotation_mode = "QUATERNION"; CAM.data.type = "PERSP"
CAM.data.sensor_fit = "AUTO"; CAM.data.clip_start = 0.05; CAM.data.clip_end = 400


def key_cam(f, pos, tgt, lens=35, interp="BEZIER", roll=0.0):
    pos, tgt = Vector(pos), Vector(tgt)
    CAM.location = pos
    q = (tgt - pos).to_track_quat("-Z", "Y")
    if roll:
        from mathutils import Quaternion
        q = q @ Quaternion((0, 0, 1), math.radians(roll))
    CAM.rotation_quaternion = q; CAM.data.lens = lens
    kf(CAM, "location", f, interp); kf(CAM, "rotation_quaternion", f, interp); kf(CAM.data, "lens", f, interp)


def cam_move(f0, f1, p0, t0, p1, t1, l0=35, l1=None):
    key_cam(f0, p0, t0, l0, "BEZIER"); key_cam(f1 - 1, p1, t1, l1 or l0, "CONSTANT")


# ---------------------------------------------------------------- lights / world
for o in list(O):
    if o.name.startswith("V2L_"): bpy.data.objects.remove(o)
SUN = O["Sun"]; SUN.animation_data_clear(); SUN.data.animation_data_clear()
SUN.data.angle = math.radians(2.5)
W = sc.world; W.use_nodes = True; WN = W.node_tree
if WN.animation_data: WN.animation_data_clear()
SKY = next(n for n in WN.nodes if n.type == "TEX_SKY"); BG = next(n for n in WN.nodes if n.type == "BACKGROUND")
try: SKY.sky_type = "MULTIPLE_SCATTERING"
except Exception: pass

# visible skybox (anime sky image) for camera rays, procedural sky keeps lighting the scene
def wnode(t, name, loc):
    n = next((x for x in WN.nodes if x.name == name), None)
    if n is None:
        n = WN.nodes.new(t); n.name = name; n.location = loc
    return n
WOUT = next(n for n in WN.nodes if n.type == "OUTPUT_WORLD")
ENV = wnode("ShaderNodeTexEnvironment", "SkyImg", (-600, 300)); ENV.image = bpy.data.images["SKY_anime"]
SMAP = wnode("ShaderNodeMapping", "SkyMap", (-800, 300)); STC = wnode("ShaderNodeTexCoord", "SkyTC", (-1000, 300))
SMAP.inputs["Rotation"].default_value[2] = math.radians(globals().get("SKY_ROT", 0))
SMAP.inputs["Scale"].default_value[2] = -1.0  # the Sketchfab sky texture is upside down
TINT = wnode("ShaderNodeMix", "SkyTint", (-350, 300)); TINT.data_type = "RGBA"; TINT.blend_type = "MULTIPLY"; TINT.inputs[0].default_value = 1.0
BG2 = wnode("ShaderNodeBackground", "SkyBG", (-150, 300))
LP_ = wnode("ShaderNodeLightPath", "SkyLP", (-150, 550))
MIX = wnode("ShaderNodeMixShader", "SkyMix", (100, 200))
WN.links.new(STC.outputs["Generated"], SMAP.inputs[0]); WN.links.new(SMAP.outputs[0], ENV.inputs[0])
WN.links.new(ENV.outputs[0], TINT.inputs[6]); WN.links.new(TINT.outputs[2], BG2.inputs[0])
WN.links.new(LP_.outputs["Is Camera Ray"], MIX.inputs[0]); WN.links.new(BG.outputs[0], MIX.inputs[1]); WN.links.new(BG2.outputs[0], MIX.inputs[2])
WN.links.new(MIX.outputs[0], WOUT.inputs["Surface"])
SKYTINT = {"golden": ((1.0, 0.78, 0.55), 0.9), "sunset": ((1.0, 0.55, 0.38), 0.75), "morning": ((1.0, 1.0, 1.0), 0.95),
           "day": ((1.0, 1.0, 1.0), 0.9), "interior_warm": ((1.0, 0.85, 0.7), 0.8), "night": ((0.12, 0.16, 0.32), 0.25),
           "class": ((0.95, 1.0, 1.0), 0.85)}


def light(name, kind, loc, energy, col, size=1.0, rot=None, spot=None, aim=None):
    ld = bpy.data.lights.new("V2L_" + name, kind); ld.energy = energy; ld.color = col
    if kind == "AREA": ld.size = size
    elif kind in ("POINT", "SPOT"): ld.shadow_soft_size = size
    if spot: ld.spot_size = math.radians(spot); ld.spot_blend = 0.6
    o = O.new("V2L_" + name, ld); sc.collection.objects.link(o); o.location = loc
    if rot: o.rotation_euler = [math.radians(a) for a in rot]
    if aim: o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


LOOKS = {  # sun elev, sun azimuth (deg), sun energy, sun colour, sky strength, exposure
    "golden": (9, 250, 3.4, (1.0, 0.72, 0.45), 0.75, -0.45),
    "sunset": (3.5, 255, 2.8, (1.0, 0.55, 0.32), 0.6, -0.45),
    "morning": (24, 110, 3.8, (1.0, 0.93, 0.82), 0.8, -0.6),
    "day": (40, 160, 3.4, (1.0, 0.96, 0.9), 0.65, -0.65),
    "interior_warm": (14, 250, 2.5, (1.0, 0.75, 0.5), 0.4, -0.35),
    "night": (-6, 250, 0.0, (1, 1, 1), 0.04, 0.0),
    "class": (35, 160, 1.7, (0.9, 0.95, 1.0), 0.5, -0.5),
}


def key_look(f, name):
    el, az, e, col, sky, ex = LOOKS[name]
    SUN.rotation_euler = (math.radians(90 - el), 0, math.radians(az)); kf(SUN, "rotation_euler", f)
    SUN.data.energy = e; kf(SUN.data, "energy", f); SUN.data.color = col; kf(SUN.data, "color", f)
    try:
        SKY.sun_elevation = math.radians(max(el, -2)); SKY.sun_rotation = math.radians(az + 180)
        kf(WN, f'nodes["{SKY.name}"].sun_elevation', f); kf(WN, f'nodes["{SKY.name}"].sun_rotation', f)
    except Exception: pass
    BG.inputs[1].default_value = sky; kf(WN, f'nodes["{BG.name}"].inputs[1].default_value', f)
    tc, ts = SKYTINT[name]
    TINT.inputs[7].default_value = (*tc, 1); kf(WN, 'nodes["SkyTint"].inputs[7].default_value', f)
    BG2.inputs[1].default_value = ts; kf(WN, 'nodes["SkyBG"].inputs[1].default_value', f)
    sc.view_settings.exposure = ex; kf(sc, "view_settings.exposure", f)


def lamp_keys(o, pairs):
    for f, e in pairs:
        o.data.energy = e; kf(o.data, "energy", f)


# ---------------------------------------------------------------- set lights
BED_LAMP = light("bed_lamp", "POINT", (902.6, 2.5, 1.0), 0, (1.0, 0.62, 0.32), 0.25)
BED_MOON = light("bed_moon", "AREA", (897.3, 0.6, 2.5), 0, (0.45, 0.6, 1.0), 1.4, aim=(899.9, 1.2, 0.6))
BED_FILL = light("bed_fill", "AREA", (900.0, -2.6, 2.7), 0, (1.0, 0.85, 0.7), 2.5, aim=(901.0, 0.5, 0.4))
KIT_KEY = light("kit_key", "AREA", (1203.0, -7.0, 2.4), 0, (1.0, 0.8, 0.6), 1.8, aim=(1201.0, -7.8, 1.0))
KIT_LAMP = light("kit_lamp", "POINT", (1200.3, -8.0, 2.0), 0, (1.0, 0.65, 0.35), 0.3)
CAFE_FILL = light("cafe_fill", "AREA", (601.0, -1.0, 2.7), 0, (1.0, 0.95, 0.88), 6.0, rot=(0, 0, 0))
CAFE_RIM = light("cafe_rim", "SPOT", (594.6, 4.6, 2.5), 0, (1.0, 0.75, 0.42), 0.3, spot=60, aim=(598.5, 2.6, 0.9))
CLASS_TOP = light("class_top", "AREA", (300.5, 0.0, 3.0), 0, (0.85, 0.92, 1.0), 6.0, rot=(0, 0, 0))
TAG_GLOW = light("tag_glow", "POINT", (0, 0, -80), 0, (1.0, 0.75, 0.3), 0.3)
BED_KEY = light("bed_key", "AREA", (900.9, -1.3, 1.4), 0, (1.0, 0.78, 0.55), 1.2, aim=(902.0, 0.2, 0.6))
ALL_LAMPS = [BED_KEY, BED_LAMP, BED_MOON, BED_FILL, KIT_KEY, KIT_LAMP, CAFE_FILL, CAFE_RIM, CLASS_TOP]

# cafe god-ray volume
bpy.ops.mesh.primitive_cube_add(size=1, location=(599.5, 0.0, 1.5))
VOL = bpy.context.active_object; VOL.name = "VOL_cafe"; VOL.scale = (9.5, 15.5, 3.1)
for c in VOL.users_collection: c.objects.unlink(VOL)
bpy.data.collections["SET_Cafe"].objects.link(VOL)
vm = bpy.data.materials.get("V2_vol") or bpy.data.materials.new("V2_vol"); vm.use_nodes = True; vnt = vm.node_tree; vnt.nodes.clear()
vo = vnt.nodes.new("ShaderNodeOutputMaterial"); pv = vnt.nodes.new("ShaderNodeVolumePrincipled")
pv.inputs["Density"].default_value = 0.035; vnt.links.new(pv.outputs[0], vo.inputs["Volume"]); VOL.data.materials.append(vm)


def lights_for(f, on):
    for o in ALL_LAMPS:
        e = on.get(o.name[4:], 0)
        o.data.energy = e; kf(o.data, "energy", f)


# ---------------------------------------------------------------- props
TED = O["TEDDY"]; BUS = O["BUS"]
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.17, depth=0.03)
PIZ = bpy.context.active_object; PIZ.name = "PIZZA"
for c in PIZ.users_collection: c.objects.unlink(PIZ)
bpy.data.collections["PROPS"].objects.link(PIZ)
pm = bpy.data.materials.get("V2_pizza") or bpy.data.materials.new("V2_pizza"); pm.use_nodes = True
pb = next(x for x in pm.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); pb.inputs["Base Color"].default_value = (0.95, 0.55, 0.12, 1)
PIZ.data.materials.append(pm)
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.155, depth=0.031)
top = bpy.context.active_object; top.name = "PIZZA_sauce"; top.parent = PIZ; top.location = (0, 0, 0.003)
for c in top.users_collection: c.objects.unlink(top)
bpy.data.collections["PROPS"].objects.link(top)
sm = bpy.data.materials.get("V2_pizza_top") or bpy.data.materials.new("V2_pizza_top"); sm.use_nodes = True
sb = next(x for x in sm.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); sb.inputs["Base Color"].default_value = (0.85, 0.18, 0.06, 1)
top.data.materials.append(sm)


def place(obj, f, loc, rot=(0, 0, 0), interp="CONSTANT"):
    obj.location = loc; obj.rotation_euler = rot; kf(obj, "location", f, interp); kf(obj, "rotation_euler", f, interp)


# ---------------------------------------------------------------- shot table
TS = [0.00, 3.14, 4.54, 6.92, 8.54, 9.92, 12.52, 15.96, 16.84, 17.80, 19.30, 22.52, 25.48, 28.40, 31.18, 35.02,
      36.46, 41.68, 44.50, 47.08, 49.68, 52.18, 53.60, 54.92, 58.90]
FR = [F(t) for t in TS]
sc.frame_start = 1; sc.frame_end = FR[-1] - 1
sc.render.fps = FPS


def park_all(f, keep):
    for n in ALL:
        if n not in keep:
            key_root(n, f, PARK + Vector((ALL.index(n) * 3, 0, 0)))
            key_pose(n, f, {}, "CONSTANT")
    for o in (TED, BUS, PIZ):
        if o not in keep: place(o, f, Vector((-1900, 50, -80)))


def shot(i):
    return FR[i], FR[i + 1]


crowd_i = 0


def crowd(k):
    global crowd_i
    out = [CROWD[(crowd_i + j) % len(CROWD)] for j in range(k)]
    crowd_i += k
    return out


PRICES = ["$5", "A HUG", "$20", "1 COOKIE", "$100", "CANDY", "$1", "NEW SHOES", "$50", "A GAME", "FREE WIFI", "$3"]

# ===== S0  establishing street, golden hour =====
f0, f1 = shot(0)
walkers = crowd(8)
park_all(f0, walkers)
key_look(f0, "golden"); lights_for(f0, {})
lanes = [(-8.9, 1), (-9.7, -1), (-10.6, 1), (-11.5, -1)]
for k, n in enumerate(walkers):
    y, d = lanes[k % 4]
    x0 = 14.0 + (k % 4) * 0.35 + (k // 4) * 1.4 - (1.2 if d > 0 else -1.2)
    a, b = T(x0, y), T(x0 + d * 2.2, y)
    walk_path(n, f0, f1, a, b)
    faces(n, f0, f1, rnd.choice(["normal", "smile2", "happy"]))
    tg = make_tag(f"s0_{k}", PRICES[k], "green" if "$" in PRICES[k] else "white", n, size=0.13); tag_on(tg, f0, f1)
key_cam(f0, T(16, -15.4) + Vector((0, 0, 1.15)), T(16, -9.4) + Vector((0, 0, 1.55)), 30, "BEZIER")
key_cam(f1 - 1, T(16, -14.0) + Vector((0, 0, 1.3)), T(16, -9.4) + Vector((0, 0, 1.7)), 30, "CONSTANT")

# ===== S1  closer tags =====
f0, f1 = shot(1)
a1, a2 = walkers[0], walkers[1]
park_all(f0, [a1, a2])
key_root(a1, f0, T(15.45, -9.4), yaw_to(Vector((1, -0.4, 0)))); key_root(a2, f0, T(16.55, -9.4), yaw_to(Vector((-1, -0.4, 0))))
act(a1, "talk", f0, f1); act(a2, "idle", f0, f1)
faces(a1, f0, f1, "smile2"); faces(a2, f0, f1, "smug")
t1 = make_tag("s1_a", "$20", "green", a1, size=0.13); t2 = make_tag("s1_b", "A SANDWICH", "white", a2, size=0.11)
tag_on(t1, f0, f1); tag_on(t2, f0, f1); tag_scale_pop(t1, f0); tag_scale_pop(t2, f0 + 4)
cam_move(f0, f1, T(16, -12.6) + Vector((0, 0, 2.0)), T(16, -9.4) + Vector((0, 0, 1.95)),
         T(16, -12.9) + Vector((0, 0, 1.45)), T(16, -9.4) + Vector((0, 0, 1.45)), 40)

# ===== S2  Mom =====
KIT = Vector((1201.6, -8.0, 0.16))
UP = Vector((0, 1, 0))
f0, f1 = shot(2)
park_all(f0, [MOM])
key_look(f0, "interior_warm"); lights_for(f0, {"kit_key": 260, "kit_lamp": 80})
EAST = Vector((1, 0, 0))
key_root(MOM, f0, KIT, yaw_to(EAST))
act(MOM, "idle", f0, f1); faces(MOM, f0, f1, "happy")
tm = make_tag("mom", "NOT FOR $1,000,000", "gold", MOM, size=0.11); tag_on(tm, f0, FR[5]); tag_scale_pop(tm, f0 + 6)
cam_move(f0, f1, Vector((1203.5, -7.7, 1.32)), KIT + Vector((0, 0, 1.45)), Vector((1203.1, -7.75, 1.38)), KIT + Vector((0, 0, 1.55)), 30)

# ===== S3  Dad + pizza =====
f0, f1 = shot(3)
DADP = Vector((1200.3, -7.15, 0.16))
park_all(f0, [MOM, DAD, PIZ])
key_root(MOM, f0, KIT, yaw_to(EAST)); key_pose(MOM, f0, {}, "CONSTANT")
key_root(DAD, f0, DADP, yaw_to(Vector((1, 0.15, 0))))
act(DAD, "eat", f0, f1); faces(DAD, f0, f1, "happy")
td = make_tag("dad", "FREE PIZZA", "green", DAD, size=0.15); tag_on(td, f0, FR[5]); tag_scale_pop(td, f0 + 4)
place(PIZ, f0, DADP + Vector((0.36, -0.18, 0.93)), (0, math.radians(70), 0))
cam_move(f0, f1, Vector((1202.5, -6.95, 1.32)), DADP + Vector((0, 0, 1.4)), Vector((1202.2, -7.0, 1.36)), DADP + Vector((0, 0, 1.5)), 32)

# ===== S4  "we don't talk about Dad's" =====
f0, f1 = shot(4)
park_all(f0, [MOM, DAD, LEO, PIZ])
key_root(MOM, f0, KIT, yaw_to(DADP - KIT)); act(MOM, "idle", f0, f1); faces(MOM, f0, f1, "annoyed", False)
LK = Vector((1202.75, -8.45, 0.16))
key_root(LEO, f0, LK, yaw_to(DADP - LK)); act(LEO, "idle", f0, f1); faces(LEO, f0, f1, "annoyed", False)
key_root(DAD, f0, DADP, yaw_to(Vector((1, 0.15, 0)))); act(DAD, "shrug", f0, f1); faces(DAD, f0, f1, "xd", False)
place(PIZ, f0, Vector((1199.35, -7.9, 0.93)), (0, 0, 0))
cam_move(f0, f1, Vector((1203.5, -6.85, 1.45)), Vector((1200.9, -7.6, 1.0)), Vector((1203.4, -6.95, 1.42)), Vector((1200.9, -7.6, 1.0)), 22)

# ===== S5  Max waves (morning, town) =====
SCH = T(38.0, -7.5)
f0, f1 = shot(5)
extras = crowd(4)
park_all(f0, [LEO, MAX] + extras)
key_look(f0, "morning"); lights_for(f0, {})
key_root(LEO, f0, SCH + Vector((0, -2.6, 0)), yaw_to(Vector((0, 1, 0)))); act(LEO, "wave", f0, f1); faces(LEO, f0, f1, "happy")
walk_path(MAX, f0, f0 + 30, SCH + Vector((2.5, 1.0, 0)), SCH + Vector((0.4, 0.2, 0)))
key_root(MAX, f0 + 30, SCH + Vector((0.4, 0.2, 0)), yaw_to(Vector((-0.2, -1, 0)))); act(MAX, "wave", f0 + 30, f1); faces(MAX, f0, f1, "happy")
for k, n in enumerate(extras):
    walk_path(n, f0, f1, SCH + Vector((-6 + k * 3.4, 3.0 + (k % 2), 0)), SCH + Vector((-3 + k * 3.4, 3.0 + (k % 2), 0)))
    faces(n, f0, f1, "normal")
cam_move(f0, f1, SCH + Vector((-1.0, -5.2, 1.4)), SCH + Vector((0.2, 0, 1.0)), SCH + Vector((-0.8, -4.6, 1.45)), SCH + Vector((0.3, 0, 1.05)), 34)

# ===== S6  NEVER close-up =====
f0, f1 = shot(6)
park_all(f0, [LEO, MAX])
key_root(MAX, f0, SCH, yaw_to(Vector((0, -1, 0)))); act(MAX, "idle", f0, f1); faces(MAX, f0, f1, "smile2")
key_root(LEO, f0, SCH + Vector((0.5, -2.2, 0)), yaw_to(Vector((-0.2, 1, 0)))); act(LEO, "idle", f0, f1)
NEVER_MAX = make_tag("max_never", "NEVER", "gold", MAX, size=0.2); tag_on(NEVER_MAX, f0, f1); tag_scale_pop(NEVER_MAX, F(14.4))
place(TAG_GLOW, f0, SCH + Vector((0, -0.3, 2.0))); lamp_keys(TAG_GLOW, [(FR[0], 0), (f0, 25), (f1, 0)])
cam_move(f0, f1, SCH + Vector((0.15, -2.6, 1.35)), SCH + Vector((0, 0, 1.6)), SCH + Vector((0.1, -1.7, 1.6)), SCH + Vector((0, 0, 1.75)), 38)

# ===== S7  same bus =====
f0, f1 = shot(7)
park_all(f0, [LEO, MAX, BUS])
place(BUS, f0, T(-12.0, -12.2) + Vector((0, 0, 0.33)), (0, 0, math.radians(90)), "LINEAR")
place(BUS, f1 - 1, T(-5.5, -12.2) + Vector((0, 0, 0.33)), (0, 0, math.radians(90)), "CONSTANT")
key_root(LEO, f0, T(-4.0, -9.6), yaw_to(Vector((0, -1, 0)))); key_root(MAX, f0, T(-3.2, -9.6), yaw_to(Vector((0, -1, 0))))
act(LEO, "idle", f0, f1); act(MAX, "wave", f0, f1); faces(LEO, f0, f1, "happy"); faces(MAX, f0, f1, "laugh")
cam_move(f0, f1, T(-1.0, -15.5) + Vector((0, 0, 1.0)), T(-4.5, -10.5) + Vector((0, 0, 1.2)), T(-1.3, -15.2) + Vector((0, 0, 1.0)), T(-4.5, -10.5) + Vector((0, 0, 1.25)), 26)

# ===== S8  same lunch =====
OLD = Vector((601.7, -0.3, 0.0))
LP = OLD + Vector((-0.45, -0.62, 0)); MP = OLD + Vector((0.45, -0.62, 0))
f0, f1 = shot(8)
lunch = crowd(6)
park_all(f0, [LEO, MAX] + lunch)
key_look(f0, "day"); lights_for(f0, {"cafe_fill": 260, "cafe_rim": 300})
key_root(LEO, f0, LP, yaw_to(Vector((0.2, 1, 0)))); key_root(MAX, f0, MP, yaw_to(Vector((-0.2, 1, 0))))
act(LEO, "eat", f0, f1); act(MAX, "laugh", f0, f1); faces(LEO, f0, f1, "laugh"); faces(MAX, f0, f1, "xd")
for k, n in enumerate(lunch):
    key_root(n, f0, Vector((598.2 + (k % 3) * 1.6, -3.0 - (k // 3) * 1.8, 0)), rnd.uniform(-3, 3)); act(n, "idle", f0, f1); faces(n, f0, f1, "smile2")
cam_move(f0, f1, OLD + Vector((0.4, 1.9, 1.25)), OLD + Vector((0, -0.6, 0.95)), OLD + Vector((0.3, 1.6, 1.22)), OLD + Vector((0, -0.6, 0.95)), 30)

# ===== S9  stupid handshake =====
f0, f1 = shot(9)
park_all(f0, [LEO, MAX])
key_look(f0, "golden"); lights_for(f0, {})
HS = T(8.0, -9.4)
key_root(LEO, f0, HS + Vector((-0.42, 0, 0)), yaw_to(Vector((1, 0, 0)))); key_root(MAX, f0, HS + Vector((0.42, 0, 0)), yaw_to(Vector((-1, 0, 0))))
act(LEO, "shake", f0, f1); act(MAX, "shake", f0, f1); faces(LEO, f0, f1, "xd"); faces(MAX, f0, f1, "laugh")
cam_move(f0, f1, HS + Vector((0.3, -2.3, 1.05)), HS + Vector((0, 0, 0.95)), HS + Vector((-0.3, -2.0, 1.0)), HS + Vector((0, 0, 0.95)), 32)

# ===== S10  told Max everything (bedroom evening) =====
RUG = Vector((902.0, 0.2, 0.12))
SIT = {"LHIP": 90, "RHIP": 90}
f0, f1 = shot(10)
park_all(f0, [LEO, MAX])
key_look(f0, "night"); lights_for(f0, {"bed_lamp": 420, "bed_fill": 90, "bed_moon": 60, "bed_key": 140})
key_root(LEO, f0, RUG + Vector((-0.55, 0.0, -0.56)), yaw_to(Vector((1, 0, 0)))); key_root(MAX, f0, RUG + Vector((0.55, 0.0, -0.56)), yaw_to(Vector((-1, 0, 0))))
act(LEO, "whisper", f0, f1, dict(SIT, NECKz=0)); act(MAX, "breath", f0, f1, SIT)
faces(LEO, f0, f1, "unsure"); key_face(MAX, f0, "normal"); key_face(MAX, F(20.6), "surprised"); key_face(MAX, F(21.6), "smile2")
cam_move(f0, f1, Vector((900.9, -1.7, 1.0)), RUG + Vector((0, 0, 0.45)), Vector((901.1, -1.4, 0.92)), RUG + Vector((0, 0, 0.45)), 28)

# ===== S11  teddy bear in bed, night =====
BED = Vector((899.85, 0.55, 0.62))
f0, f1 = shot(11)
park_all(f0, [LEO, TED])
lights_for(f0, {"bed_moon": 420, "bed_lamp": 15, "bed_fill": 20, "bed_key": 25})
key_root(LEO, f0, BED + Vector((0, 0, 0.17)), 0.0, pitch=math.radians(-90))
key_pose(LEO, f0, {"RSH": 150, "LSH": 150, "RSHz": 0}, "CONSTANT")
act(LEO, "breath", f0, f1, {"RSH": 160, "LSH": 160})
faces(LEO, f0, f1, "sleepy", False); key_face(LEO, F(24.5), "smile2")
place(TED, f0, BED + Vector((0.0, 0.85, 0.38)), (math.radians(-60), 0, math.radians(180)))
cam_move(f0, f1, BED + Vector((1.25, -0.9, 1.3)), BED + Vector((0, 0.95, 0.3)), BED + Vector((0.95, -0.35, 1.15)), BED + Vector((0, 1.0, 0.3)), 30, 36)

# ===== S12  cool kids notice Max =====
WIN = Vector((597.95, 3.25, 0.0))
MW = WIN + Vector((0.75, 0.0, 0))
f0, f1 = shot(12)
cafe_crowd = crowd(6)
park_all(f0, [LEO, MAX, JAKE, C2, C3] + cafe_crowd)
key_look(f0, "golden"); lights_for(f0, {"cafe_fill": 140, "cafe_rim": 700})
for n, off in ((JAKE, (0.75, 0.0)), (C2, (0.05, 0.7)), (C3, (0.05, -0.7))):
    p = WIN + Vector((off[0], off[1], 0)); key_root(n, f0, p, yaw_to(OLD - p)); act(n, "idle", f0, f1); faces(n, f0, f1, "smug")
key_root(LEO, f0, LP, yaw_to(Vector((0.2, 1, 0)))); key_root(MAX, f0, MP, yaw_to(WIN - MP))
act(LEO, "eat", f0, f1); act(MAX, "idle", f0, f1); faces(LEO, f0, f1, "normal"); faces(MAX, f0, f1, "surprised")
for k, n in enumerate(cafe_crowd):
    key_root(n, f0, Vector((598.0 + (k % 3) * 1.5, -2.8 - (k // 3) * 1.7, 0)), rnd.uniform(-3, 3)); act(n, "idle", f0, f1); faces(n, f0, f1, "normal")
cam_move(f0, f1, Vector((600.3, 1.1, 1.3)), WIN + Vector((0.3, 0, 1.0)), Vector((600.0, 1.4, 1.3)), WIN + Vector((0.3, 0, 1.05)), 30)

# ===== S13  the window table (everyone wants it) =====
f0, f1 = shot(13)
park_all(f0, [JAKE, C2, C3] + cafe_crowd)
for n, off in ((JAKE, (0.75, 0.0)), (C2, (0.05, 0.7)), (C3, (0.05, -0.7))):
    p = WIN + Vector((off[0], off[1], 0)); key_root(n, f0, p, yaw_to(Vector((0.3, -1, 0)))); act(n, "laugh" if n == C2 else "idle", f0, f1); faces(n, f0, f1, "smug")
for k, n in enumerate(cafe_crowd):
    p = WIN + Vector((1.7 + (k % 3) * 0.75, -0.3 - (k // 3) * 0.8, 0)); key_root(n, f0, p, yaw_to(WIN - p)); act(n, "idle", f0, f1); faces(n, f0, f1, "pleading")
cam_move(f0, f1, WIN + Vector((2.9, -2.4, 1.55)), WIN + Vector((0.3, 0, 0.9)), WIN + Vector((2.5, -2.0, 1.5)), WIN + Vector((0.2, 0, 0.95)), 26)

# ===== S14  Jake's offer =====
f0, f1 = shot(14)
park_all(f0, [LEO, MAX, JAKE])
JK = OLD + Vector((0.1, 0.72, 0))
key_root(JAKE, f0, JK, yaw_to(Vector((0.4, -1, 0)))); act(JAKE, "talk", f0, f1); faces(JAKE, f0, f1, "smug")
key_root(MAX, f0, MP, yaw_to(JK - MP)); act(MAX, "idle", f0, f1); faces(MAX, f0, f1, "surprised")
key_root(LEO, f0, LP, yaw_to(Vector((0.4, 1, 0)))); act(LEO, "idle", f0, f1); faces(LEO, f0, f1, "worried")
cam_move(f0, f1, OLD + Vector((1.4, 1.7, 1.4)), OLD + Vector((0, -0.65, 1.1)), OLD + Vector((1.2, 1.45, 1.4)), OLD + Vector((0, -0.65, 1.15)), 32)

# ===== S15  Leo looks above Max's head =====
f0, f1 = shot(15)
park_all(f0, [LEO, MAX, JAKE])
key_root(JAKE, f0, JK, yaw_to(Vector((0.4, -1, 0)))); act(JAKE, "idle", f0, f1); faces(JAKE, f0, f1, "smug")
key_root(LEO, f0, LP, yaw_to(MP - LP)); act(LEO, "idle", f0, f1, {"NECK": -18}); faces(LEO, f0, f1, "worried")
key_root(MAX, f0, MP, yaw_to(JK - MP)); act(MAX, "idle", f0, f1); faces(MAX, f0, f1, "unsure")
cam_move(f0, f1, LP + Vector((0.75, -0.9, 0.95)), LP + Vector((0, 0, 1.3)), LP + Vector((0.62, -0.75, 0.98)), LP + Vector((0, 0, 1.32)), 32)

# ===== S16  NEVER flickers -> numbers -> 1 SEAT =====
f0, f1 = shot(16)
park_all(f0, [MAX, JAKE])
key_root(JAKE, f0, JK, yaw_to(Vector((0.4, -1, 0)))); act(JAKE, "idle", f0, f1)
key_root(MAX, f0, MP, yaw_to(Vector((-0.1, -1, 0)))); act(MAX, "idle", f0, f1)
key_face(MAX, f0, "unsure"); key_face(MAX, F(38.8), "worried"); key_face(MAX, F(40.1), "annoyed")
tn = make_tag("max_never2", "NEVER", "gold", MAX, size=0.2)
t500 = make_tag("max_500", "$500", "green", MAX, size=0.2)
t20 = make_tag("max_20", "$20", "green", MAX, size=0.2)
tseat = make_tag("max_seat", "1 SEAT", "red", MAX, size=0.22)
fl = F(36.46); fe = F(37.85)
tag_on(tn, f0, fl)
f = fl
on = True
while f < fe:  # flicker
    dur = rnd.choice([1, 2, 2, 3])
    if on: tag_on(tn, f, f + dur)
    f += dur; on = not on
tag_on(t500, F(37.85), F(39.0)); tag_on(t20, F(39.0), F(40.08)); tag_on(tseat, F(40.08), f1); tag_scale_pop(tseat, F(40.08))
place(TAG_GLOW, f0, MP + Vector((0, -0.3, 2.0))); lamp_keys(TAG_GLOW, [(f0, 18), (F(37.85), 10), (F(40.08), 30), (f1, 0)])
cam_move(f0, f1, MP + Vector((0.05, -1.9, 1.5)), MP + Vector((0, 0, 1.75)), MP + Vector((0.03, -1.35, 1.6)), MP + Vector((0, 0, 1.8)), 36)

# ===== S17  next morning, the whole school knew =====
CL = Vector((302.05, 0.05, 0.0))
f0, f1 = shot(17)
cls = crowd(8)
park_all(f0, [LEO] + cls)
key_look(f0, "class"); lights_for(f0, {"class_top": 320})
walk_path(LEO, f0, f1, Vector((303.3, -3.6, 0)), Vector((303.1, -1.2, 0)), "sadwalk"); faces(LEO, f0, f1, "worried")
spots = [(299.3, 1.2), (300.3, 2.6), (301.1, 1.6), (299.0, -1.4), (300.1, -2.4), (301.0, -0.6), (298.6, 0.2), (300.8, 3.4)]
for k, n in enumerate(cls):
    p = Vector((*spots[k], 0)); key_root(n, f0, p, yaw_to(Vector((303.2, -2.0, 0)) - p))
    act(n, "point" if k % 2 == 0 else "talk", f0, f1); faces(n, f0, f1, "smug" if k % 2 else "xd")
cam_move(f0, f1, Vector((303.6, 1.2, 1.5)), Vector((302.6, -2.5, 0.9)), Vector((303.5, 0.6, 1.45)), Vector((302.8, -2.0, 0.85)), 26)

# ===== S18  teddy on the desk, everyone laughed =====
f0, f1 = shot(18)
park_all(f0, [LEO, TED] + cls)
place(TED, f0, CL + Vector((0, -0.3, 0.77)), (0, 0, math.radians(180)))
key_root(LEO, f0, CL + Vector((0.95, -0.3, 0)), yaw_to(Vector((-1, 0, 0)))); act(LEO, "idle", f0, f1, {"NECK": 25}); faces(LEO, f0, f1, "sob", False)
ring = [(0.4, 1.2), (1.3, 1.1), (-0.5, 1.35), (0.5, -1.5), (1.5, -1.25), (-0.4, -1.55), (2.1, 0.45), (2.1, -1.0)]
for k, n in enumerate(cls):
    p = CL + Vector((*ring[k], 0)); key_root(n, f0, p, yaw_to(CL - p))
    act(n, "laugh" if k != 2 else "point", f0, f1); faces(n, f0, f1, "laugh" if k % 3 else "xd", False)
cam_move(f0, f1, CL + Vector((-2.0, -0.7, 1.55)), CL + Vector((0.7, -0.3, 1.0)), CL + Vector((-1.6, -0.55, 1.4)), CL + Vector((0.7, -0.3, 1.05)), 28)

# ===== S19  Max laughed too =====
f0, f1 = shot(19)
park_all(f0, [MAX, JAKE, C2] + cls[:3])
MX = CL + Vector((-1.6, 1.6, 0))
key_root(MAX, f0, MX, yaw_to(CL - MX)); act(MAX, "laugh", f0, F(48.3)); act(MAX, "idle", F(48.3), f1, {"NECK": 15})
key_face(MAX, f0, "smile2"); key_face(MAX, F(48.3), "unsure"); key_face(MAX, F(49.0), "unsure_c"); key_face(MAX, F(49.2), "unsure")
for n, off in ((JAKE, (-0.75, 0.45)), (C2, (0.7, 0.4))):
    p = MX + Vector((*off, 0)); key_root(n, f0, p, yaw_to(CL - p)); act(n, "laugh", f0, f1); faces(n, f0, f1, "laugh", False)
for k, n in enumerate(cls[:3]):
    p = MX + Vector((-1.5 + k * 1.4, 1.2, 0)); key_root(n, f0, p, yaw_to(CL - p)); act(n, "laugh", f0, f1); faces(n, f0, f1, "laugh", False)
cam_move(f0, f1, MX + Vector((0.8, -1.6, 1.4)), MX + Vector((0, 0, 1.3)), MX + Vector((0.55, -1.15, 1.42)), MX + Vector((0, 0, 1.35)), 36)

# ===== S20  walked home alone, sunset =====
f0, f1 = shot(20)
park_all(f0, [LEO])
key_look(f0, "sunset"); lights_for(f0, {})
walk_path(LEO, f0, f1, T(14.0, -9.5), T(10.0, -9.5), "sadwalk"); faces(LEO, f0, f1, "cry", False)
cam_move(f0, f1, T(10.5, -12.6) + Vector((0, 0, 0.8)), T(13.5, -9.5) + Vector((0, 0, 1.0)), T(9.2, -12.4) + Vector((0, 0, 0.85)), T(10.6, -9.5) + Vector((0, 0, 1.0)), 28)

# ===== S21  Max sits by the window now =====
f0, f1 = shot(21)
park_all(f0, [MAX, JAKE, C2, C3])
key_look(f0, "golden"); lights_for(f0, {"cafe_fill": 120, "cafe_rim": 800})
seats = {MAX: (0.75, 0.0), JAKE: (0.05, 0.7), C2: (0.05, -0.7), C3: (0.62, -0.68)}
for n, off in seats.items():
    p = WIN + Vector((*off, 0)); key_root(n, f0, p, yaw_to(WIN - p) + (math.pi if n != MAX else 0) * 0 + (0 if n == MAX else 0))
for n in (JAKE, C2, C3):
    p = WIN + Vector((*seats[n], 0)); key_root(n, f0, p, yaw_to(MW - p)); act(n, "laugh", f0, f1); faces(n, f0, f1, "laugh", False)
key_root(MAX, f0, MW, yaw_to(Vector((-1, 0.6, 0)))); act(MAX, "laugh", f0, f1); faces(MAX, f0, f1, "smile2")
cam_move(f0, f1, WIN + Vector((1.05, 1.3, 1.3)), MW + Vector((-0.1, 0, 1.15)), WIN + Vector((1.0, 1.1, 1.3)), MW + Vector((-0.1, 0, 1.2)), 30)

# ===== S22  he looks over at me =====
f0, f1 = shot(22)
park_all(f0, [MAX, JAKE, C2, C3])
for n in (JAKE, C2, C3):
    p = WIN + Vector((*seats[n], 0)); key_root(n, f0, p, yaw_to(MW - p)); act(n, "laugh", f0, f1); faces(n, f0, f1, "laugh", False)
key_root(MAX, f0, MW, yaw_to(Vector((-1, 0.2, 0))), "BEZIER"); key_root(MAX, f0 + 14, MW, yaw_to(OLD - MW), "CONSTANT")
key_pose(MAX, f0, {}, "BEZIER"); key_pose(MAX, f0 + 14, {"NECKz": 10}, "BEZIER"); key_pose(MAX, f1 - 1, {"NECKz": 8}, "CONSTANT")
key_face(MAX, f0, "smile2"); key_face(MAX, f0 + 12, "unsure")
cam_move(f0, f1, LP + Vector((0.1, 0.1, 1.3)), MW + Vector((0, 0, 1.3)), LP + Vector((-0.1, 0.4, 1.3)), MW + Vector((0, 0, 1.32)), 55)

# ===== S23  It still says NEVER =====
f0, f1 = shot(23)
park_all(f0, [LEO])
lights_for(f0, {"cafe_fill": 70, "cafe_rim": 260})
LS = OLD + Vector((0.0, 0.62, 0))
key_root(LEO, f0, LS, yaw_to(Vector((0.0, -1, 0)))); act(LEO, "breath", f0, f1, {"NECK": 18}); faces(LEO, f0, f1, "unsure")
key_face(LEO, F(56.6), "worried")
tl = make_tag("leo_never", "NEVER", "gold", LEO, size=0.2); tag_on(tl, F(55.6), f1 + 2); tag_scale_pop(tl, F(55.6))
place(TAG_GLOW, f0, LS + Vector((0, -0.3, 2.0))); lamp_keys(TAG_GLOW, [(f0, 0), (F(55.6), 22), (f1, 0)])
cam_move(f0, f1, LS + Vector((0.35, -2.6, 1.45)), LS + Vector((0, 0, 1.3)), LS + Vector((0.15, -1.7, 1.55)), LS + Vector((0, 0, 1.55)), 32)
print("frames", sc.frame_start, sc.frame_end, "shots", len(FR) - 1)
