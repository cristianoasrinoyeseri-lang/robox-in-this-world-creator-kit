"""CH1 end + CH2 'The Mimic' in Level 0 (Backrooms VR model, extended grid). Film frames 1441-4560.
Corridor used: x -12..-8.3, y 273.1..296.9 (the middle tile), top room y 290-297, bottom strip y 273.1-275.6 (x -12..12.2)."""
exec(open(r"C:\RoboxKit\work\video06\film\film_common.py", encoding="utf-8").read(), globals())
exec(open(K + r"\tools\br_model.py", encoding="utf-8").read(), globals())
backrooms_world(strength=0.3)
T = backrooms_vr((0, 300, 0), grid=(3, 2))
F0, F1 = seg_range("br")
park_all(F0, CAST4)
for n in ALL:
    if n not in CAST4: set_visible(n, F0, False)
sc.frame_start, sc.frame_end = F0, F1
CX = -10.15
def P(x, y, z=0.0): return Vector((x, y, z))
NORTH, SOUTH, EAST = Vector((0, 1, 0)), Vector((0, -1, 0)), Vector((1, 0, 0))

# ---- lights: a fluorescent rig that follows the group, a second one up the corridor
rig = light_rig("main", energy=95); rig2 = light_rig("far", energy=70)
key_rig(rig, F0, P(CX, 276)); key_rig(rig2, F0, P(CX, 287))
exposure_keys([(F0, 4.5), (F0 + 14, 0.0, "LINEAR")])          # white flash in from the city's light

# ---- 1441-1560: they come out of a yellow door in the south wall
door = portal_door("br_in", P(CX, 273.25), math.pi, color=(1.0, 0.88, 0.55), strength=10, light=120)
door_open("br_in", F0, F0 + 1, 100)
spots = {JAKE: P(CX - 0.7, 276.6), MAX: P(CX + 0.75, 276.3), MIA: P(CX + 0.6, 275.2), LEO: P(CX - 0.4, 274.0)}
for n in (JAKE, MAX, MIA):
    stand(n, F0, spots[n], P(CX, 273.3)); idle(n, F0, 1700, scared=True)
stand(LEO, F0, P(CX, 273.6), P(CX, 280)); walk(LEO, 1450, 1500, P(CX, 273.6), spots[LEO])
stand(LEO, 1500, spots[LEO], P(CX, 280)); crouch(LEO, 1505, 0.28); ik_reset(LEO, 1545); idle(LEO, 1545, 1700, scared=True)
key_face(LEO, F0, "scared"); key_face(JAKE, F0, "surprised"); key_face(MAX, F0, "panic"); key_face(MIA, F0, "worried")
shot(F0, P(CX + 0.4, 279.8, 1.5), P(CX, 273.6, 1.2), 30, 4.0, name="out of the door")
key_cam(1559, P(CX + 0.35, 279.2, 1.45), P(CX, 273.8, 1.15), 32, "CONSTANT")
# ---- 1560-1700: the door shrinks away behind them — no way back
portal_power(door, 1600, True); portal_power(door, 1640, False, "LINEAR")
door_vanish("br_in", 1630, 1660)
for n in CAST4:
    stand(n, 1600, root_at(n, 1600)[0], P(CX, 273.3), "BEZIER")
key_face(LEO, 1650, "gasp"); key_face(MIA, 1655, "cry"); key_face(MAX, 1650, "panic")
move(1560, 1700, P(CX - 1.4, 283.5, 2.45), P(CX, 274.5, 0.9), P(CX - 1.2, 282.6, 2.35), P(CX, 274.5, 1.0), 24, 26, fstop=5.6, name="wide door gone")
# ---- 1700-1900: reactions; Jake (calm) points up the corridor; Leo + Max switch on their flashlights
for n in CAST4: stand(n, 1690, root_at(n, 1690)[0], P(CX, 290), "BEZIER")
close(1700, 1760, MIA, side=0.45, dist=1.5, lens=70, name="mia cries")
close(1760, 1820, MAX, side=-0.45, dist=1.6, lens=70, name="max panics")
key_face(JAKE, 1820, "smug"); act(JAKE, "point", 1830, 1890)
close(1820, 1900, JAKE, side=0.5, dist=1.8, lens=55, name="jake points")
flashlight(LEO, 1880); flashlight(MAX, 1886)
# ---- 1900-2160: walking north up the corridor (hand-held, backwards dolly in front of them)
lane = {JAKE: (CX - 0.6, 1.0), MIA: (CX + 0.6, 1.0), LEO: (CX - 0.6, -0.2), MAX: (CX + 0.6, -0.2)}
for n, (x, dy) in lane.items():
    a = root_at(n, 1900)[0]; walk(n, 1900, 1930, a, P(x, 277.0 + dy)); walk(n, 1930, 2200, P(x, 277.0 + dy), P(x, 283.4 + dy))
    stand(n, 2200, P(x, 283.4 + dy), P(CX, 290)); idle(n, 2200, 2360, scared=n != JAKE)
