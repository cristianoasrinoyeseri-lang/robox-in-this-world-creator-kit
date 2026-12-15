"""Move the face texture on the IK (blocky) heads to where it sits on the R6 heads (it was ~3 cm too high, eyes under the fringe).
blender -b blender/video05_ik_scene.blend --python tools/ikrig_fix_face.py -- [shift] [scale] [save]"""
import sys
import bpy

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SHIFT = float(args[0]) if args else 0.06      # face UV units (1.0 = the whole front of the head)
SCALE = float(args[1]) if len(args) > 1 else 1.0


def fix_face(mat, shift=SHIFT, scale=SCALE):
    nt = mat.node_tree
    fs = nt.nodes.get("FaceSeq")
    uv = next((n for n in nt.nodes if n.type == "UVMAP" and n.uv_map == "Face"), None)
    if not fs or not uv: return False
    mp = nt.nodes.get("FaceMap") or nt.nodes.new("ShaderNodeMapping")
    mp.name = "FaceMap"; mp.vector_type = "POINT"
    # sample higher in the texture -> the face appears LOWER on the head; scale around the centre
    mp.inputs["Location"].default_value = (0.5 - 0.5 * (1 / scale), 0.5 - 0.5 * (1 / scale) + shift, 0)
    mp.inputs["Scale"].default_value = (1 / scale, 1 / scale, 1)
    nt.links.new(uv.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], fs.inputs[0])
    return True


n = sum(fix_face(m) for m in bpy.data.materials if m.name.endswith("_HeadMat2") and m.node_tree and m.node_tree.nodes.get("FaceSeq")
        and any(nd.type == "UVMAP" and nd.uv_map == "Face" for nd in m.node_tree.nodes))
print("FACEFIX", n, "heads, shift", SHIFT, "scale", SCALE)
if "save" in args:
    bpy.ops.wm.save_mainfile(compress=True)
