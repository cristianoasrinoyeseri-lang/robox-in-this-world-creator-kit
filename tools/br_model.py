"""Backrooms VR (Sketchfab, VTX, CC-BY — based on 'Backrooms' by RANDOM!) as the Level 0 set, extended into an endless grid.

1) once:   blender -b --python tools/br_model.py -- prepare     -> assets/maps/sketchfab/backrooms_vr/backrooms_tile.blend
           (lit PBR materials from the baked textures, outer walls removed, ceiling-light panel positions stored)
2) in a video (after v03_base / v04_realism / backrooms.py):
           T = backrooms_vr(origin=(0, 300, 0), grid=(3, 2))  -> seamless ~82 x 57 m maze, outer border walls,
           T["panels"] = world positions of every ceiling light panel (put real lights near the action with light_rig)
           rig = light_rig("main", target_obj_or_point)        -> 2 soft fluorescent area lights that follow the action
Credits for the description: "Backrooms VR" by VTX (sketchfab.com/3d-models/backrooms-vr-6bbffbbd887a4eeca949f7325f5acd62),
based on "Backrooms" by RANDOM! — CC BY 4.0.
"""
import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

KIT = r"C:\RoboxKit"
SRC = os.path.join(KIT, "assets", "maps", "sketchfab", "backrooms_vr")
TILE = os.path.join(SRC, "backrooms_tile.blend")
META = os.path.join(SRC, "backrooms_tile.json")
EMIT_KEEP = {"Ceiling_Lights": 6.0, "Ceiling_Grid": 0.0}
EMIT_EXTRA = {"CeilingTile": 2.2}                          # the ceiling gets no light from below: keep it glowing       # panels keep glowing; everything else becomes lit PBR
ROUGH = {"NewCarpet": 0.95, "StripeWallpaper": 0.75, "Dot_Wallpaper": 0.75, "CeilingTile": 0.9, "GreenSkirting": 0.5}


def _lit(mat, keep_emit=0.8):
    """baked-emission material -> Principled lit by real lights (+ a little of the baked light as soft fill)."""
    nt = mat.node_tree
    tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    if mat.name in EMIT_KEEP:
        em = next((n for n in nt.nodes if n.type == "EMISSION"), None)
        if em: em.inputs["Strength"].default_value = EMIT_KEEP[mat.name] if EMIT_KEEP[mat.name] else em.inputs["Strength"].default_value
        if mat.name == "Ceiling_Grid":
            b = nt.nodes.new("ShaderNodeBsdfPrincipled"); b.inputs["Base Color"].default_value = (0.55, 0.5, 0.35, 1); b.inputs["Roughness"].default_value = 0.6
            nt.links.new(b.outputs[0], out.inputs["Surface"])
        return
    b = nt.nodes.new("ShaderNodeBsdfPrincipled"); b.location = (300, 200)
    b.inputs["Roughness"].default_value = ROUGH.get(mat.name, 0.7)
    if tex:
        nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
        nt.links.new(tex.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = EMIT_EXTRA.get(mat.name, keep_emit)
    else:
        b.inputs["Base Color"].default_value = (0.6, 0.55, 0.35, 1)
    if mat.name == "NewCarpet":                                     # damp carpet: fibre bump
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 300; nz.inputs["Detail"].default_value = 4
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    nt.links.new(b.outputs[0], out.inputs["Surface"])


def prepare():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(SRC, "backrooms_vr_raw.blend"))
    sc = bpy.context.scene
    meshes = [o for o in sc.objects if o.type == "MESH"]
    for o in meshes:                                               # bake transforms so the tile is clean
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for o in meshes:
        for v in o.data.vertices:
            p = o.matrix_world @ v.co; mn = Vector(map(min, mn, p)); mx = Vector(map(max, mx, p))
    # centre the tile on (0, 0), floor at z = 0
    off = Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))
    for o in meshes:
        o.data.transform(Matrix.Translation(off)); o.data.update()
    size = mx - mn
    hx, hy = size.x / 2, size.y / 2
    # remove the outer (perimeter) walls: vertical faces hugging the bounding box
    removed = 0
    for o in meshes:
        bm = bmesh.new(); bm.from_mesh(o.data)
        kill = []
        for f in bm.faces:
            c = f.calc_center_median(); n = f.normal
            if abs(n.z) < 0.3 and (abs(abs(c.x) - hx) < 0.45 or abs(abs(c.y) - hy) < 0.45):
                kill.append(f)
        bmesh.ops.delete(bm, geom=kill, context="FACES"); removed += len(kill)
        bm.to_mesh(o.data); bm.free(); o.data.update()
    # ceiling-light panel centres (faces of the Ceiling_Lights material), clustered per panel
    panels = []
    for o in meshes:
        for i, m in enumerate(o.data.materials):
            if m and m.name == "Ceiling_Lights":
                pts = [o.data.polygons[k].center.copy() for k in range(len(o.data.polygons)) if o.data.polygons[k].material_index == i]
                for p in pts:
                    if all((p - q).length > 0.9 for q in panels): panels.append(p)
    for m in bpy.data.materials:
        if m.node_tree: _lit(m)
    col = bpy.data.collections.new("BR_TILE"); sc.collection.children.link(col)
    for o in meshes:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
    for o in list(sc.objects):
        if o.type != "MESH": bpy.data.objects.remove(o)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=TILE, compress=True)
    json.dump({"size": [size.x, size.y, size.z], "panels": [list(p) for p in panels], "removed_faces": removed}, open(META, "w"))
    print("PREPARED tile", tuple(round(v, 2) for v in size), "panels", len(panels), "outer wall faces removed", removed)