key_rig(rig, 1930, P(CX, 277.5)); key_rig(rig, 2200, P(CX, 283.5))
flicker(rig["lights"] + rig2["lights"], 1900, 2500, seed=3, rate=0.05)
faces(LEO, 1900, 2160, "nervous"); faces(MIA, 1900, 2160, "worried"); faces(MAX, 1900, 2160, "scared"); faces(JAKE, 1900, 2160, "calm")
move(1900, 2040, P(CX + 0.2, 280.5, 1.5), P(CX, 276.5, 1.25), P(CX + 0.2, 284.8, 1.5), P(CX, 280.6, 1.25), 28, 28, fstop=3.2, name="walk dolly", hand=0.02)
move(2040, 2160, P(CX - 1.2, 287.6, 0.55), P(CX, 281.0, 1.25), P(CX - 1.2, 287.2, 0.55), P(CX, 282.8, 1.25), 22, 22, fstop=5.0, name="low walk")

# ================================ CH2 THE MIMIC
# ---- 2160-2350: a blood arrow on the wall, Mia points at it
arrow = add_decal("arrow", P(-8.32, 285.2, 1.45), "blood_arrow", 1.1, normal=(-1, 0, 0), rot=math.pi / 2)
arrow.scale = (1.1, -0.55, 1)
for k in range(5):
    add_decal(f"arrowdrip{k}", P(-8.36 + 0.0, 284.6 + k * 0.25, 0.004), "blood_252", 0.08 + 0.03 * k)
key_face(MIA, 2200, "scared"); act(MIA, "point", 2230, 2300)
shot(2160, P(-9.6, 283.4, 1.5), P(-8.32, 285.2, 1.45), 45, 2.2, name="arrow")
key_cam(2259, P(-9.7, 283.7, 1.5), P(-8.32, 285.2, 1.42), 50, "LINEAR")
close(2260, 2350, MIA, side=-0.5, dist=1.5, lens=60, name="mia sees")
# ---- 2350-2560: Jake goes ahead "to check", round the corner, out of sight
jake_path = [P(CX - 0.6, 284.4), P(CX - 0.3, 292.2), P(-6.6, 293.0), P(-5.4, 289.2)]
fj = path_walk(JAKE, 2360, jake_path, speed=1.25)
hide(JAKE, fj + 2)
key_face(JAKE, 2360, "smug")
key_rig(rig2, 2360, P(CX, 287)); key_rig(rig2, 2480, P(-8, 292.5))
for n in (LEO, MIA, MAX):
    stand(n, 2360, root_at(n, 2360)[0], P(CX, 292), "BEZIER")
move(2350, 2560, P(CX + 1.45, 280.6, 1.75), P(CX - 0.3, 290.5, 1.3), P(CX + 1.45, 280.9, 1.75), P(-6.8, 292.8, 1.2), 32, 36, fstop=4.0, name="jake goes", hand=0.01)
# ---- 2500-2640: flicker -> BLACKOUT (Jake is taken in the dark)
flicker(rig["lights"] + rig2["lights"], 2500, 2560, seed=9, rate=0.35)
exposure_keys([(2555, 0.0, "CONSTANT"), (2560, -9.0, "CONSTANT"), (2612, -9.0, "CONSTANT"), (2613, -2.5, "CONSTANT"), (2616, -9.0, "CONSTANT"),
               (2626, -9.0, "CONSTANT"), (2627, 0.0, "CONSTANT")])
