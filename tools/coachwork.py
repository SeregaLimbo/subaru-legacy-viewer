"""Adaptive curved paint surface, after all opening and datum adjustments."""
from collections import defaultdict
from itertools import product
from math import dist, sqrt, floor, hypot, sin, cos, copysign
import struct
from panels import _dot as dot, _unit as unit, _blend as mix


def sub(a,b):
    return a[0]-b[0],a[1]-b[1],a[2]-b[2]


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def edge(i,j):
    return (i,j) if i<j else (j,i)


def split(tri,mid,P):
    a,b,c=tri
    u,v,w=(mid.get(edge(i,j)) for i,j in ((a,b),(b,c),(c,a)))
    if u==v==w==None:
        return [tri]
    if None not in (u,v,w):
        return [(a,u,w),(u,b,v),(w,v,c),(u,v,w)]
    # Rotate to put a split on AB and no split on CA.
    while u is None or w is not None:
        a,b,c,u,v,w=b,c,a,v,w,u
    if v is None:
        return [(a,u,c),(u,b,c)]
    if dist(P[a],P[v])<dist(P[c],P[u]):
        return [(u,b,v),(a,u,v),(a,v,c)]
    return [(u,b,v),(a,u,c),(u,v,c)]


def refine(parts,P,N,uv,paths,bounds,local=False):
    # The same geometric edge can have several UVs or normal indices.
    # Position is shared, shading and UV interpolation remain per corner.
    locked={edge(P[i],P[j]) for path in paths for (_,i),(_,j) in zip(path,path[1:])}
    uses=defaultdict(list)
    for tris in parts.values():
        for a,b,c in tris:
            v=cross(sub(P[b],P[a]),sub(P[c],P[a]))
            area=sqrt(dot(v,v))
            for i,j in ((a,b),(b,c),(c,a)):
                length=dist(P[i],P[j])
                threshold=.043
                if local:
                    midpt=mix(P[i],P[j])
                    if not corner(midpt):continue
                    _,y,z=midpt
                    crest=.635 if y>0 else .54
                    threshold=.008 if abs(y)>2.04 and abs(z-crest)<.038 else .022
                if length>threshold:
                    uses[edge(P[i],P[j])].append((i,j,area/length))
    mid={}
    at={}
    for geom,sides in uses.items():
        a,b=geom
        q=mix(a,b)
        if len(sides)==2 and geom not in locked:
            i,j,h=sides[0]
            l,k,g=sides[1]
            if P[i]==P[l]:k,l=l,k
            if min(dot(N[i],N[k]),dot(N[j],N[l]))>.985 and dot(N[i],N[j])>.76:
                # Cubic Hermite midpoint, with the chord projected onto each
                # tangent plane. Limit movement near thin triangles and folds.
                chord=sub(P[j],P[i])
                t=dot(chord,N[i])
                u=dot(chord,N[j])
                delta=tuple((u*y-t*x)/8 for x,y in zip(N[i],N[j]))
                amount=min(1.,min(.0035,.12*h,.12*g)/max(1e-12,sqrt(dot(delta,delta))))
                q=tuple(min(hi,max(lo,x+amount*y)) for x,y,(lo,hi) in zip(q,delta,bounds))
        for i,j,_ in sides:
            key=edge(i,j)
            if key in mid:continue
            mid[key]=at[geom]=len(P)
            P.append(q)
            n=mix(N[i],N[j])
            N.append(unit(n) if dot(n,n)>1e-9 else N[i])
            if uv is not None:uv.append(mix(uv[i],uv[j]))
    if not mid:return False
    for path in paths:
        extended=[path[0]]
        for (a,i),ref in zip(path,path[1:]):
            key=edge(P[i],P[ref[1]])
            if key in at:extended.append([a,at[key]])
            extended.append(ref)
        path[:]=extended
    for k,tris in parts.items():
        parts[k]=[piece for tri in tris for piece in split(tri,mid,P)]
    return True


