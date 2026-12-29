"""Fit opposing paint roll shoulders to the Legacy EB-2 sections, before body_fit."""
import struct


def fit(d, buf, offset):
    nodes = {n['name']:n for n in d['nodes']}
    xyz = struct.Struct('<3f')
    records = []
    runs = []
    def position(a,i):
        return offset(d['accessors'][a])+12*i

    def skin(name,sign):
        mesh = d['meshes'][nodes[name]['mesh']]
        out = {}
        for p in mesh['primitives']:
            if p['material']!=25:
                continue
            a = p['attributes']['POSITION']
            ids = d['accessors'][p['indices']]
            for i in set(struct.unpack_from(f"<{ids['count']}I",buf,offset(ids))):
                x,y,z = xyz.unpack_from(buf,position(a,i))
                if sign*x < .718:
                    continue
                key = tuple(round(v*1000,2) for v in (sign*x,y,z))
                out.setdefault(key,[]).append((a,i))
        return out

    for sign in (-1,1):
        body,front,rear,hood = [skin(n,sign) for n in (
            'Object_31','Door skin and trim '+str(int(sign>0)),
            'Door skin and trim '+str(2+int(sign>0)),'Hood')]
        changes = {}
        def move(refs,axis,delta):
            for a,i in refs:
                pos = position(a,i)+4*axis
                changes[pos] = delta*.001*(sign if axis==0 else 1)

        def near(group,x,y,z):
            p=min(group,key=lambda p:(p[0]-x)**2+(p[1]-y)**2+(p[2]-z)**2)
            assert max(abs(u-v) for u,v in zip(p,(x,y,z)))<6,(x,y,z,p)
            return p

        def join(label,left,right,axis,nominal,pairs):
            along=2 if axis==1 else 1
            pairs=sorted(pairs,key=lambda q:q[0][along])
            for l,r in pairs:
                # Common height planes keep the projected gap constant even
                # across steeply raked edges. Share the sill's corner height.
                if label in 'BCD':
                    z=274.1+6/.9 if l[2]<281 else l[2] if label=='D' else (l[2]+r[2])/2
                    move(left[l],2,z-l[2])
                    move(right[r],2,z-r[2])
                mid = (l[axis]+r[axis])/2
                for side,group,key in ((-1,left,l),(1,right,r)):
                    move(group[key],axis,mid+side*nominal/1.8-key[axis])
                records.append([label,sign,axis,nominal,*left[l][0],*right[r][0]])
            paths=[[group[q[i]][0] for q in pairs] for i,group in enumerate((left,right))]
            if label=='D':
                # Extra station on the quarter, absent from the door triangulation.
                corner=near(right,946,1336.7,820)
                l0,l1=pairs[0][0],pairs[1][0]
                def fitted(k):
                    return k[1]+changes[position(*left[k][0])+4]*1000
                y=fitted(l0)+(fitted(l1)-fitted(l0))*(corner[2]-l0[2])/(l1[2]-l0[2])
                move(right[corner],1,y+nominal/.9-corner[1])
                paths[1].insert(1,right[corner][0])
            if label in 'EF':
                for j,(u,v) in enumerate(((-900.6,-894.9),(296.6,290.9)) if label=='E'
                                        else ((296.6,302.3),(981,975))):
                    x=(910 if u<0 or u>950 else 922)
                    for i,(group,k) in enumerate(((left,near(left,x,u,274)),(right,near(right,x,v,280.9)))):
                        move(group[k],2,(274.1 if i==0 else 274.1+6/.9)-k[2])
                        paths[i].insert(len(paths[i]) if j else 0,group[k][0])
            runs.append([label,sign,axis,along,nominal,paths])
            assert pairs,label

        # Donor bevels are much wider than the factory visible seam. Match by
        # their cross-section coordinates, never by order in the OBJ file.
        for label,left,right,target,lo,hi in (
                ('B',body,front,4.65,-970,-850),('C',front,rear,5.1,240,301),
                ('D',rear,body,4.6,1300,1340)):
            pairs=[]
            for l in left:
                x,y,z=l
                if not (x>868 and lo<y<hi and 280<z<1010):
                    continue
                for r in right:
                    if (10.8<r[1]-y<12.7 and abs(x-r[0])<.42 and
                            abs(z-r[2])<(.95 if label=='D' else .28)):
                        pairs.append((l,r))
            if label=='C':
                pairs.append((near(left,934,269.1,937.5),near(right,935,280.5,937.6)))
            join(label,left,right,1,target,pairs)

        for label,door,lo,hi in [('E',front,-910,294),('F',rear,300,985)]:
            pairs = [(l,r) for l in body if abs(l[2]-274)<.1 and lo<l[1]<hi
                     for r in door if abs(r[2]-280.9)<.1 and abs(l[1]-r[1])<.2
                     and abs(l[0]-r[0])<1.2]
            join(label,body,door,2,6.,sorted(pairs))

        # Follow the shoulder around the front radius as well as the long
        # straight run. Preserve the height and crown of the aluminium skin.
        pairs=[]
        for y in (-2074,-2016,-1919,-1811,-1647,-1429,-1219):
            base = next(q for q in hood if abs(q[1]-y)<1 and q in body)
            def lip(points,direction):
                return min((p for p in points if 2.8<direction*(p[0]-base[0])<4.6
                            and 1<p[2]-base[2]<5),key=lambda p:abs(p[1]-y))
            l,r=lip(hood,-1),lip(body,1)
            for group,key in [(hood,l),(body,r)]:
                move(group[key],1,base[1]-key[1])
            pairs.append((l,r))
        for l,r in [(near(hood,751.6,-2137.2,778.1),near(body,759.2,-2130.3,779)),
                    (near(hood,801,-1077.2,977),near(body,808,-1063,977.9))]:
            for group,key in [(hood,l),(body,r)]:
                move(group[key],1,(l[1]+r[1])/2-key[1])
            pairs.append((l,r))
        join('A',hood,body,0,3.5,pairs)
        for pos,dx in changes.items():
            value, = struct.unpack_from('<f',buf,pos)
            struct.pack_into('<f',buf,pos,value+dx)
    d['asset']['extras']['EB2_shoulders'] = records
    d['asset']['extras']['EB2_runs'] = runs


