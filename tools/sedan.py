"""Rebuild the original stand-in. Python 3, no dependencies."""
from math import *
from pathlib import Path
import struct, json

buf = bytearray()
doc = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])],
           nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[])


def add(key, obj):
    doc[key].append(obj)
    return len(doc[key])-1


def material(name, color, metal, rough, glow=0):
    return add("materials", dict(name=name, doubleSided=True,
        emissiveFactor=[c*glow for c in color],
        pbrMetallicRoughness=dict(baseColorFactor=[*color,1],
                                 metallicFactor=metal, roughnessFactor=rough)))


paint = material("Midnight mica", [.014,.054,.17], .62,.25)
glass = material("Tint", [.019,.037,.048], .42,.14)
black = material("Trim", [.006]*3, .1,.52)
rubber = material("Rubber", [.017]*3, 0,.78)
alloy = material("Alloy", [.56,.61,.67], .76,.24)
lamp = material("Lens", [.65,.8,.93], .45,.17,.22)
red = material("Tail", [.55,.008,.014], .35,.19,.3)
amber = material("Indicator", [1,.28,.01], .2,.3)


def node(name, parent=0):
    i = add("nodes",dict(name=name))
    if i:
        doc["nodes"][parent].setdefault("children",[]).append(i)
    return i


node("Touring sedan")


def data(rows, index=False):
    view = add("bufferViews",dict(buffer=0,byteOffset=len(buf),byteLength=len(rows)*(4 if index else 12)))
    if index:
        buf.extend(struct.pack("<%dI"%len(rows), *rows))
    else:
        for p in rows:
            buf.extend(struct.pack("<3f", *p))
    return add("accessors",dict(bufferView=view,count=len(rows),componentType=5125 if index else 5126,
        type="SCALAR" if index else "VEC3",
        **({} if index else dict(min=list(map(min,zip(*rows))),max=list(map(max,zip(*rows)))))))


def sub(a,b):
    return [x-y for x,y in zip(a,b)]


def grid(parent, mat, rows):
    w = len(rows[0])
    pts = sum(rows,[])
    normals = [[0.,0.,0.] for p in pts]
    ids = []
    for i in range(len(pts)-w):
        if i%w == w-1:
            continue
        for a,b,c in [(i,i+1,i+w),(i+w,i+1,i+w+1)]:
            x,y,z = sub(pts[b],pts[a])
            u,v,t = sub(pts[c],pts[a])
            n = [y*t-z*v,z*u-x*t,x*v-y*u]
            if hypot(*n)<1e-12:
                continue
            ids.extend([a,b,c])
            for j in (a,b,c):
                for k in range(3):
                    normals[j][k]+=n[k]
    normals = [[v/hypot(*p) for v in p] if any(p) else [0,1,0] for p in normals]
    obj = doc["nodes"][parent]
    if "mesh" not in obj:
        obj["mesh"] = add("meshes",dict(primitives=[]))
    doc["meshes"][obj["mesh"]]["primitives"].append(dict(material=mat,indices=data(ids,True),
        attributes=dict(POSITION=data(pts),NORMAL=data(normals))))


def oval(parent,mat,x,y,z,a,b,c,rot=0):
    def point(t,p):
        u,v = b*sin(p),c*cos(p)*sin(t)
        return (x+a*cos(p)*cos(t),y+u*cos(rot)-v*sin(rot),z+u*sin(rot)+v*cos(rot))
    grid(parent,mat,[[point(i*pi/12,j*pi/12) for i in range(25)] for j in range(-6,7)])


def lerp(table,z):
    for (a,*p),(b,*q) in zip(table,table[1:]):
        if z<=b:
            return [x+(y-x)*(z-a)/(b-a) for x,y in zip(p,q)]
    return table[-1][1:]


# Longitudinal stations: half width and belt height
body = node("Body")
shape = [(-2.31,.69,.89),(-2.26,.79,.92),(-2.1,.85,.94),(-1.5,.87,.94),
         (0,.86,.87),(1.4,.87,.82),(2,.84,.76),(2.22,.78,.72),(2.31,.63,.69)]
