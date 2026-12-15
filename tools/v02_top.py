"""Blender: top-down debug render of an area at a frame, with camera position marker. Set TOP=(frame, cx, cy, size, zcut, name)."""
import bpy
from mathutils import Vector

sc = bpy.context.scene
f, cx, cy, size, zcut, name = TOP
sc.frame_set(f)
cam = bpy.data.objects.get("TopCam")
if not cam:
    cd = bpy.data.cameras.new("TopCam"); cam = bpy.data.objects.new("TopCam", cd); sc.collection.objects.link(cam)
cam.data.type = 'ORTHO'; cam.data.ortho_scale = size; cam.data.clip_start = 0.01; cam.data.clip_end = 200
cam.location = (cx, cy, zcut); cam.rotation_euler = (0, 0, 0)
main = sc.camera
mk = bpy.data.objects.get("CamMarker")
if not mk:
    bpy.ops.mesh.primitive_cone_add(radius1=0.25, depth=0.5); mk = bpy.context.active_object; mk.name = "CamMarker"
    m = bpy.data.materials.new("CamMarkerMat"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (1, 0, 1, 1); e.inputs[1].default_value = 5; nt.links.new(e.outputs[0], o.inputs[0]); mk.data.materials.append(m)
mk.hide_render = False
mk.location = main.matrix_world.translation.copy(); mk.location.z = min(mk.location.z, zcut - 0.6)
mk.rotation_mode = 'QUATERNION'; mk.rotation_quaternion = main.matrix_world.to_quaternion()
sc.camera = cam
old = (sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage)
sc.render.resolution_x = sc.render.resolution_y = 700; sc.render.resolution_percentage = 100
sc.render.filepath = rf"C:\RoboxKit\work\preview\top_{name}.png"
bpy.ops.render.render(write_still=True)
sc.camera = main; mk.hide_render = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = old