key_face(LEO, 2556, "panic"); key_face(MAX, 2556, "panic"); key_face(MIA, 2556, "scared")
shot(2560, P(CX + 0.5, 282.0, 1.45), P(CX, 284.0, 1.3), 35, 2.8, name="blackout")
# blood where Jake was dragged away
blood_pool_3d("jake", P(-6.3, 292.3), 2600, grow=8, radius=0.95, blobs=24, seed=4)
add_decal("jakepool", P(-6.3, 292.3, 0.003), "blood_961", 2.4, f0=2600)
for k in range(8):
    u = k / 7; p = P(-6.3, 292.3).lerp(P(-5.3, 289.0), u)
    add_decal(f"drag{k}", p, "blood_961" if k % 2 else "blood_963", 0.55 - 0.03 * k, f0=2600)
add_blood_splash("jakewall", P(-6.1, 293.4, 1.1), 2585, count=18, power=0.7)
# ---- 2640-2800: lights back, Jake is gone; Leo walks up to the blood
for n, dst in ((LEO, P(-8.7, 292.4)), (MAX, P(-9.7, 291.2)), (MIA, P(-10.6, 291.7))):
    a = root_at(n, 2650)[0]; walk(n, 2650, 2760, a, dst); stand(n, 2760, dst, P(-6.3, 292.3)); idle(n, 2760, 2960, scared=True)
key_rig(rig, 2650, P(CX, 285)); key_rig(rig, 2760, P(-9, 291.5))
key_face(LEO, 2700, "scared"); key_face(LEO, 2770, "gasp"); key_face(MIA, 2770, "cry"); key_face(MAX, 2770, "panic")
move(2640, 2720, P(CX, 290.2, 1.55), P(CX, 283.5, 1.3), P(CX, 290.4, 1.55), P(CX, 284.5, 1.3), 30, 30, fstop=3.0, name="where is jake", hand=0.01)
move(2720, 2800, P(-7.6, 290.6, 0.7), P(-6.2, 292.1, 0.05), P(-7.3, 290.9, 0.65), P(-6.0, 291.8, 0.05), 32, 35, fstop=3.5, name="blood low")
# ---- 2800-2960: reactions; then someone walks back round the corner... Jake?
close(2800, 2880, MAX, side=0.4, dist=1.4, lens=70, name="max blood")
show(JAKE, 2885)
back = [P(-5.4, 289.2), P(-6.1, 291.0), P(-7.0, 292.3)]
key_root(JAKE, 2885, back[0], yaw_to(P(-8.7, 292.4) - back[0]), "CONSTANT")
fj = path_walk(JAKE, 2900, back, speed=0.55, amp=0.6)
stand(JAKE, fj, back[-1], P(-8.7, 292.4)); idle(JAKE, fj, 3230)
for x in ("normal",):
    key_face(JAKE, 2885, "stare")
move(2880, 2960, P(-9.6, 290.4, 1.55), P(-5.6, 290.0, 1.25), P(-9.5, 290.6, 1.55), P(-6.3, 291.3, 1.3), 40, 45, fstop=3.0, name="jake returns")
# ---- 2960-3200: relief... then the head tilt
key_face(LEO, 2965, "happy"); key_face(MIA, 2970, "unsure"); key_face(MAX, 2975, "happy")
close(2960, 3040, LEO, side=-0.4, dist=1.5, lens=60, name="leo relief")
head_look(JAKE, 3040, 0); head_look(JAKE, 3090, 8, roll=28); head_look(JAKE, 3200, 6, roll=32)
close(3040, 3200, JAKE, side=0.1, dist=2.0, lens=75, fstop=2.0, name="jake stare", hand=0.002)
key_face(LEO, 3150, "unsure"); key_face(MIA, 3150, "scared")
# ---- 3200-3400: it is NOT Jake — the body turns pitch black, grows, arms stretch
mimic_turn(JAKE, 3230, 3330, height=1.35, arm=1.6)
head_look(JAKE, 3330, -10, roll=0)
key_pose(JAKE, 3330, {"RSH": 25, "LSH": 25, "RELB": 15, "LELB": 15, "NECK": -10})
for n, b in ((LEO, P(-9.4, 290.0)), (MAX, P(-10.2, 288.8)), (MIA, P(-11.0, 289.6))):
    backstep(n, 3260, 3390, root_at(n, 3260)[0], b, P(-7.0, 292.3))
