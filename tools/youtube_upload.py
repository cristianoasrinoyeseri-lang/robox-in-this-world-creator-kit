"""ROBOX IN THIS WORLD — YouTube upload + schedule through YouTube Studio with the owner's own browser cookies.

Setup (once): log in to YouTube in your browser, export the cookies of youtube.com with a cookies.txt / Cookie-Editor
extension and save them as  secrets/youtube_cookies.txt  (Netscape format) or  secrets/youtube_cookies.json.
The cookies give full access to the account: never share, print or upload them. This module never prints cookie values.

Queue: put finished videos in upload_queue/ (oldest file goes first). Optional <video>.json next to it:
    {"title": "...", "description": "...", "made_for_kids": false}
CLI:  python youtube_upload.py check
      python youtube_upload.py plan today=2 tomorrow=2
      python youtube_upload.py run today=2 tomorrow=2 [times=13:00,19:00] [show]
"""
from __future__ import annotations

import datetime as dt
import json
import re
import shutil
import sys
import time
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
SECRETS = KIT / "secrets"
PROFILE = SECRETS / "yt_profile"            # persistent browser profile: keeps the cookies Google rotates
QUEUE = KIT / "upload_queue"
DONE = QUEUE / "done"
LOG = QUEUE / "uploaded.json"
SHOTS = KIT / "work" / "_youtube"
DEFAULT_TAGS = "#shorts #roblox #robloxstory #robloxanimation #robox"
DEFAULT_DESC = "In this world... 🌍\nSubscribe to ROBOX IN THIS WORLD for more Roblox stories!\n\n" + DEFAULT_TAGS
WINDOW = (11, 21)       # spread a day's videos between 11:00 and 21:00 (local time)
MIN_AHEAD = 25          # YouTube needs the publish time in the future: never schedule sooner than this (minutes)


# ------------------------------------------------------------------ cookies
def cookie_file() -> Path | None:
    for n in ("youtube_cookies.txt", "youtube_cookies.json", "cookies.txt", "cookies.json"):
        if (SECRETS / n).exists():
            return SECRETS / n
    return None


def load_cookies(path: Path) -> list[dict]:
    """Netscape cookies.txt or a JSON export (Cookie-Editor / EditThisCookie) -> Playwright cookies (google/youtube only)."""
    out = []
    txt = path.read_text(encoding="utf-8", errors="ignore").strip()
    if txt.startswith("[") or txt.startswith("{"):
        data = json.loads(txt)
        data = data.get("cookies", data) if isinstance(data, dict) else data
        ss = {"no_restriction": "None", "none": "None", "lax": "Lax", "strict": "Strict"}
        for c in data:
            d = {"name": c["name"], "value": c["value"], "domain": c["domain"], "path": c.get("path", "/"),
                 "secure": bool(c.get("secure", False)), "httpOnly": bool(c.get("httpOnly", False))}
            exp = c.get("expirationDate", c.get("expires"))
            if exp and float(exp) > 0: d["expires"] = float(exp)
            s = ss.get(str(c.get("sameSite", "")).lower())
            if s: d["sameSite"] = s
            if s == "None": d["secure"] = True
            out.append(d)
    else:
        for line in txt.splitlines():
            http_only = line.startswith("#HttpOnly_")
            if http_only: line = line[len("#HttpOnly_"):]
            if not line or line.startswith("#"): continue
            p = line.split("\t")
            if len(p) < 7: continue
            d = {"name": p[5], "value": p[6], "domain": p[0], "path": p[2], "secure": p[3].upper() == "TRUE", "httpOnly": http_only}
            if p[4].isdigit() and int(p[4]) > 0: d["expires"] = float(p[4])
            out.append(d)
    out = [c for c in out if any(k in c["domain"] for k in ("youtube.com", "google.com"))]
    # force the English Studio UI (stable labels + date format): hl=en inside PREF
    pref = next((c for c in out if c["name"] == "PREF" and "youtube.com" in c["domain"]), None)
    if pref:
        kv = [x for x in pref["value"].split("&") if x and not x.startswith("hl=")]
        pref["value"] = "&".join(kv + ["hl=en"])
    else:
        out.append({"name": "PREF", "value": "hl=en", "domain": ".youtube.com", "path": "/", "secure": True, "httpOnly": False})
    return out



