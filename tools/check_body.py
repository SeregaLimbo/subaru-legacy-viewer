"""Measure indexed geometry of the exported car in world millimetres."""
import json
from collections import Counter, defaultdict
import math
from functools import lru_cache
import struct
import sys
from pathlib import Path
from body_fit import D, RADIUS, WIDTH
from body_datums import BOTTOM, WIDTHS


def check_runs(d,array,get,scale):
    def key(p):
        return tuple(round(x,7) for x in p)
    edges=set()
    for n in d['nodes']:
        if n.get('mesh') not in (12,16,29,30) and n['name']!='Hood' and not n['name'].startswith('Door skin and trim '):
            continue
        for p in d['meshes'][n['mesh']]['primitives']:
            if p['material']!=25 and n.get('mesh') not in (12,16):
                continue
            pts=get(p['attributes']['POSITION'])
            for tri in array(p['indices'],True):
                a,b,c=(key(pts[i]) for i in tri)
                k=p['attributes']['POSITION']
                edges.update(((k,a,b),(k,b,c),(k,c,a)))
    def at(path,t):
        for (u,x),(v,y) in zip(path,path[1:]):
            if u<=t<=v:
                return x+(y-x)*(t-u)/(v-u)
        raise ValueError(t)
    targets=dict(zip('ABCDEF',(3.5,4.65,5.1,4.6,6.,6.)))
    targets.update({'lid':3.5,'fuel-front':3.5,'fuel-back':3.5,'fuel-bottom':3.7,'fuel-top':3.4})
    targets.update({'front-A':1,'front-B':5,'front-C1':6,'front-C2':5,'front-D':1,'front-E':1,
                    'rear-A':7,'rear-B':4,'rear-C':3.5,'rear-BC':3.75,'rear-E':1,
                    'side-D':4.6,'side-G':5,'side-GD':4.8})
    expected={(k,s) for k in targets for s in ((-1,) if k.startswith('fuel') else (-1,1))}
    total=0
    for name,s,axis,h,nom,paths in d['asset']['extras']['EB2_runs']:
        expected.remove((name,s))
        assert targets[name]==nom
        lines=[]
        for path in paths:
            k,={a for a,_ in path}
            pts=[get(a)[i] for a,i in path]
            for a,b in zip(pts,pts[1:]):
                u,v=key(a),key(b)
                assert a[h]<b[h] and ((k,u,v) in edges or (k,v,u) in edges),(name,u,v)
            lines.append([(p[h],p[axis]) for p in pts])
        left,right=lines
        lo=max(left[0][0],right[0][0])
        hi=min(left[-1][0],right[-1][0])
        assert hi>lo
        # A difference of piecewise linear functions has extrema at breakpoints.
        gaps=[(at(right,t)-at(left,t))*scale*(s if axis==0 else 1)
              for t,_ in left+right if lo<=t<=hi]
        if name!='front-C2': # same stations as C1, second measurement direction
            total+=(hi-lo)*scale
        print(f'{name} {s:+}: {(hi-lo)*scale:.2f} mm, gap {min(gaps):.3f}..{max(gaps):.3f} mm')
        limit={'side-GD':.201,'rear-BC':.251,'front-B':.1}.get(name,.01)
        assert max(abs(x-nom) for x in gaps)<limit,name
    assert not expected
    print(f'Total projected coverage {total:.1f} mm')


def check_datums(d,get,scale):
    seats={}
    for n in d['nodes']:
        if not n['name'].startswith('BIW | BS datum '):
            continue
        k=int(n['name'].split()[-1])
        pts=[v for p in d['meshes'][n['mesh']]['primitives'] for v in get(p['attributes']['POSITION'])]
        for s in (-1,1):
            x,y,z=zip(*(v for v in pts if s*v[0]>0))
            depth=81 if k in (105,81,100,102) else 37 if k in (80,90,103,104) else 46
            seats[k,s]=((min(x)+max(x))*scale/2,(min(y)+max(y))*scale/2,max(z)*scale-depth*scale/1000)
    for k in (*BOTTOM,*WIDTHS):
        for s in (-1,1):
            x,y,z=seats[k,s]
            assert abs(2*s*x-(BOTTOM[k][1] if k in BOTTOM else WIDTHS[k]))<.1,(k,x)
            if k in BOTTOM:
                assert abs(y-seats[17,s][1]-BOTTOM[k][0])<.1,(k,y)
                assert abs(z-210*scale/1000-BOTTOM[k][2])<.1,(k,z)
            if k==55:
                assert abs(y-seats[17,s][1]-2626)<.1
    for a,b,nom in [(80,82,1135),(98,100,1101),(100,104,1305),(102,104,1028)]:
        dist=math.dist(seats[a,1],seats[b,-1])
        print(f'BS {a}-{b} diagonal {dist:.2f} mm (ref {nom})')
        assert abs(dist-nom)<1


