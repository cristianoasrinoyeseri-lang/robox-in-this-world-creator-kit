"""Watch the Studio viewport; save a tile whenever the corner marker shows a new (shot, tile) code.

Marker: a 10x10 px frame at the viewport's top-left, color (R=shot, G=tile*50, B=200).
python watch_tiles.py out_dir
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from grab_window import find, grab  # noqa: E402

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
CROP = (367, 220, 1695, 940)
last_saved = None
prev_code = None
stable = 0
hwnd = None
while True:
    if hwnd is None:
        w = [x for x in find("Roblox Studio") if " - Roblox Studio" in x[1]]
        if not w:
            time.sleep(1); continue
        hwnd = w[0][0]
    try:
        img, ok, rect = grab(hwnd)
    except Exception:
        hwnd = None; time.sleep(0.5); continue
    vp = img.crop(CROP)
    r, g, b = vp.getpixel((4, 4))
    code = None
    if b > 170 and b < 230 and g % 50 < 8 or (b > 170 and b < 230 and g % 50 > 42):
        tile = round(g / 50)
        if 1 <= tile <= 4 and r > 0:
            code = (r, tile)
    if code and code == prev_code:
        stable += 1
    else:
        stable = 0
    prev_code = code
    if code and stable >= 2 and code != last_saved:
        name = f"S{code[0]:02d}_{code[1]}"
        vp.save(OUT / f"{name}.png")
        last_saved = code
        print("saved", name, flush=True)
    time.sleep(0.08)
