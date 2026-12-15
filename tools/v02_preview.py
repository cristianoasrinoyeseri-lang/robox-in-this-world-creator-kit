"""Blender: render one still per shot (or given frames) at low res into v02prev/shots/."""
import os
import bpy

sc = bpy.context.scene
OUT = r"C:\RoboxKit\work\preview\shots"
os.makedirs(OUT, exist_ok=True)
TS = [0.00, 3.14, 4.54, 6.92, 8.54, 9.92, 12.52, 15.96, 16.84, 17.80, 19.30, 22.52, 25.48, 28.40, 31.18, 35.02,
      36.46, 41.68, 44.50, 47.08, 49.68, 52.18, 53.60, 54.92, 58.90]
FR = [int(round(t * 24)) + 1 for t in TS]
frames = globals().get("PREVIEW_FRAMES") or [(FR[i] + FR[i + 1]) // 2 for i in range(len(FR) - 1)]
pct = globals().get("PREVIEW_PCT", 25)
old = (sc.render.resolution_percentage, sc.eevee.taa_render_samples)
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = pct; sc.eevee.taa_render_samples = globals().get("PREVIEW_SAMPLES", 16)
for k, f in enumerate(frames):
    sc.frame_set(f)
    sc.render.filepath = os.path.join(OUT, f"s{k:02d}_f{f:04d}.png")
    bpy.ops.render.render(write_still=True)
sc.render.resolution_percentage, sc.eevee.taa_render_samples = old
print("done", len(frames))
