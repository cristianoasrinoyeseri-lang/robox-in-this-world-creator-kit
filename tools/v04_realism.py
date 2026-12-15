"""ROBOX IN THIS WORLD — realism & VFX helpers (Blender 5.x). exec() AFTER v03_base.py (needs kf/place/ground/O/sc...).

    use_face_pack("v2")                       subtle shaded faces from the owner's face export (assets/faceseq_v2)
    render_cycles(samples=96) / render_eevee_real()
    camera_dof(target_obj_or_point, fstop=2.0, frame=None)   motion_blur(True)
    add_water(name, center, size, kind="calm"|"river"|"ocean", depth=1.0)  -> realistic reflective/refractive water
    add_puddles(name, center, size, coverage=0.45)            -> wet ground patches with ripples (rain)
    add_rain(name, center, size, f0, f1, density=1.0)         -> falling streaks (+ motion blur)
    add_blood_pool(name, loc, f0, grow_frames=36, radius=0.35, decal="blood_961")
    add_blood_splash(name, origin, f0, count=14, power=1.0)   -> droplets that fly and land as decals
    add_decal(name, loc, image, size, normal=(0,0,1), color=None, f0=None)
    add_fire(name, loc, scale=0.5, f0=None, f1=None, light=True)  -> procedural volume fire + flicker light
Rules kept: everything textured, nothing coplanar (decals +0.006 m, puddles +0.004 m), no z-fighting.
"""
import math
import os
import random

import bpy
from mathutils import Matrix, Vector

KITR = r"C:\RoboxKit"
VFX = os.path.join(KITR, "assets", "vfx")
RCOL = bpy.data.collections.get("REALISM") or bpy.data.collections.new("REALISM")
if RCOL.name not in sc.collection.children:
    sc.collection.children.link(RCOL)
_rr = random.Random(5)
# extra looks (sun from the east, low) used by the city-block scenes
LOOKS.setdefault("v3_eve", (11, 112, 3.6, (1.0, 0.7, 0.42), 0.7, -0.45))
LOOKS.setdefault("v3_morn", (16, 118, 3.8, (1.0, 0.9, 0.75), 0.8, -0.55))
LOOKS.setdefault("storm", (25, 140, 0.6, (0.75, 0.8, 0.9), 0.25, -0.2))
SKYTINT.setdefault("v3_eve", ((1.0, 0.75, 0.52), 0.85))
SKYTINT.setdefault("v3_morn", ((1.0, 0.97, 0.92), 0.95))
SKYTINT.setdefault("storm", ((0.35, 0.4, 0.48), 0.45))

# ------------------------------------------------------------------ skyboxes (SBS Cloudy Skyboxes, CC0) = the default sky
SKYBOX_DIR = os.path.join(KITR, "assets", "skyboxes_sbs")
SKY_FOR_LOOK = {"day": 4, "class": 5, "morning": 8, "v3_morn": 8, "golden": 2, "v3_eve": 17, "sunset": 21,
                "interior_warm": 3, "storm": 10, "night": 12}


def use_skybox(sky="day", strength=1.0, rotation=0.0, reflect=True):
    """Put an SBS cloudy skybox behind every outdoor shot (and in reflections: water, puddles, glass, chrome).
    sky = a look name (day / morning / golden / sunset / storm / night ...) or a number 1-25 (see assets/skyboxes_sbs/_sheet.jpg).
    The procedural sky keeps lighting the scene; key_look keeps working (its tint is made neutral except at night)."""
    num = SKY_FOR_LOOK.get(sky, sky) if isinstance(sky, str) else sky
    path = os.path.join(SKYBOX_DIR, f"sbs_sky_{int(num):02d}.png")
    ENV.image = bpy.data.images.load(path, check_existing=True)
    SMAP.inputs["Scale"].default_value = (1.0, 1.0, 1.0)              # these panoramas are upright (the old one was flipped)
    SMAP.inputs["Rotation"].default_value[2] = math.radians(rotation)
    for k in list(SKYTINT):
        SKYTINT[k] = ((0.55, 0.6, 0.75), 0.45 * strength) if k == "night" else ((1.0, 1.0, 1.0), strength)
    if reflect:   # camera rays AND glossy rays see the skybox -> real sky reflections
        mx = wnode("ShaderNodeMath", "SkyRayMax", (-20, 520)); mx.operation = "MAXIMUM"
        WN.links.new(LP_.outputs["Is Camera Ray"], mx.inputs[0]); WN.links.new(LP_.outputs["Is Glossy Ray"], mx.inputs[1])
        WN.links.new(mx.outputs[0], MIX.inputs[0])
    return path


def ground(x, y, z0=30.0):
    """Height of the FLOOR at (x, y): the ray skips characters, hair, effects and props (a puddle once landed on a head)."""
    dg = bpy.context.evaluated_depsgraph_get()
    origin = Vector((x, y, z0))
    skip = ("IK_", "Avatar", "V4", "TAG_", "FX_", "V3_", "PIZZA", "TEDDY", "SHD_", "V7C_", "PRW_", "PRS_", "PRK_", "FILM_")   # + clouds/rain/water VFX
    for _ in range(16):
        hit, loc, nrm, i, o, m = sc.ray_cast(dg, origin, Vector((0, 0, -1)))
        if not hit: return 0.0
        if o.name.startswith(skip) or (o.parent and o.parent.name.startswith(skip)):
            origin = loc + Vector((0, 0, -0.002)); continue
        return loc.z
    return 0.0


def hide_rig_widgets():
    """The blocky rig's bone-shape widgets (Circle / Plane / Gear / Cube...) must never render."""
    n = 0
    for o in bpy.data.objects:
        if o.name.startswith("IK_") and o.type == "MESH" and o.parent is None and \
                any(t in o.name for t in ("_Circle", "_Plane", "_Gear", "_Cube")):
            o.hide_render = True; o.hide_viewport = True; n += 1
    return n


def _link(o):
    for c in list(o.users_collection): c.objects.unlink(o)
    RCOL.objects.link(o); return o


def _clear(prefix):
    for o in list(RCOL.objects):
        if o.name.startswith(prefix): bpy.data.objects.remove(o)


