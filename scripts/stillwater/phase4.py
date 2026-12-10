"""Phase 4 source gates and reproducible crew commands. No third-party Python packages."""
import argparse
import hashlib
import json
import math
import pathlib
import subprocess
import sys
from look_lint import read_glb, accessor, identity, mul, transform
from verify_phase3 import geometry, bounds

ROOT = pathlib.Path(__file__).resolve().parents[2]
CLI = ROOT / 'target/release/sculta.exe'
BLENDER = pathlib.Path('J:/Programs/Blender-4.2.14/blender-4.2.14-windows-x64/blender.exe')


def positive(value):
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError('dimensions must be finite and positive')
    return value


def save(path, value):
    pathlib.Path(path).write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def run(*args, input=None):
    p = subprocess.run([str(CLI), *map(str, args)], input=input, text=True, capture_output=True)
    if p.returncode:
        raise ValueError(p.stderr + p.stdout)
    return p.stdout


def receipt(path, inputs, locked=None):
    path = pathlib.Path(path)
    _, parts = geometry(path)
    lo, hi = bounds(parts)
    measured = [hi[i]-lo[i] for i in range(3)]
    passed = locked is None or all(abs(a-b) <= 1e-5 for a, b in zip(measured, locked))
    r = dict(schema_version=4, inputs=inputs, sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
             byte_size=path.stat().st_size, measured_size_m=measured, locked_size_m=locked,
             size_lock_verdict=('PASS' if passed else 'FAIL') if locked else 'NOT_APPLICABLE',
             tolerance_m=1e-5)
    save(path.with_suffix('.receipt.json'), r)
    if not passed:
        raise ValueError('exported dimensions fail size lock: ' + str(measured))
    return r


def source_catalogue():
    return json.loads((ROOT/'library/stillwater/house-units.json').read_text())


def build_unit(row, path):
    if row.get('missing'):
        return dict(verdict='SKIPPED',unit=row,output_written=False)
    path=pathlib.Path(path)
    spec=path.with_suffix('.input.json');save(spec,row)
    p=subprocess.run([str(BLENDER),'--background','--python',str(ROOT/'scripts/stillwater/phase4b_blender.py'),'--','unit',str(path),str(spec)],capture_output=True,text=True)
    path.with_suffix('.blender.log').write_text(p.stdout+p.stderr)
    if p.returncode or not path.exists(): raise ValueError('Blender unit export failed: '+p.stderr)
    w=row['width_m'];h=row['height_m'];kind=row['kind']
    locked=[w+.24,.30,h+.12] if kind=='door' else [w+.34,.38,h+.06] if kind=='window' else [w+.18,.28,h]
    r=receipt(path,row,locked);r.update(verdict='PASS',single_opening=True)
    save(path.with_suffix('.receipt.json'),r);return r


def stair_check(spec):
    """Only numbers explicitly quoted in BUILD_LOG H2 day-3 stair audit."""
    height = positive(spec['floor_height_m'])
    count = spec['risers']
    if isinstance(count, bool) or not isinstance(count, int) or count < 2:
        raise ValueError('risers must be an integer >= 2')
    tread = positive(spec['tread_m'])
    width = positive(spec['width_m'])
    rise = height/count
    errors = []
    if rise > .197 + 1e-9:
        errors.append(f'riser {rise:.9f} m exceeds recorded maximum 0.197 m')
    if tread < .254 - 1e-9:
        errors.append(f'tread {tread:.9f} m below recorded minimum 0.254 m')
    if width < .91 - 1e-9:
        errors.append(f'width {width:.9f} m below recorded minimum 0.91 m')
    if not spec.get('railing_present', False):
        errors.append('required open-side railing absent')
    return dict(verdict='FAIL' if errors else 'PASS', measured_riser_m=rise,
                measured_tread_m=tread, measured_width_m=width, errors=errors,
                source='BUILD_LOG H2 day-3 stair audit (lines 9137-9144); H4 stair widening (line 2473)',
                scope='input geometry contract; not certification of guard height, graspability or full building code')