def smooth(samples):
    # Filter a spatial normal field rather than index neighbours. This avoids
    # weighting a small bevel more heavily than a large painted door and
    # allows the highlight to continue across separately animated panels.
    grid=defaultdict(list)
    size=.185
    bins=defaultdict(list)
    def cell(p):
        return tuple(floor(x/size) for x in p)
    for P,N,parts in samples:
        for tris in parts.values():
            for i,j,k in tris:
                a,b,c=P[i],P[j],P[k]
                v=cross(sub(b,a),sub(c,a))
                area=sqrt(dot(v,v))
                if area<.000008:continue
                n=unit(mix(mix(N[i],N[j]),N[k],1/3))
                f=unit(v)
                if dot(n,f)<.82:continue
                q=mix(mix(a,b),c,1/3)
                v=unit(mix(n,f,.23))
                bins[tuple(floor(x/.035) for x in q)+tuple(round(x*6) for x in v)].append((*q,*v,area))
    # Integrate small facets first so the resolution of the original
    # triangulation cannot dominate the cost of the neighbourhood search.
    for values in bins.values():
        area=sum(t[-1] for t in values)
        p=tuple(sum(t[j]*t[-1] for t in values)/area for j in range(6))
        grid[cell(p[:3])].append((*p[:3],*unit(p[3:]),area))
    offsets=list(product((-1,0,1),repeat=3))
    for P,N,parts in samples:
        for i in sorted({i for tris in parts.values() for tri in tris for i in tri}):
            x,y,z=P[i]
            a,b,c=N[i]
            u,v,w=cell(P[i])
            # Bilateral orientation gate plus a thin tangent slab. Exclude
            # inward returns, recessed handle bowls and the opposite sill lip.
            X=Y=Z=weight=0.
            for du,dv,dw in offsets:
                for px,py,pz,nx,ny,nz,area in grid.get((u+du,v+dv,w+dw),()):
                    agree=nx*a+ny*b+nz*c
                    if agree<.87:continue
                    dx,dy,dz=px-x,py-y,pz-z
                    r2=dx*dx+dy*dy+dz*dz
                    if r2>=size*size:continue
                    h=dx*(a+nx)+dy*(b+ny)+dz*(c+nz)
                    if abs(h)>.037:continue
                    t=area*(1-r2/(size*size))**3*((agree-.87)/.13)**2*(1-(h/.037)**2)**2
                    X+=nx*t
                    Y+=ny*t
                    Z+=nz*t
                    weight+=t
            if weight>0:
                N[i]=unit(mix(N[i],unit((X,Y,Z)),.97*weight/(weight+.0008)))


def join_shading(P,N,tris):
    # A texture boundary on an otherwise smooth panel must not split the
    # clearcoat. Keep separate normals across real folds and panel returns.
    uses=defaultdict(list)
    for a,b,c in tris:
        f=unit(cross(sub(P[b],P[a]),sub(P[c],P[a])))
        for i,j in ((a,b),(b,c),(c,a)):
            if P[i]>P[j]:i,j=j,i
            uses[P[i],P[j]].append((i,j,f))
    links=defaultdict(set)
    for rows in uses.values():
        if len(rows)!=2:continue
        (i,j,f),(k,l,g)=rows
        # Decide at the original edge, before subdivision. A per-child
        # decision can make the highlight alternate along a long rolled lip.
        if dot(f,g)<.989 or min(dot(N[i],N[k]),dot(N[j],N[l]))<.94:continue
        for u,v in ((i,k),(j,l)):
            if u!=v:
                links[u].add(v)
                links[v].add(u)
    while links:
        group=set()
        todo=[next(iter(links))]
        while todo:
            i=todo.pop()
            if i not in group:
                group.add(i)
                todo.extend(links.pop(i))
        n=unit(tuple(sum(N[i][k] for i in sorted(group)) for k in range(3)))
        for i in group:N[i]=n


