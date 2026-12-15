"""Build the whole Video 01 animation on one timeline (run inside Blender after rig + props loaded).

exec(open(path).read()) with PROPS_PATH / FACE_INDEX defined.
"""
import json
import math
import random

import bpy
from mathutils import Euler, Quaternion, Vector

exec(open(PROPS_PATH, encoding="utf-8").read(), globals())
FPS = 24
sc = bpy.context.scene
O = bpy.data.objects
rig = bpy.app.driver_namespace["rig"]
idx = json.load(open(FACE_INDEX))
ST = 0.3
rnd = random.Random(11)


def R2B(x, y, z):
    return Vector((0.3 * x, -0.3 * z, 0.3 * y))


def ground(p):
    hit, loc, n, i, o, m = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((p.x, p.y, 30)), Vector((0, 0, -1)))
    return loc.z if hit and o.name in ("street", "Ground") else 0.0


SETS = {
    "EXT": dict(o=R2B(46, 0, -300), fwd=Vector((1, 0, 0)), lat=Vector((0, -1, 0)), indoor=False),
    "YARD": dict(o=R2B(46, 0, -270), fwd=Vector((1, 0, 0)), lat=Vector((0, -1, 0)), indoor=False),
    "INT": dict(o=R2B(1501, 3.14, 1494.5), fwd=Vector((0, 1, 0)), lat=Vector((1, 0, 0)), indoor=True),
}


def W(s, la, fw, h=0.0):
    S = SETS[s]
    p = S["o"] + S["lat"] * (la * ST) + S["fwd"] * (fw * ST)
    z = S["o"].z if S["indoor"] else ground(p)
    return Vector((p.x, p.y, z + h * ST))


def yaw_to(d):
    return math.atan2(-d.x, d.y)


# ---------------- keyframe helpers ----------------
def ins(obj, path, frame, value, index=-1, interp='BEZIER', data=None):
    target = data or obj
    if index >= 0:
        getattr(target, path)[index] = value
        target.keyframe_insert(path, index=index, frame=frame)
    else:
        setattr(target, path, value)
        target.keyframe_insert(path, frame=frame)
    ad = target.animation_data
    for fc in ad.action.fcurves if hasattr(ad.action, "fcurves") else []:
        if fc.data_path == path and (index < 0 or fc.array_index == index):
            for kp in fc.keyframe_points:
                if abs(kp.co.x - frame) < 0.01:
                    kp.interpolation = interp


def all_fcurves(idblock):
    ad = idblock.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                out.extend(cb.fcurves)
    return out


def set_interp(idblock, path_prefix, frame, interp):
    for fc in all_fcurves(idblock):
        if fc.data_path.startswith(path_prefix):
            for kp in fc.keyframe_points:
                if abs(kp.co.x - frame) < 0.01:
                    kp.interpolation = interp


def key_root(n, f, loc, yaw, interp='CONSTANT'):
    r = O[rig[n]["ROOT"]]
    r.location = loc; r.rotation_euler = (0, 0, yaw)
    r.keyframe_insert("location", frame=f); r.keyframe_insert("rotation_euler", frame=f)
    set_interp(r, "location", f, interp); set_interp(r, "rotation_euler", f, interp)


JOINTS = ("RSH", "LSH", "RHIP", "LHIP", "NECK", "HIP")


def key_pose(n, f, pose, interp='BEZIER'):
    for j in JOINTS:
        o = O[rig[n][j]]
        v = pose.get(j, 0)
        vz = pose.get(j + "z", 0)
        vy = pose.get(j + "y", 0)
        o.rotation_euler = (math.radians(v), math.radians(vy), math.radians(vz))
        o.keyframe_insert("rotation_euler", frame=f)
        set_interp(o, "rotation_euler", f, interp)


def face_node(n):
    return bpy.data.materials[f"{n}_HeadMat2"].node_tree.nodes["FaceSeq"]


def key_face(n, f, expr):
    nd = face_node(n); mat_ = bpy.data.materials[f"{n}_HeadMat2"]
    nd.image_user.frame_offset = idx[expr] - 1
    mat_.node_tree.keyframe_insert(f'nodes["FaceSeq"].image_user.frame_offset', frame=f)
    set_interp(mat_.node_tree, 'nodes["FaceSeq"].image_user', f, 'CONSTANT')


def faces_with_blink(n, f0, f1, expr):
    key_face(n, f0, expr)
    closed = expr + "_c"
    if closed not in idx:
        return
    f = f0 + rnd.randint(30, 60)
    while f + 4 < f1:
        key_face(n, f, closed); key_face(n, f + 3, expr)
        f += rnd.randint(55, 85)


