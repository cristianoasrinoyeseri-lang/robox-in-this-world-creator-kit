"""YouTube banner 2560x1440: black/grey halftone bg, 3D channel title, characters left/right.

python banner_compose.py left.png right.png out.png "IN THIS" "WORLD"
Safe area (visible on every device): centre 1546x423.
"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 2560, 1440
left_p, right_p, out_p = sys.argv[1:4]
lines = sys.argv[4:] or ["IN THIS", "WORLD"]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

# background: dark with soft grey glow behind the title, halftone dots, vertical light streaks
cx, cy = W / 2, H / 2
d = np.sqrt(((xx - cx) / (W * 0.42)) ** 2 + ((yy - cy) / (H * 0.42)) ** 2)
glow = np.clip(1 - d, 0, 1) ** 1.6
img = np.stack([8 + 58 * glow, 8 + 58 * glow, 10 + 62 * glow], -1)
step = 24; a = math.radians(45)
u = (xx * math.cos(a) + yy * math.sin(a)) / step; v = (-xx * math.sin(a) + yy * math.cos(a)) / step
dist = np.sqrt((u - np.round(u)) ** 2 + (v - np.round(v)) ** 2)
edge = np.clip(np.abs(xx - cx) / (W * 0.5), 0, 1)          # dots grow toward the sides
size = 0.06 + 0.30 * np.clip(0.35 + 0.65 * edge * (0.6 + 0.4 * glow), 0, 1)
dots = np.clip((size - dist) / 0.035, 0, 1) * (0.35 + 0.65 * edge)
img = img * (1 - dots[..., None] * 0.8) + np.array([88, 90, 96]) * dots[..., None] * 0.8
rng = np.random.default_rng(5)
for _ in range(26):                                        # faint vertical streaks (our take on the "hacker rain")
    x0 = rng.uniform(0, W); w = rng.uniform(2, 7); s = rng.uniform(6, 16)
    col = np.exp(-((xx - x0) / w) ** 2) * (0.4 + 0.6 * np.clip(1 - np.abs(yy - rng.uniform(0, H)) / rng.uniform(250, 700), 0, 1))
    img = img + col[..., None] * s
vd = np.sqrt(((xx - cx) / (W * 0.62)) ** 2 + ((yy - cy) / (H * 0.62)) ** 2)
img = img * np.clip(1.12 - vd ** 2 * 0.5, 0.4, 1)[..., None]
bg = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")

# title
font_path = r"C:\Windows\Fonts\seguibl.ttf"
fs = 170
font = ImageFont.truetype(font_path, fs)
title = Image.new("RGBA", (W, H), (0, 0, 0, 0))
dr = ImageDraw.Draw(title)
line_h = int(fs * 1.02)
total_h = line_h * len(lines)
y0 = int(H / 2 - total_h / 2) - 10
depth = 16
for li, text in enumerate(lines):
    tw = dr.textlength(text, font=font)
    x = int(W / 2 - tw / 2); y = y0 + li * line_h
    for k in range(depth, 0, -1):                          # extrusion (dark grey -> grey)
        c = int(40 + 45 * (1 - k / depth))
        dr.text((x + k * 0.55, y + k), text, font=font, fill=(c, c, c + 4, 255), stroke_width=10, stroke_fill=(12, 12, 14, 255))
    dr.text((x, y), text, font=font, fill=(245, 246, 250, 255), stroke_width=10, stroke_fill=(14, 14, 16, 255))
# subtle top-light gradient on the face of the letters
shade = Image.new("L", (W, H), 0); sd = ImageDraw.Draw(shade)
for li, text in enumerate(lines):
    tw = dr.textlength(text, font=font); x = int(W / 2 - tw / 2); y = y0 + li * line_h
    sd.text((x, y), text, font=font, fill=255)
grad = Image.fromarray(np.clip(255 - (yy - y0) / (total_h) * 70, 160, 255).astype(np.uint8), "L")
title_glow = title.getchannel("A").filter(ImageFilter.GaussianBlur(28))
gl = Image.new("RGBA", (W, H), (210, 214, 225, 0)); gl.putalpha(title_glow.point(lambda p: int(p * 0.45)))
bg = Image.alpha_composite(bg, gl)
bg = Image.alpha_composite(bg, title)

# characters with soft white rim glow
def place(path, cx_, base_y, height, flip=False):
    global bg
    c = Image.open(path).convert("RGBA")
    bbox = c.getchannel("A").getbbox(); c = c.crop(bbox)
    if flip: c = c.transpose(Image.FLIP_LEFT_RIGHT)
    sc = height / c.height; c = c.resize((int(c.width * sc), int(c.height * sc)), Image.LANCZOS)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); x = int(cx_ - c.width / 2); y = int(base_y - c.height)
    layer.alpha_composite(c, (max(0, x), max(0, y)))
    al = layer.getchannel("A")
    for rad, colr, s in ((26, (200, 205, 215), 0.5), (6, (235, 238, 245), 0.6)):
        g = Image.new("RGBA", (W, H), colr + (0,)); g.putalpha(al.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(rad)).point(lambda p, s=s: int(p * s)))
        bg = Image.alpha_composite(bg, g)
    bg = Image.alpha_composite(bg, layer)

place(left_p, 560, 1010, 700)
place(right_p, 2030, 1080, 640)
out = bg.convert("RGB")
arr = np.clip(np.asarray(out, np.float32) + rng.normal(0, 2.6, (H, W, 1)), 0, 255).astype(np.uint8)
Image.fromarray(arr).save(out_p, quality=95)
print("saved", out_p)
