"""Video 03 base: loads video-02 helpers (keyframes, faces, tags, camera, lights, world/skybox, props)
and the shadow system. exec(open(v03_base.py).read()) inside Blender (video03.blend)."""
import bpy

T2 = r"C:\RoboxKit\tools"
_src = open(T2 + r"\v02_anim.py", encoding="utf-8").read()
_head, _mid = _src.split("# ---------------------------------------------------------------- shot table")
exec(_head, globals())
_helpers = _mid.split("PRICES = ")[0]
_helpers = "\n".join(l for l in _helpers.splitlines()
                     if not l.startswith(("TS =", "FR =", "sc.frame_", "sc.render.fps", "      36.46")))
exec(_helpers, globals())
for _o in list(bpy.data.objects):
    if _o.name.startswith("SHD_") or _o.name.startswith("V3_"):
        bpy.data.objects.remove(_o)
exec(open(T2 + r"\v03_shadows.py", encoding="utf-8").read(), globals())
for _n in ALL:
    no_real_shadow(_n, False)
