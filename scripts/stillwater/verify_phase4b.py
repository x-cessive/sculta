"""Read back Phase 4B GLBs; compare bounds and individual source-built members."""
import pathlib,json,sys,hashlib,subprocess
from phase4 import receipt,save,source_catalogue,build_unit,build_stair,measure_stair,BLENDER,ROOT
from verify_phase3 import geometry,bounds
OUT=pathlib.Path('J:/ScultaFork/phase4b-evidence')
def member_check(path):
 _,parts=geometry(path);locks=json.loads(path.with_suffix('.members.json').read_text())
 assert set(parts)==set(locks),(set(parts)^set(locks))
 errors=[abs(x-y) for name,v in parts.items() for a,b in zip(bounds({name:v}),locks[name]) for x,y in zip(a,b)]
 assert max(errors)<1e-5,max(errors)
 return dict(member_count=len(parts),maximum_member_bound_error_m=max(errors),verdict='PASS')
def main():
 units=[]
 for row in source_catalogue()['units']:
  path=OUT/(row['name']+'.glb');r=build_unit(row,path)
  if r['verdict']=='PASS':
   r['member_lock']=member_check(path);save(path.with_suffix('.receipt.json'),r)
  units.append(dict(name=row['name'],**r));print(row['name'],r['verdict'],flush=True)
 save(OUT/'units.json',units)
 for shape in ['straight','L']:
  path=OUT/('stairs-'+shape+'.glb')
  r=build_stair(dict(floor_height_m=3.4,risers=18,tread_m=.254,width_m=1.,shape=shape),path)
  assert r['stair_check']['verdict']=='PASS';print(shape,'FULL CHECK PASS',flush=True)
  # Negative control exports the exact same treads without rails, so presence cannot be a receipt flag.
  from phase4 import run
  code='\n'.join(line for line in path.with_suffix('.sculta').read_text().splitlines() if not line.startswith('rail'))
  stripped=OUT/('stairs-'+shape+'-no-rail.glb');run('eval','--strict','--scene','--out',stripped,input=code)
  bad=measure_stair(stripped);assert bad['verdict']=='FAIL' and not bad['rail_geometry_present'];save(stripped.with_suffix('.check.json'),bad)
 p=subprocess.run([str(BLENDER),'--background','--python',str(ROOT/'scripts/stillwater/phase4b_blender.py'),'--','porch',str(OUT/'porch-front.glb'),'J:/ScultaFork/CODEX_FORK_PHASE4B_PORCH.png'],capture_output=True,text=True)
 (OUT/'porch-blender.log').write_text(p.stdout+p.stderr);assert p.returncode==0
 path=OUT/'porch-front.glb';r=receipt(path,dict(source='build_house_02_queenanne.py wraparound porch, FRONT ONLY',skipped=source_catalogue()['porch_skipped']),[9,3.29,3.86]);r['member_lock']=member_check(path);save(path.with_suffix('.receipt.json'),r)
 print('PORCH LOCK PASS',flush=True)
if __name__=='__main__':main()
