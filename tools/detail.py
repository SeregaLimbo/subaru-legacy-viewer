"""Additional geometry for the Sketchfab Legacy, in original OBJ axes (+Z up)."""
import struct
from math import sin,cos,pi,sqrt
from collections import defaultdict


def refine(d,buf,offset,finish,names):
 def material(name,*args):
    i=len(names)
    names.append(name)
    d['materials'].append({})
    finish([i],*args)
    return i

 barrel=material('Inner rim','41454c',.55,.46)
 sidewall=material('Sidewall','202125',0,.78)
 rotor=material('Turned steel','878783',.65,.42)
 caliper=material('Cast caliper','b3aa99',.25,.48)
 seal=material('Seal','111315',0,.67)
 graphite=material('Satin graphite','303337',.24,.46)
 lens=material('Projector glass','152738',.48,.065)
 chrome=material('Polished edge','bec6cd',.78,.19)
 amber=material('Signal reflector','bb621b',.36,.27)
 cover=material('Clear polycarbonate','61727c',.02,.08,.14)
 windshield=material('Windshield','26343c',.08,.085,.36)
 badge=material('Badge enamel','0c2450',.38,.13)
 from engine import EngineBay
 bay=EngineBay(material,box_color=25)

 def append(key,item):
    d[key].append(item)
    return len(d[key])-1

 def data(values,scalar=False):
    start=len(buf)
    if scalar:
        buf.extend(struct.pack('<%dI'%len(values),*values))
    else:
        for v in values:buf.extend(struct.pack('<3f',*v))
    view=append('bufferViews',dict(buffer=0,byteOffset=start,byteLength=len(buf)-start,target=34963 if scalar else 34962))
    item=dict(bufferView=view,count=len(values),componentType=5125 if scalar else 5126,type='SCALAR' if scalar else 'VEC3')
    if not scalar:item.update(min=list(map(min,zip(*values))),max=list(map(max,zip(*values))))
    return append('accessors',item)

 def node(name,primitives):
    mesh=append('meshes',dict(name=name,primitives=primitives))
    d['nodes'][1]['children'].append(append('nodes',dict(mesh=mesh,name=name)))

 def parts(i):
  p=d['meshes'][i]['primitives'][0]
  a=d['accessors'][p['attributes']['POSITION']]
  pts=[tuple(round(c,4) for c in struct.unpack_from('<3f',buf,offset(a)+12*k)) for k in range(a['count'])]
  idx=d['accessors'][p['indices']]
  triangles=list(struct.iter_unpack('<3I',buf[offset(idx):offset(idx)+idx['count']*4]))
  roots={}
  def find(k):
     if k not in roots:roots[k]=k
     while k!=roots[k]:
         roots[k]=roots[roots[k]]
         k=roots[k]
     return k
  for t in triangles:
     for j in t[1:]:roots[find(pts[j])]=find(pts[t[0]])
  components={}
  for t in triangles:components.setdefault(find(pts[t[0]]),[]).append(t)
  for tris in sorted(components.values(),key=len,reverse=True):
     coords=list(zip(*(pts[k] for t in tris for k in t)))
     yield tris,tuple(map(min,coords))+tuple(map(max,coords)),pts

 # Relax noisy normals on continuous painted panels without crossing sharp folds.
 for i in (29,30):
    p=d['meshes'][i]['primitives'][0]
    a=d['accessors'][p['attributes']['NORMAL']]
    normals=[struct.unpack_from('<3f',buf,offset(a)+12*k) for k in range(a['count'])]
    adjacent=defaultdict(set)
    for tris,_,pts in parts(i):
        for tri in tris:
            for k in tri:
                adjacent[k].update(tri)
    for _ in range(3):
        result=normals.copy()
        for k,neighbors in adjacent.items():
            n=normals[k]
            close=[normals[j] for j in neighbors if sum(x*y for x,y in zip(n,normals[j]))>.965]
            if len(close)<3:continue
            vec=[.54*x+.46*sum(row)/len(close) for x,row in zip(n,zip(*close))]
            length=sqrt(sum(x*x for x in vec))
            result[k]=tuple(x/length for x in vec)
        normals=result
    for k,n in enumerate(normals):struct.pack_into('<3f',buf,offset(a)+12*k,*n)
    a.pop('min',None)
    a.pop('max',None)

 # Keep each original mesh and node, splitting primitives by connected island.
 d['nodes'][0]['matrix'][13]=.0254*.9
 contacts=[]
 for i in [14,16,18,25,27,30,31,32,33,35]:
    p=d['meshes'][i]['primitives'][0]
    groups=defaultdict(list)
    a=d['accessors'][p['attributes']['POSITION']]
    for j,(tris,box,pts) in enumerate(parts(i)):
        x,y,z,X,Y,Z=box
        mat=p['material']
        if i==30 and j==0:
            bay.panel=(tris,pts)
            node('Hood',[dict(p,indices=data([k for t in tris for k in t],True))])
            continue
        if i==25:
            # Retain the radiator scoop and fluid tanks, replace the solid cover
            # and the untextured battery with separate assemblies.
            if j in (0,16,23,24,55):continue
            if j in (1,18,26,38,48,58,70,71,72):mat=graphite
            if j in (54,17,53):mat=bay.tank
            if j==25:mat=bay.yellow
        if i==14 and j==0:mat=windshield
        if i==16 and Y< -1.9:mat=cover
        if i==18 and j in (8,9):mat=seal
        if i==18 and j in (18,19):mat=graphite
        if i==25 and min(abs(x),abs(X))>.68 and Z<.75 and abs(y)>1:
            mat=sidewall if abs(x-X)<.01 else rotor
        if i==31 and j>=4:mat=seal
        if i==35 and Y< -1.9:mat=amber
        if i in (27,31) and (i==27 or j<4) or i==25 and mat in (sidewall,rotor):
            # Rear wheels start 20 mm lower. Flatten only the last few mm of tread.
            bottom=10
            for k in {v for tri in tris for v in tri}:
                h=max(-.0254,pts[k][2]+(.02 if y>0 else 0)-.003)
                struct.pack_into('<f',buf,offset(a)+12*k+8,h)
                bottom=min(h,bottom)
            if i==31:contacts.append(bottom)
        for t in tris:
            group=mat
            if i==27 and max(abs(pts[k][0]) for k in t)<.894:group=barrel
            groups[group].extend(t)
    updated=[struct.unpack_from('<3f',buf,offset(a)+12*k) for k in range(a['count'])]
    a.update(min=list(map(min,zip(*updated))),max=list(map(max,zip(*updated))))
    d['meshes'][i]['primitives']=[dict(p,material=m,indices=data(idx,True)) for m,idx in groups.items()]
 assert len(contacts)==4 and all(abs(v+.0254)<1e-6 for v in contacts), contacts

 batches=defaultdict(list)
 def triangle(m,a,b,c):
    x,y,z=[u-v for u,v in zip(b,a)]
    u,v,w=[u-v for u,v in zip(c,a)]
    n=(y*w-z*v,z*u-x*w,x*v-y*u)
    length=sqrt(sum(k*k for k in n))
    if length<1e-11:return
    normal=tuple(k/length for k in n)
    batches[m].extend([(q,normal) for q in (a,b,c)])

 def quad(m,a,b,c,e):
    triangle(m,a,b,c)
    triangle(m,a,c,e)

 def box(m,c,size):
    pts=[tuple(v+r*(.5 if k&(1<<i) else -.5) for i,(v,r) in enumerate(zip(c,size))) for k in range(8)]
    for face in [(0,1,3,2),(4,6,7,5),(0,4,5,1),(3,7,6,2),(1,5,7,3),(0,2,6,4)]:
        quad(m,*(pts[k] for k in face))

 def ring(m,point,profile,start=0,end=2*pi,n=64):
    for k in range(n):
        a,b=[start+(end-start)*j/n for j in (k,k+1)]
        for p,q in zip(profile,profile[1:]):
            quad(m,point(*p,a),point(*p,b),point(*q,b),point(*q,a))

 def flush(name):
    primitives=[]
    for mat,pairs in batches.items():
        vs,ns=zip(*pairs)
        primitives.append(dict(material=mat,attributes=dict(POSITION=data(vs),NORMAL=data(ns)),indices=data(list(range(len(vs))),True)))
    node(name,primitives)
    batches.clear()

 for sign in (-1,1):
    for cy in (-1.45,1.51):
        def wheel(x,r,t):return (sign*x,cy+r*cos(t),.337+r*sin(t))
        ring(rotor,wheel,[(.864,.072),(.864,.188),(.85,.188)])
        for r in (.105,.138,.152,.173,.181):
            ring(barrel,wheel,[(.865,r),(.865,r+.0012)])
        ring(barrel,wheel,[(.873,0),(.873,.081),(.866,.086)])
        ring(caliper,wheel,[(.831,.205),(.876,.205),(.889,.192),(.889,.128),(.876,.12),(.834,.12)],-.43,.43,18)
        ring(graphite,wheel,[(.89,.157),(.89,.165)],-.30,.30,14)
        ring(chrome,wheel,[(.947,.257),(.948,.261),(.946,.265)])
        for r in (.286,.295,.324):
            ring(sidewall,wheel,[(.949,r),(.950,r+.002),(.949,r+.004)])
        # Matte wheelhouse liner, behind the tread.
        ring(seal,wheel,[(.66,.319),(.66,.394),(.90,.394)],-.32,pi+.32)
        flush('Brake and liner %s %s'%(sign,cy))

    def lamp(depth,r,t):return (sign*(.673+r*cos(t)),-depth,.675+r*sin(t))
    ring(seal,lamp,[(2.198,.054),(2.204,.047),(2.204,.031)])
    ring(chrome,lamp,[(2.204,.044),(2.209,.042),(2.209,.037)])
    ring(lens,lamp,[(2.21,.037),(2.219,.027),(2.224,.014),(2.225,0)])
    ring(chrome,lamp,[(2.213,.034),(2.213,.035)])
    flush('Projector %s'%sign)

 # Recessed grille and lower intake fins
 for k in range(-23,24):
    box(graphite,(k*.015,-2.337,.642),(.003,.018,.126))
 for k in range(8):
    box(graphite,(0,-2.339,.585+k*.016),(.692,.016,.003))
 for k in range(-10,11):
    box(seal,(k*.032,-2.401,.314),(.004,.012,.065))
 def emblem(depth,r,t):return (.054*r*cos(t),-depth,.633+.027*r*sin(t))
 ring(chrome,emblem,[(2.469,1.05),(2.474,1.),(2.475,.92)])
 ring(badge,emblem,[(2.475,.92),(2.478,0)])
 for x,z,r in [(-.019,.005,.017),(-.012,-.010,.007),(.006,-.005,.006),(.019,.007,.007),(.023,-.012,.006),(.035,.001,.006)]:
    center=(x,-2.479,.633+z)
    def star(k):
        f=r*(.23 if k%2 else 1)
        return (x+cos(k*pi/4)*f,-2.479,.633+z+sin(k*pi/4)*f*.56)
    for k in range(8): triangle(chrome,center,star(k),star(k+1))
 flush('Grille inserts')
 import wheels
 wheels.refine_wheels(d,buf,offset,material,box,quad,triangle,ring,flush,batches)
 import optics
 optics.refine_optics(d,buf,offset,material,box,quad,triangle,ring,flush,batches)
 import cabin
 cabin.refine_cabin(d,buf,offset,material,box,quad,triangle,ring,flush,batches)
 import panels
 panels.refine_panels(d,buf,offset,material,box,quad,triangle,ring,flush,batches)
 bay.build(box,quad,triangle,flush,batches)
 hood=next(n for n,v in enumerate(d['nodes']) if v['name']=='Hood')
 liner=d['nodes'][1]['children'].pop()
 assert d['nodes'][liner]['name']=='Hood lining'
 d['nodes'][hood]['children']=[liner]
 d['buffers'][0]['byteLength']=len(buf)
