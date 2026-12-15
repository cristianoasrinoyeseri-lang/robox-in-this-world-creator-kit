r"""ROBOX IN THIS WORLD film kit — shared setup for every render segment of a film (one Blender run per segment / world).
A segment script starts with:   FILM = r"<kit>\work\<slug>\film"; exec(open(FILM + r"\film_common.py", encoding="utf-8").read(), globals())
Frames are GLOBAL film frames (24 fps). Segment ranges, cast and hair gains come from FILM\film.json.
Rules learned the hard way are in guide('film') (docs/FILM.md)."""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector

K = r"C:\RoboxKit"
FILM = globals().get("FILM") or os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("--python") + 1]))
CFG = json.load(open(os.path.join(FILM, "film.json"), encoding="utf-8"))
exec(open(K + r"\tools\v03_base.py", encoding="utf-8").read(), globals())
exec(open(K + r"\tools\v04_realism.py", encoding="utf-8").read(), globals())
use_face_pack("v2")
exec(open(K + r"\tools\ikrig.py", encoding="utf-8").read(), globals())
for _av in ALL: ik_prepare(_av)
exec(open(os.path.join(K, "tools", "anim_pro.py"), encoding="utf-8").read(), globals())   # walk_pro / idle_pro / turn_pro / ease_key
exec(open(K + r"\tools\backrooms.py", encoding="utf-8").read(), globals())

MIA = "Avatar03"
CAST4 = CFG.get("cast") or [LEO, MAX, JAKE, MIA]
HAIR = CFG.get("hair") or {MIA: 1.35, LEO: 0.7, MAX: 0.7, JAKE: 0.6}      # long hair (Mia) -> big sway
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODE = ARGS[0] if ARGS else "stills"            # stills | anim | save
SEGMENTS = {k: tuple(v) for k, v in CFG["segments"].items()}
RNG = random.Random(6)


def seg_range(seg):
    return SEGMENTS[seg]


def V(x, y, z=0.0): return Vector((x, y, z))


# ------------------------------------------------------------------ camera
SHOT_LIST = []      # (frame, name) for previews


def shot(f, pos, tgt, lens=35, fstop=2.8, focus=None, name=""):
    """Hard cut at frame f: camera at pos looking at tgt; DOF focused on `focus` (default tgt)."""
    pos, tgt = Vector(pos), Vector(tgt)
    key_cam(f, pos, tgt, lens, "CONSTANT")
    cam = sc.camera.data; cam.dof.use_dof = True; cam.dof.focus_object = None
    cam.dof.focus_distance = ((Vector(focus) if focus is not None else tgt) - pos).length
    cam.dof.aperture_fstop = fstop
    kf(cam, "dof.focus_distance", f, "CONSTANT"); kf(cam, "dof.aperture_fstop", f, "CONSTANT")
    SHOT_LIST.append((f, name or f"s{f}"))


def move(f0, f1, p0, t0, p1, t1, l0=35, l1=None, fstop=2.8, focus0=None, focus1=None, name="", hand=0.0):
    """Camera move inside one shot (cut at f0). hand > 0 adds hand-held wobble (metres)."""
    shot(f0, p0, t0, l0, fstop, focus0, name)
    p0, t0, p1, t1 = Vector(p0), Vector(t0), Vector(p1), Vector(t1)
    l1 = l1 or l0; cam = sc.camera.data
    step = 4 if hand else max(1, f1 - f0 - 1)
    r = random.Random(f0)
    ph = [r.uniform(0, 6.28) for _ in range(6)]
    for f in list(range(f0 + step, f1 - 1, step)) + [f1 - 1]:
        u = (f - f0) / max(1, f1 - 1 - f0); u = u * u * (3 - 2 * u) if not hand else u
        p = p0.lerp(p1, u); t = t0.lerp(t1, u)
        if hand:
            tt = f / 24.0
            p = p + Vector((math.sin(tt * 2.1 + ph[0]) * hand, math.sin(tt * 1.7 + ph[1]) * hand * 0.6, math.sin(tt * 2.6 + ph[2]) * hand * 0.8))
            t = t + Vector((math.sin(tt * 1.3 + ph[3]) * hand * 1.5, 0, math.sin(tt * 1.9 + ph[4]) * hand * 1.2))
        key_cam(f, p, t, l0 + (l1 - l0) * u, "LINEAR" if hand else "BEZIER")
        fo = Vector(focus0 if focus0 is not None else t0).lerp(Vector(focus1 if focus1 is not None else (focus0 if focus0 is not None else t1)), u)
        cam.dof.focus_distance = (fo - p).length; kf(cam, "dof.focus_distance", f, "LINEAR")


