"Split the donor at its panel seams. Local axes are X out, Y aft, Z up."
from collections import defaultdict
import struct
from math import sin, cos, tau, hypot
import hardware


def islands(tris):
    # Keep UV/hard-normal seams: welding positions would fuse the door to its jamb.
    parents = {}
    def root(k):
        parents.setdefault(k, k)
        while parents[k] != k:
            parents[k] = parents[parents[k]]
            k = parents[k]
        return k
    for a,b,c in tris:
        parents[root(b)] = parents[root(c)] = root(a)
    groups = defaultdict(list)
    for t in tris:
        groups[root(t[0])].append(t)
    return groups.values()


def corner(mesh, group, pts):
    coords = list(zip(*(pts[k] for t in group for k in t)))
    x,y,z = map(min,coords)
    X,Y,Z = map(max,coords)
    if x*X <= 0 or min(abs(x),abs(X)) < .779 or y < -.938 or Y > 1.340 or z < .2775 or Z > 1.155:
        return None
    if y < .1 and Y > .5:
        return None
    first = min(min(t) for t in group)
    if mesh == 29:
        if Z > 1.064 or first in (3792,3775,3302,3231) or first >= 8474 or Z < .279:
            return None
        # The two lips of the centre shut line overlap in Y.
        if 6446 <= first < 7341 and Y < .5:
            return int(x>0)
        if 7341 <= first < 8474:
            return 2+int(x>0)
    if mesh == 20 and first < 3339 and y < 0:
        return None
    if mesh in (18,19) and (y < -.893 or Z > 1.07):
        return None
    if mesh == 25 and z < .4:
        return None
    return int(x>0) + 2*int((y+Y)/2 > .28)


def build(body_vertices,d,buf,offset,data,node,material,box,quad,triangle,ring,flush):
    nodes = d['nodes']
    children = nodes[1]['children']
    leaves = [[] for _ in range(4)]
    shells = [[] for _ in range(4)]
    handles = defaultdict(list)
    def read(index, fmt):
        a = d['accessors'][index]
        start = offset(a)
        return list(struct.iter_unpack(fmt,buf[start:start+a['count']*(4 if fmt=='<3I' else 12)]))

    for i,mesh in enumerate(d['meshes']):
        if i not in (12,15,17,18,19,20,25,26,29,30,37) and mesh['name']!='Mirror indicator light guides':
            continue
        fixed = []
        for p in mesh['primitives']:
            pts = read(p['attributes']['POSITION'],'<3f')
            bins = defaultdict(list)
            for group in islands(read(p['indices'],'<3I')):
                key = None if group[0][0] in body_vertices.get(i,()) else corner(i,group,pts)
                if key is not None:
                    # Pull levers only. The handle cups and the lock cylinders stay on the skin.
                    first = min(min(t) for t in group)
                    if i==29 and first==(6946,6405,8256,7684)[key]:
                        key = ('OutsideHandle',key)
                    elif i==12:
                        base = (4361,4218,3928,4073)[key]
                        if base <= first <= base+36:
                            key = ('InsideHandle',key)
                bins[key].extend(k for t in group for k in t)
            if len(bins)==1 and None in bins:
                fixed.append(p)
                continue
            for key,indices in bins.items():
                target = handles[key] if isinstance(key,tuple) else fixed if key is None else shells[key]
                target.append(dict(p,indices=data(indices,True)))
        if fixed:
            mesh['primitives'] = fixed
        else:
            assert mesh['name']=='Mirror indicator light guides'
            # Reuse the existing guide node for the driver's side.
            mesh['primitives'] = [shells[0].pop()]
            leaves[0].append(next(k for k in children if nodes[k].get('mesh')==i))

    for k in children:
        name = nodes[k]['name']
        if name.startswith('Window/'):
            leaves[int(name[-1])].append(k)
        if name.startswith(('Cockpit | Switch housing','Cockpit | Door panels','Control/Window','Control/Lock','Display/Lock')):
            prim = d['meshes'][nodes[k]['mesh']]['primitives'][0]
            x = d['accessors'][prim['attributes']['POSITION']]['max'][0]
            leaves[int(x>0)].append(k)
    add = fittings(material,box,quad,triangle,ring,flush)
    for i in range(4):
        node('Door skin and trim '+str(i),shells[i])
        leaves[i].append(children[-1])
        for kind,count in [('OutsideHandle',60),('InsideHandle',38)]:
            parts = handles[kind,i]
            assert sum(d['accessors'][p['indices']]['count'] for p in parts)==3*count,(kind,i)
            node(f'{kind}/{i}',parts)
            leaves[i].append(children[-1])
        add(i,leaves[i],children)
        for k in leaves[i]:
            children.remove(k)
        children.append(len(nodes))
        nodes.append(dict(name='Door/'+str(i),children=leaves[i]))