key_face(LEO, 3240, "panic"); key_face(MAX, 3245, "panic"); key_face(MIA, 3250, "scared")
flicker(rig["lights"] + rig2["lights"], 3220, 3400, seed=12, rate=0.25)
move(3200, 3330, P(-10.6, 289.4, 0.5), P(-7.0, 292.3, 1.7), P(-10.3, 289.8, 0.45), P(-7.0, 292.3, 2.0), 24, 24, fstop=4.5, name="the turn", hand=0.006)
close(3330, 3400, MIA, side=0.45, dist=1.4, lens=70, name="mia screams")
# ---- 3400-3500: RUN. Max trips.
run(LEO, 3400, 3480, root_at(LEO, 3400)[0], P(CX - 0.4, 278.0))
run(MIA, 3404, 3484, root_at(MIA, 3404)[0], P(CX + 0.5, 278.3))
run(MAX, 3402, 3462, root_at(MAX, 3402)[0], P(CX + 0.1, 285.6))
fall_down(MAX, 3462, P(CX + 0.1, 285.0), yaw_to(SOUTH), 3472)
run(JAKE, 3410, 3492, P(-7.0, 292.3), P(CX + 0.1, 286.7))
stand(JAKE, 3492, P(CX + 0.1, 286.7), P(CX + 0.1, 285.0))
key_face(MAX, 3462, "sob")
for n in (LEO, MIA):
    stand(n, 3484, root_at(n, 3484)[0], P(CX, 286), "BEZIER"); idle(n, 3484, 3700, scared=True)
move(3400, 3500, P(CX - 0.8, 281.5, 1.4), P(CX, 290.0, 1.3), P(CX - 0.6, 280.0, 1.35), P(CX, 286.0, 1.0), 26, 26, fstop=4.0, name="run", hand=0.03)
# ---- 3500-3700: the Mimic kills Max (lots of blood)
ik_hand(JAKE, "R", 3505, (0.15, 0.45, 0.6)); ik_hand(JAKE, "L", 3505, (-0.15, 0.45, 0.6))
key_root(MAX, 3505, P(CX + 0.1, 285.0, 0.12), yaw_to(SOUTH), "CONSTANT", pitch=-1.45)
key_root(MAX, 3520, P(CX + 0.1, 285.6, 0.75), yaw_to(NORTH), "BEZIER")          # lifted up by the neck
key_pose(MAX, 3520, {"RSH": 40, "LSH": 40, "RELB": 60, "LELB": 60, "NECK": -25}, "BEZIER")
ik_hand(JAKE, "R", 3520, (0.1, 0.55, 1.55)); ik_hand(JAKE, "L", 3520, (-0.1, 0.55, 1.55))
key_face(MAX, 3520, "panic")
for k, f in enumerate((3545, 3570, 3592)):
    key_root(JAKE, f - 2, P(CX + 0.1, 286.7), yaw_to(SOUTH) + 0.05 * (k % 2), "BEZIER")
    add_blood_splash(f"max{k}", P(CX + 0.1, 285.75, 1.55), f, count=75, power=1.9)
    key_root(MAX, f, P(CX + 0.1, 285.6, 0.75 + 0.04 * (k % 2)), yaw_to(NORTH) + 0.08 * (-1) ** k, "BEZIER")
for k in range(12):
    add_decal(f"maxwall{k}", P(-8.33 + 0.0, 283.9 + k * 0.28, 0.6 + 0.35 * (k % 4)), "blood_961" if k % 2 else "blood_949", 1.05, normal=(-1, 0, 0), f0=3546 + 3 * k)