def check_returns(d,array,get,root):
    # Each seal layer is a single continuous closed sweep. Join the normals
    # splits by position and test manifold edges and Euler characteristic.
    found=set()
    lamps=set()
    for i,n in enumerate(d['nodes']):
        if 'bonded lens and facets' in n['name']:
            lamps.add(n['name'])
        if not n['name'].endswith(' closed aperture seal'):
            continue
        assert i in root['children']
        found.add(n['name'])
        prims=d['meshes'][n['mesh']]['primitives']
        assert len(prims)==3
        for p in prims:
            pts=get(p['attributes']['POSITION'])
            count=Counter()
            graph=defaultdict(set)
            for tri in array(p['indices'],True):
                a,b,c=(pts[k] for k in tri)
                for u,v in ((a,b),(b,c),(c,a)):
                    assert u!=v
                    graph[u].add(v)
                    graph[v].add(u)
                    count[min(u,v),max(u,v)]+=1
            assert set(count.values())=={2}
            assert len(graph)-len(count)+sum(count.values())//3==0
            todo=[next(iter(graph))]
            visited=set()
            while todo:
                pt=todo.pop()
                if pt not in visited:
                    visited.add(pt)
                    todo.extend(graph[pt]-visited)
            assert len(visited)==len(graph)
    assert found=={f'BIW | {s} {a} closed aperture seal' for s in ('LH','RH') for a in ('front','rear')}
    assert lamps=={f'{k} lamp | bonded lens and facets {s}' for k in ('Head','Tail') for s in (-1,1)}
    print('Four lens assemblies and 12 continuous seal layers OK')


def check_finish(d,array,get,scale):
    # Measure only rendered faces, since moving panels share position buffers.
    regions=defaultdict(float)
    for n in d['nodes']:
        name=n['name']
        if name not in ('Object_31','Object_32','Hood','GT hood scoop','Body | towing eye access cover') and not name.startswith(('Door skin and trim','OutsideHandle/')):
            continue
        longest=0
        count=0
        for p in d['meshes'][n['mesh']]['primitives']:
            if p['material']!=25:continue
            pts=get(p['attributes']['POSITION'])
            normals=get(p['attributes']['NORMAL'])
            assert len(pts)==len(normals)
            assert all(abs(math.hypot(*v)-1)<1e-4 for v in normals),name
            for i,j,k in array(p['indices'],True):
                count+=1
                a,b,c=pts[i],pts[j],pts[k]
                longest=max(longest,math.dist(a,b),math.dist(b,c),math.dist(c,a))
                if name=='Object_31':
                    for l,r in ((a,b),(b,c),(c,a)):
                        x,y,z=((u+v)*.5 for u,v in zip(l,r))
                        if abs(y)>2.10 and abs(z-(.635 if y>0 else .54))<.030:
                            region='bumper'
                        elif abs(x)>.87 and .365<math.hypot(y-(1.51 if y>0 else -1.45),z-.337)<.57:
                            region='arch'
                        else:
                            continue
                        key=region,y>0
                        regions[key]=max(regions[key],math.dist(l,r)*scale)
        assert count and longest*scale<38.71,(name,longest*scale)
        print(f'{name} paint: {count} triangles, maximum edge {longest*scale:.2f} mm')
    for zone,limit in [('bumper',7.21),('arch',19.81)]:
        for rear in (False,True):
            size=regions[zone,rear]
            assert 0<size<limit,(zone,rear,size)
            print(f'{"Rear" if rear else "Front"} {zone} sample maximum edge {size:.3f} mm')


