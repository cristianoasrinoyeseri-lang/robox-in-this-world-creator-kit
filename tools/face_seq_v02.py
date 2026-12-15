"""Face image sequences for the 30 avatars (video 02).

python face_seq_v02.py head_atlas.json faces_dir out_dir
Each avatar's skin is sampled from its atlas face tile (top-right 1/8 x 1/4).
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

heads = json.load(open(sys.argv[1]))
faces, out = Path(sys.argv[2]), Path(sys.argv[3])
for name, (_, atlas_path, _) in heads.items():
    atlas = Image.open(atlas_path).convert("RGBA")
    W, H = atlas.size
    # skin: corner of the face tile (top-right), away from the printed face
    skin = atlas.getpixel((int(W * 0.875) + 3, 3))
    d = out / name; d.mkdir(parents=True, exist_ok=True)
    for i, e in enumerate(EXPR, 1):
        img = Image.new("RGBA", (512, 512), skin)
        img.alpha_composite(Image.open(faces / f"{FILES[e]}.png").convert("RGBA"))
        img.convert("RGB").resize((256, 256), Image.LANCZOS).save(d / f"f_{i:04d}.png")
    print(name, skin[:3])
json.dump({e: i for i, e in enumerate(EXPR, 1)}, open(out / "expr_index.json", "w"))
