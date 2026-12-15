"""Video 03 'The Scariest Shadow In School' - exec inside Blender (video03.blend)."""
import math
import random

import bpy
from mathutils import Vector

exec(open(r"C:\RoboxKit\tools\v03_base.py", encoding="utf-8").read())
rnd = random.Random(33)
JAKE3, KID = "Avatar24", "Avatar22"
LEO3, MOM3 = LEO, MOM
CROWD3 = [f"Avatar{i:02d}" for i in (1, 2, 3, 5, 7, 9, 10, 11, 12, 14, 15, 16, 17, 18, 19, 20, 13, 25, 26, 30, 4)]
for n in ALL:
    O[f"{n}_ROOT"].scale = (1, 1, 1)
    O[f"{n}_ROOT"].animation_data_clear() if False else None

# ---------- looks for this video (sun from the east behind the shops: shadows run toward the park/camera) ----------
LOOKS["v3_eve"] = (11, 112, 3.6, (1.0, 0.7, 0.42), 0.7, -0.45)
LOOKS["v3_morn"] = (16, 118, 3.8, (1.0, 0.9, 0.75), 0.8, -0.55)
SKYTINT["v3_eve"] = ((1.0, 0.75, 0.52), 0.85)
SKYTINT["v3_morn"] = ((1.0, 0.97, 0.92), 0.95)

# ---------- comic props ----------
for o in list(O):
    if o.name.startswith("V3_"):
        bpy.data.objects.remove(o)
cov = bpy.data.images.get("comic_cover.png") or bpy.data.images.load(r"C:\RoboxKit\assets\props\comic_cover.png")
cm = bpy.data.materials.get("V3_comic") or bpy.data.materials.new("V3_comic"); cm.use_nodes = True
cb = next(n for n in cm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
ct = cm.node_tree.nodes.get("CoverTex") or cm.node_tree.nodes.new("ShaderNodeTexImage"); ct.name = "CoverTex"; ct.image = cov
cm.node_tree.links.new(ct.outputs[0], cb.inputs["Base Color"]); cb.inputs["Roughness"].default_value = 0.6


def make_comic(name):
    bpy.ops.mesh.primitive_plane_add(size=1)
    o = bpy.context.active_object; o.name = name
    for c in o.users_collection: c.objects.unlink(o)
    bpy.data.collections["PROPS"].objects.link(o)
    o.scale = (0.26, 0.36, 1); o.data.materials.append(cm)
    return o


COMIC = make_comic("V3_comic_src")
COMIC.location = (0, 0, -300); COMIC.hide_render = True
PAGES = []
pcols = [(1, 0.85, 0.25), (0.95, 0.35, 0.3), (0.35, 0.6, 1), (1, 1, 1), (0.5, 0.9, 0.5), (1, 0.6, 0.85)]
for i, c in enumerate(pcols):
    bpy.ops.mesh.primitive_plane_add(size=1)
    pg = bpy.context.active_object; pg.name = f"V3_page{i}"
    for cc in pg.users_collection: cc.objects.unlink(pg)
    bpy.data.collections["PROPS"].objects.link(pg)
    pg.scale = (0.2, 0.28, 1)
    m = bpy.data.materials.get(f"V3_pagemat{i}") or bpy.data.materials.new(f"V3_pagemat{i}"); m.use_nodes = True
    next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*c, 1)
    pg.data.materials.append(m if i else cm); PAGES.append(pg)
HIDE = Vector((-1900, 80, -80))


def park_props(f, keep=()):
    for o in PAGES + [TED, BUS, PIZ]:
        if o not in keep:
            place(o, f, HIDE)


COMIC_N = [0]


