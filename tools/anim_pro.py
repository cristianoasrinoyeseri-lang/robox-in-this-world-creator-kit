"""ROBOX IN THIS WORLD — PRO animation layer for the IK cast (exec AFTER ikrig.py). Film-quality motion instead of the old
swinging-stick walk:

  walk_pro(n, f0, pts, speed, style)   foot-PLANTED IK locomotion along a path (no foot sliding): stance foot glued to
                                       the floor in world space, swing arcs with easing, hips bob / sway / twist, chest
                                       counter-twist, arms counter-swing with follow-through lag, accel + decel, smooth
                                       turning. style: walk | run | sneak | scared | limp | tired
  idle_pro(n, f0, f1, mood)            breathing, weight shifts, small head looks, feet planted (calm | scared | tired | alert)
  turn_pro(n, f0, f1, look_at)         turn on the spot with stepping feet (no ice-skating spin)
  ease_key(idb, path, f, value, ...)   graph-editor keys: easing SINE/QUAD/CUBIC/EXPO/BACK(overshoot)/BOUNCE/ELASTIC, in|out|inout
  anticipate(n, f, pose_a, pose_b)     anticipation -> action -> overshoot -> settle on key_pose dicts (12 principles)
  graph_polish(n)                      auto-clamped Bezier everywhere + spacing check report (no flat linear holds)
Principles used: timing & spacing, slow-in/slow-out, arcs, anticipation, follow-through & overlapping action,
secondary action (breath, head), solid drawing (no sliding, no interpenetration). See guide('animation')."""
import math
import random

import bpy
from mathutils import Euler, Vector

STYLES = {   # stride m, cadence-free; duty = stance share; lift m; bob m; lean deg; arm swing deg; elbow deg; sway deg; twist deg; drop m
    "walk":   dict(stride=0.52, duty=0.62, lift=0.09, bob=0.018, lean=2,  arm=22, elbow=10, sway=1.2, twist=4,  drop=0.0,  speed=1.2),
    "run":    dict(stride=1.05, duty=0.36, lift=0.22, bob=0.035, lean=10, arm=50, elbow=80, sway=1.0, twist=8,  drop=0.04, speed=3.4),
    "sneak":  dict(stride=0.40, duty=0.70, lift=0.07, bob=0.012, lean=12, arm=10, elbow=55, sway=1.0, twist=3,  drop=0.10, speed=0.7),
    "scared": dict(stride=0.46, duty=0.62, lift=0.08, bob=0.015, lean=7,  arm=12, elbow=60, sway=1.2, twist=3,  drop=0.04, speed=1.0),
    "tired":  dict(stride=0.42, duty=0.66, lift=0.06, bob=0.022, lean=7,  arm=10, elbow=8,  sway=2.2, twist=3,  drop=0.02, speed=0.8),
    "limp":   dict(stride=0.42, duty=0.66, lift=0.07, bob=0.03,  lean=5,  arm=14, elbow=14, sway=3.5, twist=4,  drop=0.02, speed=0.8),
}
FOOT_Z = 0.058          # ankle height of the IK feet (same as plant_feet)
HALF_W = 0.16           # half distance between the feet = hip width (blocky Roblox legs are wide: narrower = legs cross)


def _ss(u):             # smootherstep 0..1 (ease in/out with zero acceleration at the ends)
    u = max(0.0, min(1.0, u)); return u * u * u * (u * (6 * u - 15) + 10)


def _dirs(yaw):
    fwd = Vector((math.sin(yaw), -math.cos(yaw), 0.0)); right = fwd.cross(Vector((0, 0, 1)))
    return fwd, right


def _to_char(p, root, yaw):
    fwd, right = _dirs(yaw); d = Vector(p) - Vector(root)
    return (d.dot(right), d.dot(fwd), d.z)


