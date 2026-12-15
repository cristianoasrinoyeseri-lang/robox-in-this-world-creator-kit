"""Render preset (standalone, safe to run before -a): realistic Cycles on the RTX GPU, ~11-13 s per 1080x1920 frame.
blender -b file.blend --python preset_cycles.py -s 57 -e 90 -a"""
import bpy

sc = bpy.context.scene
sc.render.engine = "CYCLES"
cy = sc.cycles
cy.samples = 32; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.04
cy.use_denoising = True; cy.max_bounces = 6; cy.volume_bounces = 0
cy.caustics_reflective = False; cy.caustics_refractive = False
pr = bpy.context.preferences.addons["cycles"].preferences
for t in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
    try:
        pr.compute_device_type = t; pr.get_devices()
        if any(d.type == t for d in pr.devices):
            for d in pr.devices: d.use = d.type == t
            cy.device = "GPU"
            cy.denoiser = "OPTIX" if t == "OPTIX" else "OPENIMAGEDENOISE"
            try: cy.denoising_use_gpu = True
            except Exception: pass
            print("PRESET cycles", t); break
    except Exception:
        continue
sc.render.use_persistent_data = True