def _mat(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; m.node_tree.nodes.clear(); return m, m.node_tree


def _n(nt, t, loc=(0, 0)):
    n = nt.nodes.new(t); n.location = loc; return n


# ------------------------------------------------------------------ faces
def use_face_pack(pack="v2"):
    """Switch every avatar's face image sequence to assets/faceseq_v2 (or back to 'v1')."""
    global idx
    import json
    base = os.path.join(KITR, "assets", "faceseq_v2" if pack == "v2" else "faceseq")
    idx.clear(); idx.update(json.load(open(os.path.join(base, "expr_index.json"))))
    for img in bpy.data.images:
        if img.name.endswith("_faceseq"):
            av = img.name[:-8]
            if img.packed_file:                          # a packed sequence ignores the file path (showed the OLD faces)
                try: img.unpack(method="REMOVE")
                except Exception:
                    for pf in list(getattr(img, "packed_files", [])): pass
            img.filepath = os.path.join(base, av, "f_0001.png"); img.reload()
    for m in bpy.data.materials:  # the rig shows file (1 + frame_offset): duration must stay 1
        nd = m.node_tree.nodes.get("FaceSeq") if m.node_tree else None
        if nd and nd.image_user: nd.image_user.frame_duration = 1
    return len(idx)


# ------------------------------------------------------------------ render / camera
def render_cycles(samples=32, denoise=True, gpu=True, bounces=6, threshold=0.04):
    """Fast realistic preset (RTX laptop: ~13 s per 1080x1920 frame at 32 spp with OptiX denoise)."""
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.samples = samples; cy.use_denoising = denoise; cy.max_bounces = bounces
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = threshold
    try: cy.denoiser = "OPENIMAGEDENOISE"
    except Exception: pass
    cy.caustics_reflective = False; cy.caustics_refractive = False
    cy.volume_step_rate = 2.0
    if gpu:
        try:
            pr = bpy.context.preferences.addons["cycles"].preferences
            for t in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
                try:
                    pr.compute_device_type = t; pr.get_devices()
                    if any(d.type == t for d in pr.devices):
                        for d in pr.devices: d.use = (d.type == t)
                        cy.device = "GPU"; print("cycles device", t)
                        # the CPU denoiser was the bottleneck (20 s of a 26 s frame): denoise on the GPU
                        if t == "OPTIX":
                            cy.denoiser = "OPTIX"
                        try: cy.denoising_use_gpu = True
                        except Exception: pass
                        break
                except Exception: continue
        except Exception as e:
            print("gpu setup failed", e)
    sc.render.film_transparent = False


def render_eevee_real():
    try: sc.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError: sc.render.engine = "BLENDER_EEVEE"
    e = sc.eevee
    e.use_raytracing = True; e.ray_tracing_method = "SCREEN"
    try: e.ray_tracing_options.resolution_scale = "1"
    except Exception: pass
    e.use_shadows = True; e.shadow_ray_count = 3; e.shadow_step_count = 12
    e.use_fast_gi = True; e.use_volumetric_shadows = True; e.volumetric_tile_size = "4"
    e.taa_render_samples = 64


def render_eevee_fast(samples=16, rt_scale="2", vol_tile="8"):
    """Fast realistic preset (game-engine style, like Roblox itself): screen-space reflections at half resolution,
    1 soft-shadow ray, coarse fog. Aim: <= 1 s per 1080x1920 frame so 1 minute of video renders in ~15-20 min."""
    render_eevee_real()
    e = sc.eevee
    e.taa_render_samples = samples
    try: e.ray_tracing_options.resolution_scale = rt_scale
    except Exception: pass
    e.shadow_ray_count = 1; e.shadow_step_count = 6
    e.volumetric_tile_size = vol_tile
    for k, v in (("volumetric_samples", 32), ("motion_blur_steps", 1), ("use_volumetric_shadows", False)):
        try: setattr(e, k, v)
        except Exception: pass
    sc.render.use_persistent_data = True


def no_teleport_blur(hold_frames=2, teleport_m=3.0, report=True):
    """Stop the 'ghost / teleport' look (see-through smeared characters) that motion blur makes out of jumps:
    1. a CONSTANT (hit-stop) key followed by a far next key -> the character used to HOLD and then JUMP in one frame.
       Now the hold ends after `hold_frames` and it moves smoothly to the next key.
    2. real teleports (park <-> set, camera cuts: > teleport_m in one step) are moved half a frame earlier, so the
       shutter never straddles the jump (no smear on the first frame of a shot).
    Runs on every object (ROOT empties, camera, props) and on armature bone channels. Call it last, before rendering."""
    fixed_hold, fixed_cut = 0, 0
    ids = list(bpy.data.objects) + list(bpy.data.cameras)
    for idb in ids:
        ad = idb.animation_data
        if not ad or not ad.action: continue
        for fc in all_fcurves(idb):
            p = fc.data_path
            if not (p.endswith("location") or p.endswith("rotation_euler") or p.endswith("rotation_quaternion")): continue
            kps = sorted(fc.keyframe_points, key=lambda k: k.co.x)
            new_keys = []
            is_cam = getattr(idb, "type", "") == "CAMERA" or isinstance(idb, bpy.types.Camera)
            for a, b in zip(kps, kps[1:]):
                gap = b.co.x - a.co.x; dv = abs(b.co.y - a.co.y)
                if a.interpolation != "CONSTANT" or dv < 1e-4 or gap < 1: continue
                big = p.endswith("location") and dv > teleport_m
                # cameras: a CONSTANT key is always a CUT (video07: cuts < 3 m were turned into slow drifts into walls).
                # characters: only short holds (<= 12 f) are fight hit-stops; a long CONSTANT hold is a cut / re-staging.
                if is_cam or big or gap <= hold_frames + 1 or gap > 12:
                    if abs(b.co.x - round(b.co.x)) < 1e-6:                      # move the jump to the half frame before
                        b.co.x -= 0.5; b.handle_left.x -= 0.5; b.handle_right.x -= 0.5; fixed_cut += 1
                else:                                                              # hit-stop: hold briefly, then move smoothly
                    new_keys.append((a.co.x + hold_frames, a.co.y))
                    a.interpolation = "CONSTANT"
            for x, y in new_keys:
                k = fc.keyframe_points.insert(x, y); k.interpolation = "BEZIER"; fixed_hold += 1
            fc.update()
    if report: print(f"no_teleport_blur: {fixed_hold} hit-stop holds smoothed, {fixed_cut} jumps moved to half frames")
    return fixed_hold, fixed_cut


def cam_check(pos, tgt, ignore=("IK_", "Avatar", "V4", "Hollow")):
    """Is the line camera -> target free? Returns None if clear, else the name of the blocking object (wall, prop...)."""
    dg = bpy.context.evaluated_depsgraph_get(); p0 = Vector(pos); d = Vector(tgt) - p0; L = d.length
    if L < 1e-4: return None
    d.normalize(); o0 = p0
    for _ in range(12):
        hit, loc, nrm, i, o, m = sc.ray_cast(dg, o0, d, distance=L - (o0 - p0).length)
        if not hit: return None
        if o.name.startswith(ignore) or (o.parent and o.parent.name.startswith(ignore)): o0 = loc + d * 0.01; continue
        return o.name
    return None


def _body_boxes(n, shrink=0.02):
    """World AABBs of an IK avatar's torso / arms / legs / head right now (evaluated, posed)."""
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    a = O.get(f"IK_{n}")
    if not a: return out
    for ch in a.children:
        if ch.type != "MESH" or not ch.name.startswith(f"IK_{n}_") or ch.hide_render: continue
        e = ch.evaluated_get(dg); pts = [e.matrix_world @ Vector(c) for c in e.bound_box]
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))) + Vector((shrink,) * 3)
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))) - Vector((shrink,) * 3)
        out.append((ch.name, mn, mx))
    return out


