"""Banner in the style of the reference: binary-rain background, two big characters, bubbly 3D title.

python banner_v2.py left.png right.png font.ttf out.png "LEO'S" "WORLD"
Canvas 2560x1440; the desktop-visible strip is y 508..931 (centre 2560x423).
"""
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 2560, 1440
S0, S1 = 508, 931                     # visible strip on desktop
left_p, right_p, font_p, out_p = sys.argv[1:5]
lines = sys.argv[5:] or ["ROBOX", "IN THIS WORLD"]
rnd = random.Random(4)

# ---------- binary rain ----------
def rain_layer(size, step, bright, count_scale, blur):
    layer = Image.new("L", (W, H), 0); d = ImageDraw.Draw(layer)
    f = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", size)
    for x in range(0, W, step):
        y = rnd.randint(-H, 0)
        run_len = rnd.randint(int(8 * count_scale), int(40 * count_scale))
        while y < H:
            head = rnd.random() < 0.15
            for i in range(run_len):
                yy = y + i * int(size * 1.05)
                if yy > H: break
                fade = 1 - i / run_len
                v = int(bright * (0.25 + 0.75 * fade) * (1.25 if head and i == run_len - 1 else 1))
                d.text((x, yy), rnd.choice("01"), font=f, fill=min(255, v))
            y += run_len * int(size * 1.05) + rnd.randint(size * 2, size * 14)
            run_len = rnd.randint(int(8 * count_scale), int(40 * count_scale))
    return layer.filter(ImageFilter.GaussianBlur(blur)) if blur else layer

far = rain_layer(18, 26, 110, 1.0, 1.6)
near = rain_layer(26, 46, 190, 0.7, 0)
bg = np.zeros((H, W, 3), np.float32) + np.array([7, 7, 9], np.float32)
tint_far = np.array([0.62, 0.64, 0.70]); tint_near = np.array([0.88, 0.90, 0.96])
bg += np.asarray(far, np.float32)[..., None] * tint_far
bg += np.asarray(near, np.float32)[..., None] * tint_near
# darken centre behind the title a bit + vignette
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
cen = np.exp(-(((xx - W / 2) / 560) ** 2 + ((yy - (S0 + S1) / 2) / 220) ** 2))
bg *= (1 - 0.45 * cen)[..., None]
vig = np.clip(1.15 - ((((xx - W / 2) / (W * 0.6)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2)) * 0.55, 0.35, 1)
bg *= vig[..., None]
canvas = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert("RGBA")

# ---------- characters ----------
def add_char(path, cx, head_y, body_h):
    global canvas
    c = Image.open(path).convert("RGBA"); c = c.crop(c.getchannel("A").getbbox())
    sc = body_h / c.height; c = c.resize((int(c.width * sc), int(c.height * sc)), Image.LANCZOS)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); layer.alpha_composite(c, (int(cx - c.width / 2), int(head_y)))
    a = layer.getchannel("A")
    for rad, col, st in ((34, (215, 220, 232), 0.55), (8, (245, 247, 252), 0.75)):
        g = Image.new("RGBA", (W, H), col + (0,)); g.putalpha(a.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(rad)).point(lambda p, st=st: int(p * st)))
        canvas = Image.alpha_composite(canvas, g)
    canvas = Image.alpha_composite(canvas, layer)

add_char(left_p, 770, S0 - 70, 860)      # sword reaches above the strip like the reference
add_char(right_p, 1830, S0 + 10, 780)

# ---------- title ----------
font = ImageFont.truetype(font_p, 190)
title = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(title)
ys = [S0 + 40, S0 + 215]
boxes = []
for text, y in zip(lines, ys):
    tw = d.textlength(text, font=font); x = int(W / 2 - tw / 2); boxes.append((text, x, y))
for text, x, y in boxes:                                  # extrusion, back to front
    for k in range(18, 0, -1):
        c = int(28 + 50 * (1 - k / 18))
        d.text((x + k * 0.6, y + k), text, font=font, fill=(c, c, c + 4, 255), stroke_width=14, stroke_fill=(10, 10, 12, 255))
for text, x, y in boxes:                                  # light outline ring + dark face
    d.text((x, y), text, font=font, fill=(16, 16, 19, 255), stroke_width=14, stroke_fill=(232, 234, 240, 255))
face = Image.new("L", (W, H), 0); fd = ImageDraw.Draw(face)
for text, x, y in boxes: fd.text((x, y), text, font=font, fill=255)
grad = np.clip((yy - S0) / 423.0, 0, 1)
shine = Image.fromarray((np.clip(28 - grad * 24, 0, 255)).astype(np.uint8), "L")
shine_layer = Image.new("RGBA", (W, H), (255, 255, 255, 0)); shine_layer.putalpha(Image.fromarray(np.minimum(np.asarray(face), np.asarray(shine)).astype(np.uint8)))
tg = title.getchannel("A").filter(ImageFilter.GaussianBlur(30))
glow = Image.new("RGBA", (W, H), (220, 224, 235, 0)); glow.putalpha(tg.point(lambda p: int(p * 0.55)))
canvas = Image.alpha_composite(canvas, glow)
canvas = Image.alpha_composite(canvas, title)
canvas = Image.alpha_composite(canvas, shine_layer)

out = canvas.convert("RGB")
arr = np.clip(np.asarray(out, np.float32) + np.random.default_rng(2).normal(0, 2.4, (H, W, 1)), 0, 255).astype(np.uint8)
Image.fromarray(arr).save(out_p)
Image.fromarray(arr).crop((0, S0, W, S1)).save(out_p.replace(".png", "_desktop_strip.png"))
print("saved", out_p)
