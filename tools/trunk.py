"""Legacy sedan luggage compartment, Z-up. Fitting dimensions in donor mm."""
from math import sin, cos, pi, tau, sqrt
from collections import defaultdict
import struct
import hardware
from doors import islands


def build(d,buf,offset,data,node,material,box,quad,triangle,ring,flush):
    nodes=d['nodes']
    body=nodes[1]['children']
    lid=[]
    def read(index, fmt):
        a=d['accessors'][index]
        start=offset(a)
        return list(struct.iter_unpack(fmt,buf[start:start+a['count']*(12 if fmt=='<3f' else 4)]))

    # Keep the inner pressings and the skin together, retaining original UVs.
    for k in list(body):
        n=nodes[k]
        i=n.get('mesh')
        if i in (3,4) or n['name']=='Rear badge and display plate':
            lid.append(k)
        if i not in (11,12,17,23,30,33):
            continue
        fixed=[]
        moving=[]
        for prim in d['meshes'][i]['primitives']:
            pts=read(prim['attributes']['POSITION'],'<3f')
            bins=defaultdict(list)
            for g in islands(read(prim['indices'],'<3I')):
                first=min(min(t) for t in g)
                # Replace the solid carpet plane and the donor's rigid hinge proxies.
                if (i==11 and first==78) or (i==17 and 659<=first<=803):
                    continue
                y=min(pts[v][1] for t in g for v in t)
                z=min(pts[v][2] for t in g for v in t)
                on_lid=(i==30 and y>1.96 or i==11 and first>=814 or
                        i in (12,23) and y>2.47 and z>.8 or i==33 and first in (862,866,874,878))
                bins[on_lid].extend(v for t in g for v in t)
            for flag,ids in bins.items():
                (moving if flag else fixed).append(dict(prim,indices=data(ids,True)))
        if moving and not fixed:
            lid.append(k)
        else:
            assert fixed
            d['meshes'][i]['primitives']=fixed
            if moving:
                node('Lid | donor '+str(i),moving)
                lid.append(body[-1])

    felt=material('Boot | graphite felt','38393d',0,.97)
    pile=material('Boot | carpet','46474b',0,.94)
    dark=material('Boot | charcoal ABS','202127',0,.6)
    foam=material('Boot | tool carrier','34353a',0,.86)
    black=material('Boot | EPDM','101114',0,.8)
    tread=material('Boot | spare rubber','202124',0,.71)
    steel=material('Boot | galvanized steel','a6abb0',.66,.35)
    bright=material('Boot | polished edges','d3d5d6',.81,.22)
    iron=material('Boot | phosphate','4d5054',.49,.47)
    rim=material('Boot | black enamel','262934',.47,.31)
    yellow=material('Boot | service yellow','e3ad2d',.13,.37)
    lens=material('Boot | warm lamp','ffebc1',0,.2,1,None,1.)
    paint=25
    def p(x,y,z):
        return x*.001,y*.001,z*.001
    def cad(m,name,c,k=1,axis=2,a=0):
        size=(k,)*3 if isinstance(k,(float,int)) else k
        hardware.fit(triangle,m,name,p(*c),p(*size),a,axis)
    def block(m,c,size):
        box(m,p(*c),p(*size))
    def soft(m,c,size):
        cad(m,'switch_key',c,(size[0]/22,size[1]/13,size[2]/8))
    def wheel(m,profile,n=80):
        ring(m,lambda z,r,t:p(r*cos(t),2000+r*sin(t),z),profile,n=n)
    def rod(m,a,b,r,n=16):
        v=[u-w for u,w in zip(b,a)]
        def norm(vec):
            length=sqrt(sum(k*k for k in vec))
            return [k/length for k in vec]
        def cross(q,w):
            return [q[j-2]*w[j-1]-q[j-1]*w[j-2] for j in range(3)]
        u=norm(v)
        w=norm(cross(u,(0,0,1) if abs(u[2])<.9 else (0,1,0)))
        h=cross(u,w)
        ring(m,lambda t,r,ang:p(*(a[j]+v[j]*t+r*(w[j]*cos(ang)+h[j]*sin(ang)) for j in range(3))),
             [(0,0),(0,r),(1,r),(1,0)],n=n)
    def line(m,path,r,n=12):
        for a,b in zip(path,path[1:]):
            rod(m,a,b,r,n)
    def bend(m,path,w,h):
        # Round the elbows, then sweep a single pressed rectangular section.
        for _ in range(3):
            path=[path[0]]+[tuple(t*a+(1-t)*b for a,b in zip(u,v))
                for u,v in zip(path,path[1:]) for t in (.75,.25)]+[path[-1]]
        prev=None
        profile=[(-w+4,-h),(w-4,-h),(w,-h+4),(w,h-4),(w-4,h),(-w+4,h),(-w,h-4),(-w,-h+4)]
        for j,(x,y,z) in enumerate(path):
            a=path[max(j-1,0)]
            b=path[min(j+1,len(path)-1)]
            dy,dz=b[1]-a[1],b[2]-a[2]
            length=sqrt(dy*dy+dz*dz)
            row=[p(x+u,y+dz*v/length,z-dy*v/length) for u,v in profile]
            for k in range(len(row)):
                if prev:
                    quad(m,prev[k-1],prev[k],row[k],row[k-1])
                if j==0 or j==len(path)-1:
                    triangle(m,p(x,y,z),row[k-1],row[k])
            prev=row

    def lettering(m,label,point,size):
        from cockpit import FONT
        step=size/7
        for i,ch in enumerate(label):
            if ch==' ':
                continue
            for col,mask in enumerate(bytes.fromhex(FONT[ch])):
                for row in range(7):
                    if mask & (1<<row):
                        u=step*((i-len(label)/2)*6+col)
                        v=step*(3-row)
                        quad(m,*(point(u+a*step,v+b*step) for a,b in ((0,0),(1,0),(1,1),(0,1))))

    def group(name,children):
        for k in children:
            body.remove(k)
        body.append(len(nodes))
        nodes.append(dict(name=name,children=children))

    # Fixed floor surround, rear bulkhead, threshold and compressed rubber.
    block(felt,(0,1427,589),(1280,277,25))
    for s in (-1,1):
        block(felt,(s*574,1983,586),(303,837,30))
        block(dark,(s*429,1975,515),(16,828,162))
        block(felt,(s*591,2232,674),(280,334,155))
        soft(dark,(s*512,2192,748),(133,240,23))
        for y in (2095,2289):
            cad(iron,'screw',(s*512,y,760),6)
        for y in (1640,2290):
            soft(dark,(s*457,y,602),(60,85,11))
            line(steel,[(s*457,y-18,605),(s*447,y-18,626),(s*447,y+18,626),(s*457,y+18,605)],4)
        line(black,[(s*606,2077,1107),(s*640,2130,1090),(s*617,2354,1064),
                    (s*578,2403,1024),(s*519,2432,872),(s*440,2454,735),(s*411,2455,726),(0,2455,726)],10)
    block(dark,(0,1565,507),(860,16,182))
    block(dark,(0,1990,409),(860,842,14))
    block(dark,(0,2384,559),(864,24,306))
    soft(dark,(0,2421,719),(877,68,22))
    for j in range(-19,20):
        if abs(j)>2:
            block(iron,(j*21,2418,730),(5,47,3))
    soft(black,(0,2427,729),(113,61,9))
    cad(steel,'boot_bracket',(0,2427,735))
    for x in (-38,38):
        cad(bright,'screw',(x,2427,740),7)
    line(bright,[(-14,2427,732),(-14,2427,756),(14,2427,756),(14,2427,732)],5)
    # Trim on the seat backs and the two small side compartments.
    soft(felt,(0,1390,846),(951,45,457))
    for s in (-1,1):
        soft(dark,(s*380,1413,918),(96,24,66))
        rod(steel,(s*356,1428,913),(s*403,1428,913),5)
        for y in range(2120,2280,26):
            for sign in (-1,1):
                line(black,[(s*445,y,610),(s*443,y+sign*45,712)],2,6)
        rod(black,(s*442,2075,711),(s*442,2330,711),5)
        for y in (2075,2330):
            rod(iron,(s*438,y,710),(s*471,y,710),8)
    flush('Boot | loading sill and hooks')

    # Lamp under the parcel shelf, with a separate illuminated diffuser.
    soft(dark,(0,2020,1090),(165,68,36))
    soft(steel,(0,2027,1074),(133,46,9))
    flush('Boot | lamp bezel')
    soft(lens,(0,2028,1068),(123,42,12))
    flush('Boot/Lamp')

    # Hinges and the harness are in the same local frame as the deck lid.
    for s in (-1,1):
        x=s*554
        cad(paint,'boot_bracket',(x,2020,1110),1,0)
        rod(steel,(x-37,2037,1135),(x+37,2037,1135),11)
        cad(steel,'bolt',(x+37,2037,1135),12,0)
        rod(paint,(x-26,2037,1135),(x+26,2037,1135),19)
    for y,z in ((1980,1074),(1994,1064)):
        rod(iron,(-554,y,z),(554,y,z),4)
    flush('Boot | hinge pins and torsion rods')
    for s in (-1,1):
        x=s*554
        path=[(x,2037,1135),(x,1985,1054),(x,1985,996),(x,2005,969),
              (x,2042,955),(x,2090,964),(x,2165,1024),(x,2235,1078)]
        bend(paint,path,19,17)
        bend(iron,[(x-s*18,y,z) for _,y,z in path],5,9)
        cad(paint,'boot_bracket',(x,2224,1060),1,2,pi/2)
        for y in (2186,2262):
            cad(steel,'bolt',(x,y,1057),(9,9,-9))
        if s<0:
            bend(black,[(x+28,y,z-4) for _,y,z in path]+[(x+25,2340,1045),(x+44,2407,948)],7,7)
            for y,z in ((1986,1022),(2092,967),(2170,1028)):
                soft(dark,(x+7,y,z),(62,16,38))
        for y,z in [(2130,1079),(2320,1058)]:
            cad(black,'screw',(s*470,y,z),9)
    flush('Lid | hinge arms and loom')
    lid.append(body[-1])

    # Trunk lining with a row of push rivets and recessed closing pull.
    soft(felt,(0,2253,1063),(1024,328,28))
    soft(felt,(0,2405,901),(849,33,315))
    for x in (-387,-198,0,198,387):
        for z in (782,1018):
            rod(black,(x,2380,z),(x,2391,z),9)
            rod(iron,(x,2379,z),(x,2380,z),5)
        for y in (2130,2353):
            cad(black,'screw',(x,y,1048),8)
    soft(dark,(283,2382,853),(183,32,74))
    soft(black,(283,2367,853),(149,12,45))
    rod(iron,(212,2359,835),(354,2359,835),8)
    soft(dark,(0,2407,775),(120,63,76))
    soft(black,(0,2415,739),(98,55,14))
    cad(steel,'door_lock',(0,2415,729),1,2,pi/2)
    for x,y in ((-25,2405),(25,2405),(0,2429)):
        cad(iron,'screw',(x,y,726),6)
    rod(steel,(16,2426,716),(16,2426,736),7)
    for x in (-48,48):
        rod(iron,(x,2373,772),(x,2387,772),6)
        rod(bright,(x,2371,772),(x,2374,772),3)
    flush('Lid | liner latch and grab handle')
    lid.append(body[-1])
    # Pivoting fork with two toes and a domed rivet.
    rod(iron,(16,2426,715),(16,2426,724),13)
    for dy in (-9,9):
        soft(iron,(3,2426+dy,719),(32,8,9))
    cad(bright,'bolt',(16,2426,715),(6,6,-6))
    flush('Boot/Catch')
    lid.append(body[-1])
    group('Boot/Lid',lid)

    # Hinged carpet board, pull strap and the crank secured underneath.
    block(pile,(0,1967,606),(840,800,21))
    for s in (-1,1):
        rod(felt,(s*416,1571,615),(s*416,2364,615),4)
        rod(felt,(s*416,2364,615),(0,2364,615),4)
        soft(black,(s*200,1945,590),(33,73,13))
        rod(iron,(s*200,1920,582),(s*200,1970,582),6)
    line(steel,[(-307,1945,586),(254,1945,586),(254,2036,586),(365,2036,586)],6)
    rod(dark,(273,2036,586),(360,2036,586),11)
    soft(dark,(0,2180,617),(153,80,10))
    soft(black,(0,2180,622),(117,57,6))
    for s in (-1,1):
        block(iron,(s*54,2181,632),(10,18,18))
    soft(foam,(0,2181,643),(115,24,12))
    for s in (-1,1):
        for j in range(65):
            block(foam,(s*405,1582+j*12,617),(2,8,1))
        for j in range(34):
            block(foam,(s*(6+j*12),2351,617),(8,2,1))
    lettering(iron,'LEGACY',lambda u,v:p(-u,2074-v,617.6),32)
    flush('Boot/Floor')
    # Temporary spare. A dished, pierced steel wheel under the carrier.
    wheel(black,[(412,0),(412,340),(431,346),(580,346),(581,337),(430,328),(420,0)])
    wheel(tread,[(422,205),(416,250),(421,290),(440,314),(460,320),(534,320),
                 (548,314),(565,290),(573,253),(570,214),(560,196),(434,196),(422,205)],112)
    for r,z in [(221,570),(229,571),(263,570),(285,565)]:
        wheel(black,[(z,r-2),(z+3,r),(z,r+2)])
    for j in range(92):
        a=tau*j/92
        for sign in (-1,1):
            ring(black,lambda z,r,t:p(r*cos(t+.0009*z*sign),2000+r*sin(t+.0009*z*sign),z),
                 [(497,318),(501,322),(536,322),(541,318)],a,a+.046,2)
    wheel(rim,[(433,207),(430,172),(442,152),(442,140),(447,140),(466,176),(564,183),
               (574,192),(574,210),(568,214),(559,206),(553,193),(443,190),(433,207)])
    wheel(steel,[(573,196),(575,197),(575,201),(573,202)])
    cad(iron,'boot_disc',(0,2000,443))
    rod(steel,(0,2000,418),(0,2000,463),10)
    cad(steel,'washer',(0,2000,455),29)
    cad(black,'nut',(0,2000,455),21)
    soft(yellow,(0,2000,475),(94,26,16))
    for j in range(5):
        a=tau*j/5
        x,y=55*cos(a),2000+55*sin(a)
        ring(steel,lambda z,r,t:p(x+r*cos(t),y+r*sin(t),z),[(447,8),(449,10),(447,12)],n=20)
    rod(black,(142,2074,446),(150,2078,495),6)
    lettering(foam,'TEMPORARY USE ONLY',lambda u,v:p((255+v)*sin(u/255),2000-(255+v)*cos(u/255),575),17)
    lettering(foam,'TEMPORARY USE ONLY',lambda u,v:p(-(255+v)*sin(u/255),2000+(255+v)*cos(u/255),575),15)
    for a in (0,pi):
        ring(yellow,lambda z,r,t:p(r*cos(t),2000+r*sin(t),z),[(574,236),(574,254)],a-.35,a+.35,24)
        for k in range(-5,6):
            t=a+k*.052
            ring(black,lambda z,r,t:p(r*cos(t),2000+r*sin(t),z),[(575,239),(575,251)],t,t+.012,1)
    flush('Boot/Wheel')

    wheel(foam,[(478,0),(478,166),(493,174),(570,177),(575,180),(575,189),(565,190),
                (559,165),(489,162),(489,0)])
    wheel(dark,[(571,171),(576,175),(576,183),(572,187)])
    # Folded scissor jack, threaded spindle, saddle and socket.
    cad(iron,'boot_base',(0,2000,495))
    for s in (-1,1):
        for v in (-1,1):
            for face in (-1,1):
                cad(steel,'boot_arm',(s*68,2000+face*(27+v*4),530+v*15),1,1,-s*v*.217)
        rod(iron,(s*136,1961,530),(s*136,2039,530),11)
        cad(bright,'bolt',(s*136,2039,530),9,1)
        rod(iron,(0,1960,530+s*30),(0,2040,530+s*30),8)
    rod(iron,(-150,2000,530),(148,2000,530),7)
    for x in range(-126,128,5):
        rod(steel,(x,2000,530),(x+2,2000,530),8,10)
    soft(dark,(0,2000,565),(75,72,12))
    for y in (1976,2024):
        block(iron,(0,y,574),(68,11,11))
    cad(steel,'boot_eye',(152,2000,530),.52,2,pi)
    # Tow eye, wheel brace and retaining clips.
    cad(steel,'boot_eye',(-84,2088,524))
    rod(iron,(6,2088,524),(73,2088,524),10)
    for x in range(18,73,4):
        rod(bright,(x,2088,524),(x+2,2088,524),11)
    line(bright,[(-112,1944,515),(-92,1902,515),(99,1902,515)],8)
    rod(iron,(-118,1956,515),(-104,1926,515),14,6)
    for x,y in [(-44,2088),(38,1902),(-55,1902)]:
        soft(dark,(x,y,512),(22,46,46))
    flush('Boot/Tray')
