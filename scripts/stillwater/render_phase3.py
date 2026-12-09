"""Render only the generated evidence GLBs; assert world bounds and camera framing."""
import bpy, json, pathlib, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
evidence,out=map(pathlib.Path,sys.argv[sys.argv.index('--')+1:])
bpy.context.preferences.filepaths.save_version=0
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
all_bounds=[]; measurements={}
for name,x in [('intact',-1.85),('missing-drawer',0),('burnt',1.85)]:
    before=set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(evidence/(name+'.glb')))
    objects=[o for o in bpy.context.scene.objects if o not in before]
    # Move roots only: GLB may contain parents.
    for o in objects:
        if o.parent not in objects: o.location.x+=x
    bpy.context.view_layer.update()
    bounds=[o.matrix_world@Vector(c) for o in objects if o.type=='MESH' for c in o.bound_box]
    lo=[min(p[i] for p in bounds) for i in range(3)];hi=[max(p[i] for p in bounds) for i in range(3)]
    size=[hi[i]-lo[i] for i in range(3)]
    assert all(abs(a-b)<1e-5 for a,b in zip(size,[1.5,.5,.85])),(name,size)
    all_bounds+=bounds; measurements[name]=size
    bpy.ops.object.text_add(location=(x,-.8,.005),rotation=(0,0,0))
    text=bpy.context.object;text.data.body=name.replace('-',' ').upper();text.data.align_x='CENTER';text.data.size=.12
floor=bpy.data.materials.new('proof_floor');floor.diffuse_color=(.19,.20,.22,1)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.005));bpy.context.object.data.materials.append(floor)
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=48;scene.cycles.use_denoising=True;scene.world.color=(.22,.22,.22)
for name,location,power,size in [('key',(-3,-4,5),1100,5),('fill',(4,-3,3),750,4),('rim',(0,3,4),900,4)]:
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.size=size
    obj=bpy.data.objects.new(name,data);scene.collection.objects.link(obj);obj.location=location;obj.rotation_euler=(Vector((0,-.25,.45))-obj.location).to_track_quat('-Z','Y').to_euler()
data=bpy.data.cameras.new('eye_height_1_60m');camera=bpy.data.objects.new(data.name,data);scene.collection.objects.link(camera)
camera.location=(2.7,-7.8,1.6);camera.rotation_euler=(Vector((0,-.25,.43))-camera.location).to_track_quat('-Z','Y').to_euler();data.lens=47;scene.camera=camera
scene.render.resolution_x=1800;scene.render.resolution_y=800;scene.render.resolution_percentage=100;scene.view_settings.view_transform='AgX'
bpy.context.view_layer.update()
assert all(.025<p.x<.975 and .025<p.y<.975 and p.z>0 for p in [world_to_camera_view(scene,camera,p) for p in all_bounds]),'cropped piece'
scene.render.filepath=str(out/'CODEX_FORK_PHASE3_DRESSER.png')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'CODEX_FORK_PHASE3_DRESSER.blend'));bpy.ops.render.render(write_still=True)
(evidence/'render-receipt.json').write_text(json.dumps(dict(camera_height_m=1.6,whole_pieces_in_frame=True,measured_size_m=measurements,still=scene.render.filepath),indent=2)+'\n')
