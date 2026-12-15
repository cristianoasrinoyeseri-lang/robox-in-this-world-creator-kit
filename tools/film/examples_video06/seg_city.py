"""CH1 city: four friends cross Potsdamer Platz, find a yellow door standing alone, open it, step into the light.
Film frames 1-1440. The owner's beat starts at f432 (mix)."""
exec(open(r"C:\RoboxKit\work\video06\film\film_common.py", encoding="utf-8").read(), globals())
exec(open(K + "/tools/maps.py", encoding="utf-8").read(), globals())
apply_map(K + r"\work\video06\map.json", wet=0.0)
for _o in bpy.data.objects:
    if _o.name.startswith(("V3_", "PIZZA", "TEDDY", "BUS")): _o.hide_render = True; _o.hide_viewport = True
key_look(1, "day"); lights_for(1, {})
unkey_view(0.0)
F0, F1 = seg_range("city")
park_all(1, CAST4)


def gp(x, y, z=0.0): return Vector((x, y, ground(x, y, 30.0) + z))


N = yaw_to(Vector((0, 1, 0)))
DOOR = gp(0, 6.0)
door = portal_door("city", DOOR, 0.0, color=(1.0, 0.78, 0.32), strength=5, light=220)
portal_power(door, 1, False)
exposure_keys([(1, 0.35, "CONSTANT")])

# ---- 1-300: walking across the plaza, joking (group of 4, 2x2, no overlaps)
lanes = {LEO: -0.65, MAX: 0.65, JAKE: -0.65, MIA: 0.65}
rowoff = {LEO: 0.0, MAX: 0.0, JAKE: 1.1, MIA: 1.1}          # Jake + Mia walk a step ahead
for n in CAST4:
    walk(n, 1, 300, gp(lanes[n], -18 + rowoff[n]), gp(lanes[n], -5 + rowoff[n]))
faces(LEO, 1, 300, "happy"); faces(MAX, 1, 120, "laugh"); faces(MAX, 120, 300, "smile2")
faces(JAKE, 1, 200, "smug"); faces(MIA, 1, 300, "smile2")
act(JAKE, "talk", 120, 200)
# the walk ends: everybody stops, Jake has seen it
for n in CAST4:
    stand(n, 300, gp(lanes[n], -5 + rowoff[n]), DOOR); idle(n, 300, 560)
key_face(JAKE, 268, "surprised"); key_face(MIA, 300, "unsure"); key_face(MAX, 300, "surprised"); key_face(LEO, 300, "wonder")

move(1, 130, gp(7.5, -21, 1.3), gp(0, -14, 1.2), gp(6.5, -15, 1.4), gp(0, -10, 1.25), 26, 28, fstop=5.6, name="plaza wide")
c0 = group_center(CAST4, 130); c1 = group_center(CAST4, 216)
move(130, 216, c0 + V(0.5, 3.4, 1.45), c0 + V(0, 0, 1.25), c1 + V(0.5, 3.4, 1.45), c1 + V(0, 0, 1.25), 40, 40, fstop=2.8, name="front dolly")
close(216, 300, JAKE, side=-0.55, dist=1.7, lens=70, name="jake close")
# ---- 300-420: reveal of the door over their shoulders
move(300, 420, gp(0.2, -8.2, 1.55), DOOR + V(0, 0, 1.1), gp(0.2, -7.4, 1.5), DOOR + V(0, 0, 1.15), 45, 55, fstop=4.0, name="door reveal")
# ---- 420-560: reactions (close-ups)
close(420, 466, MIA, side=0.5, dist=1.6, lens=70, name="mia close")
close(466, 512, MAX, side=0.5, dist=1.6, lens=70, name="max close")
close(512, 560, LEO, side=0.55, dist=1.6, lens=70, name="leo close")
key_face(MIA, 430, "worried"); key_face(MAX, 470, "nervous"); key_face(LEO, 515, "unsure")
act(MIA, "shake", 440, 470)
# ---- 560-760: they walk up to the door (Jake first)
end = {}
for n, d in ((JAKE, 0), (MIA, 20), (LEO, 34), (MAX, 46)):
    a = gp(lanes[n], -5 + rowoff[n]); b = gp(lanes[n] * 0.9, 3.4 - (0.0 if n == JAKE else 1.2 + 0.6 * (n == MAX)))
    walk(n, 560 + d, 740 + d // 2, a, b)
    stand(n, 740 + d // 2, b, DOOR); idle(n, 740 + d // 2, 880)
key_face(JAKE, 560, "smug")
move(560, 760, gp(3.3, 7.6, 0.45), gp(0, 1.0, 1.3), gp(2.9, 7.3, 0.5), gp(0, 2.5, 1.2), 22, 22, fstop=6.0, name="low wide door")
# ---- 760-880: Jake opens the door — light pours out
stand(JAKE, 760, gp(-0.15, 4.95), DOOR + V(0.3, 0, 0))
ik_hand(JAKE, "R", 770, (0.28, 0.55, 1.0)); ik_hand(JAKE, "R", 800, (0.55, 0.45, 1.0)); fk_limb(JAKE, "R", "arm", 820)
door_open("city", 776, 830, 100)
portal_power(door, 778, False); portal_power(door, 800, True, "LINEAR")
move(760, 880, gp(-1.4, 2.3, 1.62), DOOR + V(0.2, 0, 1.2), gp(-1.1, 2.8, 1.6), DOOR + V(0.1, 0, 1.15), 32, 34, fstop=3.2, name="over jake")
# ---- 880-1040: their faces in the warm light
close(880, 960, LEO, side=0.35, dist=1.8, lens=60, name="leo lit")
close(960, 1040, MIA, side=-0.4, dist=1.6, lens=70, name="mia lit")
key_face(LEO, 885, "wonder"); key_face(MIA, 960, "scared"); key_face(MAX, 900, "gasp"); key_face(JAKE, 880, "smile2")
act(MIA, "shake", 965, 1000)
# ---- 1040-1300: one by one they step through (each vanishes in the light)
order = [(JAKE, 1050), (MAX, 1110), (MIA, 1170), (LEO, 1240)]
for n, f in order:
    p = Vector(O[f"{n}_ROOT"].location)
    walk(n, f, f + 30, gp(p.x, p.y), gp(0.0, 5.9))
    walk(n, f + 30, f + 44, gp(0.0, 5.9), gp(0.0, 6.6))
    hide(n, f + 44)
key_face(LEO, 1180, "nervous"); head_look(LEO, 1190, 0, yaw=-25); head_look(LEO, 1225, 0)
move(1040, 1300, gp(-3.2, -1.5, 1.7), DOOR + V(0, 0, 1.0), gp(-2.6, -0.4, 1.65), DOOR + V(0, 0, 1.05), 28, 30, fstop=4.5, name="step through")
# ---- 1300-1440: we follow Leo into the light (dolly into the doorway -> white)
move(1300, 1440, gp(0.0, 2.2, 1.45), DOOR + V(0, 1.0, 1.2), gp(0.0, 5.95, 1.2), DOOR + V(0, 2.0, 1.15), 30, 22, fstop=3.0, name="into light")
exposure_keys([(1300, 0.35), (1400, 0.35), (1440, 4.5)])
finish("city")