def hold_comic(n, f0, f1=None, side="R"):
    """A comic copy in avatar n's hand, visible f0..f1 (parented to the shoulder joint, so it follows the arm)."""
    f1 = f1 or FR[[i for i, f in enumerate(FR) if f > f0][0]]
    COMIC_N[0] += 1
    c = COMIC.copy(); c.name = f"V3_comic_{COMIC_N[0]}"; c.animation_data_clear()
    bpy.data.collections["PROPS"].objects.link(c)
    j = O[f"{n}_{side}SH"]
    c.parent = j; c.matrix_parent_inverse.identity()
    c.location = (0, -0.12, -0.5); c.rotation_euler = (math.radians(-65), 0, math.radians(180)); c.scale = (0.26, 0.36, 1)
    for fr, hide in ((0, True), (f0, False), (f1, True)):
        c.hide_render = hide; c.hide_viewport = hide
        c.keyframe_insert("hide_render", frame=fr); c.keyframe_insert("hide_viewport", frame=fr)
    return c


# ---------- timing ----------
TS = [0.00, 2.86, 4.76, 7.70, 11.30, 14.96, 17.24, 20.22, 22.40, 26.04, 28.70, 32.26, 35.02, 37.98, 39.22, 41.52,
      44.24, 46.94, 48.14, 50.70]
FR = [F(t) for t in TS]
sc.frame_start = 1; sc.frame_end = FR[-1] - 1
shot = lambda i: (FR[i], FR[i + 1])


def park3(f, keep):
    park_all(f, keep)
    park_props(f, [k for k in keep if not isinstance(k, str)])


def gp(x, y):
    return Vector((x, y, ground(x, y, 30.0)))


def shad(key, owner, f0, f1, length=1.7, scale=1.0, d=None, at=None):
    p = at or O[f"{owner}_ROOT"].location
    return put_shadow(key, owner, f0, f1, length=length, scale=scale, d=d, z=ground(p.x, p.y, 3.0) + 0.012)


def real_shadows(f0, names, on=False):
    for n in names: no_real_shadow(n, not on)


# every character in this video casts a fake shadow instead of a real one
for n in ALL: no_real_shadow(n, True)

PARKW = 4.0   # walking lane on the park edge (grass), sidewalk at x=4.9

# ===== S0  establishing: everyone's true shadow =====
f0, f1 = shot(0)
walk = CROWD3[:6]
park3(f0, walk)
key_look(f0, "v3_eve"); lights_for(f0, {})
sils = ["crown", "wings", "jake_plain", "dino", "mom_cape", "leo_plain"]
for k, n in enumerate(walk):
    y0 = -7.0 + k * 1.6
    x = PARKW + (0.9 if k % 2 else 0.0)
    walk_path(n, f0, f1, gp(x, y0), gp(x, y0 + (1.4 if k % 2 == 0 else -1.4)), amp=0.8)
    faces(n, f0, f1, rnd.choice(["normal", "smile2", "happy"]))
    shad(sils[k], n, f0, f1, at=gp(x, y0))
cam_move(f0, f1, gp(-1.6, -6.5) + Vector((0, 0, 2.7)), gp(4.2, -2.0) + Vector((0, 0, 0.2)),
         gp(-1.1, -5.6) + Vector((0, 0, 2.4)), gp(4.2, -1.6) + Vector((0, 0, 0.3)), 24)

# ===== S1  not what you look like =====
f0, f1 = shot(1)
TOUGH = "Avatar08"
park3(f0, [TOUGH])
P1 = gp(PARKW + 0.4, -2.0)
key_root(TOUGH, f0, P1, yaw_to(Vector((-1, -0.2, 0)))); act(TOUGH, "idle", f0, f1); faces(TOUGH, f0, f1, "annoyed", False)
shad("wings", TOUGH, f0, f1, at=P1)
cam_move(f0, f1, P1 + Vector((-2.4, -0.3, 1.45)), P1 + Vector((0, 0, 1.3)), P1 + Vector((-2.0, -0.6, 2.4)), P1 + Vector((-1.2, -0.4, 0.0)), 30)

