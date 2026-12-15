"""Slice 3x3 face sheets into transparent Roblox face decals.

python slice_faces.py out_dir sheet1 sheet2 sheet3
Writes s{sheet}_{n}.png (n = 1..9, row-major) and a preview sheet.
"""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

OUT = 512          # decal size
CONTENT_W = 0.66   # face features take this fraction of decal width
CENTER_Y = 0.54    # vertical centre of the features in the decal


def remove_white(cell: Image.Image) -> Image.Image:
    rgb = cell.convert("RGB")
    w, h = rgb.size
    # background = near-white region connected to the border
    near = rgb.convert("L").point(lambda v: 255 if v > 232 else 0)
    mask = near.copy()
    for seed in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2)]:
        if mask.getpixel(seed) == 255:
            ImageDraw.floodfill(mask, seed, 128)
    bg = mask.point(lambda v: 255 if v == 128 else 0)          # 255 = background
    band = bg.filter(ImageFilter.MaxFilter(5))                   # bg grown by 2px -> edge band
    edge = ImageChops.subtract(band, bg)                         # 255 = antialiased edge pixels

    px = rgb.load()
    out = Image.new("RGBA", (w, h))
    op = out.load()
    bgp, edp = bg.load(), edge.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if bgp[x, y]:
                op[x, y] = (0, 0, 0, 0)
            elif edp[x, y]:
                a = max(255 - r, 255 - g, 255 - b)
                if a < 8:
                    op[x, y] = (0, 0, 0, 0)
                else:
                    af = a / 255
                    un = lambda c: max(0, min(255, int((c - 255 * (1 - af)) / af)))
                    op[x, y] = (un(r), un(g), un(b), a)
            else:
                op[x, y] = (r, g, b, 255)
    return out


def place(face: Image.Image, bbox_ref) -> Image.Image:
    """Scale so the sheet's typical content width maps to CONTENT_W, centre it."""
    bx0, by0, bx1, by1 = bbox_ref
    cw, ch = bx1 - bx0, by1 - by0
    scale = (OUT * CONTENT_W) / cw
    crop = face.crop(bbox_ref)
    crop = crop.resize((max(1, int(cw * scale)), max(1, int(ch * scale))), Image.LANCZOS)
    canvas = Image.new("RGBA", (OUT, OUT), (0, 0, 0, 0))
    x = (OUT - crop.width) // 2
    y = int(OUT * CENTER_Y - crop.height / 2)
    canvas.alpha_composite(crop, (x, max(0, y)))
    return canvas


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    made = []
    for si, sheet_path in enumerate(sys.argv[2:], start=1):
        sheet = Image.open(sheet_path).convert("RGB")
        W, H = sheet.size
        cw, ch = W // 3, H // 3
        cells = []
        for r in range(3):
            for c in range(3):
                cell = sheet.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch))
                cells.append(remove_white(cell))
        # common reference box per sheet = union of content boxes (keeps faces consistent)
        boxes = [cl.getbbox() for cl in cells if cl.getbbox()]
        # use each cell's own box centre but a shared size so features keep the same scale
        maxw = max(b[2] - b[0] for b in boxes); maxh = max(b[3] - b[1] for b in boxes)
        refw = sorted(b[2] - b[0] for b in boxes)[len(boxes) // 2]  # median width -> scale
        for n, cl in enumerate(cells, start=1):
            b = cl.getbbox()
            cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            half_w, half_h = refw / 2, maxh / 2 + 10
            ref = (int(cx - half_w), int(cy - half_h), int(cx + half_w), int(cy + half_h))
            # allow wider faces (blush/marks) to overflow by cropping a wider box with the same scale
            wide = (int(min(ref[0], b[0] - 4)), ref[1], int(max(ref[2], b[2] + 4)), ref[3])
            scale_box = ref
            img = place_wide(cl, wide, scale_box)
            p = out / f"s{si}_{n}.png"
            img.save(p)
            made.append(p)
    preview(made, out)
    print(len(made), "faces")


MAX_H = 0.44   # features may not be taller than this fraction of the decal
MAX_W = 0.70


def place_wide(face, crop_box, scale_box):
    sw = scale_box[2] - scale_box[0]
    scale = (OUT * CONTENT_W) / sw
    b = face.getbbox()
    if b:
        scale = min(scale, (OUT * MAX_H) / (b[3] - b[1]), (OUT * MAX_W) / (b[2] - b[0]))
    crop = face.crop(crop_box)
    crop = crop.resize((max(1, int(crop.width * scale)), max(1, int(crop.height * scale))), Image.LANCZOS)
    canvas = Image.new("RGBA", (OUT, OUT), (0, 0, 0, 0))
    x = (OUT - crop.width) // 2
    y = int(OUT * CENTER_Y - crop.height / 2)
    canvas.alpha_composite(crop, (x, max(0, y)))
    return canvas


def preview(paths, out):
    cols = 9
    rows = (len(paths) + cols - 1) // cols
    t = 150
    sheet = Image.new("RGB", (cols * t, rows * (t + 18)), (40, 40, 48))
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(paths):
        tile = Image.new("RGBA", (t, t), (234, 184, 146, 255))
        im = Image.open(p).resize((t, t), Image.LANCZOS)
        tile.alpha_composite(im)
        x, y = (i % cols) * t, (i // cols) * (t + 18)
        sheet.paste(tile.convert("RGB"), (x, y))
        d.text((x + 4, y + t + 2), p.stem, fill=(255, 255, 255))
    sheet.save(out / "preview.png")


if __name__ == "__main__":
    main()
