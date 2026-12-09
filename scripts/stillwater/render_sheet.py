"""Blender photo-rule proof: whole piece, three distances, 1.6 m camera height."""
import array
import bpy
import json
import pathlib
import sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

glb, out = map(pathlib.Path, sys.argv[sys.argv.index('--')+1:])
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(glb))
points = [o.matrix_world@Vector(c) for o in bpy.context.scene.objects if o.type=='MESH' for c in o.bound_box]
lo = Vector([min(p[i] for p in points) for i in range(3)])
hi = Vector([max(p[i] for p in points) for i in range(3)])
target = (lo+hi)/2
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.render.resolution_x = scene.render.resolution_y = 600
scene.render.resolution_percentage = 100
scene.world.color = (.25,.25,.25)
scene.view_settings.view_transform = 'AgX'
bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,lo.z-.005))
for name, location, power in [('key',(-3,-4,5),900),('fill',(4,-2,4),600)]:
    light = bpy.data.lights.new(name, 'AREA'); light.energy=power; light.size=4
    obj=bpy.data.objects.new(name,light); scene.collection.objects.link(obj); obj.location=location
    obj.rotation_euler=(target-obj.location).to_track_quat('-Z','Y').to_euler()
data=bpy.data.cameras.new('standing_eye_1_6m'); data.lens=48
camera=bpy.data.objects.new(data.name,data); scene.collection.objects.link(camera); scene.camera=camera


def frame(distance):
    camera.location=(target.x+distance*.22,target.y-distance,1.6)
    camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
    projection=[world_to_camera_view(scene,camera,p) for p in points]
    return dict(distance_horizontal_m=distance*(1+.22**2)**.5,camera_height_m=camera.location.z,
                camera_xyz_m=list(camera.location),
                min_projection=[min(p[i] for p in projection) for i in range(2)],
                max_projection=[max(p[i] for p in projection) for i in range(2)],
                whole_with_margin=all(.06<p.x<.94 and .06<p.y<.94 and p.z>0 for p in projection))


distance=max(hi.x-lo.x, hi.y-lo.y, hi.z-lo.z)
while not frame(distance)['whole_with_margin']:
    distance*=1.05
records=[]; pixels=[]
for i, factor in enumerate([1,1.5,2]):
    result=frame(distance*factor); assert result['whole_with_margin']
    result['file']=f'preview-{i+1}.png'; records.append(result)
    scene.render.filepath=str(out/result['file']); bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(scene.render.filepath,check_existing=False)
    values=array.array('f',[0])*(600*600*4); im.pixels.foreach_get(values); pixels.append(values)
sheet=bpy.data.images.new('three_distances',width=1800,height=600)
merged=array.array('f',[0])*(1800*600*4)
for y in range(600):
    for i in range(3):
        merged[(y*1800+i*600)*4:(y*1800+(i+1)*600)*4]=pixels[i][y*600*4:(y+1)*600*4]
sheet.pixels.foreach_set(merged); sheet.file_format='PNG'; sheet.filepath_raw=str(out/'preview-sheet.png'); sheet.save()
(out/'preview.receipt.json').write_text(json.dumps(dict(source_glb=str(glb),camera_height_m=1.6,
    measured_size_m=list(hi-lo),margin_fraction=.06,frames=records,sheet='preview-sheet.png'),indent=2)+'\n')