# ===== S2  Mom's cape =====
f0, f1 = shot(2)
park3(f0, [MOM3])
P2 = gp(PARKW + 0.9, -4.0)
walk_path(MOM3, f0, f1, P2, P2 + Vector((0, 2.2, 0)), amp=0.8); faces(MOM3, f0, f1, "smile2")
shad("mom_cape", MOM3, f0, f1, at=P2)
cam_move(f0, f1, P2 + Vector((-2.2, -1.7, 3.3)), P2 + Vector((-1.0, 0.0, 0.2)), P2 + Vector((-2.2, -0.6, 3.1)), P2 + Vector((-1.0, 1.2, 0.2)), 26)

# ===== S3  neighbour's dinosaur =====
f0, f1 = shot(3)
park3(f0, [KID])
P3 = gp(2.0, -1.0)
O[f"{KID}_ROOT"].scale = (0.72, 0.72, 0.72); O[f"{KID}_ROOT"].keyframe_insert("scale", frame=f0)
for f in range(f0, f1, 2):
    t = (f - f0) / FPS
    key_root(KID, f, P3 + Vector((0, 0, abs(math.sin(t * 7)) * 0.12)), yaw_to(Vector((-1, -0.3, 0))), "BEZIER")
act(KID, "excited" if False else "wave", f0, f1); faces(KID, f0, f1, "xd", False)
shad("dino", KID, f0, f1, length=1.15, scale=1.05, at=P3)
cam_move(f0, f1, P3 + Vector((-2.3, -1.4, 1.6)), P3 + Vector((-0.6, -0.3, 0.3)), P3 + Vector((-2.0, -0.9, 1.4)), P3 + Vector((-0.6, -0.3, 0.3)), 26)
k1 = FR[4]
O[f"{KID}_ROOT"].scale = (1, 1, 1); O[f"{KID}_ROOT"].keyframe_insert("scale", frame=k1)
for fc in all_fcurves(O[f"{KID}_ROOT"]):
    if fc.data_path == "scale":
        for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"

# ===== S4  mine: holding a pencil =====
f0, f1 = shot(4)
park3(f0, [LEO3])
P4 = gp(PARKW + 0.2, -3.0)
key_root(LEO3, f0, P4, yaw_to(Vector((-1, 0.1, 0)))); act(LEO3, "idle", f0, f1, {"RSH": 55}); faces(LEO3, f0, f1, "smile2")
hold_comic(LEO3, f0)
shad("leo_pencil", LEO3, f0, f1, at=P4)
cam_move(f0, f1, P4 + Vector((-2.2, -1.2, 1.4)), P4 + Vector((0, 0, 1.1)), P4 + Vector((-2.6, -1.6, 2.6)), P4 + Vector((-1.3, -0.5, 0.0)), 30)

# ===== S5  Jake, the biggest bully =====
f0, f1 = shot(5)
others = CROWD3[6:10]
park3(f0, [JAKE3] + others)
key_look(f0, "v3_eve")
walk_path(JAKE3, f0, f1, gp(PARKW + 0.9, -6.5), gp(PARKW + 0.9, -3.6), amp=0.7); faces(JAKE3, f0, f1, "angry", False)
shad("monster", JAKE3, f0, f1, length=1.3, at=gp(PARKW + 0.9, -6.5))
for k, n in enumerate(others):
    a = gp(PARKW + 0.6 + (0.3 if k % 2 else -0.3), -2.6 + k * 0.7)
    walk_path(n, f0, f1, a, a + Vector((-2.2 if k % 2 == 0 else 1.2, 0.3, 0)), amp=1.2); faces(n, f0, f1, "worried", False)
    shad("leo_plain" if k % 2 else "jake_plain", n, f0, f1, at=a)
cam_move(f0, f1, gp(PARKW + 0.2, 2.8) + Vector((0, 0, 1.6)), gp(PARKW + 0.9, -4.6) + Vector((0, 0, 0.8)),
         gp(PARKW + 0.2, 2.2) + Vector((0, 0, 1.6)), gp(PARKW + 0.9, -3.8) + Vector((0, 0, 0.8)), 30)

