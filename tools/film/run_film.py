"""ROBOX IN THIS WORLD film kit — background runner: renders the segments (up to `parallel` Blenders at once), resumes from the
frames that already exist, keeps the PC awake, NEVER opens a window, then runs post.py. Status -> <film>/run_status.json.
pythonw run_film.py <film_dir> [parallel=2] [segments=all|city,br,...] [post=1]"""
import ctypes
import json
import os
import shutil
import subprocess
import sys
import time

FILM = os.path.abspath(sys.argv[1])
PAR = int(sys.argv[2]) if len(sys.argv) > 2 else 2
CFG = json.load(open(os.path.join(FILM, "film.json"), encoding="utf-8"))
SEGS = list(CFG["segments"]) if len(sys.argv) <= 3 or sys.argv[3] == "all" else sys.argv[3].split(",")
DO_POST = (sys.argv[4] != "0") if len(sys.argv) > 4 else True
KIT = r"C:\RoboxKit"
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
PY = r"python"
SRC = os.path.join(KIT, CFG.get("source_blend", r"blender\video05_ik_scene.blend"))
CNW = 0x08000000
LO = os.path.join(FILM, "frames_lo"); os.makedirs(LO, exist_ok=True)
STATUS = os.path.join(FILM, "run_status.json")


def status(**kw):
    st = json.load(open(STATUS)) if os.path.exists(STATUS) else {}
    st.update(kw); st["updated"] = time.strftime("%H:%M:%S")
    json.dump(st, open(STATUS, "w"), indent=1)


def awake():  # like a video player: no settings change, ends with the process
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)


def seg_done(seg):
    a, b = CFG["segments"][seg]
    return all(os.path.exists(os.path.join(LO, f"{f:04d}.png")) and os.path.getsize(os.path.join(LO, f"{f:04d}.png")) > 0 for f in range(a, b + 1))


for f in os.listdir(LO):                     # 0-byte placeholders of an interrupted run would be skipped forever
    p = os.path.join(LO, f)
    if os.path.getsize(p) == 0: os.remove(p)
queue = [s for s in SEGS if not seg_done(s)]
running = {}
status(state="rendering", queue=queue, running=[], started=time.strftime("%H:%M"), pid=os.getpid())
while queue or running:
    awake()
    while queue and len(running) < PAR:
        seg = queue.pop(0); src = os.path.join(FILM, f"seg_{seg}_src.blend"); shutil.copy(SRC, src)
        lg = open(os.path.join(FILM, f"log_anim_{seg}.txt"), "w")
        running[seg] = (subprocess.Popen([BLENDER, "-b", src, "--python", os.path.join(FILM, f"seg_{seg}.py"), "--", "anim"],
                                         stdout=lg, stderr=subprocess.STDOUT, creationflags=CNW), lg)
    for seg, (p, lg) in list(running.items()):
        if p.poll() is not None:
            lg.close(); del running[seg]
            status(**{f"seg_{seg}": ("done" if seg_done(seg) else f"EXITED code {p.returncode} - see log_anim_{seg}.txt")})
    status(queue=queue, running=list(running))
    time.sleep(10)
if DO_POST and all(seg_done(s) for s in CFG["segments"]):
    status(state="post")
    with open(os.path.join(FILM, "log_post.txt"), "w") as lg:
        subprocess.run([PY, os.path.join(FILM, "post.py"), FILM, "all"], stdout=lg, stderr=subprocess.STDOUT, creationflags=CNW)
    status(state="finished")
else:
    status(state="stopped - segments missing" if DO_POST else "segments rendered")
ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