class _Path:
    def __init__(self, pts):
        self.p = [Vector(x) for x in pts]; self.cum = [0.0]
        for a, b in zip(self.p, self.p[1:]): self.cum.append(self.cum[-1] + (Vector((b.x, b.y, 0)) - Vector((a.x, a.y, 0))).length)
        self.L = self.cum[-1]

    def at(self, s):
        s = max(0.0, min(self.L, s))
        for i in range(len(self.p) - 1):
            if s <= self.cum[i + 1] or i == len(self.p) - 2:
                seg = max(1e-6, self.cum[i + 1] - self.cum[i]); u = (s - self.cum[i]) / seg
                return self.p[i].lerp(self.p[i + 1], max(0.0, min(1.0, u)))
        return self.p[-1]

    def tangent(self, s, look=0.35):
        a, b = self.at(max(0.0, s - look)), self.at(min(self.L, s + look)); d = Vector((b.x - a.x, b.y - a.y, 0))
        return d.normalized() if d.length > 1e-6 else Vector((0, 1, 0))


def _unwrap(prev, a):
    while a - prev > math.pi: a -= 2 * math.pi
    while a - prev < -math.pi: a += 2 * math.pi
    return a


def walk_pro(n, f0, pts, speed=None, style="walk", accel=0.45, decel=0.5, arms=True, look=None, ground_fn=None):
    """Walk/run n along the world points pts (z = floor height) starting at frame f0. Returns the frame it stops.
    The stance foot is glued to the floor in WORLD space (converted into the moving character frame every frame), so
    feet never slide; the swing foot travels on an eased arc to its next footprint."""
    st = dict(STYLES[style]); v = speed or st["speed"]
    path = _Path(pts); L = path.L
    if L < 0.05: return f0
    # --- time -> arc length with acceleration and deceleration (trapezoid speed profile)
    ta, td = accel * (v / 1.25) ** 0.5, decel * (v / 1.25) ** 0.5
    da, dd = v * ta / 2, v * td / 2
    if da + dd > L: k = L / (da + dd); ta *= k ** 0.5; td *= k ** 0.5; v *= k ** 0.5; da, dd = v * ta / 2, v * td / 2
    tc = (L - da - dd) / v; T = ta + tc + td
    def s_at(t):
        if t <= 0: return 0.0
        if t < ta: return 0.5 * v / ta * t * t
        if t < ta + tc: return da + v * (t - ta)
        if t < T: u = t - ta - tc; return L - 0.5 * v / td * (td - u) ** 2
        return L
    nf = int(math.ceil(T * 24)) + 1
    # --- footprints: alternate feet every half stride; first and last steps shortened so the feet start/end side by side
    stride = st["stride"] * (0.75 + 0.25 * min(1.0, v / st["speed"])); half = stride / 2
    marks = [0.0]
    while marks[-1] + half < L - 0.05: marks.append(marks[-1] + half)
    marks.append(L)
    prints = []    # (arc, side)
    for i, m in enumerate(marks): prints.append((m, "R" if i % 2 == 0 else "L"))
    prints.append((L, "L" if prints[-1][1] == "R" else "R"))       # the other foot closes next to it
    by_side = {"R": [m for m, s_ in prints if s_ == "R"], "L": [m for m, s_ in prints if s_ == "L"]}
    if 0.0 not in by_side["L"]: by_side["L"].insert(0, 0.0)          # both feet start planted at the start
    def foot_world(side, arc):
        p = path.at(arc); tng = path.tangent(arc); rgt = tng.cross(Vector((0, 0, 1)))
        w = p + rgt * (HALF_W if side == "R" else -HALF_W)
        z = ground_fn(w.x, w.y) if ground_fn else p.z
        return Vector((w.x, w.y, z + FOOT_Z))
    duty = st["duty"]; share = stride * duty / 2          # stance = duty of the stride, swing = the rest
    swings = {}
    for side, ps in by_side.items():
        iv, last_land = [], -1.0
        for pa, pb in zip(ps, ps[1:]):
            if pb - pa < 1e-4: continue
            lift, land = pa + share, pb - share
            if land - lift < 0.35 * (pb - pa): lift, land = pa + 0.2 * (pb - pa), pb - 0.2 * (pb - pa)   # short first/last step
            lift = max(lift, last_land + 0.01); iv.append((lift, land, pa, pb)); last_land = land
        swings[side] = (ps, iv)
    rnd = random.Random(hash(n) % 1000)
    yaw_prev = None; R = O[f"{n}_ROOT"]
    for k in range(nf + 1):
        f = f0 + k; t = k / 24.0; s = s_at(t)
        base = path.at(s); tng = path.tangent(s); yaw = math.atan2(tng.x, -tng.y)
        yaw = yaw if yaw_prev is None else _unwrap(yaw_prev, yaw)
        if yaw_prev is not None: yaw = yaw_prev + (yaw - yaw_prev) * 0.35       # body turns smoothly into new directions
        yaw_prev = yaw
        vel = (s_at(t + 1 / 24) - s) * 24; g = min(1.0, vel / max(0.01, v))        # gait strength (0 at rest)
        # phase of the gait from the arc length (2 steps per stride)
        ph = (s / stride) * 2 * math.pi
        bob = st["bob"] * g * (0.5 - 0.5 * math.cos(2 * ph))                          # lowest at contact, highest mid-stance
        if style == "run": bob = st["bob"] * g * (0.5 + 0.5 * math.cos(2 * ph))
        root = Vector((base.x, base.y, base.z))
        key_root(n, f, root, yaw, "LINEAR")
        # --- feet
        for side in ("R", "L"):
            ps, iv = swings[side]; w = None; planted = ps[0]
            for lift, land, pa, pb in iv:
                if s < lift: break
                if s < land:
                    u = (s - lift) / max(1e-6, land - lift)
                    e = _ss((u - 0.14) / 0.72)                 # the foot LIFTS first, then travels, then sets DOWN vertically
                    w = foot_world(side, pa).lerp(foot_world(side, pb), e)
                    w.z += st["lift"] * max(g, 0.45) * math.sin(math.pi * u) ** 0.9
                    if style == "limp" and side == "R": w.z -= st["lift"] * 0.4 * math.sin(math.pi * u)
                    break
                planted = pb
            if w is None: w = foot_world(side, planted)
            ik_foot(n, side, f, _to_char(w, root, yaw), "LINEAR")
        # --- hips / chest / arms / head  (arms lag the hips by 3 frames = follow-through)
        swing = math.sin(ph)                             # + : right foot forward
        lag = math.sin(((s_at(max(0, t - 3 / 24)) / stride) * 2 * math.pi))
        sway = st["sway"] * g * math.sin(ph) * (1.6 if style == "limp" and swing > 0 else 1.0)
        twist = st["twist"] * g * swing
        lean = st["lean"] * (0.4 + 0.6 * g)
        key_pose(n, f, {"RSH": -st["arm"] * g * lag + (10 if style in ("scared", "sneak") else 0),
                        "LSH": st["arm"] * g * lag + (10 if style in ("scared", "sneak") else 0),
                        "RELB": st["elbow"] + 6 * g * max(0, lag), "LELB": st["elbow"] + 6 * g * max(0, -lag),
                        "RSHz": -4 if style == "run" else 0, "LSHz": 4 if style == "run" else 0,
                        "NECK": -lean * 0.5 + 1.2 * math.sin(2 * ph + 0.6) * g - (6 if style == "tired" else 0)}, "LINEAR")
        body(n, f, drop=st["drop"] * g + bob, lean=lean, twist=twist, side=sway, interp="LINEAR")
        ut = _arm(n).pose.bones["Uppertorso"]                     # chest counter-twist (keeps the head steady)
        ut.rotation_quaternion = _local_rot(ut, Euler((-math.radians(lean * 0.3), 0, -math.radians(twist * 1.3)), "XYZ").to_quaternion())
        _kpb(ut, f, "LINEAR", ("rotation_quaternion",))
    return f0 + nf


