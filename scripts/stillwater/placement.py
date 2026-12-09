"""Metre/Z-up scene checks. Standard library only; no Blender or network needed.

Convex room/footprints; library origins are floor/back-centre, front = -Y.
Door swings are exact sectors (<=180 degrees), not sampled bounding boxes.
Walk routes are authored polylines between door IDs: full route is checked,
including every segment, against oriented pieces and the room's side walls.
No claim of automatic route finding; alternative routes must be authored.
"""
import argparse
import itertools
import json
import math
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
CATALOGUE = {p['name']: p for p in json.loads((ROOT/'library/stillwater/catalogue.json').read_text())}
RULES = {
    'living-walkway': (.91, 'BUILD_LOG.md:12348-12349; furniture standard §2 living target'),
    'coffee-walkway': (.75, 'BUILD_LOG.md:12350-12351; furniture standard §2.3 coffee table walkway side'),
    'work-aisle-one-cook': (1.07, 'BUILD_LOG.md:15051; RESEARCH NKBA G6'),
    'work-aisle-two-cook': (1.22, 'BUILD_LOG.md:15064-15065; RESEARCH NKBA G6'),
    'dining-knee-depth': (.46, 'BUILD_LOG.md:14106-14108; RESEARCH §2.4 NKBA G9'),
}
UNCOVERED = ['ADA numeric knee width/height and reach ranges: absent from available reference',
             'General NKBA walkway rule number: absent; sourced living/coffee targets are context-specific',
             'Universal door/fixture stand dimensions: absent; explicit scene polygons required',
             'Automatic alternative-route search; checks apply to all authored routes only']
EPS = 1e-9

def cross(a, b): return a[0]*b[1]-a[1]*b[0]
def sub(a, b): return (a[0]-b[0], a[1]-b[1])
def area(p): return abs(sum(cross(a,b) for a,b in zip(p,p[1:]+p[:1])))/2 if p else 0

def number(x):
    if isinstance(x,bool) or not isinstance(x,(float,int)) or not math.isfinite(x):
        raise ValueError('finite numeric coordinates required')
    return x

def polygon(p):
    if not isinstance(p,list) or len(p)<3: raise ValueError('convex CCW polygon needs >=3 vertices')
    for v in p:
        if len(v)!=2: raise ValueError('2D polygon required')
        for x in v: number(x)
    turns=[cross(sub(b,a),sub(c,b)) for a,b,c in zip(p,p[1:]+p[:1],p[2:]+p[:2])]
    if min(turns)<-EPS or max(turns)<=EPS: raise ValueError('polygon must be convex and counter-clockwise')
    return p

def clip(poly, signed):
    out=[]
    if not poly: return out
    for a,b in zip(poly,poly[1:]+poly[:1]):
        da,db=signed(a),signed(b)
        if da>=0: out.append(a)
        if (da>=0)!=(db>=0):
            t=da/(da-db); out.append([a[i]+t*(b[i]-a[i]) for i in range(2)])
    return out

def intersection(a,b):
    for p,q in zip(b,b[1:]+b[:1]):
        a=clip(a,lambda v: cross(sub(q,p),sub(v,p)))
    return a

def inside(p,poly): return all(cross(sub(b,a),sub(p,a))>=-EPS for a,b in zip(poly,poly[1:]+poly[:1]))

def point_segment(p,a,b):
    v=sub(b,a); d=sum(t*t for t in v)
    t=max(0,min(1,sum(x*y for x,y in zip(sub(p,a),v))/d)) if d else 0
    return math.dist(p,[a[i]+t*v[i] for i in range(2)])

def point_poly(p,poly):
    return 0 if inside(p,poly) else min(point_segment(p,a,b) for a,b in zip(poly,poly[1:]+poly[:1]))

def segments_distance(a,b,c,d):
    ab,cd=sub(b,a),sub(d,c); det=cross(ab,cd)
    if abs(det)>EPS:
        t=cross(sub(c,a),cd)/det; u=cross(sub(c,a),ab)/det
        if 0<=t<=1 and 0<=u<=1: return 0
    return min(point_segment(a,c,d),point_segment(b,c,d),point_segment(c,a,b),point_segment(d,a,b))