def ramp(x,lo,hi):
    t=max(0.,min(1.,(x-lo)/(hi-lo)))
    return t*t*(3-2*t)


def corner(p):
    x,y,z=p
    if abs(y)>1.94 and z<(.79 if y>0 else .65):
        return True
    cy=1.51 if y>0 else -1.45
    return abs(x)>.84 and hypot(y-cy,z-.337)<.635


def curve(x,profile):
    # Shape-preserving Hermite curve. Zero slope at each reversal.
    if x<=profile[0][0]:return profile[0][1]
    def slope(i):
        if not 0<i<len(profile)-1:return 0.
        a,b=profile[i-1]
        c,d=profile[i]
        e,f=profile[i+1]
        l,r=(d-b)/(c-a),(f-d)/(e-c)
        return 2*l*r/(l+r) if l*r>0 else 0.
    for i,((a,b),(c,d)) in enumerate(zip(profile,profile[1:])):
        if x<=c:
            t=(x-a)/(c-a)
            return b+(d-b)*t*t*(3-2*t)+(c-a)*t*(1-t)*((1-t)*slope(i)-t*slope(i+1))
    return profile[-1][1]


# Tangent headings around the two covers, estimated from cross sections of
# the closed mesh. These are reflection guides, not surveyed factory radii.
FRONT=((0,0),(.25,.125),(.61,.402),(.89,.69),(1.05,1.05),(1.18,1.235),(1.38,1.375))
REAR=((0,0),(.25,.06),(.56,.14),(.77,.265),(.875,.49),(.965,1.06),(1.10,1.31),(1.4,1.415))


def guided_normal(p,n):
    x,y,z=p
    rear=y>0
    sx=copysign(1.,x)
    sy=copysign(1.,y)
    x=abs(x)
    cy=1.51 if rear else -1.45
    r=hypot(y-cy,z-.337)
    if .34<r<.72 and x>.825 and sx*n[0]>.56:
        # A family of concentric sections follows the wheel opening. Keep
        # the narrow rolled band distinct from the shoulder above it.
        u,v=(y-cy)/r,(z-.337)/r
        rise=ramp(v,.08,1.0)
        lip=(.404-.028*rise if rear else .404-.032*rise)+.045
        flare=ramp(r,lip-.016,lip+.122)
        tang=.09*u+.016*sy
        vertical=-.075+.16*rise
        if rear:
            tang+=flare*(.037*u+.018)
            vertical+=flare*(.035+.13*rise)
        else:
            tang+=flare*(.08*u-.05)
            vertical+=flare*(.02+.36*rise**2)
        target=unit((sx,tang,vertical))
        weight=.72*ramp(x,.83,.925)*ramp(r,.70,.41)*ramp(dot(target,n),.74,.94)
        weight*=ramp(abs(y),2.18,1.88)
        n=unit(mix(n,target,weight))
    if abs(y)<1.94:return n
    # Use one continuous parameter through the corner, including where
    # the outer sheet turns from facing longitudinally to facing sideways.
    if rear:
        t=x+2.61-abs(y)
        angle=curve(t,REAR)
        h=z+.007*ramp(t,.7,1.12)
        pitch=curve(h,((.35,-.52),(.475,-.3),(.55,-.075),(.607,.049),
                       (.63,.19),(.658,.42),(.695,.54),(.75,.57)))
        top=.657+.095*ramp(x,.47,.59)
        weight=ramp(z,.315,.469)*ramp(z,top+.015,top-.012)*ramp(abs(y),2.02,2.38)
    else:
        t=x+2.53-abs(y)
        angle=curve(t,FRONT)
        h=z-.024*ramp(t,.24,1.17)
        pitch=curve(h,((.25,-.25),(.39,-.08),(.465,-.005),(.50,.055),
                       (.52,.153),(.544,.365),(.578,.56),(.604,.65)))
        top=.548+.08*ramp(x,.31,.50)
        weight=ramp(z,.365,.458)*ramp(z,top+.018,top-.024)*ramp(abs(y),1.94,2.22)
    target=(sx*sin(angle)*cos(pitch),sy*cos(angle)*cos(pitch),sin(pitch))
    return unit(mix(n,target,weight*ramp(dot(n,target),.56,.90)))


