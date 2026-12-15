"""blender -b blender/video03_scene.blend --python tools/build_ik_scene.py  ->  blender/video05_ik_scene.blend (30 IK avatars)."""
import time
import bpy

K = r"C:\RoboxKit"
exec(open(K + r"\tools\ikrig_build.py", encoding="utf-8").read(), globals())
t = time.time()
avs = [f"Avatar{i:02d}" for i in range(1, 31)]
for i, a in enumerate(avs):
    r = build_ik([a])
    print("IKBUILD", i + 1, "/", len(avs), r[0], round(time.time() - t, 1), "s", flush=True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=K + r"\blender\video05_ik_scene.blend", compress=True)
print("IKBUILD saved", round(time.time() - t, 1), "s")
