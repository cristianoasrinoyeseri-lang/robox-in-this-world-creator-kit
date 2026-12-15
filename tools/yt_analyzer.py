"""ROBOX IN THIS WORLD — YouTube analysis with the YouTube Data API v3 (owner's API key in secrets/youtube_api_key.txt or the
ROBOX_YT_API_KEY environment variable; the key is never printed).

What it measures for every channel (competitors + ours): all recent Shorts with views, views/day (velocity), like and
comment rate, duration, publish hour/weekday (Istanbul + New York time), title features (length, CAPS words, emoji,
"In this world", "but only", "everyone", numbers, questions...). Then it compares: which title patterns, lengths and
posting hours win, how often the top channels post, and what is different about our videos.

  python yt_analyzer.py analyze @Gneef @RyoRants [@more ...] [--ours UCoeDpzPqRkX6ec0u3_dmHaw] [--max 250]
  python yt_analyzer.py report            -> data/yt_report.md (also printed)
Quota: ~1 unit per 50 videos (playlistItems + videos), channels.list 1 unit. A full run of 4 channels ~ 30 units."""
import datetime as dt
import json
import math
import os
import re
import statistics as st
import sys
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

KIT = Path(r"C:\RoboxKit")
DATA = KIT / "data"; DATA.mkdir(exist_ok=True)
OUT_JSON = DATA / "yt_analysis.json"; OUT_MD = DATA / "yt_report.md"
API = "https://www.googleapis.com/youtube/v3/"
OURS = "UCoeDpzPqRkX6ec0u3_dmHaw"
DEFAULT_CHANNELS = ["@Gneef", "@RyoRants", "@Zeeflay", "@Mashles27", "@RyexRBLX", "@BeansRobloxYT"]
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")


def _key():
    k = os.environ.get("ROBOX_YT_API_KEY", "").strip()
    f = KIT / "secrets" / "youtube_api_key.txt"
    if not k and f.exists(): k = f.read_text(encoding="utf-8").strip().splitlines()[0].strip()
    if not k: raise SystemExit(f"no API key: put it (one line) in {f}")
    return k


def _get(ep, **params):
    params["key"] = _key()
    url = API + ep + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "robox-analyzer/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r: return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "ignore")
        msg = re.sub(r"key=[^&\"]+", "key=***", body)[:400]
        raise SystemExit(f"YouTube API error {e.code}: {msg}")


def _dur(iso):
    m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m: return 0
    d, h, mi, s = (int(x or 0) for x in m.groups()); return d * 86400 + h * 3600 + mi * 60 + s


def channel(handle_or_id):
    if handle_or_id.startswith("UC"):
        r = _get("channels", part="snippet,statistics,contentDetails", id=handle_or_id)
    else:
        h = handle_or_id if handle_or_id.startswith("@") else "@" + handle_or_id
        r = _get("channels", part="snippet,statistics,contentDetails", forHandle=h)
    if not r.get("items"): raise SystemExit(f"channel not found: {handle_or_id}")
    c = r["items"][0]
    return {"id": c["id"], "title": c["snippet"]["title"], "handle": c["snippet"].get("customUrl", handle_or_id),
            "subs": int(c["statistics"].get("subscriberCount", 0)), "views": int(c["statistics"].get("viewCount", 0)),
            "videos": int(c["statistics"].get("videoCount", 0)), "uploads": c["contentDetails"]["relatedPlaylists"]["uploads"]}


def videos(uploads, max_n=250):
    ids, tok = [], None
    while len(ids) < max_n:
        r = _get("playlistItems", part="contentDetails", playlistId=uploads, maxResults=50, **({"pageToken": tok} if tok else {}))
        ids += [it["contentDetails"]["videoId"] for it in r.get("items", [])]
        tok = r.get("nextPageToken")
        if not tok: break
    out = []
    for i in range(0, len(ids[:max_n]), 50):
        r = _get("videos", part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50]))
        out += r.get("items", [])
    return out


