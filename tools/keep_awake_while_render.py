"""Keeps Windows from idle-sleeping while the film render runs (SetThreadExecutionState, like a video player does).
Changes no settings. Exits by itself when render_film.bat is no longer running (or after 10 hours)."""
import ctypes
import subprocess
import time

ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
k32 = ctypes.windll.kernel32
LOG = r"C:\RoboxKit\work\video06\film\keep_awake.log"


def render_running():
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "(Get-CimInstance Win32_Process | ? { $_.CommandLine -like '*video06*film*.bat*' }).Count"],
                         capture_output=True, text=True, creationflags=0x08000000).stdout.strip()   # CREATE_NO_WINDOW
    return out not in ("", "0")


t0 = time.time()
with open(LOG, "a") as f: f.write(time.strftime("%H:%M:%S") + " keep-awake on\n")
while time.time() - t0 < 10 * 3600 and render_running():
    k32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
    time.sleep(60)
k32.SetThreadExecutionState(ES_CONTINUOUS)
with open(LOG, "a") as f: f.write(time.strftime("%H:%M:%S") + " keep-awake off\n")
