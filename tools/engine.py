"""Visible EJ20-inspired assemblies in the Legacy GLB's local Z-up frame."""
from math import sin, cos, pi, tau, sqrt, atan2, acos, hypot, ceil
from hardware import fit


def add(a,b):
    return tuple(x+y for x,y in zip(a,b))


def scale(a,f):
    return tuple(x*f for x in a)


def sub(a,b):
    return add(a,scale(b,-1))


def unit(a):
    return scale(a,1/max(1e-8,sqrt(sum(x*x for x in a))))


def cross(a,b):
    x,y,z=a
    u,v,w=b
    return y*w-z*v,z*u-x*w,x*v-y*u


class EngineBay:
    def __init__(self,material,box_color):
        self.paint=box_color
        self.alloy=material('Cast aluminium','b6b7b3',.48,.53)
        self.steel=material('Zinc plated steel','d8dbdc',.75,.28)
        self.dark=material('Graphite casting','47494b',.42,.51)
        self.plastic=material('Moulded nylon','292c30',.05,.47)
        self.rubber=material('Coolant hose','191b1d',0,.72)
        self.tank=material('Translucent PE','c6bda1',0,.53)
        self.yellow=material('Service yellow','ffc421',.05,.34)
        self.red=material('Positive terminal','c92a22',0,.39)
        self.copper=material('Windings','ac602f',.68,.37)
        self.felt=material('Acoustic felt','484945',0,.97)
        self.ink=material('Screen print','dfdfd6',0,.65)
        self.blue=material('Connector','356593',.04,.46)
        self.satin=material('Manifold | bead-blasted ribs','949892',.32,.58)
        self.braid=material('Harness | woven sheath','343639',.05,.81)
        self.brass=material('Passivated fittings','c9a06b',.64,.34)
        self.amber=material('Warning print','ed9334',.03,.47)

    def build(self,box,quad,tri,flush,batches):
        alloy,steel,dark=self.alloy,self.steel,self.dark
        plastic,rubber,tank=self.plastic,self.rubber,self.tank
        yellow,red,ink=self.yellow,self.red,self.ink
        satin,braid,brass=self.satin,self.braid,self.brass

        def tube(mat,points,r,n=12,cap=True):
            # Parallel transport the section along the hose.
            prev=None
            for i,c in enumerate(points):
                t=unit(sub(points[min(i+1,len(points)-1)],points[max(i-1,0)]))
                if not i:
                    u=unit(cross(t,(0,0,1) if abs(t[2])<.9 else (0,1,0)))
                v=unit(cross(t,u))
                u=cross(v,t)
                normals=[add(scale(u,cos(tau*j/n)),scale(v,sin(tau*j/n))) for j in range(n)]
                row=[add(c,scale(normal,r)) for normal in normals]
                for j in range(n):
                    if prev:
                        if n<=6:
                            quad(mat,prev[j-1],prev[j],row[j],row[j-1])
                        else:
                            a,b=(prev[j-1],last[j-1]),(prev[j],last[j])
                            e,f=(row[j],normals[j]),(row[j-1],normals[j-1])
                            batches[mat].extend((a,b,e,a,e,f))
                    if cap and not i:tri(mat,c,row[j],row[j-1])
                    if cap and i==len(points)-1:tri(mat,c,row[j-1],row[j])
                prev=row
                last=normals

        def rounded(points):
            pts=points
            for _ in range(2):
                new=[pts[0]]
                for a,b in zip(pts,pts[1:]):
                    for f in (.25,.75):new.append(add(scale(a,1-f),scale(b,f)))
                pts=new+[pts[-1]]
            return pts

        def pipe(mat,r,*points,n=12):
            tube(mat,rounded(points),r,n)

        def cyl(mat,c,r,h,axis=2,n=20):
            delta=tuple(h/2 if j==axis else 0 for j in range(3))
            tube(mat,[sub(c,delta),add(c,delta)],r,n)

        def bolt(x,y,z,r=.008,stud=False):
            angle=(x*79+y*131)%tau
            fit(tri,dark,'washer',(x,y,z),(r,r,r))
            fit(tri,steel,'nut' if stud else 'bolt',(x,y,z),(r,r,r),angle)
            if stud:
                cyl(satin,(x,y,z+.48*r),r*.52,1.7*r,n=14)
                for j in range(3):
                    loop(steel,(x,y,z+r*(.99+.13*j)),r*.52,r*.047,14)

        def clamp(center,r,width):
            # Band axis along X, tangential worm screw above the hose.
            x,y,z=center
            fit(tri,steel,'clamp',center,(r,r,width),axis=0)
            h=z+r+.005
            case(satin,(x,y,h),(width+.002,.024,.009),.002)
            cyl(steel,(x,y,h),.0035,.032,1,12)
            fit(tri,steel,'screw',(x,y-.017,h),(.005,.005,.006),axis=1)

        def collar(mat,c,axis,r,width,n=16):
            # Open-ended sleeve around an existing hose or cable.
            v=scale(unit(axis),width*.5)
            tube(mat,(sub(c,v),add(c,v)),r,n,False)

        def loop(mat,c,r,wire,n=20):
            pts=[add(c,(r*cos(tau*j/n),r*sin(tau*j/n),0)) for j in range(n+1)]
            tube(mat,pts,wire,n=6,cap=False)

        def stroke(mat,a,b,width):
            # Thin paint and screen print sit just proud of a horizontal face.
            x,y,z=sub(b,a)
            side=scale(unit((-y,x,0)),width*.5)
            quad(mat,sub(a,side),sub(b,side),add(b,side),add(a,side))

        glyphs={
            'S':['974631'], 'U':['7139'], 'B':['17931','46'],
            'A':['1793','46'], 'R':['17964','53'],
            'F':['179','45'], 'E':['9713','45'], '1':['482','13'],
            '2':['796413'], 'V':['729'], 'X':['73','91'],
        }

        def print_line(mat,c,text,height,weight=.107):
            # Stroked three-by-three lettering. Coordinates use a keypad layout.
            for i,ch in enumerate(text):
                def point(k):
                    u,v=(int(k)-1)%3,(int(k)-1)//3
                    return add(c,((i-(len(text)-1)*.5)*height+(u-1)*height*.33,
                                  (v-1)*height*.5,0))
                for path in glyphs[ch]:
                    for a,b in zip(path,path[1:]):
                        stroke(mat,point(a),point(b),height*weight)

        def warning(x,y,z,w):
            a,b,c=(x-w*.5,y-w*.38,z),(x+w*.5,y-w*.38,z),(x,y+w*.5,z)
            tri(yellow,a,b,c)
            for p,q in ((a,b),(b,c),(c,a)):
                stroke(rubber,add(p,(0,0,.0003)),add(q,(0,0,.0003)),w*.052)
            for lo,hi in ((-.09,.21),(-.25,-.16)):
                stroke(rubber,(x,y+lo*w,z+.0004),(x,y+hi*w,z+.0004),w*.087)

        def case(mat,c,dims,b=.009):
            x,y,z=c
            a,l,h=[k*.5 for k in dims]
            b=min(a*.48,l*.48,h*.75,b)
            last=None
            for ht,inset in [(-h,0),(h-b,0),(h,b*.85)]:
                w,d=a-inset,l-inset
                row=[(x+u,y+v,z+ht) for u,v in [(-w+b,-d),(w-b,-d),(w,-d+b),(w,d-b),(w-b,d),(-w+b,d),(-w,d-b),(-w,-d+b)]]
                for i in range(8):
                    if last:quad(mat,last[i-1],last[i],row[i],row[i-1])
                    if ht==h:tri(mat,(x,y,z+h),row[i-1],row[i])
                last=row

        def cap(x,y,z,r=.031,color=yellow):
            cyl(rubber,(x,y,z-.012),r*.84,.034)
            cyl(color,(x,y,z+.008),r,.02,n=28)
            for i in range(14):
                a=tau*i/14
                cyl(color,(x+r*cos(a),y+r*sin(a),z+.006),r*.085,.018,n=6)
            case(color,(x,y,z+.021),(r*1.67,.011,.01),.003)

        def conduit(path,r,pitch=.009):
            tube(braid,path,r,12)
            # Even spacing by arc length, including on rounded bends.
            distance=pitch*.5
            for a,b in zip(path,path[1:]):
                v=sub(b,a)
                length=sqrt(sum(k*k for k in v))
                while distance<length:
                    collar(plastic,add(a,scale(v,distance/length)),v,r+.0009,pitch*.52,12)
                    distance+=pitch
                distance-=length

        # Intake, harness and fuel routes use the same staggered cylinder
        # centres as the piston assembly. Convert mm once at the donor boundary.
        def mm(x,y,z):
            return x/900,-1.69+y/900,.497+z/900

        self.runners=[]
        for s in (-1,1):
            center=s*28.5
            for j in (-1,1):
                y=center+j*57
                path=rounded([mm(s*62,y+42,236),mm(s*115,y+41,302),
                              mm(s*184,y+18,294),mm(s*228,y,225),mm(s*228,y,108)])
                self.runners.append(path)
                tube(alloy,path,.038,28)
                ridge=[]
                for a,c,b in zip(path,path[1:],path[2:]):
                    dx,dy,dz=sub(b,a)
                    ridge.append(add(c,scale(unit((-s*dz,0,s*dx)),.037)))
                tube(satin,ridge,.0025,8)
                for k in (-5,-3):
                    collar(satin,path[k],sub(path[k+1],path[k-1]),.04,.008,24)
                case(satin,mm(s*228,y,119),(.089,.092,.018),.006)
                for side in (-1,1):
                    bolt(*mm(s*228+side*28,y-side*29,129),.006)
            # Braided fuel lines with swaged ferrules at each rail.
            hose=rounded([mm(s*284,center+129,204),mm(s*287,center+166,204),
                          mm(s*245,209,211),mm(s*166,215,203),mm(s*114,188,167)])
            tube(rubber,hose,.008,12)
            for k in (1,3,10):
                collar(steel,hose[k],sub(hose[k+1],hose[k-1]),.0095,.009,14)
            pipe(rubber,.008,mm(s*284,center-129,204),mm(s*284,center-152,204),
                 mm(s*225,-155,158),mm(s*137,-150,156),mm(0,-153,158))
        # Raised Subaru lettering, vacuum taps and sensor harness.
        print_line(ink,mm(0,35,290.5),'SUBARU',.016,.133)
        flush('GT | Intake runners and fuel lines')

        def plug(x,y,z,end,colors):
            fit(tri,plastic,'plug' if len(colors)==3 else 'injector',(x,y,z),(.011,)*3)
            case(rubber,(x,y+.009,z),(.016,.009,.011),.001)
            case(satin,(x,y-.002,z+.007),(.009,.015,.003),.001)
            box(self.blue,(x,y+.003,z+.009),(.012,.003,.002))
            for j,color in enumerate(colors):
                dx=(j-(len(colors)-1)/2)*.00495
                box(brass,(x+dx,y-.010,z),(.002,.003,.0008))
                cyl(brass,(x+dx,y+.014,z),.002,.005,1,10)
                pipe(color,.00165,(x+dx,y+.015,z),(x+dx,y+.026,z),
                     (x+dx,y+.038,z+.016),end,n=7)

        for s in (-1,1):
            loom=rounded([(s*.312,-1.86,.73),(s*.326,-1.748,.77),
                          (s*.32,-1.47,.778),(s*.2,-1.33,.81)])
            conduit(loom,.013)
            for k in (3,6,9,12):
                collar(rubber,loom[k],sub(loom[k+1],loom[k-1]),.0145,.011,10)
            for j in range(2):
                y=s*28.5+(2*j-1)*57
                end=min(loom,key=lambda p:abs(p[1]-mm(0,y+54,0)[1]))
                # Two exposed injector wires enter the corrugated trunk.
                for i,color in enumerate((self.amber,rubber)):
                    x=s*276+(i-.5)*4
                    pipe(color,.0017,mm(x,y+21,177),mm(x,y+33,177),
                         mm(x,y+47,198),end,n=8)
                # Three short conductors run from each coil to its sheath.
                junction=mm(s*386,y+11,78)
                for i,color in enumerate((red,ink,rubber)):
                    off=(i-1)*4
                    pipe(color,.0017,mm(s*386,y+off,40),mm(s*386,y+off,58),
                         mm(s*388,y+off,70),junction,n=8)
                pipe(braid,.006,junction,mm(s*396,y+25,117),
                     mm(s*359,y+47,184),end,n=10)
        flush('GT | Coil and injector wiring')

        # Belt spans meet each pulley on the external common tangents.
        crank=(0,.497,.089)
        pump=(-.156,.681,.052)
        alternator=(.035,.719,.042)
        compressor=(.21,.661,.064)
        def belt(pulleys,y):
            normals=[]
            for (x,z,r),(u,v,t) in zip(pulleys,pulleys[1:]+pulleys[:1]):
                normals.append(atan2(v-z,u-x)-acos((r-t)/hypot(u-x,v-z)))
            rows=[]
            for i,(x,z,r) in enumerate(pulleys):
                arc=(normals[i]-normals[i-1])%tau
                count=ceil(arc*12)
                for j in range(count+1):
                    a=normals[i-1]+arc*j/count
                    rows.append([(x+(r+dr)*cos(a),y+dy,z+(r+dr)*sin(a))
                                 for dr,dy in ((0,-.01),(.004,-.01),(.005,-.009),
                                               (.005,.009),(.004,.01),(0,.01),
                                               (.001,.006),(0,.003),(.001,0),
                                               (0,-.003),(.001,-.006))])
            for i,row in enumerate(rows):
                prev=rows[i-1]
                for k in range(len(row)):
                    quad(rubber,prev[k-1],prev[k],row[k],row[k-1])
        belt([crank,alternator,pump],-2.031)
        belt([crank,compressor],-2.004)
        flush('Drive | Ribbed belts')
        for x in (-.156,.21):
            cyl(dark,(x,-1.929,.658),.078,.119,1,28)
            cyl(alloy,(x,-1.978,.658),.079,.024,1,28)
            for y in (-1.949,-1.902):
                collar(satin,(x,y,.658),(0,1,0),.081,.009,24)
            case(alloy,(x,-1.934,.735),(.076,.045,.02),.005)
            for s in (-1,1):
                cyl(brass,(x+s*.021,-1.933,.75),.013,.018,n=6)


        for s in (-1,1):
            x=.035+s*.077
            case(alloy,(x,-1.96,.744),(.041,.122,.054),.007)
            cyl(steel,(x,-1.966,.771),.01,.108,1,12)
            cyl(brass,(x,-1.977,.771),.015,.013,1,6)
        case(alloy,(-.045,-1.921,.776),(.043,.047,.03))
        bolt(-.045,-1.921,.793,.011)
        flush('GT | AC and power steering')
        case(plastic,(.032,-2.033,.766),(.38,.09,.037))
        for x in (-.12,.18):bolt(x,-2.033,.786)
        for y in (-2.065,-2.001):
            case(braid,(.032,y,.785),(.326,.005,.006),.001)
        for i in range(7):
            case(rubber,(-.091+i*.012,-2.034,.785),(.007,.036,.004),.001)
        box(ink,(.062,-2.034,.785),(.124,.041,.002))
        box(self.amber,(.078,-2.021,.7865),(.086,.01,.001))
        warning(.019,-2.033,.7868,.026)
        for j in range(4):
            box(rubber,(.077,-2.047+j*.005,.7865),(.079-.006*(j%3),.002,.001))
        flush('GT | Belt guard')

        # Air cleaner and inlet.
        # Follow the slope of the filter lid retained from the original mesh.
        def filter_lid(x,y,z=0):
            return (x,y,.844+.1*(y+1.809)+z)
        for i in range(9):
            x=-.703+i*.019
            y=-1.708 if i<4 else -1.782
            a,b=filter_lid(x,y,.001),filter_lid(x,-1.641,.001)
            tube(plastic,[a,b],.0045,6)
        for y in (-1.763,-1.651):
            tube(steel,[filter_lid(x,y,z) for x,z in (
                (-.535,0),(-.531,.007),(-.509,.007),(-.501,0),(-.501,-.039))],.003,8)
            case(dark,filter_lid(-.5,y,-.041),(.02,.031,.023),.003)
        case(plastic,(-.473,-1.651,.809),(.061,.083,.045))
        case(braid,(-.47,-1.65,.833),(.044,.045,.019),.005)
        bolt(-.469,-1.649,.842,.006)
        # Route filtered air down to the compressor, below the charge pipe.
        inlet=rounded([(-.544,-1.68,.78),(-.454,-1.655,.794),(-.38,-1.622,.792),
                       (-.38,-1.54,.76),(-.38,-1.442,.729),(-.38,-1.383,.717),
                       (-.334,-1.383,.717)])
        tube(plastic,inlet,.043,32)
        from bay_routes import station
        for j in range(10):
            c,t=station(inlet,.245+j*.011)
            collar(rubber,c,t,.046,.006,28)
        for d in (.074,.112):
            c,t=station(inlet,d)
            collar(satin,c,t,.044,.008,32)
            case(steel,add(c,(0,0,.044)),(.012,.024,.009),.003)
            fit(tri,steel,'screw',add(c,(0,-.013,.044)),(.004,)*3,axis=1)
        flush('GT | Air cleaner and inlet')

        # Charge outlet from the independently modelled compressor scroll.
        pipe(alloy,.032,(-.301,-1.442,.824),(-.301,-1.442,.859),
             (-.253,-1.411,.887),(-.19,-1.411,.887),n=24)
        # Bolted flange on the compressor side, clamped hose on throttle side.
        for x,mat in ((-.232,alloy),(-.226,dark),(-.221,satin)):
            collar(mat,(x,-1.411,.887),(1,0,0),.036,.006,32)
        for y in (-1.446,-1.376):
            case(alloy,(-.225,y,.887),(.024,.024,.029),.004)
            fit(tri,steel,'bolt',(-.243,y,.887),(.006,)*3,axis=0)
        flush('GT | Turbocharger and charge pipe')

        # Top-mount intercooler. Keep the core, tanks and mounts selectable.
        box(dark,(0,-1.398,.883),(.344,.178,.064))
        for i in range(-55,56):
            box(self.satin,(i*.0031,-1.398,.917),(.0014,.172,.004))
        for j in range(-9,10):
            box(alloy,(0,-1.398+j*.0095,.921),(.344,.003,.004))
        for y in (-1.488,-1.308):
            box(alloy,(0,y,.889),(.354,.009,.074))
        flush('GT | Intercooler core')
        for side in (-1,1):
            case(plastic,(side*.196,-1.398,.883),(.048,.184,.078),.009)
            box(steel,(side*.173,-1.398,.923),(.008,.181,.004))
            for j in range(10):
                box(alloy,(side*.18,-1.479+j*.018,.925),(.018,.006,.004))
            for y in (-1.469,-1.327):
                case(dark,(side*.229,y,.868),(.05,.024,.009),.003)
                bolt(side*.242,y,.873,.006)
        pipe(rubber,.036,(.19,-1.402,.862),(.19,-1.402,.807),
             (.16,-1.402,.807),(0,-1.402,.807),(0,-1.45,.807),n=24)
        for x in (.06,.139):
            clamp((x,-1.402,.807),.036,.009)
        flush('GT | Intercooler tanks and mounts')

        # Battery tray, terminals, hold-down bracket and fuse box.
        # A low-profile case preserves the footprint on the tray and deck.
        case(plastic,(.545,-1.961,.680),(.214,.216,.119))
        case(dark,(.545,-1.961,.739),(.225,.227,.027))
        case(plastic,(.545,-1.961,.754),(.216,.215,.012))
        for j in range(6):
            cyl(dark,(.537,-2.043+j*.033,.762),.014,.009)
            box(rubber,(.537,-2.043+j*.033,.7665),(.019,.003,.001))
        for x in (.46,.5,.54,.58,.62):
            case(braid,(x,-2.07,.675),(.007,.005,.103),.002)
        for s in (-1,1):
            y=-1.961+s*.070
            cyl(steel,(.469,y,.769),.018,.028)
            bolt(.474,y,.784)
        case(red,(.473,-2.031,.779),(.074,.073,.042))
        for a,b in [(.033,.006),(.006,.033)]:box(ink,(.473,-2.031,.801),(a,b,.002))
        box(ink,(.599,-1.994,.762),(.07,.1,.002))
        box(self.blue,(.599,-1.966,.764),(.066,.035,.002))
        print_line(ink,(.599,-1.966,.7655),'12V',.016,.12)
        for j in range(6):box(dark,(.599,-2.037+j*.007,.764),(.053,.002,.001))
        box(dark,(.545,-1.921,.771),(.26,.031,.018))
        for x in (.426,.664):
            cyl(steel,(x,-1.921,.708),.004,.152,n=10)
            bolt(x,-1.921,.781,stud=True)
        for y in (-1.931,-1.911):
            case(satin,(.545,y,.781),(.195,.004,.004),.001)
        box(ink,(.5,-1.89,.761),(.019,.004,.002))
        warning(.613,-1.882,.761,.027)
        # Set the entire service unit back from the lamp return. Keep
        # terminal ends together with the tray and flexible loom.
        def service_part(name):
            for vertices in batches.values():
                vertices[:]=[((x,y+.012,z),n) for (x,y,z),n in vertices]
            flush(name)
        service_part('Battery')
        # The raised support ribs touch the bottom of the case at Z=.6205.
        case(dark,(.545,-1.961,.600),(.25,.248,.033))
        for x in (.426,.664):
            box(plastic,(x,-1.961,.624),(.012,.244,.034))
        for i in range(5):
            box(plastic,(.545,-2.055+i*.047,.6185),(.225,.013,.004))
        for x in (.426,.664):
            for y in (-2.047,-1.875):bolt(x,y,.642,.005)
        service_part('Battery tray')
        # Keep the fixed portions clear of the removable battery and tray.
        for s in (-1,1):
            y=-1.961+s*.070
            path=[(.411,y,.759),(.39,y,.74)]
            if s<0:
                path.extend([(.39,-1.804,.727),(.43,-1.78,.74),(.508,-1.745,.754)])
            else:
                path.extend([(.385,-1.851,.713),(.36,-1.827,.685),(.338,-1.84,.671)])
            conduit(rounded(path),.009)
            collar(rubber,(.406,y,.754),(1,0,1),.012,.013)
        service_part('Battery harness')
        for s in (-1,1):
            y=-1.961+s*.070
            pipe(rubber,.009,(.465,y,.782),(.418,y,.788),(.411,y,.759))
            cyl(steel,(.452,y,.782),.011,.023,0,16)
            for x in (.441,.446):
                collar(satin,(x,y,.782),(1,0,0),.0115,.002)
            collar(red if s<0 else braid,(.429,y,.784),(1,0,.1),.010,.017)
        service_part('Battery leads')
        case(plastic,(.59,-1.671,.747),(.222,.167,.178))
        case(dark,(.59,-1.671,.829),(.229,.178,.018))
        case(plastic,(.59,-1.671,.838),(.215,.169,.018))
        for j in range(3):box(dark,(.59,-1.71+j*.025,.848),(.16,.005,.004))
        case(braid,(.59,-1.618,.848),(.107,.037,.005),.002)
        print_line(satin,(.59,-1.618,.851),'FUSE',.018,.12)
        for s in (-1,1):
            x=.59+s*.112
            case(braid,(x,-1.683,.811),(.016,.044,.059),.004)
            case(dark,(x,-1.683,.837),(.016,.034,.013),.003)
        pipe(braid,.013,(.534,-1.74,.79),(.522,-1.783,.76),
             (.421,-1.77,.739),(.4,-1.72,.746))
        for j in range(2):
            x=.556+j*.055
            plug(x,-1.578,.771,(.59,-1.513,.748),(red,ink,rubber) if j==0 else (yellow,rubber))
        conduit(rounded([(.59,-1.513,.748),(.55,-1.482,.764),(.512,-1.46,.794),
                         (.478,-1.382,.838),(.489,-1.312,.86)]),.009)
        flush('Fuse box')

        from bay_routes import install
        install(self,mm,tri,case,box,cyl,tube,pipe,rounded,conduit,collar,bolt,plug,flush,loop)
        # Service points, hard lines, radiator support and bulkhead.
        case(tank,(.373,-1.39,.773),(.11,.119,.149))
        case(tank,(.373,-1.39,.809),(.118,.126,.009),.004)
        case(braid,(.373,-1.39,.722),(.121,.13,.021),.004)
        cap(.373,-1.39,.851,.037)
        cap(.366,-2.045,.745,.03)
        cap(-.426,-1.369,.877,.035,rubber)
        cyl(plastic,(.365,-1.768,.709),.032,.135)
        cap(.365,-1.768,.78,.038)
        case(tank,(-.594,-1.96,.707),(.125,.125,.129))
        cap(-.594,-1.96,.774,.036)
        pipe(steel,.007,(-.315,-1.87,.563),(-.34,-1.88,.689),(-.327,-1.918,.788))
        tube(yellow,[(-.327+.024*cos(i*tau/20),-1.918,.793+.024*sin(i*tau/20)) for i in range(21)],.006)
        for s in (-1,1):
            bolt(s*.628,-1.43,.898,.015,stud=True)
            loop(dark,(s*.629,-1.432,.897),.054,.004)
            loop(steel,(s*.628,-1.43,.907),.022,.003)
            # The three stud seats now belong to the fixed tower in BL5.Unibody.
            case(dark,(s*.622,-1.328,.895),(.056,.157,.021))
            bolt(s*.622,-1.359,.908)
            box(rubber,(s*.477,-2.093,.683),(.04,.04,.031))
        for x in (.061,-.381):bolt(x,-2.205,.747)
        for j in range(24):
            box(dark,(-.37+j*.032,-2.186,.736),(.016,.03,.008))
        case(plastic,(0,-1.223,.745),(.97,.038,.238))
        flush('Cooling circuit and bulkhead')

        # Unit-length meshes along +Z, placed by the linkage in hood.rs.
        for side in ('L','R'):
            cyl(plastic,(0,0,.5),.012,1)
            for z in (.03,.97):cyl(dark,(0,0,z),.014,.042)
            flush('Hood sleeve '+side)
            cyl(steel,(0,0,.5),.006,1)
            flush('Hood rod '+side)

        # Follow the lower skin with a felt liner and pressed edge profiles.
        tris,pts=self.panel
        def skin(x,y,drop=.021):
            heights=[]
            for t in tris:
                (a,b,c),(e,f,g),(h,i,j)=[pts[k] for k in t]
                det=(e-a)*(i-b)-(f-b)*(h-a)
                if abs(det)<1e-8:continue
                u=((x-a)*(i-b)-(y-b)*(h-a))/det
                v=((y-b)*(e-a)-(x-a)*(f-b))/det
                if u>=0 and v>=0 and u+v<=1:heights.append(c+u*(g-c)+v*(j-c))
            assert heights,(x,y)
            return x,y,min(heights)-drop

        # Sample the closed hood above the front rail and fin pack.
        for x in (-.22,-.17,0,.17,.22):
            for y in (-1.49,-1.45,-1.4):
                assert skin(x,y)[2] > .927, (x,y,skin(x,y))
        # Form shallow relief along the diagonals of the acoustic blanket.
        import scoop
        scoop.build(skin,self.paint,plastic,rubber,steel,quad,box,tube,cyl,batches)
        flush('GT hood scoop')
        rows=[]
        for j in range(29):
            y=-1.395-j*.025
            w=.59-.053*max(0,2-j*.5)-.036*max(0,j*.5-11)
            row=[]
            for i in range(-16,17):
                rib=max(0,1-abs(abs(i)-j*.47)/1.8)
                step=max(0,1-(16-abs(i))*.6,1-min(j,28-j)*.6)
                row.append(skin(w*i/16,y,.021-.009*max(rib,step)))
            if rows:
                for i in range(32):
                    if j<=13 and 10<=i<22:continue
                    quad(self.felt,rows[-1][i],rows[-1][i+1],row[i+1],row[i])
            rows.append(row)
        notch=[row[10] for row in rows[:13]]+rows[13][10:23]+[row[22] for row in rows[12::-1]]
        for edge in [rows[0][:11],notch,rows[0][22:],rows[-1],*[ [row[i] for row in rows] for i in (0,-1)]]:
            tube(rubber,edge,.008)
        for j in (2,14,26):
            for i in (2,10,22,30):
                p=rows[j][i]
                cyl(rubber,p,.014,.011,n=12)
                cyl(braid,sub(p,(0,0,.006)),.009,.005,n=12)
        for s in (-1,1):
            # Shallow pressings taper forward above the air box and battery.
            previous=None
            for i in range(16):
                x=.65-.044*max(0,i-10)
                depth=.013 if i in (0,15) else .017 if i<5 else .012
                rib=[skin(s*(x+dx),-1.39-i*.054,drop) for dx,drop in (
                    (-.023,.004),(-.016,.005),(-.01,depth),(.01,depth),(.016,.005),(.023,.004))]
                if previous:
                    for j in range(1,len(rib)):
                        quad(self.paint,previous[j-1],previous[j],rib[j],rib[j-1])
                previous=rib
            tube(self.paint,[skin(s*(.13+i*.04),-2.21+i*.006,.011) for i in range(10)],.008)
            tube(dark,[skin(s*.621,-1.24-i*.03,.016) for i in range(7)],.014)
        # A striker plate fixed to the inner hood skin, clear of the intake lip.
        case(self.paint,(0,-2.268,.788),(.153,.037,.01),.003)
        for s in (-1,1):
            cyl(dark,(s*.056,-2.268,.781),.011,.005,n=12)
            cyl(steel,(s*.056,-2.268,.777),.007,.006,n=6)
        pipe(steel,.006,(-.032,-2.269,.792),(-.032,-2.269,.757),
             (.032,-2.269,.757),(.032,-2.269,.792))
        flush('Hood lining')
