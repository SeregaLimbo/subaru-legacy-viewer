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
        self.alloy=material('Cast aluminium','a8a9a5',.54,.48)
        self.steel=material('Zinc plated steel','c5c6c3',.78,.31)
        self.dark=material('Graphite casting','47494b',.42,.51)
        self.plastic=material('Moulded nylon','292c30',.05,.47)
        self.rubber=material('Coolant hose','191b1d',0,.72)
        self.tank=material('Translucent PE','c6bda1',0,.53)
        self.yellow=material('Service yellow','ffc421',.05,.34)
        self.red=material('Positive terminal','c92a22',0,.39)
        self.copper=material('Windings','ac602f',.68,.37)
        self.felt=material('Acoustic felt','393a39',0,.97)
        self.ink=material('Screen print','dfdfd6',0,.65)
        self.blue=material('Connector','356593',.04,.46)

    def build(self,box,quad,tri,flush,batches):
        alloy,steel,dark=self.alloy,self.steel,self.dark
        plastic,rubber,tank=self.plastic,self.rubber,self.tank
        yellow,red,ink=self.yellow,self.red,self.ink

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

        def pipe(mat,r,*points,n=12):
            pts=points
            for _ in range(2):
                new=[pts[0]]
                for a,b in zip(pts,pts[1:]):
                    for f in (.25,.75):new.append(add(scale(a,1-f),scale(b,f)))
                pts=new+[pts[-1]]
            tube(mat,pts,r,n)

        def cyl(mat,c,r,h,axis=2,n=20):
            delta=tuple(h/2 if j==axis else 0 for j in range(3))
            tube(mat,[sub(c,delta),add(c,delta)],r,n)

        def bolt(x,y,z,r=.008):
            cyl(dark,(x,y,z),r*1.35,.003)
            cyl(steel,(x,y,z+.004),r,.008,n=6)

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
        for s in (-1,1):
            for j in range(2):
                y=-1.574-.16*j+.021*s
                pipe(alloy,.041,(s*.063,y,.766),(s*.126,y,.833),(s*.213,y-.028,.829),(s*.252,y-.051,.747),(s*.265,y-.044,.647),n=20)
                case(dark,(s*.265,y-.044,.676),(.115,.111,.025))
                bolt(s*.305,y-.042,.691)
            cyl(steel,(s*.304,-1.68,.704),.014,.365,1)
            for j in range(2):
                case(plastic,(s*.306,-1.61-j*.16,.718),(.037,.045,.045))
            pipe(rubber,.013,(s*.312,-1.86,.73),(s*.326,-1.748,.77),(s*.32,-1.47,.778),(s*.2,-1.33,.81))
        # Central ignition pack and leads.
        case(plastic,(0,-1.704,.819),(.157,.137,.051))
        for s in (-1,1):
            for j in range(2):
                y=-1.67-.062*j
                cyl(dark,(s*.061,y,.85),.018,.029)
                pipe(rubber,.007,(s*.061,y,.86),(s*.094,y,.877),(s*.231,y+.108*(-1)**j,.85),(s*.35,y+.14*(-1)**j,.758),(s*.388,y+.14*(-1)**j,.65))
        cyl(alloy,(0,-1.465,.807),.068,.096,1)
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
        cyl(self.copper,(.035,-1.918,.718),.074,.133,1,32)
        for y in (-1.854,-1.916,-1.974):
            cyl(alloy,(.035,y,.718),.085,.019,1,32)
        for i in range(20):
            a=tau*i/20
            cyl(alloy,(.035+.08*cos(a),-1.918,.718+.08*sin(a)),.009,.122,1,8)
        case(plastic,(.118,-1.9,.762),(.05,.06,.053))
        pipe(rubber,.011,(.119,-1.91,.775),(.15,-1.844,.815),(.29,-1.868,.788),(.432,-1.839,.77))
        case(plastic,(.032,-2.033,.766),(.38,.09,.037))
        for x in (-.12,.18):bolt(x,-2.033,.786)
        box(yellow,(.053,-2.034,.785),(.11,.04,.002))
        for j in range(4):box(rubber,(.053,-2.047+j*.008,.787),(.087,.003,.001))
        flush('Accessory drive | Alternator compressor and belts')

        # Air cleaner, ribbed duct and resonator.
        case(plastic,(-.584,-1.709,.842),(.223,.227,.058))
        for i in range(10):
            case(dark,(-.675+.02*i,-1.709,.872),(.009,.17,.012),.003)
        for y in (-1.79,-1.63):box(steel,(-.473,y,.835),(.012,.024,.044))
        pipe(plastic,.052,(-.57,-1.70,.811),(-.38,-1.63,.812),(-.342,-1.387,.831),(-.105,-1.379,.831),n=20)
        for j in range(11):
            cyl(rubber,(-.349,-1.588+j*.013,.822),.057,.008,1)
        for x in (-.295,-.206):
            cyl(steel,(x,-1.382,.831),.055,.013,0)
        case(plastic,(0,-1.379,.84),(.361,.165,.144),.022)
        for j in range(4):
            box(dark,(0,-1.437+j*.037,.913),(.291,.006,.003))
        # Raised lettering on the resonator.
        glyphs={'S':[7,4,7,1,7],'U':[5,5,5,5,7],'B':[6,5,6,5,6],'A':[2,5,7,5,5],'R':[6,5,6,5,5]}
        case(plastic,(0,-1.38,.917),(.214,.061,.009))
        for i,ch in enumerate('SUBARU'):
            for j,row in enumerate(glyphs[ch]):
                for k in range(3):
                    if row & (4>>k):box(ink,((4*i+k-11)*.007,-1.365-j*.007,.922),(.007,.007,.002))
        flush('Air cleaner and resonator')

        # Battery tray, terminals, hold-down bracket and fuse box.
        case(plastic,(.56,-1.93,.665),(.253,.292,.205))
        case(dark,(.56,-1.93,.769),(.266,.30,.027))
        case(plastic,(.56,-1.93,.784),(.25,.283,.012))
        for j in range(6):
            cyl(dark,(.548,-2.035+j*.042,.792),.015,.009)
        for s in (-1,1):
            y=-1.93+s*.101
            cyl(steel,(.469,y,.801),.018,.032)
            bolt(.474,y,.82)
        case(red,(.473,-2.031,.816),(.074,.073,.049))
        for a,b in [(.033,.006),(.006,.033)]:box(ink,(.473,-2.031,.841),(a,b,.002))
        box(ink,(.616,-1.994,.792),(.07,.1,.002))
        box(self.blue,(.616,-1.966,.794),(.066,.035,.002))
        for j in range(6):box(dark,(.616,-2.037+j*.007,.794),(.053,.002,.001))
        box(dark,(.565,-1.91,.801),(.30,.031,.018))
        for x in (.42,.703):bolt(x,-1.91,.813)
        flush('Battery')
        case(dark,(.547,-1.921,.649),(.251,.278,.033))
        for x in (.427,.667):
            box(plastic,(x,-1.921,.666),(.012,.274,.025))
        for i in range(5):
            box(plastic,(.547,-2.037+i*.058,.666),(.226,.013,.004))
        for x in (.455,.637):
            for y in (-2.038,-1.806):bolt(x,y,.668)
        flush('Battery tray')
        for s in (-1,1):
            y=-1.93+s*.101
            pipe(rubber,.011,(.411,y,.789),(.40,y,.77),(.4,-1.665,.74),(.345,-1.488,.76))
        flush('Battery harness')
        for s in (-1,1):
            y=-1.93+s*.101
            pipe(rubber,.011,(.465,y,.812),(.418,y,.818),(.411,y,.789))
        flush('Battery leads')
        case(plastic,(.59,-1.671,.767),(.222,.167,.178))
        case(dark,(.59,-1.671,.849),(.229,.178,.018))
        case(plastic,(.59,-1.671,.858),(.215,.169,.018))
        for j in range(3):box(dark,(.59,-1.71+j*.025,.868),(.16,.005,.004))
        flush('Fuse box')

        # Service points, hard lines, radiator support and bulkhead.
        case(tank,(.373,-1.39,.773),(.11,.119,.149))
        cap(.373,-1.39,.851,.037)
        cap(.337,-2.043,.745,.03)
        cap(-.426,-1.369,.877,.035,rubber)
        cyl(plastic,(.365,-1.768,.709),.032,.135)
        cap(.365,-1.768,.78,.038)
        case(tank,(-.594,-1.96,.736),(.125,.125,.129))
        cap(-.594,-1.96,.803,.036)
        pipe(steel,.007,(-.315,-1.87,.563),(-.34,-1.88,.689),(-.327,-1.918,.788))
        tube(yellow,[(-.327+.024*cos(i*tau/20),-1.918,.793+.024*sin(i*tau/20)) for i in range(21)],.006)
        pipe(rubber,.025,(.177,-1.963,.626),(.211,-2.058,.742),(.138,-2.186,.712),(.135,-2.215,.664))
        for s in (-1,1):
            for j in range(3):
                x=s*(.355+.018*j)
                pipe(steel,.005,(x,-1.59,.608),(x,-1.48,.779),(x,-1.262,.8+j*.025),(s*.14,-1.244,.81+j*.026))
            pipe(rubber,.015,(s*.665,-1.546,.811),(s*.534,-1.24,.816),(s*.19,-1.238,.805),(s*.16,-1.365,.663))
            bolt(s*.628,-1.43,.898,.015)
            case(dark,(s*.622,-1.328,.895),(.056,.157,.021))
            bolt(s*.622,-1.359,.908)
            box(rubber,(s*.477,-2.093,.683),(.04,.04,.031))
        for x in (.061,.277,-.381):bolt(x,-2.205,.747)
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

        rows=[]
        for j in range(15):
            y=-1.395-j*.05
            w=.59-.053*max(0,2-j)-.036*max(0,j-11)
            row=[skin(w*i/10,y) for i in range(-10,11)]
            if rows:
                for i in range(20):quad(self.felt,rows[-1][i],rows[-1][i+1],row[i+1],row[i])
            rows.append(row)
        for edge in [rows[0],rows[-1],*[ [row[i] for row in rows] for i in (0,-1)]]:
            tube(rubber,edge,.008)
        for j in (1,7,13):
            for i in (1,6,14,19):
                cyl(rubber,rows[j][i],.014,.012)
        for s in (-1,1):
            tube(self.paint,[skin(s*(.65-.044*max(0,i-10)),-1.39-i*.054,.017) for i in range(16)],.016)
            tube(self.paint,[skin(s*(.13+i*.04),-2.21+i*.006,.019) for i in range(10)],.015)
            tube(dark,[skin(s*.621,-1.24-i*.03,.016) for i in range(7)],.014)
        pipe(steel,.007,(-.032,-2.269,.792),(-.032,-2.269,.74),(.032,-2.269,.74),(.032,-2.269,.792))
        flush('Hood lining')