# ------------------------------------------------------------------ character-aware framing
def root_at(n, f):
    r = O[f"{n}_ROOT"]; loc = Vector(r.location); yaw = r.rotation_euler.z
    for fc in all_fcurves(r):
        if fc.data_path == "location": loc[fc.array_index] = fc.evaluate(f)
        if fc.data_path == "rotation_euler" and fc.array_index == 2: yaw = fc.evaluate(f)
    return loc, yaw


def char_frame(n, f):
    loc, yaw = root_at(n, f)
    fwd = Vector((math.sin(yaw), -math.cos(yaw), 0)).normalized()      # yaw_to(d) = atan2(d.x, -d.y)
    right = fwd.cross(Vector((0, 0, 1)))
    return loc, fwd, right


def close(f0, f1, n, side=0.55, dist=1.9, up=0.02, lens=70, fstop=2.0, look=(0, 0, 0), name="", hand=0.004):
    """Close-up that FOLLOWS avatar n: camera in front of the face, `side` m to its right (negative = left),
    `dist` m in front; keyed every 3 frames from the real root motion, light hand-held drift."""
    cam = sc.camera.data; cam.dof.use_dof = True; cam.dof.focus_object = None
    r = random.Random(f0); ph = [r.uniform(0, 6.28) for _ in range(4)]
    frames = list(range(f0, f1 - 1, 3)) + [f1 - 1]
    for i, f in enumerate(frames):
        loc, fwd, right = char_frame(n, f)
        head = loc + Vector((0, 0, 1.33))
        t = f / 24.0; wob = Vector((math.sin(t * 1.9 + ph[0]), math.sin(t * 1.4 + ph[1]), math.sin(t * 2.3 + ph[2]))) * hand
        p = head + fwd * dist + right * side + Vector((0, 0, up)) + wob
        tg = head + Vector(look)
        key_cam(f, p, tg, lens, "CONSTANT" if i == 0 else "LINEAR")
        cam.dof.focus_distance = (tg - p).length; kf(cam, "dof.focus_distance", f, "CONSTANT" if i == 0 else "LINEAR")
        if i == 0:
            cam.dof.aperture_fstop = fstop; kf(cam, "dof.aperture_fstop", f, "CONSTANT")
    SHOT_LIST.append((f0, name or f"close {n}"))


def group_center(names, f):
    ps = [root_at(n, f)[0] for n in names]
    return sum(ps, Vector()) / len(ps)


# ------------------------------------------------------------------ cast helpers
def _unexclude(name):
    def walk_(lc):
        for c in lc.children:
            if c.name == name: c.exclude = False; return True
            if walk_(c): return True
    walk_(bpy.context.view_layer.layer_collection)


def run(n, f0, f1, a, b, amp=1.75):
    walk_path(n, f0, f1, Vector(a), Vector(b), amp=amp, bob=0.05)


def walk(n, f0, f1, a, b, amp=1.0):
    walk_path(n, f0, f1, Vector(a), Vector(b), amp=amp)


def stand(n, f, loc, look_at, interp="CONSTANT"):
    key_root(n, f, Vector(loc), yaw_to(Vector(look_at) - Vector(loc)), interp)


def idle(n, f0, f1, scared=False):
    base = {"RSH": 10, "LSH": 10, "RELB": 25, "LELB": 25, "NECK": 6} if scared else {"RSH": 5, "LSH": 5, "RELB": 10, "LELB": 10}
    act(n, "idle", f0, f1, base=base)


def hide(n, f):
    set_visible(n, f, False); key_root(n, f, V(0, -400, -50), 0.0, "CONSTANT")


def show(n, f):
    set_visible(n, f, True)


def path_walk(n, f0, pts, speed=1.3, amp=1.0, run_=False):
    """Walk/run through a list of points at `speed` m/s; returns the end frame."""
    f = f0
    for a, b in zip(pts, pts[1:]):
        d = (Vector(b) - Vector(a)).length; nf = max(6, int(d / speed * 24))
        (run if run_ else walk)(n, f, f + nf, a, b, amp=1.75 if run_ else amp); f += nf
    return f


