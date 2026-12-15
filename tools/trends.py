"""ROBOX IN THIS WORLD — what works on YouTube right now for "In this world" Roblox Shorts (no API key: yt-dlp + oEmbed).

    python trends.py scan [min_views=3000000]      -> data/trends.json (top Shorts of the story hashtags, with titles)
    python trends.py top [n=30]                     -> print the best ones + title patterns
    python trends.py check "Title" "Rule sentence"  -> too similar to an existing hit / our own videos? + 1M checklist score
"""
from __future__ import annotations

import concurrent.futures as cf
import datetime as dt
import json
import re
import sys
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
DATA = KIT / "data" / "trends.json"
SCRIPTS = KIT / "scripts"
TAGS = ["robloxstory", "robloxanimation", "inthisworld", "inthistown", "robloxshorts", "robloxstories"]
PREMISE = re.compile(  # an "In this world" RULE story (a strange law of the world), not a relatable "When your lil bro..." skit
    r"in (this|a) (world|town)|world where|\b(could|can|can't|cannot)\b.*\b(only|when|if|unless|but)\b|\bonly (get|have|has|walk|talk|see|"
    r"eat|live|speak|move|use)|\bforced to\b|\b(have|has|had) to (carry|wear|be|act|live|pay|walk|hold|say)|\b(everyone|everybody|nobody|"
    r"no one) (is|has|can|gets|must|turns|was|had|could)|\bborn with\b|\b(grows?|glows?|turns? (into|to)|shrinks?|disappears?) when\b|"
    r"\bif you\b.*\byou\b|\byou (only|never|can't|cannot|lose|age|turn)\b|\b(he|she|they) (could|can|can't|were|was) (only|born|forced)", re.I)
SKIT = re.compile(r"^\s*(when|pov|every (sibling|kid|mom|dad|childhood)|lil bro|mom can you)\b", re.I)
NOT_STORY = re.compile(r"\b(eat|mukbang|tutorial|how to|asmr|reacts?|compilation|edit|tiktok dance|speedrun|obby|tier list)\b", re.I)
STOP = set("""a an the and or but of to in on at for with without by from is are was were be been being it its this that these those
he she they them his her their you your we our i me my as so if when only could can cant can't not no yes do does did just than then
into out up down over under about after before every everyone everybody nobody all any some world town roblox story shorts short
animation robloxstory robloxanimation robloxshorts has have had will would there here what who whom which""".split())


# ------------------------------------------------------------------ scanning
def _hashtag(tag: str, limit: int) -> list[dict]:
    import yt_dlp
    opt = {"quiet": True, "no_warnings": True, "extract_flat": True, "skip_download": True, "ignoreerrors": True, "playlistend": limit}
    with yt_dlp.YoutubeDL(opt) as y:
        r = y.extract_info(f"https://www.youtube.com/hashtag/{tag}/shorts", download=False) or {}
    return [{"id": e["id"], "views": int(e.get("view_count") or 0), "tag": tag} for e in (r.get("entries") or []) if e and e.get("id")]


def _oembed(vid: str) -> dict:
    u = "https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote(f"https://www.youtube.com/shorts/{vid}")
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=15) as r:
            d = json.loads(r.read().decode("utf-8"))
        return {"title": d.get("title", ""), "channel": d.get("author_name", ""), "channel_url": d.get("author_url", "")}
    except Exception:
        return {}