def idle_pro(n, f0, f1, mood="calm", seed=0):
    """Alive standing: breathing in the chest/shoulders, slow weight shifts every 3-6 s (hips over one foot), feet planted,
    small head looks, arms hanging with a little motion. mood: calm | scared | tired | alert."""
    rnd = random.Random(seed + hash(n) % 997)
    m = {"calm": (4, 2.0, 0.015, 8), "scared": (8, 3.2, 0.03, 25), "tired": (3, 1.5, 0.02, 14), "alert": (6, 2.6, 0.01, 18)}[mood]
    breath_deg, breath_hz, shift_m, elbow = m
    root, yaw = O[f"{n}_ROOT"].location.copy(), O[f"{n}_ROOT"].rotation_euler.z
    plant_feet(n, f0, HALF_W, 0.0, "BEZIER")          # same footprint walk_pro ends with (no snap)
    shifts = []; f = f0
    while f < f1: shifts.append((f, rnd.choice((-1, 1)))); f += rnd.randint(72, 140)
    looks = []; f = f0 + rnd.randint(30, 80)
    while f < f1: looks.append((f, rnd.uniform(-25, 25), rnd.uniform(-6, 8))); f += rnd.randint(60, 150)
    for f in range(f0, f1 + 1, 3):
        t = (f - f0) / 24.0
        br = math.sin(2 * math.pi * breath_hz / 6.0 * t)
        sh = 0.0
        for fs, sd in shifts:
            if f >= fs: sh = sd * _ss((f - fs) / 24.0)
        hy, hp = 0.0, 0.0
        for fl, y, p in looks:
            if f >= fl: u = _ss((f - fl) / 10.0); hy, hp = hy + (y - hy) * u, hp + (p - hp) * u
        key_pose(n, f, {"RSH": 3 + breath_deg * 0.4 * br, "LSH": 3 + breath_deg * 0.4 * br, "RELB": elbow, "LELB": elbow,
                        "NECK": hp - (8 if mood == "tired" else 0) + 0.8 * br}, "BEZIER")
        body(n, f, drop=0.01 + 0.006 * br + (0.03 if mood == "scared" else 0), lean=2 + (6 if mood in ("scared", "tired") else 0),
             side=3.0 * sh, fwd=0.0, interp="BEZIER")
        lt = _arm(n).pose.bones["Lowertorso"]; lt.location.x += shift_m * sh / IK_SCALE; _kpb(lt, f, "BEZIER", ("location",))
        head_look(n, f, hp, yaw=hy, interp="BEZIER")
    return f1


