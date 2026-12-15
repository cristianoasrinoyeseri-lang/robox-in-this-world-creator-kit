"""Build IK versions of the ROBOX IN THIS WORLD cast on the Roblox 'Starter Blocky Rig' (bendy elbows/knees, IK hands/feet).

Run inside Blender on a scene that has the R6 cast (Avatar01..30 with _ROOT/_HIP/... empties and part meshes):
    build_ik(["Avatar29"])  -> IK_Avatar29 armature under the avatar's ROOT empty; clothes baked from the R6 parts,
                               face = the v2 face sequence (key_face keeps working), hair/accessories follow the Head bone.
The R6 part meshes of a converted avatar are hidden (kept for reference / shadows).
"""
import math
import os

import bpy
from mathutils import Matrix, Vector

KIT = r"C:\RoboxKit"
RIG_BLEND = os.path.join(KIT, "assets", "props", "starter_rigs", "Roblox Starter Rigs", "Rigs", "Starter_Blocky_Rig.blend")
BAKE_DIR = os.path.join(KIT, "assets", "ik_cast")
SCALE = 0.3                      # Roblox stud -> metre of our cast (R6 torso 2 studs = 0.6 m)
PARTS = ["Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg"]
O = bpy.data.objects


def _append_rig():
    with bpy.data.libraries.load(RIG_BLEND, link=False) as (src, dst):
        dst.collections = [c for c in src.collections if c == "Starter Blocky Rig"]
    col = dst.collections[0]
    objs = list(col.all_objects)
    return col, objs


def _skin(av):
    import json
    heads = json.load(open(os.path.join(KIT, "work", "preview", "head_atlas.json")))
    p = heads[av][1].replace(r"%USERPROFILE%\Documents\RobloxExport\av30", os.path.join(KIT, "assets", "av30"))
    img = bpy.data.images.load(p, check_existing=True)
    w, h = img.size
    x, y = int(w * 0.875) + 3, h - 1 - 3          # same pixel face_seq_v04 uses (PIL top-left -> Blender bottom-left)
    i = (y * w + x) * 4
    px = img.pixels[i:i + 4]
    return tuple(px[:3])


def _rest_r6(av):
    """Put the R6 avatar in its rest pose at its ROOT (clear joint animation on this build copy)."""
    for j in ("ROOT", "HIP", "NECK", "RSH", "LSH", "RHIP", "LHIP"):
        o = O[f"{av}_{j}"]; o.animation_data_clear(); o.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()


def _bake_parts(av, meshes, img):
    sc = bpy.context.scene
    old_engine = sc.render.engine
    sc.render.engine = "CYCLES"; sc.cycles.samples = 4; sc.cycles.device = "GPU"
    bk = sc.render.bake
    bk.use_selected_to_active = True; bk.cage_extrusion = 0.02; bk.max_ray_distance = 0.12; bk.margin = 6
    bk.use_clear = False
    for part in PARTS:
        src, dst = O[f"{av}_{part}"], meshes[part]
        for o in bpy.context.view_layer.objects: o.select_set(False)
        src.hide_set(False); src.hide_render = False
        src.select_set(True); dst.select_set(True); bpy.context.view_layer.objects.active = dst
        nt = dst.active_material.node_tree
        tgt = nt.nodes.get("BAKE_TARGET")
        for n in nt.nodes: n.select = False
        tgt.select = True; nt.nodes.active = tgt
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"})
    sc.render.engine = old_engine


def _body_material(av, img):
    m = bpy.data.materials.new(f"IK_{av}_Body"); m.use_nodes = True; nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 0.55
    uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "Faceless"
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.name = "BAKE_TARGET"; tx.image = img; tx.interpolation = "Linear"
    nt.links.new(uv.outputs[0], tx.inputs[0]); nt.links.new(tx.outputs[0], b.inputs["Base Color"])
    return m