def footprint(piece):
    w,d,_=CATALOGUE[piece['piece']]['size_m']
    x,y=piece['position_m']; angle=math.radians(number(piece.get('rotation_deg',0)))
    return [[x+a*math.cos(angle)-b*math.sin(angle), y+a*math.sin(angle)+b*math.cos(angle)]
            for a,b in [(-w/2,-d),(w/2,-d),(w/2,0),(-w/2,0)]]

def swing_clearance(poly,door):
    h=door['hinge_m']; radius=number(door.get('width_m',.90))
    start=number(door['closed_deg']); sweep=number(door['swing_deg'])
    if radius<=0 or not 0<abs(sweep)<=180: raise ValueError('positive door width and swing in (0,180] required')
    lo,hi=sorted([start,start+sweep]); a,b=[(math.cos(math.radians(t)),math.sin(math.radians(t))) for t in (lo,hi)]
    p=clip(poly,lambda v:cross(a,sub(v,h)))
    p=clip(p,lambda v:cross(sub(v,h),b))
    if area(p)<=EPS: return None
    # Exact radial penetration of the rectangle clipped to the angular wedge.
    return point_poly(h,p)-radius

def swing_overlap(poly,door):
    clearance=swing_clearance(poly,door)
    return max(0,-clearance) if clearance is not None else 0

def aisle_width(points, room, obstacles):
    """Actual cross-section width containing the route, rather than a centred disk.

    In route coordinates polygon edges are affine functions. Their vertices and
    pairwise crossings partition the segment into intervals where the nearest
    left/right boundaries are affine: minima occur at interval endpoints.
    """
    if len(points)<2: raise ValueError('aisle needs at least two points')
    for p in points:
        if len(p)!=2: raise ValueError('aisle points need XY')
        for x in p: number(x)
    width=math.inf; limiting=''
    for a,b in zip(points,points[1:]):
        length=math.dist(a,b)
        if length<=EPS: raise ValueError('zero-length aisle segment')
        if not inside(a,room) or not inside(b,room): return 0,'outside room'
        u=[(b[i]-a[i])/length for i in range(2)];v=[-u[1],u[0]]
        shapes={}
        for key,poly in {'room':room,**obstacles}.items():
            shapes[key]=[[sum(x*y for x,y in zip(sub(p,a),axis)) for axis in (u,v)] for p in poly]
        edges=[(p,q) for poly in shapes.values() for p,q in zip(poly,poly[1:]+poly[:1]) if abs(p[0]-q[0])>EPS]
        stations={0.,length}
        stations.update(p[0] for poly in shapes.values() for p in poly if 0<=p[0]<=length)
        for (p,q),(r,s) in itertools.combinations(edges,2):
            m=(q[1]-p[1])/(q[0]-p[0]);n=(s[1]-r[1])/(s[0]-r[0])
            if abs(m-n)<=EPS: continue
            x=(r[1]-n*r[0]-p[1]+m*p[0])/(m-n)
            if max(0,min(p[0],q[0]),min(r[0],s[0]))<=x<=min(length,max(p[0],q[0]),max(r[0],s[0])): stations.add(x)
        ordered=sorted(stations)
        # One-sided limits include a footprint that begins exactly at a station.
        probes=set(ordered)
        for l,r in zip(ordered,ordered[1:]):
            if r-l>EPS: probes.update([l+(r-l)*1e-8,r-(r-l)*1e-8])
        for x in probes:
            spans={}
            for key,poly in shapes.items():
                ys=[]
                for p,q in zip(poly,poly[1:]+poly[:1]):
                    if min(p[0],q[0])-EPS<=x<=max(p[0],q[0])+EPS:
                        if abs(p[0]-q[0])<=EPS: ys.extend([p[1],q[1]])
                        else: ys.append(p[1]+(x-p[0])*(q[1]-p[1])/(q[0]-p[0]))
                if ys: spans[key]=(min(ys),max(ys))
            if 'room' not in spans: return 0,'outside room'
            low,high=spans.pop('room');names=['room','room']
            for key,(l,h) in spans.items():
                if l<-EPS and h>EPS: return 0,key
                if h<=EPS and h>low: low=h;names[0]=key
                if l>=-EPS and l<high: high=l;names[1]=key
            value=max(0,high-low)
            if value<width: width=value;limiting=' / '.join(names)
    return width,limiting

