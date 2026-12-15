# Lessons learned (bugs we hit and how they were fixed). Read before you start.

## Roblox Studio
- **Do NOT rename avatar body parts before exporting.** Studio only bakes Shirt/Pants into the texture when parts keep their R6 names (Head, Torso, Left Arm…). Renamed parts export grey with no clothes.
- Rename the hair handles to a unique name (`Hair01`…) before the export, otherwise names collide across avatars.
- Each avatar exports as one atlas (`HairNN1_diff.png`, 1024×512): clothes + face tile (top-right 1/8 × 1/4) + hair texture. The face tile is what the face sequences replace (UV u > 0.875, v > 0.75).
- "File → .obj olarak dışa aktar" (Export as .obj) exports the whole place. Filter by object names after import. Create the target folder first, otherwise Studio says "Yol yok".
- Hair can cover the face: raycast from the face to check (the `face_safe_hair_note` list in `roblox/catalog_pools_and_avatars.json` is pre-tested).
- `AvatarEditorService:SearchCatalog` throttles after about 8–10 queries. Do batches of 4 with `task.wait(1)`.
- Toolbox models often contain hidden malicious scripts. Always delete every LuaSourceContainer.
- Don't click around Studio menus blindly, and don't launch Studio with open_application (it opens a second instance).

## Blender import / rig
- OBJ import: `bpy.ops.wm.obj_import(filepath, global_scale=0.3, forward_axis='NEGATIVE_Z', up_axis='Y', use_split_groups=True)`. Without `use_split_groups` everything becomes one object.
- **Call `bpy.context.view_layer.update()` before every re-parent** (stale matrices scatter the parts). `tools/v02_cast.py` does this.
- Characters face −Y. A positive raw X rotation on a joint swings the limb **backward**. The helpers negate it, so poses use positive = forward.
- glTF and Sketchfab imports use QUATERNION rotation mode. Set `rotation_mode = "XYZ"` before assigning `rotation_euler` (otherwise your rotation is silently ignored).
- `libraries.load(... scenes)` appends all objects of that file. Don't do it, it polluted the scene once.
- Opening another file inside the same `execute_blender_code` call breaks the context. Open in one call, work in the next.
- Image sequences (face sequences) can't be packed. They load from `assets/faceseq`. ImageUser: `frame_duration=1`, `frame_offset = index-1`.

## Sketchfab / sets
- After `read_homefile` or a new file, set `scene.blendermcp_use_sketchfab = True` again or the MCP search fails ("addon too old").
- `import_asset` needs `target_size`. It normalises the **whole** import (backdrop planes included). One restaurant came in 2.6× too small because of its backdrop. Check bounding boxes, delete backdrops, then rescale.
- Scale everything to 1.5 m kids: classroom ×0.6 (desks 1.26 → 0.76 m), cafe ×0.85, house ×0.72, city block ×0.55.
- Some Sketchfab models are untextured white (an early cafeteria). Replace them (rule 11).
- Imports can bring lights and cameras. Delete them (a bus had suns inside).
- Find floors, tables, walls and pillars with `scene.ray_cast`: a downward grid finds tables (z ≈ 0.7). Short horizontal rays at z 1.6 find walls, glass and pillars. A character was once standing **inside** a pillar, and a camera inside a cabinet made a shot black.
- The town ground is not always at z = 0 (one town was at 7.15). Use `ground(x, y)`.

## Look
- Skybox texture from Sketchfab ("FREE - SkyBox Anime Sky") was **upside down**. Mapping node scale Z = −1. It's shown only to camera rays (Light Path → Mix shader); the procedural sky keeps lighting. Tint per look (`SKYTINT`).
- Exposure: the owner wants it less bright. The LOOKS table uses exposure −0.35 to −0.65 by day.
- Night interiors go black easily. Add a soft fill/key area light aimed at the faces (`aim=` in `light()`), and check light directions (several were aimed at walls).
- Fake shadows must be opaque-ish (alpha 0.8, DITHERED). Alpha-blended pieces overlap and look patchy. Read shapes from a higher camera (top-down 45–70°). From a low camera they look like dark blocks.
- Volumetric cube in the cafe gives god rays (density 0.035). Bloom via compositor Glare "Bloom".

## CapCut automation (computer use)
- The window must be **maximized and in front** (`ShowWindow(hwnd, 3)` + `SetForegroundWindow`). In the restored state clicks land in the wrong place or are ignored.
- Clicking in the right panel sometimes deselects the clip. Clip selection works with mouse-down/up on the clip. Ctrl+A with focus outside the text box selects **all clips**. Double-click inside the text box first.
- Reusing a text clip that already produced speech may silently refuse to generate. Drag a **new** "Varsayılan metin" above the tracks for each chunk.
- "Konuşma oluştur" often needs two clicks. Confirm by watching the textReading folder for a new wav.
- When Blender renders in the background the CapCut UI gets very laggy. Do the voice before or after rendering.

