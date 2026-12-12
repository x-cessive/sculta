"""Blender geometry-only conditioning and independent import gate. No scene code executed."""
import bpy, bmesh, json, sys, pathlib, hashlib, math, struct
args=sys.argv[sys.argv.index('--')+1:]; mode,source,target=args[:3]
root=pathlib.Path(__file__).resolve().parents[2]
entry=next(x for x in json.loads((root/'library/stillwater/catalogue.json').read_text()) if x['name']==target)
locked=entry['size_m']; budget=2000
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=source)
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert objects, 'empty draft'
def stats():
 points=[o.matrix_world@v.co for o in objects for v in o.data.vertices]
 lo=[min(p[i] for p in points) for i in range(3)]; hi=[max(p[i] for p in points) for i in range(3)]
 for o in objects: o.data.calc_loop_triangles()
 return dict(min=lo,max=hi,size=[hi[i]-lo[i] for i in range(3)],triangles=sum(len(o.data.loop_triangles) for o in objects))
assert all(math.isfinite(c) for o in objects for v in o.data.vertices for c in v.co), 'nonfinite vertices'
raw=stats()
assert all(math.isfinite(x) for x in raw['min']+raw['max']), 'nonfinite draft'
if mode=='orient':
 # Calibrated TripoSR GLB basis: old +X faces the viewer, old +Y is height.
 # Proper rotation (determinant +1): new XYZ = (-old Z, -old X, old Y).
 for o in objects:
  o.data=o.data.copy()
  inverse=o.matrix_world.inverted()
  for v in o.data.vertices:
   world=o.matrix_world@v.co
   v.co=inverse@type(world)((-world.z,-world.x,world.y))
 bpy.ops.export_scene.gltf(filepath=args[3],export_format='GLB')
elif mode=='condition':
 output=pathlib.Path(args[3])
 bpy.ops.object.select_all(action='DESELECT')
 for o in objects:
  o.data=o.data.copy(); o.select_set(True)
 bpy.context.view_layer.objects.active=objects[0]
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 needs_repair=False
 for o in objects:
  o.data.materials.clear()
  for uv in list(o.data.uv_layers): o.data.uv_layers.remove(uv)
  for a in list(o.data.color_attributes): o.data.color_attributes.remove(a)
  bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7); bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
  assert len(bm.faces)>=4 and abs(bm.calc_volume(signed=False))>1e-12, 'input not watertight: insufficient enclosed geometry'
  closed=all(e.is_manifold for e in bm.edges) and all(v.is_manifold for v in bm.verts)
  if not closed:
   needs_repair=True
   boundary=[e for e in bm.edges if e.is_boundary]
   if boundary: bmesh.ops.holes_fill(bm,edges=boundary,sides=0)
   bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
  bm.to_mesh(o.data); bm.free()
 def normalize():
  current=stats(); assert all(x>1e-9 for x in current['size']), 'degenerate bounds'
  for o in objects:
   for v in o.data.vertices:
    world=o.matrix_world@v.co
    world.x=(world.x-current['min'][0])*locked[0]/current['size'][0]-locked[0]/2
    world.y=(world.y-current['min'][1])*locked[1]/current['size'][1]-locked[1]
    world.z=(world.z-current['min'][2])*locked[2]/current['size'][2]
    v.co=o.matrix_world.inverted()@world
 normalize()
 multiple=len(objects)>1
 if len(objects)>1: bpy.ops.object.join()
 objects=[bpy.context.object]; o=objects[0]
 voxel=min(locked)/96
 if multiple or needs_repair:
  m=o.modifiers.new('union touching solids','REMESH'); m.mode='VOXEL'; m.voxel_size=voxel; m.use_smooth_shade=False
  bpy.ops.object.modifier_apply(modifier=m.name)
 before=stats()['triangles']
 if before>budget:
  m=o.modifiers.new('budget','DECIMATE'); m.ratio=(budget-10)/before
  bpy.ops.object.modifier_apply(modifier=m.name)
 normalize()
 bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 assert bm.faces and all(e.is_manifold for e in bm.edges), 'output not watertight: boundary/nonmanifold edges'
 assert all(v.is_manifold for v in bm.verts), 'nonmanifold vertices'
 bm.to_mesh(o.data); bm.free()
 final=stats(); assert final['triangles']<=budget, 'triangle budget exceeded'
 bpy.ops.export_scene.gltf(filepath=str(output),export_format='GLB',use_selection=True,export_materials='NONE',export_texcoords=False,export_normals=True)
 output.with_suffix('.conditioning.json').write_text(json.dumps(dict(raw=raw,conditioned=final,budget=budget,budget_source='docs/phase5.md: Phase 5 engineering cap',watertight=True,textures_dropped=True,input_repaired=needs_repair,voxel_union=multiple or needs_repair,voxel_size_m=voxel if multiple or needs_repair else None,pre_decimation_triangles=before),indent=2))
elif mode=='gate':
 receipt=json.loads(pathlib.Path(args[3]).read_text()); blob=pathlib.Path(source).read_bytes()
 assert bpy.app.version[:3]==(4,2,14)
 for o in objects:
  bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
  assert bm.faces and all(e.is_manifold for e in bm.edges) and all(v.is_manifold for v in bm.verts), 'readback not watertight'
  bm.free()
 doc=json.loads(blob[20:20+struct.unpack_from('<I',blob,12)[0]])
 assert not doc.get('textures') and not doc.get('images') and not doc.get('materials'), 'geometry-only violation'
 assert raw['triangles']<=budget
 assert hashlib.sha256(blob).hexdigest()==receipt['sha256'] and len(blob)==receipt['byte_size']
 assert raw['triangles']==receipt['triangle_count']
 assert all(abs(a-b)<1e-5 for a,b in zip(raw['size'],receipt['bounding_box_m']['size']))
 assert all(abs(a-b)<1e-5 for a,b in zip(raw['size'],locked))
 pathlib.Path(args[4]).write_text(json.dumps(dict(passed=True,blender=bpy.app.version_string,measured=raw,receipt_matches=True),indent=2))
else: raise ValueError(mode)