# ===== S6  huge shadow with claws =====
f0, f1 = shot(6)
park3(f0, [JAKE3])
P6 = gp(PARKW + 0.9, -3.6)
key_root(JAKE3, f0, P6, yaw_to(Vector((-1, 0.2, 0)))); act(JAKE3, "idle", f0, f1); faces(JAKE3, f0, f1, "angry", False)
shad("monster", JAKE3, f0, f1, length=1.45, at=P6)
cen6 = P6 + sun_dir(f0) * 2.3
cam_move(f0, f1, cen6 + Vector((1.2, 3.0, 4.4)), cen6 + Vector((0.3, 0, 0)), cen6 + Vector((1.4, 3.4, 5.0)), cen6 + Vector((0.3, 0, 0)), 20)

# ===== S7  nobody walked near him =====
f0, f1 = shot(7)
others = CROWD3[10:15]
park3(f0, [JAKE3] + others)
walk_path(JAKE3, f0, f1, P6, P6 + Vector((0, 2.0, 0)), amp=0.7); faces(JAKE3, f0, f1, "annoyed", False)
shad("monster", JAKE3, f0, f1, length=1.3, at=P6)
for k, n in enumerate(others):
    a = gp(PARKW - 1.2 - (k % 2) * 0.6, -4.5 + k * 1.3)
    b = a + Vector((0, 1.6 if k % 2 else -1.6, 0))
    walk_path(n, f0, f1, a, b, amp=1.1); faces(n, f0, f1, "unsure", False)
    for f in (f0 + 4, f1 - 2):
        key_pose(n, f, {"NECKz": -40 if b.y > a.y else 40}, "BEZIER")
    shad(rnd.choice(["leo_plain", "jake_plain", "crown"]), n, f0, f1, at=a)
cam_move(f0, f1, P6 + Vector((-5.2, 0.6, 3.2)), P6 + Vector((-1.2, 0.6, 0.0)), P6 + Vector((-4.8, 1.5, 3.0)), P6 + Vector((-1.2, 1.5, 0.0)), 24)

# ===== S8  pushed me down in class, comics everywhere =====
CL3 = Vector((301.0, -1.6, 0.0))
f0, f1 = shot(8)
park3(f0, [LEO3, JAKE3] + PAGES)
key_look(f0, "class"); lights_for(f0, {"class_top": 260})
LP3 = CL3 + Vector((0, -0.6, 0)); JP3 = CL3 + Vector((0, 0.45, 0))
key_root(JAKE3, f0, JP3, yaw_to(LP3 - JP3)); faces(JAKE3, f0, f1, "rage", False)
key_pose(JAKE3, f0, {}, "BEZIER"); key_pose(JAKE3, f0 + 8, {"RSH": 80, "LSH": 80}, "BEZIER"); key_pose(JAKE3, f0 + 16, {"RSH": 50, "LSH": 50}, "BEZIER"); key_pose(JAKE3, f1 - 1, {}, "CONSTANT")
fp = f0 + 9
key_root(LEO3, f0, LP3, yaw_to(JP3 - LP3), "CONSTANT"); key_pose(LEO3, f0, {"RSH": 40, "LSH": 40}, "CONSTANT")
key_root(LEO3, fp, LP3, yaw_to(JP3 - LP3), "BEZIER")
key_root(LEO3, fp + 8, LP3 + Vector((0, -0.25, 0.05)), yaw_to(JP3 - LP3), "CONSTANT", pitch=math.radians(-78))
key_pose(LEO3, fp, {"RSH": 40, "LSH": 40}, "BEZIER"); key_pose(LEO3, fp + 8, {"RSH": 150, "LSH": 150}, "CONSTANT")
faces(LEO3, f0, fp, "normal", False); key_face(LEO3, fp, "surprised")
for i, pg in enumerate(PAGES):
    a = LP3 + Vector((0, 0, 0.9)); ang = i * 1.05
    b = LP3 + Vector((math.cos(ang) * (0.7 + 0.15 * i), -0.3 + math.sin(ang) * 0.8, 0.005 + i * 0.002))
    place(pg, f0, Vector((0, 0, -80)))
    place(pg, fp + 2, a, (0, 0, ang), "BEZIER")
    mid = (a + b) / 2 + Vector((0, 0, 0.6))
    place(pg, fp + 9, mid, (math.radians(140), 0.4, ang + 1.5), "BEZIER")
    place(pg, fp + 18 + i, b, (0, 0, ang + 2.5), "CONSTANT")
