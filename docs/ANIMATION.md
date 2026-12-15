# ROBOX IN THIS WORLD — high-quality animation (IK cast + graph editor)

The owner's verdict on the old animation: bad (sliding feet, stiff swinging arms, linear moves, dead holds).
Use `tools/anim_pro.py` (exec after ikrig.py) for ALL character motion. Old `walk_path`/`act("walk")` = forbidden.

## The API
```python
fe = walk_pro(n, f0, [p0, p1, p2], style="walk", speed=None, ground_fn=lambda x, y: ground(x, y, 30.0))
#   style: walk 1.25 m/s | run 3.6 | sneak 0.7 | scared 1.0 | tired 0.8 | limp 0.8   (returns the frame it stops)
idle_pro(n, f0, f1, mood="calm")          # calm | scared | tired | alert — NEVER leave a character frozen
turn_pro(n, f0, f1, look_at)              # stepping turn instead of a spin
anticipate(n, f, pose_a, pose_b)          # wind-up -> hit -> overshoot -> settle (key_pose dicts)
ease_key(obj, "location", f, value, kind="BACK", ease="EASE_OUT")   # graph-editor curves on any property
graph_polish(n)                           # auto-clamped handles + list of dead holds
e = gesture(n, f, kind, dur=None, strength=1.0)   # acting beats, returns the end frame:
#   talk | point | shrug | wave | nod | headshake | hands_head | cover_mouth | cry | hug | push | flinch | look_around |
#   pickup | sit | stand_up | stumble_fall | get_up | think | arms_crossed | facepalm | celebrate
#   each one = wind-up -> action -> overshoot -> settle, body leads, arms +2 f, head +3 f, IK hands where they touch.
#   After a gesture: ik_reset(n, e + 8, "BEZIER") + plant_feet(...) or the next gesture / idle_pro.
```
`walk_pro` = foot-planted IK locomotion: the stance foot is glued to the floor in WORLD space (re-expressed in the
moving character frame each frame), the swing foot lifts first, travels on an eased arc and sets down vertically;
trapezoid speed (accelerate/decelerate), smooth turning, hips bob/sway/twist, chest counter-twist, arms counter-swing
lagging the hips 3 frames, head steady. Measured on the test walk+run: planted feet hold still.

## Graph editor rules (what "kaliteli graphlı" means)
- **No LINEAR moves between poses.** Poses use Bezier with AUTO_CLAMPED handles (no overshoot at holds) or an easing
  curve: SINE/QUAD for soft moves, CUBIC/EXPO for snappy ones, **BACK** for overshoot (head turns, landing, a door
  slam), BOUNCE/ELASTIC only for cartoony beats. LINEAR is only for per-frame baked data (walk_pro) and cameras on rails.
- **Spacing**: slow-in/slow-out on every start and stop; fast moves = fewer frames, not linear interpolation.
- **Holds are alive**: a "hold" still moves 1–3 % (breathing, idle_pro). `graph_polish` lists dead holds — fix them.
- **Offsets / overlap**: never key the whole body on the same frame. Hips lead, chest +1–2 f, head +2–3 f,
  arms +3–4 f, hair/accessories via hair_multi.
- **Arcs**: hands, heads and feet travel on arcs (add a mid key lifted/offset), never straight lines.
- **Anticipation + follow-through** for every action (punch, jump, grab, start running, stop): `anticipate`.
- **Timing** (24 fps): blink 3–4 f, head turn 8–12 f, reach 10–14 f, sit down 20–30 f, scared step back 12–16 f,
  big reaction 6 f in + 12 f settle. Hit-stop: 2 f hold max (no_teleport_blur handles it).
- **Contact**: feet never slide or float (walk_pro/plant_feet), hands touch what they hold (ik_hand on the prop),
  characters never overlap (formation + cast_overlaps).
- **Faces**: change the face 2–4 frames BEFORE the body reacts; blink with faces(..., blink=True).

## Shot-level rules
- Every shot has one clear action; cut on action; reaction shots 1.5–3 s.
- Close-ups follow the character (`close`), wide shots show the whole body + where they go.
- Preview a contact sheet of every shot (film_preview / preview_shots) BEFORE the full render; check feet, hands,
  faces, intersections, camera inside walls.
