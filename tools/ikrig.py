"""ROBOX IN THIS WORLD — IK cast animation API (Starter Blocky Rig). exec() AFTER v03_base.py + v04_realism.py.

All positions are in METRES relative to the character's ROOT, in the character's own frame:
    (right, forward, up)   e.g. (0.15, 0.45, 1.2) = in front of the right shoulder at head height.
key_root / key_face / park_all / walk_path / act keep working. key_pose(n, f, {...}) now drives the rig bones:
    RSH/LSH/RHIP/LHIP/NECK/HIP (+ "y"/"z" variants, same meaning as before)  and NEW: RELB/LELB (elbow bend),
    RKNEE/LKNEE (knee bend), CHEST (upper-body lean), CHESTz (twist). All in degrees, X positive = forward.
IK (hands/feet glued to a point, elbows/knees bend by themselves). Reach: wrist <= ~0.38 m from the shoulder
(shoulders at (+-0.45, 0, 1.05)), foot <= ~0.55 m from the hip (+-0.15, 0, 0.6). Call ik_prepare(n) once per avatar (build does it):
    ik_hand(n, "R", f, (right, fwd, up))    ik_foot(n, "L", f, (right, fwd, up))    fk_limb(n, "R", "arm", f)
    body(n, f, drop=0.25, lean=10, twist=0, side=0)   -> lower the hips (crouch/duck) while IK feet stay planted
    punch(n, f, side="R", reach=0.55, height=1.15), kick(n, f, side="R"), guard(n, f), crouch(n, f, depth)
"""
import math

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

IK_SCALE = 0.3
_RZ = Quaternion((0, 0, 1), math.pi)          # rig is turned 180 deg under ROOT
_FK = {"RSH": "Upperarm.R", "LSH": "Upperarm.L", "RHIP": "Upperleg.R", "LHIP": "Upperleg.L", "NECK": "Head",
       "HIP": "Lowertorso", "CHEST": "Uppertorso", "RELB": "Lowerarm.R", "LELB": "Lowerarm.L", "RKNEE": "Lowerleg.R", "LKNEE": "Lowerleg.L"}
_SET = {("R", "arm"): "Arm Settings.R", ("L", "arm"): "Arm Settings.L", ("R", "leg"): "Leg Settings.R", ("L", "leg"): "Leg Settings.L"}
_IKB = {("R", "arm"): "IkArm.R", ("L", "arm"): "IkArm.L", ("R", "leg"): "IkFeet.R", ("L", "leg"): "IkFeet.L"}
_R6_JOINTS = ("RSH", "LSH", "RHIP", "LHIP", "NECK", "HIP")


def is_ik(n):
    return O.get(f"IK_{n}") is not None


def _arm(n):
    return O[f"IK_{n}"]


def _rig_point(p):
    """character-frame metres (right, fwd, up) -> rig armature space (rig units)."""
    r, fw, up = p
    return Vector((r, fw, up)) / IK_SCALE


def _kpb(pb, f, interp, what=("location", "rotation_quaternion")):
    for w in what:
        pb.keyframe_insert(w, frame=f)
    arm = pb.id_data
    for fc in all_fcurves(arm):
        if fc.data_path.startswith(f'pose.bones["{pb.name}"].'):
            for kp in fc.keyframe_points:
                if abs(kp.co.x - f) < 0.01: kp.interpolation = interp


def _local_rot(pb, q_rig):
    """rotation given in rig armature space around the bone head -> pose-bone local quaternion (parents at rest)."""
    # pose = rest @ basis  ->  basis = rest^-1 @ q @ rest  (for a child it acts in the parent's posed frame: elbow after shoulder)
    r = pb.bone.matrix_local.to_quaternion()
    return r.inverted() @ q_rig @ r


def _old_euler_to_rig(x, y, z):
    """old R6 joint angles (deg, X+ = forward, same as key_pose before) -> rotation in rig space."""
    q_root = Euler((-math.radians(x), math.radians(y), math.radians(z)), "XYZ").to_quaternion()
    return _RZ.inverted() @ q_root @ _RZ


_LOW = {("R", "arm"): "Lowerarm.R", ("L", "arm"): "Lowerarm.L", ("R", "leg"): "Lowerleg.R", ("L", "leg"): "Lowerleg.L"}