def scan(min_views: int = 3_000_000, per_tag: int = 600, tags=None, max_channels: int = 12, log=print) -> dict:
    found: dict[str, dict] = {}
    for t in tags or TAGS:
        try:
            es = _hashtag(t, per_tag)
        except Exception as e:
            log(f"#{t}: failed {e}"); continue
        big = [e for e in es if e["views"] >= min_views]
        log(f"#{t}: {len(es)} shorts, {len(big)} >= {min_views:,}")
        for e in big:
            if e["id"] not in found or found[e["id"]]["views"] < e["views"]: found[e["id"]] = e
    with cf.ThreadPoolExecutor(8) as ex:
        for vid, meta in zip(list(found), ex.map(_oembed, list(found))):
            found[vid].update(meta)
    def is_rule(t): return bool(PREMISE.search(t)) and not NOT_STORY.search(t) and not (SKIT.search(t) and "in this" not in t.lower())
    chans = Counter(v.get("channel_url") for v in found.values() if v.get("channel_url") and is_rule(v.get("title", "")))
    for cu, _ in chans.most_common(max_channels):
        try:
            import yt_dlp
            with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "extract_flat": True, "skip_download": True,
                                   "ignoreerrors": True, "playlistend": 300}) as y:
                r = y.extract_info(cu.rstrip("/") + "/shorts", download=False) or {}
            new = [e["id"] for e in (r.get("entries") or []) if e and e.get("id") and int(e.get("view_count") or 0) >= min_views and e["id"] not in found]
            for e in r.get("entries") or []:
                if e and e.get("id") in new: found[e["id"]] = {"id": e["id"], "views": int(e.get("view_count") or 0), "tag": "channel"}
            with cf.ThreadPoolExecutor(8) as ex:
                for vid, meta in zip(new, ex.map(_oembed, new)): found[vid].update(meta)
            log(f"channel {cu.rsplit('/', 1)[-1]}: +{len(new)} shorts >= {min_views:,}")
        except Exception as e:
            log(f"channel {cu}: failed {e}")
    vids = []
    for v in found.values():
        if not v.get("title"): continue
        v["url"] = f"https://www.youtube.com/shorts/{v['id']}"
        v["premise"] = bool(PREMISE.search(v["title"])) and not NOT_STORY.search(v["title"]) and not (SKIT.search(v["title"]) and "in this" not in v["title"].lower())
        vids.append(v)
    vids.sort(key=lambda v: -v["views"])
    out = {"fetched": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "min_views": min_views, "videos": vids}
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"saved {len(vids)} videos ({sum(v['premise'] for v in vids)} premise stories) -> {DATA}")
    return out


def load(max_age_h: float = 48) -> dict | None:
    if not DATA.exists(): return None
    d = json.loads(DATA.read_text(encoding="utf-8"))
    age = dt.datetime.now() - dt.datetime.strptime(d["fetched"], "%Y-%m-%d %H:%M")
    d["age_hours"] = round(age.total_seconds() / 3600, 1)
    return d


# ------------------------------------------------------------------ analysis
def _words(s: str) -> set[str]:
    s = re.sub(r"#\w+", " ", s.lower())
    out = set()
    for w in re.findall(r"[a-z']+", s):
        w = w.strip("'")
        if len(w) < 3 or w in STOP: continue
        for suf in ("ing", "ed", "es", "s"):
            if w.endswith(suf) and len(w) - len(suf) >= 3: w = w[: -len(suf)]; break
        out.add(w)
    return out


def similarity(a: str, b: str) -> float:
    A, B = _words(a), _words(b)
    return len(A & B) / max(1, len(A | B))


def patterns(vids: list[dict]) -> dict:
    prem = [v for v in vids if v.get("premise")]
    titles = [v["title"] for v in prem]
    forms = Counter()
    for t in titles:
        tl = t.lower()
        for name, rx in (("X, but only when Y", r"but only when|only when|only if"), ("could/can (power)", r"\bcould\b|\bcan\b"),
                         ("forced / have to", r"forced|have to|has to|must"), ("everyone / nobody", r"every(one|body)|nobody|no one"),
                         ("if / when (rule)", r"^\s*(if|when)\b|\bwhen\b"), ("in this world/town", r"in (this|a) (world|town)|world where"),
                         ("number / limit", r"\b\d+\b|only get|once a"), ("price / pay / lose", r"price|pay|cost|lose|lost")):
            if re.search(rx, tl): forms[name] += 1
    emoji = sum(1 for t in titles if re.search(r"[\U0001F300-\U0001FAFF☀-➿]", t))
    words = Counter(w for t in titles for w in _words(t))
    return {"premise_videos": len(prem), "avg_views": int(sum(v["views"] for v in prem) / max(1, len(prem))),
            "title_forms": forms.most_common(), "with_emoji_pct": round(100 * emoji / max(1, len(titles))),
            "avg_title_len": round(sum(len(t) for t in titles) / max(1, len(titles))), "top_words": words.most_common(25)}


def our_topics() -> list[str]:
    out = []
    for f in sorted(SCRIPTS.glob("*_script.md")):
        t = f.read_text(encoding="utf-8-sig", errors="ignore")
        m = re.search(r"^#\s*(.+)$", t, re.M); r = re.search(r"\*\*Rule:\*\*\s*(.+)", t)
        h = re.search(r"```\s*\n(.+?)\n", t)          # first voice line = the rule in English (every script has it)
        out.append(f"{f.stem.replace('_script', '')}: {(m.group(1) if m else '').strip()} — {(r.group(1) if r else '').strip()}"
                   f" — {(h.group(1) if h else '').strip()}")
    return out


