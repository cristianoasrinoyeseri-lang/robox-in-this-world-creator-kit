"""Slow, resumable catalog pull for pants / hair / shirts. Writes after every query.

python -u catalog_pull2.py out.json
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

OUT = sys.argv[1]
QUERIES = [(12, "jeans"), (12, "cargo pants"), (12, "black pants"), (12, "ripped jeans"), (12, "shorts"),
           (41, "messy hair"), (41, "spiky hair"), (41, "blonde hair"), (41, "brown hair"), (41, "black hair"),
           (41, "curly hair"), (41, "ponytail"), (41, "pigtails"), (41, "fluffy hair"), (41, "wavy hair"),
           (11, "hoodie"), (11, "jacket"), (11, "flannel"), (11, "sweater"), (11, "varsity"), (11, "y2k")]
data = json.load(open(OUT)) if os.path.exists(OUT) else {"done": [], "12": [], "41": [], "11": []}
UA = {"User-Agent": "Mozilla/5.0"}
for at, q in QUERIES:
    if q in data["done"]:
        continue
    url = "https://catalog.roblox.com/v1/search/items/details?" + urllib.parse.urlencode({"Keyword": q, "Limit": 30})
    res = None
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
                res = json.load(r); break
        except Exception as e:
            print("retry", q, e); time.sleep(10 * (attempt + 1))
    if res is None:
        print("FAIL", q); continue
    n = 0
    for it in res.get("data", []):
        if it.get("assetType") == at and it["id"] not in data[str(at)]:
            data[str(at)].append(it["id"]); n += 1
            if n >= (4 if at != 11 else 3): break
    data["done"].append(q)
    json.dump(data, open(OUT, "w"))
    print(at, q, n, flush=True)
    time.sleep(7)
print("DONE", {k: len(v) for k, v in data.items() if k != "done"})
