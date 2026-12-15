# ROBOX IN THIS WORLD — realistic look + VFX (for EVERY video: "In this world" Shorts AND films)

The owner wants realistic videos, not low poly. Default for every new video: `new_video(slug, base="ik", map=<new>)`.

## Look checklist (do all of it)
1. **IK cast** (`base="ik"`, blocky rig, bendy limbs) + the owner's **v2 face pack** (`use_face_pack("v2")`).
2. **Realistic location, different every video**: `map_candidates` / `map_pick` → Poly Haven photo HDRI (4k) as the
   world + PBR ground (`maps.apply_map`). Already used maps are tracked in `assets/maps/used.json`.
   **INDOORS NEVER use a photo HDRI as the room** (video07: the floor never met the photo walls, scale was wrong — the owner
   rejected it). Indoors = a real 3D room model: Sketchfab CC-BY classroom / hallway / house interior (owner's Chrome), or our own
   modelled room. HDRIs are for OUTDOOR worlds only.
   Indoor/horror worlds: Backrooms VR model (`tools/br_model.py`), Poolrooms (`tools/poolrooms.py`: gothic vault hall,
   tiled tube, pool hall), pastel suburb (`tools/suburb.py`, Sketchfab house recoloured).
3. **Skyboxes**: SBS cloudy skyboxes (CC0) `assets/skyboxes_sbs/sbs_sky_01..25.png` (+ `_sheet.jpg`, README).
   `use_skybox(sky, strength, rotation, reflect=True)`: camera + glossy rays see the sky (puddles/windows reflect it).
   Looks → sky: day 4, class 5, morning 8, golden 2, eve 17, sunset 21, interior_warm 3, storm 10, night 12.
   One sky per video (switching skies in one run tints the world).
4. **Light**: one motivated key light (sun / window / fluorescent rig), soft fill, rim on dark characters;
   `light_rig` in interiors (only those lights cast shadows → fast). Horror: flicker 1–2 lights, volumetric haze.
5. **Camera**: eye height, 24–35 mm wides, 60–85 mm close-ups with DOF (`camera_dof` / `close`), slow dollies,
   light hand-held in tension (`move(..., hand=0.01–0.03)`), motion blur 0.4. Face visible in every dialogue beat.
6. **Graphs smooth** (`smooth_graphs`, `graph_polish`) + `no_teleport_blur` before rendering.
7. **Colour**: AgX, a look per scene (Punchy for bright daylight, base contrast for horror), never pink/purple tints
   (one sky per video, unkey_view after changing worlds).

## VFX — how each one is made (v04_realism.py unless noted)
| Effect | Function | How it works |
|---|---|---|
| Blood pool | `blood_pool_3d(name, loc, f0, grow, radius, blobs)` | metaball ellipsoids that grow and merge like liquid; glossy dark-red coat material |
| Blood splash | `add_blood_splash(name, origin, f0, count, power)` | drops on ballistic arcs (keyed, no sim), each lands as a decal |
| Blood drip | `blood_drip(name, armature, bone, point, f0)` | metaball streak parented to a bone + falling drops |
| Wall/floor/ceiling blood, arrows | `add_decal(name, loc, image, size, normal)` | alpha decal plane on the surface; `assets/vfx/blood_*.png`, `blood_arrow.png` (our own watercolour arrow) |
| Rain / puddles / wet ground | `add_rain`, `add_puddles`, `add_water`, apply_map(wet=) | falling streak particles; puddles reflect the sky; wet = lower roughness |
| Steam / gas / smoke | `backrooms.steam`, `gas` | volume cube with noise density, rising + fading |
| Mud | `backrooms.mud` | displaced dark glossy blob decal |
| Fire | `add_fire` | volume + emission flames + flickering point light |
| Water wading | `wade_fast` (tools/film) | bow-wave ring around the legs, ripple rings, droplets per step, splash sounds — from root motion |
| Hair / cape / blanket | `hair_sway` / `hair_multi`, `add_cape`, `add_blanket` | spring-damper hair (stable, no sim); cloth only for an outer jacket/blanket (clothes stay printed textures) |
| Grass | `suburb.grass_3d` + lawn texture (`tools/make_lawn_tex.py`) | GN-instanced blade clumps near the action + bright lawn texture far away |
| Glowing doors / portals | `portal_door`, `door_vanish` (film_common) | emissive backface-culled plane + area light, keyed on/off |
| Blackout / flash | `exposure_keys`, `flicker`, `blackout` | key view exposure; lights dip randomly |
| Monster turn | `mimic_turn`, `backrooms.hollow` | materials mix to tar, bones stretch; hollow = tall tar copy with glowing eyes |
| Flashlight | `flashlight(n, f0)` | IK hand forward, torch mesh, shadowed spot light on the hand bone |
| Ghosting fix | `no_teleport_blur` | moves cut jumps to half frames, smooths hit-stop holds |

## "In this world" Shorts (vertical) with the same realism
- Topic: `inthisworld_auto_topic()` → write candidates → `topic_check` → best GOOD one (≥ 8/10, not similar).
- The rule must be VISIBLE in the first 2 s (a VFX from the table: glow, numbers, colour, shadow, blood, water...).
- `new_video(slug, base="ik", map=<new map>, wet=…)`, animation with anim_pro, close-ups with faces, then
  `render_final(engine="eevee_fast", upscale=True)` and the normal voiceover/CapCut pipeline.