# ------------------------------------------------------------------ metadata (title / description / hashtags / tags per video)
SCRIPTS = KIT / "scripts"
BASE_TAGS = ["#shorts", "#roblox", "#inthisworld", "#robloxstory", "#robloxanimation"]
_STOPW = set("""about after again also always another because before being between both could does doing down during each every
everyone everybody nobody from have having into just like more most must never only other over same should some such than that
their them then there these they thing think this those through under until very want were what when where which while with
would your yours world town roblox story shorts video""".split())


def _script_for(video: Path | None = None, slug: str = "") -> Path | None:
    if slug and (SCRIPTS / f"{slug}_script.md").exists(): return SCRIPTS / f"{slug}_script.md"
    if not video: return None
    vw = set(re.findall(r"[a-z]{3,}", video.stem.lower()))
    best, bs = None, 0.0
    for f in SCRIPTS.glob("*_script.md"):
        t = f.read_text(encoding="utf-8-sig", errors="ignore")
        m = re.search(r"\*\*Upload title:\*\*\s*(.+)", t) or re.search(r"^#\s*(.+)$", t, re.M)
        tw = set(re.findall(r"[a-z]{3,}", (m.group(1) if m else "").lower()))
        sc = len(vw & tw) / max(1, len(vw | tw))
        if f.stem.replace("_script", "") in video.stem.lower(): sc = 1.0
        if sc > bs: best, bs = f, sc
    return best if bs >= 0.35 else None


def make_metadata(video: str | Path | None = None, slug: str = "", title: str = "") -> dict:
    """Title + description + hashtags + tags, from the video's script (scripts/<slug>_script.md) when there is one."""
    vp = Path(video) if video else None
    sf = _script_for(vp, slug)
    hook = rule = up = ""
    if sf:
        t = sf.read_text(encoding="utf-8-sig", errors="ignore")
        m = re.search(r"\*\*Upload title:\*\*\s*(.+)", t); up = m.group(1).strip() if m else ""
        m = re.search(r"\*\*Rule:\*\*\s*(.+)", t); rule = m.group(1).strip() if m else ""
        m = re.search(r"```\s*\n(.+?)\n(.+?)\n", t); hook = m.group(1).strip() if m else ""
        if not up:                                   # older scripts: # Video 01 — "Title 😶"
            q = re.search(r'^#.*?"(.+?)"', t, re.M)
            if q: up = q.group(1).strip() + " #roblox #robloxstory"
        if not rule and m: rule = m.group(2).strip()   # older scripts have the rule in Turkish (Kural): use the 2nd voice line
    title = (title or up or (re.sub(r"[_\-]+", " ", vp.stem).strip() if vp else "In this world...")).strip()
    plain = re.sub(r"#\w+", "", title).strip()
    weak = _STOPW | {"thinks", "think", "turn", "turns", "first", "start", "starts", "people", "make", "made", "gets", "goes", "going",
                     "know", "knew", "says", "said", "look", "looks", "take", "takes", "came", "come", "leo", "jake", "max", "mom", "dad"}
    def cands(text):
        return [w.lower() for w in re.findall(r"[A-Za-z]{4,}", text) if w.lower() not in weak and not w.lower().endswith("ly")]
    tw, rw = cands(plain), cands(rule)
    topic = []
    for w in tw + sorted(rw, key=lambda x: -len(x)):     # title words first, then the strongest (longest) rule words
        if w not in topic: topic.append(w)
    topic_tags = ["#" + w for w in topic[:2]]
    tags_line = " ".join(dict.fromkeys(BASE_TAGS + topic_tags))     # max ~8 hashtags (YouTube ignores all of them above 15)
    if "#" not in title and len(title) < 80: title = f"{title} #roblox #inthisworld"
    lines = []
    if hook: lines.append(hook)
    if rule and rule.lower() not in hook.lower():
        lines.append(re.sub(r"^In this world,\s*", "", rule)[0:1].upper() + re.sub(r"^In this world,\s*", "", rule)[1:])
    lines += ["", "Would YOU survive in this world? Tell me in the comments 👇",
              "🔔 Subscribe to ROBOX IN THIS WORLD for a new \"In this world\" Roblox story every day!", "", tags_line]
    tags = ["in this world", "in this world roblox", "roblox story", "roblox animation", "roblox shorts", "leos world"] + topic[:5]
    return {"title": title[:100], "description": "\n".join(lines)[:4900], "tags": tags, "script": sf.name if sf else None}