def ik_prepare(n):
    """The rig's IK/FK drivers don't evaluate in background renders: drop them, the IK influence is keyed directly."""
    arm = _arm(n)
    if arm.animation_data:
        for d in list(arm.animation_data.drivers):
            if d.data_path.endswith('constraints["IK"].influence'):
                arm.animation_data.drivers.remove(d)
    for b in _LOW.values():
        arm.pose.bones[b].constraints["IK"].influence = 0.0
    # the old R6 body parts must NEVER render again (video 03 keyed their visibility: two heads = two skin tones + wrong face)
    for part in ("Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg", "Head"):
        o = O.get(f"{n}_{part}")
        if o:
            o.animation_data_clear(); o.hide_render = True; o.hide_viewport = True
    # every re-run starts from a clean rig (the R6 cleanup in v02 does not know the armature)
    if arm.animation_data: arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
    # the old R6 joint empties ride on the rig's bones, so props parented to them (comic, sword, phone...) follow the hand
    root = O[f"{n}_ROOT"]
    bpy.context.view_layer.update()
    for j, bone in (("RSH", "Hand.R"), ("LSH", "Hand.L"), ("NECK", "Head"), ("HIP", "Uppertorso")):
        e = O.get(f"{n}_{j}")
        if not e: continue
        if "r6_rest" not in e:                      # first time: remember where the joint sits relative to ROOT
            rel = root.matrix_world.inverted() @ e.matrix_world
            e["r6_rest"] = [v for row in rel for v in row]
        rest = Matrix([e["r6_rest"][i:i + 4] for i in range(0, 16, 4)])
        e.animation_data_clear()
        e.parent = arm; e.parent_type = "BONE"; e.parent_bone = bone
        bpy.context.view_layer.update()
        e.matrix_world = root.matrix_world @ rest


def _set_switch(n, side, limb, f, value):
    arm = _arm(n)
    c = arm.pose.bones[_LOW[(side, limb)]].constraints["IK"]
    path = f'pose.bones["{_LOW[(side, limb)]}"].constraints["IK"].influence'
    fc = next((x for x in all_fcurves(arm) if x.data_path == path), None)
    if fc and len(fc.keyframe_points):
        prev = fc.evaluate(f - 3)
        if abs(prev - value) > 1e-3 and not any(abs(k.co.x - (f - 3)) < 0.01 for k in fc.keyframe_points):
            k = fc.keyframe_points.insert(f - 3, prev); k.interpolation = "LINEAR"      # blend IK<->FK over 3 frames (no snap)
    c.influence = float(value)
    arm.keyframe_insert(path, frame=f)
    for fc in all_fcurves(arm):
        if fc.data_path == path:
            for kp in fc.keyframe_points:
                if abs(kp.co.x - f) < 0.01: kp.interpolation = "CONSTANT"


_key_pose_r6 = key_pose


def key_pose(n, f, pose, interp="BEZIER"):
    if not is_ik(n):
        return _key_pose_r6(n, f, pose, interp)
    pbs = _arm(n).pose.bones
    for j, bone in _FK.items():
        pb = pbs[bone]; pb.rotation_mode = "QUATERNION"
        x, y, z = pose.get(j, 0), pose.get(j + "y", 0), pose.get(j + "z", 0)
        if j in ("RELB", "LELB"): x = abs(x)        # elbows only bend one way: forearm comes forward/up
        if j in ("RKNEE", "LKNEE"): x = -abs(x)     # knees only bend one way: shin goes back
        pb.rotation_quaternion = _local_rot(pb, _old_euler_to_rig(x, y, z)) if (x or y or z) else Quaternion()
        if j == "HIP": pb.location = Vector(pose.get("HIPloc", (0, 0, 0))) / IK_SCALE
        _kpb(pb, f, interp, ("rotation_quaternion", "location") if j == "HIP" else ("rotation_quaternion",))


def ik_hand(n, side, f, pos, interp="BEZIER"):
    """Glue the hand to pos=(right, fwd, up) metres from ROOT (character frame). Elbow bends by itself."""
    _set_switch(n, side, "arm", f, 1)
    pb = _arm(n).pose.bones[_IKB[(side, "arm")]]
    pb.location = pb.bone.matrix_local.inverted() @ _rig_point(pos)
    _kpb(pb, f, interp, ("location",))


def ik_foot(n, side, f, pos, interp="BEZIER"):
    _set_switch(n, side, "leg", f, 1)
    pb = _arm(n).pose.bones[_IKB[(side, "leg")]]
    pb.location = pb.bone.matrix_local.inverted() @ _rig_point(pos)
    _kpb(pb, f, interp, ("location",))


def fk_limb(n, side, limb, f):
    _set_switch(n, side, limb, f, 0)


def rest_points(n):
    """where hands/feet are in the rest pose (character frame metres) — handy starting points."""
    b = _arm(n).data.bones
    pt = lambda name: tuple(round(v * IK_SCALE, 3) for v in b[name].head_local)
    return {"hand_R": pt("IkArm.R"), "hand_L": pt("IkArm.L"), "foot_R": pt("IkFeet.R"), "foot_L": pt("IkFeet.L")}


