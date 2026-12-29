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

 import chassis
 chassis.strip(d,parts,data)
 # Preserve stationary jambs and pillar trim before changing the index streams.
 body_vertices = {i:{k for j,(tris,_,_) in enumerate(parts(i)) if j==island for t in tris for k in t}
                  for i,island in ((19,0),(29,1))}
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
            if j in (0,16,23,24,25,48,54,55):continue
            if j in (1,18,26,38,58,70,71,72):mat=graphite
            if j in (17,53):mat=bay.tank
        if i==14 and j in (6,5,4,3):
            node('Window/'+str((6,5,4,3).index(j)),[dict(p,indices=data([k for t in tris for k in t],True))])
            continue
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
    for face in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(3,2,6,7),(1,3,7,5),(0,4,6,2)]:
        quad(m,*(pts[k] for k in face))

 def ring(m,point,profile,start=0,end=2*pi,n=64):
    for k in range(n):
        a,b=[start+(end-start)*j/n for j in (k,k+1)]
        for p,q in zip(profile,profile[1:]):
            quad(m,point(*p,a),point(*p,b),point(*q,b),point(*q,a))

 def flush(name):
    primitives=[]
    for mat,pairs in batches.items():
        # Share identical corners while preserving sharp edges and seams.
        unique={}
        indices=[unique.setdefault(pair,len(unique)) for pair in pairs]
        vs,ns=zip(*unique)
        primitives.append(dict(material=mat,attributes=dict(POSITION=data(vs),NORMAL=data(ns)),indices=data(indices,True)))
    node(name,primitives)
    batches.clear()

 for sign in (-1,1):
    for cy in (-1.45,1.51):
        def wheel(x,r,t):return (sign*x,cy+r*cos(t),.337+r*sin(t))
        ring(chrome,wheel,[(.942,.255),(.943,.256),(.942,.258)],n=240)
        for r in (.286,.295,.324):
            ring(sidewall,wheel,[(.949,r),(.950,r+.002),(.949,r+.004)])
        # Wheelhouse pressings and liners are fitted separately in unibody.py.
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
 cabin.right_hand_drive(d,buf,offset,parts)
 # Split complete driver islands before surface remapping changes the index streams.
 for idx,islands in [(12,(57,58)),(19,(6,13,15,18)),(21,(1,3))]:
    primitive,=d['meshes'][idx]['primitives']
    seat,rest=[],[]
    for i,(tris,bounds,pts) in enumerate(parts(idx)):
        (seat if i in islands else rest).extend(k for t in tris for k in t)
    assert seat and rest
    node('Seat/'+str(idx),[dict(primitive,indices=data(seat,True))])
    primitive['indices']=data(rest,True)
 cabin.refine_cabin(d,buf,offset,material,box,quad,triangle,ring,flush,batches)
 import cockpit
 cockpit.build(d,material,box,quad,triangle,ring,flush)
 import panels
 panels.refine_panels(d,buf,offset,material,box,quad,triangle,ring,flush,batches)
 import doors
 doors.build(body_vertices,d,buf,offset,data,node,material,box,quad,triangle,ring,flush)
 import trunk
 trunk.build(d,buf,offset,data,node,material,box,quad,triangle,ring,flush)
 import scoop
 scoop.cut(d,buf,offset,data)
 bay.build(box,quad,triangle,flush,batches)
 hood=next(n for n,v in enumerate(d['nodes']) if v['name']=='Hood')
 liner=d['nodes'][1]['children'].pop()
 assert d['nodes'][liner]['name']=='Hood lining'
 duct=d['nodes'][1]['children'].pop()
 assert d['nodes'][duct]['name']=='GT hood scoop'
 d['nodes'][hood]['children']=[liner,duct]
 # Keep the power unit and body separate for the engine inspection mode.
 from ej import assemble, Model
 model=Model(d,buf)
 import brakes
 gear=chassis.build(d,material,quad,triangle,ring,flush,batches)
 brakes.wheels(model,gear)
 chassis.organize(d,gear)
 from ej_cooling import radiator
 radiator(model,model.node(0,'EJ.Radiator',(0,-2.208,.49),scale=(1/900,)*3))
 d['nodes'][1]['name']='BL5.Body'
 motor=model.node(0,'EJ.Assembly',(0,-1.69,.497),scale=(1/900,)*3)
 assemble(model,motor)
 # Original bay additions are in donor coordinates. Preserve their world
 # position after reparenting to the moving, millimetre-scale assembly.
 dress=model.node(motor,'EJ.Dressing',(0,1521,-447.3),scale=(900,)*3)
 attached=[]
 for k in d['nodes'][1]['children']:
    label=d['nodes'][k]['name']
    if label.startswith(('GT | ','Drive | ')) and label!='GT | Air cleaner and inlet':
        attached.append(k)
 d['nodes'][dress]['children']=attached
 d['nodes'][1]['children']=[k for k in d['nodes'][1]['children'] if k not in attached]
 import unibody
 # The Sculta exporter appends its own materials directly to the document.
 names.extend(m['name'] for m in d['materials'][len(names):])
 unibody.build(d,buf,offset,material,quad,triangle,ring,flush,batches)
 import shutlines,body_fit,panel_sections
 shutlines.fit(d,buf,offset)
 body_fit.fit(d,buf,offset)
 shutlines.rear_fit(d,buf,offset)
 panel_sections.fit(d,buf,offset)
 # Recess the LH inner apron beside the battery. Preserve the exterior lip
 # and all split copies of each corner in the donor stamping.
 pos=d['accessors'][d['meshes'][29]['primitives'][0]['attributes']['POSITION']]
 bends={(612,-2042,789):(.682,-2.085),(602,-2045,389):(.682,-2.085),
        (543,-1837,663):(.543,-1.795,.576),(742,-1837,663):(.742,-1.795,.576),
        (508,-1834,654):(.508,-1.795,.576),(469,-1826,633):(.469,-1.795,.576),
        (463,-1822,621):(.463,-1.795,.576)}
 found=set()
 for i in range(pos['count']):
    at=offset(pos)+12*i
    key=tuple(round(q*1000) for q in struct.unpack_from('<3f',buf,at))
    if key in bends:
        struct.pack_into('<%df'%len(bends[key]),buf,at,*bends[key])
        found.add(key)
 assert found==set(bends),found
 optics.finish_lenses(d,buf,offset,material,quad,triangle,ring,flush)
 # Keep the four brake assemblies independent of their removable wheels.
 import alloy
 alloy.build(material,quad,triangle,ring,batches)
 flush('Wheel | cast five spoke')
 part=d['nodes'][1]['children'].pop()
 assert part==len(d['nodes'])-1
 d['nodes'].pop()
 d['meshes'][27]=d['meshes'].pop()
 d['nodes'][1]['children'].remove(29)
 for i,wheel in enumerate([n for n in d['nodes'] if n['name'].endswith(' tire and cap')]):
    child=29 if not i else len(d['nodes'])
    if i:d['nodes'].append({})
    d['nodes'][child]=dict(name='Wheel | alloy '+wheel['name'].split(' tire')[0],mesh=27)
    wheel.setdefault('children',[]).append(child)
 d['buffers'][0]['byteLength']=len(buf)