cam_move(f0, f1, CL3 + Vector((1.9, -1.4, 1.35)), CL3 + Vector((0, -0.1, 0.8)), CL3 + Vector((1.7, -1.6, 1.25)), CL3 + Vector((0, -0.3, 0.5)), 26)

# ===== S9  I looked at his shadow =====
f0, f1 = shot(9)
park3(f0, [LEO3, JAKE3] + PAGES)
for i, pg in enumerate(PAGES):
    ang = i * 1.05
    place(pg, f0, LP3 + Vector((math.cos(ang) * (0.7 + 0.15 * i), -0.3 + math.sin(ang) * 0.8, 0.005 + i * 0.002)), (0, 0, ang + 2.5))
key_root(LEO3, f0, LP3 + Vector((0, -0.25, 0.05)), yaw_to(JP3 - LP3), pitch=math.radians(-62))
key_pose(LEO3, f0, {"RSH": 160, "LSH": 160, "NECK": 15}, "CONSTANT"); faces(LEO3, f0, f1, "worried", False)
key_root(JAKE3, f0, JP3, yaw_to(LP3 - JP3)); act(JAKE3, "idle", f0, f1); faces(JAKE3, f0, f1, "angry", False)
DCL = (LP3 - JP3).normalized(); DCL.z = 0
shad("monster", JAKE3, f0, f1, length=1.0, scale=0.9, d=DCL, at=JP3)
cam_move(f0, f1, LP3 + Vector((-0.25, -1.7, 1.7)), JP3 + Vector((0, -0.5, 0.25)), LP3 + Vector((-0.2, -1.45, 1.6)), JP3 + Vector((0, -0.55, 0.2)), 24)

# ===== S10  it was a little kid covering his ears =====
f0, f1 = shot(10)
park3(f0, [JAKE3] + PAGES)
for i, pg in enumerate(PAGES):
    ang = i * 1.05
    place(pg, f0, LP3 + Vector((math.cos(ang) * (0.7 + 0.15 * i), -0.3 + math.sin(ang) * 0.8, 0.005 + i * 0.002)), (0, 0, ang + 2.5))
key_root(JAKE3, f0, JP3, yaw_to(LP3 - JP3)); act(JAKE3, "idle", f0, f1); faces(JAKE3, f0, f1, "unsure", False)
fs = F(29.3)
mon = shad("monster", JAKE3, f0, fs + 6, length=1.0, scale=0.9, d=DCL, at=JP3)
kid = shad("kid", JAKE3, fs, f1, length=1.0, scale=1.0, d=DCL, at=JP3)
for k in range(6):   # flicker between monster and kid
    f = fs + k
    for o, vis in ((mon, k % 2 == 1), (kid, k % 2 == 0 or k == 5)):
        o.hide_render = not vis; o.keyframe_insert("hide_render", frame=f)
mon.hide_render = True; mon.keyframe_insert("hide_render", frame=fs + 6)
kid.hide_render = False; kid.keyframe_insert("hide_render", frame=fs + 6)
cam_move(f0, f1, JP3 + DCL * 2.2 + Vector((0.35, 0, 2.6)), JP3 + DCL * 0.9, JP3 + DCL * 1.6 + Vector((0.25, 0, 1.7)), JP3 + DCL * 0.75, 26)

