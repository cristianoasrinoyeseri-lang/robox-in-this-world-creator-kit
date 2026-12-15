"""Screen recording for tutorial segments: ffmpeg gdigrab of the whole desktop (no system cursor) + a mouse log
(position + left button, 60 Hz) so the edit can draw a big animated cursor and click ripples.

  python screen_record.py <out_dir> <seconds> [fps=30]
     -> <out_dir>/screen.mp4, <out_dir>/mouse.json  ([{t, x, y, down}], physical pixels), <out_dir>/STOP to end early"""
import ctypes
import json
import subprocess
import sys
import time
from pathlib import Path

FF = r"ffmpeg"
try: ctypes.windll.shcore.SetProcessDpiAwareness(2)      # physical pixels, same as gdigrab
except Exception: pass
u32 = ctypes.windll.user32


class PT(ctypes.Structure): _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
secs = float(sys.argv[2]); fps = int(sys.argv[3]) if len(sys.argv) > 3 else 30
w, h = u32.GetSystemMetrics(0), u32.GetSystemMetrics(1)
stop = out / "STOP"; stop.unlink(missing_ok=True)
ff = subprocess.Popen([FF, "-hide_banner", "-loglevel", "error", "-y", "-f", "gdigrab", "-framerate", str(fps), "-draw_mouse", "0",
                       "-offset_x", "0", "-offset_y", "0", "-video_size", f"{w}x{h}", "-i", "desktop", "-t", str(secs),
                       "-c:v", "libx264", "-preset", "ultrafast", "-crf", "16", "-pix_fmt", "yuv420p", str(out / "screen.mp4")],
                      stdin=subprocess.PIPE, creationflags=0x08000000)
t0 = time.perf_counter(); log = []; p = PT()
while ff.poll() is None:
    t = time.perf_counter() - t0
    u32.GetCursorPos(ctypes.byref(p))
    log.append({"t": round(t, 3), "x": p.x, "y": p.y, "down": bool(u32.GetAsyncKeyState(0x01) & 0x8000)})
    if stop.exists():
        try: ff.stdin.write(b"q"); ff.stdin.flush()
        except Exception: pass
        stop.unlink(missing_ok=True)
    time.sleep(1 / 60)
(out / "mouse.json").write_text(json.dumps({"w": w, "h": h, "fps": fps, "samples": log}), encoding="utf-8")
clicks = sum(1 for a, b in zip(log, log[1:]) if b["down"] and not a["down"])
print(f"recorded {log[-1]['t'] if log else 0:.1f} s, {w}x{h}, {clicks} clicks -> {out}")