stations = sorted(set([r[0] for r in shape]+[i/100 for i in range(-230,231)]))
for s in (-1,1):
    for lo,hi,name in [(-2.31,-1.06,"Quarter"),(-1.06,-.18,"Rear door"),(-.18,.92,"Front door"),(.92,2.31,"Fender")]:
        rows=[]
        for z in stations:
            if not lo<=z<=hi:
                continue
            w,h=lerp(shape,z)
            d=abs(abs(z)-1.335)
            bottom=.326+sqrt(.352**2-d*d) if d<.352 else .155
            edge=.007 if z in (lo,hi) and abs(z)<2 else 0
            rows.append([(s*(w+dx-edge),bottom+(h-bottom)*t,z) for t,dx in
                         [(0,-.024),(.07,0),(.61,.009),(.86,.012),(.94,0),(1,-.064)]])
        grid(node(name+str(s)),paint,rows)
        if "door" in name:
            z=lo+.18
            w,h=lerp(shape,z)
            oval(body,alloy,s*(w+.014),h-.118,z,.019,.016,.083)
    oval(node("Mirror"+str(s)),black,s*.86,.934,.73,.11,.026,.046)
    oval(body,paint,s*.964,.98,.71,.119,.068,.084)
    oval(body,glass,s*.964,.98,.668,.104,.055,.05)
    for z in (-1.335,1.335):
        wheel=node("Wheel %s %s"%(s,z))
        def lathe(mat,profile):
            grid(wheel,mat,[[(s*x,.326+r*cos(i*pi/32),z+r*sin(i*pi/32)) for i in range(65)] for x,r in profile])
        lathe(rubber,[(.66,.214),(.66,.294),(.675,.32),(.69,.326),(.825,.326),(.85,.315),(.86,.29),(.863,.214)])
        lathe(alloy,[(.68,.22),(.863,.22),(.865,.205),(.845,.201),(.72,.201)])
        lathe(black,[(.81,0),(.81,.2)])
        lathe(alloy,[(.872,0),(.872,.048),(.84,.055)])
        for i in range(10):
            t=i*pi/5
            oval(wheel,alloy,s*.853,.326+.12*cos(t),z+.12*sin(t),.016,.103,.015,t+.095)
        lathe(black,[(.64,0),(.64,.318)])
        for i in range(5):
            t=i*2*pi/5
            oval(wheel,black,s*.874,.326+.033*cos(t),z+.033*sin(t),.004,.006,.006)

for lo,hi,name in [(-2.31,-1.54,"Trunk"),(-1.54,.99,"Belt"),(.99,2.31,"Hood")]:
    grid(node(name),paint,[[(u*(w-.064),h+.053*(1-u*u),z) for u in [i/10 for i in range(-10,11)]]
          for z in stations if lo<=z<=hi for w,h in [lerp(shape,z)]])
for s in (-1,1):
    h=.69 if s>0 else .89
    w=.63 if s>0 else .69
    grid(body,paint,[[(u*(w+dx),y+rise*(1-u*u),s*2.31) for u in [j/10 for j in range(-10,11)]] for dx,y,rise in
                     [(-.024,.155,0),(.005,.22,0),(.009,h-.09,0),(-.064,h,.053)]])
    for side in (-1,1):
        for mat,dx in [(black,0),(alloy if s>0 else red,.007)]:
            grid(body,mat,[[(side*x,y+v,s*(z+dx)) for v in (-b+dx,b-dx)] for x,y,z,b in
                 [(.32,h-.096,2.317,.049),(.55,h-.08,2.329,.078),(.656,h-.065,2.323,.073),(.795,h-.047,2.248,.064),(.855,h-.023,2.105,.016)]])
        if s>0:
            for x,r in [(.435,.045),(.574,.061)]:
                oval(body,black,side*x,.611,2.336,r,r,.009)
                oval(body,lamp,side*x,.611,2.344,r*.79,r*.79,.01)
                oval(body,glass,side*x,.611,2.352,r*.55,r*.55,.009)
            oval(body,amber,side*.716,.645,2.296,.024,.036,.022)
            oval(body,black,side*.505,.309,2.31,.103,.067,.017)
            oval(body,lamp,side*.505,.309,2.326,.048,.048,.009)
    oval(body,black,0,.32,s*2.31,.367,.082,.016)
oval(body,alloy,0,.605,2.312,.349,.112,.018)
oval(body,black,0,.605,2.318,.334,.101,.019)
for i in range(-2,3):
    oval(body,rubber,0,.605+.031*i,2.336,.303-.031*abs(i),.006,.005)
oval(body,alloy,0,.605,2.338,.072,.036,.009)
oval(body,paint,0,.605,2.343,.066,.03,.008)

cab=node("Cabin")
roof=[(-1.54,.74,1),(-1.34,.69,1.108),(-.79,.616,1.375),(-.61,.607,1.41),
      (-.2,.606,1.426),(.127,.62,1.402),(.22,.634,1.376),(.99,.757,.91)]
for i,mat in enumerate([paint,glass,paint,paint,paint,paint,glass]):
    grid(cab,mat,[[(u*w,h+.041*(1-u*u),z) for u in [j/12 for j in range(-12,13)]]
                  for z,w,h in roof[i:i+2]])
for s in (-1,1):
    for lo,hi,mat in [(-1.54,-1.22,paint),(-1.22,-.244,glass),(-.244,-.16,black),(-.16,.888,glass),(.888,.99,paint)]:
        rows=[]
        for z in sorted(set([lo,hi]+[v[0] for v in roof if lo<v[0]<hi])):
            w,h=lerp(roof,z)
            b,y=lerp(shape,z)
            rows.append([(s*(b-.064+(w-b+.064)*u),y+(h-y)*u,z) for u in (0,.08,.91,1)])
        for j,m in enumerate([alloy,mat,paint]):
            grid(cab,m,[r[j:j+2] for r in rows])

doc["buffers"]=[dict(byteLength=len(buf))]
meta=json.dumps(doc,separators=(',',':')).encode()
meta+=b' '*(-len(meta)%4)
pack=struct.pack
(Path(__file__).resolve().parents[1]/"assets/sedan.glb").write_bytes(
    pack("<4sIIII",b"glTF",2,28+len(meta)+len(buf),len(meta),0x4e4f534a)+meta+
    pack("<I4s",len(buf),b"BIN\0")+buf)
