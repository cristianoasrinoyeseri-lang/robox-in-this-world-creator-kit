"""Render a time-driven HTML animation (the page defines render(t) and window.TL) to PNG frames with headless Chromium.

  python render_html.py <page.html> <out_dir> <seconds> [fps=30] [timeline.json] [--stills 1,5,9]
The page must be 1080x1920 and expose render(t) (t in seconds)."""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

a = [x for x in sys.argv[1:] if not x.startswith("--")]
html, out, secs = Path(a[0]).resolve(), Path(a[1]), float(a[2])
fps = int(a[3]) if len(a) > 3 else 30
tl = json.loads(Path(a[4]).read_text(encoding="utf-8")) if len(a) > 4 and a[4] != "-" else None
stills = [float(x) for x in sys.argv[sys.argv.index("--stills") + 1].split(",")] if "--stills" in sys.argv else None
out.mkdir(parents=True, exist_ok=True)
with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1080, "height": 1920})
    if tl: pg.add_init_script(f"window.TL = {json.dumps(tl)};")
    pg.goto(html.as_uri()); pg.wait_for_timeout(600)
    times = stills if stills else [i / fps for i in range(int(secs * fps))]
    for i, t in enumerate(times):
        pg.evaluate(f"render({t})")
        pg.screenshot(path=str(out / (f"still_{t:05.2f}.png" if stills else f"f_{i:05d}.png")))
    b.close()
print(f"{len(times)} images -> {out}")