def cast_overlaps(names, f0=None, f1=None, step=3, allow=()):
    """Characters must never go inside each other. Returns [(frame, a, b, part_a, part_b)] where body parts intersect.
    allow = pairs that may touch on purpose (a punch landing, a hug, the Mimic grabbing someone), e.g. [("Avatar29", "Avatar28")]."""
    f0 = f0 or sc.frame_start; f1 = f1 or sc.frame_end; bad = []
    ok = {frozenset(p) for p in allow}
    for f in range(f0, f1 + 1, step):
        sc.frame_set(f)
        boxes = {n: _body_boxes(n) for n in names}
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if frozenset((a, b)) in ok: continue
                hit = next(((pa, pb) for pa, amn, amx in boxes[a] for pb, bmn, bmx in boxes[b]
                            if all(amn[k] < bmx[k] and bmn[k] < amx[k] for k in range(3))), None)
                if hit: bad.append((f, a, b, hit[0].split("_")[-1], hit[1].split("_")[-1]))
    return bad


def formation(center, names, facing=(0, 1, 0), spacing=1.3, rows=2, depth=0.9):
    """Place a group without overlaps: side by side `spacing` m apart (a Roblox body is 1.2 m wide with the arms), in `rows`.
    Returns {name: (location, yaw)} — feed it to key_root."""
    fwd = Vector(facing).normalized(); right = Vector((fwd.y, -fwd.x, 0))
    per = math.ceil(len(names) / rows); out = {}
    for i, n in enumerate(names):
        r, c = divmod(i, per); cnt = min(per, len(names) - r * per)
        off = right * ((c - (cnt - 1) / 2) * spacing) - fwd * (r * depth) + right * (0.35 * r)
        out[n] = (Vector(center) + off, yaw_to(fwd))
    return out


def camera_shots(shots, shake=None, fstop=2.4, seed=4):
    """Per-frame camera like the realistic fight demo. shots = [(f0, f1, pos0, pos1, target0, target1, lens0, lens1, focus_point)]
    (eased push/drift inside each shot, hard cut between shots), shake = {hit_frame: amplitude_m} (decays over ~10 frames),
    depth of field focused on focus_point. Faces: Roblox faces are flat decals — use 3/4 or over-the-shoulder at 55-65 deg,
    85 mm, ~3 m away (the opponent must not block); profiles only for the action itself."""
    import random as _random
    rs = _random.Random(seed); shake = shake or {}
    cam = sc.camera.data; cam.dof.use_dof = True; cam.dof.focus_object = None; cam.dof.aperture_fstop = fstop
    ease = lambda u: u * u * (3 - 2 * u)
    for f0, f1, p0, p1, t0, t1, l0, l1, fp in shots:
        p0, p1, t0, t1, fp = map(Vector, (p0, p1, t0, t1, fp))
        for f in range(f0, f1):
            u = ease((f - f0) / max(1, f1 - 1 - f0))
            pos, tgt = p0.lerp(p1, u), t0.lerp(t1, u)
            amp = sum(a * math.exp(-(f - h) / 3.0) for h, a in shake.items() if 0 <= f - h < 10)
            if amp:
                j = Vector((rs.uniform(-1, 1), rs.uniform(-1, 1), rs.uniform(-1, 1))) * amp; pos = pos + j; tgt = tgt + j * 0.4
            key_cam(f, pos, tgt, l0 + (l1 - l0) * u, "CONSTANT" if f == f1 - 1 else "LINEAR")
            cam.dof.focus_distance = (fp - pos).length; kf(cam, "dof.focus_distance", f, "LINEAR")


def motion_blur(on=True, shutter=0.45):
    sc.render.use_motion_blur = on; sc.render.motion_blur_shutter = shutter


def camera_dof(target, fstop=2.0, frame=None):
    """Depth of field on the scene camera, focused on an object or a point (keyable per shot via frame)."""
    cam = sc.camera.data; cam.dof.use_dof = True
    if hasattr(target, "location") and not isinstance(target, Vector):
        cam.dof.focus_object = target
    else:
        cam.dof.focus_object = None
        cam.dof.focus_distance = (Vector(target) - sc.camera.matrix_world.translation).length
        if frame is not None: kf(cam, "dof.focus_distance", frame, "LINEAR")
    cam.dof.aperture_fstop = fstop
    if frame is not None: kf(cam, "dof.aperture_fstop", frame, "CONSTANT")


