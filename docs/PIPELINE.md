# Production pipeline (how videos 02 and 03 were made)

Paths below are relative to the kit root `C:\RoboxKit`. Blender 5.2 (EEVEE), Python 3.14 with `pillow numpy faster-whisper imageio-ffmpeg` (`ffmpeg` binary from imageio-ffmpeg; path is hard-coded in `tools/make_voice.py` / `make_final_*.py` as `FF`, so adjust it if needed).

## 1. Script (5–10 min)
- Write `scripts/videoNN_script.md`: title, one-line rule ("Bu dünyada…"), the voiceover inside a ``` block (one sentence per line, 1200–1700 characters ≈ 50–85 s), cast table, shot list (one shot per sentence or two).
- Structure that works: rule → 2–3 funny examples of the rule (Mom, Dad, neighbour…) → narrator → the conflict character → the turn → emotional beat → short punchline / callback to the rule.

## 2. Voice (CapCut desktop, voice "Adam")
1. `python tools/chunk_script.py scripts/videoNN_script.md work/renders/chunksNN 470` creates chunks under 500 characters.
2. In CapCut: drag **Metin → Varsayılan metin** onto the timeline (drop it *above* the existing tracks), open the **Metin** tab, put the cursor in the text box, Ctrl+A, Ctrl+V the chunk, open the **Metin okuma** tab, click **Adam**, then **Konuşma oluştur** (often needs 2 clicks). Repeat per chunk with a NEW text clip.
3. The wavs appear in `%LOCALAPPDATA%\CapCut\User Data\Projects\com.lveditor.draft\<id>\textReading\` (sort by time).
4. `python tools/make_voice.py work/renders/vNN/voice_final.wav chunk1.wav chunk2.wav ...` joins the chunks, shrinks silences > 0.25 s to 0.18 s, applies 1.2× resample (= CapCut speed 1.2 + pitch change ON) and loudnorm.
5. `python tools/word_times.py work/renders/vNN/voice_final.wav work/renders/vNN/words.json` gives word timings. Print sentence start times (see the snippet in LESSONS.md) and use them as shot cut times `TS`.

## 3. Characters
- 30 ready avatars: `assets/av30/avatars30.obj` (+ one 1024×512 atlas per avatar = clothes + face tile + hair). Contact sheet of all 30: run the lineup code in LESSONS.md or look at `examples`. Cast map: `roblox/catalog_pools_and_avatars.json` → `cast_roles_used`.
- They are already imported, rigged and face-wired in both `blender/*_scene.blend` files (collection `CAST`, objects `AvatarNN_ROOT/HIP/NECK/LSH/RSH/LHIP/RHIP` + meshes `AvatarNN_Head/Torso/Left Arm/...`, `AvatarNN_Acc0` = hair).
- New avatars: in Roblox Studio run `roblox/build_avatars.lua` (needs the pools in `ServerStorage.CatalogPools` as JSON; the JSON is in the roblox folder). Then **File → ".obj olarak dışa aktar"** with the folder selected. Re-import with `tools/v02_cast.py` (OBJ import scale 0.3, forward −Z, up Y, split groups) and rig with `tools/blender_rig.py` (called by v02_cast). Generate face sequences with `python tools/face_seq_v02.py head_atlas.json assets/faces assets/faceseq` (head_atlas.json comes from the Blender snippet in LESSONS.md).

## 4. Sets
- Already inside the scenes: video02 = small low-poly town (`SET_Town`), classroom (`SET_Class` ≈ x 295–304), restaurant/cafeteria with curved glass (`SET_Cafe` ≈ x 595–605), bedroom (`SET_Bedroom` ≈ x 896–903), house kitchen (`SET_House` ≈ x 1198–1205), bus, teddy, pizza. video03 = city block with park/river/shops (`SET_Town` at origin, scaled 0.55) + the same interiors + T-rex + comic props.
- New sets: Blender MCP `search_assets(query, source="sketchfab")`, then `import_asset(source="sketchfab", id=UID, target_size=metres)`. Move each import into its own `SET_*` collection far from the others (x += 300 per set). Delete imported lights, cameras and backdrop planes. Measure floors and tables with `scene.ray_cast` and rescale to the 1.5 m kids (see LESSONS).
- Toolbox (Studio): `search_asset` / `insert_asset`, then delete all `LuaSourceContainer`s, then export via OBJ.

## 5. Animation script
- Copy `tools/v03_anim.py` (or `v02_anim.py`) to `tools/vNN_anim.py`. The top part (everything before `# ---- shot table`) of `v02_anim.py` is the shared library: `key_root, key_pose, act(kind), walk_path, faces/key_face, make_tag/tag_on, key_cam/cam_move, key_look(LOOKS), lights_for, place, park_all, ground()`. `v03_base.py` loads that library plus `v03_shadows.py` (fake "true shadow" silhouettes: `build_sil`, `put_shadow`).
- Joint convention: angles in degrees, **X positive = forward** (arm raised in front, leg forward, head nods down). `RSHy` positive = right arm outward, `LSHy` negative = left arm outward. `NECKz` turns the head. Characters face −Y at yaw 0; `yaw_to(direction)` gives the yaw.
- `act()` kinds: idle, walk, sadwalk, wave, laugh, point, talk, shrug, shake, eat, whisper, breath.
- Each shot: `f0, f1 = shot(i)`, `park_all(f0, keep=[...])`, `key_look(f0, "golden|sunset|morning|day|interior_warm|night|class|...")`, `lights_for(f0, {"light_name": watts})`, place and animate characters, faces, props, then `cam_move(f0, f1, cam_start, target_start, cam_end, target_end, lens)`.
- Run in Blender (MCP `execute_blender_code`): `exec(open(r"...\tools\vNN_anim.py", encoding="utf-8").read())`. It's re-runnable: it clears its own keys, tags and lights.

## 6. Check (never skip)
- Preview stills: set `PREVIEW_FRAMES = [mid frame of each shot]` then exec `tools/v02_preview.py` (25 % res, 16 samples) and build a contact sheet with PIL. Look at **every** shot: subject visible? camera inside something? dark? untextured? z-fighting? skybox visible outside?
- Debug top view: `TOP = (frame, cx, cy, size_m, z_cut, "name")`, then exec `tools/v02_top.py`. The magenta cone shows the camera.
- Fix, re-run, re-check. Then one full-resolution frame per look to judge lighting.

## 7. Final
- Render settings: 1080×1920, 100 %, EEVEE, raytracing on, fast GI, soft shadows, volumetrics, 28 TAA samples, AgX, compositor `V2Comp` (Render Layers → Glare Bloom → output). Output `work/frames/vNN/f_####.png`. Save, then `blender -b scene.blend -a` in the background (≈ 3.5–5 s per frame).
- Mux: adapt `tools/make_final_v03.py` (paths, `DUR = frames / 24`, output name). It writes `captions.ass` (word-by-word) and mixes voice + looped music + fade. Add SFX with extra `-i` inputs and `adelay` into the amix if you use them.
- Verify the mp4 (extract 6 frames across it and look), copy to Downloads, delete the frame folder.

## Recipes
- **Grass texture** (material `GREEN01` in the town): two noise layers → color ramps (dark/light greens) multiplied, fine noise + voronoi → bump 0.35. Code is in this session's history; reuse the material from video02/03 scenes (append it).
- **Price tags / glowing words**: `make_tag(key, text, style, owner, size)` (emissive Arial Black text + dark plate, TRACK_TO camera, parented to the owner's root at z 1.95), `tag_on(tag, f0, f1)`, `tag_scale_pop`.
- **Fake true-shadows**: `build_sil(name, avatar, pose, extras)` → `put_shadow(key, owner, f0, f1, length, d, z=ground+0.012)`. Turn real shadows off with `no_real_shadow(avatar)`.
- **Face expression at a frame**: `key_face("Avatar29", frame, "cry")`. `faces(n, f0, f1, expr)` adds blinks.
