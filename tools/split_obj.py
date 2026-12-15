"""Split the Roblox place OBJ into region OBJs (groups kept whole, indices remapped).

python split_obj.py place_all.obj outdir
"""
import sys
from pathlib import Path

REGIONS = {
    # name: (xmin, xmax, zmin, zmax, ymax)  in studs, OBJ Y-up
    "cast": (2, 60, -3, 3, 12),
    "street": (-60, 170, -520, -80, 60),
    "room": (1484, 1516, 1490, 1510, 30),
}

src = Path(sys.argv[1]); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)

# pass 1: per-group bbox (centre) using the vertices that follow each 'g'
groups = []  # (name, vstart, vend, vtstart, vtend, vnstart, vnend, bbox)
v = vt = vn = 0
cur = None
with src.open("r", encoding="utf-8", errors="ignore") as f:
    for line in f:
        if line.startswith("g "):
            if cur: groups.append(cur)
            cur = {"name": line[2:].strip(), "v0": v, "vt0": vt, "vn0": vn, "mn": [1e18]*3, "mx": [-1e18]*3}
        elif line.startswith("v "):
            v += 1
            if cur:
                p = line.split()
                for i in range(3):
                    c = float(p[i+1]); cur["mn"][i] = min(cur["mn"][i], c); cur["mx"][i] = max(cur["mx"][i], c)
        elif line.startswith("vt "):
            vt += 1
        elif line.startswith("vn "):
            vn += 1
if cur: groups.append(cur)


def region_of(g):
    if g["mn"][0] > 1e17: return None
    cx = (g["mn"][0] + g["mx"][0]) / 2; cy = (g["mn"][1] + g["mx"][1]) / 2; cz = (g["mn"][2] + g["mx"][2]) / 2
    size = max(g["mx"][i] - g["mn"][i] for i in range(3))
    if size > 400: return None  # baseplate etc.
    for name, (x0, x1, z0, z1, y1) in REGIONS.items():
        if x0 <= cx <= x1 and z0 <= cz <= z1 and cy <= y1:
            return name
    return None


assign = {}
for i, g in enumerate(groups):
    r = region_of(g)
    if r: assign[i] = r
print({r: sum(1 for x in assign.values() if x == r) for r in REGIONS})

# pass 2: write each region with remapped indices
writers = {r: (out / f"{r}.obj").open("w", encoding="utf-8") for r in REGIONS}
maps = {r: [{}, {}, {}] for r in REGIONS}
counters = {r: [0, 0, 0] for r in REGIONS}
mtl = src.with_suffix(".mtl").name
for w in writers.values(): w.write(f"mtllib {mtl}\n")
gi = -1
gv = gvt = gvn = 0
with src.open("r", encoding="utf-8", errors="ignore") as f:
    for line in f:
        if line.startswith("g "):
            gi += 1
            r = assign.get(gi)
            if r: writers[r].write(line)
            continue
        r = assign.get(gi)
        if line.startswith("v "):
            gv += 1
            if r: counters[r][0] += 1; maps[r][0][gv] = counters[r][0]; writers[r].write(line)
        elif line.startswith("vt "):
            gvt += 1
            if r: counters[r][1] += 1; maps[r][1][gvt] = counters[r][1]; writers[r].write(line)
        elif line.startswith("vn "):
            gvn += 1
            if r: counters[r][2] += 1; maps[r][2][gvn] = counters[r][2]; writers[r].write(line)
        elif line.startswith("f ") and r:
            parts = line.split()[1:]
            outp = []
            for p in parts:
                idx = p.split("/")
                res = []
                for k, s in enumerate(idx):
                    if s == "": res.append(""); continue
                    n = int(s)
                    absn = n if n > 0 else (gv if k == 0 else gvt if k == 1 else gvn) + n + 1
                    res.append(str(maps[r][k].get(absn, 1)))
                outp.append("/".join(res))
            writers[r].write("f " + " ".join(outp) + "\n")
        elif r and (line.startswith("usemtl") or line.startswith("s ")):
            writers[r].write(line)
for w in writers.values(): w.close()
print("written", {r: counters[r][0] for r in REGIONS}, "verts")
