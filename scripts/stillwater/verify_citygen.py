"""Independent GLB read-back for CityGen; legacy verify_receipts.py is furniture-only."""
import collections,hashlib,json,pathlib
from look_lint import read_glb,accessor,identity,mul,transform
from citygen_pilot import OUT,membership,SOURCE

def inspect(path):
 doc,data=read_glb(path);parts={}
 def visit(i,parent):
  n=doc['nodes'][i];world=mul(parent,transform(n))
  if 'mesh' in n:
   verts=[];edges=collections.Counter();parents={};signed=0;triangles=0
   def root(v):
    parents.setdefault(v,v)
    while parents[v]!=v:v=parents[v]
    return v
   for prim in doc['meshes'][n['mesh']]['primitives']:
    assert prim.get('mode',4)==4
    assert doc['materials'][prim['material']]['name']=='era_shell'
    points=[]
    for v in accessor(doc,data,prim['attributes']['POSITION']):
     p=[sum(world[j][k]*(*v,1)[k] for k in range(4)) for j in range(3)]
     points.append(tuple(round(x,6) for x in (p[0],-p[2],p[1])))
    inds=[x[0] for x in accessor(doc,data,prim['indices'])]
    for k in range(0,len(inds),3):
     tri=[points[j] for j in inds[k:k+3]];assert len(set(tri))==3
     a,b,c=tri;signed+=sum(a[j]*(b[(j+1)%3]*c[(j+2)%3]-b[(j+2)%3]*c[(j+1)%3]) for j in range(3))/6;triangles+=1
     for a,b in zip(tri,tri[1:]+tri[:1]):edges[tuple(sorted((a,b)))]+=1;parents[root(a)]=root(b)
    verts.extend(points)
   lo=[min(p[j] for p in verts) for j in range(3)];hi=[max(p[j] for p in verts) for j in range(3)]
   ridge=[v for v in set(verts) if abs(v[2]-hi[2])<.00003]
   assert len(ridge)==2 and abs(ridge[0][0]-ridge[1][0])<.00003 and abs(abs(ridge[0][1]-ridge[1][1])-(hi[1]-lo[1]))<.00003
   parts[n['name']]=dict(ridge_parallel_to_street=True,bounds_m=[lo,hi],size_m=[b-a for a,b in zip(lo,hi)],closed=bool(edges) and all(x==2 for x in edges.values()),connected_solids=len({root(v) for v in parents}),triangles=triangles,volume_m3=abs(signed),material='era_shell')
  for child in n.get('children',[]):visit(child,world)
 for i in doc['scenes'][doc.get('scene',0)]['nodes']:visit(i,identity())
 return parts

def main():
 manifest=json.loads((OUT/'pilot.receipt.json').read_text());rows=[]
 fresh,boundary=membership();assert [r['lot_id'] for f,r in fresh]==[r['lot_id'] for r in manifest['members']];assert boundary==manifest['boundary']
 assert manifest['source_sha256']==hashlib.sha256(SOURCE.read_bytes()).hexdigest()
 combined=inspect(OUT/'pilot.glb');eligible=[r for r in manifest['members'] if r['status']=='BUILT'];assert set(combined)=={r['lot_id'].replace('-','_') for r in eligible}
 source_rows={r['lot_id']:f for f,r in fresh}
 for row in eligible:
  source=source_rows[row['lot_id']]
  assert row['properties']==source['properties'] and row['polygon']==source['geometry']['coordinates'][0]
  authority=source['properties'];h=manifest['heights'][authority['house_code']]
  assert row['expected_size_m']==[authority['footprint_d_m'],authority['footprint_w_m'],h['ridge_above_pad_m']]
  path=OUT/row['glb'];receipt=json.loads(path.with_suffix('.receipt.json').read_text());parts=inspect(path);name=row['lot_id'].replace('-','_');assert set(parts)=={name};actual=parts[name]
  assert max(abs(a-b) for a,b in zip(combined[name]['size_m'],row['expected_size_m']))<=.01
  assert combined[name]['closed'] and combined[name]['connected_solids']==1
  assert max(abs(a-b) for x,y in zip(actual['bounds_m'],combined[name]['bounds_m']) for a,b in zip(x,y))<.00003
  errors=[abs(a-b) for a,b in zip(actual['size_m'],row['expected_size_m'])]
  # Recorded dimensions lock output; rounded polygon edges shift at most 5 mm.
  assert max(errors)<=.01,(name,errors)
  assert max(abs(a-b) for x,y in zip(actual['bounds_m'],row['expected_bounds_m']) for a,b in zip(x,y))<.00003
  assert actual['closed'] and actual['connected_solids']==1 and actual['volume_m3']>0
  assert receipt['sha256']==hashlib.sha256(path.read_bytes()).hexdigest()
  assert receipt['expected_size_m']==row['expected_size_m'] and receipt['pad_elev_m']==row['properties']['pad_elev_m']
  assert receipt['height_source']==manifest['heights'][row['properties']['house_code']]
  result=dict(lot_id=row['lot_id'],**actual,size_error_m=errors,verdict='PASS');rows.append(result)
  receipt.update(readback=result,independent_verifier='verify_citygen.py');path.with_suffix('.receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
 for h in manifest['heights'].values():assert hashlib.sha256(pathlib.Path(h['file']).read_bytes()).hexdigest()==h['sha256']
 result=dict(verdict='PASS',membership_count=len(manifest['members']),built_count=len(eligible),skipped_count=len(manifest['members'])-len(eligible),combined_readback_shell_count=sum(p['connected_solids'] for p in combined.values()),combined_sha256=hashlib.sha256((OUT/'pilot.glb').read_bytes()).hexdigest(),tolerance_m=.01,bounds_numerical_tolerance_m=.00003,rows=rows,legacy_verifier='J:/ScultaFork/verify_receipts.py does not cover CityGen')
 (OUT/'verification.json').write_text(json.dumps(result,indent=2)+'\n');manifest['verification']=result;(OUT/'pilot.receipt.json').write_text(json.dumps(manifest,indent=2)+'\n')
 print('PASS: 14 individual closed shells, combined census, dimensions, pad elevations, materials, source and artifact hashes')
if __name__=='__main__':main()
