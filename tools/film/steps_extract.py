"""Run on a saved segment .blend (seg_X.blend): footstep events from the REAL root motion of every visible
character (fcurves only — no scene evaluation, fast). Walk ~0.75 m stride, run ~1.2 m; volume from the distance to
the camera. -> steps_<seg>.json  [(frame, avatar, speed, volume), ...]"""
import json
import math
import sys

import bpy
from mathutils import Vector

seg = sys.argv[sys.argv.index("--") + 1]
import os
FILM = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("--python") + 1]))
CAST = json.load(open(os.path.join(FILM, "film.json"), encoding="utf-8")).get("cast") or ["Avatar29", "Avatar27", "Avatar28", "Avatar03"]
f0, f1 = bpy.context.scene.frame_start, bpy.context.scene.frame_end


def fcurves(idb):
    ad = idb.animation_data
    if not ad or not ad.action: return []
    act = ad.action
    if hasattr(act, "fcurves") and len(getattr(act, "layers", [])) == 0: return list(act.fcurves)
    return [fc for ly in act.layers for st in ly.strips for cb in st.channelbags for fc in cb.fcurves]


def loc_fn(obj):
    fcs = {fc.array_index: fc for fc in fcurves(obj) if fc.data_path == "location"}
    base = Vector(obj.location)
    return lambda f: Vector([fcs[i].evaluate(f) if i in fcs else base[i] for i in range(3)])


cam = bpy.context.scene.camera; cam_loc = loc_fn(cam)
events = []
for n in CAST:
    root = bpy.data.objects.get(f"{n}_ROOT"); arm = bpy.data.objects.get(f"IK_{n}")
    if not root or not arm: continue
    rl = loc_fn(root)
    meshes = [c for c in arm.children if c.type == "MESH"]
    vis_fc = next((fc for m in meshes for fc in fcurves(m) if fc.data_path == "hide_render"), None)
    phase = 0.0; prev = rl(f0)
    for f in range(f0 + 1, f1 + 1):
        p = rl(f); d = Vector((p.x - prev.x, p.y - prev.y, 0)).length; prev = p
        spd = d * 24
        hidden = vis_fc.evaluate(f) > 0.5 if vis_fc else False
        if hidden or spd < 0.35 or spd > 9 or p.z < -5:
            phase = 0.0 if spd < 0.35 else phase; continue
        stride = 1.2 if spd > 2.4 else 0.75
        phase += d / stride
        if phase >= 1.0:
            phase -= 1.0
            dist = (cam_loc(f) - p).length
            vol = max(0.05, min(1.0, 2.2 / (dist + 0.8)))
            events.append((f, n, round(spd, 2), round(vol, 3)))
json.dump(events, open(FILM + rf"\steps_{seg}.json", "w"))
print("STEPS", seg, len(events))