def knee_depth(c, pieces, fixtures):
    """Check a 3D knee-depth segment against actual catalogue component boxes.

    Height is scene-authored; the available NKBA quotation specifies depth only.
    Box definitions are read, never evaluated as code. No enclosing carcass proxy
    is used for empty space under a table.
    """
    a,b=c['segment_m']
    if len(a)!=3 or len(b)!=3 or abs(a[2]-b[2])>EPS: raise ValueError('knee segment needs two XYZ points at equal scene-stated height')
    for p in [a,b]:
        for x in p: number(x)
    for piece in pieces:
        code=(ROOT/'library/stillwater'/CATALOGUE[piece['piece']]['definition']).read_text()
        boxes=re.findall(r'= box\(([\d.]+), ([\d.]+), ([\d.]+), z0=([\d.]+)\) \| move\(([-\d.]+), ([-\d.]+), 0\)',code)
        if not boxes: raise ValueError('no component boxes for knee check')
        angle=math.radians(piece.get('rotation_deg',0));cs,sn=math.cos(angle),math.sin(angle);px,py=piece['position_m']
        for w,d,h,z,x,y in boxes:
            w,d,h,z,x,y=map(float,(w,d,h,z,x,y))
            if z-EPS<=a[2]<=z+h+EPS:
                poly=[[px+u*cs-v*sn,py+u*sn+v*cs] for u,v in [(x-w/2,y-d/2),(x+w/2,y-d/2),(x+w/2,y+d/2),(x-w/2,y+d/2)]]
                if inside(a[:2],poly) or inside(b[:2],poly) or any(segments_distance(a[:2],b[:2],u,v)<=EPS for u,v in zip(poly,poly[1:]+poly[:1])): return 0
    for f in fixtures:
        if f.get('z_min_m',0)<=a[2]<=f.get('z_max_m',math.inf):
            poly=f['footprint']
            if inside(a[:2],poly) or inside(b[:2],poly) or any(segments_distance(a[:2],b[:2],u,v)<=EPS for u,v in zip(poly,poly[1:]+poly[:1])): return 0
    return math.dist(a,b)