# ------------------------------------------------------------------ in a video scene
def backrooms_vr(origin=(0, 300, 0), grid=(3, 2), border=True):
    meta = json.load(open(META))
    sx, sy, sz = meta["size"]
    if "BR_TILE" not in bpy.data.collections:
        with bpy.data.libraries.load(TILE, link=False) as (src, dst):
            dst.collections = ["BR_TILE"]
    tile = bpy.data.collections["BR_TILE"]
    col = bpy.data.collections.get("BACKROOMS") or bpy.data.collections.new("BACKROOMS")
    if col.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(col)
    for o in list(col.objects):
        if o.name.startswith("BRT_"): bpy.data.objects.remove(o)
    o0 = Vector(origin); panels = []
    gx, gy = grid
    for i in range(gx):
        for j in range(gy):
            c = o0 + Vector(((i - (gx - 1) / 2) * sx, (j - (gy - 1) / 2) * sy, 0))
            rot = math.pi if (i + j) % 2 else 0.0
            inst = bpy.data.objects.new(f"BRT_{i}_{j}", None); inst.instance_type = "COLLECTION"; inst.instance_collection = tile
            inst.location = c; inst.rotation_euler = (0, 0, rot); col.objects.link(inst)
            R = Matrix.Rotation(rot, 3, "Z")
            panels += [c + R @ Vector(p) for p in meta["panels"]]
    W, D = gx * sx, gy * sy
    if border:   # outer walls of the whole grid, with the model's wallpaper
        wp = bpy.data.materials.get("StripeWallpaper") or bpy.data.materials.get("Dot_Wallpaper")
        for k, (p, s) in enumerate(((Vector((0, D / 2, sz / 2)), (W, 0.2, sz)), (Vector((0, -D / 2, sz / 2)), (W, 0.2, sz)),
                                    (Vector((W / 2, 0, sz / 2)), (0.2, D, sz)), (Vector((-W / 2, 0, sz / 2)), (0.2, D, sz)))):
            bpy.ops.mesh.primitive_cube_add(size=1, location=o0 + p)
            w = bpy.context.active_object; w.name = f"BRT_border{k}"; w.scale = s
            for c2 in list(w.users_collection): c2.objects.unlink(w)
            col.objects.link(w)
            if wp: w.data.materials.append(wp)
    tile.hide_render = False
    try:   # the original tile collection must not render at the world origin
        bpy.context.view_layer.layer_collection.children["BR_TILE"].exclude = True
    except Exception: pass
    return {"origin": o0, "size": (W, D, sz), "tile": (sx, sy, sz), "panels": panels}


def light_rig(name, energy=110, color=(1.0, 0.95, 0.82), height=2.75, spread=2.2):
    """Two soft fluorescent area lights hanging from the ceiling, parented to an empty you key over the action
    (key_rig(rig, f, point)). Only they cast shadows — fast, and characters get real light/shadow on the lit set."""
    col = bpy.data.collections.get("BACKROOMS")
    e = bpy.data.objects.new(f"BRL_{name}", None); col.objects.link(e)
    lights = []
    for k, dx in enumerate((-spread / 2, spread / 2)):
        ld = bpy.data.lights.new(f"BRL_{name}_{k}", "AREA"); ld.shape = "RECTANGLE"; ld.size = 1.2; ld.size_y = 0.6
        ld.energy = energy; ld.color = color
        lo = bpy.data.objects.new(f"BRL_{name}_{k}", ld); col.objects.link(lo); lo.parent = e; lo.location = (dx, 0, height - 0.03)
        lights.append(lo)
    return {"empty": e, "lights": lights}


def key_rig(rig, f, point, interp="BEZIER"):
    e = rig["empty"]; e.location = (point[0], point[1], 0); e.keyframe_insert("location", frame=f)
    for fc in (e.animation_data.action.fcurves if hasattr(e.animation_data.action, "fcurves") else []):
        for kp in fc.keyframe_points:
            if abs(kp.co.x - f) < 0.01: kp.interpolation = interp


if __name__ == "__main__" and "prepare" in sys.argv:
    prepare()
