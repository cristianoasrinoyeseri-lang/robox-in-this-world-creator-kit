"""CH3 'The Last Level' part 2 — the pastel suburb (liminal last level). Film frames 6001-7040 (+ black end card in post).
Leo wakes up on an empty curved street of identical pastel houses. Silence. Relief... then one front door opens:
the black thing is standing in the doorway."""
exec(open(r"C:\RoboxKit\work\video06\film\film_common.py", encoding="utf-8").read(), globals())
exec(open(K + r"\tools\suburb.py", encoding="utf-8").read(), globals())
backrooms_world(strength=0.0)
S = suburb((0, 700, 0)); suburb_world()
F0, F1 = seg_range("suburb")
park_all(F0, [LEO, JAKE])
for n in ALL:
    if n not in (LEO, JAKE): set_visible(n, F0, False)
purge_unused()          # before the heavy per-frame work (wade / hair): 5x faster scene evaluation
sc.frame_start, sc.frame_end = F0, F1
R = S["road"]
mimic_turn(JAKE, F0 - 20, F0 - 10, height=1.35, arm=1.6); hide(JAKE, F0)
S["grass_focus"].location = R(0.42)
exposure_keys([(F0, 4.5), (F0 + 30, 0.0, "LINEAR")])


def road_dir(t):
    return (R(min(1, t + 0.01)) - R(max(0, t - 0.01))).normalized()


p0 = R(0.30); d0 = road_dir(0.30); side = d0.cross(Vector((0, 0, 1)))
# ---- 6001-6160: Leo lies on the warm asphalt, gets up
key_root(LEO, F0, p0, yaw_to(d0), "CONSTANT", pitch=1.4)
key_pose(LEO, F0, {"RSH": 10, "LSH": 15, "RELB": 10, "LELB": 5}, "CONSTANT")
key_face(LEO, F0, "sleepy")
key_root(LEO, 6080, p0, yaw_to(d0), "BEZIER", pitch=1.4)
key_root(LEO, 6110, p0, yaw_to(d0), "BEZIER", pitch=0.5); crouch(LEO, 6110, 0.35)
key_root(LEO, 6140, p0, yaw_to(d0), "BEZIER", pitch=0.0); ik_reset(LEO, 6145)
key_face(LEO, 6100, "unsure")
move(F0, 6160, p0 + side * 5.0 + d0 * -2.0 + V(0, 0, 4.5), p0 + V(0, 0, 0.2), p0 + side * 4.2 + d0 * -1.6 + V(0, 0, 3.6), p0 + V(0, 0, 0.6), 26, 30, fstop=6.0, name="wakes up")
# ---- 6161-6400: he looks around at the identical houses
idle(LEO, 6145, 6400)
head_look(LEO, 6170, 0, yaw=-45); head_look(LEO, 6250, 0, yaw=45); head_look(LEO, 6330, 6, yaw=0)
key_face(LEO, 6170, "wonder")
close(6161, 6280, LEO, side=0.4, dist=1.8, lens=60, name="leo looks around")
pv = R(0.36) + V(0, 0, 1.55)
move(6280, 6400, pv, R(0.55) + V(0, 0, 1.6), pv + V(0, 0, 0.05), R(0.75) + V(0, 0, 1.6), 30, 30, fstop=8.0, name="houses pan")
# ---- 6401-6640: he walks along the street, slowly (side tracking)
t1 = 0.40
walk(LEO, 6401, 6640, p0, R(t1), amp=0.8)
for k in range(0, 240, 24):
    pass