def check_service(d,array,get):
    # Swept volumes of the case, retaining crossbar and both studs. The
    # initial lift overlaps the forward sweep only above the radiator tie.
    lift=[(.432,-2.063,.6205,.658,-1.835,1.25),
          (.415,-1.925,.761,.675,-1.893,1.25),
          (.421,-1.926,.644,.43,-1.892,1.25),
          (.659,-1.926,.644,.669,-1.892,1.25),
          (.415,-2.294,1.02,1.456,-1.834,1.25)]
    cushion=[(-.166,.81,.45,.166,1.12,.68)]
    def hit(poly,box):
        for axis in range(3):
            for bound,sign in ((box[axis],1),(box[axis+3],-1)):
                out=[]
                for a,b in zip(poly,poly[1:]+poly[:1]):
                    l=(a[axis]-bound)*sign
                    r=(b[axis]-bound)*sign
                    if (l<0)!=(r<0):
                        out.append(tuple(x+(y-x)*l/(l-r) for x,y in zip(a,b)))
                    if l>=0:out.append(a)
                if not out:return False
                poly=out
        return True
    checked=set()
    for n in d['nodes']:
        label=n['name']
        if label.startswith(('BIW | pressed floor','BIW | floor crossmembers')):
            boxes=cushion
        elif label.startswith(('BIW | LH','BIW | pierced','Object_31','Cooling circuit','Battery harness','Fuse box')):
            boxes=lift
        else:continue
        checked.add(label)
        for p in d['meshes'][n['mesh']]['primitives']:
            pts=get(p['attributes']['POSITION'])
            for i,j,k in array(p['indices'],True):
                tri=[pts[i],pts[j],pts[k]]
                if boxes is lift and min(q[1] for q in tri)>-1.83:continue
                for box in boxes:
                    if any(max(v[a] for v in tri)<box[a] or min(v[a] for v in tri)>box[a+3] for a in range(3)):
                        continue
                    assert not hit(tri,box),(label,box,tri)
    assert 'Object_31' in checked and 'BIW | pierced front support returns' in checked
    print('Rear cushion and battery service volumes clear of checked frame members')


def check_shell(d,array):
    """Verify paint shoulder dimensions and a conservative static tire envelope."""
    get=lru_cache(None)(array)
    measurements=d['asset']['extras']['EB2_shoulders']
    assert len(measurements)==90
    scale=d['nodes'][0]['matrix'][0]*1000
    for label,nominal in zip('ABCDEF',(3.5,4.65,5.1,4.6,6.,6.)):
        values=[]
        sides=set()
        for key,sign,axis,_,a,i,b,j in measurements:
            if key!=label:
                continue
            p,q=get(a)[i],get(b)[j]
            values.append(abs(p[axis]-q[axis])*scale)
            sides.add(sign)
            assert abs(math.dist(p,q)*scale-nominal)<1, (key,p,q)
        assert sides=={-1,1} and max(abs(v-nominal) for v in values)<.1
        print(f'EB-2 {label}: {len(values)} projected pairs, {min(values):.3f} to {max(values):.3f} mm')

    check_runs(d,array,get,scale)
    check_finish(d,array,get,scale)
    check_service(d,array,get)
    check_datums(d,get,scale)
    nodes=d['nodes']
    root=next(n for n in nodes if n['name']=='BL5.Unibody')
    check_returns(d,array,get,root)
    assert nodes.index(root) in nodes[0]['children']
    # Bound each triangle by a box. Subdivide long diagonal faces if their
    # box approaches the tire, keeping the result a conservative lower bound.
    for n in nodes:
        if not n['name'].endswith(' tire and cap'):
            continue
        _,cy,cz=n['translation']
        track=D['track_front' if cy<0 else 'track_rear']
        cx=track/2*(-1 if '-X' in n['name'] else 1)
        best=math.inf
        def distance(u,v,w,depth=0):
            x,y,z=zip(u,v,w)
            if min(x)*scale>cx+WIDTH/2 or max(x)*scale<cx-WIDTH/2:
                return math.inf
            dy=max(0,min(y)-cy,cy-max(y))
            dz=max(0,min(z)-cz,cz-max(z))
            gap=math.hypot(dy,dz)*scale-RADIUS
            if gap>=15 or depth==6:
                return gap
            def mid(a,b):
                return tuple((j+k)*.5 for j,k in zip(a,b))
            l,m,r=mid(u,v),mid(v,w),mid(w,u)
            return min(distance(*tri,depth+1) for tri in
                       ((u,l,r),(v,m,l),(w,r,m),(l,m,r)))
        for i in root['children']:
            part=nodes[i]
            for p in d['meshes'][part['mesh']]['primitives']:
                pts=get(p['attributes']['POSITION'])
                ix=d['accessors'][p['indices']]
                assert ix['componentType']==5125
                for a,b,c in array(p['indices'],True):
                    gap=distance(pts[a],pts[b],pts[c])
                    if gap<best:
                        best,closest=gap,part['name']
        print(n['name'],f'static clearance bound {best:.2f} mm',closest)
        assert best>0 and math.isfinite(best)


