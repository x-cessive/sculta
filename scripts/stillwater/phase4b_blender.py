"""Blender adapter to sourced read-only Stillwater parts; never imports house side effects."""
import bpy, pathlib, json, sys, math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
REF=pathlib.Path('J:/StillwaterRealism')
# exec avoids writing __pycache__ into the reference tree.
lib={};exec(compile((REF/'parts_library.py').read_text(),str(REF/'parts_library.py'),'exec'),lib)
def export(path):
 bpy.context.view_layer.update()
 locks={}
 for o in bpy.context.scene.objects:
  if o.type=='MESH':
   vertices=[o.matrix_world@v.co for v in o.data.vertices]
   locks[o.name]=[[fn(v[i] for v in vertices) for i in range(3)] for fn in (min,max)]
 path.with_suffix('.members.json').write_text(json.dumps(locks,indent=2))
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
 bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_apply=True)
def render(path):
 objects=[o for o in bpy.context.scene.objects if o.type=='MESH'];pts=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box]
 lo=Vector([min(v[i] for v in pts) for i in range(3)]);hi=Vector([max(v[i] for v in pts) for i in range(3)]);target=(lo+hi)/2
 scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=24
 scene.render.resolution_x=1200;scene.render.resolution_y=700;scene.render.resolution_percentage=100
 bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.lens=42
 distance=max(hi.x-lo.x,hi.y-lo.y,hi.z-lo.z)
 for _ in range(100):
  cam.location=(target.x+distance*.18,lo.y-distance,1.6);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update()
  projected=[world_to_camera_view(scene,cam,v) for v in pts]
  if all(.06<p.x<.94 and .06<p.y<.94 and p.z>0 for p in projected):break
  distance*=1.06
 else:raise ValueError('cannot frame asset')
 bpy.ops.object.light_add(type='SUN',location=(0,-4,8));bpy.context.object.rotation_euler=(.5,-.4,-.3);bpy.context.object.data.energy=2
 scene.world.color=(.3,.3,.3);scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
 path.with_suffix('.camera.json').write_text(json.dumps(dict(eye_height_m=cam.location.z,projected_min=[min(p.x for p in projected),min(p.y for p in projected)],projected_max=[max(p.x for p in projected),max(p.y for p in projected)],whole_in_frame=True),indent=2))
a=sys.argv[sys.argv.index('--')+1:];mode=a[0];out=pathlib.Path(a[1]);lib['clean_scene']()
if mode=='unit':
 row=json.loads(pathlib.Path(a[2]).read_text());k=row['kind'];w=row['width_m'];h=row['height_m'];name=row['name']
 if k=='door':lib['door_unit'](name,0,0,0,w,h,0,1)
 else:lib['window_unit' if k=='window' else 'slider_unit'](name,0,0,0,h,w,0,1)
 export(out)
elif mode=='porch':
 # Exact front assembly from build_house_02_queenanne.py wraparound porch section.
 box=lib['box'];box('PorchDeck',-1.1,.82,2,8.8,.16,2.1,'PorchWood');box('PorchSkirt',-1.1,.41,3.02,8.8,.82,.10,'Brick')
 for i in range(4):box('PorchStep',-3.3,.63-i*.18,3.18+i*.26,1.3,.18,.26,'Concrete')
 for x in [-5.35,-3.9,-1.9,.1,1.6,3.15]:box('PorchPost',x,2.16,2.92,.14,2.52,.14,'TrimWhite')
 for x0,x1 in [(-5.42,-3.98),(-2.62,3.22)]:
  box('RailTop',(x0+x1)/2,1.61,2.92,x1-x0,.07,.10,'TrimWhite')
  for i in range(int((x1-x0)/.16)+1):box('Baluster',x0+i*.16,1.24,2.92,.035,.68,.035,'TrimWhite')
 lib['prism_x']('PorchRoofF',[(.80,3.86),(3.20,3.44),(3.20,3.34),(.80,3.76)],-5.6,3.4,'Shingles')
 export(out);render(pathlib.Path(a[2]))