def measure_stair(path):
    _, parts=geometry(path)
    steps=[bounds({name:vertices}) for name,vertices in parts.items() if name.startswith('step_')]
    if not steps: raise ValueError('no named step solids in export')
    rises=[hi[2]-lo[2] for lo,hi in steps]
    treads=[min(hi[i]-lo[i] for i in range(2)) for lo,hi in steps]
    widths=[max(hi[i]-lo[i] for i in range(2)) for lo,hi in steps]
    rail=any('rail' in name and vertices for name,vertices in parts.items())
    result=stair_check(dict(floor_height_m=max(rises)*(len(steps)+1),risers=len(steps)+1,
                           tread_m=min(treads),width_m=min(widths),railing_present=bool(rail)))
    # Float32 readback is allowed the same 10 micrometre tolerance as other size locks.
    errors=[]
    if max(rises)>.197+1e-5:errors.append(f'measured riser {max(rises):.9f} m exceeds recorded maximum 0.197 m')
    if min(treads)<.254-1e-5:errors.append(f'measured tread {min(treads):.9f} m below recorded minimum 0.254 m')
    if min(widths)<.91-1e-5:errors.append(f'measured width {min(widths):.9f} m below recorded minimum 0.91 m')
    if not rail: errors.append('required open-side railing absent in exported geometry')
    result.update(verdict='FAIL' if errors else 'PASS',errors=errors,step_count=len(steps),
                  rail_geometry_present=bool(rail),scope='actual named GLB step bounds and rail presence; not a full code certificate')
    return result


def build_stair(spec, path):
    """Generate tread solids and source-sized stepped open-side rails."""
    stair_check(spec)  # validates even intentionally illegal numeric proofs
    n = spec['risers']; rise = spec['floor_height_m']/n
    tread = spec['tread_m']; width = spec['width_m']
    shape = spec.get('shape', 'straight')
    if shape not in ('straight', 'L'):
        raise ValueError('shape must be straight or L')
    code = ['units("m")']
    split = n//2
    for i in range(n-1):
        if shape == 'straight' or i < split:
            x, y, w, d = 0, (i+.5)*tread, width, tread
        else:
            x = width/2 + (i-split+.5)*tread
            y, w, d = split*tread+width/2, tread, width
        code.append(f'step_{i} = box({w},{d},{rise},z0={i*rise}) | move({x},{y},0)')
    if shape == 'L':
        code.append(f'landing = box({width},{width},{rise},z0={(split-1)*rise}) | move(0,{split*tread+width/2},0)')
    # H2 main.gd 1030-1046: 40mm square / 0.90m balusters,
    # 50x90mm handrail. H4 main.gd 3613: stepped flight rail technique.
    # Extend the sourced rail cross-section along each actual tread; no invented stock.
    for i in range(n-1):
        if shape == 'straight' or i < split:
            x,y,w,d=-width/2,(i+.5)*tread,.05,tread
        else:
            x,y,w,d=width/2+(i-split+.5)*tread,split*tread,tread,.05
        code.append(f'rail_{i} = box({w},{d},0.09,z0={(i+1)*rise+.90-.045}) | move({x},{y},0)')
        code.append(f'rail_baluster_{i} = box(0.04,0.04,0.90,z0={(i+1)*rise}) | move({x},{y},0)')
    if shape == 'L':
        code.append(f'rail_landing = box(0.05,{width},0.09,z0={split*rise+.90-.045}) | move({-width/2},{split*tread+width/2},0)')
    path = pathlib.Path(path)
    run('eval', '--strict', '--scene', '--out', path, input='\n'.join(code))
    path.with_suffix('.sculta').write_text('\n'.join(code)+'\n')
    actual = dict(spec, railing_present=True, rail_source="godot/main.gd H2 1030-1046; H4 stepped rail 3613-3620")
    r = receipt(path, actual)
    r['stair_check'] = measure_stair(path)
    _, parts = geometry(path)
    members = {}
    for name, vertices in parts.items():
        if not name.startswith('rail'): continue
        lo, hi = bounds({name:vertices});size=[hi[i]-lo[i] for i in range(3)]
        locked=[.04,.04,.90] if name.startswith('rail_baluster') else sorted([.05, width if name=='rail_landing' else tread])+[.09]
        actual_size=size if name.startswith('rail_baluster') else sorted(size[:2])+[size[2]]
        if any(abs(a-b)>1e-5 for a,b in zip(actual_size,locked)): raise ValueError('rail member size-lock failed: '+name)
        members[name]=dict(measured_size_m=size,locked_sorted_plan_and_height_m=locked)
    r['rail_member_readbacks']=members
    r['rail_member_lock_verdict']='PASS'
    r['status'] = 'COMPLETE: treads and sourced stepped railing geometry'
    r['verdict'] = r['stair_check']['verdict']
    save(path.with_suffix('.receipt.json'), r)
    return r


