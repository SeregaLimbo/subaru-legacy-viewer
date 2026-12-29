"""GT hood aperture, faired inlet and under-hood intercooler duct in donor axes."""
import struct
from math import sqrt

HALF=.176
FRONT=-1.695
BACK=-1.475


def unit(v):
    r=sqrt(sum(k*k for k in v))
    assert r>1e-10
    return tuple(k/r for k in v)


def cut(d,buf,offset,data):
    # Clip only the detached hood, after polishing its shared normal stream.
    p=next(m for m in d['meshes'] if m['name']=='Hood')['primitives'][0]
    def read(index,fmt):
        a=d['accessors'][index]
        return [struct.unpack_from(fmt,buf,offset(a)+struct.calcsize(fmt)*k) for k in range(a['count'])]
    pos=read(p['attributes']['POSITION'],'<3f')
    normals=read(p['attributes']['NORMAL'],'<3f')
    faces=read(p['indices'],'<I')
    vertices={}
    indices=[]

    def append(poly):
        for j in range(1,len(poly)-1):
            tri=(poly[0],poly[j],poly[j+1])
            if len({tuple(round(k,7) for k in v[:3]) for v in tri})!=3:
                continue
            for v in tri:
                key=v[:3]+unit(v[3:])
                indices.append(vertices.setdefault(key,len(vertices)))

    for j in range(0,len(faces),3):
        poly=[pos[k]+normals[k] for k, in faces[j:j+3]]
        if (min(abs(v[0]) for v in poly)>HALF and
                (min(v[0] for v in poly)>0 or max(v[0] for v in poly)<0)) or (
                max(v[1] for v in poly)<FRONT or min(v[1] for v in poly)>BACK):
            append(poly)
            continue
        for axis,bound,s in [(0,-HALF,1),(0,HALF,-1),(1,FRONT,1),(1,BACK,-1)]:
            keep,inside=[],[]
            for a,b in zip(poly[-1:]+poly[:-1],poly):
                u=(a[axis]-bound)*s
                v=(b[axis]-bound)*s
                if (u<0)!=(v<0):
                    t=u/(u-v)
                    edge=tuple(i+t*(k-i) for i,k in zip(a,b))
                    keep.append(edge)
                    inside.append(edge)
                (keep if v<0 else inside).append(b)
            append(keep)
            poly=inside
            if len(poly)<3: break
    p['attributes']={'POSITION':data([v[:3] for v in vertices]),'NORMAL':data([v[3:] for v in vertices])}
    p['indices']=data(indices,True)


def build(skin,paint,plastic,rubber,steel,quad,box,tube,cyl,batches):
    # Cross sections roll down to the actual hood surface. Centerline rise
    # falls gently toward the windscreen. The leading lip is open underneath.
    sections=29
    across=64
    rows=[]
    for j in range(sections):
        t=j/(sections-1)
        w=.302-.068*t
        row=[]
        for i in range(across+1):
            u=i*2/across-1
            x=w*u
            y=-1.902+.557*t+.045*u*u*(1-t)
            edge=max(0,(abs(u)-.69)/.31)
            arch=1-edge**2*(3-2*edge)
            height=.067*(1-.09*u*u)*(1-t)**1.55*arch
            z=skin(x,y,-.004)[2]+height+.001
            row.append((x,y,z))
        rows.append(row)
    samples={}
    def point(j,i):
        if (j,i) not in samples:
            a,b=rows[j][max(0,i-1)],rows[j][min(across,i+1)]
            c,e=rows[max(0,j-1)][i],rows[min(sections-1,j+1)][i]
            x,y,z=(k-v for k,v in zip(b,a))
            u,v,w=(k-t for k,t in zip(e,c))
            samples[j,i]=rows[j][i],unit((y*w-z*v,z*u-x*w,x*v-y*u))
        return samples[j,i]

    for j in range(1,sections):
        for i in range(1,across+1):
            a,b,c,e=point(j-1,i-1),point(j-1,i),point(j,i),point(j,i-1)
            batches[paint].extend((a,b,c,a,c,e))
    lip=rows[0]
    tube(paint,lip,.0045,10)
    for edge in (0,-1):
        tube(rubber,[row[edge] for row in rows],.0018,8)
    base=[]
    roof=[]
    for i,(x,y,z) in enumerate(lip):
        base.append(skin(x,y+.008,-.006))
        roof.append((x,y+.004,z-.005))
    for i in range(across):
        if 6<=i<across-6:
            # Mouth lining and upper return. Leave the intake clear.
            a,b=roof[i:i+2]
            quad(plastic,a,b,(b[0],b[1]+.045,b[2]-.001),(a[0],a[1]+.045,a[2]-.001))
        else:
            quad(paint,base[i],base[i+1],lip[i+1],lip[i])
    tube(rubber,base[5:-5],.003,8)
    for i in (7,19,32,45,57):
        x,y,z=base[i]
        h=roof[i][2]-z
        box(plastic,(x,y+.016,z+h*.5),(.006,.035,h+.003))
    for i in (6,58):
        x,y,z=base[i]
        quad(plastic,(x,y,z),roof[i],(x*.77,FRONT,.965),skin(x*.77,FRONT,-.004))

    # Inner transition from the hood cutout to the sealing boot on the core.
    # Do not cap the duct. Both the throat and the outlet are open.
    top=[(-HALF,FRONT),(HALF,FRONT),(HALF,BACK),(-HALF,BACK)]
    foot=[(-.18,-1.494),(.18,-1.494),(.18,-1.3),(-.18,-1.3)]
    def perimeter(rect):
        return [(a[0]+(b[0]-a[0])*i/12,a[1]+(b[1]-a[1])*i/12)
                for a,b in zip(rect,rect[1:]+rect[:1]) for i in range(12)]
    rim=perimeter(top)
    boot=perimeter(foot)
    rings=[[skin(x,y,-.005) for x,y in rim],
           [skin(x,y,.012) for x,y in rim],
           [(x,y,.944) for x,y in boot],
           [(x,y,.932) for x,y in boot]]
    for j,(a,b) in enumerate(zip(rings,rings[1:])):
        for i in range(len(rim)):
            quad(plastic if j!=2 else rubber,a[i-1],a[i],b[i],b[i-1])
    for j in (0,1,2,3):
        tube(plastic if j==0 else rubber,rings[j]+[rings[j][0]],.0035 if j<2 else .005,8)
    for s in (-1,1):
        for y in (-1.63,-1.535):
            x=s*.19
            z=skin(x,y,.018)[2]
            box(plastic,(x,y,z),(.032,.032,.011))
            cyl(steel,(x,y,z-.007),.006,.006,n=6)
