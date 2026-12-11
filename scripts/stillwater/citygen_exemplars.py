"""Measure saved built exemplar meshes without modifying the realism project."""
import bpy,json,pathlib,sys,hashlib
ref=pathlib.Path('J:/StillwaterRealism');result={}
for code,file,ridge,eave in [('H1','house_blender_build_v3.blend','Ridge','HouseBody'),('H2','house_02_queenanne.blend','RidgeCap','RoofMain')]:
 path=ref/file;bpy.ops.wm.open_mainfile(filepath=str(path))
 def limits(name):
  o=bpy.data.objects[name];v=[o.matrix_world@p.co for p in o.data.vertices]
  return [[fn(p[i] for p in v) for i in range(3)] for fn in (min,max)]
 base=limits('Foundation')[0][2];r=limits(ridge);e=limits(eave)
 result[code]=dict(file=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),pad_datum_object='Foundation',pad_datum_z_m=base,ridge_object=ridge,ridge_bounds_m=r,ridge_above_pad_m=r[1][2]-base,eave_object=eave,eave_bounds_m=e,eave_above_pad_m=e[1][2]-base if code=='H1' else e[0][2]-base,measurement='world transformed mesh vertex extrema; ridge cap top, excluding chimney/turret finial; pad = foundation bottom')
pathlib.Path(sys.argv[sys.argv.index('--')+1]).write_text(json.dumps(result,indent=2)+'\n')
