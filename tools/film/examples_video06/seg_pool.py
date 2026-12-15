"""CH3 'The Last Level' part 1 — the Poolrooms. Film frames 4561-6000.
Leo + Mia wade down a tiled tube, then into the endless flooded gothic vault hall. The Mimic rises out of the water;
they run for the EXIT door; it only lets one through — Mia pushes Leo out and stays behind."""
exec(open(r"C:\RoboxKit\work\video06\film\film_common.py", encoding="utf-8").read(), globals())
exec(open(K + r"\tools\poolrooms.py", encoding="utf-8").read(), globals())
exec(open(K + r"\work\video06\film\wade_fast.py", encoding="utf-8").read(), globals())
backrooms_world(strength=0.3, color=(0.35, 0.6, 0.65))
F0, F1 = seg_range("pool")
A = vault_hall(); C = tile_corridor()
park_all(F0, [LEO, MIA, JAKE])
for n in ALL:
    if n not in (LEO, MIA, JAKE): set_visible(n, F0, False)
purge_unused()          # before the heavy per-frame work (wade / hair): 5x faster scene evaluation
sc.frame_start, sc.frame_end = F0, F1
NX = 27.5                                    # nave line (bay centres) of the vault hall
def PA(y, x=NX, z=0.0): return Vector((x, y, z))
NORTH, SOUTH = Vector((0, 1, 0)), Vector((0, -1, 0))
mimic_turn(JAKE, F0 - 20, F0 - 10, height=1.35, arm=1.6)     # it is already the black thing here
hide(JAKE, F0)
exposure_keys([(F0, 4.0), (F0 + 16, 0.0, "LINEAR")])         # cyan flash in

# ---- 4561-4800: the tiled tube, wading (water VFX + splash sounds)
cs = C["start"]
walk(MIA, F0, 4800, cs + V(0, 1.6), cs + V(0, 10.6), amp=0.8)
walk(LEO, F0, 4800, cs + V(0, 0.2), cs + V(0, 9.0), amp=0.8)
flashlight(LEO, F0)
faces(LEO, F0, 4800, "scared"); faces(MIA, F0, 4800, "cry")
move(F0, 4690, cs + V(0.15, 4.2, 1.45), cs + V(0, 0.8, 1.25), cs + V(0.15, 10.4, 1.45), cs + V(0, 7.6, 1.25), 26, 26, fstop=3.5, name="tube dolly", hand=0.015)
move(4690, 4800, cs + V(0.45, 10.6, 0.55), cs + V(-0.1, 7.6, 0.45), cs + V(0.45, 11.2, 0.55), cs + V(-0.1, 8.6, 0.45), 30, 30, fstop=2.8, name="legs in water")
n_c = wade_fast(LEO, F0, 4800, C["water_z"]) + wade_fast(MIA, F0, 4800, C["water_z"])
# ---- 4801-5040: the vault hall reveal (tiny figures under the gothic arches)
walk(MIA, 4801, 5040, PA(422.8, NX + 0.55), PA(431.0, NX + 0.55), amp=0.75)
walk(LEO, 4801, 5040, PA(421.8, NX - 0.55), PA(430.0, NX - 0.55), amp=0.75)
key_face(LEO, 4820, "wonder"); key_face(MIA, 4830, "wonder")
move(4801, 5040, PA(437.5, NX + 2.0, 0.9), PA(424.0, NX, 4.0), PA(436.5, NX + 1.6, 1.0), PA(426.0, NX, 3.2), 20, 22, fstop=6.0, name="vault reveal")
# ---- 5041-5280: awe — then Mia sees a red EXIT sign far away
for n, x, y in ((LEO, NX - 0.55, 430.0), (MIA, NX + 0.55, 431.0)):
    stand(n, 5040, PA(y, x), PA(470)); idle(n, 5040, 5300)
close(5041, 5120, LEO, side=0.45, dist=1.9, up=-0.2, lens=50, look=(0, 0, 0.2), name="leo looks up")
head_look(LEO, 5045, 22); head_look(LEO, 5115, 0)
exd = exit_door("pool_exit", PA(469.82), 0.0)
exl = portal_door("pool_exitglow", PA(469.9), 0.0, color=(1.0, 0.95, 0.85), strength=16, light=300)
O["BRD_pool_exitglow_slab"].hide_render = True; O["BRD_pool_exitglow_handle"].hide_render = True
for k in range(3): O[f"BRD_pool_exitglow_frame{k}"].hide_render = True
portal_power(exl, F0, False)
key_face(MIA, 5130, "gasp"); act(MIA, "point", 5140, 5200)
close(5120, 5200, MIA, side=0.55, dist=1.6, lens=70, name="mia sees exit")
shot(5200, PA(432.2, NX + 0.3, 1.5), PA(469.8, NX, 1.6), 85, 5.6, name="exit far")
# ---- 5281-5500: walking to it... the water behind them bulges: the Mimic rises
for n, x, y0 in ((LEO, NX - 0.55, 430.0), (MIA, NX + 0.55, 431.0)):
    walk(n, 5281, 5420, PA(y0, x), PA(y0 + 5.8, x), amp=0.9)
    stand(n, 5420, PA(y0 + 5.8, x), PA(425)); idle(n, 5420, 5450, scared=True)
show(JAKE, 5300)
key_root(JAKE, 5300, PA(424.0, NX, -2.6), yaw_to(NORTH), "CONSTANT")
key_root(JAKE, 5400, PA(424.0, NX, 0.0), yaw_to(NORTH), "BEZIER")
key_pose(JAKE, 5300, {"RSH": 30, "LSH": 30, "NECK": 25}, "BEZIER"); key_pose(JAKE, 5400, {"RSH": 15, "LSH": 15, "NECK": -5})
for k, f in enumerate(range(5300, 5400, 14)):
    ripple(f"PRW_rise{k}", PA(424.0, NX, A["water_z"] + 0.005), f, dur=40, size=1.4 + 0.3 * k)