- CapCut has an invisible TOPMOST/LAYERED overlay window also titled "CapCut"; the real editor frame is the other one (it may be minimized). The MCP picks the non-overlay window, restores+maximizes it and re-checks the foreground before EVERY click (other apps, e.g. the agent's own window, steal focus).

## Rendering / files
- Background render: `"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b scene.blend -a`. ~1200–1400 frames take 1–1.5 h. `use_placeholder=True` + `use_overwrite=False` lets you restart.
- If you notice a global bug (like the upside-down sky) mid-render: stop it, fix it, delete the frames, restart. Don't ship it.
- Keep the disk clean: delete frame folders after the mp4 is verified.

## Snippets
Sentence start times from words.json:
```python
import json; w=json.load(open('words.json')); cur=[]; st=None
for x in w:
    st = x['s'] if st is None else st; cur.append(x['w'])
    if x['w'].rstrip('"').endswith(('.','?','!')): print(f"{st:6.2f}-{x['e']:6.2f} {' '.join(cur)}"); cur=[]; st=None
```
Head atlas map for face sequences (in Blender): for each `AvatarNN_Head`, take the material's image node whose name ends with `_diff.png`, then write `{"AvatarNN": [mat, abs_path, 1]}` to JSON.

## video06 film "We Opened The Yellow Door" — mistakes and how they were fixed
| What went wrong | Why | Fix (now in the kit) |
|---|---|---|
| Render slowed from 1.5 to 5 s/frame mid-segment | 26 hidden, unused avatars still evaluated every frame (x3 with motion blur) | `purge_unused()` right after `park_all` (0.24 → 0.04 s scene eval) |
| Poolrooms build took 50+ min | water wading did `frame_set` per frame for 1200 frames + `bpy.ops` per droplet with 30 rigs in the scene | `wade_fast` reads root fcurves, shared meshes, no ops: 0.13 s |
| Renders died twice | the owner closed the visible `cmd.exe` windows (they looked like spare terminals) | `run_film.py` (pythonw, CREATE_NO_WINDOW), never visible windows |
| A 2nd render pass would have overwritten frames | — | `use_overwrite=False` + placeholders; delete 0-byte PNGs before resuming |
| City scene / suburb rendered 0.45 EV dark | the town scene keys `view_settings.exposure` per shot | `unkey_view(0)` after building a non-town world |
| Yellow door invisible in the city | its collection BACKROOMS was excluded by `apply_map` | `_unexclude("BACKROOMS")` in `portal_door` |
| Portal glow invisible from the front | plane normal pointed backwards + backface culling | rotate +90° so the normal faces the front (-Y) |
| Close-ups inside walls / behind hair / blurred | fixed camera positions while characters move | `close(f0, f1, n, side, dist)` follows the real root motion |
| Floating flesh cube at the door | `hide()` keyed before the walk's last keys → root came back | hide after the last walk key |
| Mia's long hair did not sway | long hair accessory hangs on `<av>_HIP`, not the Head bone | `hair_multi` also takes `<av>_Acc*` under HIP/NECK/CHEST |
| Torch/flashlight treated as hair | hair_sway grabbed every bone-parented mesh | only Head-bone meshes, `FILM_*` excluded |
| Hair sim took ages | `hair_sway` re-evaluated the scene once per avatar per frame | `hair_multi` = one pass for all avatars |
| Suburb houses: gables poked through the roof, white houses | ridge axis wrong; tint applied to the wrong material and `slot.link='OBJECT'` read before tinting | front-gable roof; the owner's Sketchfab house, tint Main_Walls `Wood058_2K` + plaster, tint first then link |
| `Vector(a, b, 0)` crash at the end of a render | mathutils.Vector takes ONE sequence | `Vector((a, b, 0))` — run every new segment once (film_preview) before the full render |
| Backslashes in paths became control chars (`\t`, `\a`, `\b`) | patches written through a bash heredoc + Python normal strings | write patch files with the editor, use raw strings / `os.path.join` / forward slashes, grep for control chars |
| Arrow decal "pointing the wrong way" (false alarm) | camera faces the wall → screen-left = the corridor's forward | check direction in world space before "fixing" |
| Blood looked brown on yellow walls | thin pools + yellow bounce light | bigger + darker pools (0.09, 0.002, 0.004), wall/ceiling decals, rim light on the monster |
| Promised "5 minutes" several times, wrong | Blender log prints are buffered; build time unknown | give ranges, measure the frame rate from PNG timestamps (`film_status`) |
| YouTube Studio "unsupported browser" page | headless Chromium user agent | the uploader clicks "SKIP TO YOUTUBE STUDIO" |
| Wanted A24 / Liminaut YouTube ambience | copyrighted | `tools/make_ambience.py` synthesises our own |
| Foot sliding in walks | swinging-stick walk + root sliding | `anim_pro.walk_pro`: world-space planted feet, lift-first swing (measured: no sliding at stance) |

## video07 — indoor maps
| What went wrong | Why | Fix |
|---|---|---|
| The "classroom" looked fake: pink palace walls, a giant door, the floor not meeting the walls (owner: "bu map bok gibi") | an INDOOR photo HDRI (Large Corridor) used as the room + a flat PBR ground plane: the photo has no depth, scale and floor line never match | **Never use an indoor HDRI as a set.** Indoors = a real 3D model (Sketchfab CC-BY classroom / hallway, or our own modelled room). HDRIs only for OUTDOOR worlds (sky + far background) |
| Characters on chair height, cameras 3 m too high | `ground()` raycast hit chairs and the rain cloud | measure the floor ONCE before props/VFX exist (`FLOOR = ground(...)`); ground() now skips V7C_/PRW_/FILM_ VFX |
| Umbrella 3.3x too big | moved from the hand bone (rig scale 0.3) to the ROOT keeping its local scale | reset `scale = (1,1,1)` after re-parenting |
| Walks still running in later shots | a 8 m walk in a 3.8 s shot: walk_pro keys every frame until the path ends | path length ≤ speed × shot length (walk_pro returns the end frame — check it against the next cut) |