def affine(n):
    if 'matrix' in n:
        return [n['matrix'][i::4] for i in range(3)]
    x,y,z,w = n.get('rotation',(0,0,0,1))
    rows = [(1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)),
            (2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)),
            (2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y))]
    return [[v*s for v,s in zip(row,n.get('scale',(1,1,1)))]+[t]
            for row,t in zip(rows,n.get('translation',(0,0,0)))]


def measure(path):
    raw = path.read_bytes()
    end = 20+struct.unpack_from('<I',raw,12)[0]
    d = json.loads(raw[20:end])
    def array(i,triangles=False):
        a = d['accessors'][i]
        view = d['bufferViews'][a['bufferView']]
        off = end+8+view.get('byteOffset',0)+a.get('byteOffset',0)
        assert view.get('byteStride',12)==12
        if a['componentType']==5126:
            return list(struct.iter_unpack('<3f',memoryview(raw)[off:off+12*a['count']]))
        if triangles:
            return struct.iter_unpack('<3I',memoryview(raw)[off:off+4*a['count']])
        return set(struct.unpack_from('<%d%s'%(a['count'],{5123:'H',5125:'I'}[a['componentType']]),raw,off))

    tires, brakes, fixed = {}, {}, []
    def visit(i,parent,rolling=False):
        n = d['nodes'][i]
        name = n['name']
        if n.get('scale') == [0,0,0]:
            return  # switched-off displays have no rendered triangles
        local = affine(n)+[[0,0,0,1]]
        world = [[sum(a*b for a,b in zip(row,col)) for col in zip(*local)] for row in parent]
        if name.startswith(('Front brake ', 'Rear brake ')):
            brakes[name.split()[0],name.endswith('right')] = [r[3] for r in world]
            rolling = True
        for child in n.get('children',[]):
            visit(child,world,rolling)
        if 'mesh' not in n:
            return
        for p in d['meshes'][n['mesh']]['primitives']:
            mat = d['materials'][p['material']]['name']
            tire = name.endswith(' tire and cap')
            if tire and mat not in ('Sidewall','tyre__spec'):
                continue
            vertices = array(p['attributes']['POSITION'])
            points = [vertices[j] for j in array(p['indices'])]
            bounds = []
            for a,b,c,t in world:
                v = [a*x+b*y+c*z+t for x,y,z in points]
                bounds.append((min(v),max(v)))
            if tire:
                tires.setdefault((name.split()[0],'-X' in name),{})[mat] = bounds
            elif not (rolling or name.startswith('Wheel | alloy ') or
                      name=='Object_27' and mat=='Turned steel' or
                      name.startswith('Brake and liner') and mat=='Polished edge'):
                fixed.append((name,bounds))

    for i in d['scenes'][d.get('scene',0)]['nodes']:
        visit(i,[[1000,0,0,0],[0,1000,0,0],[0,0,1000,0]])
    assert len(tires)==len(brakes)==4
    results = []
    def check(key,value,target):
        results.append(abs(value-target)<=.1)
        print(f'{key:26} {value:9.3f} mm  delta {value-target:+8.3f}')
    for k,key in enumerate(('width','height','length')):
        # Exclude outside mirrors attached to the front doors.
        spans = [v[k] for name,v in fixed if not (k==0 and
                 name.startswith(('Door skin and trim 0','Door skin and trim 1','Mirror indicator'))
                 and max(map(abs,v[k]))>900)]
        check(key,max(v[1] for v in spans)-(0 if k==1 else min(v[0] for v in spans)),D[key])
    minimum,name = min((v[1][0],name) for name,v in fixed)
    print('Lowest fixed part:',name)
    check('clearance',minimum,D['clearance'])
    centre = {}
    for key,parts in sorted(tires.items()):
        label = key[0]+(' R' if key[1] else ' L')
        left,right = parts['Sidewall'][0]
        _,(bottom,top),(rear,front) = parts['tyre__spec']
        centre[key] = ((left+right)/2,(rear+front)/2)
        check(label+' section',right-left,WIDTH)
        check(label+' diameter',front-rear,2*RADIUS)
        check(label+' contact',bottom,0)
        check(label+' hub Y',brakes[key][1],top-RADIUS)
        check(label+' hub Z',brakes[key][2],centre[key][1])
    for axle in ('Front','Rear'):
        check(axle+' track',centre[axle,False][0]-centre[axle,True][0],D['track_'+axle.lower()])
    for side in (False,True):
        check('wheelbase '+('R' if side else 'L'),centre['Front',side][1]-centre['Rear',side][1],D['wheelbase'])
    if not all(results):
        raise SystemExit('Dimensions out of tolerance')
    check_shell(d,array)


if __name__ == '__main__':
    measure(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'assets/car.glb')
