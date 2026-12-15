"""Draws cute Roblox-style face decals (transparent PNG, 256x256).

Style: solid black oval eyes, thick black outlines, white teeth smile.
Run: python make_faces.py <out_dir>
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

S = 4            # supersample factor
W = 256 * S      # canvas size
BLACK = (20, 20, 22, 255)
WHITE = (255, 255, 255, 255)
PINK = (255, 120, 150, 255)
RED = (230, 60, 80, 255)
TEAR = (90, 170, 255, 235)
BLUSH = (255, 120, 140, 110)

# layout (fractions of the canvas)
EYE_Y = 0.42
EYE_DX = 0.13
EYE_W = 0.085
EYE_H = 0.15
MOUTH_Y = 0.64
LINE = int(0.028 * W)


def P(x, y):
    return (int(x * W), int(y * W))


def eye_oval(d, cx, cy, w=EYE_W, h=EYE_H, shine=True):
    d.ellipse([P(cx - w / 2, cy - h / 2), P(cx + w / 2, cy + h / 2)], fill=BLACK)
    if shine:
        r = w * 0.18
        sx, sy = cx - w * 0.15, cy - h * 0.22
        d.ellipse([P(sx - r, sy - r), P(sx + r, sy + r)], fill=WHITE)


def eyes(d, **kw):
    for sgn in (-1, 1):
        eye_oval(d, 0.5 + sgn * EYE_DX, EYE_Y, **kw)


def half_lid_eyes(d):
    for sgn in (-1, 1):
        cx = 0.5 + sgn * EYE_DX
        eye_oval(d, cx, EYE_Y, shine=False)
        # cover the top half with a flat lid (transparent cut)
        d.rectangle([P(cx - EYE_W, EYE_Y - EYE_H), P(cx + EYE_W, EYE_Y - 0.005)], fill=(0, 0, 0, 0))
        d.line([P(cx - EYE_W * 0.65, EYE_Y - 0.005), P(cx + EYE_W * 0.65, EYE_Y - 0.005)], fill=BLACK, width=LINE)


def happy_closed_eyes(d):
    for sgn in (-1, 1):
        cx = 0.5 + sgn * EYE_DX
        box = [P(cx - 0.055, EYE_Y - 0.03), P(cx + 0.055, EYE_Y + 0.07)]
        d.arc(box, 200, 340, fill=BLACK, width=LINE)


def heart(d, cx, cy, s):
    pts = []
    for i in range(120):
        t = 2 * math.pi * i / 120
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append(P(cx + x * s / 17, cy - y * s / 17))
    d.polygon(pts, fill=RED)


def brows(d, kind):
    for sgn in (-1, 1):
        cx = 0.5 + sgn * EYE_DX
        y = EYE_Y - EYE_H / 2 - 0.045
        inner, outer = cx - sgn * 0.045, cx + sgn * 0.05
        if kind == "angry":
            d.line([P(outer, y - 0.025), P(inner, y + 0.02)], fill=BLACK, width=LINE)
        elif kind == "worried":
            d.line([P(outer, y + 0.02), P(inner, y - 0.025)], fill=BLACK, width=LINE)
        elif kind == "raised":
            d.arc([P(cx - 0.05, y - 0.04), P(cx + 0.05, y + 0.03)], 200, 340, fill=BLACK, width=LINE)
        elif kind == "flat":
            d.line([P(cx - 0.045, y), P(cx + 0.045, y)], fill=BLACK, width=LINE)


def mouth_grin(d, wide=0.16, deep=0.11):
    """Big D-shaped open smile, white teeth, thick black outline."""
    box = [P(0.5 - wide, MOUTH_Y - deep), P(0.5 + wide, MOUTH_Y + deep)]
    d.chord(box, 0, 180, fill=BLACK)
    inset = 0.022
    tbox = [P(0.5 - wide + inset, MOUTH_Y - deep + inset), P(0.5 + wide - inset, MOUTH_Y + deep - inset)]
    d.chord(tbox, 0, 180, fill=WHITE)


def mouth_smile(d, wide=0.11):
    d.arc([P(0.5 - wide, MOUTH_Y - 0.09), P(0.5 + wide, MOUTH_Y + 0.05)], 20, 160, fill=BLACK, width=LINE)


def mouth_soft(d):
    d.arc([P(0.5 - 0.06, MOUTH_Y - 0.06), P(0.5 + 0.06, MOUTH_Y + 0.03)], 25, 155, fill=BLACK, width=LINE)


def mouth_flat(d, wide=0.07):
    d.line([P(0.5 - wide, MOUTH_Y), P(0.5 + wide, MOUTH_Y)], fill=BLACK, width=LINE)


def mouth_frown(d, wide=0.08):
    d.arc([P(0.5 - wide, MOUTH_Y - 0.0), P(0.5 + wide, MOUTH_Y + 0.11)], 200, 340, fill=BLACK, width=LINE)


def mouth_o(d, r=0.05, tongue=False):
    d.ellipse([P(0.5 - r, MOUTH_Y - r * 1.2), P(0.5 + r, MOUTH_Y + r * 1.2)], fill=BLACK)
    if tongue:
        d.ellipse([P(0.5 - r * 0.6, MOUTH_Y + r * 0.2), P(0.5 + r * 0.6, MOUTH_Y + r * 1.1)], fill=PINK)


def mouth_scream(d):
    box = [P(0.5 - 0.11, MOUTH_Y - 0.06), P(0.5 + 0.11, MOUTH_Y + 0.16)]
    d.ellipse(box, fill=BLACK)
    d.rectangle([P(0.5 - 0.075, MOUTH_Y - 0.045), P(0.5 + 0.075, MOUTH_Y - 0.01)], fill=WHITE)
    d.ellipse([P(0.5 - 0.06, MOUTH_Y + 0.06), P(0.5 + 0.06, MOUTH_Y + 0.15)], fill=PINK)


def mouth_wavy(d):
    pts = [P(0.5 - 0.07 + i * 0.0035, MOUTH_Y + 0.012 * math.sin(i * 0.35)) for i in range(41)]
    d.line(pts, fill=BLACK, width=LINE, joint="curve")


def mouth_smirk(d):
    d.arc([P(0.5 - 0.09, MOUTH_Y - 0.10), P(0.5 + 0.09, MOUTH_Y + 0.03)], 20, 90, fill=BLACK, width=LINE)
    d.line([P(0.5 - 0.07, MOUTH_Y + 0.025), P(0.5 + 0.0, MOUTH_Y + 0.03)], fill=BLACK, width=LINE)


def blush(d):
    for sgn in (-1, 1):
        cx = 0.5 + sgn * 0.21
        d.ellipse([P(cx - 0.045, 0.53), P(cx + 0.045, 0.575)], fill=BLUSH)


def tears(d):
    for sgn in (-1, 1):
        cx = 0.5 + sgn * EYE_DX
        d.rectangle([P(cx - 0.018, EYE_Y + 0.05), P(cx + 0.018, 0.78)], fill=TEAR)


FACES = {
    "happy":     lambda d: (eyes(d), mouth_grin(d)),
    "smile":     lambda d: (eyes(d), mouth_smile(d)),
    "flat":      lambda d: (eyes(d, shine=False), mouth_flat(d)),
    "bored":     lambda d: (half_lid_eyes(d), mouth_flat(d, 0.05)),
    "shocked":   lambda d: (eyes(d, w=EYE_W * 1.15, h=EYE_H * 1.15), brows(d, "raised"), mouth_o(d)),
    "scream":    lambda d: (eyes(d, w=EYE_W * 0.9, h=EYE_H * 1.2), brows(d, "worried"), mouth_scream(d)),
    "sad":       lambda d: (eyes(d), brows(d, "worried"), mouth_frown(d)),
    "cry":       lambda d: (eyes(d), brows(d, "worried"), tears(d), mouth_scream(d)),
    "worried":   lambda d: (eyes(d), brows(d, "worried"), mouth_wavy(d)),
    "angry":     lambda d: (eyes(d), brows(d, "angry"), mouth_frown(d)),
    "love":      lambda d: ([heart(d, 0.5 + s * EYE_DX, EYE_Y, 0.075) for s in (-1, 1)], blush(d), mouth_grin(d)),
    "joy":       lambda d: (happy_closed_eyes(d), blush(d), mouth_grin(d)),
    "smirk":     lambda d: (eyes(d), mouth_smirk(d)),
    "determined": lambda d: (eyes(d), brows(d, "angry"), mouth_flat(d, 0.06)),
    "softsmile": lambda d: (eyes(d), blush(d), mouth_soft(d)),
}


def render(name, fn, out_dir):
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fn(d)
    img = img.resize((256, 256), Image.LANCZOS)
    path = out_dir / f"face_{name}.png"
    img.save(path)
    return path


def contact_sheet(paths, out_dir):
    cols = 5
    rows = math.ceil(len(paths) / cols)
    sheet = Image.new("RGB", (cols * 200, rows * 220), (235, 184, 146))
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(paths):
        im = Image.open(p).resize((200, 200), Image.LANCZOS)
        x, y = (i % cols) * 200, (i // cols) * 220
        sheet.paste(im, (x, y), im)
        d.text((x + 8, y + 202), p.stem.replace("face_", ""), fill=(0, 0, 0))
    sheet.save(out_dir / "faces_sheet.png")


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "faces")
    out.mkdir(parents=True, exist_ok=True)
    made = [render(n, f, out) for n, f in FACES.items()]
    contact_sheet(made, out)
    print(len(made), "faces ->", out)
