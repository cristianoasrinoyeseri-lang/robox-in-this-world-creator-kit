"""ROBOX IN THIS WORLD — upload scheduler for the Studio: every finished video in upload_queue/ gets its OWN publish slot.

Slots = the clock times in work/_studio/schedule.json ({"times": ["14:00","18:00","22:00"], "per_day": 3}); if that file
does not exist the times come from the YouTube analysis (data/yt_analysis.json, best competitor posting hours).
A slot is free when no earlier upload (upload_queue/uploaded.json) already uses it and it is >= 25 min in the future.
The video is uploaded right away and SCHEDULED on YouTube for its slot time, so it goes public exactly then
(the PC does not need to be on at publish time).

  python studio_sched.py plan        -> which queued video gets which slot (no upload)
  python studio_sched.py tick        -> upload + schedule everything in the queue (stops on the first error)
  python studio_sched.py times       -> the slot times in use and where they come from
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import youtube_upload as yu  # noqa: E402

KIT = yu.KIT
CFG = KIT / "work" / "_studio" / "schedule.json"
ANALYSIS = KIT / "data" / "yt_analysis.json"
LOCK = KIT / "work" / "_studio" / "locks" / "upload.lock"
DEFAULT_TIMES = ["14:00", "18:00", "22:00"]


def slot_times() -> tuple[list[str], str]:
    if CFG.exists():
        try:
            c = json.loads(CFG.read_text(encoding="utf-8"))
            t = [x for x in c.get("times", []) if x][: int(c.get("per_day", 99))]
            if t: return sorted(t), str(CFG)
        except Exception: pass
    if ANALYSIS.exists():
        try:
            d = json.loads(ANALYSIS.read_text(encoding="utf-8"))
            hour = defaultdict(list)
            for c in d["channels"].values():
                if c.get("ours"): continue
                for r in c.get("rows", []):
                    if 0 < r.get("dur", 0) <= 180 and r.get("vpd") is not None and r.get("hour_ist") is not None: hour[r["hour_ist"]].append(r["vpd"])
            med = lambda xs: sorted(xs)[len(xs) // 2]
            best = sorted((h for h, v in hour.items() if len(v) >= 4), key=lambda h: -med(hour[h]))
            pick = []
            for h in best:                       # 3 slots at least 3 h apart
                if all(abs(h - p) >= 3 for p in pick): pick.append(h)
                if len(pick) == 3: break
            if pick: return [f"{h:02d}:00" for h in sorted(pick)], "data/yt_analysis.json (best competitor hours, Istanbul time)"
        except Exception: pass
    return DEFAULT_TIMES, "default"


def taken() -> set[str]:
    hist = json.loads(yu.LOG.read_text(encoding="utf-8")) if yu.LOG.exists() else []
    return {h["when"] for h in hist if h.get("ok") and h.get("when")}


def gap_hours() -> float:
    """schedule.json {"mode": "gap", "gap_hours": 1}: every video goes public gap_hours after it was finished AND
    gap_hours after the previous video (0 = fixed daily slot times)."""
    try:
        c = json.loads(CFG.read_text(encoding="utf-8"))
        return float(c.get("gap_hours", 1)) if c.get("mode") == "gap" else 0.0
    except Exception: return 0.0


def _ceil5(t: dt.datetime) -> dt.datetime:
    t = t.replace(second=0, microsecond=0)
    return t + dt.timedelta(minutes=(-t.minute) % 5)


def plan_gap(gap: float, now: dt.datetime) -> list[dict]:
    used = [dt.datetime.strptime(w, "%Y-%m-%d %H:%M") for w in taken()]
    last = max(used) if used else None
    out = []
    for item in yu.queue():
        done = dt.datetime.fromtimestamp(Path(item["file"]).stat().st_mtime)      # when the agent finished the video
        cands = [done + dt.timedelta(hours=gap), now + dt.timedelta(minutes=yu.MIN_AHEAD)]
        if last: cands.append(last + dt.timedelta(hours=gap))
        w = _ceil5(max(cands)); last = w
        out.append({**item, "when": w})
    return out


def plan(now: dt.datetime | None = None) -> list[dict]:
    now = now or dt.datetime.now()
    g = gap_hours()
    if g > 0: return plan_gap(g, now)
    times, _ = slot_times(); used = taken(); q = yu.queue(); out = []
    day = now.date()
    while len(out) < len(q) and day < now.date() + dt.timedelta(days=60):
        for t in times:
            h, m = map(int, t.split(":"))
            w = dt.datetime.combine(day, dt.time(h, m))
            if w < now + dt.timedelta(minutes=yu.MIN_AHEAD) or w.strftime("%Y-%m-%d %H:%M") in used: continue
            if len(out) == len(q): break
            out.append({**q[len(out)], "when": w})
        day += dt.timedelta(days=1)
    return out


def plan_text() -> str:
    p = plan(); times, src = slot_times(); g = gap_hours()
    head = (f"mode: every video goes public {g:g} h after it is finished and {g:g} h after the previous one" if g > 0
            else f"slot times {', '.join(times)}  (from {src})")
    if not p: return head + "\nupload queue is empty"
    return head + "\n" + "\n".join(f"{x['when']:%a %d %b %H:%M}  <-  {Path(x['file']).name}  |  {x['title']}" for x in p)


def tick(headless=True, log=print) -> list[dict]:
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    if LOCK.exists() and time.time() - LOCK.stat().st_mtime < 3600: return [{"error": "another upload is running"}]
    LOCK.write_text(str(time.time()))
    try:
        p = plan()
        if not p: return []
        pw, ctx, page = yu._open(headless); res = []
        try:
            ok, name = yu._logged_in(page)
            if not ok: return [{"error": name or "not logged in", "screenshot": yu._shot(page, "login")}]
            for x in p:
                r = {"file": Path(x["file"]).name, "title": x["title"], "when": x["when"].strftime("%Y-%m-%d %H:%M")}
                try:
                    r.update(yu.upload_one(page, x, x["when"], log)); r["ok"] = True
                    yu.DONE.mkdir(parents=True, exist_ok=True)
                    for f in (Path(x["file"]), Path(x["file"]).with_suffix(".json")):
                        if f.exists(): shutil.move(str(f), yu.DONE / f.name)
                    hist = json.loads(yu.LOG.read_text(encoding="utf-8")) if yu.LOG.exists() else []
                    hist.append({**r, "uploaded_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "channel": name})
                    yu.LOG.write_text(json.dumps(hist, ensure_ascii=False, indent=1), encoding="utf-8")
                    log(f"scheduled {r['file']} for {r['when']}")
                except Exception as e:
                    r.update({"ok": False, "error": str(e)[:300], "screenshot": yu._shot(page, "error")}); res.append(r); break
                res.append(r)
        finally:
            yu._close(pw, ctx)
        return res
    finally:
        LOCK.unlink(missing_ok=True)


if __name__ == "__main__":
    a = sys.argv[1:] or ["plan"]
    if a[0] == "plan": print(plan_text())
    elif a[0] == "times": t, s = slot_times(); print(", ".join(t), "|", s)
    elif a[0] == "tick":
        res = tick(headless="show" not in a)
        print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