def backstep(n, f0, f1, a, b, look, amp=0.6):
    """Step backwards from a to b while still facing `look` (scared retreat)."""
    a, b = Vector(a), Vector(b); yaw = yaw_to(Vector(look) - a)
    for f in range(f0, f1, 2):
        u = (f - f0) / max(1, f1 - 1 - f0); key_root(n, f, a.lerp(b, u * u * (3 - 2 * u)), yaw, "LINEAR")
    key_root(n, f1 - 1, b, yaw, "CONSTANT")
    act(n, "walk", f0, f1, amp=amp)


def fall_down(n, f0, loc, yaw, f_land=None):
    """Collapses to the floor face down at loc."""
    f_land = f_land or f0 + 10
    l0, y0 = root_at(n, f0)
    key_root(n, f0, l0, y0, "BEZIER")
    key_root(n, f_land, Vector(loc) + Vector((0, 0, 0.12)), yaw, "CONSTANT", pitch=-1.45)
    key_pose(n, f_land, {"RSH": 160, "LSH": 150, "RELB": 10, "LELB": 20, "NECK": -20}, "CONSTANT")


# ------------------------------------------------------------------ the yellow door with its glowing doorway
def portal_door(name, loc, yaw=0.0, color=(1.0, 0.85, 0.45), strength=12.0, light=150.0):
    root = yellow_door(name, loc, yaw)
    _unexclude("BACKROOMS")
    m = mat_simple(f"FILM_portal_{name}", color, 0.5, emit=color, strength=strength)
    m.use_backface_culling = True
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    p = bpy.context.active_object; p.name = f"BRD_{name}_portal"
    for c in list(p.users_collection): c.objects.unlink(p)
    root.users_collection[0].objects.link(p)
    p.parent = root; p.location = (0, 0.03, 1.06); p.rotation_euler = (math.pi / 2, 0, 0)   # faces the front (-Y); p.scale = (0.92, 2.12, 1)
    p.data.materials.append(m); p.visible_shadow = False
    ld = bpy.data.lights.new(f"BRD_{name}_glow", "AREA"); ld.size = 0.9; ld.size_y = 2.0; ld.shape = "RECTANGLE"
    ld.energy = light; ld.color = color
    lo = bpy.data.objects.new(f"BRD_{name}_glow", ld); root.users_collection[0].objects.link(lo)
    lo.parent = root; lo.location = (0, -0.05, 1.06); lo.rotation_euler = (-math.pi / 2, 0, 0)   # shines out of the front (-Y)
    return {"root": root, "portal": p, "light": lo, "mat": m}


def portal_power(d, f, on, interp="CONSTANT"):
    """Keys the doorway glow on/off (emission + light)."""
    b = next(n for n in d["mat"].node_tree.nodes if n.type == "BSDF_PRINCIPLED"); inp = b.inputs["Emission Strength"]
    path = f'nodes["{b.name}"].inputs[{list(b.inputs).index(inp)}].default_value'
    if not hasattr(d, "get") or "_s" not in d: d["_s"] = inp.default_value; d["_l"] = d["light"].data.energy
    inp.default_value = d["_s"] if on else 0.0; kf(d["mat"].node_tree, path, f, interp)
    d["light"].data.energy = d["_l"] if on else 0.0; kf(d["light"].data, "energy", f, interp)


def door_vanish(name, f0, f1):
    r = O[f"BRD_{name}"]
    r.scale = (1, 1, 1); kf(r, "scale", f0, "BEZIER"); r.scale = (0.001, 1, 0.001); kf(r, "scale", f1, "CONSTANT")
    for o in r.children_recursive:
        o.hide_render = False; kf(o, "hide_render", f1 - 1); o.hide_render = True; kf(o, "hide_render", f1)