# ===== S11  that night, yelling across the street =====
WINB = Vector((897.3, 0.9, 0.12))
f0, f1 = shot(11)
park3(f0, [LEO3])
key_look(f0, "night"); lights_for(f0, {"bed_moon": 260, "bed_lamp": 25, "bed_fill": 10})
key_root(LEO3, f0, WINB, yaw_to(Vector((-1, 0, 0)))); act(LEO3, "breath", f0, f1, {"NECK": -5}); faces(LEO3, f0, f1, "worried", False)
place(TAG_GLOW, f0, Vector((895.6, 1.0, 1.6)))
TAG_GLOW.data.color = (1.0, 0.45, 0.2)
lamp_keys(TAG_GLOW, [(FR[0], 0), (f0, 0)])
for k, f in enumerate(range(f0, f1, 5)):
    lamp_keys(TAG_GLOW, [(f, 60 if (k * 7) % 3 else 15)])
lamp_keys(TAG_GLOW, [(f1, 0)])
cam_move(f0, f1, WINB + Vector((2.3, -0.9, 1.35)), WINB + Vector((-0.5, 0.1, 1.2)), WINB + Vector((1.8, -0.6, 1.3)), WINB + Vector((-0.5, 0.1, 1.25)), 28)

# ===== S12  I sat next to Jake at lunch =====
OLD3 = Vector((601.7, -0.3, 0.0))
JS = OLD3 + Vector((0.0, 0.62, 0)); LS3 = OLD3 + Vector((-0.65, 0.5, 0))
f0, f1 = shot(12)
lunch = CROWD3[15:19]
park3(f0, [JAKE3, LEO3] + lunch)
key_look(f0, "day"); lights_for(f0, {"cafe_fill": 220, "cafe_rim": 300})
key_root(JAKE3, f0, JS, yaw_to(Vector((0, -1, 0)))); act(JAKE3, "idle", f0, f1, {"NECK": 15}); faces(JAKE3, f0, f1, "annoyed", False)
walk_path(LEO3, f0, f0 + 40, OLD3 + Vector((-2.4, -1.4, 0)), LS3, amp=0.8)
key_root(LEO3, f0 + 40, LS3, yaw_to(JS - LS3)); act(LEO3, "idle", f0 + 40, f1); faces(LEO3, f0, f1, "unsure")
for k, n in enumerate(lunch):
    key_root(n, f0, Vector((598.6 + k * 1.2, 2.2 + (k % 2) * 1.4, 0)), rnd.uniform(-3, 3)); act(n, "idle", f0, f1); faces(n, f0, f1, "smile2")
cam_move(f0, f1, OLD3 + Vector((0.6, -2.6, 1.4)), OLD3 + Vector((-0.4, 0.4, 0.95)), OLD3 + Vector((0.4, -2.2, 1.35)), OLD3 + Vector((-0.3, 0.5, 1.0)), 28)

# ===== S13  "What do you want?" =====
f0, f1 = shot(13)
park3(f0, [JAKE3, LEO3])
key_root(JAKE3, f0, JS, yaw_to(LS3 - JS)); act(JAKE3, "talk", f0, f1); faces(JAKE3, f0, f1, "angry", False)
key_root(LEO3, f0, LS3, yaw_to(JS - LS3)); act(LEO3, "idle", f0, f1)
cam_move(f0, f1, (LS3 + JS) / 2 + Vector((-0.05, -0.75, 1.35)), JS + Vector((0, 0, 1.3)), (LS3 + JS) / 2 + Vector((-0.02, -0.62, 1.35)), JS + Vector((0, 0, 1.31)), 26)

# ===== S14  I gave him a comic (super hero) =====
f0, f1 = shot(14)
park3(f0, [JAKE3, LEO3])
key_root(JAKE3, f0, JS, yaw_to(LS3 - JS)); act(JAKE3, "idle", f0, f1); faces(JAKE3, f0, f1, "surprised", False)
key_root(LEO3, f0, LS3, yaw_to(JS - LS3)); key_pose(LEO3, f0, {}, "BEZIER"); key_pose(LEO3, f0 + 10, {"RSH": 75}, "CONSTANT")
faces(LEO3, f0, f1, "smile2")
hold_comic(LEO3, f0)
cam_move(f0, f1, OLD3 + Vector((-0.25, -1.7, 1.3)), (LS3 + JS) / 2 + Vector((0, 0, 1.0)), OLD3 + Vector((-0.25, -1.4, 1.25)), (LS3 + JS) / 2 + Vector((0, 0, 0.95)), 32)

