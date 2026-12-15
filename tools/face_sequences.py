"""Per-character face image sequences (skin tile + expression) for Blender.

python face_sequences.py export_dir faces_dir out_dir
Writes out_dir/<Char>/f_0001.png ... in EXPR order (index = frame number).
"""
import json
import sys
from pathlib import Path

from PIL import Image

EXPR = ["normal", "normal_c", "smile2", "smile2_c", "blush", "laugh", "surprised", "surprised_c", "sleepy",
        "unsure", "unsure_c", "cry", "cry_c", "angry", "angry_c", "xd", "pleading", "annoyed", "kiss",
        "rage", "smug", "sob", "happy", "worried"]
FILES = {"normal": "s2_1", "cry": "s2_2", "smile2": "s2_3", "blush": "s2_4", "angry": "s2_5", "laugh": "s2_6",
         "surprised": "s2_7", "sleepy": "s2_8", "unsure": "s2_9", "xd": "s1_1", "pleading": "s1_2", "annoyed": "s1_3",
         "kiss": "s1_4", "rage": "s1_5", "smug": "s1_6", "sob": "s1_7", "happy": "s1_8", "worried": "s1_9",
         "normal_c": "s3_1", "cry_c": "s3_2", "smile2_c": "s3_3", "angry_c": "s3_5", "surprised_c": "s3_7", "unsure_c": "s3_9"}
CHARS = ["Leo", "Mia", "Mom", "Dad", "Max", "Grandma", "Kid1", "Kid2", "Kid3"]
TILE = (896, 0, 1024, 128)  # in a 1024x512 atlas (top-right)

exp, faces, out = map(Path, sys.argv[1:4])
for c in CHARS:
    atlas = Image.open(exp / f"{c}1_diff.png").convert("RGBA")
    W, H = atlas.size
    sx, sy = W / 1024, H / 512
    tile = tuple(int(v * (sx if i % 2 == 0 else sy)) for i, v in enumerate(TILE))
    skin = atlas.getpixel((tile[0] + 3, tile[1] + 3))
    size = (tile[2] - tile[0], tile[3] - tile[1])
    d = out / c; d.mkdir(parents=True, exist_ok=True)
    for i, e in enumerate(EXPR, 1):
        img = Image.new("RGBA", (512, 512), skin)
        f = Image.open(faces / f"{FILES[e]}.png").convert("RGBA")
        img.alpha_composite(f)
        img.convert("RGB").resize((256, 256), Image.LANCZOS).save(d / f"f_{i:04d}.png")
    print(c, "skin", skin[:3], "tile", tile)
json.dump({e: i for i, e in enumerate(EXPR, 1)}, open(out / "expr_index.json", "w"))
