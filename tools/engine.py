"""Visible EJ20-inspired assemblies in the Legacy GLB's local Z-up frame."""
from math import sin, cos, pi, tau, sqrt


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

        def bolt(x,y,z,r=.008):
            cyl(dark,(x,y,z),r*1.35,.003,n=12)
            cyl(steel,(x,y,z+.004),r,.008,n=6)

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

        # Low, horizontally opposed banks. The intake runners arch over the heads.
        case(dark,(0,-1.69,.506),(.47,.59,.32))
        for s in (-1,1):
            case(alloy,(s*.263,-1.706,.56),(.23,.411,.208),.024)
            case(dark,(s*.364,-1.706,.563),(.104,.391,.174),.026)
            for j in range(5):
                box(alloy,(s*(.237+j*.018),-1.706,.668),(.009,.354,.016))
            for y in (-1.84,-1.57):
                bolt(.338*s,y,.663,.011)
                case(plastic,(s*.383,y,.629),(.063,.058,.042))
                pipe(rubber,.009,(s*.39,y,.65),(s*.427,y,.709),(s*.387,-1.473,.74),(s*.25,-1.36,.74))
            cyl(dark,(s*.251,-1.923,.547),.13,.089,1,36)
            cyl(plastic,(s*.251,-1.97,.547),.101,.012,1,36)
            for a in range(6):
                cyl(steel,(s*.251+.114*cos(tau*a/6),-1.974,.547+.114*sin(tau*a/6)),.008,.012,1,6)
        flush('EJ20 | Crankcase and opposing cylinder heads')

        case(alloy,(0,-1.646,.758),(.226,.365,.105),.024)
        case(dark,(0,-1.646,.746),(.231,.366,.006))
        case(satin,(0,-1.646,.753),(.234,.371,.008))
        for x in (-.088,-.045,0,.045,.088):
            case(satin,(x,-1.589,.812),(.012,.112,.009),.003)
            case(satin,(x,-1.793,.809),(.012,.042,.011),.003)
        for s in (-1,1):
            for j in range(2):
                y=-1.574-.16*j+.021*s
                path=rounded([(s*.063,y,.766),(s*.126,y,.833),(s*.213,y-.028,.829),
                              (s*.252,y-.051,.747),(s*.265,y-.044,.647)])
                tube(alloy,path,.041,20)
                # Thin raised casting seam follows the outside of each bend.
                ridge=[]
                for a,c,b in zip(path,path[1:],path[2:]):
                    dx,dy,dz=sub(b,a)
                    ridge.append(add(c,scale(unit((-s*dz,0,s*dx)),.040)))
                tube(satin,ridge,.0035,6)
                collar(satin,path[-5],sub(path[-4],path[-6]),.044,.013)
                case(dark,(s*.265,y-.044,.676),(.115,.111,.025))
                bolt(s*.305,y-.042,.691)
            cyl(steel,(s*.304,-1.68,.704),.014,.365,1)
            for j in range(2):
                y=-1.61-j*.16
                case(plastic,(s*.306,y,.718),(.037,.045,.045))
                case(self.blue,(s*.311,y,.742),(.03,.033,.016),.003)
                box(dark,(s*.311,y,.752),(.012,.022,.004))
                collar(brass,(s*.304,y-.029,.704),(0,1,0),.017,.009,12)
            loom=rounded([(s*.312,-1.86,.73),(s*.326,-1.748,.77),
                          (s*.32,-1.47,.778),(s*.2,-1.33,.81)])
            tube(braid,loom,.013)
            for k in (3,6,9,12):
                collar(rubber,loom[k],sub(loom[k+1],loom[k-1]),.0145,.011,10)
            for y in (-1.755,-1.592):
                bolt(s*.352,y,.705,.007)
                case(satin,(s*.35,y,.69),(.036,.024,.032),.004)
        # Central ignition pack and leads.
        case(plastic,(0,-1.704,.819),(.157,.137,.051))
        case(braid,(0,-1.704,.844),(.163,.138,.007),.004)
        case(plastic,(0,-1.704,.851),(.094,.128,.012),.005)
        box(ink,(0,-1.688,.8575),(.055,.027,.001))
        for j in range(12):
            x=(j-5.5)*.0039
            stroke(rubber,(x,-1.695,.8584),(x,-1.682,.8584),.0025 if j%3 else .0012)
        for y in (-1.72,-1.732,-1.744):
            box(braid,(0,y,.859),(.067,.004,.004))
        case(dark,(0,-1.776,.836),(.059,.034,.033),.004)
        box(self.blue,(0,-1.779,.853),(.029,.013,.004))
        pipe(braid,.009,(0,-1.79,.836),(0,-1.815,.835),
             (-.123,-1.836,.841),(-.19,-1.839,.749))
        for s in (-1,1):
            for y in (-1.65,-1.757):
                bolt(.033*s,y,.858,.005)
            for j in range(2):
                y=-1.67-.062*j
                cyl(dark,(s*.061,y,.85),.018,.029)
                cyl(rubber,(s*.061,y,.866),.014,.017,n=12)
                leads=rounded([(s*.061,y,.867),(s*.094,y,.88),(s*.208,y+.065*(-1)**j,.88),
                               (s*.31,y+.115*(-1)**j,.825),(s*.388,y+.14*(-1)**j,.65)])
                tube(rubber,leads,.007)
                for k,mat,r,w in ((3,braid,.011,.021),(7,steel,.008,.006),
                                   (10,braid,.009,.014),(13,rubber,.012,.033)):
                    collar(mat,leads[k],sub(leads[k+1],leads[k-1]),r,w,10)
        cyl(alloy,(0,-1.465,.807),.068,.096,1)
        # Clamped throttle boot and cable cam at the rear of the plenum.
        cyl(rubber,(0,-1.46,.807),.069,.043,1)
        for y in (-1.481,-1.437):
            collar(steel,(0,y,.807),(0,1,0),.071,.009,24)
            cyl(dark,(0,y,.881),.007,.03,0,10)
        cyl(dark,(.081,-1.486,.816),.017,.057,0)
        cyl(brass,(.103,-1.486,.816),.041,.011,0,24)
        cyl(steel,(.112,-1.486,.816),.012,.013,0,6)
        pipe(braid,.005,(.102,-1.488,.855),(.13,-1.455,.87),
             (.24,-1.435,.859),(.295,-1.316,.828),(.24,-1.232,.855),n=8)
        flush('EJ20 | Four intake runners and ignition')

        # Accessory drive, alternator cage and copper windings.
        for x,z,r in [(0,.497,.089),(-.156,.681,.052),(.035,.719,.042),(.21,.661,.064)]:
            cyl(plastic,(x,-2.015,z),r,.064,1,32)
            cyl(dark,(x,-2.05,z),r*.79,.01,1,32)
            cyl(steel,(x,-2.06,z),.015,.026,1,6)
        for y in (-2.016,-2.029):
            for a,b in [((-.201,.702),(.026,.765)),((.026,.765),(.234,.725)),((.266,.626),(.058,.427)),((-.073,.443),(-.205,.66))]:
                tube(rubber,[(a[0],y,a[1]),(b[0],y,b[1])],.008)
        for x in (-.156,.21):
            cyl(dark,(x,-1.929,.658),.078,.119,1,28)
            cyl(alloy,(x,-1.978,.658),.079,.024,1,28)
            for y in (-1.949,-1.902):
                collar(satin,(x,y,.658),(0,1,0),.081,.009,24)
            case(alloy,(x,-1.934,.735),(.076,.045,.02),.005)
            for s in (-1,1):
                cyl(brass,(x+s*.021,-1.933,.75),.013,.018,n=6)
            pipe(steel,.009,(x+.021,-1.933,.758),(x+.021,-1.91,.786),
                 (x+.071,-1.86,.774),(x+.082,-1.838,.712))
        cyl(self.copper,(.035,-1.918,.718),.074,.133,1,32)
        for y in (-1.854,-1.916,-1.974):
            cyl(alloy,(.035,y,.718),.085,.019,1,32)
        for i in range(20):
            a=tau*i/20
            cyl(alloy,(.035+.08*cos(a),-1.918,.718+.08*sin(a)),.009,.122,1,8)
        case(plastic,(.118,-1.9,.762),(.05,.06,.053))
        for s in (-1,1):
            x=.035+s*.077
            case(alloy,(x,-1.96,.744),(.041,.122,.054),.007)
            cyl(steel,(x,-1.966,.771),.01,.108,1,12)
            cyl(brass,(x,-1.977,.771),.015,.013,1,6)
        case(alloy,(-.045,-1.921,.776),(.043,.047,.03))
        bolt(-.045,-1.921,.793,.011)
        case(rubber,(.122,-1.903,.787),(.041,.039,.023))
        case(red,(.121,-1.903,.797),(.025,.025,.012),.004)
        pipe(rubber,.011,(.119,-1.91,.775),(.15,-1.844,.815),(.29,-1.868,.788),(.432,-1.839,.77))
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
        flush('Accessory drive | Alternator compressor and belts')

        # Air cleaner, ribbed duct and resonator.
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
        pipe(braid,.006,(-.475,-1.631,.831),(-.474,-1.55,.827),
             (-.458,-1.474,.805),(-.49,-1.245,.782),n=8)
        pipe(plastic,.052,(-.57,-1.70,.769),(-.38,-1.63,.812),(-.342,-1.387,.831),(-.105,-1.379,.831),n=20)
        for j in range(11):
            cyl(rubber,(-.349,-1.588+j*.013,.822),.057,.008,1)
        for x in (-.295,-.206):
            collar(steel,(x,-1.382,.831),(1,0,0),.055,.013,24)
            cyl(dark,(x,-1.382,.891),.008,.035,1,10)
            cyl(steel,(x,-1.402,.891),.007,.008,1,6)
        case(plastic,(0,-1.379,.84),(.361,.165,.144),.022)
        case(braid,(0,-1.379,.846),(.371,.172,.009),.004)
        for j in range(4):
            box(dark,(0,-1.437+j*.037,.913),(.291,.006,.003))
        # Raised lettering on the resonator.
        case(plastic,(0,-1.38,.917),(.214,.061,.009))
        print_line(ink,(0,-1.38,.922),'SUBARU',.029,.13)
        for s in (-1,1):
            case(dark,(s*.169,-1.379,.885),(.023,.055,.036),.004)
            bolt(s*.168,-1.379,.905,.007)
        flush('Air cleaner and resonator')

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
            bolt(x,-1.921,.783)
        for y in (-1.931,-1.911):
            case(satin,(.545,y,.781),(.195,.004,.004),.001)
        box(ink,(.5,-1.89,.761),(.019,.004,.002))
        warning(.613,-1.882,.761,.027)
        flush('Battery')
        # The raised support ribs touch the bottom of the case at Z=.6205.
        case(dark,(.545,-1.961,.600),(.25,.248,.033))
        for x in (.426,.664):
            box(plastic,(x,-1.961,.624),(.012,.244,.034))
        for i in range(5):
            box(plastic,(.545,-2.055+i*.047,.6185),(.225,.013,.004))
        for x in (.426,.664):
            for y in (-2.047,-1.875):bolt(x,y,.642,.005)
        flush('Battery tray')
        for s in (-1,1):
            y=-1.961+s*.070
            pipe(rubber,.011,(.411,y,.759),(.40,y,.74),(.4,-1.665,.74),(.345,-1.488,.76))
        flush('Battery harness')
        for s in (-1,1):
            y=-1.961+s*.070
            pipe(rubber,.011,(.465,y,.782),(.418,y,.788),(.411,y,.759))
        flush('Battery leads')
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
        flush('Fuse box')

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
        pipe(rubber,.025,(.177,-1.963,.626),(.211,-2.058,.742),(.138,-2.186,.712),(.135,-2.215,.664))
        for s in (-1,1):
            for j in range(3):
                x=s*(.355+.018*j)
                pipe(steel,.005,(x,-1.59,.608),(x,-1.48,.779),(x,-1.262,.8+j*.025),(s*.14,-1.244,.81+j*.026))
            pipe(rubber,.015,(s*.665,-1.546,.811),(s*.534,-1.24,.816),(s*.19,-1.238,.805),(s*.16,-1.365,.663))
            bolt(s*.628,-1.43,.898,.015)
            loop(dark,(s*.629,-1.432,.897),.054,.004)
            loop(steel,(s*.628,-1.43,.907),.022,.003)
            for x,y,z in ((.616,-1.534,.888),(.557,-1.36,.907),(.708,-1.348,.904)):
                bolt(x*s,y,z,.007)
            case(dark,(s*.622,-1.328,.895),(.056,.157,.021))
            bolt(s*.622,-1.359,.908)
            box(rubber,(s*.477,-2.093,.683),(.04,.04,.031))
        for x in (.061,.277,-.381):bolt(x,-2.205,.747)
        for j in range(24):
            box(dark,(-.37+j*.032,-2.186,.736),(.016,.03,.008))
        case(plastic,(0,-1.223,.745),(.97,.038,.238))
        # Clipped cross-car wiring loom on the firewall.
        for s in (-1,1):
            pipe(braid,.013,(s*.14,-1.29,.841),(s*.197,-1.261,.872),
                 (s*.351,-1.26,.875),(s*.481,-1.29,.869),(s*.505,-1.539,.774))
            for x in (.242,.306,.4):
                collar(rubber,(s*x,-1.264,.873),(1,0,0),.016,.015,10)
                case(dark,(s*x,-1.245,.859),(.017,.041,.039),.004)
            for y in (-1.5,-1.45):
                case(dark,(s*.373,y,.805),(.076,.016,.028),.004)
                bolt(s*.374,y,.82,.005)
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

        # Form shallow relief along the diagonals of the acoustic blanket.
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
                for i in range(32):quad(self.felt,rows[-1][i],rows[-1][i+1],row[i+1],row[i])
            rows.append(row)
        for edge in [rows[0],rows[-1],*[ [row[i] for row in rows] for i in (0,-1)]]:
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