CHECK = [  # (points, test, advice) — the "1M checklist" built from the top premise Shorts
    (2, lambda t, r: bool(re.search(r"\b(only|when|if|every|whenever|can't|could|forced|have to)\b", t + " " + r, re.I)),
     "the title must state ONE rule with a condition (only / when / if / every / forced)"),
    (2, lambda t, r: bool(re.search(r"\b(glow|grow|turn|color|colour|invisible|disappear|shrink|float|freeze|number|timer|mark|light|tattoo|hair|eyes|skin|shadow|clock|age|price|tag)\w*", t + " " + r, re.I)),
     "the rule should be VISIBLE on screen in the first 2 s (something glows / grows / changes colour / a number above heads)"),
    (1, lambda t, r: len(re.sub(r"#\w+", "", t).strip()) <= 60, "keep the title under 60 characters (hashtags not counted)"),
    (1, lambda t, r: bool(re.search(r"[\U0001F300-\U0001FAFF☀-➿]", t)), "end the title with one emoji (😱 💀 🤯 😭)"),
    (1, lambda t, r: bool(re.search(r"\b[A-Z]{3,}\b", t)), "put ONE key word in CAPS (GLOW, NEVER, ONLY)"),
    (2, lambda t, r: bool(re.search(r"\b(school|mom|dad|friend|sister|brother|teacher|class|crush|family|kid|best friend|parents)\b", t + " " + r, re.I)),
     "make it relatable: school / family / best friend / crush"),
    (1, lambda t, r: bool(re.search(r"\b(but|until|except|secret|truth|lie|real|saved|cost|price)\b", r, re.I)),
     "the rule sentence should hint at a twist (but / until / the price / a secret)"),
]


def check(title: str, rule: str = "") -> dict:
    d = load(10 ** 6) or {"videos": []}
    text = f"{title} {rule}"
    near = sorted(({"title": v["title"], "views": v["views"], "sim": round(similarity(text, v["title"]), 2)} for v in d["videos"]),
                  key=lambda x: -x["sim"])[:3]
    def osim(o):
        body = o.split(": ", 1)[-1]; parts = body.split(" — ")
        return max([similarity(text, body)] + [similarity(title, x) for x in parts] + ([similarity(rule, x) for x in parts] if rule else []))
    ours = sorted(({"topic": o, "sim": round(osim(o), 2)} for o in our_topics()), key=lambda x: -x["sim"])[:3]
    score, tips = 0, []
    for pts, test, tip in CHECK:
        if test(title, rule): score += pts
        else: tips.append(tip)
    too_close = [n for n in near if n["sim"] >= 0.45] + [o for o in ours if o["sim"] >= 0.4]
    return {"score": score, "max": sum(p for p, _, _ in CHECK), "too_similar": too_close, "closest_hits": near,
            "closest_ours": ours, "fix": tips,
            "verdict": "TOO SIMILAR — change the rule" if too_close else ("GOOD" if score >= 8 else "OK, improve: " + "; ".join(tips[:2]))}


def top_text(n: int = 30, premise_only: bool = True) -> str:
    d = load(10 ** 6)
    if not d: return "no data yet: run scan first"
    vids = [v for v in d["videos"] if v.get("premise") or not premise_only][:n]
    rows = [f"{v['views'] / 1e6:5.1f}M  {v['title'][:90]}  — {v.get('channel', '')}" for v in vids]
    p = patterns(d["videos"])
    return (f"fetched {d['fetched']} ({d.get('age_hours')} h ago), >= {d['min_views']:,} views, {p['premise_videos']} premise stories, "
            f"avg {p['avg_views'] / 1e6:.1f}M\n" + "\n".join(rows) +
            f"\n\nTITLE FORMS: {p['title_forms']}\nemoji in {p['with_emoji_pct']}% of titles, avg {p['avg_title_len']} chars\n"
            f"TOP WORDS: {', '.join(w for w, _ in p['top_words'])}")


if __name__ == "__main__":
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    a = sys.argv[1:] or ["top"]
    kw = dict(x.split("=", 1) for x in a[1:] if "=" in x)
    if a[0] == "scan": scan(int(kw.get("min_views", 3_000_000)))
    elif a[0] == "top": print(top_text(int(kw.get("n", 30))))
    elif a[0] == "check": print(json.dumps(check(a[1], a[2] if len(a) > 2 else ""), ensure_ascii=False, indent=1))