def turn_pro(n, f0, f1, look_at):
    """Turn on the spot towards look_at with small stepping feet (2-3 steps) instead of spinning on ice."""
    r = O[f"{n}_ROOT"]; p = r.location.copy(); y0 = r.rotation_euler.z
    y1 = _unwrap(y0, math.atan2((Vector(look_at) - p).x, -(Vector(look_at) - p).y))
    steps = max(2, int(abs(y1 - y0) / math.radians(45)) + 1)
    for k in range(steps + 1):
        f = int(f0 + (f1 - f0) * k / steps); y = y0 + (y1 - y0) * _ss(k / steps)
        key_root(n, f, p, y, "BEZIER")
        side = "R" if k % 2 else "L"
        if 0 < k:
            fm = int(f - (f1 - f0) / steps * 0.5)
            ik_foot(n, side, fm, (0.14 if side == "R" else -0.14, 0.02, FOOT_Z + 0.07), "BEZIER")
        plant_feet(n, f, HALF_W, 0.0, "BEZIER")
        body(n, f, drop=0.03, lean=3, twist=math.degrees(y1 - y) * 0.3, interp="BEZIER")


# ------------------------------------------------------------------ graph-editor tools
def ease_key(idb, path, f, value=None, kind="SINE", ease="EASE_IN_OUT", index=-1, back=1.4):
    """Key `path` at f (optionally set value first) with a graph-editor easing curve INTO this key:
    kind: BEZIER | SINE | QUAD | CUBIC | QUART | QUINT | EXPO | CIRC | BACK (overshoot) | BOUNCE | ELASTIC | LINEAR | CONSTANT
    ease: EASE_IN | EASE_OUT | EASE_IN_OUT | AUTO."""
    if value is not None:
        if index >= 0:
            arr = idb.path_resolve(path); arr[index] = value
        else:
            head, _, attr = path.rpartition(".")
            setattr(idb.path_resolve(head) if head else idb, attr, value)
    idb.keyframe_insert(path, frame=f, index=index)
    for fc in all_fcurves(idb):
        if fc.data_path != path or (index >= 0 and fc.array_index != index): continue
        prev = None
        for kp in sorted(fc.keyframe_points, key=lambda k: k.co.x):
            if abs(kp.co.x - f) < 0.01 and prev is not None:
                prev.interpolation = kind
                if kind not in ("BEZIER", "LINEAR", "CONSTANT"): prev.easing = ease
                if kind == "BACK": prev.back = back
            prev = kp


