"""Mix catalog items into 30 avatar specs (json) for the Studio builder.

python make_avatar_specs.py catalog_items.json out_specs.json
"""
import json
import random
import sys

cat = json.load(open(sys.argv[1], encoding="utf-8"))
rnd = random.Random(30)
# official Roblox items as a fallback pool
hair = [x["id"] for x in cat.get("41", [])] or []
hair += [62234425, 212971294, 2042026822, 83013207, 63690008, 80922251, 17877340, 376548738, 13477818, 11913660,
         62743701, 11721349, 11721354, 376527350, 62745990, 398673196, 323476364, 188003563, 13655562]
shirts = [x["id"] for x in cat.get("11", [])] + [144076358, 144076436, 398633584, 398635081, 382538059]
pants = [x["id"] for x in cat.get("12", [])] + [144076760, 398634487, 398633812, 398635338, 129459077, 382538503]
tees = [x["id"] for x in cat.get("2", [])]
skins = [(234, 184, 146), (245, 210, 180), (204, 142, 105), (160, 105, 75), (124, 80, 58), (255, 204, 153)]
specs = []
hp = rnd.sample(hair, min(30, len(hair))) + rnd.sample(hair, max(0, 30 - len(hair)))
for i in range(30):
    s = {"name": f"Avatar{i + 1:02d}", "skin": rnd.choice(skins), "hair": hp[i]}
    if tees and i % 3 == 0:
        s["tshirt"] = tees[i // 3 % len(tees)]
        s["torso"] = rnd.choice([(250, 250, 250), (40, 40, 45), (220, 60, 60), (60, 120, 220), (250, 220, 90)])
    else:
        s["shirt"] = shirts[i % len(shirts)]
    s["pants"] = pants[(i * 7) % len(pants)]
    specs.append(s)
json.dump(specs, open(sys.argv[2], "w"), indent=0)
print(len(specs), "specs; pools:", len(hair), len(shirts), len(pants), len(tees))
