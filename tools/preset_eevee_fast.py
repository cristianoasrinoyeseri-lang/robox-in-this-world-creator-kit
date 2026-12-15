"""Render preset (standalone, safe to run before -a): fast EEVEE (game-engine look like Roblox itself).
blender -b file.blend --python preset_eevee_fast.py -a"""
import bpy

sc = bpy.context.scene
try: sc.render.engine = "BLENDER_EEVEE_NEXT"
except TypeError: sc.render.engine = "BLENDER_EEVEE"
e = sc.eevee
e.taa_render_samples = 16
e.use_raytracing = True; e.ray_tracing_method = "SCREEN"
try: e.ray_tracing_options.resolution_scale = "2"
except Exception: pass
e.use_shadows = True; e.shadow_ray_count = 1; e.shadow_step_count = 6
e.use_fast_gi = True; e.volumetric_tile_size = "8"
for k, v in (("volumetric_samples", 32), ("motion_blur_steps", 1), ("use_volumetric_shadows", False)):
    try: setattr(e, k, v)
    except Exception: pass
sc.render.use_persistent_data = True
print("PRESET eevee_fast")
