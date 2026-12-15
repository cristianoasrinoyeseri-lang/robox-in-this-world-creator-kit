"""ROBOX IN THIS WORLD — realistic maps, a DIFFERENT one for every video (Poly Haven, CC0: photographic HDRI environments + PBR ground).

CLI / MCP side (no Blender):  pick(slug, kind="street"|"park"|"indoor"|"night"|<any tag>, hdri="")  -> work/<slug>/map.json
Blender side (anim script):    apply_map(r"work/<slug>/map.json")  -> the old low-poly town is switched off, the HDRI becomes the
                                world (background + light + reflections), a big PBR ground (asphalt / cobblestone / wood / grass)
                                goes under the cast. ground() and every helper keep working (characters stand on z = 0).
Used maps are listed in assets/maps/used.json so no two videos get the same place.
"""
from __future__ import annotations

import json
import os
import random
import urllib.request
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
MAPS = KIT / "assets" / "maps"
USED = MAPS / "used.json"
UA = {"User-Agent": "RoboxKitKit/1.0"}
API = "https://api.polyhaven.com"

KINDS = {   # hdri category, tags that must appear (any), tags/categories to avoid, ground texture preferences
    "street": ("urban", {"street", "road", "city", "alley", "plaza", "square", "parking", "town", "buildings", "urban"},
               {"studio", "indoor", "night"}, ["asphalt_02", "asphalt_01", "asphalt_04", "cobblestone_floor_08", "cobblestone_floor_04"]),
    "park": ("nature", {"park", "grass", "field", "garden", "meadow", "trees", "forest"}, {"studio", "indoor", "night"},
             ["forest_leaves_02", "brown_mud_leaves_01", "aerial_grass_rock", "rocky_trail"]),
    "indoor": ("indoor", {"room", "hall", "interior", "office", "kitchen", "living", "school", "corridor", "house", "garage", "shop"},
               {"studio", "photostudio"}, ["wood_floor", "laminate_floor_02", "wood_floor_deck", "tiles_0119"]),
    "night": ("night", {"street", "city", "urban", "road", "parking", "town"}, {"studio", "indoor"},
              ["asphalt_02", "asphalt_04", "cobblestone_floor_08"]),
}


def _get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def _json(path):
    return json.loads(_get(API + path).decode("utf-8"))


def _download(url, dst: Path):
    if dst.exists() and dst.stat().st_size > 1000: return dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(dst.suffix + ".part"); tmp.write_bytes(_get(url)); os.replace(tmp, dst)
    return dst


def used() -> dict:
    return json.loads(USED.read_text(encoding="utf-8")) if USED.exists() else {}


def candidates(kind="street", limit=40) -> list[dict]:
    cat, want, avoid, _ = KINDS.get(kind, ("outdoor", {kind}, {"studio"}, KINDS["street"][3]))
    d = _json(f"/assets?t=hdris&c={cat}")
    out = []
    for k, v in d.items():
        tags = set(v.get("tags", [])) | set(v.get("categories", []))
        if tags & avoid or not (tags & want) or "studio" in k: continue
        out.append({"id": k, "name": v.get("name", k), "tags": sorted(tags), "downloads": v.get("download_count", 0)})
    out.sort(key=lambda x: -x["downloads"])
    return out[:limit]