water_splash("PRS_rise", PA(424.0, NX, A["water_z"] + 0.6), 5392, count=24, power=0.7, water_z=A["water_z"])
move(5281, 5420, PA(440.5, NX + 0.6, 1.5), PA(431.0, NX, 1.3), PA(439.0, NX + 0.6, 1.5), PA(430.0, NX, 1.2), 32, 34, fstop=2.2,
     focus0=PA(433.0, NX, 1.3), name="mimic rises behind")
key_face(LEO, 5430, "panic"); key_face(MIA, 5432, "scared")
close(5420, 5470, LEO, side=0.4, dist=1.5, lens=70, name="leo turns")
shot(5470, PA(433.5, NX + 0.4, 1.3), PA(424.0, NX, 2.0), 50, 3.0, name="mimic in the arches")
# ---- 5500-5760: RUN for the door
fl = path_walk(LEO, 5500, [PA(435.8, NX - 0.55), PA(468.6, NX - 0.3)], speed=3.4, run_=True)
fm = path_walk(MIA, 5498, [PA(436.8, NX + 0.55), PA(468.3, NX + 0.5)], speed=3.5, run_=True)
fj = path_walk(JAKE, 5500, [PA(424.0), PA(465.4)], speed=3.0, run_=True)
move(5500, 5600, PA(447.0, NX + 0.4, 1.35), PA(437.0, NX, 1.2), PA(458.0, NX + 0.4, 1.35), PA(448.0, NX, 1.2), 24, 24, fstop=3.5, name="run vault", hand=0.03)
shot(5600, PA(459.0, NX + 2.2, 0.5), PA(448.0, NX, 1.3), 22, 6.0, name="run low wide")
# at the door: it opens only a crack of light for one — Mia pushes Leo through and stays
fdoor = max(fl, fm)
door_open("pool_exit", fdoor + 2, fdoor + 14, 95); portal_power(exl, fdoor + 2, False); portal_power(exl, fdoor + 10, True, "LINEAR")
stand(MIA, fm, PA(468.3, NX + 0.5), PA(469.8, NX - 0.2)); stand(LEO, fl, PA(468.6, NX - 0.3), PA(469.8))
ik_hand(MIA, "R", fdoor + 16, (-0.15, 0.55, 1.15)); ik_hand(MIA, "L", fdoor + 16, (-0.35, 0.55, 1.1))
ik_hand(MIA, "R", fdoor + 22, (-0.15, 0.85, 1.15)); ik_hand(MIA, "L", fdoor + 22, (-0.35, 0.85, 1.1))
walk(LEO, fdoor + 18, fdoor + 32, PA(468.6, NX - 0.3), PA(470.4, NX - 0.1), amp=1.6)
hide(LEO, fdoor + 33)
key_face(LEO, fdoor + 10, "cry"); key_face(MIA, fdoor + 12, "cry"); key_face(MIA, fdoor + 40, "smile2")
fk_limb(MIA, "R", "arm", fdoor + 40); fk_limb(MIA, "L", "arm", fdoor + 40)
door_close("pool_exit", fdoor + 42, fdoor + 52, 95); portal_power(exl, fdoor + 44, True); portal_power(exl, fdoor + 52, False)
stand(MIA, fdoor + 56, PA(468.3, NX + 0.5), PA(440), "BEZIER")
shot(fdoor - 6, PA(467.0, NX + 1.6, 1.45), PA(469.4, NX, 1.3), 30, 3.0, name="the push")
close(fdoor + 44, fdoor + 110, MIA, side=1.0, dist=1.1, lens=60, name="mia stays")
key_face(MIA, fdoor + 80, "scared")
stand(JAKE, fj, PA(465.4), PA(468.3, NX + 0.5)); ik_hand(JAKE, "R", fj + 10, (0.1, 0.7, 1.4))
# ---- to 6000: darkness (music only) then white into the last level
fb = fdoor + 112
exposure_keys([(fb - 2, 0.0, "CONSTANT"), (fb, -9.0, "CONSTANT"), (5955, -9.0), (6000, 4.5)])
shot(fb, PA(468.0, NX - 0.4, 1.5), PA(469.8, NX, 1.5), 40, 2.8, name="black")
n_a = wade_fast(LEO, 4801, fl, A["water_z"]) + wade_fast(MIA, 4801, fb, A["water_z"]) + wade_fast(JAKE, 5400, fj + 20, A["water_z"])
# ---- blood: a red cloud blooms in the water where the black thing rose, and Mia's last moment
add_decal("riseblood", PA(424.0, NX, A["water_z"] + 0.004), "blood_961", 3.2, f0=5395, grow=70)
add_decal("riseblood2", PA(425.2, NX + 0.8, A["water_z"] + 0.004), "blood_963", 2.0, f0=5410, grow=80)
add_blood_splash("mia_end", PA(468.3, NX + 0.5, 1.4), fb - 14, count=45, power=1.3, ground_z=A["water_z"])
add_decal("door_blood", PA(469.78, NX + 0.1, 1.3), "blood_961", 1.2, normal=(0, -1, 0), f0=fb - 12)
json.dump([(f, w) for f, w in WADE_SFX], open(FILM + r"\wade_sfx.json", "w"))
print("WADE", n_c, n_a, len(WADE_SFX), "door at", fdoor)
finish("pool")