sp, ep = p0, R(t1)
move(6401, 6640, sp + side * -3.0 + V(0, 0, 1.35), sp + V(0, 0, 1.25), ep + side * -3.0 + V(0, 0, 1.35), ep + V(0, 0, 1.25), 40, 40, fstop=4.0, name="walk street", hand=0.006)
# ---- 6641-6800: stops, looks back — nobody. A small, tired smile.
dp = road_dir(t1)
stand(LEO, 6640, R(t1), R(t1) + dp); idle(LEO, 6640, 6960)
key_root(LEO, 6680, R(t1), yaw_to(-dp), "BEZIER")
key_face(LEO, 6690, "worried"); key_face(LEO, 6760, "calm")
close(6641, 6800, LEO, side=0.3, dist=1.6, lens=70, name="nobody")
# ---- 6801-6960: a front door across the lawn opens — darkness inside — the thing is standing there
h = min(S["houses"], key=lambda hh: (hh["front"] - R(t1)).length)
root = h["root"]; dobj = h["door_obj"]
bpy.context.view_layer.update()
dark = mat_simple("SB_void", (0, 0, 0), 1.0)
lb = [Vector(c) for c in dobj.bound_box]
mn = Vector([min(p[i] for p in lb) for i in range(3)]); mx = Vector([max(p[i] for p in lb) for i in range(3)])
vm = bpy.data.meshes.new("SB_doorvoid")
vm.from_pydata([(x, y, z) for x in (mn.x, mx.x) for y in (mn.y, mx.y) for z in (mn.z, mx.z)], [],
               [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
v = bpy.data.objects.new("SB_doorvoid", vm); SCOL.objects.link(v); v.data.materials.append(dark)
v.parent = dobj.parent; v.matrix_parent_inverse = dobj.matrix_parent_inverse.copy()
v.location = dobj.location; v.rotation_euler = dobj.rotation_euler; v.scale = dobj.scale
v.hide_render = True; kf(v, "hide_render", F0); v.hide_render = False; kf(v, "hide_render", 6830)
dobj.hide_render = False; kf(dobj, "hide_render", F0); dobj.hide_render = True; kf(dobj, "hide_render", 6830)
wb = [dobj.matrix_world @ Vector(c) for c in dobj.bound_box]
dc = sum(wb, Vector()) / 8; floor_z = min(p.z for p in wb)
out_dir = (root.matrix_world.to_3x3() @ Vector((0, -1, 0))); out_dir.z = 0; out_dir.normalize()
door_pt = Vector((dc.x, dc.y, floor_z)) + out_dir * 0.45
print("SUBURB door", tuple(round(x, 2) for x in door_pt))
show(JAKE, 6830); key_root(JAKE, 6830, door_pt, yaw_to(out_dir), "CONSTANT")
key_pose(JAKE, 6830, {"RSH": 8, "LSH": 8, "NECK": 4}, "CONSTANT")
key_root(LEO, 6850, R(t1), yaw_to(door_pt - R(t1)), "BEZIER")
key_face(LEO, 6880, "panic")
_bk = Vector(((R(t1) - door_pt).x, (R(t1) - door_pt).y, 0)).normalized(); _sd = _bk.cross(Vector((0, 0, 1)))
shot(6801, R(t1) + _bk * 1.5 + _sd * 0.45 + V(0, 0, 1.62), door_pt + V(0, 0, 1.3), 30, 11.0, name="door opens")
close(6900, 6960, LEO, side=-0.3, dist=1.3, lens=85, fstop=1.8, name="leo panic")
# ---- 6961-7040: the head tilts. Cut to black (end card in post).
head_look(JAKE, 6965, 0); head_look(JAKE, 7010, 6, roll=30)
lp = R(t1) + V(0, 0, 1.6); c0 = door_pt + (lp - door_pt) * 0.55; c1 = door_pt + (lp - door_pt) * 0.42
c0.z = door_pt.z + 1.7; c1.z = door_pt.z + 1.75
move(6961, 7040, c0, door_pt + V(0, 0, 1.8), c1, door_pt + V(0, 0, 1.85), 50, 65, fstop=2.4, name="it smiles")
exposure_keys([(7030, 0.0), (7036, -12.0, "CONSTANT")])
finish("suburb")