# ------------------------------------------------------------------ the Mimic (Jake turns into the black thing)
def mimic_turn(n, f0, f1, height=1.3, arm=1.55):
    """Every material on avatar n blends to a pitch-black, slightly glossy tar between f0 and f1 (face included:
    the face goes fully black), the body grows taller and the arms get long."""
    tar_col = (0.004, 0.004, 0.005, 1)
    done = {}
    for o in _cast_objs(n):
        for slot in o.material_slots:
            m = slot.material
            if not m or not m.use_nodes: continue
            if m.name in done: slot.material = done[m.name]; continue
            m2 = m.copy(); m2.name = f"MIM_{m.name}"; done[m.name] = m2; slot.material = m2
            nt = m2.node_tree
            out = next((x for x in nt.nodes if x.type == "OUTPUT_MATERIAL" and x.is_active_output), None) or \
                  next((x for x in nt.nodes if x.type == "OUTPUT_MATERIAL"), None)
            if not out or not out.inputs["Surface"].links: continue
            src = out.inputs["Surface"].links[0].from_socket
            tar = nt.nodes.new("ShaderNodeBsdfPrincipled"); tar.inputs["Base Color"].default_value = tar_col
            tar.inputs["Roughness"].default_value = 0.22
            try: tar.inputs["Coat Weight"].default_value = 0.5
            except Exception: pass
            mx = nt.nodes.new("ShaderNodeMixShader"); mx.name = "MIM_mix"
            nt.links.new(src, mx.inputs[1]); nt.links.new(tar.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"])
            path = 'nodes["MIM_mix"].inputs[0].default_value'
            mx.inputs[0].default_value = 0.0; kf(nt, path, f0, "BEZIER")
            mx.inputs[0].default_value = 1.0; kf(nt, path, f1, "CONSTANT")
    arm_o = O[f"IK_{n}"]; s0 = Vector(arm_o.scale)
    kf(arm_o, "scale", f0, "BEZIER")
    arm_o.scale = (s0.x * 0.92, s0.y * 0.92, s0.z * height); kf(arm_o, "scale", f1, "CONSTANT")
    for bn in ("Upperarm.R", "Upperarm.L", "Lowerarm.R", "Lowerarm.L"):
        pb = arm_o.pose.bones[bn]; pb.scale = (1, 1, 1); pb.keyframe_insert("scale", frame=f0)
        pb.scale = (0.85, arm, 0.85); pb.keyframe_insert("scale", frame=f1)


# ------------------------------------------------------------------ exposure (blackouts, fades)
def exposure_keys(pairs):
    """[(frame, ev), ...] keyed CONSTANT/LINEAR on the view exposure (after the level's unkey_view)."""
    for f, ev, *it in pairs:
        sc.view_settings.exposure = ev; kf(sc, "view_settings.exposure", f, it[0] if it else "LINEAR")


# ------------------------------------------------------------------ flashlights (owner: "flash light da olsun")
def flashlight(n, f0, f1=None, side="R", energy=1100.0, cone=30.0, hold=(0.24, 0.55, 1.12)):
    """Avatar n holds a torch from f0 (to f1): IK hand held forward at chest height, a small black torch in the hand
    and a warm-white shadowed spot beam out of it (it bobs with the walk because it rides on the Hand bone)."""
    arm = O[f"IK_{n}"]; hb = f"Hand.{side}"
    hx = hold[0] if side == "R" else -hold[0]
    ik_hand(n, side, f0, (hx, hold[1], hold[2]), "CONSTANT")
    sc.frame_set(f0); bpy.context.view_layer.update()
    root = O[f"{n}_ROOT"]; fwd = (root.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
    fwd = Vector((fwd.x, fwd.y, -0.12)).normalized()
    hand = arm.matrix_world @ arm.pose.bones[hb].tail if hb in arm.pose.bones else arm.matrix_world @ arm.pose.bones[f"Lowerarm.{side}"].tail
    col = bpy.data.collections.get("REALISM") or sc.collection
    body = mat_simple("FILM_torch", (0.02, 0.02, 0.022), 0.35, metal=0.6)
    lens = mat_simple("FILM_torch_lens", (1, 0.95, 0.85), 0.2, emit=(1, 0.95, 0.85), strength=25)
    q = fwd.to_track_quat("Z", "Y")
    bpy.ops.mesh.primitive_cylinder_add(radius=0.022, depth=0.16, location=hand + fwd * 0.06)
    t = bpy.context.active_object; t.name = f"FILM_torch_{n}"; t.rotation_mode = "QUATERNION"; t.rotation_quaternion = q
    t.data.materials.append(body)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.02, depth=0.006, location=hand + fwd * 0.142)
    g = bpy.context.active_object; g.name = f"FILM_torchlens_{n}"; g.rotation_mode = "QUATERNION"; g.rotation_quaternion = q
    g.data.materials.append(lens); g.visible_shadow = False
    ld = bpy.data.lights.new(f"FILM_beam_{n}", "SPOT"); ld.energy = energy; ld.color = (1.0, 0.94, 0.84)
    ld.spot_size = math.radians(cone); ld.spot_blend = 0.45; ld.shadow_soft_size = 0.02
    b = bpy.data.objects.new(f"FILM_beam_{n}", ld); col.objects.link(b)
    b.location = hand + fwd * 0.15; b.rotation_mode = "QUATERNION"; b.rotation_quaternion = fwd.to_track_quat("-Z", "Y")
    for o in (t, g):
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
    bpy.context.view_layer.update()
    for o in (t, g, b):
        mw = o.matrix_world.copy(); o.parent = arm; o.parent_type = "BONE"
        o.parent_bone = hb if hb in arm.pose.bones else f"Lowerarm.{side}"
        bpy.context.view_layer.update(); o.matrix_world = mw
        o.hide_render = True; kf(o, "hide_render", 0); o.hide_render = False; kf(o, "hide_render", f0)
        if f1: o.hide_render = True; kf(o, "hide_render", f1)
    return b


# ------------------------------------------------------------------ graph-editor smoothing (owner: "graph larda smooth")
def smooth_graphs(passes=2, skip=("hide_render", "frame_offset", "exposure", "energy", "default_value")):
    """Like smoothing curves in the Graph Editor: every non-CONSTANT key becomes Bezier with Auto-Clamped handles
    (no overshoot), and dense key runs (walk/run/handheld, keys <= 4 frames apart) get a gentle 1-2-1 smoothing of
    their values. CONSTANT keys (cuts, teleports, hit-stops) and the keys next to them are left exactly as they are."""
    n_curves = 0
    ids = list(bpy.data.objects) + list(bpy.data.cameras)
    for idb in ids:
        for fc in all_fcurves(idb):
            if any(s_ in fc.data_path for s_ in skip): continue
            kps = sorted(fc.keyframe_points, key=lambda k: k.co.x)
            if len(kps) < 3: continue
            for _ in range(passes):
                vals = [k.co.y for k in kps]
                for i in range(1, len(kps) - 1):
                    a, b, c = kps[i - 1], kps[i], kps[i + 1]
                    if "CONSTANT" in (a.interpolation, b.interpolation): continue
                    if c.co.x - a.co.x > 8: continue
                    b.co.y = 0.25 * vals[i - 1] + 0.5 * vals[i] + 0.25 * vals[i + 1]
            for k in kps:
                if k.interpolation != "CONSTANT":
                    k.interpolation = "BEZIER"; k.handle_left_type = "AUTO_CLAMPED"; k.handle_right_type = "AUTO_CLAMPED"
            fc.update(); n_curves += 1
    print("smooth_graphs:", n_curves, "curves smoothed")


def hair_multi(gains, f0, f1, stiffness=55.0, damping=9.0, wind_deg=1.2):
    """hair_sway for several avatars in ONE pass over the frames (the per-avatar version re-evaluates the whole
    scene once per avatar per frame — far too slow for a 5-minute film). Same spring-damper as v04 hair_sway."""
    from mathutils import Matrix
    rigs = []
    sc.frame_set(f0); bpy.context.view_layer.update()
    for n, gain in gains.items():
        arm = O.get(f"IK_{n}")
        if not arm or arm.get("film_hair"): continue
        accs = [o for o in O if o.parent == arm and o.parent_type == "BONE" and o.parent_bone == "Head" and o.type == "MESH"
                and not o.name.startswith(("IK_", "FILM_"))]
        accs += [o for o in O if o.name.startswith(f"{n}_Acc") and o.type == "MESH" and o.parent
                 and o.parent.name in (f"{n}_HIP", f"{n}_NECK", f"{n}_CHEST") and not o.hide_render]   # long hair is hung on the torso
        if not accs: continue
        hb = arm.pose.bones["Head"]; _clear(f"V4H_{n}")
        piv = _link(bpy.data.objects.new(f"V4H_{n}_pivot", None))
        top = max((o.matrix_world @ Vector(c)).z for o in accs for c in o.bound_box)
        hm = arm.matrix_world @ hb.matrix
        piv.matrix_world = Matrix.Translation(Vector((hm.translation.x, hm.translation.y, top))) @ hm.to_quaternion().to_matrix().to_4x4()
        mw = piv.matrix_world.copy(); piv.parent = arm; piv.parent_type = "BONE"; piv.parent_bone = "Head"
        bpy.context.view_layer.update(); piv.matrix_world = mw
        for o in accs:
            w = o.matrix_world.copy(); o.parent = piv; o.parent_type = "OBJECT"; bpy.context.view_layer.update(); o.matrix_world = w
        piv.rotation_mode = "XYZ"
        rigs.append({"n": n, "arm": arm, "hb": hb, "piv": piv, "rest": piv.rotation_euler.copy(), "gain": gain,
                     "max": math.radians(16.0 if gain > 1 else 10.0), "pos": [], "ph": random.Random(hash(n) % 97).uniform(0, 6.28)})
        arm["film_hair"] = 1
    if not rigs: return
    for f in range(f0 - 1, f1 + 2):
        sc.frame_set(f)
        for R_ in rigs:
            m = R_["arm"].matrix_world @ R_["hb"].matrix; R_["pos"].append((m.translation.copy(), m.to_3x3().inverted()))
    dt = 1 / 24
    for R_ in rigs:
        th = [0.0, 0.0]; om = [0.0, 0.0]; pos = R_["pos"]; piv = R_["piv"]; rest = R_["rest"]
        for i, f in enumerate(range(f0, f1 + 1), 1):
            acc = (pos[i + 1][0] - 2 * pos[i][0] + pos[i - 1][0]) / (dt * dt)
            if acc.length > 60: acc = Vector((0, 0, 0))                      # teleports / cuts: no whip
            al = pos[i][1] @ acc
            drive = (-al.z * R_["gain"] * 0.02, al.x * R_["gain"] * 0.02)
            for k in range(2):
                om[k] += (drive[k] - stiffness * th[k] - damping * om[k]) * dt; th[k] += om[k] * dt
                th[k] = max(-R_["max"], min(R_["max"], th[k]))
            wx = math.radians(wind_deg) * math.sin(f * 0.21 + R_["ph"]) * math.sin(f * 0.057 + R_["ph"] * 2)
            piv.rotation_euler = (rest.x + th[0] + wx, rest.y + th[1], rest.z)
            piv.keyframe_insert("rotation_euler", frame=f)
    print("hair_multi:", [R_["n"] for R_ in rigs])


def purge_unused(keep=None):
    """Delete every avatar the film never shows (26 of the 30): hidden rigs still cost CPU every frame, x3 with motion blur."""
    keep = set(keep or CAST4)
    ids = set()
    for n in ALL:
        if n in keep: continue
        for top in (O.get(f"IK_{n}"), O.get(f"{n}_ROOT")):
            if top:
                ids.add(top); ids.update(top.children_recursive)
        for o in O:
            if o.name.startswith((f"{n}_", f"SHD_{n}", f"SIL_{n}", f"V4H_{n}")): ids.add(o)
    bpy.data.batch_remove(list(ids))
    print("purge_unused: removed", len(ids), "objects")


# ------------------------------------------------------------------ render + previews
def render_setup(f0, f1, samples=12):
    render_eevee_fast(samples); motion_blur(True, 0.4)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 50
    sc.frame_start, sc.frame_end = f0, f1
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
    sc.render.filepath = os.path.join(FILM, "frames_lo", "")
    sc.render.use_overwrite = False; sc.render.use_placeholder = True


def finish(seg, still_frames=None):
    f0, f1 = seg_range(seg)
    purge_unused()
    hair_multi({n_: g_ for n_, g_ in HAIR.items()}, f0, f1)
    smooth_graphs()
    no_teleport_blur()
    render_setup(f0, f1)
    out = FILM + rf"\seg_{seg}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=out, copy=False)
    if MODE == "stills":
        fr = [int(x) for x in ARGS[1].split(",")] if len(ARGS) > 1 else (still_frames or [f + 12 for f, _ in SHOT_LIST])
        os.makedirs(FILM + r"\prev", exist_ok=True)
        for f in fr:
            if not (f0 <= f <= f1): continue
            sc.frame_set(f); sc.render.filepath = FILM + rf"\prev\{seg}_{f:05d}.png"; bpy.ops.render.render(write_still=True)
    elif MODE == "anim":
        bpy.ops.render.render(animation=True)
    json.dump({"shots": SHOT_LIST}, open(FILM + rf"\shots_{seg}.json", "w"))
    print("SEGMENT DONE", seg, f0, f1, len(SHOT_LIST), "shots")
