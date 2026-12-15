# ROBOX IN THIS WORLD — making a SHORT FILM ("film yap")

Learned on video06 *We Opened The Yellow Door* (5:11, horizontal 1080p, 4 worlds, 7040 rendered frames + 5 chapter cards).
Tools: `film_new` → write `seg_*.py` → `film_preview` / `film_previews` → fix → `film_render` → `film_status` (→ `film_stop`).
Kit: `tools/film/` (film_common, wade_fast, steps_extract, post, run_film, film.example.json, examples_video06/seg_*.py).

## 1. Story + structure
- 5 or 10 minutes, HORIZONTAL 1920x1080, 24 fps. 3 chapters minimum, a twist, an ending that flips the opening.
- No voiceover unless asked: the film is told with picture + music + SFX (faces, staging, blood, light).
- One **segment = one world** (city HDRI, Backrooms, Poolrooms, suburb ...) = one Blender run. Frames are GLOBAL
  film frames; `film.json` → `segments` gives each world its range. Never mix an HDRI world and a dark interior
  in one segment (world/exposure switching flickers).
- Plan beats as shots: establishing wide → reactions (close-ups) → action → reaction. ~3–6 s per shot.

## 2. Segment script rules (`seg_<name>.py`)
- Start: `exec(film_common)` → build the world → `park_all(F0, CAST4)` → **`purge_unused()` immediately**
  (deletes the 26 unused avatars; scene evaluation 0.24 s → 0.04 s per frame = 6x faster for EVERY per-frame step).
- World helpers: `maps.apply_map(map.json)` (photo HDRI + PBR ground) / `backrooms_vr()` (Sketchfab model, CC-BY) /
  `poolrooms.vault_hall()` `tile_corridor()` / `suburb()` + `suburb_world()`; then `unkey_view(0)` (the town scene
  keys exposure — if you forget, everything renders 0.45 EV dark).
- Animation with `anim_pro` (guide('animation')): `walk_pro` / `idle_pro` / `turn_pro` / `anticipate`; IK hands for
  contact (door handle, grab, push, flashlight); faces with `key_face` / `faces`.
- Cameras: `shot` (hard cut), `move` (dolly, `hand=` for hand-held), **`close(f0, f1, n, side, dist)` follows the
  character's real root motion** — use it for every close-up (fixed positions end up inside walls / behind hair).
  Check wide shots with `cam_check`. Close-ups: 60–85 mm, f/1.8–2.8; wides 22–30 mm, f/4–6.
- Long hair is hung on the TORSO (`<av>_Acc0` under `<av>_HIP`): `hair_multi` handles it (one pass for all avatars).
- `finish(seg)` does: purge → hair_multi → smooth_graphs (auto-clamped Bezier + 1-2-1) → no_teleport_blur → save →
  stills (preview) or the animation (render).

## 3. Speed rules (render budget ≤ 4 h)
- EEVEE fast, 12 samples, 50 % resolution, motion blur 0.4, then Real-ESRGAN x2 (0.11 s/frame). Measured:
  city 1.5 s/f, Backrooms 1.0–3 s/f, Poolrooms 2.6 s/f, suburb 3.2 s/f.
- The scene BUILD is single-threaded Python. Never loop `frame_set` per frame for VFX: read fcurves instead
  (`root_at`, `wade_fast`, `steps_extract`). The old per-frame water wading took 50+ min to build; `wade_fast` 0.13 s.
- Share meshes for many small props (drops, rings): `bpy.data.objects.new(name, shared_mesh)`, never `bpy.ops` in loops.
- 2 Blenders in parallel max on 16 GB RAM (check free RAM first). Run independent segments side by side.
- Resume: `use_overwrite=False` + placeholders; before resuming delete 0-byte PNGs (run_film does).

## 4. Safety rules (things that killed renders)
- **No visible console windows.** The owner closes "terminals" → the render dies. `run_film.py` uses pythonw +
  CREATE_NO_WINDOW. Never start renders with plain `cmd /c` windows.
- Keep the PC awake while rendering (SetThreadExecutionState in run_film). Real Sleep stops the render; turning the
  screen off is fine. Never shut the PC down unless the owner asks for it in that conversation.
- Stop only this film's processes (`film_stop`), never all blender.exe.
- Blender's print() is buffered in logs → don't promise "5 minutes" from a log. Give a range, then measure the frame
  rate from the PNG timestamps (`film_status` does) and give the real ETA. Be honest about delays.

## 5. Post (`post.py`, all driven by film.json)
1. `rerender`: delete + re-render frame ranges after edits (e.g. the owner asks for more blood).
2. `upscale`: Real-ESRGAN realesr-animevideov3 x2 → frames/.
3. `cards`: chapter cards = black screen, **red neon Share Tech Mono title + small white IBM Plex Mono line**,
   neon flicker on, film grain, 3.5 s, Backrooms ambience under them. English text. No end card unless asked.
4. `audio`: footsteps from the real root motion (Kenney CC0 carpet/concrete/grass) + one-shot SFX + room-tone loops +
   wade_fast water steps + music; cards inserted into the sound at the same points.
5. `encode`: parts (film ranges + cards) → concat → mp4 in Downloads.

## 6. Music + sound rules
- The owner's track where they say (video06: their beat from the city opening until 1:37 in the Backrooms walk).
- Horror library `assets/music_horror/wav` (CC0). NEVER TEMPOREX "Numbers".
- Never download music/ambience from YouTube (A24's Backrooms ambience and Liminaut's Poolrooms mixes are copyrighted).
  Make our own: `tools/make_ambience.py` (Backrooms hum/rumble/thuds, Poolrooms pads/drips) → `assets/music_own`.
- "[FREE] … type beat": credit the producer per their terms.

## 7. Blood, light, VFX in films
- Lots of blood when asked: `blood_pool_3d` (thick glossy metaballs), `add_blood_splash` (flying drops → decals),
  `add_decal` on walls (normal = wall direction) and on the ceiling, `blood_drip` from a hand/head bone, drag trails.
  Dark red (0.09, 0.002, 0.004), roughness 0.05, coat 1.0. Yellow walls make thin blood look brown → bigger + darker.
- Black monsters (Mimic): `mimic_turn` (every material mixes to tar, height/arms stretch) + a cold rim light behind.
- Flashlights: `flashlight(n, f0)` (IK hand + torch + shadowed spot); blackouts: key the exposure (`exposure_keys`).
- Doors to other worlds: `portal_door` (glowing doorway, backface culled) + `door_vanish`.
- Water: `wade_fast` (bow wave ring, ripples, droplets, splash sounds from root motion).

## 8. Assets + credits (put them in the description)
- Sketchfab via the owner's logged-in Chrome (CC-BY / CC0 only, never NC). Recolour with per-object material slots
  (`slot.link = "OBJECT"`) — e.g. "American House" (AleixoAlonso) siding tinted pastel.
- Credits list lives in `film.json → credits`.