def kit_steps(path):
    # H2 front porch's four explicitly measured step blocks, excluding its missing deck.
    code = ['units("m")']
    for i in range(4):
        code.append(f'step_{i} = box(1.30,0.26,0.18,z0={i*.18}) | move(0,{(i+.5)*.26},0)')
    run('eval', '--strict', '--scene', '--out', path, input='\n'.join(code))
    return receipt(path, dict(kind='H2-front-steps', source='BUILD_LOG lines 9148-9153',
                             count=4, rise_m=.18, tread_m=.26, width_m=1.30), [1.30,1.04,.72])


def draw_budget(scene, base=ROOT):
    """One call per unique material identity within each explicitly merged group.

    Without an export/merge operation, each GLB mesh node is its own group.
    A declared merged_group is a planned profile estimate, not proof of actual merging.
    Missing material sets produce INCOMPLETE, never a zero-cost PASS.
    """
    budget = scene['budget']
    if isinstance(budget, bool) or not isinstance(budget, int) or budget < 0:
        raise ValueError('budget must be a nonnegative integer')
    groups = {}; missing = []; ids = set()
    for piece in scene['pieces']:
        name = piece['id']
        if not isinstance(name, str) or not name or name in ids:
            raise ValueError('each piece requires a unique nonempty id')
        ids.add(name)
        if 'glb' in piece:
            path = pathlib.Path(piece['glb'])
            if not path.is_absolute(): path = pathlib.Path(base)/path
            doc, _ = read_glb(path)
            def visit(index, ancestors):
                if index in ancestors: raise ValueError('cyclic GLB nodes')
                node = doc['nodes'][index]
                if 'mesh' in node:
                    group = piece.get('merged_group', f'{name}/node-{index}')
                    for prim in doc['meshes'][node['mesh']]['primitives']:
                        mat = doc.get('materials', [])[prim['material']] if 'material' in prim else {'default': True}
                        # Includes all properties (textures too); names alone do not identify a material.
                        key = json.dumps(mat, sort_keys=True)
                        # Texture references are file-local. Do not collapse assets sharing an index.
                        if any('texture' in k.lower() for k in json.dumps(mat).split('"')):
                            key = str(path.resolve())+':'+key
                        groups.setdefault(group, set()).add(key)
                for child in node.get('children', []): visit(child, ancestors | {index})
            for index in doc['scenes'][doc.get('scene', 0)]['nodes']: visit(index, set())
        elif 'materials' in piece and piece['materials']:
            if not all(isinstance(m, str) and m for m in piece['materials']):
                raise ValueError('materials require nonempty identity strings')
            groups.setdefault(piece.get('merged_group', name), set()).update(piece['materials'])
        else:
            missing.append(name)
    count = sum(map(len, groups.values()))
    known = scene.get('known_calls')
    return dict(verdict='FAIL' if count > budget else 'INCOMPLETE' if missing else 'PASS',
                estimated_calls=count if not missing else None, measured_subset_calls=count,
                budget=budget, piece_count=len(ids), group_count=len(groups),
                known_calls=known, difference=count-known if known is not None and not missing else None,
                missing_materials=missing, profile='one call per material identity per merged group; no shadow/depth passes')