# ------------------------------------------------------------------ water
def water_material(kind="calm"):
    m, nt = _mat(f"V4_water_{kind}")
    out = _n(nt, "ShaderNodeOutputMaterial", (900, 0))
    b = _n(nt, "ShaderNodeBsdfPrincipled", (500, 100))
    b.inputs["Base Color"].default_value = (0.02, 0.09, 0.11, 1)
    b.inputs["Roughness"].default_value = 0.03 if kind != "ocean" else 0.06
    b.inputs["IOR"].default_value = 1.333
    b.inputs["Transmission Weight"].default_value = 1.0
    # ripples / waves in the normal
    tc = _n(nt, "ShaderNodeTexCoord", (-700, 0)); mp = _n(nt, "ShaderNodeMapping", (-520, 0))
    nt.links.new(tc.outputs["Object"], mp.inputs[0])
    mp.inputs["Scale"].default_value = (1.6, 1.6, 1.6) if kind == "calm" else (0.7, 0.7, 0.7)
    wv = _n(nt, "ShaderNodeTexNoise", (-330, -100)); wv.noise_dimensions = "4D"
    wv.inputs["Scale"].default_value = 3.0; wv.inputs["Detail"].default_value = 6; wv.inputs["Roughness"].default_value = 0.55
    nt.links.new(mp.outputs[0], wv.inputs["Vector"])
    # animate the ripples (W) with a driver on frame
    d = wv.inputs["W"].driver_add("default_value").driver; d.expression = "frame/48"
    bump = _n(nt, "ShaderNodeBump", (200, -150)); bump.inputs["Strength"].default_value = 0.25 if kind == "calm" else 0.5
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(wv.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs[0], b.inputs["Normal"])
    # depth tint volume (absorption) so deep water looks deep
    va = _n(nt, "ShaderNodeVolumeAbsorption", (500, -250))
    va.inputs["Color"].default_value = (0.25, 0.6, 0.55, 1); va.inputs["Density"].default_value = 0.6
    nt.links.new(b.outputs[0], out.inputs["Surface"]); nt.links.new(va.outputs[0], out.inputs["Volume"])
    if kind == "ocean":   # foam from the ocean modifier attribute
        at = _n(nt, "ShaderNodeAttribute", (-330, 250)); at.attribute_name = "foam"
        ramp = _n(nt, "ShaderNodeValToRGB", (-120, 250)); ramp.color_ramp.elements[0].position = 0.45
        nt.links.new(at.outputs["Fac"], ramp.inputs[0])
        foam = _n(nt, "ShaderNodeBsdfPrincipled", (500, 450)); foam.inputs["Base Color"].default_value = (0.95, 0.97, 1, 1); foam.inputs["Roughness"].default_value = 0.6
        mix = _n(nt, "ShaderNodeMixShader", (720, 150))
        nt.links.new(ramp.outputs[0], mix.inputs[0]); nt.links.new(b.outputs[0], mix.inputs[1]); nt.links.new(foam.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
    try: m.surface_render_method = "DITHERED"
    except Exception: pass
    try: m.use_raytrace_refraction = True
    except Exception: pass
    return m


def add_water(name, center, size=(10, 10), kind="calm", depth=1.0, z=None):
    """A water body: a thin closed slab (so refraction/absorption work) with waves. center=(x,y[,z])."""
    _clear(f"V4W_{name}")
    c = Vector((center[0], center[1], center[2] if len(center) > 2 else (z if z is not None else ground(center[0], center[1]) - 0.02)))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(c.x, c.y, c.z - depth / 2))
    o = _link(bpy.context.active_object); o.name = f"V4W_{name}"
    o.scale = (size[0], size[1], depth)
    bpy.ops.object.transform_apply(scale=True)
    if kind == "ocean":
        md = o.modifiers.new("ocean", "OCEAN"); md.geometry_mode = "DISPLACE"; md.resolution = 10
        md.size = 1.0; md.spatial_size = int(max(size)); md.wave_scale = 0.6; md.choppiness = 0.9
        md.use_foam = True; md.foam_layer_name = "foam"; md.foam_coverage = 0.25
        md.time = 1.0
        fc = md.driver_add("time").driver if False else None
        o.modifiers["ocean"].time = 0
        o.modifiers["ocean"].keyframe_insert("time", frame=1)
        o.modifiers["ocean"].time = sc.frame_end / 24.0
        o.modifiers["ocean"].keyframe_insert("time", frame=sc.frame_end)
        for fcu in all_fcurves(o):
            for kp in fcu.keyframe_points: kp.interpolation = "LINEAR"
        sub = o.modifiers.new("sub", "SUBSURF"); sub.levels = 0; sub.render_levels = 0
        o.modifiers.move(1, 0) if False else None
    o.data.materials.append(water_material(kind))
    o.visible_shadow = False
    return o