def anticipate(n, f, pose_a, pose_b, lead=6, follow=8, amount=0.35):
    """The 12-principles beat: from pose_a, wind up the opposite way (anticipation, `lead` frames before f), hit pose_b at
    f, overshoot past it, settle `follow` frames later. Poses are key_pose dicts (degrees)."""
    keys = set(pose_a) | set(pose_b)
    wind = {k: pose_a.get(k, 0) - (pose_b.get(k, 0) - pose_a.get(k, 0)) * amount for k in keys}
    over = {k: pose_b.get(k, 0) + (pose_b.get(k, 0) - pose_a.get(k, 0)) * amount * 0.5 for k in keys}
    key_pose(n, f - lead - 4, pose_a, "BEZIER"); key_pose(n, f - lead, wind, "BEZIER")
    key_pose(n, f, pose_b, "BEZIER"); key_pose(n, f + follow // 2, over, "BEZIER"); key_pose(n, f + follow, pose_b, "BEZIER")


def graph_polish(n=None):
    """Auto-clamped Bezier handles on every non-CONSTANT key of the cast (no overshoot, no linear corners), and a short
    report of curves whose keys are all equal (dead holds -> add idle_pro) for n (or everyone animated)."""
    dead = []; cnt = 0
    for o in bpy.data.objects:
        if n and not (o.name.startswith((f"IK_{n}", f"{n}_ROOT"))): continue
        for fc in all_fcurves(o):
            ks = fc.keyframe_points
            if len(ks) > 3 and max(k.co.y for k in ks) - min(k.co.y for k in ks) < 1e-5: dead.append(f"{o.name}:{fc.data_path}")
            for k in ks:
                if k.interpolation == "BEZIER":
                    k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"; cnt += 1
            fc.update()
    print(f"graph_polish: {cnt} keys auto-clamped; dead holds: {len(dead)}")
    return dead


# ------------------------------------------------------------------ ACTING: gestures with anticipation / overshoot / offsets
# every gesture: body leads, arms +2 f, head +3 f; wind-up before, overshoot after, settle; hands by IK where they touch.
def _arms(n, f, r, l, interp="BEZIER"):
    """r / l = (right, fwd, up) IK hand targets in the character frame, or None for FK hanging arms."""
    for side, p in (("R", r), ("L", l)):
        if p is None: fk_limb(n, side, "arm", f)
        else: ik_hand(n, side, f, p, interp)


def gesture(n, f, kind, dur=None, strength=1.0):
    """Acting beats on IK cast avatar n starting at frame f. Returns the end frame. kind:
    talk | point | shrug | wave | nod | headshake | hands_head | cover_mouth | cry | hug | push | flinch | look_around |
    pickup | sit | stand_up | stumble_fall | get_up | think | arms_crossed | facepalm | celebrate"""
    k = strength; e = f
    if kind == "talk":                     # 2-4 beat gestures, palms up, with head nods on the beats
        dur = dur or 48; beats = max(2, dur // 14)
        for i in range(beats):
            fb = f + i * dur // beats; up = 1.0 + 0.06 * (i % 2)
            _arms(n, fb, (0.22, 0.30 * k, up), (-0.20, 0.24 * k, up - 0.05) if i % 2 else None)
            head_look(n, fb + 3, 6 * k if i % 2 else -2, yaw=4 * (-1) ** i)
            body(n, fb, lean=3, twist=4 * (-1) ** i)
        e = f + dur; _arms(n, e, None, None); head_look(n, e + 3, 0)
    elif kind == "point":                  # anticipation (pull back), fast extend, overshoot, hold, release
        _arms(n, f, (0.30, -0.05, 0.95), None); body(n, f, twist=-6)
        _arms(n, f + 6, (0.18, 0.40, 1.28), None); body(n, f + 6, lean=4, twist=10); head_look(n, f + 8, -4, yaw=6)
        _arms(n, f + 9, (0.18, 0.44, 1.31), None); _arms(n, f + 14, (0.18, 0.41, 1.28), None)
        e = f + (dur or 40); _arms(n, e, None, None); body(n, e); head_look(n, e + 3, 0)
    elif kind == "shrug":
        key_pose(n, f, {}); key_pose(n, f + 6, {"RSH": 20, "LSH": 20, "RSHy": -30, "LSHy": 30, "RELB": 80, "LELB": 80, "NECKz": 10})
        head_look(n, f + 8, 4, roll=10); e = f + (dur or 30); key_pose(n, e, {}); head_look(n, e + 3, 0)
    elif kind == "wave":
        for i in range(4):
            _arms(n, f + 4 + i * 6, (0.30 + 0.07 * (-1) ** i, 0.10, 1.48), None)
        head_look(n, f + 3, -4, roll=6); e = f + (dur or 34); _arms(n, e, None, None); head_look(n, e + 3, 0)
    elif kind in ("nod", "headshake"):
        for i in range(3):
            if kind == "nod": head_look(n, f + i * 6, 12 * k); head_look(n, f + i * 6 + 3, -3)
            else: head_look(n, f + i * 6, 0, yaw=16 * k); head_look(n, f + i * 6 + 3, 0, yaw=-16 * k)
        e = f + 20; head_look(n, e, 0)
    elif kind == "hands_head":             # horror: both hands to the head, knees soften
        body(n, f, drop=0.0); body(n, f + 5, drop=0.05, lean=-6)
        _arms(n, f + 6, (0.22, 0.10, 1.48), (-0.22, 0.10, 1.48)); head_look(n, f + 8, -8)
        e = f + (dur or 48); body(n, e, drop=0.04, lean=4); head_look(n, e, 10)
    elif kind == "cover_mouth":
        _arms(n, f + 5, (0.05, 0.22, 1.36), None); _arms(n, f + 7, (0.04, 0.20, 1.37), (-0.12, 0.18, 1.22))
        head_look(n, f + 6, -6); body(n, f + 4, lean=-4); e = f + (dur or 40)
    elif kind == "cry":                    # hands to the face, shoulders shake in small irregular sobs
        _arms(n, f + 6, (0.08, 0.20, 1.38), (-0.08, 0.20, 1.38)); body(n, f + 6, drop=0.03, lean=14)
        dur = dur or 72
        for i in range(dur // 8):
            body(n, f + 8 + i * 8, drop=0.03 + 0.012 * (i % 2), lean=14 + 2 * (i % 2)); head_look(n, f + 9 + i * 8, 16 + 3 * (i % 2))
        e = f + dur
    elif kind == "hug":
        _arms(n, f + 8, (0.20, 0.38, 1.12), (-0.20, 0.38, 1.12)); body(n, f + 6, lean=8, fwd=0.08)
        _arms(n, f + 12, (0.05, 0.34, 1.10), (-0.05, 0.34, 1.10)); e = f + (dur or 48)
    elif kind == "push":                   # wind back, explosive both-hands push, overshoot
        _arms(n, f, (0.20, 0.10, 1.10), (-0.20, 0.10, 1.10)); body(n, f, lean=-6, fwd=-0.05)
        _arms(n, f + 4, (0.18, 0.46, 1.15), (-0.18, 0.46, 1.15)); body(n, f + 4, lean=16, fwd=0.12)
        _arms(n, f + 7, (0.18, 0.48, 1.15), (-0.18, 0.48, 1.15)); body(n, f + 12, lean=6); e = f + (dur or 24)
    elif kind == "flinch":                 # 3 f snap away, overshoot, slow settle (scare / hit reaction)
        body(n, f, lean=0); body(n, f + 3, drop=0.06, lean=-14, twist=-10 * k)
        _arms(n, f + 3, (0.16, 0.22, 1.30), (-0.16, 0.20, 1.26)); head_look(n, f + 3, -14, yaw=-12)
        body(n, f + 6, drop=0.05, lean=-10, twist=-7 * k); e = f + (dur or 26); body(n, e, drop=0.03, lean=-4)
    elif kind == "look_around":
        for i, (y, p_) in enumerate(((-55, 0), (50, -4), (-20, 6), (0, 0))):
            head_look(n, f + 6 + i * 16, p_, yaw=y); body(n, f + 4 + i * 16, twist=y * 0.25)
        e = f + (dur or 70)
    elif kind == "pickup":                 # bend + reach to the floor + stand (hand by IK)
        crouch(n, f + 10, 0.32); _arms(n, f + 12, (0.18, 0.40, 0.25), None); head_look(n, f + 10, 20)
        _arms(n, f + 20, (0.18, 0.40, 0.24), None); body(n, f + 30, drop=0.0); _arms(n, f + 32, (0.20, 0.28, 0.95), None)
        head_look(n, f + 32, 0); e = f + (dur or 40)
    elif kind == "sit":                    # sit down onto a seat ~0.45 m high (place a chair behind!)
        plant_feet(n, f, HALF_W, 0.10); body(n, f + 6, drop=0.05, lean=14)
        body(n, f + 18, drop=0.33, lean=10, fwd=-0.12); body(n, f + 24, drop=0.35, lean=2, fwd=-0.16)
        _arms(n, f + 22, (0.25, 0.18, 0.65), (-0.25, 0.18, 0.65)); e = f + (dur or 30)
    elif kind == "stand_up":
        body(n, f, drop=0.35, lean=2, fwd=-0.16); body(n, f + 6, drop=0.30, lean=24, fwd=-0.02)
        body(n, f + 18, drop=0.02, lean=6); body(n, f + 24, drop=0.0, lean=2); _arms(n, f + 16, None, None); e = f + (dur or 26)
    elif kind == "stumble_fall":           # trip: lean, catch step, knees, hands down (lands on knees + hands)
        body(n, f + 4, lean=22, fwd=0.10); ik_foot(n, "R", f + 8, (HALF_W, 0.40, FOOT_Z + 0.1)); ik_foot(n, "R", f + 11, (HALF_W, 0.45, FOOT_Z))
        body(n, f + 14, drop=0.32, lean=40, fwd=0.20); _arms(n, f + 14, (0.25, 0.55, 0.15), (-0.25, 0.55, 0.15))
        body(n, f + 18, drop=0.36, lean=44, fwd=0.22); head_look(n, f + 18, -10); e = f + (dur or 28)
    elif kind == "get_up":
        body(n, f, drop=0.36, lean=44, fwd=0.22); body(n, f + 10, drop=0.30, lean=30, fwd=0.10)
        plant_feet(n, f + 12, HALF_W, 0.15); body(n, f + 24, drop=0.04, lean=8); _arms(n, f + 18, None, None)
        body(n, f + 32, drop=0.0, lean=2); head_look(n, f + 30, 0); e = f + (dur or 34)
    elif kind == "think":
        _arms(n, f + 8, (0.06, 0.20, 1.30), (-0.05, 0.18, 1.02)); head_look(n, f + 10, -6, yaw=10, roll=6); e = f + (dur or 48)
    elif kind == "arms_crossed":
        _arms(n, f + 8, (-0.12, 0.20, 1.08), (0.12, 0.18, 1.06)); body(n, f + 6, lean=-3); head_look(n, f + 9, -4, roll=-4); e = f + (dur or 48)
    elif kind == "facepalm":
        _arms(n, f + 6, (0.05, 0.20, 1.40), None); head_look(n, f + 9, 16); body(n, f + 6, lean=8); e = f + (dur or 36)
    elif kind == "celebrate":
        crouch(n, f + 4, 0.10); _arms(n, f + 4, (0.25, 0.15, 1.00), (-0.25, 0.15, 1.00))
        body(n, f + 8, drop=-0.02, lean=-6); _arms(n, f + 9, (0.30, 0.10, 1.62), (-0.30, 0.10, 1.62))
        _arms(n, f + 13, (0.32, 0.08, 1.58), (-0.32, 0.08, 1.58)); head_look(n, f + 9, -14); e = f + (dur or 30)
    else:
        raise ValueError(f"unknown gesture {kind}")
    return e


print("anim_pro loaded")
