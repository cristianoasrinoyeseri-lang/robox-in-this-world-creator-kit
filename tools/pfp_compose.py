"""Compose the profile picture: black/grey halftone background + glow + character render.

python pfp_compose.py char.png out.png
"""
import math
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

char = Image.open(sys.argv[1]).convert("RGBA")
W, H = char.size
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

# 1) base: near-black with a soft grey glow behind the head (upper middle)
cx, cy = W * 0.48, H * 0.36
d = np.sqrt(((xx - cx) / (W * 0.62)) ** 2 + ((yy - cy) / (H * 0.62)) ** 2)
glow = np.clip(1 - d, 0, 1) ** 1.8
base = np.stack([10 + 62 * glow, 10 + 62 * glow, 12 + 66 * glow], -1)

# 2) halftone dots on a 45-degree grid, size driven by a diagonal band + the glow
step = 26
ang = math.radians(45)
u = (xx * math.cos(ang) + yy * math.sin(ang)) / step
v = (-xx * math.sin(ang) + yy * math.cos(ang)) / step
fu, fv = u - np.round(u), v - np.round(v)
dist = np.sqrt(fu ** 2 + fv ** 2)  # 0 at dot centre, ~0.7 at cell corner
band = np.clip(1 - np.abs((xx / W) + (yy / H) - 0.95) / 0.55, 0, 1)  # diagonal band top-right -> bottom-left
size = 0.08 + 0.34 * np.clip(0.75 * band + 0.55 * glow, 0, 1)
dots = np.clip((size - dist) / 0.035, 0, 1) * (0.25 + 0.75 * band)
dot_col = np.array([92, 94, 100], np.float32)
img = base * (1 - dots[..., None] * 0.85) + dot_col * dots[..., None] * 0.85

# 3) soft diagonal light beams (like the reference streaks), very subtle
beam = np.clip(1 - np.abs((xx - W * 0.15) * 0.55 - (yy - H * 0.0)) / (W * 0.10), 0, 1) * np.clip(1 - yy / (H * 0.9), 0, 1)
img = img + beam[..., None] * np.array([18, 18, 20])

# 4) vignette
vd = np.sqrt(((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H / 2) / (H * 0.72)) ** 2)
img = img * np.clip(1.15 - vd ** 2 * 0.55, 0.45, 1)[..., None]
bg = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

# 5) character glow (light grey) from its alpha
a = char.getchannel("A")
wide = a.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(22))
tight = a.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(5))
for m, colr, strength in ((wide, (200, 205, 215), 0.55), (tight, (235, 238, 245), 0.6)):
    layer = Image.new("RGBA", (W, H), colr + (0,))
    layer.putalpha(m.point(lambda p, s=strength: int(p * s)))
    bg = Image.alpha_composite(bg, layer)

# 6) character on top, plus a touch of film grain so it doesn't look plastic
out = Image.alpha_composite(bg, char).convert("RGB")
rng = np.random.default_rng(3)
grain = rng.normal(0, 3.2, (H, W, 1)).astype(np.float32)
arr = np.clip(np.asarray(out, np.float32) + grain, 0, 255).astype(np.uint8)
Image.fromarray(arr).save(sys.argv[2], quality=95)
print("saved", sys.argv[2])