key_face(MAX, 3600, "blank")
fall_down(MAX, 3606, P(CX - 0.2, 285.1), yaw_to(EAST) + 0.4, 3616)
ik_reset(JAKE, 3608)
blood_pool_3d("max", P(CX - 0.3, 285.3), 3614, grow=70, radius=1.8, blobs=34, seed=7)
key_face(LEO, 3540, "panic"); key_face(MIA, 3545, "sob")
shot(3500, P(CX - 1.0, 279.2, 1.45), P(CX + 0.1, 285.7, 1.3), 40, 4.0, name="kill pov")
key_cam(3599, P(CX - 0.95, 279.6, 1.45), P(CX + 0.1, 285.7, 1.45), 45, "LINEAR")
move(3600, 3700, P(CX + 1.3, 283.0, 1.5), P(CX - 0.3, 285.2, 0.2), P(CX + 1.1, 283.4, 1.35), P(CX - 0.3, 285.2, 0.15), 30, 34, fstop=4.0, name="max dead")
# ---- 3700-3900: Leo + Mia flee south, then east along the bottom strip; the thing looks up at us
fl = path_walk(LEO, 3700, [root_at(LEO, 3700)[0], P(CX - 0.4, 274.4), P(-6.0, 274.0)], speed=3.6, run_=True)
fm = path_walk(MIA, 3706, [root_at(MIA, 3706)[0], P(CX + 0.4, 274.6), P(-6.8, 274.6)], speed=3.6, run_=True)
key_face(LEO, 3700, "scared"); key_face(MIA, 3700, "scared")
key_root(JAKE, 3700, P(CX + 0.1, 286.7), yaw_to(SOUTH), "BEZIER"); key_pose(JAKE, 3700, {"NECK": 35, "RSH": 20, "LSH": 20})
key_pose(JAKE, 3860, {"NECK": -5, "RSH": 20, "LSH": 20})
move(3700, 3800, P(CX, 280.0, 1.4), P(CX, 276.0, 1.2), P(CX, 278.2, 1.4), P(CX, 274.4, 1.1), 28, 28, fstop=4.0, name="flee", hand=0.03)
close(3800, 3900, JAKE, side=0.3, dist=3.2, up=0.2, lens=40, fstop=2.8, look=(0, 0, 0.45), name="mimic looks up", hand=0.003)
# ---- 3900-4100: run east down the long strip, the Mimic far behind
fl2 = path_walk(LEO, max(fl, 3900), [P(-6.0, 274.0), P(8.6, 274.2)], speed=4.0, run_=True)
fm2 = path_walk(MIA, max(fm, 3904), [P(-6.8, 274.6), P(8.0, 274.8)], speed=4.0, run_=True)
fj = path_walk(JAKE, 3900, [P(CX + 0.1, 286.7), P(CX + 0.2, 274.4), P(4.0, 274.3)], speed=3.3, run_=True)
key_rig(rig, 3900, P(-6, 274.3)); key_rig(rig, 4100, P(6, 274.3)); key_rig(rig2, 3900, P(CX, 276)); key_rig(rig2, 4200, P(2, 274.3))
move(3900, 4100, P(-2.4, 274.3, 1.4), P(-7.0, 274.3, 1.2), P(6.4, 274.3, 1.4), P(2.0, 274.3, 1.2), 26, 26, fstop=3.5, name="run east", hand=0.03)
# ---- 4100-4300: a cyan glowing doorway at the end — they dive through
exitd = portal_door("br_out", P(12.0, 274.35), -math.pi / 2, color=(0.55, 0.95, 1.0), strength=9, light=160)
door_open("br_out", F0, F0 + 1, 100)
for n, f, p0 in ((LEO, max(fl2, 4100), P(8.6, 274.2)), (MIA, max(fm2, 4110), P(8.0, 274.8))):
    f2 = path_walk(n, f, [p0, P(11.6, 274.35), P(12.4, 274.35)], speed=3.6, run_=True); hide(n, f2 + 1)