# ===== S15  he just looked at it for a long time =====
f0, f1 = shot(15)
park3(f0, [JAKE3, LEO3])
key_root(LEO3, f0, LS3, yaw_to(JS - LS3)); act(LEO3, "idle", f0, f1); faces(LEO3, f0, f1, "unsure")
key_root(JAKE3, f0, JS, yaw_to(Vector((0, -1, 0)))); act(JAKE3, "breath", f0, f1, {"RSH": 62, "NECK": 30})
hold_comic(JAKE3, f0)
key_face(JAKE3, f0, "unsure"); key_face(JAKE3, F(43.0), "blush")
cam_move(f0, f1, JS + Vector((0.15, -1.7, 1.3)), JS + Vector((0, 0, 1.15)), JS + Vector((0.08, -1.1, 1.32)), JS + Vector((0, 0, 1.22)), 34)

# ===== S16  next morning: not covering its ears =====
f0, f1 = shot(16)
park3(f0, [JAKE3])
key_look(f0, "v3_morn"); lights_for(f0, {})
P16 = gp(PARKW + 0.9, -5.5)
walk_path(JAKE3, f0, f1, P16, P16 + Vector((0, 2.4, 0)), amp=0.8); faces(JAKE3, f0, f1, "smile2")
shad("jake_plain", JAKE3, f0, f1, at=P16)
cam_move(f0, f1, P16 + Vector((-2.2, 4.6, 2.3)), P16 + Vector((-0.8, 0.9, 0.3)), P16 + Vector((-2.0, 4.6, 2.2)), P16 + Vector((-0.8, 1.8, 0.3)), 26)

# ===== S17  it was holding a comic =====
f0, f1 = shot(17)
park3(f0, [JAKE3])
P17 = P16 + Vector((0, 2.4, 0))
key_root(JAKE3, f0, P17, yaw_to(Vector((-1, 0.1, 0)))); act(JAKE3, "idle", f0, f1, {"RSH": 25, "RSHy": 0}); faces(JAKE3, f0, f1, "happy")
hold_comic(JAKE3, f0)
shad("jake_comic", JAKE3, f0, f1, at=P17)
cam_move(f0, f1, P17 + Vector((-3.3, 1.4, 2.6)), P17 + Vector((-0.9, -0.3, 0.4)), P17 + Vector((-3.0, 1.2, 2.4)), P17 + Vector((-0.9, -0.3, 0.45)), 26)

# ===== S18  and mine was holding his hand =====
f0, f1 = shot(18)
park3(f0, [JAKE3, LEO3])
A18 = gp(PARKW + 0.6, -4.0)
walk_path(LEO3, f0, f1, A18, A18 + Vector((0, 2.6, 0)), amp=0.75); faces(LEO3, f0, f1, "happy")
walk_path(JAKE3, f0, f1, A18 + Vector((0.75, 0, 0)), A18 + Vector((0.75, 2.6, 0)), amp=0.75); faces(JAKE3, f0, f1, "smile2")
hold_comic(JAKE3, f0, side="L")
dd = sun_dir(f0)
shad("leo_hand", LEO3, f0, f1, d=dd, at=A18)
shad("jake_hand", JAKE3, f0, f1, d=dd, at=A18)
cam_move(f0, f1, A18 + Vector((-3.0, 4.6, 1.9)), A18 + Vector((-0.6, 0.9, 0.5)), A18 + Vector((-3.8, 5.2, 3.8)), A18 + Vector((-1.0, 2.0, 0.1)), 26)
print("v03 frames", sc.frame_start, sc.frame_end, "shots", len(FR) - 1)
