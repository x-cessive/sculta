"""Ruled Phase 4C-2 CityGen pilot. Local sources only; reference tree read-only."""
import hashlib,json,pathlib,subprocess,sys
from phase4 import run,save
ROOT=pathlib.Path(__file__).resolve().parents[2]
REF=pathlib.Path('J:/StillwaterRealism')
SOURCE=REF/'models_test/citygen_study_20261206/footprints.geojson'
OUT=pathlib.Path('J:/ScultaFork/phase4c2-evidence')
BLENDER=pathlib.Path('J:/Programs/Blender-4.2.14/blender-4.2.14-windows-x64/blender.exe')
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def membership():
 fs=[f for f in json.loads(SOURCE.read_text())['features'] if f['properties'].get('street')=='Main Street' and f['properties'].get('side')=='E']
 # Street is north/south; frontage is world z. Include reserved envelopes before eligibility filtering.
 assert all(f['geometry'] and f['properties']['yaw_deg']==-90 for f in fs)
 fs.sort(key=lambda f:min(v[1] for v in f['geometry']['coordinates'][0]))
 start=next(i for i,f in enumerate(fs) if f['properties']['lot_id']=='RON-0001')
 members=[];previous=None;boundary=None
 for f in fs[start:]:
  z=[v[1] for v in f['geometry']['coordinates'][0]]
  gap=None if previous is None else min(z)-previous
  row=dict(lot_id=f['properties']['lot_id'],gap_m=None if gap is None else round(gap,8),frontage_interval_m=[min(z),max(z)])
  if gap is not None and gap>15: boundary=row;break
  members.append((f,row));previous=max(z)
 return members,boundary

def main():
 OUT.mkdir(exist_ok=True)
 # Blender reads actual mesh vertices in saved exemplars; no build scripts executed.
 p=subprocess.run([str(BLENDER),'-b','--python',str(ROOT/'scripts/stillwater/citygen_exemplars.py'),'--',str(OUT/'heights.json')],capture_output=True,text=True)
 (OUT/'exemplars.log').write_text(p.stdout+p.stderr);assert p.returncode==0
 heights=json.loads((OUT/'heights.json').read_text())
 members,boundary=membership();origin=[min(v[i] for f,r in members for v in f['geometry']['coordinates'][0]) for i in range(2)]
 manifest=dict(schema='citygen-pilot-4c2',source=str(SOURCE),source_sha256=digest(SOURCE),origin_world_xz_m=origin,heights=heights,members=[],boundary=boundary,authorized_absent_fields=['width_clamped','depth_tight'],roof_rule='simple gable ridge parallel to Main Street/world z; measured exemplar eave and ridge-cap top, no overhang',coordinate_mapping='Sculta XYZ = world X, world Z, elevation; GLB Y-up; horizontal origin subtracted, elevations absolute')
 combined=['units("m")']
 for f,row in members:
  p=f['properties'];row.update(properties=p,polygon=f['geometry']['coordinates'][0]);manifest['members'].append(row)
  if p['reserved']: row.update(status='SKIPPED',reason=p['reserved_reason']);continue
  if p['house_code'] not in heights: row.update(status='SKIPPED',reason='No measurable built exemplar');continue
  h=heights[p['house_code']];poly=row['polygon'];xs=[v[0]-origin[0] for v in poly];ys=[v[1]-origin[1] for v in poly]
  # This pilot contains axis-aligned rectangular H1/H2 polygons only. Fail rather than replace an L outline with a box.
  assert len(poly)==5 and all(x in (min(xs),max(xs)) for x in xs) and all(y in (min(ys),max(ys)) for y in ys)
  xc=(min(xs)+max(xs))/2;yc=(min(ys)+max(ys))/2
  # Recorded dimensions are authoritative; resolve centimetre-rounded polygon edges symmetrically.
  x0,x1=xc-p['footprint_d_m']/2,xc+p['footprint_d_m']/2
  y0,y1=yc-p['footprint_w_m']/2,yc+p['footprint_w_m']/2
  assert max(abs(x0-min(xs)),abs(x1-max(xs)),abs(y0-min(ys)),abs(y1-max(ys)))<=.005001
  pad=p['pad_elev_m'];eave=pad+h['eave_above_pad_m'];ridge=pad+h['ridge_above_pad_m']
  profile=[(x0,pad),(x1,pad),(x1,eave),((x0+x1)/2,ridge),(x0,eave)]
  name=p['lot_id'].replace('-','_')
  line=f'{name} = extrude2d({profile!r},0,{y1-y0!r}) | rot(90,0,0) | move(0,{y1!r},0) | mat("era_shell",color=(0.49,0.36,0.21))'
  code='units("m")\n'+line+'\n';path=OUT/(p['lot_id']+'.glb')
  path.with_suffix('.sculta').write_text(code)
  log=run('eval','--strict','--out',path,input=code);path.with_suffix('.build.log').write_text(log)
  combined.append(line);row.update(status='BUILT',glb=path.name,expected_size_m=[p['footprint_d_m'],p['footprint_w_m'],h['ridge_above_pad_m']],expected_bounds_m=[[x0,y0,pad],[x1,y1,ridge]])
  save(path.with_suffix('.receipt.json'),dict(lot_id=p['lot_id'],house_code=p['house_code'],source_sha256=digest(SOURCE),sha256=digest(path),expected_size_m=row['expected_size_m'],pad_elev_m=pad,height_source=h,closed_non_enterable=True,material='era_shell'))
 code='\n'.join(combined)+'\n';(OUT/'pilot.sculta').write_text(code)
 (OUT/'pilot.build.log').write_text(run('eval','--strict','--scene','--out',OUT/'pilot.glb',input=code))
 save(OUT/'pilot.receipt.json',manifest)
 print('Built',sum(r['status']=='BUILT' for r in manifest['members']),'of',len(members),'members; boundary',boundary)
if __name__=='__main__':main()