def fittings(material,box,quad,triangle,ring,flush):
    rubber = material('EPDM | compression bulbs','131519',0,.76)
    felt = material('Flocked pocket','222429',0,.95)
    pad = material('Soft touch | grained charcoal','34363c',0,.59)
    edge = material('Smoked satin alloy','727980',.61,.33)
    metal = material('Door | zinc plated','afb5ba',.71,.26)
    thread = material('Door | contrast seam','95918a',0,.71)
    grille = material('Audio | mesh','383c40',.21,.43)
    hole = material('Audio | acoustic backing','090b0e',0,.89)
    red = material('Door | prismatic reflector','b41412',.22,.19)
    white = material('Door | courtesy lens','dedbd2',.13,.25)
    warm = material('Door | filament','fff1d2',0,.26,1,None,.95)
    ruby = material('Door | illuminated prism','ff2615',0,.27,1,None,.84)
    paint = 25

    def add(i,leaf,children):
        s = 1 if i%2 else -1
        rear = i>=2
        def p(x,y,z):
            return s*x*.001,y*.001,z*.001
        def block(m,x,y,z,a,b,c):
            box(m,p(x,y,z),(a*.001,b*.001,c*.001))
        def cad(m,name,x,y,z,k=1,axis=1,angle=0):
            scale = (k,)*3 if isinstance(k,(int,float)) else k
            hardware.fit(triangle,m,name,p(x,y,z),tuple(t*.001 for t in scale),angle,axis)
        def tube(m,r,path,n=8):
            # Sweep a round section along the shut line in the YZ plane.
            last = None
            for j,(x,y,z) in enumerate(path):
                a,b = path[max(0,j-1)],path[min(j+1,len(path)-1)]
                dy,dz = b[1]-a[1],b[2]-a[2]
                length = hypot(dy,dz) or 1
                row=[p(x+r*cos(tau*k/n),y+r*sin(tau*k/n)*dz/length,z-r*sin(tau*k/n)*dy/length) for k in range(n)]
                if last:
                    for k in range(n):
                        quad(m,last[k-1],last[k],row[k],row[k-1])
                last=row
        def moving(label):
            flush('Door '+str(i)+' | '+label)
            leaf.append(children[-1])

        # Two-piece hinges, fixed mounting plates, knuckles and headed pins.
        x,h = (910,317) if rear else (906,-860)
        for z in (455,794):
            cad(paint,'door_leaf',x-39,h-37,z)
            for dz in (-23,23):
                cad(metal,'bolt',x-39,h-34,z+dz,8)
            cad(metal,'door_pin',x,h,z,1,2)
            for dz in (-21,21):
                block(paint,x-18,h-17,z+dz,38,38,15)
                ring(paint,lambda u,r,t:p(x+r*cos(t),h+r*sin(t),z+dz+u),
                     [(-8,6),(-8,12),(8,12),(8,6)],n=20)
        # Grommet, accordion boot and check strap mounting pad.
        ring(rubber,lambda u,r,t:p(x-29+r*cos(t),h+u,563+r*sin(t)),
             [(-45,0),(-44,28),(-35,28),(-32,20)]+[(j,17 if j%8 else 21) for j in range(-32,25,4)]+[(25,0)],n=24)
        block(edge,x-23,h-13,677,27,51,7)
        cad(metal,'bolt',x-23,h-22,681,7,2)
        # Striker and threshold remain on the body.
        a,b,c = (852,1293,896) if rear else (876,213,678)
        cad(edge,'door_leaf',a,b+15,c)
        for dz in (-23,23):
            cad(metal,'screw',a,b+10,c+dz,6)
        tube(metal,5,[(a,b+13,c-12),(a,b-6,c-12),(a,b-10,c-8),(a,b-10,c+8),(a,b-6,c+12),(a,b+13,c+12)],12)
        length,mid = (520,652) if rear else (772,-322)
        cad(rubber,'switch_key',813,mid,314,(2.8,length/13,2),2)
        cad(edge,'switch_key',816,mid,321,(1.8,(length-38)/13,.8),2)
        for dx in (-15,15):
            block(metal,816+dx,mid,324.3,1.3,length-79,.7)
        flush('Body | hinge pins, striker and sill '+str(i))

        for z in (455,794):
            ring(paint,lambda u,r,t:p(x+r*cos(t),h+r*sin(t),z+u),
                 [(-12,6),(-12,12),(12,12),(12,6)],n=20)
            block(paint,x,h+22,z,20,45,19)
            cad(paint,'door_leaf',x,h+42,z)
            for dz in (-23,23):
                cad(metal,'bolt',x,h+39,z+dz,(8,8,-8))
                cad(edge,'washer',x,h+47,z+dz,8)
                cad(metal,'nut',x,h+47,z+dz,7)
                ring(edge,lambda u,r,t:p(x+r*cos(t),h+u,z+dz+r*sin(t)),
                     [(36,4),(55,4),(56,3),(56,0)],n=16)
        block(metal,x-15,h+35,677,14,91,6)
        block(rubber,x-15,h+69,677,26,14,18)
        moving('hinge leaves and check arm')

        # Latch mouth on the trailing return. Recessed fork and three screws.
        block(rubber,a,b+3,c,49,9,83)
        cad(metal,'door_lock',a,b+9,c,1,1,0 if s>0 else tau/2)
        block(hole,a-9,b+10,c,28,4,17)
        block(edge,a-9,b+13,c,6,3,14)
        for dx,dz in ((-10,-25),(-10,25),(14,0)):
            cad(edge,'screw',a+dx,b+12,c+dz,5)
        moving('rotary catch')

        path = ([(855,333,1026),(863,325,800),(863,332,480),(867,366,330),(870,389,312),
                 (869,900,307),(869,966,334),(851,1065,524),(842,1190,693),(835,1274,832),(830,1281,978),(838,1222,1054)]
                if rear else [(856,-838,961),(874,-870,814),(876,-885,485),(873,-873,319),(872,-849,304),
                 (873,-500,300),(876,168,307),(871,197,328),(861,204,482),(848,193,704),(842,221,934),(853,245,1015)])
        tube(rubber,9,path,12)
        tube(felt,4,[(x-8,y,z) for x,y,z in path])
        if not rear:
            tube(rubber,5,[(891,252,297),(896,243,416),(903,229,546),(908,228,718),(899,234,844),(875,256,964)])
        moving('double lip door seal')

        # Woofer with a rolled surround and recessed staggered perforations.
        yy,zz,xx,rad = (479,491,804,91) if rear else (-680,475,788,103)
        def disc(u,r,t):
            return p(xx+u,yy+r*cos(t),zz+r*sin(t))
        ring(felt,disc,[(30,rad),(5,rad+1),(0,rad-2),(-2,rad-6),(-2,0)])
        ring(edge,disc,[(-2,rad-7),(-3,rad-8),(-3,rad-10),(-1,rad-11)])
        ring(grille,disc,[(-2,rad-12),(-3,rad-15),(-5,0)])
        for j in range(-13,14):
            for k in range(-12,13):
                dy,dz = (k+.5*(j%2))*7.5,j*6.5
                dist = hypot(dy,dz)
                if dist > rad-17:
                    continue
                x0 = xx-5.45+2*dist/(rad-15)
                pts = [p(x0,yy+dy+3*cos(t*tau/6),zz+dz+3*sin(t*tau/6)) for t in range(6)]
                for t in range(1,5):
                    triangle(hole,pts[0],pts[t],pts[t+1])
        moving('perforated speaker grille')

        # Upholstered upper bolster, twin seams and satin trim above the pull.
        start,end = (666,1114) if rear else (-375,156)
        def line(t):
            return (792-8*t, start+(end-start)*t,913+16*t) if rear else (792+7*t,start+(end-start)*t,864+9*t)
        rail = [line(j/16) for j in range(17)]
        tube(edge,5,rail)
        for dz in (12,17):
            for j in range(55):
                tube(thread,.83,[(x-1,y,z+dz) for x,y,z in (line(j/55),line((j+.64)/55))],5)
        # Tapered padded insert behind the grab handle.
        y0,y1,z0,z1 = (774,1021,727,865) if rear else (-163,124,679,810)
        def inset(u,v,depth):
            return p((853 if rear else 861)-14*u-6*v-depth,
                     y0+(y1-y0)*u+v*22,z0+(z1-z0)*v+u*5)
        outline = [(0,.12),(.04,0),(.93,0),(1,.11),(1,.90),(.95,1),(.04,1),(0,.91)]
        for j,(u,v) in enumerate(outline):
            a,b0 = outline[j-1]
            quad(felt,inset(a,b0,-20),inset(u,v,-20),inset(u,v,3),inset(a,b0,3))
            # Rolled edge around a nearly planar centre panel.
            def lip(u,v,t):
                return inset(.5+(u-.5)*(1-.13*t),.5+(v-.5)*(1-.19*t),3+4*sin(t*tau/4))
            for k in range(5):
                quad(pad,lip(a,b0,k/5),lip(u,v,k/5),lip(u,v,(k+1)/5),lip(a,b0,(k+1)/5))
            triangle(pad,inset(.5,.5,7),lip(a,b0,1),lip(u,v,1))
        for j in range(22):
            u=.06+j*.04
            quad(thread,inset(u,.86,7.5),inset(u+.024,.86,7.5),inset(u+.024,.87,7.5),inset(u,.87,7.5))
        # Lock flag, side reflector and ribbed courtesy light.
        y,z = (612,988) if rear else (-412,935)
        cad(rubber,'switch_key',793,y,z,(1,1.8,1.8),0)
        block(red,785,y-7,z,2,5,14)
        y,z,x = (848,406,802) if rear else (84,401,800)
        cad(rubber,'switch_key',x,y,z,(1.7,7,1.9),0)
        cad(white,'switch_key',x-6,y,z,(1.39,6.45,1.1),0)
        cad(red,'switch_key',x-7,y+24,z,(1.41,2.8,1.1),0)
        for j in range(-9,10):
            block(white if j<2 else red,x-12,y+j*4,z,1,1,24)
        if rear:
            cad(pad,'switch_key',809,554,759,(2.6,3.8,1.9),0)
            cad(rubber,'switch_key',800,554,759,(1.8,2.5,1.4),0)
            block(white,793,554,771,2,13,2)
            moving('card and courtesy lamp')
            # Keep the switch clickable separately from the panel.
            cad(rubber,'switch_key',792,554,758,(1.1,2,1.2),0)
            flush('Control/Window'+str(i))
            leaf.append(children[-1])
        else:
            tube(pad,5,[(801,-526,560),(798,-473,556),(800,-195,554),(804,-145,564)])
            moving('card and courtesy lamp')
        cad(warm,'switch_key',x-8,y-17,z,(1.25,3.55,1.3),0)
        cad(ruby,'switch_key',x-9,y+24,z,(1.25,2.52,1.3),0)
        flush('Courtesy/'+str(i))
        leaf.append(children[-1])
    return add