def features(v, now):
    sn, stt = v["snippet"], v.get("statistics", {})
    t = sn["title"]; pub = dt.datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))
    age = max(0.5, (now - pub).total_seconds() / 86400)
    views = int(stt.get("viewCount", 0)); likes = int(stt.get("likeCount", 0)); com = int(stt.get("commentCount", 0))
    words = re.findall(r"[A-Za-z']+", t)
    caps = [w for w in words if len(w) > 1 and w.isupper()]
    ist = pub + dt.timedelta(hours=3); ny = pub - dt.timedelta(hours=5)
    real = v.get("_ts_real", True)
    low = t.lower()
    return {"id": v["id"], "title": t, "published": sn["publishedAt"], "age_days": round(age, 1), "views": views,
            "vpd": round(views / age), "like_rate": round(likes / views, 4) if views else 0, "comment_rate": round(com / views, 5) if views else 0,
            "dur": _dur(v["contentDetails"].get("duration")), "hour_ist": ist.hour if real else None, "hour_ny": ny.hour if real else None, "weekday": ist.strftime("%a"),
            "len": len(t), "caps": len(caps), "emoji": bool(EMOJI.search(t)), "hashtags": t.count("#"),
            "p_inthisworld": "in this world" in low or "in this town" in low, "p_butonly": "but only" in low or "only when" in low,
            "p_everyone": "everyone" in low or "nobody" in low, "p_could": bool(re.search(r"\b(could|can)\b", low)),
            "p_number": bool(re.search(r"\d", t)), "p_question": "?" in t, "p_deadly": any(w in low for w in ("deadly", "banned", "dangerous", "forbidden")),
            "p_part": bool(re.search(r"part\s*\d", low))}


def _med(xs): return int(st.median(xs)) if xs else 0


