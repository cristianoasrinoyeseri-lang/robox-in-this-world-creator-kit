"""Draws a watercolour-style blood arrow (transparent background): a long brush streak that thickens to the right,
a rough arrow head, darker mottled pigment, splatter drops and a few runs. -> assets/vfx/blood_arrow.png"""
import math
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

W, H = 1024, 512
r = random.Random(11)
out = sys.argv[1]
mask = Image.new("L", (W, H), 0); d = ImageDraw.Draw(mask)
# streak: many overlapping dabs, thin + faint on the left, thick on the right
for i in range(2600):
    t = r.random() ** 0.7
    x = 60 + t * 660; th = 6 + 44 * t ** 1.4
    y = H * 0.52 + math.sin(t * 5.0) * 6 + r.gauss(0, th * 0.35) - t * 18
    rw = r.uniform(6, 22) * (0.5 + t); rh = r.uniform(2, 7) * (0.6 + t)
    a = int(70 + 150 * t * r.uniform(0.5, 1.0))
    d.ellipse((x - rw, y - rh, x + rw, y + rh), fill=a)
# head: a rough triangle
tip = (930, H * 0.47); top = (690, H * 0.20); bot = (700, H * 0.80); notch = (760, H * 0.48)
for k in range(40):
    j = lambda p: (p[0] + r.gauss(0, 6), p[1] + r.gauss(0, 6))
    d.polygon([j(top), j(tip), j(bot), j(notch)], fill=200 + r.randint(-30, 40))
mask = mask.filter(ImageFilter.GaussianBlur(1.6))
# splatter
sp = ImageDraw.Draw(mask)
for i in range(110):
    ang = r.uniform(-1.6, 1.6); dist = abs(r.gauss(0, 90)) + 20
    x = tip[0] - 80 + math.cos(ang) * dist; y = tip[1] + math.sin(ang) * dist * 1.3
    s = max(1.0, abs(r.gauss(0, 2.6)) * (1.3 - dist / 260))
    sp.ellipse((x - s, y - s, x + s, y + s), fill=r.randint(150, 255))
for i in range(60):
    x = r.uniform(150, 900); y = H * 0.52 + r.gauss(0, 60); s = r.uniform(1, 3.5)
    sp.ellipse((x - s, y - s, x + s, y + s), fill=r.randint(90, 220))
# runs (drips going down)
for i in range(7):
    x = r.uniform(380, 760); y0 = H * 0.55; L = r.uniform(30, 110); w = r.uniform(2, 4)
    sp.line((x, y0, x + r.uniform(-3, 3), y0 + L), fill=210, width=int(w)); sp.ellipse((x - w, y0 + L - w, x + w, y0 + L + w), fill=230)
# pigment: deep red with darker mottled clumps (watercolour granulation)
noise = Image.effect_noise((W // 4, H // 4), 70).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(3))
dark = noise.point(lambda v: max(0, min(255, (v - 100) * 3)))
base = Image.new("RGB", (W, H), (178, 8, 12))
deep = Image.new("RGB", (W, H), (88, 2, 5))
col = Image.composite(deep, base, dark)
edge = ImageChops.subtract(mask.filter(ImageFilter.MaxFilter(5)), mask.filter(ImageFilter.MinFilter(7)))
col = Image.composite(Image.new("RGB", (W, H), (140, 6, 10)), col, edge.point(lambda v: min(255, v * 2)))
mask = mask.point(lambda v: min(255, int(v * 1.55)))
img = col.convert("RGBA"); img.putalpha(mask)
img.save(out)
prev = Image.new("RGB", (W, H), (235, 228, 200)); prev.paste(img, (0, 0), img); prev.resize((512, 256)).save(out.replace(".png", "_preview.jpg"))
print("saved", out)