move(4100, 4300, P(10.6, 275.2, 1.5), P(4.0, 274.3, 1.2), P(10.9, 275.1, 1.5), P(8.0, 274.3, 1.2), 30, 30, fstop=3.5, name="cyan door", hand=0.015)
# ---- 4300-4560: the Mimic reaches the door — the light dies, the door slams. It turns its head to us.
f = path_walk(JAKE, max(fj, 4300), [P(4.0, 274.3), P(10.6, 274.35)], speed=2.0)
stand(JAKE, f, P(10.6, 274.35), P(12.0, 274.35)); idle(JAKE, f, 4560)
door_close("br_out", 4400, 4412, 100); portal_power(exitd, 4405, True); portal_power(exitd, 4412, False)
head_look(JAKE, 4460, 0); head_look(JAKE, 4500, 0, yaw=-70)
move(4300, 4560, P(5.5, 275.0, 1.6), P(10.6, 274.35, 1.7), P(6.3, 274.9, 1.6), P(10.6, 274.35, 1.8), 35, 45, fstop=3.0, name="slam", hand=0.006)
exposure_keys([(4520, 0.0), (4560, -9.0)])
# ---- owner: "kan çok olsun" — old dried blood all over Level 0 + the Mimic drips after the kill
_br = random.Random(21)
for k in range(14):                                   # west corridor wall (x = -12.0, faces +x) and the arrow wall
    y = 276.5 + k * 1.45 + _br.uniform(-0.3, 0.3); z = _br.uniform(0.5, 1.9)
    add_decal(f"oldwall{k}", P(-11.995, y, z), _br.choice(["blood_961", "blood_949", "blood_963"]), _br.uniform(0.35, 0.8), normal=(1, 0, 0))
for k in range(18):                                   # dried drops / smears on the carpet
    add_decal(f"oldfloor{k}", P(_br.uniform(-11.6, -8.8), _br.uniform(276, 296), 0.003), _br.choice(["blood_252", "blood_961"]), _br.uniform(0.12, 0.45))
for k in range(5):                                    # smeared hand prints down the bottom strip (where they run)
    add_decal(f"oldstrip{k}", P(-6 + k * 3.4, 273.13, 1.0 + 0.2 * (k % 2)), "blood_949", 0.5, normal=(0, 1, 0))
_arm = O[f"IK_{JAKE}"]
for side in ("R", "L"):
    sc.frame_set(3612); bpy.context.view_layer.update()
    hp = _arm.matrix_world @ _arm.pose.bones[f"Hand.{side}"].tail
    blood_drip(f"mim_{side}", _arm, f"Hand.{side}", hp, 3612, length=0.3, drops=6, seed=5 if side == "R" else 9)
add_blood_splash("max_last", P(CX - 0.2, 285.2, 0.3), 3618, count=70, power=1.2)
blood_pool_3d("max2", P(CX + 0.4, 285.9), 3630, grow=80, radius=1.3, blobs=26, seed=11)
for k in range(10):                                   # the floor around the kill is soaked
    add_decal(f"killfloor{k}", P(CX - 1.4 + _br.uniform(0, 2.6), 284.0 + _br.uniform(0, 2.8), 0.003), _br.choice(["blood_961", "blood_963"]), _br.uniform(0.5, 1.2), f0=3546 + 5 * k)
for k, f in enumerate((3530, 3556, 3582)):            # spray from the grab, high on the walls and the ceiling
    add_blood_splash(f"maxspray{k}", P(CX + 0.1, 285.7, 1.75), f, count=45, power=2.4)
    add_decal(f"ceil{k}", P(CX - 0.6 + 0.6 * k, 285.4 + 0.3 * k, 2.86), "blood_961", 0.9, normal=(0, 0, -1), f0=f + 3)
# a cold rim light so the black thing reads against the dark during the kill
_rl = bpy.data.lights.new("FILM_mimic_rim", "AREA"); _rl.size = 1.5; _rl.energy = 0; _rl.color = (0.75, 0.85, 1.0)
_ro = bpy.data.objects.new("FILM_mimic_rim", _rl); sc.collection.objects.link(_ro)
_ro.location = P(CX + 0.1, 289.4, 2.3); _ro.rotation_euler = (math.radians(-60), 0, 0)
kf(_rl, "energy", 3480); _rl.energy = 260; kf(_rl, "energy", 3492, "LINEAR"); kf(_rl, "energy", 3720); _rl.energy = 0; kf(_rl, "energy", 3735, "LINEAR")
finish("br")
