"""ROBOX IN THIS WORLD film kit — fast wading (water pushed aside + splashes + ripples + step sounds) from the ROOT motion curves only:
no per-frame scene evaluation, shared meshes for drops/rings (no bpy.ops). Same look as poolrooms.wade, seconds not minutes.
exec after film_common + poolrooms."""
_WF = {}


def _wf_meshes():
    if _WF: return _WF
    import bmesh as _bm
    for name, make in (("drop", lambda b: _bm.ops.create_uvsphere(b, u_segments=8, v_segments=5, radius=1.0)),
                       ("ring", None)):
        me = bpy.data.meshes.new(f"WF_{name}"); b = _bm.new()
        if make: make(b)
        else:
            vs = []
            for i in range(40):
                a = 6.283 * i / 40
                for j in range(6):
                    c = 6.283 * j / 6; r = 0.5 + 0.03 * math.cos(c)
                    vs.append(b.verts.new((r * math.cos(a), r * math.sin(a), 0.03 * math.sin(c))))
            for i in range(40):
                for j in range(6):
                    q = [vs[(i * 6 + j)], vs[(((i + 1) % 40) * 6 + j)], vs[(((i + 1) % 40) * 6 + (j + 1) % 6)], vs[(i * 6 + (j + 1) % 6)]]
                    b.faces.new(q)
        b.to_mesh(me); b.free()
        for p in me.polygons: p.use_smooth = True
        _WF[name] = me
    _WF["drop"].materials.append(mat_simple("PR_waterdrop", (0.85, 0.95, 1.0), 0.02))
    _WF["ring"].materials.append(_ripple_mat())
    return _WF


def _wf_obj(kind, name, loc):
    o = bpy.data.objects.new(name, _wf_meshes()[kind]); PCOL.objects.link(o); o.location = loc; o.visible_shadow = False
    return o


def _wf_ripple(name, loc, f0, dur=30, size=0.9):
    o = _wf_obj("ring", name, loc)
    o.scale = (0.06, 0.06, 0.3); o.color = (1, 1, 1, 0); kf(o, "scale", f0 - 1); kf(o, "color", f0 - 1)
    o.color = (1, 1, 1, 0.85); kf(o, "color", f0, "LINEAR"); kf(o, "scale", f0, "LINEAR")
    o.scale = (size, size, 0.12); o.color = (1, 1, 1, 0); kf(o, "scale", f0 + dur, "LINEAR"); kf(o, "color", f0 + dur)


def _wf_splash(name, origin, f0, count, power, water_z, push):
    r = random.Random(sum(map(ord, name))); g = 9.8
    for i in range(count):
        ang = r.uniform(0, 6.283); up = r.uniform(0.5, 1.3) * power * 3; sp = r.uniform(0.2, 0.8) * power * 2
        v = Vector((math.cos(ang) * sp, math.sin(ang) * sp, up)) + push * 0.6
        d = _wf_obj("drop", f"{name}_{i}", origin); s = r.uniform(0.008, 0.02); d.scale = (s, s, s)
        t_land = (v.z + math.sqrt(v.z ** 2 + 2 * g * max(0.0, origin.z - water_z))) / g; frames = max(3, int(t_land * 24))
        d.hide_render = True; kf(d, "hide_render", f0 - 1); d.hide_render = False; kf(d, "hide_render", f0)
        for k in range(0, frames + 1, 2):
            t = k / 24.0; d.location = origin + Vector((v.x * t, v.y * t, v.z * t - 0.5 * g * t * t)); kf(d, "location", f0 + k, "LINEAR")
        d.hide_render = True; kf(d, "hide_render", f0 + frames + 1)


def wade_fast(n, f0, f1, water_z, stride_walk=0.75, stride_run=1.2):
    import glob as _g
    snd = sorted(_g.glob(os.path.join(KITR, "assets", "sfx_backrooms", "water", "splash_*.wav")))
    wake = _wf_obj("ring", f"PRK_{n}_{f0}", (0, 0, water_z))
    phase = 0.0; side = 1; count = 0
    prev, _ = root_at(n, f0)
    for f in range(f0 + 1, f1 + 1):
        p, yaw = root_at(n, f)
        d = Vector((p.x - prev.x, p.y - prev.y, 0)); spd = d.length * 24; prev = p
        fwd = d.normalized() if d.length > 1e-5 else Vector((math.sin(yaw), -math.cos(yaw), 0))
        inw = -1.0 < p.z < water_z + 0.3 and spd < 9
        k = min(1.0, spd / 2.5) if inw else 0.0
        if f % 2 == 0:                                    # bow wave hugging the legs, grows with speed
            wake.location = (p.x + fwd.x * 0.12, p.y + fwd.y * 0.12, water_z + 0.004)
            wake.scale = (0.38 + 0.25 * k, 0.45 + 0.45 * k, 0.6 + 0.8 * k); wake.color = (1, 1, 1, (0.2 + 0.55 * k) if inw and spd > 0.2 else 0.0)
            wake.rotation_euler = (0, 0, math.atan2(fwd.y, fwd.x) - math.pi / 2)
            for path in ("location", "scale", "color", "rotation_euler"): kf(wake, path, f, "LINEAR")
        if not inw or spd < 0.35: continue
        phase += d.length / (stride_run if spd > 2.4 else stride_walk)
        if phase < 1.0: continue
        phase -= 1.0; side = -side
        right = fwd.cross(Vector((0, 0, 1)))
        pos = Vector((p.x, p.y, water_z + 0.005)) + right * 0.12 * side + fwd * 0.1
        kk = min(2.0, spd)
        _wf_ripple(f"PRW_{n}_{f}", pos, f, size=0.55 + 0.35 * kk)
        _wf_splash(f"PRS_{n}_{f}", pos + Vector((0, 0, 0.04)), f, 3 + int(2 * kk), 0.18 + 0.12 * kk, water_z, fwd * spd * 0.3)
        if snd: WADE_SFX.append((f, snd[(f * 7 + count) % len(snd)]))
        count += 1
    wake.color = (1, 1, 1, 0); kf(wake, "color", f1 + 1)
    return count