def pick(slug: str, kind: str = "street", hdri: str = "", rotation: float | None = None, res: str = "4k") -> dict:
    u = used()
    taken = {m["hdri"] for s, m in u.items() if s != slug}
    if not hdri:
        pool = [c for c in candidates(kind, 80) if c["id"] not in taken]
        if not pool: raise RuntimeError(f"no unused '{kind}' map left — try another kind")
        hdri = random.Random(slug).choice(pool[:15])["id"]          # among the 15 most used/best ones, stable per slug
    elif hdri in taken:
        raise RuntimeError(f"{hdri} is already used by {[s for s, m in u.items() if m['hdri'] == hdri]}")
    files = _json(f"/files/{hdri}")
    h = files["hdri"][res]["hdr"]
    hp = _download(h["url"], MAPS / "hdri" / f"{hdri}_{res}.hdr")
    tex_pref = KINDS.get(kind, KINDS["street"])[3]
    info = _json(f"/info/{hdri}"); tags = set(info.get("tags", []))
    if kind in ("street", "night") and tags & {"plaza", "square", "cobblestone", "old town"}:
        tex_pref = [t for t in tex_pref if "cobble" in t] + tex_pref
    tex = None
    for t in tex_pref:
        try:
            tf = _json(f"/files/{t}"); tex = t; break
        except Exception: continue
    maps = {}
    for key, name in (("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough")):
        if key in tf and "2k" in tf[key]:
            maps[name] = str(_download(tf[key]["2k"]["jpg"]["url"], MAPS / "tex" / tex / f"{tex}_{name}_2k.jpg"))
    m = {"slug": slug, "kind": kind, "hdri": hdri, "hdri_path": str(hp), "hdri_name": info.get("name", hdri), "tags": sorted(tags),
         "rotation": rotation if rotation is not None else random.Random(slug + "r").choice([0, 60, 120, 180, 240, 300]),
         "ground": tex, "ground_maps": maps, "ground_tile_m": 2.5 if kind != "park" else 3.0,
         "license": "CC0 (Poly Haven)", "url": f"https://polyhaven.com/a/{hdri}"}
    d = KIT / "work" / slug; d.mkdir(parents=True, exist_ok=True)
    (d / "map.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    u[slug] = {"hdri": hdri, "kind": kind}; MAPS.mkdir(parents=True, exist_ok=True); USED.write_text(json.dumps(u, indent=1), encoding="utf-8")
    return m


# ------------------------------------------------------------------ Blender side
def apply_map(map_json, ground_size=160.0, strength=1.0, wet=0.0):
    """Inside Blender (after v03_base / v04_realism): switch the low-poly town off, HDRI world on, realistic ground under the cast."""
    import math
    import bpy
    m = json.loads(Path(map_json).read_text(encoding="utf-8"))
    sc = bpy.context.scene
    O = bpy.data.objects
    keep_names = ("Avatar", "IK_", "TAG_", "V4", "FX_", "MAP_", "SHD_", "V3_")
    keep = set()
    for col in bpy.data.collections:
        if col.name in ("PROPS", "REALISM", "MAP") or any(o.name.startswith(keep_names) for o in col.objects):
            keep.add(col.name)

    def walk(lc):
        for c in lc.children:
            if c.name == "SHADOWS" or (c.name not in keep and not any(o.name.startswith(keep_names) for o in c.collection.all_objects)):
                c.exclude = True
            else:
                walk(c)
    walk(bpy.context.view_layer.layer_collection)
    for o in list(sc.collection.objects):                      # loose town objects in the scene root
        if o.type in ("MESH", "CURVE") and not o.name.startswith(keep_names) and o.name not in ("PCAM",):
            o.hide_render = True; o.hide_viewport = True
    # HDRI world: background, lighting and reflections in one
    w = bpy.data.worlds.get("MAP_world") or bpy.data.worlds.new("MAP_world")
    w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value[2] = math.radians(m.get("rotation", 0))
    env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(m["hdri_path"], check_existing=True)
    bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs[1].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0])
    nt.links.new(env.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0])
    sc.world = w
    # the sun / sky looks of the old kit would double the light: keep key_look calls harmless
    g = globals()
    if "LOOKS" in g:
        for k, v in list(g["LOOKS"].items()):
            g["LOOKS"][k] = (v[0], v[1], 0.0, v[3], v[4], 0.0)
    sun = O.get("Sun")
    if sun: sun.data.energy = 0.0; sun.hide_render = True
    # realistic ground (PBR, tiled), slightly wet if asked
    for o in list(O):
        if o.name.startswith("MAP_ground"): bpy.data.objects.remove(o)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    gnd = bpy.context.active_object; gnd.name = "MAP_ground"; gnd.scale = (ground_size, ground_size, 1)
    for c in list(gnd.users_collection): c.objects.unlink(gnd)
    mc = bpy.data.collections.get("MAP") or bpy.data.collections.new("MAP")
    if mc.name not in sc.collection.children: sc.collection.children.link(mc)
    mc.objects.link(gnd)
    mat = bpy.data.materials.new("MAP_ground"); mat.use_nodes = True; mn = mat.node_tree
    b = next(n for n in mn.nodes if n.type == "BSDF_PRINCIPLED")
    tcg = mn.nodes.new("ShaderNodeTexCoord"); mpg = mn.nodes.new("ShaderNodeMapping")
    rep = ground_size / m.get("ground_tile_m", 2.5)
    mpg.inputs["Scale"].default_value = (rep, rep, 1)
    mn.links.new(tcg.outputs["UV"], mpg.inputs[0])
    gm = m.get("ground_maps", {})
    def tex(path, non_color=False):
        t = mn.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path, check_existing=True)
        if non_color: t.image.colorspace_settings.name = "Non-Color"
        mn.links.new(mpg.outputs[0], t.inputs[0]); return t
    if "diff" in gm: mn.links.new(tex(gm["diff"]).outputs[0], b.inputs["Base Color"])
    if "rough" in gm:
        r = tex(gm["rough"], True)
        if wet > 0:
            mul = mn.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 1 - wet
            mn.links.new(r.outputs[0], mul.inputs[0]); mn.links.new(mul.outputs[0], b.inputs["Roughness"])
        else:
            mn.links.new(r.outputs[0], b.inputs["Roughness"])
    if "nor" in gm:
        nm = mn.nodes.new("ShaderNodeNormalMap"); mn.links.new(tex(gm["nor"], True).outputs[0], nm.inputs["Color"])
        mn.links.new(nm.outputs[0], b.inputs["Normal"])
    gnd.data.materials.append(mat)
    bpy.context.view_layer.update()
    try: sc.view_settings.exposure = 0.0
    except Exception: pass
    print("MAP applied:", m["hdri"], "ground", m.get("ground"))
    return m


if __name__ == "__main__":
    import sys
    a = sys.argv[1:]
    if a and a[0] == "candidates": print(json.dumps(candidates(a[1] if len(a) > 1 else "street", 20), indent=1))
    elif a and a[0] == "pick": print(json.dumps(pick(a[1], a[2] if len(a) > 2 else "street", a[3] if len(a) > 3 else ""), indent=1))
    elif a and a[0] == "used": print(json.dumps(used(), indent=1))
