"""Face pack v2 from the user's Roblox face export (OneDrive\\Belgeler\\Part###_diff.png, full-face decals).

python face_seq_v04.py            -> assets/faces_v2/<expr>.png + assets/faceseq_v2/<Avatar>/f_####.png + expr_index.json
The expression NAMES are the same as the v1 pack (so faces()/key_face() keep working) plus extra ones.
"""
import json
import shutil
from pathlib import Path

from PIL import Image

SRC = Path(r"%USERPROFILE%\Documents")
KIT = Path(__file__).resolve().parent.parent
OUT_FACES = KIT / "assets" / "faces_v2"
OUT_SEQ = KIT / "assets" / "faceseq_v2"

# expression -> Part number (picked by eye from the labelled sheet)
PICK = {
    # subtle, shaded faces only (owner's choice: like 290 / 330 / 394 / 428) — NO exaggerated cartoon faces
    # removed by the owner: 402 (small teary eyes), 1467 (glare), 1495 (tired)
    "normal": 436, "normal_c": 440, "smile2": 442, "smile2_c": 440, "blush": 442, "laugh": 380,
    "surprised": 398, "surprised_c": 440, "sleepy": 384, "unsure": 396, "unsure_c": 440, "cry": 394,
    "cry_c": 394, "angry": 1499, "angry_c": 1499, "xd": 380, "pleading": 346, "annoyed": 378, "kiss": 382,
    "rage": 388, "smug": 330, "sob": 394, "happy": 442, "worried": 346,
    "panic": 332, "scared": 428, "sus": 1415, "hmm": 1489, "wonder": 398, "blank": 400,
    "calm": 290, "nervous": 1415,
    # added by the owner: big black-dot eyes (298), dot eyes + smile (336), round eyes small open mouth (342)
    "stare": 298, "stare_smile": 336, "gasp": 342,
}
EXPR = list(PICK)

heads = json.load(open(KIT / "work" / "preview" / "head_atlas.json"))
OUT_FACES.mkdir(parents=True, exist_ok=True)
for e, k in PICK.items():
    shutil.copy2(SRC / f"Part{k}_diff.png", OUT_FACES / f"{e}.png")
for name, (_, atlas_path, _) in heads.items():
    atlas_path = atlas_path.replace(r"%USERPROFILE%\Documents\RobloxExport\av30", str(KIT / "assets" / "av30"))
    atlas = Image.open(atlas_path).convert("RGBA")
    W, H = atlas.size
    skin = atlas.getpixel((int(W * 0.875) + 3, 3))
    d = OUT_SEQ / name; d.mkdir(parents=True, exist_ok=True)
    for i, e in enumerate(EXPR, 1):
        img = Image.new("RGBA", (512, 512), skin)
        f = Image.open(OUT_FACES / f"{e}.png").convert("RGBA").resize((512, 512), Image.LANCZOS)
        img.alpha_composite(f)
        img.convert("RGB").resize((256, 256), Image.LANCZOS).save(d / f"f_{i:04d}.png")
json.dump({e: i for i, e in enumerate(EXPR, 1)}, open(OUT_SEQ / "expr_index.json", "w"), indent=0)
print(len(heads), "avatars x", len(EXPR), "expressions ->", OUT_SEQ)
