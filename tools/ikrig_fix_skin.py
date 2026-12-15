"""IK heads had TWO skin tones (face square vs the rest of the head): the rest used a constant colour that skipped the image's
sRGB conversion. Now the head skin is sampled from the face image itself (its plain-skin corner) -> exactly the same colour.
blender -b blender/video05_ik_scene.blend --python tools/ikrig_fix_skin.py -- save"""
import sys
import bpy


def fix_skin(mat):
    nt = mat.node_tree
    fs = nt.nodes.get("FaceSeq"); mix = next((n for n in nt.nodes if n.type == "MIX" and n.data_type == "RGBA"), None)
    if not fs or not fs.image or not mix: return False
    import os
    sk = nt.nodes.get("SkinSample") or nt.nodes.new("ShaderNodeTexImage")
    # its OWN still image (sharing the face sequence would freeze the expressions: one frame per image only)
    av = mat.name[:-len("_HeadMat2")]
    path = bpy.path.abspath(fs.image.filepath)
    still = bpy.data.images.get(f"{av}_skin")
    if not still:
        still = bpy.data.images.load(path, check_existing=False); still.name = f"{av}_skin"; still.source = "FILE"
        try: still.pack()
        except Exception: pass
    sk.name = "SkinSample"; sk.image = still; sk.interpolation = "Closest"; sk.extension = "EXTEND"
    cv = nt.nodes.get("SkinUV") or nt.nodes.new("ShaderNodeCombineXYZ"); cv.name = "SkinUV"
    cv.inputs[0].default_value = 0.03; cv.inputs[1].default_value = 0.97; cv.inputs[2].default_value = 0.0
    nt.links.new(cv.outputs[0], sk.inputs[0]); nt.links.new(sk.outputs["Color"], mix.inputs[6])
    return True


if __name__ == "__main__":
    n = sum(fix_skin(m) for m in bpy.data.materials if m.name.endswith("_HeadMat2") and m.node_tree and m.node_tree.nodes.get("FaceMap"))
    print("SKINFIX", n)
    if "save" in sys.argv: bpy.ops.wm.save_mainfile(compress=True)
