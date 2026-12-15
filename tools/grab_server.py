"""Local HTTP server: GET /grab?name=X saves the Studio viewport to tiles/X.png.

python grab_server.py out_dir [port]
Viewport crop is auto-detected once (bright region inside the Studio window).
"""
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).parent))
from grab_window import find, grab  # noqa: E402

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8767
CROP = (367, 220, 1695, 940)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        q = parse_qs(urlparse(self.path).query)
        name = q.get("name", ["frame"])[0]
        wins = [w for w in find("Roblox Studio") if " - Roblox Studio" in w[1]]
        if not wins:
            self.send_response(500); self.end_headers(); self.wfile.write(b"no window"); return
        img, ok, rect = grab(wins[0][0])
        img.crop(CROP).save(OUT / f"{name}.png")
        self.send_response(200); self.end_headers(); self.wfile.write(f"ok {name}".encode())


HTTPServer(("127.0.0.1", PORT), H).serve_forever()