def fair_corners(d,a,P,N,uv,parts):
    paths=[path for *_,pair in d['asset']['extras']['EB2_runs'] for path in pair if path[0][0]==a]
    bounds=[(min(q),max(q)) for q in zip(*P)]
    for _ in range(3):
        if not refine(parts,P,N,uv,paths,bounds,local=True):break
    for i in {v for tris in parts.values() for tri in tris for v in tri}:
        if abs(P[i][1])>.72:N[i]=guided_normal(P[i],N[i])


def finish(d,buf,offset):
    def read(k,fmt):
        acc=d['accessors'][k]
        start=offset(acc)
        stride=4 if fmt=='<3I' else struct.calcsize(fmt)
        return list(struct.iter_unpack(fmt,buf[start:start+acc['count']*stride]))
    def write(k,values,fmt):
        acc=d['accessors'][k]
        start=len(buf)
        pack=struct.Struct(fmt).pack
        for row in values:buf.extend(pack(*row))
        acc.update(bufferView=len(d['bufferViews']),byteOffset=0,
                   count=len(values)*(3 if fmt=='<3I' else 1))
        d['bufferViews'].append(dict(buffer=0,byteOffset=start,byteLength=len(buf)-start,
                                     target=34963 if fmt=='<3I' else 34962))
        if fmt!='<3I':
            acc.update(min=list(map(min,zip(*values))),max=list(map(max,zip(*values))))
        else:
            acc.pop('min',None)
            acc.pop('max',None)
    sets=defaultdict(list)
    for m in d['meshes']:
        if m['name'] not in ('Object_29','Object_30','Hood','GT hood scoop','Body | towing eye access cover') and not m['name'].startswith(('Door skin and trim','OutsideHandle/')):
            continue
        for p in m['primitives']:
            if p['material']==25:sets[p['attributes']['POSITION']].append(p)
    samples=[]
    outputs=[]
    fascia={p['attributes']['POSITION'] for m in d['meshes']
            if m['name'] in ('Object_29','Body | towing eye access cover')
            for p in m['primitives'] if p['material']==25}
    for a,prims in sets.items():
        attrs=prims[0]['attributes']
        assert all(p['attributes']==attrs for p in prims)
        P=read(a,'<3f')
        N=read(attrs['NORMAL'],'<3f')
        uv=read(attrs['TEXCOORD_0'],'<2f') if 'TEXCOORD_0' in attrs else None
        parts={p['indices']:read(p['indices'],'<3I') for p in prims}
        paths=[path for *_,pair in d['asset']['extras']['EB2_runs'] for path in pair if path[0][0]==a]
        bounds=[(min(q),max(q)) for q in zip(*P)]
        for tris in parts.values():
            join_shading(P,N,tris)
        for _ in range(5):
            if not refine(parts,P,N,uv,paths,bounds):break
        samples.append((P,N,parts))
        outputs.append((attrs,uv))
    smooth(samples)
    for (P,N,parts),(attrs,uv) in zip(samples,outputs):
        a=attrs['POSITION']
        if a in fascia:
            fair_corners(d,a,P,N,uv,parts)
        write(attrs['POSITION'],P,'<3f')
        write(attrs['NORMAL'],N,'<3f')
        if uv is not None:write(attrs['TEXCOORD_0'],uv,'<2f')
        for k,tris in parts.items():write(k,tris,'<3I')
    d['buffers'][0]['byteLength']=len(buf)
    d['asset']['extras']['changes']+=', curved exterior paint and continuous reflection normals'