def check(scene):
    room=polygon(scene['room']); pieces=scene.get('pieces',[]); doors=scene.get('doors',[])
    all_ids=[p['id'] for p in pieces+doors+scene.get('fixtures',[])]
    if 'room' in all_ids: raise ValueError('room is a reserved ID')
    for d in doors:
        if len(d['hinge_m'])!=2: raise ValueError('door hinge needs XY')
        for x in d['hinge_m']: number(x)
    if len(all_ids)!=len(set(all_ids)): raise ValueError('duplicate scene ID')
    for p in pieces:
        if p['piece'] not in CATALOGUE: raise ValueError('unknown library piece')
        if len(p['position_m'])!=2: raise ValueError('position needs XY')
        for v in p['position_m']: number(v)
    polys={p['id']:footprint(p) for p in pieces}
    for f in scene.get('fixtures',[]): polys[f['id']]=polygon(f['footprint'])
    findings=[]; contacts=[]; measurements=[]; uncovered=list(UNCOVERED)
    for name,p in polys.items():
        if not all(inside(v,room) for v in p): findings.append({'kind':'outside-room','piece':name})
    for (a,p),(b,q) in itertools.combinations(polys.items(),2):
        overlap=area(intersection(p,q))
        if overlap>EPS: contacts.append({'a':a,'b':b,'overlap_m2':overlap})
    for door in doors:
        for name,p in polys.items():
            clearance=swing_clearance(p,door)
            overlap=max(0,-clearance) if clearance is not None else 0
            measurements.append({'kind':'door-swing','piece':name,'door':door['id'],'radial_clearance_m':clearance,'outside_angular_sweep':clearance is None,'passed':overlap<=EPS})
            if overlap>EPS: findings.append({'kind':'door-swing','piece':name,'door':door['id'],'radial_overlap_m':overlap,'door_width_m':door.get('width_m',.9)})
    for owner in doors+scene.get('fixtures',[]):
        if 'stand_zone' not in owner:
            uncovered.append('stand zone not supplied: '+owner['id']); continue
        zone=polygon(owner['stand_zone'])
        for name,p in polys.items():
            overlap=area(intersection(p,zone)) if name!=owner['id'] else 0
            if overlap>EPS: findings.append({'kind':'stand-zone','piece':name,'owner':owner['id'],'overlap_m2':overlap})
    for route in scene.get('routes',[]):
        pair=route['doors']
        if len(pair)!=2 or pair[0]==pair[1] or not set(pair)<=set(d['id'] for d in doors): raise ValueError('route needs two distinct known door IDs')
        for p in route['points_m']:
            if len(p)!=2: raise ValueError('route point needs XY')
            for v in p: number(v)
        # Author endpoints must be actual points on their door slabs.
        for point,key in zip([route['points_m'][0],route['points_m'][-1]],pair):
            door=next(d for d in doors if d['id']==key); t=math.radians(door['closed_deg']); h=door['hinge_m']
            end=[h[0]+door.get('width_m',.9)*math.cos(t),h[1]+door.get('width_m',.9)*math.sin(t)]
            if point_segment(point,h,end)>1e-6: raise ValueError('route endpoint must lie on its door slab')
        width,limit=aisle_width(route['points_m'],room,polys)
        width=min(width,*(d.get('width_m',.9) for d in doors if d['id'] in pair))
        minimum=number(route['minimum_m'])
        if minimum<=0: raise ValueError('positive route minimum required')
        row={'kind':'walk-path','id':route['id'],'doors':pair,'measured_width_m':width,'minimum_m':minimum,'limiting':limit,'source':'scene-stated route minimum','passed':width+EPS>=minimum}
        measurements.append(row)
        if not row['passed']: findings.append(row)
    pairs={frozenset(r['doors']) for r in scene.get('routes',[])}
    for a,b in itertools.combinations(doors,2):
        if frozenset([a['id'],b['id']]) not in pairs: uncovered.append('no authored route for '+a['id']+' / '+b['id'])
    for c in scene.get('layout_checks',[]):
        rule=c['rule']
        if rule not in RULES: raise ValueError('no sourced numeric rule: '+rule)
        minimum,citation=RULES[rule]
        if rule=='dining-knee-depth':
            measured=knee_depth(c,pieces,scene.get('fixtures',[]))
        elif 'points_m' in c:
            measured,_=aisle_width(c['points_m'],room,polys)
        else:
            route=next((r for r in measurements if r.get('id')==c['route']),None)
            if route is None: raise ValueError('layout check needs a measured route')
            measured=route['measured_width_m']
        row={'kind':'layout','rule':rule,'measured_m':measured,'minimum_m':minimum,'citation':citation,'passed':measured+EPS>=minimum}
        measurements.append(row)
        if not row['passed']: findings.append(row)
    complete=len(uncovered)==len(UNCOVERED)
    return {'verdict':'FAIL' if findings else ('PASS' if complete else 'INCOMPLETE'),'coverage_complete':complete,'findings':findings,'contacts':contacts,'measurements':measurements,'uncovered':uncovered,'scope':'authored routes and convex footprints; not an ADA compliance certification'}

def main():
    p=argparse.ArgumentParser(); p.add_argument('scene',type=pathlib.Path); p.add_argument('--out',type=pathlib.Path); a=p.parse_args()
    try: result=check(json.loads(a.scene.read_text()))
    except (ValueError,KeyError,TypeError,StopIteration) as e: p.error(str(e))
    text=json.dumps(result,indent=2,allow_nan=False)+'\n'
    if a.out: a.out.write_text(text)
    print(text,end=''); return 0 if result['verdict']=='PASS' else 3

if __name__=='__main__': raise SystemExit(main())