def vis(objs, f0, f1):
    for o in objs:
        for fr, hide in ((0, True), (f0, False), (f1, True)):
            if fr < 0:
                continue
            o.hide_render = hide; o.hide_viewport = hide
            o.keyframe_insert("hide_render", frame=fr); o.keyframe_insert("hide_viewport", frame=fr)


def prop_objs(root_):
    return [root_] + list(root_.children_recursive)


PARK = Vector((300, 300, -50))
CAM = sc.camera
CAM.rotation_mode = 'QUATERNION'


def key_cam(f, pos, tgt, interp='LINEAR'):
    CAM.location = pos
    CAM.rotation_quaternion = (tgt - pos).to_track_quat('-Z', 'Y')
    CAM.keyframe_insert("location", frame=f); CAM.keyframe_insert("rotation_quaternion", frame=f)
    set_interp(CAM, "location", f, interp); set_interp(CAM, "rotation_quaternion", f, interp)


SUN = O.get("Sun")
WORLD_BG = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND')
LAMP = O.get("NightLamp")
if not LAMP:
    ld = bpy.data.lights.new("NightLamp", 'POINT'); ld.energy = 0; ld.color = (1.0, 0.72, 0.45); ld.shadow_soft_size = 0.4
    LAMP = O.new("NightLamp", ld); sc.collection.objects.link(LAMP)
LAMP.location = W("INT", 0, 3, 9)
LIGHTS = {"day": (4.0, (0.42, 0.66, 1.0), 1.3, 0, (50, 10, 140)), "morning": (3.0, (0.75, 0.75, 0.95), 1.1, 0, (70, 10, 120)),
          "night": (0.08, (0.02, 0.03, 0.08), 0.35, 260, (70, 10, 120))}


def key_light(f, kind):
    e, col, strength, lamp, rot = LIGHTS[kind]
    SUN.data.energy = e; SUN.data.keyframe_insert("energy", frame=f); set_interp(SUN.data, "energy", f, 'CONSTANT')
    SUN.rotation_euler = tuple(math.radians(a) for a in rot); SUN.keyframe_insert("rotation_euler", frame=f); set_interp(SUN, "rotation_euler", f, 'CONSTANT')
    WORLD_BG.inputs[0].default_value = (*col, 1); WORLD_BG.inputs[1].default_value = strength
    sc.world.node_tree.keyframe_insert('nodes["%s"].inputs[0].default_value' % WORLD_BG.name, frame=f)
    sc.world.node_tree.keyframe_insert('nodes["%s"].inputs[1].default_value' % WORLD_BG.name, frame=f)
    set_interp(sc.world.node_tree, 'nodes', f, 'CONSTANT')
    LAMP.data.energy = lamp; LAMP.data.keyframe_insert("energy", frame=f); set_interp(LAMP.data, "energy", f, 'CONSTANT')


# ---------------- actions ----------------
def act(n, kind, f0, f1, base, extra=None):
    """Key joint motion for one character between f0..f1 on top of `base` pose."""
    extra = extra or {}
    key_pose(n, f0, base)
    step = 3
    for f in range(f0 + step, f1, step):
        t = (f - f0) / FPS
        p = dict(base)
        if kind == "idle":
            s = math.sin(t * 2.2 + hash(n) % 7)
            p["RSH"] = p.get("RSH", 0) + 3 * s; p["LSH"] = p.get("LSH", 0) - 3 * s; p["NECK"] = p.get("NECK", 0) + 2 * math.sin(t * 1.3)
        elif kind == "wave":
            p["RSH"] = 155; p["RSHy"] = 0; p["RSHz"] = 0
            p["RSHy"] = 25 * math.sin(t * 9)
        elif kind == "walk":
            s = math.sin(t * 9.5)
            p["RHIP"] = 30 * s; p["LHIP"] = -30 * s; p["RSH"] = p.get("RSH", 0) - 28 * s; p["LSH"] = p.get("LSH", 0) + 28 * s
        elif kind == "shake":
            p["NECKz"] = 18 * math.sin(t * 14)
        elif kind == "nod":
            p["NECK"] = p.get("NECK", 0) + 10 * math.sin(t * 8)
        elif kind == "cry":
            p["RSH"] = 150 + 6 * math.sin(t * 16); p["LSH"] = 150 + 6 * math.sin(t * 16 + 1); p["NECK"] = -12 + 4 * math.sin(t * 16)
        elif kind == "excited":
            s = abs(math.sin(t * 8))
            p["RSH"] = 150 + 20 * s; p["LSH"] = 150 + 20 * s
        elif kind == "look":
            p["NECKz"] = 25 * math.sin(t * 2.0)
        key_pose(n, f, p)
    key_pose(n, f1 - 1, base if kind not in ("wave", "excited") else dict(base, RSH=155), 'CONSTANT')