def rear_fit(d,buf,offset):
    """EB-4 sedan. Operate after the bumper taper, in final mesh coordinates."""
    nodes={n['name']:n for n in d['nodes']}
    runs=d['asset']['extras']['EB2_runs']
    fmt=struct.Struct('<3f')
    def paint(name):
        mesh=d['meshes'][nodes[name]['mesh']]
        prim=next(p for p in mesh['primitives'] if p['material']==25)
        k=prim['attributes']['POSITION']
        acc=d['accessors'][k]
        start=offset(acc)
        index=d['accessors'][prim['indices']]
        copies={}
        points={}
        for i in sorted(set(struct.unpack_from(f"<{index['count']}I",buf,offset(index)))):
            p=tuple(round(x*1000,3) for x in fmt.unpack_from(buf,start+12*i))
            copies.setdefault(p,[]).append((k,i))
            points[i]=p
        return points,copies
    panel,body=paint('Object_31')
    _,lid=paint('Object_32')
    def line(label,side,axis,along,width,pairs):
        paths=[[],[]]
        for a,b in pairs:
            for i,(p,g) in enumerate((a,b)):
                paths[i].append(g[p][0])
                for k,j in g[p]:
                    pos=offset(d['accessors'][k])+12*j
                    xyz=list(fmt.unpack_from(buf,pos))
                    xyz[axis]=((a[0][axis]+b[0][axis])*.5+(i-.5)*width/.9*(side if axis==0 else 1))*.001
                    xyz[along]=(a[0][along]+b[0][along])*.0005
                    fmt.pack_into(buf,pos,*xyz)
        runs.append([label,side,axis,along,width,paths])
    for sign in (-1,1):
        pairs=[]
        for x,y,z in [(704,2105,1132),(692.6,2236,1121),(682.6,2333,1112),
                      (674.6,2399,1105),(666.4,2445.6,1097.2),(666.1,2447.5,1096.3)]:
            def nearest(g,x,y,z):
                p=min(g,key=lambda p:(p[0]-sign*x)**2+(p[1]-y)**2+(p[2]-z)**2)
                assert abs(p[0]-sign*x)<1.2 and abs(p[1]-y)<2,p
                return p,g
            pairs.append((nearest(lid,x-9,y+(4 if y>2440 else 2 if y>2390 else 0),z+2.2),
                          nearest(body,x,y,z)))
        line('lid',sign,0,1,3.5,pairs)
    # Donor-specific IDs on the two folds around the RH filler opening.
    for label,axis,width,outer,inner in [
            ('fuel-front',1,3.5,[1124,1126,1128,1130,1132],[739,737,728,729,735]),
            ('fuel-back',1,3.5,[1212,1210,1208,1206],[1151,1150,1148,1146]),
            ('fuel-bottom',2,3.7,[1160,1162,749],[1182,1154,1155]),
            ('fuel-top',2,3.4,[1197,1195,1203],[1135,1138,1141])]:
        line(label,-1,axis,3-axis,width,[((panel[a],body),(panel[b],body)) for a,b in zip(outer,inner)])
    for k in {v[0][0] for g in (body,lid) for v in g.values()}:
        a=d['accessors'][k]
        pos=offset(a)
        pts=list(fmt.iter_unpack(memoryview(buf)[pos:pos+12*a['count']]))
        a.update(min=list(map(min,zip(*pts))),max=list(map(max,zip(*pts))))
