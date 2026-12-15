"""Stitch renders/tiles/SNN_1..3 into renders/frames/SNN.jpg (1080x1920) for the given shot numbers.

python stitch_shots.py 1 2 3 ...   (or 'all')
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from stitch import stitch  # noqa: E402

TILES = Path("renders/tiles"); OUT = Path("renders/frames"); OUT.mkdir(parents=True, exist_ok=True)
PITCHES = [22, 0, -22]
args = sys.argv[1:]
if args == ["all"]:
    shots = sorted({p.stem.split("_")[0] for p in TILES.glob("S*_1.png")})
else:
    shots = [f"S{int(a):02d}" for a in args]
for s in shots:
    paths = [TILES / f"{s}_{i}.png" for i in (1, 2, 3)]
    if not all(p.exists() for p in paths):
        print("missing", s); continue
    img = stitch([(Image.open(p), pd) for p, pd in zip(paths, PITCHES)], 30, 64, (1080, 1920))
    img.save(OUT / f"{s}.jpg", quality=94)
    print("ok", s)