def add_puddles(name, center, size=(8, 8), coverage=0.45, ripples=True):
    """Rain puddles: one plane 4 mm above the ground with a noise mask (water where mask, transparent elsewhere)."""
    _clear(f"V4P_{name}")
    gz = ground(center[0], center[1])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(center[0], center[1], gz + 0.004))
    o = _link(bpy.context.active_object); o.name = f"V4P_{name}"; o.scale = (size[0], size[1], 1)
    m, nt = _mat(f"V4_puddle_{name}")
    out = _n(nt, "ShaderNodeOutputMaterial", (900, 0))
    w = _n(nt, "ShaderNodeBsdfPrincipled", (450, 120)); w.inputs["Base Color"].default_value = (0.03, 0.035, 0.04, 1)
    w.inputs["Roughness"].default_value = 0.02; w.inputs["Specular IOR Level"].default_value = 0.8
    tr = _n(nt, "ShaderNodeBsdfTransparent", (450, -120))
    tc = _n(nt, "ShaderNodeTexCoord", (-700, 0))
    nz = _n(nt, "ShaderNodeTexNoise", (-450, 0)); nz.inputs["Scale"].default_value = 1.4; nz.inputs["Detail"].default_value = 3
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = _n(nt, "ShaderNodeValToRGB", (-200, 0))
    ramp.color_ramp.elements[0].position = 1.0 - coverage; ramp.color_ramp.elements[1].position = 1.0 - coverage + 0.04
    nt.links.new(nz.outputs["Fac"], ramp.inputs[0])
    mix = _n(nt, "ShaderNodeMixShader", (700, 0))
    nt.links.new(ramp.outputs[0], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(w.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    if ripples:   # raindrop rings
        vo = _n(nt, "ShaderNodeTexVoronoi", (-200, -300)); vo.voronoi_dimensions = "4D"; vo.inputs["Scale"].default_value = 18
        nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
        vo.inputs["W"].driver_add("default_value").driver.expression = "frame/6"
        sn = _n(nt, "ShaderNodeMath", (0, -300)); sn.operation = "SINE"
        mul = _n(nt, "ShaderNodeMath", (-100, -300)); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 40
        nt.links.new(vo.outputs["Distance"], mul.inputs[0]); nt.links.new(mul.outputs[0], sn.inputs[0])
        bp = _n(nt, "ShaderNodeBump", (200, -300)); bp.inputs["Strength"].default_value = 0.15; bp.inputs["Distance"].default_value = 0.004
        nt.links.new(sn.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], w.inputs["Normal"])
    try: m.surface_render_method = "DITHERED"
    except Exception: pass
    o.data.materials.append(m); o.visible_shadow = False
    return o


# ------------------------------------------------------------------ rain
def add_rain(name, center, size=(14, 14), f0=1, f1=None, density=1.0, height=9.0):
    """Falling rain streaks over an area (particles rendered as thin glossy streaks). Turn on motion_blur() too."""
    _clear(f"V4R_{name}")
    f1 = f1 or sc.frame_end
    bpy.ops.mesh.primitive_cylinder_add(vertices=4, radius=0.004, depth=0.28, location=(0, 0, -500))
    drop = _link(bpy.context.active_object); drop.name = f"V4R_{name}_drop"
    m, nt = _mat("V4_raindrop"); out = _n(nt, "ShaderNodeOutputMaterial")
    g = _n(nt, "ShaderNodeBsdfPrincipled"); g.inputs["Base Color"].default_value = (0.8, 0.85, 0.9, 1)
    g.inputs["Transmission Weight"].default_value = 0.85; g.inputs["Roughness"].default_value = 0.1; g.inputs["Alpha"].default_value = 0.55
    nt.links.new(g.outputs[0], out.inputs["Surface"]); drop.data.materials.append(m)
    try: m.surface_render_method = "DITHERED"
    except Exception: pass
    bpy.ops.mesh.primitive_plane_add(size=1, location=(center[0], center[1], ground(center[0], center[1]) + height))
    em = _link(bpy.context.active_object); em.name = f"V4R_{name}"; em.scale = (size[0], size[1], 1); em.rotation_euler = (math.pi, 0, 0)
    ps = em.modifiers.new("rain", "PARTICLE_SYSTEM").particle_system.settings
    ps.count = int(9000 * density * (size[0] * size[1]) / 196); ps.frame_start = f0 - 30; ps.frame_end = f1; ps.lifetime = 34
    ps.emit_from = "FACE"; ps.normal_factor = 11.0; ps.factor_random = 0.6; ps.effector_weights.gravity = 0.3
    ps.render_type = "OBJECT"; ps.instance_object = drop; ps.particle_size = 1.0; ps.size_random = 0.4
    ps.use_rotations = True; ps.rotation_mode = "VEL"; ps.use_dynamic_rotation = False
    ps.physics_type = "NEWTON"
    em.show_instancer_for_render = False
    return em


# ------------------------------------------------------------------ blood / decals
def decal_material(image_name, color=None, wet=True):
    key = f"V4_decal_{image_name}_{'c' if color else 'n'}"
    if key in bpy.data.materials: return bpy.data.materials[key]
    m, nt = _mat(key)
    out = _n(nt, "ShaderNodeOutputMaterial", (800, 0))
    b = _n(nt, "ShaderNodeBsdfPrincipled", (400, 100))
    img = bpy.data.images.load(os.path.join(VFX, image_name + ".png"), check_existing=True)
    tx = _n(nt, "ShaderNodeTexImage", (-200, 100)); tx.image = img; tx.extension = "CLIP"
    if color:
        b.inputs["Base Color"].default_value = (*color, 1)
    else:
        mul = _n(nt, "ShaderNodeMix", (100, 150)); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1.0
        nt.links.new(tx.outputs["Color"], mul.inputs[6]); mul.inputs[7].default_value = (0.35, 0.02, 0.02, 1)
        nt.links.new(mul.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.12 if wet else 0.6
    try: b.inputs["Coat Weight"].default_value = 0.6 if wet else 0.0
    except Exception: pass
    tr = _n(nt, "ShaderNodeBsdfTransparent", (400, -150)); mx = _n(nt, "ShaderNodeMixShader", (620, 0))
    nt.links.new(tx.outputs["Alpha"], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(b.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    try: m.surface_render_method = "DITHERED"
    except Exception: pass
    return m


def add_decal(name, loc, image="blood_961", size=0.6, normal=(0, 0, 1), rot=None, color=None, f0=None, grow=0):
    bpy.ops.mesh.primitive_plane_add(size=1, location=Vector(loc) + Vector(normal).normalized() * 0.006)
    o = _link(bpy.context.active_object); o.name = f"V4D_{name}"
    o.rotation_mode = "QUATERNION"
    q = Vector((0, 0, 1)).rotation_difference(Vector(normal))
    from mathutils import Quaternion
    o.rotation_quaternion = q @ Quaternion((0, 0, 1), rot if rot is not None else _rr.uniform(0, 6.28))
    o.scale = (size, size, 1); o.data.materials.append(decal_material(image, color)); o.visible_shadow = False
    if f0 is not None:
        o.scale = (0.001, 0.001, 1); kf(o, "scale", 0, "CONSTANT"); kf(o, "scale", f0, "BEZIER" if grow else "CONSTANT")
        o.scale = (size, size, 1); kf(o, "scale", f0 + max(1, grow), "CONSTANT")
    return o


def add_blood_pool(name, loc, f0, grow_frames=48, radius=0.4, decal="blood_961"):
    """A pool that spreads on the floor from frame f0 (glossy, wet)."""
    _clear(f"V4D_{name}")
    p = Vector(loc); p.z = ground(p.x, p.y, p.z + 1.0)
    return add_decal(name, p, decal, radius * 2, f0=f0, grow=grow_frames)


def add_blood_splash(name, origin, f0, count=14, power=1.0, ground_z=None):
    """Droplets burst from origin, arc under gravity and land as small decals (deterministic, no simulation)."""
    _clear(f"V4S_{name}"); _clear(f"V4D_{name}")
    o0 = Vector(origin); gz = ground_z if ground_z is not None else ground(o0.x, o0.y, o0.z + 0.5)
    m, nt = _mat("V4_blood_drop"); out = _n(nt, "ShaderNodeOutputMaterial"); b = _n(nt, "ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (0.25, 0.005, 0.005, 1); b.inputs["Roughness"].default_value = 0.08
    try: b.inputs["Subsurface Weight"].default_value = 0.3
    except Exception: pass
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    drops = []
    for i in range(count):
        ang = _rr.uniform(0, 6.283); up = _rr.uniform(0.6, 2.2) * power; sp = _rr.uniform(0.8, 2.4) * power
        v = Vector((math.cos(ang) * sp, math.sin(ang) * sp, up))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=_rr.uniform(0.012, 0.03), location=o0)
        d = _link(bpy.context.active_object); d.name = f"V4S_{name}_{i}"; d.data.materials.append(m)
        g = 9.8; t_land = (v.z + math.sqrt(v.z ** 2 + 2 * g * max(0.0, o0.z - gz))) / g
        frames = max(4, int(t_land * 24))
        d.hide_render = True; kf(d, "hide_render", 0); d.hide_render = False; kf(d, "hide_render", f0)
        for k in range(frames + 1):
            t = k / 24.0
            d.location = o0 + Vector((v.x * t, v.y * t, v.z * t - 0.5 * g * t * t)); kf(d, "location", f0 + k, "LINEAR")
            d.scale = (1, 1, 1.0 + min(1.5, 0.6 * t * 10)); kf(d, "scale", f0 + k, "LINEAR")
        d.hide_render = True; kf(d, "hide_render", f0 + frames + 1)
        land = o0 + Vector((v.x * t_land, v.y * t_land, 0)); land.z = gz
        add_decal(f"{name}_{i}", land, _rr.choice(["blood_252", "blood_961", "blood_963", "blood_949"]), _rr.uniform(0.06, 0.16),
                  f0=f0 + frames + 1)
        drops.append(d)
    return drops


# ------------------------------------------------------------------ blood v2: thick glossy 3D blood (metaballs), drips
def blood_wet_material():
    m = bpy.data.materials.get("V4_blood_wet")
    if m: return m
    m, nt = _mat("V4_blood_wet")
    out = _n(nt, "ShaderNodeOutputMaterial", (700, 0)); b = _n(nt, "ShaderNodeBsdfPrincipled", (400, 0))
    b.inputs["Base Color"].default_value = (0.09, 0.002, 0.004, 1); b.inputs["Roughness"].default_value = 0.05
    for k, v in (("Coat Weight", 1.0), ("Coat Roughness", 0.02), ("Subsurface Weight", 0.25), ("Specular IOR Level", 0.7)):
        try: b.inputs[k].default_value = v
        except Exception: pass
    try: b.inputs["Subsurface Radius"].default_value = (0.4, 0.02, 0.02)
    except Exception: pass
    nz = _n(nt, "ShaderNodeTexNoise", (-200, -200)); nz.inputs["Scale"].default_value = 60; nz.inputs["Detail"].default_value = 4
    bp = _n(nt, "ShaderNodeBump", (150, -200)); bp.inputs["Strength"].default_value = 0.12; bp.inputs["Distance"].default_value = 0.002
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return m


def blood_pool_3d(name, loc, f0, grow=40, radius=0.42, blobs=16, thickness=0.035, seed=1):
    """Thick, glossy, spreading pool of blood (metaball blobs that merge like a real liquid; highlights like wet paint).
    loc = point on the floor. Grows from f0 over `grow` frames."""
    _clear(f"V4B_{name}")
    r = random.Random(seed)
    p = Vector(loc); p.z = ground(p.x, p.y, p.z + 1.0) + thickness * 0.25
    mb = bpy.data.metaballs.new(f"V4B_{name}"); mb.resolution = 0.03; mb.render_resolution = 0.01; mb.threshold = 0.6
    o = _link(bpy.data.objects.new(f"V4B_{name}", mb)); RCOL.objects.link(o) if o.name not in RCOL.objects else None
    o.location = p; o.data.materials.append(blood_wet_material())
    for i in range(blobs):
        a = r.uniform(0, 6.283); d = radius * (0.15 + 0.75 * (i / blobs) ** 0.8) * r.uniform(0.7, 1.1)
        el = mb.elements.new(type="ELLIPSOID"); el.co = (math.cos(a) * d * 0.4, math.sin(a) * d * 0.4, 0)
        el.size_x = el.size_y = 1.0; el.size_z = 0.18
        rad = radius * r.uniform(0.32, 0.5) * (1.15 - 0.5 * i / blobs)
        fs = f0 + int(grow * i / blobs * 0.8)
        el.radius = 0.001; mb.keyframe_insert(f"elements[{i}].radius", frame=fs)
        el.co = (math.cos(a) * d * 0.4, math.sin(a) * d * 0.4, 0); mb.keyframe_insert(f"elements[{i}].co", frame=fs)
        el.radius = rad; mb.keyframe_insert(f"elements[{i}].radius", frame=fs + int(grow * 0.6))
        el.co = (math.cos(a) * d, math.sin(a) * d, 0); mb.keyframe_insert(f"elements[{i}].co", frame=fs + int(grow * 0.9))
    o.visible_shadow = True
    return o


def blood_drip(name, parent, bone, point, f0, length=0.22, drops=3, seed=2):
    """Blood running down from `point` (world, at frame f0) — e.g. the face / head — following `parent` (armature) `bone`.
    A thin glossy streak that grows downward + a few drops that fall to the floor."""
    _clear(f"V4K_{name}")
    sc.frame_set(f0)
    r = random.Random(seed)
    mb = bpy.data.metaballs.new(f"V4K_{name}"); mb.resolution = 0.01; mb.render_resolution = 0.004; mb.threshold = 0.5
    o = _link(bpy.data.objects.new(f"V4K_{name}", mb)); o.data.materials.append(blood_wet_material())
    o.location = Vector(point)
    n = 9
    for i in range(n):
        el = mb.elements.new(type="BALL"); el.radius = 0.001
        z = -length * i / (n - 1); x = r.uniform(-0.004, 0.004)
        el.co = (x, 0, 0); mb.keyframe_insert(f"elements[{i}].radius", frame=f0 + i * 2); mb.keyframe_insert(f"elements[{i}].co", frame=f0 + i * 2)
        el.radius = 0.013 * (1.0 - 0.4 * i / n) + 0.004; el.co = (x, 0, z)
        mb.keyframe_insert(f"elements[{i}].radius", frame=f0 + i * 2 + 6); mb.keyframe_insert(f"elements[{i}].co", frame=f0 + i * 2 + 6)
    mw = o.matrix_world.copy()
    if parent is not None:
        o.parent = parent; o.parent_type = "BONE"; o.parent_bone = bone; bpy.context.view_layer.update(); o.matrix_world = mw
    if drops:
        add_blood_splash(f"{name}_drops", Vector(point) + Vector((0, 0, -length)), f0 + 14, count=drops, power=0.12)
    return o


# ------------------------------------------------------------------ cloth, hair sway, wind (physics — bake with bake_physics())
def _fabric_maps(tex="fabric_pattern_07"):
    """Poly Haven fabric (CC0) diffuse/normal/rough, downloaded once into assets/maps/tex/<tex>."""
    import json as _j, urllib.request as _u
    d = os.path.join(KITR, "assets", "maps", "tex", tex); os.makedirs(d, exist_ok=True)
    out = {}
    try:
        files = _j.loads(_u.urlopen(_u.Request(f"https://api.polyhaven.com/files/{tex}", headers={"User-Agent": "RoboxKitKit/1.0"}), timeout=30).read())
        for key, nm in (("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough")):
            if key in files and "2k" in files[key]:
                p = os.path.join(d, f"{tex}_{nm}_2k.jpg")
                if not os.path.exists(p):
                    open(p, "wb").write(_u.urlopen(_u.Request(files[key]["2k"]["jpg"]["url"], headers={"User-Agent": "RoboxKitKit/1.0"}), timeout=60).read())
                out[nm] = p
    except Exception as e:
        print("fabric download failed:", e)
    return out


def fabric_material(name="V4_fabric", tex="fabric_pattern_07", color=None, tile=3.0):
    m, nt = _mat(name)
    out = _n(nt, "ShaderNodeOutputMaterial", (800, 0)); b = _n(nt, "ShaderNodeBsdfPrincipled", (500, 0))
    b.inputs["Roughness"].default_value = 0.85
    try: b.inputs["Sheen Weight"].default_value = 0.6
    except Exception: pass
    tc = _n(nt, "ShaderNodeTexCoord", (-700, 0)); mp = _n(nt, "ShaderNodeMapping", (-500, 0)); mp.inputs["Scale"].default_value = (tile, tile, 1)
    nt.links.new(tc.outputs["UV"], mp.inputs[0])
    mps = _fabric_maps(tex)
    if "diff" in mps:
        t = _n(nt, "ShaderNodeTexImage", (-200, 150)); t.image = bpy.data.images.load(mps["diff"], check_existing=True); nt.links.new(mp.outputs[0], t.inputs[0])
        if color:
            mx = _n(nt, "ShaderNodeMix", (150, 150)); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
            nt.links.new(t.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*color, 1); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
        else:
            nt.links.new(t.outputs[0], b.inputs["Base Color"])
    elif color:
        b.inputs["Base Color"].default_value = (*color, 1)
    if "nor" in mps:
        t = _n(nt, "ShaderNodeTexImage", (-200, -150)); t.image = bpy.data.images.load(mps["nor"], check_existing=True)
        t.image.colorspace_settings.name = "Non-Color"; nt.links.new(mp.outputs[0], t.inputs[0])
        nm = _n(nt, "ShaderNodeNormalMap", (150, -150)); nt.links.new(t.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"])
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return m


def make_collider(objs, thickness=0.012):
    """Cloth/hair collide with these meshes (bed, floor, IK character meshes...)."""
    for o in objs:
        if o.type == "MESH" and not any(md.type == "COLLISION" for md in o.modifiers):
            o.modifiers.new("Collision", "COLLISION")
            o.collision.thickness_outer = thickness; o.collision.cloth_friction = 8
    return objs


def character_meshes(n):
    """The IK avatar's own meshes (torso, arms, legs, head) — use as cloth colliders."""
    a = O.get(f"IK_{n}")
    return [o for o in a.children if o.type == "MESH" and o.name.startswith(f"IK_{n}_")] if a else []


def add_blanket(name, center, size=(1.5, 1.1), height=0.35, f0=1, colliders=(), tex="fabric_pattern_07", color=None, rot_z=0.0):
    """A real cloth blanket that falls from `height` above `center` at frame f0 and drapes over the bed / sleeping character.
    colliders: objects it lands on (bed mesh, character_meshes(n)). Start the sim ~30 frames before the shot."""
    _clear(f"V4C_{name}")
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=56, y_subdivisions=42, size=1, location=Vector(center) + Vector((0, 0, height)))
    o = _link(bpy.context.active_object); o.name = f"V4C_{name}"; o.scale = (size[0], size[1], 1); o.rotation_euler = (0, 0, rot_z)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    make_collider(colliders)
    cl = o.modifiers.new("Cloth", "CLOTH"); s = cl.settings
    s.quality = 8; s.mass = 0.35; s.air_damping = 1.5; s.tension_stiffness = 12; s.compression_stiffness = 12
    s.shear_stiffness = 5; s.bending_stiffness = 0.4
    c = cl.collision_settings; c.use_self_collision = True; c.self_distance_min = 0.004; c.distance_min = 0.006; c.collision_quality = 4
    cl.point_cache.frame_start = f0; cl.point_cache.frame_end = sc.frame_end
    so = o.modifiers.new("Thick", "SOLIDIFY"); so.thickness = 0.008
    o.modifiers.new("Smooth", "SUBSURF").levels = 1
    bpy.ops.object.shade_smooth()
    o.data.materials.append(fabric_material(f"V4_fabric_{name}", tex, color))
    return o


def hair_sway(n, f0=None, f1=None, gain=0.9, stiffness=55.0, damping=9.0, max_deg=12.0, wind_deg=1.2, seed=3):
    """Hair / hats of avatar n lag behind head moves and sway a little (spring-damper computed here, keyed per frame).
    Stable (no physics solver, nothing can explode). Call AFTER the animation is keyed. The accessory turns around a pivot
    at the top of the head, like real hair swinging from the scalp."""
    import random as _random
    arm = O.get(f"IK_{n}")
    if not arm: return []
    f0 = f0 or sc.frame_start; f1 = f1 or sc.frame_end
    accs = [o for o in O if o.parent == arm and o.parent_type == "BONE" and o.parent_bone == "Head" and o.type == "MESH" and not o.name.startswith(("IK_", "FILM_"))]
    accs += [o for o in O if o.name.startswith(f"{n}_Acc") and o.type == "MESH" and o.parent
             and o.parent.name in (f"{n}_HIP", f"{n}_NECK", f"{n}_CHEST") and not o.hide_render]   # long hair hangs on the torso
    if not accs: return []
    sc.frame_set(f0); bpy.context.view_layer.update()
    hb = arm.pose.bones["Head"]
    _clear(f"V4H_{n}")
    piv = _link(bpy.data.objects.new(f"V4H_{n}_pivot", None))
    top = max((o.matrix_world @ Vector(c)).z for o in accs for c in o.bound_box)
    hm = arm.matrix_world @ hb.matrix
    piv.matrix_world = Matrix.Translation(Vector((hm.translation.x, hm.translation.y, top))) @ hm.to_quaternion().to_matrix().to_4x4()
    mw = piv.matrix_world.copy(); piv.parent = arm; piv.parent_type = "BONE"; piv.parent_bone = "Head"
    bpy.context.view_layer.update(); piv.matrix_world = mw
    for o in accs:
        w = o.matrix_world.copy(); o.parent = piv; o.parent_type = "OBJECT"; bpy.context.view_layer.update(); o.matrix_world = w
    rest = piv.rotation_euler.copy(); piv.rotation_mode = "XYZ"
    rs = _random.Random(seed + hash(n) % 97)
    ph = rs.uniform(0, 6.28)
    pos = []
    for f in range(f0 - 1, f1 + 2):
        sc.frame_set(f); m = arm.matrix_world @ hb.matrix; pos.append((m.translation.copy(), m.to_3x3().inverted()))
    th = [0.0, 0.0]; om = [0.0, 0.0]; dt = 1 / 24
    for i, f in enumerate(range(f0, f1 + 1), 1):
        acc = (pos[i + 1][0] - 2 * pos[i][0] + pos[i - 1][0]) / (dt * dt)
        al = pos[i][1] @ acc                                    # acceleration in head space (x side, y up/along, z front/back)
        drive = (-al.z * gain * 0.02, al.x * gain * 0.02)        # inertia: hair swings opposite to the push
        for k in range(2):
            om[k] += (drive[k] - stiffness * th[k] - damping * om[k]) * dt
            th[k] += om[k] * dt
            lim = math.radians(max_deg); th[k] = max(-lim, min(lim, th[k]))
        wx = math.radians(wind_deg) * math.sin(f * 0.21 + ph) * math.sin(f * 0.057 + ph * 2)
        piv.rotation_euler = (rest.x + th[0] + wx, rest.y + th[1], rest.z)
        piv.keyframe_insert("rotation_euler", frame=f)
    return accs


def add_cape(n, length=0.55, width=0.5, tex="fabric_pattern_07", color=(0.6, 0.05, 0.05)):
    """ONLY for an outer layer the story gives a character (a jacket / coat tail / cape): cloth pinned to the shoulders that
    moves with him. Normal clothes stay the printed Roblox textures (the owner wants it that way) — never add this by default."""
    _clear(f"V4C_cape_{n}")
    arm = O[f"IK_{n}"]; sc.frame_set(sc.frame_start)
    ut = arm.pose.bones["Uppertorso"]
    top = arm.matrix_world @ ut.head
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=18, y_subdivisions=24, size=1)
    o = _link(bpy.context.active_object); o.name = f"V4C_cape_{n}"
    root = O[f"{n}_ROOT"]; back = root.matrix_world.to_3x3() @ Vector((0, 1, 0))            # characters face -Y: back = +Y
    o.rotation_euler = (math.pi / 2, 0, root.matrix_world.to_euler().z); o.scale = (width, length, 1)
    o.location = top + back * 0.17 + Vector((0, 0, -length / 2 + 0.02))
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    vg = o.vertex_groups.new(name="pin")
    zs = [v.co.z for v in o.data.vertices]; zt = max(zs)
    vg.add([v.index for v in o.data.vertices if v.co.z > zt - 0.01], 1.0, "REPLACE")
    mw = o.matrix_world.copy(); o.parent = arm; o.parent_type = "BONE"; o.parent_bone = "Uppertorso"
    bpy.context.view_layer.update(); o.matrix_world = mw
    make_collider(character_meshes(n))
    cl = o.modifiers.new("Cloth", "CLOTH"); s = cl.settings
    s.quality = 7; s.mass = 0.25; s.vertex_group_mass = "pin"; s.bending_stiffness = 0.2; s.air_damping = 1.0
    cl.collision_settings.distance_min = 0.008
    cl.point_cache.frame_start = sc.frame_start; cl.point_cache.frame_end = sc.frame_end
    o.modifiers.new("Thick", "SOLIDIFY").thickness = 0.006
    bpy.ops.object.shade_smooth()
    o.data.materials.append(fabric_material(f"V4_fabric_cape_{n}", tex, color, tile=2.0))
    return o


def add_wind(strength=1.5, direction=(1, 0.3, 0), noise=0.6, name="wind"):
    """Wind for hair / cloth / rain (force field). direction = where it blows to."""
    _clear(f"V4W_{name}")
    o = _link(bpy.data.objects.new(f"V4W_{name}", None))
    o.rotation_euler = Vector(direction).to_track_quat("Z", "Y").to_euler()
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.forcefield_toggle(); o.field.type = "WIND"; o.field.strength = strength; o.field.noise = noise; o.field.flow = 0.5
    return o


def bake_physics(f0=None, f1=None):
    """Simulate cloth / soft bodies (blankets, capes, hair sway) once over the frame range — needed before stills/previews/renders."""
    f0 = f0 or sc.frame_start; f1 = f1 or sc.frame_end
    for o in O:
        for md in o.modifiers:
            pc = getattr(md, "point_cache", None)
            if pc: pc.frame_start = f0; pc.frame_end = f1
    try:
        with bpy.context.temp_override(scene=sc):
            bpy.ops.ptcache.free_bake_all(); bpy.ops.ptcache.bake_all(bake=True)
        print("bake_physics: baked", f0, "-", f1)
    except Exception as e:                                  # fall back: step through the frames (fills the caches in order)
        for f in range(f0, f1 + 1): sc.frame_set(f)
        print("bake_physics: stepped frames", f0, "-", f1, "(", e, ")")


# ------------------------------------------------------------------ fire
def fire_material():
    m, nt = _mat("V4_fire")
    out = _n(nt, "ShaderNodeOutputMaterial", (900, 0))
    pv = _n(nt, "ShaderNodeVolumePrincipled", (600, 0))
    tc = _n(nt, "ShaderNodeTexCoord", (-900, 0)); mp = _n(nt, "ShaderNodeMapping", (-720, 0))
    nt.links.new(tc.outputs["Generated"], mp.inputs[0])
    mp.inputs["Location"].driver_add("default_value", 2).driver.expression = "-frame/30"
    nz = _n(nt, "ShaderNodeTexNoise", (-520, 0)); nz.inputs["Scale"].default_value = 4.5; nz.inputs["Detail"].default_value = 8
    nz.noise_dimensions = "4D"; nz.inputs["W"].driver_add("default_value").driver.expression = "frame/20"
    nt.links.new(mp.outputs[0], nz.inputs["Vector"])
    gr = _n(nt, "ShaderNodeTexGradient", (-520, -250)); gr.gradient_type = "SPHERICAL"
    sep = _n(nt, "ShaderNodeMapping", (-720, -250)); nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    sep.inputs["Location"].default_value = (-0.5, -0.5, -0.15); sep.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
    nt.links.new(sep.outputs[0], gr.inputs["Vector"])
    mul = _n(nt, "ShaderNodeMath", (-250, -100)); mul.operation = "MULTIPLY"
    nt.links.new(nz.outputs["Fac"], mul.inputs[0]); nt.links.new(gr.outputs["Fac"], mul.inputs[1])
    ramp = _n(nt, "ShaderNodeValToRGB", (0, -100)); ramp.color_ramp.elements[0].position = 0.18; ramp.color_ramp.elements[1].position = 0.55
    nt.links.new(mul.outputs[0], ramp.inputs[0])
    den = _n(nt, "ShaderNodeMath", (250, -200)); den.operation = "MULTIPLY"; den.inputs[1].default_value = 6.0
    nt.links.new(ramp.outputs[0], den.inputs[0])
    nt.links.new(den.outputs[0], pv.inputs["Density"])
    pv.inputs["Color"].default_value = (0.05, 0.05, 0.05, 1)
    tmp = _n(nt, "ShaderNodeMath", (250, 50)); tmp.operation = "MULTIPLY_ADD"; tmp.inputs[1].default_value = 1500; tmp.inputs[2].default_value = 900
    nt.links.new(ramp.outputs[0], tmp.inputs[0])
    nt.links.new(tmp.outputs[0], next(i for i in pv.inputs if "Temperature" in i.name))
    pv.inputs["Blackbody Intensity"].default_value = 3.0
    nt.links.new(pv.outputs[0], out.inputs["Volume"])
    return m


def add_fire(name, loc, scale=0.5, f0=None, f1=None, light=True):
    _clear(f"V4F_{name}")
    p = Vector(loc)
    bpy.ops.mesh.primitive_cube_add(size=1, location=p + Vector((0, 0, scale * 0.9)))
    o = _link(bpy.context.active_object); o.name = f"V4F_{name}"; o.scale = (scale, scale, scale * 1.8)
    o.data.materials.append(fire_material()); o.visible_shadow = False
    if light:
        ld = bpy.data.lights.new(f"V4F_{name}_light", "POINT"); ld.color = (1.0, 0.55, 0.22); ld.shadow_soft_size = scale * 0.5
        lo = bpy.data.objects.new(f"V4F_{name}_light", ld); RCOL.objects.link(lo); lo.location = p + Vector((0, 0, scale * 0.8))
        r = random.Random(hash(name) % 1000)
        for f in range((f0 or 1), (f1 or sc.frame_end) + 1, 2):
            ld.energy = 120 * scale * r.uniform(0.75, 1.25); ld.keyframe_insert("energy", frame=f)
    if f0 is not None:
        for ob in [o] + ([lo] if light else []):
            for fr, h in ((0, True), (f0, False), ((f1 or sc.frame_end) + 1, True)):
                ob.hide_render = h; ob.keyframe_insert("hide_render", frame=fr)
    return o


print("v04_realism loaded, rig widgets hidden:", hide_rig_widgets())