# ------------------------------------------------------------------ queue + plan
def queue() -> list[dict]:
    QUEUE.mkdir(parents=True, exist_ok=True)
    items = []
    for v in sorted(QUEUE.glob("*.mp4"), key=lambda p: p.stat().st_mtime):
        meta = {}
        j = v.with_suffix(".json")
        if j.exists():
            try: meta = json.loads(j.read_text(encoding="utf-8"))
            except Exception: meta = {}
        if not meta.get("description"):          # no metadata yet -> generate it from the script and save it next to the video
            gen = make_metadata(v, meta.get("slug", ""), meta.get("title", ""))
            meta = {**gen, **{k: x for k, x in meta.items() if x}}
            j.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        items.append({"file": str(v), "title": meta["title"][:100], "description": meta["description"],
                      "tags": meta.get("tags", []), "made_for_kids": bool(meta.get("made_for_kids", False))})
    return items


def add_to_queue(video: str, title: str = "", description: str = "", slug: str = "") -> str:
    src = Path(video)
    if not src.exists(): return f"not found: {video}"
    QUEUE.mkdir(parents=True, exist_ok=True)
    dst = QUEUE / src.name
    shutil.copy2(src, dst); dst.touch()
    meta = make_metadata(src, slug, title)
    if description: meta["description"] = description
    meta["slug"] = slug
    dst.with_suffix(".json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    return f"queued {dst.name} (script: {meta['script'] or 'none'})\nTITLE: {meta['title']}\n{meta['description']}"


def _day_times(day: dt.date, n: int, now: dt.datetime, fixed: list[str] | None = None) -> list[dt.datetime]:
    if n <= 0: return []
    earliest = now + dt.timedelta(minutes=MIN_AHEAD)
    if fixed:
        ts = [dt.datetime.combine(day, dt.time(*map(int, t.split(":")))) for t in fixed]
    else:
        a, b = WINDOW
        ts = [dt.datetime.combine(day, dt.time(a)) + dt.timedelta(hours=(b - a) * (i + 0.5) / n) for i in range(n)]
    ts = [t.replace(minute=(t.minute // 15) * 15, second=0, microsecond=0) for t in ts]
    if any(t < earliest for t in ts):          # today and some slots already passed: spread over what's left of the day
        start = earliest + dt.timedelta(minutes=(15 - earliest.minute % 15) % 15)
        start = start.replace(second=0, microsecond=0)
        end = max(dt.datetime.combine(day, dt.time(23, 15)), start + dt.timedelta(minutes=15 * n))
        step = (end - start) / n
        ts = [start + step * i for i in range(n)]
        ts = [t.replace(minute=(t.minute // 15) * 15, second=0, microsecond=0) for t in ts]
        ts = [max(t, start) for t in ts]
        for i in range(1, n):                   # keep them at least 15 min apart after rounding
            if ts[i] <= ts[i - 1]: ts[i] = ts[i - 1] + dt.timedelta(minutes=15)
    return ts


def plan(today: int = 0, tomorrow: int = 0, day_after: int = 0, times: str = "", now: dt.datetime | None = None) -> list[dict]:
    """Which queued video goes out when. times='13:00,19:00' = fixed clock times for every day (only that many per day)."""
    now = now or dt.datetime.now()
    fixed = [t.strip() for t in times.split(",") if t.strip()] or None
    slots = []
    for k, n in enumerate((today, tomorrow, day_after)):
        d = now.date() + dt.timedelta(days=k)
        use = fixed[:n] if fixed else None
        slots += _day_times(d, n, now, use if use and len(use) == n else None)
    q = queue()
    out = []
    for i, t in enumerate(slots):
        out.append({"when": t, **(q[i] if i < len(q) else {"file": None, "title": "(queue empty)"})})
    return out


def plan_text(p: list[dict]) -> str:
    if not p: return "nothing planned (give today=/tomorrow= counts)"
    rows = [f"{x['when']:%a %d %b %H:%M}  ->  {Path(x['file']).name if x['file'] else 'NO VIDEO (queue empty)'}  |  {x['title']}" for x in p]
    missing = sum(1 for x in p if not x["file"])
    return "\n".join(rows) + (f"\n!! {missing} slot(s) have no video: add more to {QUEUE}" if missing else "")


# ------------------------------------------------------------------ browser
def _open(headless=True):
    from playwright.sync_api import sync_playwright
    cf = cookie_file()
    if not cf and not PROFILE.exists():
        raise RuntimeError(f"no cookies: export your YouTube cookies to {SECRETS / 'youtube_cookies.txt'} (see the module doc)")
    pw = sync_playwright().start()
    PROFILE.mkdir(parents=True, exist_ok=True)
    ua = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
          "Chrome/142.0.0.0 Safari/537.36")      # a normal Chrome UA: 'HeadlessChrome' gets the 'unsupported browser' page
    ctx = pw.chromium.launch_persistent_context(str(PROFILE), headless=headless, locale="en-US", viewport={"width": 1400, "height": 950},
                                                user_agent=ua, args=["--disable-blink-features=AutomationControlled"])
    seeded = PROFILE / ".seeded"
    if cf and (not seeded.exists() or cf.stat().st_mtime > seeded.stat().st_mtime):   # new cookie export -> load it
        ctx.add_cookies(load_cookies(cf)); seeded.write_text(str(time.time()))
    else:   # keep the UI in English even with the stored profile
        ctx.add_cookies([{"name": "PREF", "value": "hl=en", "domain": ".youtube.com", "path": "/", "secure": True}])
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.set_default_timeout(45000)
    return pw, ctx, page


def _close(pw, ctx):
    try: ctx.close()
    finally: pw.stop()


def _shot(page, name) -> str:
    SHOTS.mkdir(parents=True, exist_ok=True)
    p = SHOTS / f"{time.strftime('%H%M%S')}_{name}.png"
    try: page.screenshot(path=str(p))
    except Exception: return ""
    return str(p)


def _logged_in(page) -> tuple[bool, str]:
    page.goto("https://studio.youtube.com/?hl=en", wait_until="domcontentloaded")
    for _ in range(40):
        if "accounts.google.com" in page.url or "ServiceLogin" in page.url:
            return False, "not logged in (cookies expired or wrong account): export fresh cookies"
        skip = page.get_by_text("SKIP TO YOUTUBE STUDIO", exact=False)      # "unsupported browser" screen of the automated browser
        if skip.count() and skip.first.is_visible():
            skip.first.click(); time.sleep(2); continue
        if page.locator("#avatar-btn").count():
            break
        time.sleep(0.5)
    time.sleep(2)
    name = ""
    for sel in ("#entity-name", "ytcp-navigation-drawer #channel-title", ".entity-name"):
        try:
            if page.locator(sel).count():
                name = page.locator(sel).first.inner_text(timeout=4000).strip(); break
        except Exception: pass
    return ("studio.youtube.com" in page.url), name


def check_login(headless=True) -> dict:
    pw, ctx, page = _open(headless)
    try:
        ok, name = _logged_in(page)
        return {"ok": ok, "channel": name, "url": page.url.split("?")[0], "screenshot": _shot(page, "login")}
    finally:
        _close(pw, ctx)


def _click_first(page, sels, timeout=8000) -> bool:
    end = time.time() + timeout / 1000
    while time.time() < end:
        for s in sels:
            loc = page.locator(s)
            if loc.count() and loc.first.is_visible():
                loc.first.click(); return True
        time.sleep(0.3)
    return False


def _set_text(page, sel, text):
    box = page.locator(sel).first
    box.wait_for(state="visible"); box.click()
    page.keyboard.press("Control+A"); page.keyboard.press("Backspace")
    page.keyboard.insert_text(text)


def upload_one(page, item: dict, when: dt.datetime | None, log=print) -> dict:
    """Upload one video in the Studio upload dialog and schedule it (when=None -> publish now as Public)."""
    page.goto("https://www.youtube.com/upload?hl=en", wait_until="domcontentloaded")
    for _ in range(60):                                             # pass the 'unsupported browser' page if it still shows
        skip = page.get_by_text("SKIP TO YOUTUBE STUDIO", exact=False)
        if skip.count() and skip.first.is_visible():
            skip.first.click(); time.sleep(3)
            if "upload" not in page.url: page.goto("https://www.youtube.com/upload?hl=en", wait_until="domcontentloaded")
            continue
        if page.locator("input[type=file]").count(): break
        time.sleep(1)
    page.locator("input[type=file]").first.wait_for(state="attached", timeout=60000)
    page.locator("input[type=file]").first.set_input_files(item["file"])
    log("file selected")
    page.locator("#title-textarea #textbox").first.wait_for(state="visible", timeout=120000)
    time.sleep(1.5)
    _set_text(page, "#title-textarea #textbox", item["title"])
    _set_text(page, "#description-textarea #textbox", item["description"])
    if item.get("tags"):                       # keywords field under "Show more" (best effort: never blocks the upload)
        try:
            _click_first(page, ["ytcp-button#toggle-button", "#toggle-button"], 5000); time.sleep(0.8)
            tin = page.locator("#tags-container input#text-input, ytcp-free-text-chip-bar input, #tags-container input").first
            tin.wait_for(state="visible", timeout=6000); tin.click()
            tin.fill(", ".join(item["tags"])[:480]); tin.press("Enter"); log("tags filled")
        except Exception as e:
            log(f"tags skipped ({str(e)[:80]})")
    kid = "VIDEO_MADE_FOR_KIDS_MFK" if item.get("made_for_kids") else "VIDEO_MADE_FOR_KIDS_NOT_MFK"
    if not _click_first(page, [f'tp-yt-paper-radio-button[name="{kid}"]',
                               'tp-yt-paper-radio-button[name="NOT_MADE_FOR_KIDS"]' if not item.get("made_for_kids") else 'tp-yt-paper-radio-button[name="MADE_FOR_KIDS"]']):
        raise RuntimeError("made-for-kids option not found")
    log("details filled")
    for step in range(3):                      # Details -> Video elements -> Checks -> Visibility
        if not _click_first(page, ["#next-button"], 20000): raise RuntimeError(f"next button missing (step {step})")
        time.sleep(1.2)
    if when is None:
        if not _click_first(page, ['tp-yt-paper-radio-button[name="PUBLIC"]']): raise RuntimeError("public option not found")
    else:
        if not _click_first(page, ["#second-container-expand-button", "#schedule-radio-button"]): raise RuntimeError("schedule option not found")
        time.sleep(1)
        _click_first(page, ["#datepicker-trigger"]); time.sleep(0.8)
        din = page.locator("ytcp-date-picker tp-yt-paper-input input, ytcp-date-picker input").first
        din.wait_for(state="visible"); din.fill(f"{when:%b} {when.day}, {when.year}"); din.press("Enter"); time.sleep(0.8)
        tin = page.locator("#time-of-day-container input, ytcp-form-input-container#time-of-day-container input").first
        tin.wait_for(state="visible")
        tin.click(); tin.fill(when.strftime("%I:%M %p").lstrip("0")); tin.press("Enter"); time.sleep(0.8)
        page.keyboard.press("Escape") if page.locator("tp-yt-paper-listbox:visible").count() else None
    log("visibility set")
    url = ""
    try:
        url = page.locator("ytcp-video-info a, .video-url-fadeable a").first.get_attribute("href", timeout=15000) or ""
    except Exception: pass
    # wait for the file to finish uploading (closing the browser earlier would cancel it)
    t0 = time.time()
    while time.time() - t0 < 1800:
        lab = ""
        try: lab = page.locator("ytcp-video-upload-progress .progress-label, .progress-label").first.inner_text(timeout=3000)
        except Exception: pass
        if lab and not re.search(r"upload(ing)?\s+\d+%|uploading", lab, re.I):
            break
        time.sleep(3)
    if not _click_first(page, ["#done-button"], 20000): raise RuntimeError("schedule/publish button missing")
    time.sleep(3)
    # confirmation dialog: "Video scheduled" / "Video published"
    ok = False
    for _ in range(40):
        if page.locator("ytcp-video-share-dialog, ytcp-uploads-still-processing-dialog, #close-button").count():
            ok = True; break
        time.sleep(0.5)
    shot = _shot(page, "done")
    _click_first(page, ["ytcp-video-share-dialog #close-button", "#close-button"], 4000)
    if not ok: raise RuntimeError("no confirmation dialog after scheduling")
    return {"url": url, "screenshot": shot}


def run(today=0, tomorrow=0, day_after=0, times="", headless=True, log=print) -> list[dict]:
    p = [x for x in plan(today, tomorrow, day_after, times) if x["file"]]
    if not p: return [{"error": "nothing to upload (queue empty or counts 0)"}]
    pw, ctx, page = _open(headless)
    results = []
    try:
        ok, name = _logged_in(page)
        if not ok:
            return [{"error": name or "not logged in", "screenshot": _shot(page, "login")}]
        log(f"logged in: {name}")
        for x in p:
            r = {"file": Path(x["file"]).name, "title": x["title"], "when": x["when"].strftime("%Y-%m-%d %H:%M")}
            try:
                r.update(upload_one(page, x, x["when"], log)); r["ok"] = True
                DONE.mkdir(parents=True, exist_ok=True)
                for f in (Path(x["file"]), Path(x["file"]).with_suffix(".json")):
                    if f.exists(): shutil.move(str(f), DONE / f.name)
                hist = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else []
                hist.append({**r, "uploaded_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "channel": name})
                LOG.write_text(json.dumps(hist, ensure_ascii=False, indent=1), encoding="utf-8")
            except Exception as e:
                r.update({"ok": False, "error": str(e)[:300], "screenshot": _shot(page, "error")})
                results.append(r); break               # stop on the first failure (don't spam half-filled drafts)
            results.append(r); log(f"scheduled {r['file']} for {r['when']}")
    finally:
        _close(pw, ctx)
    return results


RUN_LOG = SHOTS / "run.log"
RUN_RESULT = SHOTS / "last_run.json"

if __name__ == "__main__":
    a = sys.argv[1:] or ["plan"]
    kw = dict(x.split("=", 1) for x in a[1:] if "=" in x)
    counts = {k: int(kw.get(k, 0)) for k in ("today", "tomorrow", "day_after")}
    if a[0] == "check":
        print(json.dumps(check_login(headless="show" not in a)))
    elif a[0] == "plan":
        print(plan_text(plan(**counts, times=kw.get("times", ""))))
    elif a[0] == "run":
        SHOTS.mkdir(parents=True, exist_ok=True)
        RUN_LOG.write_text("", encoding="utf-8"); RUN_RESULT.unlink(missing_ok=True)
        def flog(m):
            with open(RUN_LOG, "a", encoding="utf-8") as f: f.write(f"{time.strftime('%H:%M:%S')} {m}\n")
            print(m, flush=True)
        flog("start: " + " ".join(a[1:]))
        try:
            res = run(**counts, times=kw.get("times", ""), headless="show" not in a, log=flog)
        except Exception as e:
            res = [{"ok": False, "error": str(e)[:300]}]
        RUN_RESULT.write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        flog("finished")