def summarize(rows):
    sh = [r for r in rows if 0 < r["dur"] <= 180]
    if not sh: return {}
    vs = sorted(r["views"] for r in sh)
    top_cut = vs[int(len(vs) * 0.9)] if len(vs) > 9 else vs[-1]
    by_hour = defaultdict(list)
    for r in sh:
        if r["hour_ist"] is not None: by_hour[r["hour_ist"]].append(r["vpd"])
    hours = sorted(((h, _med(x), len(x)) for h, x in by_hour.items() if len(x) >= 2), key=lambda z: -z[1])
    pats = {}
    for p in ("p_inthisworld", "p_butonly", "p_everyone", "p_could", "p_number", "p_question", "p_deadly", "p_part", "emoji"):
        yes = [r["views"] for r in sh if r[p]]; no = [r["views"] for r in sh if not r[p]]
        if len(yes) >= 3: pats[p] = {"with": _med(yes), "without": _med(no), "n": len(yes)}
    durs = defaultdict(list)
    for r in sh: durs[min(180, (r["dur"] // 15) * 15)].append(r["views"])
    ages = sorted(r["age_days"] for r in sh)
    span = (ages[-1] - ages[0]) if len(ages) > 1 else 1
    return {"shorts": len(sh), "median_views": _med(vs), "top10_cut": top_cut, "max_views": vs[-1],
            "median_like_rate": round(st.median(r["like_rate"] for r in sh), 4), "median_comment_rate": round(st.median(r["comment_rate"] for r in sh), 5),
            "median_dur": _med([r["dur"] for r in sh]), "posts_per_day": round(len(sh) / max(1.0, span), 2),
            "best_hours_ist": hours[:6], "patterns": pats,
            "dur_buckets": {k: (_med(v), len(v)) for k, v in sorted(durs.items())},
            "median_title_len": _med([r["len"] for r in sh]), "median_caps": _med([r["caps"] for r in sh]),
            "top": sorted(sh, key=lambda r: -r["views"])[:15]}


def has_key():
    return bool(os.environ.get("ROBOX_YT_API_KEY", "").strip()) or (KIT / "secrets" / "youtube_api_key.txt").exists()


def ytdlp_channel(h, max_n=120, detail_n=60):
    """No-API fallback: yt-dlp reads the channel's Shorts tab (flat), then full details for the newest detail_n
    (date, duration, likes, comments) in 8 threads. Returns (channel dict, API-shaped video list)."""
    import yt_dlp
    from concurrent.futures import ThreadPoolExecutor
    base = (f"https://www.youtube.com/channel/{h}" if h.startswith("UC") else f"https://www.youtube.com/{h if h.startswith('@') else '@' + h}")
    q = {"quiet": True, "no_warnings": True, "skip_download": True}
    with yt_dlp.YoutubeDL({**q, "extract_flat": True, "playlistend": max_n}) as y:
        info = y.extract_info(base + "/shorts", download=False)
    ents = [e for e in (info.get("entries") or []) if e and e.get("id")][:max_n]
    c = {"id": info.get("channel_id") or info.get("id"), "title": info.get("channel") or info.get("title", h), "handle": info.get("uploader_id") or h,
         "subs": int(info.get("channel_follower_count") or 0), "views": 0, "videos": len(ents), "uploads": None}

    def full(e):
        try:
            with yt_dlp.YoutubeDL(q) as y: return y.extract_info("https://www.youtube.com/shorts/" + e["id"], download=False)
        except Exception: return None
    with ThreadPoolExecutor(8) as ex: det = list(ex.map(full, ents[:detail_n]))
    out = []
    for e, d in zip(ents, det + [None] * (len(ents) - len(det))):
        if not d: continue  # flat-only rows have no date -> skipped (velocity needs a date)
        ts = d.get("timestamp") or d.get("release_timestamp")
        pub = (dt.datetime.fromtimestamp(ts, dt.timezone.utc) if ts else
               dt.datetime.strptime(d.get("upload_date", "20000101"), "%Y%m%d").replace(hour=12, tzinfo=dt.timezone.utc))
        out.append({"_ts_real": bool(ts), "id": d["id"], "snippet": {"title": d.get("title", ""), "publishedAt": pub.isoformat().replace("+00:00", "Z")},
                    "statistics": {"viewCount": d.get("view_count") or e.get("view_count") or 0, "likeCount": d.get("like_count") or 0,
                                   "commentCount": d.get("comment_count") or 0},
                    "contentDetails": {"duration": f"PT{int(d.get('duration') or 0)}S"}})
    return c, out


def analyze(handles, ours=OURS, max_n=250, detail_n=60):
    now = dt.datetime.now(dt.timezone.utc)
    mode = "api" if has_key() else "ytdlp"
    res = {"fetched": now.isoformat(timespec="minutes"), "mode": mode, "channels": {}}
    print(f"mode: {mode}" + ("" if mode == "api" else " (no API key file -> yt-dlp fallback, slower, newest Shorts only)"), flush=True)
    for h in list(handles) + ([ours] if ours else []):
        if mode == "api":
            c = channel(h); vids = videos(c["uploads"], max_n)
        else:
            try: c, vids = ytdlp_channel(h, max_n, detail_n)
            except Exception as e: print(f"{h}: failed ({str(e)[:120]})", flush=True); continue
            if h == ours: c["id"] = ours
        rows = [features(v, now) for v in vids]
        c["rows"] = rows; c["summary"] = summarize(rows); c["ours"] = (c["id"] == ours)
        res["channels"][c["id"]] = c
        print(f"{c['title']}: {c['subs']:,} subs, {len(rows)} videos fetched, {c['summary'].get('shorts', 0)} shorts", flush=True)
    OUT_JSON.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    report(); return res


def report():
    d = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    comp = [c for c in d["channels"].values() if not c["ours"] and c.get("summary")]
    ours = next((c for c in d["channels"].values() if c["ours"]), None)
    L = [f"# YouTube analysis ({d['fetched']})", ""]
    for c in comp + ([ours] if ours else []):
        s = c["summary"]
        if not s: continue
        L += [f"## {'OUR CHANNEL — ' if c['ours'] else ''}{c['title']} ({c['handle']}) — {c['subs']:,} subs",
              f"- shorts analysed: {s['shorts']}, posts/day: {s['posts_per_day']}, median views: {s['median_views']:,}, top-10% from {s['top10_cut']:,}, best {s['max_views']:,}",
              f"- median duration {s['median_dur']} s, title {s['median_title_len']} chars / {s['median_caps']} CAPS words, like rate {s['median_like_rate']:.2%}, comment rate {s['median_comment_rate']:.3%}",
              "- best posting hours (Istanbul time, median views/day): " + ", ".join(f"{h:02d}:00 ({v:,}/day, n={n})" for h, v, n in s["best_hours_ist"]),
              "- title patterns (median views with / without): " + "; ".join(f"{k[2:] if k.startswith('p_') else k}: {v['with']:,} vs {v['without']:,} (n={v['n']})" for k, v in s["patterns"].items()),
              "- duration buckets (s: median views, n): " + ", ".join(f"{int(k)}-{int(k) + 14}: {v[0]:,} ({v[1]})" for k, v in s["dur_buckets"].items()),
              "- top videos:"] + [f"  - {r['views']:>10,}  {r['vpd']:>8,}/day  {r['dur']:>3}s  {r['title'][:90]}" for r in s["top"][:10]] + [""]
    if comp:
        allrows = [r for c in comp for r in c["rows"] if 0 < r["dur"] <= 180]
        med = lambda xs: _med(xs)
        hour = defaultdict(list)
        for r in allrows:
            if r.get("hour_ist") is not None: hour[r["hour_ist"]].append(r["vpd"])
        best = sorted(((h, med(v)) for h, v in hour.items() if len(v) >= 4), key=lambda z: -z[1])[:4]
        top = sorted(allrows, key=lambda r: -r["views"])[: max(10, len(allrows) // 10)]
        L += ["## WHAT TO DO (from the competitors' numbers)",
              f"- post at: " + ", ".join(f"{h:02d}:00 Istanbul" for h, _ in best) + " (highest median views/day)",
              f"- length: top-10% videos median {med([r['dur'] for r in top])} s (all: {med([r['dur'] for r in allrows])} s)",
              f"- title: top-10% median {med([r['len'] for r in top])} chars, {med([r['caps'] for r in top])} CAPS words, emoji in {sum(r['emoji'] for r in top) * 100 // max(1, len(top))}%",
              f"- frequency: competitors post {', '.join(str(c['summary']['posts_per_day']) for c in comp)} Shorts/day"]
        story = [c for c in comp if c["summary"]["median_dur"] >= 90 or
                 sum(r["p_inthisworld"] for r in c["rows"]) >= 0.3 * max(1, len(c["rows"]))]
        if story:
            sr = [r for c in story for r in c["rows"] if 0 < r["dur"] <= 180]
            stop = sorted(sr, key=lambda r: -r["views"])[: max(10, len(sr) // 10)]
            L += [f"- 'IN THIS WORLD' STORY channels ({', '.join(c['title'] for c in story)}): median length {med([r['dur'] for r in sr])} s, "
                  f"top-10% {med([r['dur'] for r in stop])} s; title {med([r['len'] for r in stop])} chars (top-10%); "
                  f"{sum(c['summary']['posts_per_day'] for c in story) / len(story):.1f} posts/day on average",
                  "  best story titles: " + " | ".join(r["title"][:60] for r in stop[:8])]
        if ours and ours.get("summary"):
            o = ours["summary"]
            L += [f"- we post {o['posts_per_day']}/day with median {o['median_views']:,} views vs competitors' median "
                  + ", ".join(f"{c['summary']['median_views']:,}" for c in comp)]
    OUT_MD.write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L)); return "\n".join(L)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "report":
        report()
    elif a[0] == "analyze":
        mx = int(a[a.index("--max") + 1]) if "--max" in a else 250
        dn = int(a[a.index("--detail") + 1]) if "--detail" in a else 60
        ours = a[a.index("--ours") + 1] if "--ours" in a else OURS
        hs = [x for x in a[1:] if x.startswith("@") or (x.startswith("UC") and x != ours)]
        analyze(hs or DEFAULT_CHANNELS, ours, mx, dn)