def preview(piece, out, seed, blender=BLENDER):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    glb = out/(piece+'.glb')
    run('stillwater', 'build', piece, glb, '--era', '1940s', '--seed', seed)
    # Native fork preview is produced by the build; Blender creates the photo-rule sheet.
    p = subprocess.run([str(blender), '-b', '--python', str(ROOT/'scripts/stillwater/render_sheet.py'),
                        '--', str(glb.resolve()), str(out.resolve())], capture_output=True, text=True)
    (out/'blender.log').write_text(p.stdout+p.stderr)
    if p.returncode: raise ValueError('Blender failed; see '+str(out/'blender.log'))
    return json.loads((out/'preview.receipt.json').read_text())


def far_shells(config, output, base=ROOT):
    """Require projected metres and explicit block attribution; never infer a block grid."""
    if config['coordinate_units'] != 'metres':
        raise ValueError('footprints must be projected to metres; lon/lat are not model dimensions')
    height = positive(config['height_m'])
    if not config.get('height_source') or not config.get('seed'):
        raise ValueError('height source and explicit palette seed required')
    source = pathlib.Path(config['footprints'])
    if not source.is_absolute(): source = pathlib.Path(base)/source
    doc = json.loads(source.read_text())
    if doc['type'] != 'FeatureCollection': raise ValueError('expected GeoJSON FeatureCollection')
    field = config['block_property']; block = config['block_value']
    features = [f for f in doc['features'] if f.get('properties', {}).get(field) == block]
    if not features: raise ValueError('selected block has zero lots')
    era = next(e for e in json.loads((ROOT/'library/stillwater/eras.json').read_text()) if e['era']==config['era'])
    digest=hashlib.sha256(json.dumps(['stillwater-shell-v1',config['seed'],block],separators=(',',':')).encode()).digest()
    color=era['palette_hex'][digest[0]%len(era['palette_hex'])]
    rgb=tuple(int(color[i:i+2],16)/255 for i in (0,2,4))
    polygons=[]
    for f in features:
        if f['geometry']['type']!='Polygon': raise ValueError('one Polygon footprint per lot required; MultiPolygon needs explicit lot splitting')
        rings=f['geometry']['coordinates']
        if not rings or any(len(r)<4 or r[0]!=r[-1] for r in rings): raise ValueError('closed nondegenerate footprint rings required')
        for r in rings:
            if any(len(p)<2 or not all(math.isfinite(float(x)) for x in p[:2]) for p in r): raise ValueError('nonfinite footprint')
        polygons.append(rings)
    origin=[min(p[i] for rings in polygons for r in rings for p in r) for i in range(2)]
    code=['units("m")']
    for i,rings in enumerate(polygons):
        rings=[[(p[0]-origin[0],p[1]-origin[1]) for p in r[:-1]] for r in rings]
        code.append(f'_shell_{i} = extrude2d({rings[0]!r},0,{height},holes={rings[1:]!r})')
    names=','.join('_shell_'+str(i) for i in range(len(polygons)))
    code.append(f'block = union([{names}]) | mat("era_shell",color={rgb!r})')
    output=pathlib.Path(output)
    run('eval','--strict','--out',output,input='\n'.join(code))
    output.with_suffix('.sculta').write_text('\n'.join(code)+'\n')
    # Independent read-back: weld equal exported positions, count connected solids
    # and edge incidences. The submitted lot count is not accepted as a shell census.
    gltf, binary=read_glb(output); parents={}; edges={}
    def root(v):
        parents.setdefault(v,v)
        while parents[v]!=v:
            parents[v]=parents[parents[v]];v=parents[v]
        return v
    def visit(index, parent):
        node=gltf['nodes'][index];world=mul(parent,transform(node))
        if 'mesh' in node:
            for primitive in gltf['meshes'][node['mesh']]['primitives']:
                points=accessor(gltf,binary,primitive['attributes']['POSITION'])
                points=[tuple(round(sum(world[i][j]*(*v,1)[j] for j in range(4)),6) for i in range(3)) for v in points]
                indices=[v[0] for v in accessor(gltf,binary,primitive['indices'])] if 'indices' in primitive else list(range(len(points)))
                for i in range(0,len(indices),3):
                    triangle=[points[j] for j in indices[i:i+3]]
                    for a,b in zip(triangle,triangle[1:]+triangle[:1]):
                        parents[root(a)]=root(b)
                        edge=tuple(sorted((a,b)));edges[edge]=edges.get(edge,0)+1
        for child in node.get('children',[]):visit(child,world)
    for i in gltf['scenes'][gltf.get('scene',0)]['nodes']:visit(i,identity())
    shell_count=len({root(v) for v in parents})
    closed=bool(edges) and all(n==2 for n in edges.values())
    r=receipt(output,config)
    r.update(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),lot_count=len(features),
             shell_count=shell_count,closed_edges=closed,origin_projected_m=origin,palette_hex=color,merged_groups=1,
             scope='closed massing; no interiors; flat shared era colour; adjoining shells may union')
    r['verdict']='PASS' if closed and shell_count==len(features) else 'FAIL'
    save(output.with_suffix('.receipt.json'),r)
    return r


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    sub.add_parser('units')
    unit = sub.add_parser('unit'); unit.add_argument('name'); unit.add_argument('output', type=pathlib.Path)
    for command in ['stairs', 'stair-lint', 'draw-budget', 'far-shells']:
        s = sub.add_parser(command); s.add_argument('input', type=pathlib.Path)
        if command in ('stairs','far-shells'): s.add_argument('output', type=pathlib.Path)
    s = sub.add_parser('kit-steps'); s.add_argument('output', type=pathlib.Path)
    s = sub.add_parser('preview'); s.add_argument('piece'); s.add_argument('output', type=pathlib.Path)
    s.add_argument('--seed', required=True); s.add_argument('--blender', type=pathlib.Path, default=BLENDER)
    s = sub.add_parser('receipt'); s.add_argument('input', type=pathlib.Path)
    a = p.parse_args()
    if a.command == 'units': result = source_catalogue()
    elif a.command == 'unit':
        row = next((u for u in source_catalogue()['units'] if u['name'] == a.name), None)
        if row is None: raise ValueError('unknown house unit')
        result=build_unit(row,a.output)
    elif a.command == 'stairs': result = build_stair(json.loads(a.input.read_text()), a.output)
    elif a.command == 'stair-lint': result = measure_stair(a.input) if a.input.suffix.lower()=='.glb' else stair_check(json.loads(a.input.read_text()))
    elif a.command == 'kit-steps': result = kit_steps(a.output)
    elif a.command == 'draw-budget': result = draw_budget(json.loads(a.input.read_text()), a.input.parent)
    elif a.command == 'far-shells': result = far_shells(json.loads(a.input.read_text()), a.output, a.input.parent)
    elif a.command == 'preview': result = preview(a.piece, a.output, a.seed, a.blender)
    else:
        result = json.loads(a.input.read_text())
        glb = a.input.with_name(a.input.name.removesuffix('.receipt.json')+'.glb')
        result = dict(result, hash_verified=hashlib.sha256(glb.read_bytes()).hexdigest()==result['sha256'])
        if not result['hash_verified']: result['verdict'] = 'FAIL'
    print(json.dumps(result, indent=2))
    return 3 if result.get('verdict') in ('FAIL','INCOMPLETE','SKIPPED') else 0


if __name__ == '__main__':
    try: sys.exit(main())
    except (ValueError, KeyError, OSError, TypeError) as e:
        print(str(e), file=sys.stderr); sys.exit(1)
