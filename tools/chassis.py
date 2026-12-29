"""BL5 5MT visual running gear. Coordinates in donor mm, +Y aft, +Z up."""
from math import cos,sin,pi,tau,sqrt
import hardware


def strip(d,parts,data):
    # The donor mixes dampers with fans, door seals and bumper brackets.
    # Split by connected islands before the surface refinements reorder indices.
    for i in (9,10,17,28):
        kept=[]
        for j,(tris,b,_) in enumerate(parts(i)):
            x,y,z,X,Y,Z=b
            replace=(i==9 and y>-2.05 and Z<.88 or
                     i==10 and j!=0 or
                     i==17 and y>-1.6 and Y<1.8 and z<.41 and Z<.88
                     and (Y < -1.32 or y>1.24) and min(abs(x),abs(X))<.8 or
                     i==28 and j not in (14,15,20,123,124,127,128))
            if not replace:
                kept.extend(k for t in tris for k in t)
        assert kept
        d['meshes'][i]['primitives'][0]['indices']=data(kept,True)


def smooth(batches):
    # Average normals on the same curvature patch only. Keep the flats of nuts,
    # sharp machining edges and the cut ends of tubes distinct.
    from collections import defaultdict
    for m,pairs in batches.items():
        neighbors=defaultdict(set)
        for v,n in pairs:
            neighbors[v].add(n)
        cache={}
        for i,key in enumerate(pairs):
            v,n=key
            if len(neighbors[v])<2:
                continue
            if key not in cache:
                x,y,z=n
                normals=[q for q in neighbors[v] if x*q[0]+y*q[1]+z*q[2]>.875]
                total=tuple(map(sum,zip(*normals)))
                length=sqrt(sum(k*k for k in total))
                cache[key]=v,tuple(k/length for k in total)
            pairs[i]=cache[key]