def _head_material(av, skin):
    """Named <av>_HeadMat2 with a 'FaceSeq' node, so key_face(av, f, expr) keeps working unchanged."""
    old = bpy.data.materials.get(f"{av}_HeadMat2")
    seq = next((n.image for n in old.node_tree.nodes if n.name == "FaceSeq"), None) if old else None
    if old: old.name = f"{av}_HeadMat2_R6"
    m = bpy.data.materials.new(f"{av}_HeadMat2"); m.use_nodes = True; nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = 0.5
    uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "Face"
    fs = nt.nodes.new("ShaderNodeTexImage"); fs.name = "FaceSeq"; fs.image = seq; fs.extension = "CLIP"
    if seq:
        fs.image_user.frame_duration = 1; fs.image_user.frame_start = 1; fs.image_user.use_auto_refresh = True
    # the blocky head's Face UV puts the face ~3 cm higher than the R6 head did (eyes under the fringe): shift it down
    mp = nt.nodes.new("ShaderNodeMapping"); mp.name = "FaceMap"; mp.inputs["Location"].default_value = (0, 0.06, 0)
    nt.links.new(uv.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], fs.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs[6].default_value = (*skin, 1)
    nt.links.new(fs.outputs["Alpha"], mix.inputs[0]); nt.links.new(fs.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    # head skin sampled from the face image itself (same colour handling as the face square -> one skin tone)
    if seq:
        exec(open(os.path.join(KIT, "tools", "ikrig_fix_skin.py"), encoding="utf-8").read().split('if __name__')[0], globals())
        fix_skin(m)
    return m


def build_ik(avatars, bake_size=1024):
    os.makedirs(BAKE_DIR, exist_ok=True)
    out = []
    for av in avatars:
        if O.get(f"IK_{av}"):
            out.append(f"{av}: already IK"); continue
        _rest_r6(av)
        root = O[f"{av}_ROOT"]
        col, objs = _append_rig()
        arm = next(o for o in objs if o.type == "ARMATURE")
        for o in objs:
            o.name = f"IK_{av}_{o.name}" if o != arm else f"IK_{av}"
        for n in ("Man Head", "Woman Head"):
            o = O.get(f"IK_{av}_{n}")
            if o: bpy.data.objects.remove(o)
        objs = list(col.all_objects)
        for o in objs:
            for c in list(o.users_collection): c.objects.unlink(o)
            root.users_collection[0].objects.link(o)
        bpy.data.collections.remove(col)
        # the blocky rig faces +Y: turn it to face -Y like our cast, scale to metres, follow the ROOT empty
        arm.parent = root; arm.matrix_parent_inverse = Matrix.Identity(4)
        arm.location = (0, 0, 0); arm.rotation_euler = (0, 0, math.pi); arm.scale = (SCALE, SCALE, SCALE)
        bpy.context.view_layer.update()
        meshes = {p: O[f"IK_{av}_{p}"] for p in PARTS}
        head = O[f"IK_{av}_Head"]
        img = bpy.data.images.new(f"IK_{av}_clothes", bake_size, bake_size, alpha=False)
        img.generated_color = (*_skin(av), 1)
        bm = _body_material(av, img)
        for p in PARTS:
            meshes[p].data.materials.clear(); meshes[p].data.materials.append(bm)
        _bake_parts(av, meshes, img)
        img.filepath_raw = os.path.join(BAKE_DIR, f"{av}_clothes.png"); img.file_format = "PNG"; img.save()
        head.data.materials.clear(); head.data.materials.append(_head_material(av, _skin(av)))
        # accessories (hair, hats...) follow the Head bone; R6 parts hidden
        hb = arm.pose.bones["Head"]
        for o in [o for o in O if o.parent == O[f"{av}_NECK"] and o.name != f"{av}_Head"]:
            mw = o.matrix_world.copy()
            o.parent = arm; o.parent_type = "BONE"; o.parent_bone = "Head"
            o.matrix_world = mw
        for p in PARTS + ["Head"]:
            o = O[f"{av}_{p}"]; o.hide_render = True; o.hide_viewport = True
        for s in ("Arm Settings.R", "Arm Settings.L", "Leg Settings.R", "Leg Settings.L"):
            arm.pose.bones[s]["IK/FK Switch"] = 0.0           # start in FK; ik_* helpers key the IK influence per limb
        if arm.animation_data:                                # the rig's IK drivers don't evaluate in background renders
            for d in list(arm.animation_data.drivers):
                if d.data_path.endswith('constraints["IK"].influence'): arm.animation_data.drivers.remove(d)
        for b in ("Lowerarm.R", "Lowerarm.L", "Lowerleg.R", "Lowerleg.L"):
            arm.pose.bones[b].constraints["IK"].influence = 0.0
        for o in O:                                           # the rig's bone-shape widgets must never render
            if o.name.startswith(f"IK_{av}_") and o.parent is None and o.type == "MESH" and any(t in o.name for t in ("_Circle", "_Plane", "_Gear", "_Cube")):
                o.hide_render = True; o.hide_viewport = True
        arm["leos_ik"] = av
        out.append(f"{av}: IK rig built (clothes {img.filepath_raw})")
    return out
