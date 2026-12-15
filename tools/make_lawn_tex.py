"""Seamless bright lawn texture (dense blades, many greens) like the owner's reference -> assets/maps/tex/lawn."""
import math, random, sys
from PIL import Image, ImageDraw, ImageFilter
N = 2048; r = random.Random(7)
out = sys.argv[1]
base = Image.new("RGB", (N, N), (38, 110, 22)); d = ImageDraw.Draw(base)
hgt = Image.new("L", (N, N), 60); dh = ImageDraw.Draw(hgt)
greens = [(28, 92, 18), (40, 120, 24), (58, 150, 30), (76, 172, 40), (98, 190, 52), (120, 205, 64), (50, 135, 20)]
for layer in range(4):
    for _ in range(26000 + layer * 9000):
        x, y = r.uniform(0, N), r.uniform(0, N); ln = r.uniform(18, 46); a = r.uniform(0, 2 * math.pi)
        bend = r.uniform(-0.5, 0.5); w = r.choice((2, 3, 3, 4))
        c = greens[min(len(greens) - 1, max(0, int(r.gauss(1.5 + layer * 1.3, 1.1))))]
        pts = []
        for k in range(5):
            t = k / 4; aa = a + bend * t
            pts.append((x + math.cos(aa) * ln * t, y + math.sin(aa) * ln * t))
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                if not (-60 < x + ox < N + 60 and -60 < y + oy < N + 60): continue
                pp = [(px + ox, py + oy) for px, py in pts]
                d.line(pp, fill=c, width=w); dh.line(pp, fill=90 + layer * 45, width=w)
base = base.filter(ImageFilter.UnsharpMask(2, 60, 2))
base.save(out + "/lawn_diff.png"); hgt.filter(ImageFilter.GaussianBlur(1)).save(out + "/lawn_height.png")
base.resize((512, 512)).save(out + "/lawn_preview.jpg")
