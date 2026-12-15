import json
import sys

w = json.load(open(sys.argv[1], encoding="utf-8"))
cur, start, out = [], None, []
for x in w:
    if start is None:
        start = x["s"]
    cur.append(x["w"])
    t = x["w"].rstrip('"')
    if t and t[-1] in ".?!":
        out.append((start, x["e"], " ".join(cur))); cur, start = [], None
if cur:
    out.append((start, w[-1]["e"], " ".join(cur)))
for i, (s, e, t) in enumerate(out, 1):
    print(f"{i:02d} {s:6.2f}-{e:6.2f} {t}")
