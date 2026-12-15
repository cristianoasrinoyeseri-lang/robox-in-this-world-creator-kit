# assets/

Only the **small, redistributable** assets are shipped here:

- `fonts/LuckiestGuy-Regular.ttf` — channel/thumnail font (SIL Open Font License).
- `faces_v2/*.png` — the face pack (one PNG per expression) used by `use_face_pack("v2")` in `tools/v04_realism.py`.
- `vfx/*.png` — blood / dirt decals for `add_blood_splash`, puddle and damage effects.
- `props/*.png` — a few small 2D props.

Everything big has to be built by **you** (they are not in the repo — see the root `.gitignore`):

## Avatars — `assets/av30/`
1. In Roblox Studio, run `roblox/build_avatars.lua` (put the pools from `roblox/catalog_pools_and_avatars.json` into `ServerStorage.CatalogPools`).
2. Export the rigs: **File → Export as .obj**, then re-import with `tools/v02_cast.py` (OBJ import scale 0.3, −Z forward, Y up) and rig with `tools/blender_rig.py` (called by v02_cast).

## Face sequences — `assets/faceseq_v2/`
Generate from the head atlas: `python tools/face_seq_v02.py head_atlas.json assets/faces assets/faceseq`
(the head-atlas snippet lives in `docs/LESSONS.md`).

## Skyboxes / HDRIs — `assets/maps/`, `assets/skyboxes_sbs/`
Download **CC0** photo HDRIs and PBR textures from [Poly Haven](https://polyhaven.com/) and drop the `.hdr` files in. `new_video(slug, map=...)` picks an unused one and tracks it in `assets/maps/used.json`.

## Sets
Outdoor = a photo HDRI + PBR ground. Indoor = a **real 3D model** from Sketchfab (CC-BY / CC0 only, **never** NonCommercial), imported through the Blender MCP (`search_assets` / `import_asset`) using **your own** Sketchfab account — no API key is bundled here.

## Music — `assets/music_horror/wav/`
CC0 tracks. Make your own ambience with `tools/make_ambience.py`. **Never** ship commercial music.
`list_music()` lists what is installed.

## SFX — `assets/sfx/`, `assets/sfx_fight/`, `assets/sfx_backrooms/`
`list_sfx()` lists what is installed. Add your own free/CC0 clips (or generate them).

## Props / rigs — `assets/props/`, `assets/ik_cast/`
Comic covers, glasses, sword, and the Roblox *Starter Blocky Rig* used by `new_video(base="ik")`.

## Scenes — `blender/`
The packed production `.blend` files are **not** shipped (too large, and they embed the avatar/face
assets). Build a fresh scene with `tools/build_ik_scene.py` / `tools/ikrig_build.py`, or open an
existing one and use `new_video()`.