def build(d,material,quad,triangle,ring,flush,batches):
    nodes=d['nodes']
    body=nodes[1]['children']
    groups=[]
    def emit(name):
        smooth(batches)
        flush('Gear | '+name)
        groups.append(body.pop())

    cast=material('Chassis | sand cast alloy','888e92',.63,.43)
    alloy=material('Chassis | machined aluminium','b6bdc2',.69,.32)
    zinc=material('Chassis | zinc fastener','bdc1bb',.72,.29)
    dark=material('Chassis | phosphate','35383c',.48,.47)
    steel=material('Chassis | subframe e-coat','22262c',.46,.38)
    arm=material('Chassis | forged aluminium','777f85',.62,.39)
    rust=material('Chassis | copper locknut','96613a',.6,.47)
    rubber=material('Chassis | CV rubber','17191e',0,.67)
    hose=material('Chassis | braided hose','313435',.11,.65)
    chrome=material('Chassis | ground piston','d0d5da',.88,.18)
    pipe=material('Chassis | heated stainless','8c8173',.73,.41)
    weld=material('Chassis | weld bead','725541',.58,.42)
    shell=material('Chassis | silencer skin','9a9d9c',.73,.34)
    foil=material('Chassis | embossed shield','676d72',.57,.54)
    yellow=material('Chassis | inspection paint','dfb54b',.15,.42)
    blue=material('Chassis | marking blue','3b7494',.1,.42)
    floor=material('Chassis | underseal','303237',.13,.77)

    def p(x,y,z):return x*.001,y*.001,z*.001
    def cad(m,name,c,k=1,axis=2,a=0):
        k=(k,)*3 if isinstance(k,(float,int)) else k
        hardware.fit(triangle,m,name,p(*c),p(*k),a,axis)
    def soft(m,c,size):
        cad(m,'switch_key',c,(size[0]/22,size[1]/13,size[2]/8))
    def bolt(c,r=11,axis=2,side=-1,m=zinc):
        cad(m,'bolt',c,(r,r,r*side),axis)
    def unit(v):
        n=sqrt(sum(k*k for k in v))
        return tuple(k/n for k in v)
    def cross(a,b):
        return tuple(a[j-2]*b[j-1]-a[j-1]*b[j-2] for j in range(3))
    def mix(a,b,t):return tuple(x+t*(y-x) for x,y in zip(a,b))
    def tube(m,path,r,n=12,rounds=0):
        for _ in range(rounds):
            path=[path[0]]+[mix(a,b,t) for a,b in zip(path,path[1:]) for t in (.25,.75)]+[path[-1]]
        prev=None
        for i,c in enumerate(path):
            v=unit(tuple(b-a for a,b in zip(path[max(i-1,0)],path[min(i+1,len(path)-1)])))
            if not i:
                h=(0,0,1) if abs(v[2])<.9 else (0,1,0)
            w=unit(cross(v,h))
            h=cross(w,v)
            row=[p(*(c[j]+r*(w[j]*cos(k*tau/n)+h[j]*sin(k*tau/n)) for j in range(3))) for k in range(n)]
            for k in range(n):
                if prev:quad(m,prev[k-1],prev[k],row[k],row[k-1])
                if i in (0,len(path)-1):triangle(m,p(*c),row[k-1],row[k])
            prev=row
    def rod(m,a,b,r,n=18):tube(m,[a,b],r,n)
    def turn(m,c,profile,axis=1,n=36,aspect=1):
        def point(u,r,a):
            x,z=r*cos(a),r*sin(a)*aspect
            v=((u,x,z),(x,u,z),(x,z,u))[axis]
            return p(*(a+b for a,b in zip(c,v)))
        ring(m,point,profile,n=n)
    def collar(m,c,r,length,axis=1):
        a=length/2
        turn(m,c,[(-a,r-4),(-a,r),(-a+1,r+1),(a-1,r+1),(a,r),(a,r-4)],axis,24)
    def bolts(y,z,r,count,side=-1):
        for j in range(count):
            a=tau*(j+.5)/count
            bolt((r*cos(a),y,z+r*sin(a)),10,1,side)
    def bush(c,r=1,axis=2):
        cad(rubber,'gear_bush',c,r,axis)
        collar(arm,c,33*r,38*r,axis)
        v=list(c)
        v[axis]-=25*r
        bolt(v,14*r,axis)
        v[axis]+=50*r
        cad(zinc,'nut',v,13*r,axis)
        u=list(v)
        u[axis]+=17*r
        rod(dark,v,u,6*r)
        for k in range(3):
            u[axis]-=1.6*r
            collar(arm,u,6*r,.9*r,axis)

    # Longitudinal case. Front differential below the clutch, transfer case aft.
    turn(cast,(0,0,490),[(-1558,0),(-1558,195),(-1545,204),(-1526,204),
         (-1524,190),(-1440,184),(-1342,152),(-1290,134),(-1290,0)],n=52)
    collar(alloy,(0,-1535,490),206,14)
    bolts(-1527,490,190,12,1)
    for j in range(14):
        a=j*tau/14
        tube(arm,[(r*cos(a),y,490+r*sin(a)) for r,y in [(190,-1526),(182,-1444),(149,-1342),(130,-1297)]],6,8)
    turn(cast,(0,-1426,345),[(-198,0),(-198,60),(-161,70),(-113,90),(-76,119),
        (74,119),(108,98),(157,67),(198,60),(198,0)],0,40)
    for s in (-1,1):
        collar(dark,(s*186,-1426,345),62,14,0)
        for j in range(6):
            a=tau*j/6
            bolt((s*194,-1426+51*cos(a),345+51*sin(a)),8,0,s)
    cad(steel,'gear_plug',(0,-1426,226),1,2)
    for s in (-1,1):
        for y in (-1500,-1370):
            rod(arm,(s*154,y,356),(s*100,y,275),8,10)
            bolt((s*106,y,269),10)
    emit('Bellhousing and front final drive')

    for a,b,z,r in [(-1340,-872,400,141),(-868,-696,396,113),(-690,-466,365,89)]:
        turn(cast,(0,0,z),[(a,0),(a,r),(a+15,r),(a+22,r-8),(b-27,r*.78),
             (b-16,r*.82),(b,r*.82),(b,0)],aspect=1.14)
        for j in range(1,6):
            t=j/6
            y=a+(b-a)*t
            rad=(r-7)*(1-t)+r*.79*t
            turn(arm,(0,y,z),[(-5,rad-4),(-4,rad+5),(4,rad+5),(5,rad-4)],aspect=1.14)
        for j in range(10):
            ang=tau*j/10
            rod(arm,((r-5)*cos(ang),a+9,z+(r-5)*sin(ang)*1.14),
                (r*.79*cos(ang),b-9,z+r*.79*sin(ang)*1.14),5,8)
        bolts(b,z,r*.76,9,1)
        soft(arm,(0,(a+b)/2,z-r*.97),(28,b-a,24))
        for y in range(a+25,b,74):bolt((0,y,z-r*.97-12),8)
    for s in (-1,1):
        soft(cast,(s*97,-1050,349),(37,318,86))
        for y in range(-1190,-885,55):
            bolt((s*102,y,311),9)
        tube(dark,[(s*96,-1000,434),(s*141,-941,473),(s*105,-717,474),(s*47,-477,442)],7,12,2)
    soft(steel,(0,-660,270),(172,113,26))
    soft(rubber,(0,-660,245),(144,87,36))
    cad(steel,'gear_brace',(0,-660,227), (1.41,1.3,1))
    for x in (-284,-55,55,284):bolt((x,-660,214),13)
    cad(dark,'gear_plug',(0,-1118,248))
    rod(arm,(0,-513,329),(0,-425,329),55)
    collar(rubber,(0,-434,329),56,22)
    # Selector shaft, stay, clevis and rubber dust cover.
    for x in (43,83):
        tube(arm if x==43 else steel,[(x,-759,443),(x,-613,462),(x,-473,432),(x,-177,412),(24,-123,405)],11,14,2)
    soft(arm,(39,-555,451),(41,82,35))
    rod(zinc,(11,-552,451),(67,-552,451),9)
    for k in range(9):
        collar(rubber,(43,-448+k*8,432-k*.65),20-k*.6,5)
    soft(dark,(24,-123,405),(91,74,25))
    for x in (-7,55):bolt((x,-123,392),9)
    turn(rubber,(24,-123,419),[(0,31),(6,34),(11,24),(15,30),(19,19),(26,16)],2)
    for y in (-1277,-964,-734):
        for s in (-1,1):
            collar(arm,(s*119,y,401),16,23,0)
            bolt((s*130,y,401),9,0,s)
    emit('5MT ribbed case centre differential and mount')

    # Two propeller shaft tubes, support bearing, flange and cruciform joints.
    for a,b in [(-355,315),(441,1185)]:
        turn(steel,(0,0,329),[(a,0),(a,30),(a+25,39),(b-25,39),(b,30),(b,0)])
        for y in (a+29,b-29):
            collar(dark,(0,y,329),41,7)
        soft(zinc,(0,a+111,290),(25,49,3))
    for y in (-390,387,1234):
        for k in (-1,1):
            soft(dark,(k*34,y-23,329),(19,75,47))
            soft(dark,(0,y+23,329+k*34),(47,75,19))
            rod(steel,(0,y+k*39,329),(0,y+k*61,329),43)
        rod(arm,(-48,y,329),(48,y,329),16)
        rod(arm,(0,y,281),(0,y,377),16)
        for x in (-45,45):collar(zinc,(x,y,329),19,5,0)
    soft(steel,(0,275,392),(206,53,21))
    for x in (-78,78):
        soft(steel,(x,275,356),(24,49,67))
        bolt((x,250,352),11,1)
    for r in (45,54,60):
        collar(dark,(0,275,329),r,42)
    for y in (-390,387,1234):
        for x in (-1,1):
            rod(dark,(x*45,y,329),(x*51,y,329),16)
            collar(zinc,(x*51,y,329),14,4,0)
            bolt((x*54,y,329),8,0,x)
            bolt((0,y,329+45*x),9,2,x)
    for y in (70,944):
        collar(zinc,(0,y,329),40,6)
        collar(blue,(0,y+7,329),40,4)
    for x in (-85,85):bolt((x,275,382))
    collar(rubber,(0,275,329),61,38)
    collar(arm,(0,275,329),66,35)
    for y in (1290,1302):
        cad(dark,'gear_flange',(0,y,329),1,1)
    for x in (-30,30):
        for z in (299,359):bolt((x,1284,z),9,1)
    emit('Propeller shaft and carrier bearing')

    turn(dark,(0,0,337),[(1308,0),(1308,61),(1340,66),(1380,73),(1430,105),
        (1460,128),(1550,131),(1600,114),(1600,0)],n=40)
    turn(arm,(0,1600,337),[(0,0),(0,128),(12,128),(22,112),(48,97),(48,0)])
    bolts(1615,337,116,10,1)
    for x in range(-80,81,20):
        soft(cast,(x,1647,337),(8,19,2*sqrt(98**2-x*x)))
    for z in (284,390):cad(zinc,'gear_plug',(28,1658,z),1,1)
    for s in (-1,1):
        rod(dark,(s*62,1510,337),(s*173,1510,337),69)
        collar(arm,(s*151,1510,337),78,14,0)
        for j in range(6):
            a=j*tau/6
            bolt((s*160,1510+65*cos(a),337+65*sin(a)),8,0,s)
        soft(steel,(s*133,1620,379),(121,67,48))
        bush((s*179,1620,379),1,1)
    emit('Rear final drive finned cover and plugs')

    # Separate inner/outer joints, pleated boots, splined stubs and hubs.
    for s in (-1,1):
        for rear,y in enumerate((-1450,1510)):
            z=337
            rod(dark,(s*130,y,z),(s*831,y,z),17)
            for x in (350,516,639):
                collar(arm,(s*x,y,z),18,8,0)
            for x,v in ((172,1),(792,-1)):
                turn(dark,(s*x,y,z),[(s*v*d,r) for d,r in
                    [(0,18),(1,47),(8,52),(73,52),(80,48),(86,20)]],0)
                profile=[(s*v*71,46),(s*v*79,49)]
                for k in range(6):
                    a=81+k*13
                    b=48-4*k
                    profile.extend([(s*v*a,b-9),(s*v*(a+5),b),(s*v*(a+8),b)])
                profile.extend([(s*v*162,21),(s*v*175,20),(s*v*175,16)])
                turn(rubber,(s*x,y,z),profile,0,24)
                for depth,r in [(77,51),(168,22)]:
                    collar(zinc,(s*(x+depth*v),y,z),r,6,0)
            soft(arm,(s*755,y,342),(72,113,193))
            rod(cast,(s*753,y,337),(s*817,y,337),65)
            for k in range(4):
                a=tau*k/4+.68
                bolt((s*719,y+53*cos(a),337+54*sin(a)),10,0,-s)
            # Strut, bump stop, isolators, spring and independent damper piston.
            x=632 if rear else 656
            cy=y-80 if rear else y
            top=728 if rear else 870
            foot=229 if rear else 341
            base=(s*(x+43),cy,foot)
            end=(s*(x-49),cy+40,top)
            def axis(t):return mix(base,end,t)
            rod(steel,base,axis(.62),32)
            rod(chrome,axis(.60),end,13)
            for k in range(11):
                rod(rubber,axis(.584+k*.022),axis(.600+k*.022),32-k*.4)
            rod(yellow,axis(.827),axis(.87),26)
            for t in (.414,.92):
                rod(steel,axis(t-.01),axis(t+.017),85)
                rod(rubber,axis(t+.017),axis(t+.026),76)
            turns=5.5 if rear else 6
            helix=[]
            for j in range(193):
                a=turns*tau*j/192
                u,v,h=axis(.44+j*.46/192)
                helix.append((u+65*cos(a),v+65*sin(a),h+s*10*cos(a)))
            tube(dark,helix,9,10)
            tube(blue if rear else yellow,helix[72:76],9.6,10)
            rod(arm,axis(.95),end,79)
            for j in range(3):
                a=tau*j/3
                bolt((end[0]+57*cos(a),end[1]+57*sin(a),top),10,2,1)
            for dz in (38,96):
                soft(steel,(s*721,cy,foot+dz),(74,68,34))
                bolt((s*686,cy,foot+dz),14,0,-s)
            # Flexible hose and sensor loom follow the uprights.
            for k in (0,1):
                tube(hose if k else rubber,[(s*778,y+112,336+k*20),(s*689,y+157,388),
                     (s*630,cy+105,518),(s*574,cy+38,568),(s*495,cy+66,543)],5 if k else 7,10,2)
            soft(zinc,(s*649,cy+86,483),(32,35,12))
            # Locking collars and line clips on the damper casing.
            for t in (.23,.38,.55):
                rod(arm,axis(t),axis(t+.012),34)
            tube(steel,[axis(.28),(s*637,cy+56,foot+102),(s*634,y+53,418)],10)
            for x1 in (s*691,s*746):
                for h in (foot+38,foot+96):
                    cad(dark,'nut',(x1,cy,h),(12,12,12*s),0)
            emit(('Rear strut and driveshaft ' if rear else 'Front strut and driveshaft ')+str(s))

        # MacPherson lower wishbone, pressed stays, ball joint.
        cad(arm,'gear_arm',(s*304,-1517,207),(s*1.52,1.34,1))
        for x,y in [(377,-1451),(724,-1442),(403,-1206)]:
            bush((s*x,y,207),1.08)
        for dx in (0,1):
            a,b=[((s*363,-1474,192),(s*725,-1448,192)),
                 ((s*402,-1201,192),(s*678,-1430,192))][dx]
            rod(arm,a,b,6,10)
        soft(steel,(s*376,-1450,231),(98,103,23))
        for y in (-1488,-1414):bolt((s*378,y,218),10)
        rod(arm,(s*724,-1442,204),(s*755,-1450,290),21)
        turn(rubber,(s*724,-1442,228),[(0,31),(6,34),(11,23),(15,29),(25,21)],2,24)
        tube(steel,[(s*398,-1206,209),(s*338,-1112,229),(s*267,-871,232)],24,12,2)
        soft(steel,(s*399,-1205,236),(117,106,32))
        for x in (356,441):bolt((s*x,-1204,220),12)
        emit('Forged front wishbone '+str(s))

        # Rear multilink: trailing arm, lateral links, toe adjuster and upper arm.
        for j,(a,b,r) in enumerate([
              ((670,1010,260),(721,1508,221),31),
              ((266,1593,218),(724,1580,218),23),
              ((322,1374,251),(717,1427,245),17),
              ((330,1435,447),(728,1515,428),23),
              ((309,1637,441),(728,1515,428),22)]):
            u,v=[(s*x,y,z) for x,y,z in (a,b)]
            rod(arm if j in (1,3,4) else steel,u,v,r)
            for c in (u,v):bush(c,.89,0 if j==0 else 1)
            if j==2:
                rod(zinc,mix(u,v,.34),mix(u,v,.58),19,6)
            if j==1:
                for dz in (-18,18):
                    rod(cast,(s*292,1593,218+dz),(s*705,1580,218+dz),12)
        soft(steel,(s*665,1010,301),(90,146,34))
        for y in (955,1065):bolt((s*661,y,284))
        rod(steel,(s*628,1430,236),(s*720,1508,237),17)
        emit('Rear lateral toe upper and trailing arms '+str(s))

    # Cradles and mounts.
    for s in (-1,1):
        tube(steel,[(s*395,-1544,263),(s*362,-1440,237),(s*266,-1360,222),
                    (s*127,-1340,208),(0,-1340,208)],42,14,2)
        tube(steel,[(s*396,-1527,254),(s*412,-1691,278),(s*377,-1965,243)],32,12,2)
        from body_datums import point
        for key in (105,81,100,102):
            x,y,z=point(key,s)
            bush((x,y,z-38),1.46)
            if key in (105,81):
                tube(steel,[(x,y,z-38),(s*413,y,311),(s*395,y,253)],34,16,1)
        a,b=[point(k,s) for k in (100,102)]
        tube(steel,[(a[0],a[1],a[2]-38),(s*360,1360,316),(s*304,1480,287),
                    (s*328,1648,295),(b[0],b[1],b[2]-38)],44,16,2)
        for y in (1370,1620):
            rod(steel,(s*312,y,238),(s*315,y,437),31)
            soft(dark,(s*308,y,288),(95,104,31))
        for y,z in ((1340,369),(1660,352)):
            tube(steel,[(s*383,y,z),(s*219,y,z+22),(s*137,y,z+54),(0,y,z+54)],32,14,2)
    emit('Front and rear crossmembers')

    # Hydraulic rack, bellows and tie rods.
    rod(cast,(-431,-1278,311),(431,-1278,311),31)
    for s in (-1,1):
        rod(zinc,(s*420,-1278,311),(s*733,-1332,308),11)
        profile=[]
        for k in range(13):
            r=27-k*.8
            profile.extend([(s*(411+12*k),r),(s*(417+12*k),r+6)])
        turn(rubber,(0,-1288,311),profile,0,22)
        collar(steel,(s*391,-1278,311),37,17,0)
        bush((s*728,-1332,308),.72)
    rod(dark,(-338,-1278,296),(-393,-1090,672),17)
    rod(arm,(-393,-1090,672),(-401,-1032,698),13)
    for dz in (-1,1):
        soft(dark,(-393+dz*18,-1091,668),(12,42,49))
    rod(zinc,(-420,-1089,675),(-363,-1089,675),9)
    bolt((-364,-1089,675),10,0,1)
    for y,z in [(-1250,352),(-1116,620)]:
        soft(arm,(-372,y,z),(58,46,46))
        bolt((-347,y,z),11,0,1)
    for s in (-1,1):
        rod(arm,(s*729,-1332,308),(s*750,-1431,315),16)
        rod(dark,(s*634,-1397,418),(s*693,-1446,419),14)
        rod(dark,(s*634,1529,418),(s*680,1467,421),14)
    for z in (331,347):
        tube(zinc,[(-369,-1255,z),(-245,-1241,z),(238,-1250,z),(302,-1277,316)],4,10,2)
    for y,dy,z in [(-1167,-230,201),(1705,-176,224)]:
        path=[(634,y+dy,z+45),(556,y,z),(324,y,z),(196,y,z),(135,y,z+29),(0,y,z+29)]
        tube(steel,path+[(-x,u,v) for x,u,v in path[-2::-1]],13,18,3)
        for s in (-1,1):
            rod(arm,(s*634,y+dy,z+45),(s*641,y+dy,418),9)
            for h in (z+45,418):bush((s*634,y+dy,h),.54,0)
            collar(rubber,(s*315,y,z),23,52,0)
            soft(arm,(s*315,y,z-20),(64,78,10))
            for v in (-29,29):bolt((s*315,y+v,z-25),8)
    emit('Steering rack anti roll bars and end links')

    # Heat shields, reinforced floor rails and fuel and brake hard lines.
    for s in (-1,1):
        for x in (357,702):
            tube(floor,[(s*(x+26),-1170,242),(s*x,-830,234),(s*x,804,234),
                        (s*(x+54),1160,266)],30 if x==357 else 23,8,2)
        for y in range(-995,809,211):
            soft(floor,(s*520,y,231),(314,49,21))
            for x in (383,661):bolt((s*x,y,220),8,2,-1,dark)
        for y in (-932,320,946):
            cad(dark,'gear_brace',(s*496,y,206),(.84,.72,.68))
            for x in (327,665):bolt((s*x,y,197),10)
        soft(steel,(s*402,1017,259),(454,393,119))
        for x in (267,549):
            soft(arm,(s*x,1008,197),(33,426,12))
            for y in (817,1197):bolt((s*x,y,190),10)
    for i in range(5):
        x=428+i*17
        tube(arm if i<2 else dark,[(382,-1250,486),(388,-1098,244),(x,-922,198),
            (x,753,198),(x-84,1033,259),(368,1270,385),(411,1364,389)],4+i*.52,10,2)
    for y in range(-850,780,209):
        soft(rubber,(461,y,197),(107,21,24))
        bolt((460,y,186),7)
    for x,y,z,w,l in [(-217,-932,243,216,399),(-139,227,246,213,1221),(0,1062,272,312,481)]:
        soft(foil,(x,y,z),(w,l,13))
        for u in (-1,1):
            for v in (-1,1):bolt((x+u*(w/2-22),y+v*(l/2-30),z-8),8)
        for i in range(-int(l/52)+1,int(l/52)):
            rod(arm,(x-w*.41,y+i*26-6,z-8),(x+w*.41,y+i*26+6,z-8),3,6)
    # Embossed rocker seams, plugged access holes, spring clips and brake pipes.
    for s in (-1,1):
        for x,z in [(711,175),(769,174),(802,178),(390,187)]:
            rod(floor,(s*x,-1062,z),(s*x,1050,z+4),6,8)
        for y in range(-1010,1041,171):
            cad(dark,'screw',(s*743,y,176),9)
            soft(floor,(s*516,y,226),(96,78,15))
            collar(rubber,(s*516,y,221),23,9,2)
            rod(rubber,(s*516,y,213),(s*516,y,223),18)
        for y in (-936,934):
            soft(dark,(s*781,y,178),(98,142,14))
            soft(steel,(s*781,y,168),(54,92,11))
            for k in (-1,1):
                bolt((s*781,y+k*56,168),8)
        # Thin stamped heat shields following the oval mufflers.
        for y in (1920,2010,2100,2190):
            rod(foil,(s*735,y,365),(s*735,y+44,365),7)
        soft(foil,(s*568,2070,412),(368,440,17))
        for x in (403,733):
            for y in (1890,2240):
                bolt((s*x,y,402),10)
        tube(steel,[(s*317,1380,391),(s*493,1533,438),(s*495,1600,431),(s*720,1641,340)],6,10,2)
    # Under the spare: dished pressing, rolled seams and drain plugs.
    turn(floor,(0,2000,0),[(328,349),(322,348),(309,329),(303,311),(302,0)],2,64,.94)
    for r in (93,157,268,306):
        turn(dark,(0,2000,0),[(303,r-7),(297,r-2),(297,r+2),(303,r+7)],2,64,.94)
    for j in range(10):
        a=tau*j/10
        rod(floor,(171*cos(a),2000+160*sin(a),302),(252*cos(a),2000+237*sin(a),302),6,8)
    for x in (-207,0,207):
        rod(rubber,(x,2000,290),(x,2000,304),21)
    # Side trays beneath the engine compartment. Keep the sump visible for inspection.
    for s in (-1,1):
        soft(floor,(s*385,-1920,228),(153,511,26))
        for y in range(-2120,-1750,51):
            soft(dark,(s*385,y,214),(95,17,9))
        for y in (-2142,-1705):
            for x in (339,434):
                bolt((s*x,y,214),9)
    smooth(batches)
    flush('Floor | tank shield hard lines and stamped rails')

    # Turbo outlet joins the car at EJ (-228,461,-179) in engine mm.
    start=(-228/.9,-1690+461/.9,497-179/.9)
    tube(pipe,[start,(-254,-1125,245),(-225,-1043,185),(-225,-981,182)],37,28,2)
    def can(x,y,z,length,r,aspect=1):
        h=length/2
        turn(shell,(x,y,z),[(-h,31),(-h+13,r-8),(-h+20,r),(h-20,r),(h-13,r-8),(h,31)],aspect=aspect)
        for s in (-1,1):
            turn(weld,(x,y+s*(h-19),z),[(-4,r-3),(-3,r+2),(3,r+2),(4,r-3)],aspect=aspect)
    can(-225,-869,182,242,70,.79)
    rod(pipe,(-225,-761,182),(-225,-680,182),33)
    for j in range(8):collar(arm,(-225,-752+j*8,182),36,5)
    tube(pipe,[(-225,-687,182),(-225,-571,172),(-129,-408,169),(-129,53,169)],33,28,3)
    can(-129,286,169,487,75,.68)
    rod(pipe,(-129,522,169),(-129,812,169),32)
    tube(pipe,[(-129,807,169),(-125,863,169),(-10,993,188),(0,1153,188)],32,26,2)
    for x,y,z in [(-225,-1014,188),(-129,-221,169),(-129,691,169)]:
        for dy in (-6,6):
            cad(arm,'gear_coupler',(x,y+dy,z),1,1)
        for dx in (-46,46):
            bolt((x+dx,y-12,z),9,1,-1,rust)
            cad(zinc,'nut',(x+dx,y+12,z),8,1)
    rod(zinc,(-264,-834,180),(-333,-834,185),13,6)
    tube(hose,[(-332,-834,185),(-360,-852,176),(-370,-900,197),(-350,-1012,223)],4,10,2)
    emit('Downpipe catalyst bellows lambda probe and resonator')

    for s in (-1,1):
        # Branches pass below the inner rear joints, then out to the factory exits.
        tube(pipe,[(0,1117,188),(s*58,1186,182),(s*193,1244,164),(s*205,1411,159),
            (s*200,1592,156),(s*245,1733,186),(s*489,1840,288),(s*551,1921,301)],28,28,3)
        for y in (1391,1401):
            cad(arm,'gear_coupler',(s*203,y,160),.88,1)
        for dx in (-40,40):bolt((s*203+dx,1385,160),8,1,-1,rust)
        can(s*563,2073,311,381,148,.66)
        for x in (-89,0,89):
            h=311-98*sqrt(1-(x/148)**2)
            rod(arm,(s*563+x,1926,h),(s*563+x,2212,h),4)
        for y in (1976,2174):
            turn(arm,(s*563,y,311),[(-12,148),(-11,151),(11,151),(12,148)],aspect=.66)
            cad(rubber,'gear_hanger',(s*742,y,354),1,1)
            line=[(s*683,y,303),(s*743,y-12,333),(s*743,y+15,333)]
            tube(steel,line,7)
            rod(arm,(s*742,y-22,375),(s*742,y+22,375),8)
        tube(pipe,[(s*563,2242,311),(s*592,2280,310),(s*599,2361,310)],35,24,2)
        collar(chrome,(s*599,2322,310),39,67)
        for t in (-1,1):
            x=s*563+t*112
            for y in (1976,2174):
                soft(steel,(x,y,248),(33,29,15))
                bolt((x,y,239),8,2,-1,rust)
        for y in (1921,2219):
            turn(weld,(s*563,y,311),[(-2,148),(-1,150),(1,150),(2,148)],aspect=.66)
        for y in (1391,1401):
            collar(weld,(s*203,y,160),30,4)
        for dx in (-40,40):
            cad(arm,'nut',(s*203+dx,1406,160),9,1)
    # Reinforced merge and the two circumferential welds.
    turn(pipe,(0,0,188),[(1055,31),(1095,36),(1120,41),(1144,44),(1159,28)],aspect=.92)
    collar(weld,(0,1064,188),34,6)
    emit('Split exhaust and twin silencers')

    # Reuse the donor muffler mesh slot without leaving orphan scene geometry.
    old=next(k for k in body if nodes[k].get('mesh')==13)
    assert groups[-1]==len(nodes)-1 and nodes[-1]['mesh']==len(d['meshes'])-1
    nodes[old]['name']=nodes.pop()['name']
    d['meshes'][13]=d['meshes'].pop()
    body.remove(old)
    groups[-1]=old
    root=len(nodes)
    nodes.append(dict(name='BL5.Gear',children=groups))
    d['nodes'][0]['children'].append(root)
    return root


def organize(d,root):
    nodes=d['nodes']
    children=nodes[root]['children']
    for label,prefixes in [
            ('5MT with front and centre differentials',('Gear | Bellhousing','Gear | 5MT')),
            ('Catalyst to rear silencers',('Gear | Downpipe','Gear | Split exhaust')),
            ('Front corner assemblies',('Gear | Front strut','Gear | Forged','Front brake ')),
            ('Rear corner assemblies',('Gear | Rear strut','Gear | Rear lateral','Rear brake '))]:
        parts=[k for k in children if nodes[k]['name'].startswith(prefixes)]
        assert len(parts)==(6 if 'corner' in label else 2)
        for k in parts:
            children.remove(k)
        children.append(len(nodes))
        nodes.append(dict(name=label,children=parts))