def body(n, f, drop=0.0, lean=0.0, twist=0.0, side=0.0, fwd=0.0, chest=0.0, interp="BEZIER"):
    """Hips: lower by `drop` m (crouch/duck), lean forward (deg), twist (deg), side lean (deg), shift forward `fwd` m.
    With IK feet planted the knees bend; with IK hands the arms stay on target."""
    pbs = _arm(n).pose.bones
    lt = pbs["Lowertorso"]; lt.rotation_mode = "QUATERNION"
    target = lt.bone.head_local + Vector((0, fwd, -drop)) / IK_SCALE
    lt.location = lt.bone.matrix_local.inverted() @ target - lt.bone.matrix_local.inverted() @ lt.bone.head_local
    q = Euler((-math.radians(lean), math.radians(side), math.radians(twist)), "XYZ").to_quaternion()
    lt.rotation_quaternion = _local_rot(lt, q)
    _kpb(lt, f, interp)
    ut = pbs["Uppertorso"]; ut.rotation_mode = "QUATERNION"
    ut.rotation_quaternion = _local_rot(ut, Euler((-math.radians(chest), 0, 0), "XYZ").to_quaternion())
    _kpb(ut, f, interp, ("rotation_quaternion",))


def head_look(n, f, pitch=0.0, yaw=0.0, roll=0.0, interp="BEZIER"):
    """Head only: pitch + = nod down, - = snap back (hit); yaw + = look to his right."""
    pb = _arm(n).pose.bones["Head"]; pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = _local_rot(pb, _old_euler_to_rig(pitch, roll, -yaw))
    _kpb(pb, f, interp, ("rotation_quaternion",))


def plant_feet(n, f, spread=0.15, front=0.0, interp="BEZIER"):
    """IK both feet on the floor in a stance (left foot `front` m forward)."""
    ik_foot(n, "R", f, (spread, -front * 0.3, 0.058), interp)
    ik_foot(n, "L", f, (-spread, front, 0.058), interp)


def guard(n, f, interp="BEZIER"):
    """boxing guard: fists in front of the face, elbows bent, knees soft."""
    plant_feet(n, f, 0.16, 0.12, interp)
    ik_hand(n, "R", f, (0.10, 0.20, 1.10), interp); ik_hand(n, "L", f, (-0.08, 0.24, 1.14), interp)
    body(n, f, drop=0.05, lean=6, twist=-8, interp=interp)


def punch(n, f, side="R", reach=0.42, height=1.12, interp="BEZIER"):
    """straight punch: fist fully forward at `height`, body twists into it."""
    s = 1 if side == "R" else -1
    plant_feet(n, f, 0.16, 0.12, interp)
    ik_hand(n, side, f, (0.06 * s, reach, height), interp)
    ik_hand(n, "L" if side == "R" else "R", f, (-0.09 * s, 0.22, 1.12), interp)
    body(n, f, drop=0.06, lean=10, twist=18 * s, fwd=0.06, interp=interp)


def kick(n, f, side="R", height=0.6, reach=0.5, interp="BEZIER"):
    s = 1 if side == "R" else -1
    ik_foot(n, side, f, (0.12 * s, reach, height), interp)
    ik_foot(n, "L" if side == "R" else "R", f, (-0.15 * s, -0.05, 0.058), interp)
    ik_hand(n, "R", f, (0.24, 0.16, 0.98), interp); ik_hand(n, "L", f, (-0.26, 0.12, 0.95), interp)
    body(n, f, drop=0.02, lean=-14, interp=interp)


def crouch(n, f, depth=0.3, interp="BEZIER"):
    plant_feet(n, f, 0.17, 0.05, interp)
    body(n, f, drop=depth, lean=22, interp=interp)


def ik_reset(n, f, interp="CONSTANT"):
    """back to plain FK rest (arms down, legs straight) at frame f."""
    for side in ("R", "L"):
        for limb in ("arm", "leg"):
            fk_limb(n, side, limb, f)
    key_pose(n, f, {}, interp)
    body(n, f, interp=interp)


def _cast_objs(n):
    a = O.get(f"IK_{n}")
    if not a: return []
    r6 = {f"{n}_{p}" for p in ("Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg", "Head")}
    # ONLY the IK meshes + accessories: the old R6 parts hang under the rig too (via the neck/arm empties) and must stay hidden
    return [c for c in a.children_recursive if c.type in ("MESH", "META") and c.name not in r6
            and not c.name.startswith(("SIL_", "SHD_", "V3_")) and not any(c.name.startswith(x + ".") for x in r6)]


def set_visible(n, f, visible):
    """Parked avatars must not render at all (EEVEE still pays for hidden-far-away meshes: 30 avatars = +2 s per frame)."""
    for o in _cast_objs(n):
        o.hide_render = not visible; o.keyframe_insert("hide_render", frame=f)
        for fc in all_fcurves(o):
            if fc.data_path == "hide_render":
                for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"


_park_all_r6 = park_all


def park_all(f, keep):
    _park_all_r6(f, keep)
    for n in ALL + [x for x in ("Hollow", "Mimic") if O.get(f"IK_{x}")]:
        if is_ik(n): set_visible(n, f, n in keep)


print("ikrig loaded")
