"""Rebuild acceptance assets, then independently inspect GLB contents and receipts."""
import hashlib,json,pathlib,subprocess,sys
from look_lint import read_glb,accessor,identity,mul,transform,linear
from placement import ROOT,check

def geometry(path):
    doc,data=read_glb(path); result={}
    def visit(i,parent):
        n=doc['nodes'][i]; world=mul(parent,transform(n)); vertices=[]
        if 'mesh' in n:
            for primitive in doc['meshes'][n['mesh']]['primitives']:
                for v in accessor(doc,data,primitive['attributes']['POSITION']):
                    p=[sum(world[j][k]*(*v,1)[k] for k in range(4)) for j in range(3)]
                    vertices.append([p[0],-p[2],p[1]])
            result[n['name']]=vertices
        for child in n.get('children',[]): visit(child,world)
    for i in doc['scenes'][doc.get('scene',0)]['nodes']:visit(i,identity())
    return doc,result

def bounds(parts):
    v=[p for ps in parts.values() for p in ps]
    return [[fn(p[i] for p in v) for i in range(3)] for fn in (min,max)]

def same_vertices(a,b):
    return set(a)==set(b) and all(len(a[k])==len(b[k]) and all(abs(x-y)<1e-6 for p,q in zip(a[k],b[k]) for x,y in zip(p,q)) for k in a)

def main():
    out=pathlib.Path(sys.argv[1]);out.mkdir(exist_ok=True);cli=ROOT/'target/release/sculta.exe'; records=[]
    def run(*args):
        p=subprocess.run([str(cli),'stillwater',*map(str,args)],capture_output=True,text=True)
        records.append(dict(args=list(map(str,args)),exit=p.returncode,stdout=p.stdout,stderr=p.stderr))
        assert p.returncode==0,p.stderr
    for fixture,want in [('door-blocked','FAIL'),('door-clear','PASS'),('walkway-narrow','FAIL')]:
        r=check(json.loads((ROOT/f'library/stillwater/fixtures/{fixture}.json').read_text()));assert r['verdict']==want
        (out/f'{fixture}.json').write_text(json.dumps(r,indent=2)+'\n')
    run('build','dresser',out/'intact.glb')
    for op in ['missing-drawer','burnt']:run('damage','dresser',op,out/'intact.glb',out/f'{op}.glb')
    base_doc,base_parts=geometry(out/'intact.glb'); bb=bounds(base_parts)
    for state in ['intact','missing-drawer','burnt']:
        path=out/f'{state}.glb';run('lint','dresser',path);doc,parts=geometry(path);actual=bounds(parts)
        assert all(abs(a-b)<1e-6 for x,y in zip(bb,actual) for a,b in zip(x,y))
        receipt=json.loads(path.with_suffix('.receipt.json').read_text());assert receipt['sha256']==hashlib.sha256(path.read_bytes()).hexdigest()
        assert receipt['size_lock_verdict']=='PASS'
        if state!='intact':
            assert receipt['operator']==state and receipt['base_piece']=='dresser'
            assert receipt['source']['base_sha256']==hashlib.sha256((out/'intact.glb').read_bytes()).hexdigest()
        if state=='missing-drawer':
            removed=set(base_parts)-set(parts);assert removed=={'drawer_front_1',*(f'drawer_box_1_{s}' for s in ['floor','back','left','right'])}
            assert removed==set(receipt['removed_nodes'])
            assert same_vertices(parts,{name:base_parts[name] for name in parts})
        if state=='burnt':
            assert same_vertices(parts,base_parts)
            for m in doc['materials']:
                expected=[.16,.15,.14] if m['name']=='h1_char_trim_white' else [.13,.105,.085]
                pbr=m['pbrMetallicRoughness'];assert all(abs(a-linear(b))<1e-6 for a,b in zip(pbr['baseColorFactor'],expected))
                old=next(v for v in base_doc['materials'] if v['name']==m['name'].removeprefix('h1_char_'))
                assert pbr['roughnessFactor']>old['pbrMetallicRoughness']['roughnessFactor']
    for piece in ['dining-table','dining-chair']:
        run('build',piece,out/f'{piece}.glb');run('damage',piece,'broken-leg',out/f'{piece}.glb',out/f'{piece}-broken.glb');run('lint',piece,out/f'{piece}-broken.glb')
        _,a=geometry(out/f'{piece}.glb');_,b=geometry(out/f'{piece}-broken.glb');assert set(a)-set(b)=={'leg_0_0'}
    frames=[]
    for frame in json.loads((ROOT/'library/stillwater/frames.json').read_text()):
        path=out/(frame['name']+'.glb');run('frame',frame['name'],path);run('frame-lint',frame['name'],path);_,parts=geometry(path);lo,hi=bounds(parts);size=[hi[i]-lo[i] for i in range(3)]
        locked=[frame['width_m'],.03,frame['height_m']];assert all(abs(a-b)<1e-5 for a,b in zip(size,locked))
        ratio=size[0]/size[2];assert abs(ratio-frame['width_m']/frame['height_m'])<1e-6
        frames.append(dict(name=frame['name'],locked_m=locked,readback_m=size,aspect_ratio=ratio,source=frame['source']))
    for args,expected in [(['frame-lint','homer-storm',str(out/'intact.glb')],3),(['damage','dresser','broken-leg',str(out/'intact.glb'),str(out/'invalid.glb')],1)]:
        p=subprocess.run([str(cli),'stillwater',*args],capture_output=True,text=True);assert p.returncode==expected,(args,p)
        records.append(dict(args=args,exit=p.returncode,expected_exit=expected,stdout=p.stdout,stderr=p.stderr))
    (out/'verification.json').write_text(json.dumps(dict(verdict='PASS',frames=frames,commands=records),indent=2)+'\n')
    print('PASS: fixture verdicts, base hashes, damage node removal/materials/geometry/bounds, broken table/chair, three frame readbacks')

if __name__=='__main__':main()
