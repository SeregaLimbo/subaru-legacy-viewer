"""BL sedan fixed structures in the donor frame, X transverse, Y aft, Z up.
Reconstructed sections, not collision or body-jig reference data.
"""
from math import sin, cos, tau, dist
from engine import unit, sub, add, scale, cross
from chassis import smooth
from body_datums import point, BOTTOM, WIDTHS


def build(d,buf,offset,material,quad,triangle,ring,flush,batches):
    nodes=d['nodes']
    children=nodes[1]['children']
    groups=[]
    blue=25
    inside=material('BIW | shaded blue e-coat','213653',.42,.41)
    flange=material('BIW | painted flange','30486a',.48,.37)
    shadow=material('BIW | open cavity','080c11',0,.95)
    epdm=material('BIW | EPDM','17191e',.02,.73)
    felt=material('BIW | nonwoven wheel liner','24272c',0,.96)
    flock=material('BIW | flocked glass contact','2a2b2e',0,.94)
    resin=material('BIW | injection moulding','22272e',.06,.57)
    mastic=material('BIW | seam sealer','414851',.11,.79)
    zinc=material('BIW | passivated bolts','9fa6aa',.74,.34)
    alloy=material('BIW | beam extrusion','7c838c',.66,.44)
    primer=material('BIW | stone guard','353941',.13,.77)
    def emit(label):
        smooth(batches)
        flush('BIW | '+label)
        groups.append(children.pop())

    def xyz(p):
        return tuple(v*.001 for v in p)

    def skin(m,rows,closed=True,caps=True):
        for a,b in zip(rows,rows[1:]):
            for j in range(0 if closed else 1,len(a)):
                quad(m,xyz(a[j-1]),xyz(a[j]),xyz(b[j]),xyz(b[j-1]))
        if caps:
            for row in (rows[0],rows[-1][::-1]):
                for i in range(2,len(row)):
                    triangle(m,xyz(row[0]),xyz(row[i-1]),xyz(row[i]))

    def sweep(m,path,profile,ref=(0,0,1)):
        rows=[]
        for i,p in enumerate(path):
            tangent=unit(sub(path[min(i+1,len(path)-1)],path[max(i-1,0)]))
            u=unit(cross(tangent,ref))
            v=cross(u,tangent)
            rows.append([add(add(p,scale(u,x)),scale(v,y)) for x,y in profile])
        skin(m,rows)

    def beam(m,path,width,height,ref=(0,0,1)):
        a,b=width/2,height/2
        k=min(a*.25,b*.3,9)
        sweep(m,path,[(-a+k,-b),(a-k,-b),(a,-b+k),(a,b-k),
                      (a-k,b),(-a+k,b),(-a,b-k),(-a,-b+k)],ref)

    def bead(m,path,r,ref=(1,0,0)):
        sweep(m,path,[(r*cos(i*tau/8),r*sin(i*tau/8)) for i in range(8)],ref)

    def disc(m,p,axis,profile,n=12):
        # Signed normal selects the exposed side of a flange.
        a=abs(axis)-1
        def at(h,r,t):
            q=list(p)
            q[a]+=h if axis>0 else -h
            q[(a+1)%3]+=r*cos(t)
            q[(a+2)%3]+=r*sin(t)
            return xyz(q)
        ring(m,at,profile,n=n)

    def bolt(p,axis,r=6):
        disc(zinc,p,axis,[(-1,0),(-1,r*1.6),(1,r*1.6),(1.6,r*1.4),(1.6,0)])
        disc(zinc,p,axis,[(1.5,r),(5.4,r),(6.1,.84*r),(6.1,0)],6)

    def clip(p,axis):
        disc(resin,p,axis,[(-2,0),(-2,9),(1,9),(2,8),(2,4),(1,3.8),(1,0)])
        disc(epdm,p,axis,[(1,3.5),(3,3.5),(3.4,0)])

    def welds(path,axis,step=47):
        for p,q in zip(path,path[1:]):
            count=max(1,round(dist(p,q)/step))
            for i in range(count):
                v=add(p,scale(sub(q,p),(i+.5)/count))
                disc(flange,v,axis,[(-.5,4.4),(.45,3.5),(.1,2.4),(.05,0)],8)

    def roof_row(path,count):
        # BS-188, lower figure (sedan with roof aperture). The drawing gives
        # counts per run, not the coordinates of the individual weld nuggets.
        spans=list(zip(path,path[1:]))
        length=sum(dist(a,b) for a,b in spans)
        for i in range(count):
            u=(i+.5)*length/count
            for a,b in spans:
                if u<=dist(a,b):
                    v=add(a,scale(sub(b,a),u/dist(a,b)))
                    disc(flange,v,3,[(-.65,4.5),(.5,3.4),(.05,2),(.05,0)],12)
                    break
                u-=dist(a,b)

    def perforated(x,y,z,length,width,r,count):
        # Horizontal return with pierced, rolled holes. Each rectangular
        # cell connects to a circular rim and an open bore, no black decals.
        h=length/count/2
        for j in range(count):
            cy=y+(2*j+1)*h
            rows=[[] for _ in range(4)]
            for k in range(16):
                a=tau*k/16
                u,v=cos(a),sin(a)
                norm=max(abs(u),abs(v))
                for row,(rad,dz) in zip(rows,[(0,0),
                                              (r+2,0),(r,-1.7),(r,-5)]):
                    row.append((x+rad*u,cy+rad*v,z+dz) if rad else
                               (x+width*u/(2*norm),cy+h*v/norm,z))
            skin(inside,rows,caps=False)

    # Project the tow-eye cover onto the donor bumper instead of floating
    # a flat plate in front of its compound curve. This stays with the skin.
    import struct
    shell=next(n for n in nodes if n['name']=='Object_31')
    paint=next(p for p in d['meshes'][shell['mesh']]['primitives'] if p['material']==25)
    acc=d['accessors'][paint['indices']]
    ids=struct.unpack_from(f"<{acc['count']}I",buf,offset(acc))
    start=offset(d['accessors'][paint['attributes']['POSITION']])
    patches=[]
    for k in range(0,len(ids),3):
        tri=[scale(struct.unpack_from('<3f',buf,start+12*i),1000) for i in ids[k:k+3]]
        x,y,z=zip(*tri)
        if max(y)<-2340 and min(x)<-416 and max(x)>-501 and min(z)<512 and max(z)>422:
            patches.append(tri)
    def cover(h,r,t):
        x,z=-460+r*cos(t),467+r*sin(t)
        depths=[]
        for a,b,c in patches:
            u,v=sub(b,a),sub(c,a)
            det=u[0]*v[2]-u[2]*v[0]
            if abs(det)<.001:
                continue
            i=((x-a[0])*v[2]-(z-a[2])*v[0])/det
            j=((z-a[2])*u[0]-(x-a[0])*u[2])/det
            if min(i,j,1-i-j)>=-1e-6:
                depths.append(a[1]+u[1]*i+v[1]*j)
        return xyz((x,min(depths)-h,z))
    ring(shadow,cover,[(.42,33.5),(.42,31)],n=48)
    ring(blue,cover,[(.45,31.4),(1.2,30.5),(1.35,23),(1.35,12),(1.35,0)],n=48)
    smooth(batches)
    flush('Body | towing eye access cover')

    for s in (-1,1):
        side='RH' if s<0 else 'LH'
        def mirror(path):
            return [(s*x,y,z) for x,y,z in path]

        # Front longitudinal, transition at the toe board, inner sill and rear kick-up.
        rail=mirror([(493,-2315,458),(509,-1980,477),(479,-1705,496),(467,-1545,496),
                     (466,-1350,414),(429,-1160,346),(420,-1041,279),(425,-955,212),(425,-605,204)])
        beam(inside,rail,89,101)
        for dx in (-51,51):
            lip=[(x+s*dx,y,z+41) for x,y,z in rail]
            beam(flange,lip,17,3)
            welds([(x,y,z+1.6) for x,y,z in lip],3,57)
        bead(mastic,[(x+s*45,y,z-30) for x,y,z in rail],3)
        for y in (-2110,-1820,-1580):
            z=round(447-(y+1980)*.038)
            disc(epdm,(s*(545 if y>-1850 else 538),y,z),s,[(0,15),(3,15),(4,12),(3,0)])
        beam(primer,mirror([(786,-1060,248),(815,-838,224),(815,859,224),(766,1090,285)]),100,91)
        beam(inside,mirror([(710,-970,222),(710,945,222)]),72,58)
        beam(inside,mirror([(827,-988,198),(827,1000,198)]),5,53)
        welds(mirror([(830,-980,192),(830,980,192)]),s,42)
        bead(mastic,mirror([(832,-963,210),(832,954,210)]),3.7)
        for y in (-815,806):
            beam(flange,mirror([(826,y-56,186),(826,y+56,186)]),11,32)
            for dy in (-38,38):
                disc(primer,(s*832,y+dy,181),s,[(-1,5),(1,5),(1,0)])
        rear=mirror([(496,635,269),(496,934,312),(517,1241,438),(511,1550,498),
                     (539,1749,526),(492,1923,535),(480,2317,520),(497,2440,517)])
        beam(inside,rear,81,92)
        for dx in (-46,46):
            path=[(x+s*dx,y,z-37) for x,y,z in rear]
            beam(primer,path,13,4)
            welds([(x,y,z-2.1) for x,y,z in path],-3,63)
        for y in (1690,1840,2040,2220):
            disc(epdm,(s*500,y,451),-3,[(0,16),(2,16),(3,13),(2,0)])
        emit(side+' rails, sill pinch flange and jack reinforcements')

        # Aperture pressings are fixed. Door check straps and latches remain on their own leaves.
        a=mirror([(817,-910,252),(826,-919,490),(816,-910,815),(795,-881,988),
                  (757,-697,1116),(706,-500,1235),(656,-302,1342),(615,-114,1415),(592,65,1446)])
        b=mirror([(824,268,253),(829,266,503),(826,263,806),(812,298,999),
                  (747,336,1160),(673,370,1322),(597,399,1474)])
        c=mirror([(819,1215,639),(813,1336,873),(791,1450,1015),(754,1511,1120),
                  (700,1502,1216),(661,1420,1270),(623,1295,1348),(596,1130,1397)])
        for letter,path,w,h in [('A',a,82,57),('B',b,65,46),('C',c,101,47)]:
            beam(inside,path,w,h,(s,0,0))
            bead(flange,[(x+s*(h/2-1),y,z) for x,y,z in path],4)
            welds([(x+s*h/2,y,z) for x,y,z in path],s,54)
            if letter!='C':
                yc=-889 if letter=='A' else 278
                for z in (455,794):
                    beam(flange,mirror([(821,yc,z),(864,yc,z)]),55,95)
                    for dz in (-32,32):
                        bolt((s*864,yc,z+dz),s,5)
        roof=mirror([(611,-116,1414),(591,85,1459),(586,315,1480),(586,515,1484),
                     (588,700,1478),(591,930,1453),(603,1100,1419),(634,1320,1350),
                     (666,1550,1253),(714,1838,1116),(750,2000,1040)])
        beam(inside,roof,56,39)
        bead(mastic,[(x+s*25,y,z+8) for x,y,z in roof],3)
        welds([(x+s*28,y,z) for x,y,z in roof[7:]],s,58)
        emit(side+' A B C pillars, anchor plates and cant rail')
        # Project the groups onto the actual rail, with a tighter pitch at
        # the central reinforcement. The hatched joint is not a spot.
        edge=[(x+s*13,y,z+19.5) for x,y,z in roof[:8]]
        def locate(y):
            for a,b in zip(edge,edge[1:]):
                if a[1]<=y<=b[1]:
                    return add(a,scale(sub(b,a),(y-a[1])/(b[1]-a[1])))
            raise ValueError(y)
        for lo,hi,count in [(-110,282,6),(282,340,1),(340,494,4),(494,604,2),
                            (604,805,4),(805,877,1),(877,1008,2),(1008,1060,1)]:
            roof_row([locate(lo),*[a for a in edge if lo<a[1]<hi],locate(hi)],count)
        emit(side+' roof side spot groups BS-188')

        paths=[
            [(809,-851,970),(861,-876,788),(864,-889,501),(858,-870,334),(846,-829,301),
             (846,-445,296),(848,141,302),(850,185,334),(848,195,499),(834,194,735),(826,219,939)],
            [(839,341,981),(850,333,798),(851,346,502),(848,370,350),(841,412,302),
             (837,891,303),(833,958,347),(827,1054,515),(821,1171,689),(816,1262,832),(811,1265,976)]]
        for pts in paths:
            path=mirror(pts)
            beam(blue,path,21,32,(s,0,0))
            bead(mastic,[(x-s*12,y,z) for x,y,z in path],3)
            welds([(x+s*16,y,z) for x,y,z in path],s,61)
        # Frameless upper glass channels, continuous from the mirror sail to the quarter light.
        channel=mirror([(813,-855,991),(793,-696,1097),(745,-493,1223),(696,-299,1331),
                        (653,-101,1411),(636,95,1453),(626,310,1471),(623,515,1473),
                        (627,720,1466),(638,915,1436),(654,1070,1390),(681,1197,1316),
                        (722,1206,1202),(796,1193,1024),(812,1266,979)])
        bead(epdm,channel,9)
        bead(resin,[(x-s*9,y,z+4) for x,y,z in channel],5)
        for y in (-685,-364,-49,481,754):
            clip((s*851,y,288),s)
        emit(side+' aperture rebates, weatherstrip channels and sill clips')
        # Two closed pinch-weld carriers. The upper returns follow the fixed
        # channels, never the moving frameless panes. Round the corners with
        # two passes of Chaikin subdivision and reuse the exact first ring.
        upper=[
            [(809,242,1003),(745,284,1160),(672,321,1322),(617,346,1461),
             (630,95,1445),(646,-101,1404),(689,-299,1324),(738,-493,1216),
             (786,-696,1090),(806,-855,984)],
            [(805,1266,979),(789,1193,1017),(715,1206,1195),(674,1197,1309),
             (647,1070,1383),(631,915,1429),(620,720,1459),(616,515,1466),
             (611,441,1464),(673,414,1322),(747,386,1160),(815,354,1003)]]
        for label,lower,top in zip(('front','rear'),paths,upper):
            centres=mirror([(x+15,y,z) for x,y,z in lower]+top)
            for _ in range(2):
                centres=[add(scale(a,1-t),scale(b,t))
                         for a,b in zip(centres,centres[1:]+centres[:1]) for t in (.2,.8)]
            def weatherstrip(mat,profile):
                rows=[]
                for j,p in enumerate(centres):
                    tangent=unit(sub(centres[(j+1)%len(centres)],centres[j-1]))
                    radial=unit(cross(tangent,(s,0,0)))
                    outward=cross(radial,tangent)
                    rows.append([add(p,add(scale(radial,u),scale(outward,v))) for u,v in profile])
                skin(mat,rows+[rows[0]],caps=False)
            weatherstrip(epdm,[(-6,-9),(-6,1),(-4,6),(0,8),(4,6),(6,1),(6,-9),
                               (3,-9),(3,-3),(-3,-3),(-3,-9)])
            weatherstrip(resin,[(4,0),(10,4),(12,8),(10,7),(8,5),(4,3)])
            weatherstrip(flock,[(-4,5),(-2,7),(0,7.6),(2,7),(4,5),(2,8),(0,8.6),(-2,8)])
            emit(side+' '+label+' closed aperture seal')

        # Concentric liner with a relieved inner wall, rolled rim, splash return and retainers.
        for axle,cy in [('front',-1450),('rear',1510)]:
            def at(x,r,t):
                return (s*x,cy+r*cos(t),337+r*sin(t))
            def arc(m,profile,start,end,n):
                rows=[[at(x,r,start+(end-start)*i/n) for x,r in profile] for i in range(n+1)]
                skin(m,rows,False,False)
            start,end=-.27,tau/2+.27
            arc(primer,[(643,306),(641,371),(651,391),(680,405),(822,412),(886,402),(902,389)],start,end,64)
            arc(resin if cy<0 else felt,[(659,282),(658,354),(666,374),(685,381),(814,386),
                                         (871,383),(902,377),(912,379),(915,387)],start,end,80)
            for x,r in [(701,382),(856,384)]:
                arc(resin,[(x-7,r+1),(x-4,r-4),(x+4,r-4),(x+7,r+1)],start,end,72)
            arc(epdm,[(906,378),(910,375),(916,376),(918,382),(916,388)],start,end,80)
            for i in range(10):
                t=start+.12+i*(end-start-.24)/9
                def pin(h,r,f):
                    return xyz(at(895+r*cos(f),378-h,t+r*sin(f)/378))
                ring(resin,pin,[(-3,0),(-3,10),(1,10),(2,8),(2,4),(1,0)],n=12)
                ring(epdm,pin,[(1,4),(4,4),(4,0)],n=10)
            for t in (start+.04,end-.04):
                p=at(805,388,t)
                beam(resin,[(s*687,p[1],p[2]+12),(s*823,p[1],p[2]),(s*902,p[1],p[2]-14)],16,61)
                for x in (752,868):
                    clip((s*x,p[1]+(8 if t<0 else -8),p[2]),2 if t<0 else -2)
            emit(side+' '+axle+' wheelhouse pressing, liner and rivets')

        # Fender mounting ledge follows the measured change of height along the hood.
        ledge=mirror([(737,-2074,760),(760,-1919,817),(772,-1811,844),(778,-1647,876),
                      (782,-1429,909),(784,-1219,937),(784,-1082,950)])
        beam(blue,ledge,43,9)
        bead(epdm,[(x+s*14,y,z+7) for x,y,z in ledge],4.3)
        bead(mastic,[(x-s*20,y,z+4) for x,y,z in ledge],2.7)
        for x,y,z in ledge:
            bolt((x,y,z+4),3,5.6)
        beam(inside,[(x-s*23,y,z-39) for x,y,z in ledge],51,72)
        # Drawn strut cup with a recessed centre and folded seam.
        def cup(h,r,t):
            return xyz((s*629+r*cos(t),-1432+r*sin(t),h))
        ring(inside,cup,[(725,133),(803,123),(846,111),(871,102),(881,98),
                         (886,89),(886,71),(890,65),(890,56),(875,55)],n=52)
        ring(flange,cup,[(861,107),(863,113),(867,113),(869,105)],n=52)
        for j in range(12):
            t=tau*j/12
            disc(flange,(s*629+80*cos(t),-1432+80*sin(t),886),3,[(0,4),(1,3),(.2,0)],8)
        beam(inside,mirror([(507,-1450,481),(521,-1450,655),(557,-1442,780)]),104,61,(1,0,0))
        end=-2074 if s>0 else -2050
        beam(inside,mirror([(490,-2296,459),(495,-2231,634),(542,-2157,713),(719,end,749)]),53,45,(0,1,0))
        emit(side+' apron, strut turret and bolted fender flange')

        # Formed sheet between the turret, upper apron and wheel crown.
        skin(inside,[mirror([(650,y,lo),(696,y,lo+18),(728,y,hi-22),(760,y,hi)])
                     for y,lo,hi in [(-2045,463,749),(-1890,506,803),(-1740,659,847),
                                     (-1590,754,882),(-1445,756,901),(-1284,730,924),
                                     (-1128,606,945),(-979,458,949)]],False,False)
        beam(inside,mirror([(761,-1110,918),(781,-940,923),(803,-902,923)]),55,56)
        for y,z in [(-1928,566),(-1850,602),(-1125,701)]:
            beam(flange,mirror([(682,y,z),(739,y+31,z+148)]),23,7,(1,0,0))
        # Rear deck, rear strut cup and brace running into the C pillar.
        def rear_cup(h,r,t):
            return xyz((s*625+r*cos(t),1430+r*sin(t),h))
        ring(inside,rear_cup,[(557,73),(705,75),(730,93),(751,82),(751,39),(740,38)],n=48)
        ring(flange,rear_cup,[(741,87),(746,94),(748,92),(749,84)],n=48)
        beam(inside,mirror([(605,1272,744),(604,1399,744),(604,1430,744)]),58,14)
        beam(inside,mirror([(497,1440,501),(552,1430,599),(640,1450,712),(756,1444,859),
                            (788,1450,1008)]),66,41,(1,0,0))
        beam(inside,mirror([(784,1440,1006),(772,1672,1004),(733,1990,1023),
                            (704,2174,921),(654,2324,682),(504,2350,489)]),45,53,(1,0,0))
        skin(inside,[mirror([(490,y,lo),(605,y,lo+30),(715,y,hi-20),(760,y,hi)])
                     for y,lo,hi in [(1455,752,1016),(1672,731,1004),(1851,594,1000),
                                     (2012,570,1018),(2150,569,906),(2310,541,678)]],False,False)
        for y in (1570,1770,1970):
            bead(flange,mirror([(534,y,738),(657,y+8,838),(730,y+14,973)]),6)
        beam(inside,mirror([(701,2249,772),(801,2305,802),(734,2363,671),(640,2390,648)]),43,28,(1,0,0))
        beam(inside,mirror([(487,876,308),(646,876,313),(715,875,289)]),63,42)
        beam(inside,mirror([(294,-755,265),(421,-755,232)]),48,34)
        beam(inside,mirror([(190,-17,220),(264,-17,238),(364,-17,236)]),44,34)
        emit(side+' inner quarter, deck brace, rear turret and apron web')

        for rear in (False,True):
            direction=1 if rear else -1
            y,z=(2437,519) if rear else (-2308,459)
            beam(alloy,mirror([(495,y,z),(495,y+direction*54,z)]),88,91)
            for depth in (0,49):
                beam(inside,mirror([(430,y+direction*depth,z),(560,y+direction*depth,z)]),7,132)
                for x in (448,542):
                    for h in (-44,44):
                        if rear or depth:
                            bolt((s*x,y+direction*(depth+3),z+h),2*direction,7)
            # Side stays sweep back under the lamp rather than across its lens.
            track=(mirror([(697,2427,686),(788,2334,687),(858,2193,680),(882,2021,671)])
                   if rear else mirror([(676,-2264,502),(762,-2192,508),(850,-2094,515),(875,-1948,517)]))
            beam(resin,track,32,31)
            for a,b in zip(track,track[1:]):
                for k in (.2,.5,.8):
                    p=add(a,scale(sub(b,a),k))
                    beam(resin,[p,add(p,(s*19,0,18))],11,12,(0,1,0))
                clip(add(a,(0,0,15)),3)
            if rear:
                beam(resin,[(x-s*10,y,z-51) for x,y,z in track],27,19)
                beam(inside,mirror([(640,2383,682),(712,2450,654),(734,2487,604)]),31,14)
            else:
                beam(resin,mirror([(481,-2330,260),(613,-2250,231),(767,-2111,217)]),94,11)
                beam(resin,mirror([(743,-2120,218),(814,-2060,225),(852,-1830,229)]),35,12)
                beam(resin,mirror([(872,-1948,517),(859,-1951,399),(822,-1996,230)]),18,14,(1,0,0))
                for x,y,z in [(492,-2320,254),(612,-2250,225),(759,-2110,211)]:
                    clip((s*x,y,z),-3)
            emit(side+(' rear' if rear else ' front')+' crash box and bumper guides')

    # Cross-car members tie the side structures together. Keep the centre tunnel open.
    for y,z in [(-824,231),(-145,249),(533,245),(922,329)]:
        crown=73 if y==922 else 114
        beam(inside,[(-790,y,z),(-351,y,z),(-218,y,z+7),(-136,y,z+crown),
                     (136,y,z+crown),(218,y,z+7),(351,y,z),(790,y,z)],53,43)
        for s in (-1,1):
            bead(mastic,[(s*763,y-27,z-11),(s*256,y-27,z-11)],3,(0,0,1))
            welds([(s*717,y-27,z),(s*273,y-27,z)],-2)
    for y,z,w in [(-111,1419,611),(597,1482,585),(1067,1418,596),(1840,1104,714)]:
        bow=[(x*w,y,z+36*(1-x*x)) for x in (k/8 for k in range(-8,9))]
        beam(inside,bow,46,19)
        if y in (-111,1067):
            roof_row([(x,y,z+9.5) for x,y,z in bow],15 if y<0 else 17)
    for s in (-1,1):
        beam(inside,[(s*484,-121,1440),(s*481,280,1499),(s*480,599,1498)],25,18)
    beam(inside,[(-799,-949,938),(-521,-1086,944),(0,-1103,938),(521,-1086,944),(799,-949,938)],58,47)
    beam(inside,[(-504,2350,489),(0,2371,473),(504,2350,489)],48,55)
    emit('floor crossmembers, cowl, roof bows and sunroof surround')

    # Floor halves share a raised central tunnel. Pressed ribs stop short of
    # the transverse seat beams. Leave the luggage well and pass-through open.
    for s in (-1,1):
        half=[(0,421),(103,421),(137,408),(166,364),(198,287),(237,249),
              (312,242),(546,242),(702,248),(782,254)]
        # Flatten the tunnel into the rear seat pan as the side floors rise.
        skin(inside,[[(s*x,y,min(z+rise,421) if y>620 else z+rise) for x,z in half] for y,rise in
                     [(-1064,69),(-917,0),(-326,0),(620,0),(864,54),(987,124)]],False,False)
        for x in (259,328,492,559,622):
            for lo,hi in ((-787,-188),(-102,485)):
                beam(flange,[(s*x,lo,243),(s*x,lo+30,251),(s*x,hi-30,251),(s*x,hi,243)],22,9)
        for x in (378,681):
            height=242 if x==378 else 247.2
            welds([(s*x,-783,height),(s*x,522,height)],3,76)
        for y in (-566,339):
            disc(epdm,(s*418,y,242),3,[(0,20),(2,20),(4,16),(2,0)],20)
        bead(mastic,[(s*735,-965,275),(s*735,-912,250),(s*735,620,250),(s*735,884,315)],5)
        skin(inside,[[(s*x,y,z) for x,z in row] for y,row in [
            (-1064,[(0,490),(170,425),(365,311),(715,318),(783,323)]),
            (-1139,[(0,603),(170,575),(365,521),(700,504),(785,509)]),
            (-1120,[(0,783),(170,775),(365,751),(700,737),(792,745)]),
            (-1097,[(0,933),(170,934),(365,937),(700,931),(792,924)])]],False,False)
        for x in (305,471):
            disc(epdm,(s*x,-1127,705),-2,[(0,23),(6,23),(8,17),(5,0)],24)
        skin(inside,[[(s*x,y,z) for x,z in row] for y,row in [
            (987,[(0,421),(103,421),(137,421),(166,421),(198,411),(237,373),
                  (312,366),(546,366),(702,372),(782,378)]),
            (1234,[(0,465),(103,464),(137,463),(166,462),(198,461),(237,460),
                   (312,464),(546,471),(581,483),(590,491)]),
            (1460,[(0,558),(87,558),(135,558),(164,558),(198,558),(237,558),
                   (346,558),(516,565),(550,567),(573,569)])]],False,False)
        skin(inside,[[(s*x,y,z) for x in (180,446,581)] for y,z in
                     [(1460,558),(1513,709),(1595,971),(1653,1014)]],False,False)
        for x in (222,412,532):
            beam(flange,[(s*x,1487,613),(s*x,1519,707),(s*x,1591,942)],31,10,(0,1,0))
        skin(inside,[[(s*x,y,z) for x,z in [(422,565),(481,557),(605,569)]] for y in
                     (1460,1610,2070,2340)],False,False)
        bead(mastic,[(s*426,1559,567),(s*426,2342,567)],4)
    beam(inside,[(-559,1593,964),(559,1593,964)],56,44)
    skin(inside,[[(x,y,z-15*(x/680)**2) for x in range(-680,681,85)] for y,z in
                 [(1595,975),(1690,1012),(1817,1042),(1944,1064)]],False,False)
    for x in (-490,-327,0,327,490):
        beam(flange,[(x,1660,1001),(x,1824,1046),(x,1915,1058)],30,11)
    emit('pressed floor, transmission tunnel, firewall and parcel shelf')

    # EI-5 and EI-6: split foam pads, recessed grille guide and sedan beam.
    front=[(x,-2416+75*(x/651)**2,458) for x in range(-650,651,50)]
    rear=[(x,2541-49*(x/680)**2,518) for x in range(-680,681,40)]
    for name,path,direction in [('front',front,-1),('rear',rear,1)]:
        beam(alloy,path,63,101)
        for dz in (-36,0,36):
            beam(alloy,[(x,y+direction*32,z+dz) for x,y,z in path],6,9)
        if direction<0:
            beam(resin,[(x,y-54+20*(x/550)**6,z+5) for x,y,z in path[2:-2]],40,91)
            beam(resin,[(x,y-30,236) for x,y,z in path[4:-4]],20,28)
            beam(resin,[(x,y+4,245) for x,y,z in path[4:-4]],49,20)
            for x in (-448,448):
                beam(resin,[(x,-2331,246),(x,-2337,387),(x,-2331,423)],20,36,(1,0,0))
            beam(resin,[(-440,-2330,248),(0,-2353,248),(440,-2330,248)],29,18)
        else:
            beam(inside,[(x,y-42,648) for x,y,z in path],29,31)
            for x in (-355,355):
                beam(resin,[(x,2475,436),(x,2488,479)],28,9,(1,0,0))
                bolt((x,2483,447),2,5)
        emit(name+' bumper beam and reinforcements')
    for s in (-1,1):
        beam(inside,[(s*564,-2155,662),(s*509,-2174,626),(s*483,-2265,530)],38,29,(1,0,0))
        skin(resin,[[(s*x,y,z) for x,y in [(406,-2266),(420,-2310),(439,-2331)]]
                    for z in (283,401,530)],False,False)
        # Swept rear bumper heat returns above the two exhaust outlets.
        skin(alloy,[[(s*(599+r*cos(t)),y,310+.79*r*sin(t))
                     for r,y in [(89,2320),(91,2372),(95,2389),(103,2391)]]
                    for t in (tau*i/48 for i in range(25))],False,False)
        for dx in (-97,97):
            clip((s*(599+dx),2358,323),-3)
        # Return behind the inboard bowl before reaching the upper tie bar.
        beam(inside,[(s*601,-2152,688),(s*489,-2170,691),(s*419,-2258,698),(s*347,-2258,702)],31,21)
        beam(inside,[(s*518,2485,529),(s*531,2456,648),(s*644,2412,673)],28,34,(1,0,0))
        perforated(s*564,-2160,686,70,45,8,2)
        beam(inside,[(s*564,-2160,661),(s*564,-2090,661)],44,28)
        for y in (-2156,-2094):
            bolt((s*564,y,686),3,5)
    emit('pierced front support returns')
    # Seats for the surveyed pairs. Keep separate nodes for independent
    # measurement of the exported geometry, including the stand-alone part.
    for key in (*BOTTOM,*WIDTHS):
        for s in (-1,1):
            x,y,z=p=point(key,s)
            if key in (105,81,100,102):
                disc(inside,p,-3,[(-81,37),(-12,39),(-5,47),(0,47),(0,12),(-18,12)],24)
                disc(zinc,p,-3,[(0,24),(.8,23),(.8,11),(0,11)],20)
            elif key in (80,90,103,104,125,126):
                axis=3 if key in (125,126) else -3
                disc(inside,p,axis,[(-37,24),(-4,23),(0,20),(0,9),(-9,9)],24)
                disc(shadow,p,axis,[(-8,9),(-8,0)],20)
            else:
                axis=-2 if key in (8,9) else 2 if key in (130,131) else 3 if key in (15,16,17,55,56) else -3
                depth=46 if key in (82,84,89,94,98) else 9
                disc(inside,p,axis,[(-depth,18),(-2,19),(0,16),(0,6)],20)
                bolt(p,axis,8)
        emit('BS datum '+str(key))
    nodes[0]['children'].append(len(nodes))
    nodes.append(dict(name='BL5.Unibody',children=groups))
