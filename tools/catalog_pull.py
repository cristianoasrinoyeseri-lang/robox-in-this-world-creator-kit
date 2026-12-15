"""Pull classic clothing + hair ids from the Roblox catalog (public search API), with polite pacing.

python catalog_pull.py out.json
assetType: 2 T-Shirt, 11 Shirt, 12 Pants, 41 HairAccessory
"""
import json
import sys
import time
import urllib.parse
import urllib.request

QUERIES = {
    41: ["messy hair", "spiky hair", "brown hair", "black hair", "blonde hair", "curly hair", "ponytail", "pigtails",
         "bun hair", "emo hair", "wavy hair", "red hair", "short hair"],
    11: ["hoodie", "jacket", "flannel", "sweater", "y2k shirt", "varsity jacket", "denim jacket", "striped shirt"],
    12: ["jeans", "cargo pants", "black pants", "ripped jeans", "shorts", "sweatpants"],
    2: ["spongebob", "cute t-shirt", "smile t-shirt", "cat t-shirt", "pizza t-shirt", "game t-shirt"],
}
UA = {"User-Agent": "Mozilla/5.0"}
out = {str(k): [] for k in QUERIES}
seen = set()
for at, qs in QUERIES.items():
    for q in qs:
        url = "https://catalog.roblox.com/v1/search/items/details?" + urllib.parse.urlencode(
            {"Keyword": q, "Limit": 30})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
                    data = json.load(r)
                break
            except Exception as e:
                time.sleep(6 + attempt * 6); data = None
        if not data:
            print("fail", q); continue
        n = 0
        for it in data.get("data", []):
            if it.get("assetType") == at and it["id"] not in seen:
                seen.add(it["id"]); out[str(at)].append({"id": it["id"], "name": it.get("name", ""), "q": q}); n += 1
                if n >= 6: break
        print(at, q, n)
        time.sleep(3.5)
json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), indent=1)
print({k: len(v) for k, v in out.items()})
