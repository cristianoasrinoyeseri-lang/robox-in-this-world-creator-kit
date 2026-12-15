"""ROBOX IN THIS WORLD temperature guard (the owner asked for it): if the CPU (ACPI thermal zone) or the GPU stays at or above the
limit for 1 minute, Windows is shut down in 60 s (cancel with:  shutdown /a ).

  pythonw temp_guard.py [limit_c=90]       -> runs until stopped; log + status in work/_studio/temp_guard.log / temp_guard.json
Limit comes from work/_studio/limits.json {"shutdown_c": 90} when present (the Studio exe writes it)."""
import datetime as dt
import json
import os
import subprocess
import sys
import time
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
ST = KIT / "work" / "_studio"; ST.mkdir(parents=True, exist_ok=True)
LOG = ST / "temp_guard.log"; STATUS = ST / "temp_guard.json"; PIDF = ST / "temp_guard.pid"
NOWIN = 0x08000000
CHECK_S, HOLD_N = 15, 4          # 4 readings x 15 s = 1 minute above the limit


def limit(default):
    try: return float(json.loads((ST / "limits.json").read_text(encoding="utf-8-sig")).get("shutdown_c", default))
    except Exception: return default


def temps():
    out = {}
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "Get-CimInstance Win32_PerfFormattedData_Counters_ThermalZoneInformation | "
                            "ForEach-Object { [math]::Round($_.HighPrecisionTemperature/10 - 273.15,1) }"],
                           capture_output=True, text=True, timeout=30, creationflags=NOWIN)
        v = [float(x.replace(",", ".")) for x in r.stdout.split() if x.strip()]
        if v: out["cpu"] = max(v)
    except Exception: pass
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=10, creationflags=NOWIN)
        out["gpu"] = float(r.stdout.strip().splitlines()[0])
    except Exception: pass
    return out


def log(m):
    with open(LOG, "a", encoding="utf-8") as f: f.write(f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} {m}\n")


def main():
    default = float(sys.argv[1].split("=")[-1]) if len(sys.argv) > 1 else 90.0
    PIDF.write_text(str(os.getpid()))
    hot = 0; peak = 0.0
    log(f"guard started, limit {limit(default)} C")
    while True:
        lim = limit(default); t = temps(); m = max(t.values()) if t else 0.0; peak = max(peak, m)
        hot = hot + 1 if m >= lim else 0
        STATUS.write_text(json.dumps({"time": f"{dt.datetime.now():%H:%M:%S}", **t, "limit": lim, "hot_readings": hot,
                                      "peak": peak, "pid": os.getpid()}), encoding="utf-8")
        if hot >= HOLD_N:
            log(f"TOO HOT {t} >= {lim} C for 1 min -> shutdown in 60 s (cancel: shutdown /a)")
            subprocess.run(["shutdown", "/s", "/t", "60", "/c", f"ROBOX IN THIS WORLD: PC too hot ({m:.0f} C). Cancel: shutdown /a"], creationflags=NOWIN)
            return
        time.sleep(CHECK_S)


if __name__ == "__main__":
    main()