def hop(n, f0, f1, loc, yaw, height=0.05, rate=9.0):
    for f in range(f0, f1, 2):
        t = (f - f0) / FPS
        key_root(n, f, loc + Vector((0, 0, abs(math.sin(t * rate)) * height)), yaw, 'BEZIER')
    key_root(n, f1 - 1, loc, yaw, 'CONSTANT')


# ---------------- shot table ----------------
T = [0.00, 2.94, 4.22, 8.24, 9.96, 11.62, 12.62, 14.56, 16.68, 19.00, 20.36, 22.98, 24.00, 25.36, 26.68, 28.00, 29.32,
     32.34, 33.98, 35.56, 37.58, 39.52, 40.74, 43.90, 44.96, 47.36, 48.78, 51.34, 54.42, 57.62, 59.52, 62.42, 66.06,
     67.00, 70.34, 72.82, 74.52, 75.96, 78.16, 81.98, 83.38, 84.26, 86.2]
FR = [int(round(t * FPS)) + 1 for t in T]
sc.frame_start = 1; sc.frame_end = FR[-1]

C = lambda r, g, b: (r, g, b)
FACE_MATS = {k[9:]: m for k, m in ((m.name, m) for m in bpy.data.materials) if k.startswith("MAT_FACE_")}


def face_plate(name, parent, loc, size, expr, rot=(math.radians(90), 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    for c in o.users_collection: c.objects.unlink(o)
    PROPS.objects.link(o); o.data.materials.append(FACE_MATS[expr]); o.parent = parent
    return o


def cam_shot(f0, f1, s, la, h, dist, tla, th, tfw=0.0, push=0.12, drift=0.0):
    p0 = W(s, la, dist, h); tg = W(s, tla, tfw, th)
    p1 = tg + (p0 - tg) * (1 - push) + SETS[s]["lat"] * drift * ST
    key_cam(f0, p0, tg, 'LINEAR'); key_cam(f1 - 1, p1, tg, 'CONSTANT')


def put(n, f0, f1, s, la, fw, face="normal", pose=None, kind="idle", look=None, walk_to=None, hop_h=0.0):
    pos = W(s, la, fw)
    if look is not None:
        d = (W(s, look[0], look[1]) - pos); d.z = 0
        yf = yaw_to(SETS[s]["fwd"]); yl = yaw_to(d) if d.length > 1e-4 else yf
        dy = (yl - yf + math.pi) % (2 * math.pi) - math.pi
        yaw = yf + 0.5 * dy
    else:
        yaw = yaw_to(SETS[s]["fwd"])
    if walk_to:
        end = W(s, walk_to[0], walk_to[1]); d = end - pos; d.z = 0; yaw = yaw_to(d) if look is None else yaw
        key_root(n, f0, pos, yaw, 'LINEAR'); key_root(n, f1 - 1, end, yaw, 'CONSTANT')
        act(n, "walk", f0, f1, pose or {})
    else:
        if hop_h:
            hop(n, f0, f1, pos, yaw, hop_h)
        else:
            key_root(n, f0, pos, yaw, 'CONSTANT')
        act(n, kind, f0, f1, pose or {})
    faces_with_blink(n, f0, f1, face)


SHOTS = {}


def shot(i):
    def deco(fn):
        SHOTS[i] = fn; return fn
    return deco


# 1  In this world, if you love a gift, you turn into it.
@shot(1)
def _(f0, f1):
    put("Leo", f0, f1, "EXT", -1.5, -6, "normal", walk_to=(-1.5, 0.5)); put("Mia", f0, f1, "EXT", 1.6, -6, "happy", walk_to=(1.6, 0.5))
    cam_shot(f0, f1, "EXT", 0, 4.2, 14, 0, 3.2, -2, push=0.25); return "day"


# 2  Not like it. Into it.  (kid opened a gift: surprised)
@shot(2)
def _(f0, f1):
    put("Kid1", f0, f1, "EXT", 0, 0, "surprised", {"RSH": 35, "LSH": 35}, "nod")
    g = gift("P2_gift", W("EXT", 1.8, 0.8), yaw_to(SETS["EXT"]["fwd"]) * 180 / math.pi, 1.5, C(90, 170, 255), C(255, 255, 255), True); vis(prop_objs(g), f0, f1)
    cam_shot(f0, f1, "EXT", 0.8, 3.2, 9, 0.8, 2.6, push=0.2); return "day"


# 3  birthday parties are so quiet / nobody smiles / nobody says wow
@shot(3)
def _(f0, f1):
    pt = party("P3_party", W("YARD", 0, 0), 90); vis(prop_objs(pt), f0, f1)
    put("Kid1", f0, f1, "YARD", -2.2, -1.8, "unsure"); put("Kid2", f0, f1, "YARD", 0, -2.0, "annoyed"); put("Kid3", f0, f1, "YARD", 2.2, -1.8, "unsure"); put("Max", f0, f1, "YARD", 3.8, 0.8, "unsure", kind="look")
    cam_shot(f0, f1, "YARD", 0, 6, 15, 0, 3.0, drift=2.0, push=0.15); return "day"


# 4  Everyone just says "It's fine."
@shot(4)
def _(f0, f1):
    put("Kid2", f0, f1, "YARD", 0, 0, "annoyed", {"RSH": 40, "LSH": 40}, "shake")
    g = gift("P4_gift", W("YARD", 0, 1.4), 90, 1.2, C(240, 120, 180), C(255, 255, 255), True); vis(prop_objs(g), f0, f1)
    cam_shot(f0, f1, "YARD", 0.4, 3.6, 6.5, 0.2, 3.0, push=0.15); return "day"


# 5  My cousin Max loved his new bike.
@shot(5)
def _(f0, f1):
    put("Max", f0, f1, "EXT", -1.8, 0, "blush", {"RSH": 30}, hop_h=0.06)
    b, plate = bike("P5_bike", W("EXT", 1.3, 0.3), 0); vis(prop_objs(b), f0, f1)
    cam_shot(f0, f1, "EXT", 0, 3.4, 11, 0, 2.6, push=0.18); return "day"


# 6  Now he is the bike.
@shot(6)
def _(f0, f1):
    b, plate = bike("P6_bike", W("EXT", 0, 0), 60)
    fp = face_plate("P6_face", b, (0, -0.63, 0.78), 0.3, "laugh")
    vis(prop_objs(b), f0, f1)
    cam_shot(f0, f1, "EXT", 0.6, 3.0, 7.5, 0, 2.2, push=0.25); return "day"


# 7  We ride him to school. He doesn't mind.
@shot(7)
def _(f0, f1):
    start, end = W("EXT", 6, 2), W("EXT", -6, 2)
    yaw = yaw_to(end - start)
    b = root("P7_bike", start, math.degrees(yaw)); bb_, plate = bike("P7_bikeinner", Vector((0, 0, 0)), 0); bb_.parent = b
    face_plate("P7_face", bb_, (0, -0.63, 0.78), 0.3, "happy")
    for f, p in ((f0, start), (f1 - 1, end)):
        b.location = p; b.keyframe_insert("location", frame=f)
    set_interp(b, "location", f0, 'LINEAR')
    vis(prop_objs(b), f0, f1)
    seat_up = Vector((0, 0, 0.36))
    key_root("Leo", f0, start + seat_up, yaw, 'LINEAR'); key_root("Leo", f1 - 1, end + seat_up, yaw, 'CONSTANT')
    act("Leo", "idle", f0, f1, {"RHIP": 70, "LHIP": 70, "RSH": 75, "LSH": 75}); faces_with_blink("Leo", f0, f1, "smile2")
    cam_shot(f0, f1, "EXT", 0, 3.8, 11, 0, 2.6, 2, push=0.0, drift=0); return "day"


# 8  Grandma loved a teapot in 1987.
@shot(8)
def _(f0, f1):
    put("Grandma", f0, f1, "EXT", -0.6, 0, "blush", {"RSH": 70}, hop_h=0.03)
    tp = teapot("P8_tea", W("EXT", -2.3, 1.2, 2.3), 90); vis(prop_objs(tp), f0, f1)
    cam_shot(f0, f1, "EXT", -1, 3.8, 7.5, -1, 3.4, push=0.2); return "day"


# 9  She's still on the shelf. She whistles when she's happy.
@shot(9)
def _(f0, f1):
    sh = shelf("P9_shelf", W("INT", -2.5, 1.0, 7.0)); tp = teapot("P9_tea", W("INT", -2.5, 1.0, 7.3), 180)
    face_plate("P9_face", tp, (0, -0.335, 0.36), 0.36, "smile2")
    hair = O[[h for h in [c.name for c in O[rig["Grandma"]["NECK"]].children] if h.startswith("Handle")][0]]
    hc = hair.copy(); PROPS.objects.link(hc); hc.parent = None
    hc.matrix_world = __import__("mathutils").Matrix.Translation(W("INT", -2.5, 1.0, 7.3) + Vector((0, 0, 0.42)) - (hair.matrix_world.translation - O[rig["Grandma"]["NECK"]].matrix_world.translation)) @ hair.matrix_world.to_3x3().to_4x4()
    steam = [ball(f"P9_steam{i}", tp, 0.03 + 0.01 * i, (0.55 + 0.05 * i, 0, 0.6 + 0.08 * i), mat("steam", (240, 240, 250), 0.9, alpha=0.5)) for i in range(4)]
    vis(prop_objs(sh) + prop_objs(tp) + [hc], f0, f1)
    p0 = W("INT", -2.5, 9, 7.6); tg = W("INT", -2.5, 1.0, 7.6)
    key_cam(f0, p0, tg); key_cam(f1 - 1, tg + (p0 - tg) * 0.8, tg, 'CONSTANT'); return "day"


# 10  And then there's me. Leo.
@shot(10)
def _(f0, f1):
    put("Leo", f0, f1, "INT", 0, 0, "normal", kind="idle")
    cam_shot(f0, f1, "INT", 0, 4.6, 6, 0, 4.4, push=0.25); return "day"


# 11  I have never liked a single gift. Not one.
@shot(11)
def _(f0, f1):
    put("Leo", f0, f1, "INT", 0, 0, "unsure", kind="shake")
    gs = [gift("P11_g1", W("INT", -2, 0.5), 15, 1.3, C(220, 50, 60)), gift("P11_g2", W("INT", 2.1, 0.7), -20, 1.6, C(90, 170, 255)), gift("P11_g3", W("INT", 1.2, 1.8), 40, 1.0, C(255, 200, 60))]
    vis(sum((prop_objs(g) for g in gs), []), f0, f1)
    cam_shot(f0, f1, "INT", 0, 4.4, 11, 0, 2.8, push=0.15); return "day"


# 12  Socks? Fine.
@shot(12)
def _(f0, f1):
    put("Leo", f0, f1, "INT", 0, 0, "unsure", {"RSH": 75})
    s = socks("P12_socks", W("INT", -0.9, 1.1, 2.4)); vis(prop_objs(s), f0, f1)
    cam_shot(f0, f1, "INT", 0, 4.4, 6.5, -0.3, 3.8, push=0.12); return "day"


# 13  A puppy? Fine.
@shot(13)
def _(f0, f1):
    put("Leo", f0, f1, "INT", -1.4, 0, "unsure")
    d, head = dog("P13_dog", W("INT", 1.2, 0.8), 210, C(200, 150, 90)); face_plate("P13_face", head, (0, -0.19, 0.07), 0.27, "happy")
    vis(prop_objs(d), f0, f1)
    cam_shot(f0, f1, "INT", 0, 3.6, 8.5, 0, 2.4, push=0.12); return "day"


# 14  A real rocket? Fine.
@shot(14)
def _(f0, f1):
    put("Leo", f0, f1, "EXT", -1.3, 0, "unsure")
    rk = rocket("P14_rocket", W("EXT", 1.6, 0), 0, 1.6); vis(prop_objs(rk), f0, f1)
    cam_shot(f0, f1, "EXT", 0, 4.0, 11, 0.2, 3.4, push=0.12); return "day"


# 15  Kids call me Stoneface.
@shot(15)
def _(f0, f1):
    put("Leo", f0, f1, "EXT", 0, 0, "annoyed")
    put("Kid1", f0, f1, "EXT", -3, 2.5, "xd", {"RSH": 90}, "nod", look=(0, 0)); put("Kid2", f0, f1, "EXT", 3, 2.3, "laugh", {"LSH": 90}, "nod", look=(0, 0))
    cam_shot(f0, f1, "EXT", 0, 4.2, 12, 0, 2.6, push=0.12); return "day"


# 16  Mom says I'm the safest kid in town.
@shot(16)
def _(f0, f1):
    put("Leo", f0, f1, "INT", 0.9, 0, "normal"); put("Mom", f0, f1, "INT", -0.9, 0.3, "smile2", {"LSH": 140}, "nod", look=(0.9, 0))
    cam_shot(f0, f1, "INT", 0, 4.6, 8, 0, 3.6, push=0.12); return "day"


# 17  Then there's my little sister, Mia. Mia loves everything.
@shot(17)
def _(f0, f1):
    put("Mia", f0, f1, "EXT", 0, 0, "happy", kind="wave", hop_h=0.05)
    cam_shot(f0, f1, "EXT", 0, 3.0, 6.5, 0, 2.4, push=0.2); return "day"


# 18  Rocks. Spoons. Air.
@shot(18)
def _(f0, f1):
    put("Mia", f0, f1, "EXT", 0, 0, "blush", {"RSH": 60, "LSH": 60}, "nod")
    rk = rock("P18_rock", W("EXT", 0, 1.2, 1.5)); sp = spoon("P18_spoon", W("EXT", 1.6, 0.6)); vis(prop_objs(rk) + prop_objs(sp), f0, f1)
    cam_shot(f0, f1, "EXT", 0.3, 3.0, 6, 0.2, 2.2, push=0.15); return "day"


# 19  So nobody gives her gifts. Ever.
@shot(19)
def _(f0, f1):
    put("Mia", f0, f1, "INT", 0, 0, "pleading")
    cam_shot(f0, f1, "INT", 0, 3.4, 5.5, 0, 3.0, push=0.2); return "day"


# 20  For her birthday, Mom wraps an empty box,
@shot(20)
def _(f0, f1):
    put("Mom", f0, f1, "INT", -1.8, 0.4, "smile2", look=(0, 0)); put("Mia", f0, f1, "INT", 0.6, 0, "laugh", {"RSH": 40, "LSH": 40}, "excited", hop_h=0.04)
    g = gift("P20_box", W("INT", 0.6, 1.3), 0, 1.3, C(255, 120, 170), C(255, 255, 255), True); vis(prop_objs(g), f0, f1)
    cam_shot(f0, f1, "INT", -0.4, 4.2, 9, -0.4, 3.0, push=0.12); return "day"


# 21  and Mia still almost turns into it.
@shot(21)
def _(f0, f1):
    put("Mom", f0, f1, "INT", -1.2, 0.4, "surprised", {"RSH": 80, "LSH": 80}, look=(0.8, 0)); put("Mia", f0, f1, "INT", 0.8, 0, "blush", {"RSH": 40, "LSH": 40})
    cam_shot(f0, f1, "INT", -0.2, 4.2, 8, -0.2, 3.2, push=0.15); return "day"


# 22  Then came Christmas morning.
@shot(22)
def _(f0, f1):
    p0 = R2B(105, 9, -262); tg = R2B(30, 12, -300)
    key_cam(f0, p0, tg); key_cam(f1 - 1, tg + (p0 - tg) * 0.85, tg, 'CONSTANT'); return "morning"


# 23  Under the tree was a box nobody bought. No name. Gold ribbon.
@shot(23)
def _(f0, f1):
    g = gift("P23_box", W("INT", -3.5, 4.0), 20, 1.5, C(200, 30, 40), C(255, 205, 60)); vis(prop_objs(g), f0, f1)
    p0 = R2B(1496.5, 6.2, 1490.5); tg = R2B(1497.5, 4.0, 1498.8)
    key_cam(f0, p0, tg); key_cam(f1 - 1, tg + (p0 - tg) * 0.7, tg, 'CONSTANT'); return "morning"


# 24  Mia got there first.
@shot(24)
def _(f0, f1):
    put("Mia", f0, f1, "INT", 2.0, -1.0, "happy", {"RSH": 30, "LSH": 30}, walk_to=(-2.4, 2.8))
    g = gift("P24_box", W("INT", -3.5, 4.0), 20, 1.5, C(200, 30, 40), C(255, 205, 60)); vis(prop_objs(g), f0, f1)
    cam_shot(f0, f1, "INT", -1.0, 4.2, 7.5, -1.5, 3.0, 1.5, push=0.1); return "morning"


# 25  Inside was a snow globe with a tiny town.
@shot(25)
def _(f0, f1):
    put("Mia", f0, f1, "INT", 0, 0, "surprised", {"RSH": 80, "LSH": 80}, "nod")
    gl = globe("P25_globe", W("INT", 0, 1.4, 1.3), 0.6); vis(prop_objs(gl), f0, f1)
    cam_shot(f0, f1, "INT", 0, 3.6, 5.5, 0, 3.0, push=0.2); return "morning"


# 26  She whispered, "I love it."
@shot(26)
def _(f0, f1):
    put("Mia", f0, f1, "INT", 0, 0, "kiss", {"RSH": 80, "LSH": 80})
    gl = globe("P26_globe", W("INT", 0, 1.4, 1.3), 0.6); vis(prop_objs(gl), f0, f1)
    cam_shot(f0, f1, "INT", 0, 3.4, 3.8, 0, 3.3, push=0.2); return "morning"


# 27  And she was gone. On the floor was a snow globe.
@shot(27)
def _(f0, f1):
    gl = globe("P27_globe", W("INT", 0, 1.5), 0.9); vis(prop_objs(gl), f0, f1)
    put("Leo", f0, f1, "INT", -2.4, -1.2, "surprised", {"RSH": 30, "LSH": 30}, look=(0, 1.5)); put("Mom", f0, f1, "INT", 0.3, -2.0, "surprised", {"RSH": 160, "LSH": 160}, look=(0, 1.5)); put("Dad", f0, f1, "INT", 2.6, -1.0, "surprised", look=(0, 1.5))
    cam_shot(f0, f1, "INT", 0, 3.0, 8.5, 0, 2.2, 0.5, push=0.15); return "morning"


# 28  With a tiny Mia inside, pressing her hands on the glass.
@shot(28)
def _(f0, f1):
    base = W("INT", 0, 1.5)
    gl = globe("P28_globe", base, 1.6)
    mini = root("P28_mini", base + Vector((0, -0.05, 1.6 * 0.3 * 1.05)), 0)
    mini.scale = (0.32,) * 3
    mia_root = O[rig["Mia"]["ROOT"]]
    for o in [mia_root] + list(mia_root.children_recursive):
        if o.type == 'MESH':
            c = o.copy(); PROPS.objects.link(c); c.parent = None
            rel = mia_root.matrix_world.inverted() @ o.matrix_world
            c.parent = mini; c.matrix_parent_inverse.identity(); c.matrix_basis = rel
    vis(prop_objs(gl) + prop_objs(mini), f0, f1)
    # Mia herself is parked; her face material still drives the mini copy
    key_root("Mia", f0, PARK, 0); faces_with_blink("Mia", f0, f1, "cry")
    cam_shot(f0, f1, "INT", 0, 3.4, 6.5, 0, 3.0, 1.5, push=0.3); return "morning"


# 29  There's only one way back. Someone has to love you more than you loved the gift.
@shot(29)
def _(f0, f1):
    gl = globe("P29_globe", W("INT", 0.8, 1.8), 0.9); vis(prop_objs(gl), f0, f1)
    put("Leo", f0, f1, "INT", -1.2, 0, "worried", {"NECK": -15}, look=(0.8, 1.8))
    cam_shot(f0, f1, "INT", -0.6, 4.0, 7, -0.4, 3.4, push=0.15); return "morning"


# 30  Mom hugged the globe. Nothing.
@shot(30)
def _(f0, f1):
    put("Mom", f0, f1, "INT", 0, 0, "sob", {"RSH": 70, "LSH": 70}, "nod")
    gl = globe("P30_globe", W("INT", 0, 1.3, 1.6), 0.7); vis(prop_objs(gl), f0, f1)
    cam_shot(f0, f1, "INT", 0, 4.4, 6, 0, 3.8, push=0.15); return "morning"


# 31  Dad cried on it. Nothing. Mia loved that globe too much.
@shot(31)
def _(f0, f1):
    put("Dad", f0, f1, "INT", 0, 0, "cry", kind="cry")
    cam_shot(f0, f1, "INT", 0, 4.6, 5.5, 0, 4.2, push=0.15); return "morning"


# 32  And then I understood. Eleven years, and I never loved anything. Not once.
@shot(32)
def _(f0, f1):
    put("Leo", f0, f1, "INT", 0, 0, "surprised")
    cam_shot(f0, f1, "INT", 0, 4.7, 5.0, 0, 4.5, push=0.35); return "morning"


# 33  I saved it all up.
@shot(33)
def _(f0, f1):
    put("Leo", f0, f1, "INT", 0, 0, "angry", {"RSH": 20, "LSH": 20})
    cam_shot(f0, f1, "INT", 0.4, 4.7, 4.0, 0, 4.5, push=0.2); return "morning"


# 34  I picked up the globe, and I said it. "Mia, you're the best thing I ever got."
@shot(34)
def _(f0, f1):
    put("Leo", f0, f1, "INT", 0, 0, "blush", {"RSH": 95, "LSH": 95}, "nod")
    gl = globe("P34_globe", W("INT", 0, 1.6, 2.1), 0.8); vis(prop_objs(gl), f0, f1)
    cam_shot(f0, f1, "INT", 0, 4.2, 6.5, 0, 4.2, push=0.2); return "morning"


# 35  The glass cracked. Snow went everywhere.
@shot(35)
def _(f0, f1):
    put("Leo", f0, f1, "INT", 0, 0, "surprised", {"RSH": 95, "LSH": 95})
    gl = globe("P35_globe", W("INT", 0, 1.6, 2.1), 0.8, cracked=True)
    sb = snowburst("P35_snow", W("INT", 0, 1.3, 5.5), 1.1, 160)
    sb.scale = (0.2,) * 3
    sb.keyframe_insert("scale", frame=f0); sb.scale = (1.4,) * 3; sb.keyframe_insert("scale", frame=f1 - 1)
    vis(prop_objs(gl) + prop_objs(sb), f0, f1)
    cam_shot(f0, f1, "INT", 0, 4.4, 7, 0, 4.4, push=0.05); return "morning"


# 36  And Mia was standing right in front of me.
@shot(36)
def _(f0, f1):
    put("Mia", f0, f1, "INT", 0, 1.0, "happy", {"RSH": 150, "LSH": 150}, "excited"); put("Leo", f0, f1, "INT", -1.8, -0.5, "surprised", look=(0, 1.0))
    sb = snowburst("P36_snow", W("INT", 0, 1.0, 3.5), 1.4, 180, seed=3)
    for f, z in ((f0, 0.0), (f1 - 1, -0.5)):
        sb.location.z = W("INT", 0, 1.0, 3.5).z + z; sb.keyframe_insert("location", frame=f)
    vis(prop_objs(sb), f0, f1)
    cam_shot(f0, f1, "INT", -0.4, 4.0, 8.5, -0.4, 3.2, push=0.15); return "morning"


# 37  She hugged me so hard.
@shot(37)
def _(f0, f1):
    put("Leo", f0, f1, "INT", -0.7, 0, "laugh", {"RSH": 70, "LSH": 70}, look=(1, 0)); put("Mia", f0, f1, "INT", 0.7, 0, "blush", {"RSH": 90, "LSH": 90}, look=(-1, 0), hop_h=0.03)
    cam_shot(f0, f1, "INT", 0, 4.0, 6.5, 0, 3.4, push=0.2); return "morning"


# 38  And for the first time in my life, I smiled.
@shot(38)
def _(f0, f1):
    put("Leo", f0, f1, "INT", 0, 0, "blush")
    cam_shot(f0, f1, "INT", 0, 4.7, 4.6, 0, 4.5, push=0.3); return "morning"


# 39  That night, Mia gave me a gift. A tiny wooden dog she made herself.
@shot(39)
def _(f0, f1):
    put("Leo", f0, f1, "INT", -1.0, 0, "surprised", look=(1, 0)); put("Mia", f0, f1, "INT", 1.0, 0, "happy", {"RSH": 80, "LSH": 80}, look=(-1, 0))
    d, head = dog("P39_dog", W("INT", 0.15, 0.3, 2.55), -90, C(170, 120, 70), True, 0.35); vis(prop_objs(d), f0, f1)
    cam_shot(f0, f1, "INT", 0, 4.0, 7.5, 0, 3.4, push=0.15); return "night"


# 40  I opened it. I looked at it.
@shot(40)
def _(f0, f1):
    put("Leo", f0, f1, "INT", 0, 0, "smile2", {"RSH": 80, "LSH": 80}, "nod")
    d, head = dog("P40_dog", W("INT", 0, 1.2, 3.0), 180, C(170, 120, 70), True, 0.35); vis(prop_objs(d), f0, f1)
    cam_shot(f0, f1, "INT", 0, 4.4, 5.5, 0, 4.0, push=0.2); return "night"


# 41  I loved it.
@shot(41)
def _(f0, f1):
    put("Leo", f0, f1, "INT", 0, 0, "laugh")
    cam_shot(f0, f1, "INT", 0, 4.7, 4.2, 0, 4.5, push=0.25); return "night"


# 42  Woof.
@shot(42)
def _(f0, f1):
    put("Mia", f0, f1, "INT", 0.9, 0, "blush", {"RSH": 60, "LSH": 60}, look=(-0.6, 0.8), hop_h=0.03)
    d, head = dog("P42_dog", W("INT", -0.6, 0.8), 180, C(170, 120, 70), True, 1.15)
    face_plate("P42_face", head, (0, -0.19, 0.07), 0.27, "happy")
    vis(prop_objs(d), f0, f1)
    cam_shot(f0, f1, "INT", 0, 3.4, 7, 0, 2.6, push=0.2); return "night"


def build():
    # clear previous animation + props
    for o in list(PROPS.objects):
        O.remove(o, do_unlink=True)
    for n in rig:
        for k in ("ROOT", "HIP", "NECK", "RSH", "LSH", "RHIP", "LHIP"):
            O[rig[n][k]].animation_data_clear()
        m = bpy.data.materials[f"{n}_HeadMat2"]
        if m.node_tree.animation_data: m.node_tree.animation_data_clear()
    for b in (CAM, SUN, SUN.data, LAMP.data, sc.world.node_tree):
        b.animation_data_clear()
    log = []
    for i in range(1, 43):
        f0, f1 = FR[i - 1], FR[i]
        for n in rig:           # park everyone at shot start
            key_root(n, f0, PARK, 0)
            key_pose(n, f0, {}, 'CONSTANT')
        try:
            kind = SHOTS[i](f0, f1)
            key_light(f0, kind)
            log.append(f"{i}:ok")
        except Exception as e:  # keep going, report
            import traceback
            log.append(f"{i}:ERR {e} {traceback.format_exc().splitlines()[-2]}")
    return log


LOG = build()
print(LOG)
