"""Read actual GLB triangles, UVs and transforms; no receipt claims are trusted."""
import argparse, json, math, pathlib, struct, subprocess, sys
TARGET = 512.0
RESOLUTION = 1024
TOLERANCE = 0.01
TRIM = [0.9293, 0.9116, 0.8672]

def read_glb(path):
    raw = pathlib.Path(path).read_bytes()
    magic, version, size = struct.unpack_from('<III', raw)
    if (magic, version, size) != (0x46546c67, 2, len(raw)):
        raise ValueError('invalid GLB header')
    chunks = {}; offset = 12
    while offset < size:
        length, kind = struct.unpack_from('<II', raw, offset)
        chunks[kind] = raw[offset+8:offset+8+length]; offset += 8+length
    return json.loads(chunks[0x4e4f534a]), chunks[0x004e4942]

def accessor(doc, data, index):
    a = doc['accessors'][index]; v = doc['bufferViews'][a['bufferView']]
    if 'sparse' in a or v.get('buffer',0) != 0: raise ValueError('unsupported accessor')
    fmt = {5121:'B',5123:'H',5125:'I',5126:'f'}[a['componentType']]
    lanes = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
    width = struct.calcsize('<'+fmt*lanes); stride = v.get('byteStride',width)
    start = v.get('byteOffset',0)+a.get('byteOffset',0)
    return [struct.unpack_from('<'+fmt*lanes,data,start+i*stride) for i in range(a['count'])]

def identity(): return [[float(i==j) for j in range(4)] for i in range(4)]
def mul(a,b): return [[sum(a[i][k]*b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
def transform(node):
    if 'matrix' in node: return [[node['matrix'][j*4+i] for j in range(4)] for i in range(4)]
    x,y,z,w = node.get('rotation',[0,0,0,1]); s=node.get('scale',[1,1,1]); t=node.get('translation',[0,0,0])
    a=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),t[0]], [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),t[1]], [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y),t[2]], [0,0,0,1]]
    for i in range(3):
        for j in range(3): a[i][j]*=s[j]
    return a

def has_texture(value):
    if isinstance(value,dict): return any('texture' in k.lower() or has_texture(v) for k,v in value.items())
    if isinstance(value,list): return any(map(has_texture,value))
    return False

def linear(x): return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4

def check(path):
    doc,data=read_glb(path); errors=[]; densities=[]; edges=[]; triangles=0
    for m in doc.get('materials',[]):
        name=m.get('name','')
        if name not in ('wood_dark','trim_white'): errors.append('unknown material slot '+name)
        if name.startswith('trim'):
            if has_texture(m): errors.append('trim texture reference: '+name)
            pbr=m.get('pbrMetallicRoughness',{})
            c=pbr.get('baseColorFactor',[1,1,1,1])
            if any(abs(c[i]-linear(TRIM[i]))>1e-5 for i in range(3)) or c[3]!=1 or pbr.get('metallicFactor',1)!=0 or abs(pbr.get('roughnessFactor',1)-.6)>1e-5:
                errors.append('trim ruled flat colour/factors violated')
    def visit(index,parent,ancestors):
        nonlocal triangles
        if index in ancestors: raise ValueError('cyclic nodes')
        n=doc['nodes'][index]; world=mul(parent,transform(n))
        if 'mesh' in n:
            for p in doc['meshes'][n['mesh']]['primitives']:
                if p.get('mode',4)!=4: raise ValueError('non-triangle primitive')
                if 'TEXCOORD_0' not in p['attributes']: errors.append('missing TEXCOORD_0'); continue
                pos=accessor(doc,data,p['attributes']['POSITION']); uv=accessor(doc,data,p['attributes']['TEXCOORD_0'])
                pos=[tuple(sum(world[i][k]*(*v,1)[k] for k in range(4)) for i in range(3)) for v in pos]
                ix=[x[0] for x in accessor(doc,data,p['indices'])] if 'indices' in p else list(range(len(pos)))
                for j in range(0,len(ix),3):
                    a,b,c=ix[j:j+3]; u=[pos[b][i]-pos[a][i] for i in range(3)]; v=[pos[c][i]-pos[a][i] for i in range(3)]
                    cross=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
                    wa=math.sqrt(sum(x*x for x in cross))/2
                    ua=abs((uv[b][0]-uv[a][0])*(uv[c][1]-uv[a][1])-(uv[b][1]-uv[a][1])*(uv[c][0]-uv[a][0]))/2
                    if wa<=1e-16 or ua<=1e-16: errors.append('degenerate triangle/UV'); continue
                    densities.append(RESOLUTION*math.sqrt(ua/wa)); triangles+=1
                    for e,f in [(a,b),(b,c),(c,a)]:
                        length=math.dist(pos[e],pos[f])
                        if length>1e-12: edges.append(RESOLUTION*math.dist(uv[e],uv[f])/length)
        for child in n.get('children',[]): visit(child,world,ancestors|{index})
    for index in doc['scenes'][doc.get('scene',0)]['nodes']: visit(index,identity(),set())
    if not densities: errors.append('no measurable triangles')
    for values,label in [(densities,'area'),(edges,'edge')]:
        if any(not math.isfinite(v) or abs(v/TARGET-1)>TOLERANCE for v in values): errors.append(label+' density outside 1%')
    return dict(file=str(path),target_px_per_m=TARGET,resolution=RESOLUTION,tolerance_fraction=TOLERANCE,triangles=triangles,min_px_per_m=min(densities,default=0),max_px_per_m=max(densities,default=0),min_edge_px_per_m=min(edges,default=0),max_edge_px_per_m=max(edges,default=0),material_names=sorted(set(m.get('name','') for m in doc.get('materials',[]))),embedded_images=len(doc.get('images',[])),errors=sorted(set(errors)),passed=not errors)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('glb',type=pathlib.Path); args=p.parse_args()
    try: result=check(args.glb)
    except (ValueError,KeyError,IndexError,struct.error) as e: result=dict(passed=False,errors=[str(e)])
    print(json.dumps(result,indent=2)); sys.exit(0 if result['passed'] else 3)
