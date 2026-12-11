"""Render the actual CityGen run at the existing photo-rule 1x/1.5x/2x distances."""
import bpy,json,pathlib,sys,array
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
out=pathlib.Path(sys.argv[sys.argv.index('--')+1]);receipt=json.loads((out/'pilot.receipt.json').read_text())
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(out/'pilot.glb'))
points=[o.matrix_world@v.co for o in bpy.context.scene.objects if o.type=='MESH' for v in o.data.vertices]
lo=Vector([min(p[i] for p in points) for i in range(3)]);hi=Vector([max(p[i] for p in points) for i in range(3)]);target=(lo+hi)/2
# Street parallel to world z / Blender y. East-side lots face west (-x).
# Street frontage locus follows this slightly diagonal run; use central lot front minus its setback and 6 m ROW.
mid=receipt['members'][len(receipt['members'])//2];p=mid['properties'];street_x=min(v[0] for v in mid['polygon'])-receipt['origin_world_xz_m'][0]-p['setback_front_m']-6
street_elev=p['pad_elev_m'];eye=street_elev+1.6
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=12;scene.cycles.use_denoising=True;scene.render.resolution_x=900;scene.render.resolution_y=600;scene.render.resolution_percentage=100;scene.world.color=(.35,.35,.35)
bpy.ops.mesh.primitive_plane_add(size=1800,location=(0,110,lo.z-.015));ground=bpy.context.object;ground.name='preview_ground_only'
mat=bpy.data.materials.new('preview_ground');mat.diffuse_color=(.16,.18,.14,1);ground.data.materials.append(mat)
sun=bpy.data.lights.new('sun','SUN');sun.energy=3;o=bpy.data.objects.new('sun',sun);scene.collection.objects.link(o);o.rotation_euler=(.4,-.6,-.5)
camdata=bpy.data.cameras.new('street_eye');camdata.lens=48;cam=bpy.data.objects.new('street_eye',camdata);scene.collection.objects.link(cam);scene.camera=cam

def frame(d):
 cam.location=(street_x-d,target.y,eye);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update();pr=[world_to_camera_view(scene,cam,v) for v in points]
 return dict(distance_from_street_m=d,camera_xyz_m=list(cam.location),street_elevation_m=street_elev,eye_above_street_m=cam.location.z-street_elev,min_projection=[min(v[i] for v in pr) for i in range(2)],max_projection=[max(v[i] for v in pr) for i in range(2)],whole_with_margin=all(.06<v.x<.94 and .06<v.y<.94 and v.z>0 for v in pr))
d=max(hi.y-lo.y,hi.x-lo.x)
while not frame(d)['whole_with_margin']:d*=1.05
rows=[];pixels=[]
for i,factor in enumerate([1,1.5,2]):
 r=frame(d*factor);assert r['whole_with_margin'] and abs(r['eye_above_street_m']-1.6)<.00002;r['file']=f'preview-{i+1}.png';rows.append(r);scene.render.filepath=str(out/r['file']);bpy.ops.render.render(write_still=True)
 im=bpy.data.images.load(scene.render.filepath,check_existing=False);a=array.array('f',[0])*(900*600*4);im.pixels.foreach_get(a);pixels.append(a)
merged=array.array('f',[0])*(2700*600*4)
for y in range(600):
 for i in range(3):merged[(y*2700+i*900)*4:(y*2700+(i+1)*900)*4]=pixels[i][y*900*4:(y+1)*900*4]
im=bpy.data.images.new('pilot_three_distances',width=2700,height=600);im.pixels.foreach_set(merged);im.file_format='PNG';im.filepath_raw=str(out/'preview-sheet.png');im.save()
(out/'preview.receipt.json').write_text(json.dumps(dict(frames=rows,street_x_m=street_x,street_datum='central member pad elevation; no detailed street terrain model',rule='same whole-object fit with 6% margin and 1x/1.5x/2x distance factors as scripts/stillwater/render_sheet.py',source='pilot.glb'),indent=2)+'\n')
