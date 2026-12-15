"""Shut the PC down when the work is over: no Blender running AND nothing written in the kit for IDLE_MIN minutes
(render finished, or the AI stopped because its limit ran out). Gives a 5-minute Windows warning.
Cancel: create the file work/NO_SHUTDOWN, or run `shutdown /a` during the warning."""
import os
import subprocess
import time

KIT = r"C:\RoboxKit"
WATCH = [os.path.join(KIT, d) for d in ("work", "tools", "blender", "scripts", "mcp", "data")]
IDLE_MIN = 30
LOG = os.path.join(KIT, "work", "auto_shutdown.log")
STOP = os.path.join(KIT, "work", "NO_SHUTDOWN")


def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")


def blender_running():
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq blender.exe", "/NH"], capture_output=True, text=True).stdout
    return "blender.exe" in out.lower()


def newest_write():
    t = 0.0
    for root in WATCH:
        for dp, dn, fn in os.walk(root):
            for name in fn:
                if name == "auto_shutdown.log": continue
                try: t = max(t, os.stat(os.path.join(dp, name)).st_mtime)
                except OSError: pass
    return t


def main():
    log("watcher started (idle limit %d min)" % IDLE_MIN)
    while True:
        if os.path.exists(STOP):
            log("NO_SHUTDOWN found - watcher stopped"); return
        idle = (time.time() - newest_write()) / 60
        if not blender_running() and idle >= IDLE_MIN:
            log("idle %.0f min, no blender -> shutdown in 5 min" % idle)
            subprocess.run(["shutdown", "/s", "/t", "300", "/c",
                            "RoboxKit: render/work finished - PC shuts down in 5 min (cancel: shutdown /a)"])
            return
        time.sleep(120)


if __name__ == "__main__":
    main()
