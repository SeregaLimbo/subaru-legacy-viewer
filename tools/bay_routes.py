"""BL5 visual service routes. Z up, donor units unless passed through mm().
The points are visual estimates. Keep hard line ends on the same anchors as hoses.
"""
from math import dist, sin, cos, tau, pi
from hardware import fit, faces
from engine import unit, add, sub, scale, cross


def station(path, distance):
    """Position and tangent at an arc length from either port."""
    if distance < 0:
        point,direction=station(path[::-1],-distance)
        return point,scale(direction,-1)
    for a,b in zip(path,path[1:]):
        length=dist(a,b)
        if length>1e-8 and distance<=length:
            t=unit(sub(b,a))
            return add(a,scale(t,distance)),t
        distance-=length
    raise ValueError(f'Route too short near {path[-1]} by {distance:.5f}')


def install(bay,mm,tri,case,box,cyl,tube,pipe,rounded,conduit,collar,bolt,plug,flush,loop):
    alloy,steel,satin,brass=bay.alloy,bay.steel,bay.satin,bay.brass
    plastic,rubber,braid=bay.plastic,bay.rubber,bay.braid
    ink,red,blue,amber=bay.ink,bay.red,bay.blue,bay.amber
    dark=bay.dark
    def band(path,d,r):
        c,t=station(path,d)
        # Right-handed basis. Clock the two squeeze tabs toward the accessible face.
        u=unit(cross((0,0,1) if abs(t[2])<.90 else (1,0,0),t))
        v=cross(t,u)
        w=min(.013,max(.005,r*.56))
        def point(p):
            x,y,z=p
            return add(c,add(scale(t,w*z),add(scale(u,x*r),scale(v,y*r))))
        for a,b,f in faces('spring_band'):
            tri(steel,point(a),point(b),point(f))

    # Sample the hose and runner axes at <=3 donor mm intervals. Subtract
    # one interval to bound the distance between unsampled points as well.
    def samples(curve):
        from math import ceil
        for a,b in zip(curve,curve[1:]):
            n=max(1,ceil(dist(a,b)/.003))
            for i in range(n):
                yield add(a,scale(sub(b,a),i/n))
        yield curve[-1]
    runners=[p for runner in bay.runners for p in samples(runner)]
    gaps=[]
    def check_casting(path,r):
        gap=min(dist(a,b) for a in samples(path) for b in runners)-r-.038-.003
        assert gap>0,(path[0],path[-1],gap)
        gaps.append(gap)
    def hose(r,*points,clips=None,marks=(),material=rubber):
        path=rounded(points)
        check_casting(path,r)
        tube(material,path,r,20 if r>.013 else 12)
        for d in ((min(.018,1.4*r),-min(.018,1.4*r)) if clips is None else clips):
            band(path,d,r)
        for d,color in marks:
            c,t=station(path,d)
            collar(color,c,t,r+.00032,.002,16)
        return path

    def loom(r,*points,ties=()):
        route=rounded(points)
        check_casting(route,r+.001)
        conduit(route,r,min(.008,max(.004,r*.65)))
        for d in ties:
            c,t=station(route,d)
            collar(rubber,c,t,r+.0014,.013)
            collar(plastic,c,t,r+.0018,.004)
            case(plastic,add(c,(0,0,r+.001)),(.007,.007,.004),.001)
        return route

    def eye(c,angle):
        fit(tri,steel,'cable_eye',c,(1/900,)*3,angle)
        bolt(c[0],c[1],c[2]+.002,.006)
        return add(c,(-sin(angle)*.016,cos(angle)*.016,0))

    def valve(c):
        x,y,z=c
        fit(tri,dark,'solenoid_body',c,(1/900,)*3,axis=0)
        cyl(plastic,(x-.019,y,z),.014,.016,0)
        case(plastic,(x+.017,y,z),(.021,.026,.027),.004)
        case(satin,(x,y,z-.017),(.074,.042,.006),.002)
        for s in (-1,1):
            bolt(x+s*.03,y,z-.014,.0055)
        for dy in (-.009,.009):
            cyl(brass,(x-.032,y+dy,z),.004,.016,0,12)

    # Bracket common to the purge valve and pressure sensor at the front
    # of the induction tract. The two plenum tappings are 29 mm apart.
    case(satin,(-.107,-1.827,.78),(.089,.078,.009),.004)
    for x in (-.141,-.075):
        case(dark,(x,-1.84,.749),(.015,.021,.06),.003)
        bolt(x,-1.85,.785,.006)
    valve((-.107,-1.815,.804))
    case(plastic,(-.102,-1.847,.799),(.044,.022,.025),.004)
    case(blue,(-.104,-1.848,.812),(.015,.012,.003),.001)
    for x,y,z in [(-.107,-1.815,.804),(-.102,-1.847,.799)]:
        plug(x+.013,y+.021,z,(-.076,-1.754,.85),(red,rubber) if y> -1.83 else (ink,rubber,amber))
    hose(.0056,mm(-46,-38,299),mm(-46,-38,323),mm(-58,-81,332),
         (-.087,-1.819,.871),(-.17,-1.833,.873),(-.19,-1.83,.834),(-.18,-1.806,.805),(-.144,-1.806,.804),marks=((.043,ink),))
    hose(.0055,mm(-17,-38,299),mm(-17,-38,324),mm(-43,-91,325),
         (-.066,-1.841,.849),(-.09,-1.866,.824),(-.116,-1.847,.8))
    loom(.006,(-.076,-1.754,.85),(-.084,-1.724,.877),(-.093,-1.688,.879),(-.094,-1.654,.883),(-.089,-1.605,.875),
         (-.091,-1.564,.867),ties=(.033,.107))
    flush('GT | Purge control and manifold pressure')

    # Blow-by and bypass take-offs merge at the filtered inlet ahead of the turbo.
    # Preserve the outlet under the TMIC and avoid routing through the cooler.
    hose(.016,mm(233,295,297),mm(264,318,286),mm(278,317,213),
         mm(252,276,170),mm(148,185,158),mm(-89,169,156),
         mm(-209,153,167),(-.342,-1.505,.74),marks=((.068,ink),(-.08,amber)))
    hose(.005,mm(233,247,335),mm(234,236,362),mm(254,182,353),
         mm(213,153,327),mm(124,154,349),mm(72,152,325),mm(24,151,257))
    for s in (-1,1):
        a=mm(324*s,52*s,93)
        b=mm(318*s,52*s,129)
        tube(alloy,[a,b],.013)
        hose(.0115,b,mm(345*s,52*s,165),mm(336*s,149,207),
             mm(314*s,166,224),mm(230*s,162,228),marks=((.058,ink),))
    pipe(satin,.011,mm(-230,162,228),mm(-170,162,229),mm(-54,145,204),
         mm(128,142,201),mm(230,162,228))
    hose(.012,mm(-230,162,228),mm(-273,162,228),(-.35,-1.531,.753))
    hose(.009,mm(-54,145,204),mm(-54,134,173),mm(-38,125,94))
    # Reference pressure tee, wastegate can and bleed solenoid.
    valve((-.322,-1.57,.839))
    case(satin,(-.32,-1.57,.792),(.023,.037,.063),.004)
    plug(-.302,-1.551,.839,(-.286,-1.495,.778),(ink,red))
    tee=(-.308,-1.49,.851)
    cyl(brass,tee,.006,.028,1,12)
    cyl(brass,tee,.005,.024,0,12)
    hose(.005,(-.308,-1.477,.851),(-.308,-1.455,.851),(-.301,-1.442,.847))
    hose(.005,(-.308,-1.503,.851),(-.315,-1.53,.867),(-.378,-1.537,.867),
         (-.389,-1.561,.839),(-.36,-1.561,.839))
    hose(.005,(-.36,-1.579,.839),(-.399,-1.579,.839),(-.408,-1.55,.769))
    hose(.005,(-.319,-1.49,.851),(-.34,-1.469,.851),(-.337,-1.327,.814),
         (-.321,-1.306,.772),mm(-263,346,247))
    flush('GT | PCV and boost control')

    loom(.005,mm(-12,100,292),mm(-43,115,319),mm(-82,113,333),
         mm(-174,142,344),mm(-236,146,238),ties=(.038,-.049))
    loom(.006,mm(53,187,190),mm(94,176,194),mm(113,169,221),
         mm(137,160,243),mm(214,149,246),ties=(.046,-.024))
    flush('GT | Bypass and throttle harness')
    # Shielded tails, regulator and B+ ring on the actual alternator rear post.
    post=mm(70.5,-130.2,232.8)
    cyl(brass,post,.009,.021,1,6)
    case(rubber,add(post,(0,.012,0)),(.03,.034,.029),.008)
    case(red,add(post,(0,.016,.009)),(.025,.027,.016),.005)
    plug(.022,-1.836,.748,(.013,-1.793,.76),(red,amber,ink))
    loom(.008,(.013,-1.793,.76),(-.06,-1.812,.751),(-.163,-1.848,.738),
         (-.268,-1.847,.749),(-.314,-1.832,.75),(-.316,-1.79,.756),ties=(.052,.171,.267))
    for s in (-1,1):
        start=(s*.312,-1.86,.73)
        loom(.0075,start,(s*.298,-1.893,.718),(s*.267,-1.912,.681),
             (s*.254,-1.96,.625),(s*.227,-1.973,.599),ties=(.025,.105))
        case(plastic,(s*.227,-1.973,.599),(.031,.018,.02),.003)
        for y in (-1.716,-1.532):
            x=s*.322
            case(dark,(x,y,.758),(.047,.017,.024),.003)
            collar(plastic,(x,y,.772),(0,1,0),.0165,.014)
            bolt(x+s*.018,y,.771,.005)
    loom(.006,mm(-236,146,238),(-.289,-1.514,.772),(-.321,-1.49,.778),ties=(.025,))
    loom(.006,mm(214,149,246),(.277,-1.524,.775),(.321,-1.49,.778),ties=(.032,))
    flush('GT | Generator and sensor loom')

    hose(.01,post,add(post,(.044,.02,.014)),(.172,-1.841,.797),
         (.254,-1.81,.819),(.344,-1.821,.823),(.414,-1.784,.757),
         (.507,-1.745,.754),clips=(),marks=((.062,red),(-.058,red)))
    hose(.005,(-.144,-1.824,.804),(-.226,-1.86,.812),(-.286,-1.853,.798),
         (-.303,-1.809,.782),(-.308,-1.65,.728),(-.256,-1.47,.685),(-.137,-1.245,.722))
    # Two-position clips prevent the harness and steering return resting on belts.
    for x,y,z in [(-.052,-1.894,.838),(.137,-1.884,.824),(.278,-1.836,.787)]:
        case(dark,(x,y,z-.014),(.022,.045,.007),.002)
        case(satin,(x,y-.02,z-.04),(.017,.006,.056),.002)
        bolt(x,y-.019,z-.009,.005)
        collar(plastic,(x,y,z),(1,0,-.08),.016,.013,24)
    for s in (-1,1):
        end=(s*.2,-1.33,.81)
        loom(.009,end,(s*.25,-1.297,.81),(s*.302,-1.273,.871),
             (s*.351,-1.26,.875),ties=(.032,.094))
    for y in (-1.747,-1.714):
        cyl(rubber,(.479,y,.751),.015,.026,0)
        collar(dark,(.468,y,.751),(1,0,0),.016,.005)
    hose(.009,(.4,-1.72,.746),(.438,-1.718,.749),(.482,-1.714,.751),clips=())
    cyl(satin,(.326,-1.438,.835),.008,.021,0,14)
    case(plastic,(.335,-1.437,.835),(.012,.02,.018),.003)
    flush('Bay | Body to engine connections')
    # Chassis harness. Keep rigid leads with the body while the battery travels.
    loom(.014,(-.496,-1.256,.889),(-.459,-1.264,.861),(-.37,-1.26,.875),
               (0,-1.26,.875),(.37,-1.26,.875),(.475,-1.278,.864),
               (.489,-1.312,.86),ties=(.08,.24,.425,.65,.841,.973))
    for s in (-1,1):
        for x in (.12,.271,.42):
            case(dark,(s*x,-1.244,.862),(.021,.044,.042),.004)
            collar(rubber,(s*x,-1.26,.875),(1,0,0),.017,.012)
            bolt(s*x,-1.238,.884,.005)
        cyl(rubber,(s*.14,-1.244,.778),.033,.023,1)
        loom(.009,(s*.14,-1.246,.778),(s*.14,-1.285,.787),
             (s*.131,-1.285,.851),(s*.11,-1.26,.875),ties=(.047,))
    # MAF pigtail, boot and lead into the right apron harness.
    for j,color in enumerate((ink,amber,rubber,red,blue)):
        x=-.472+.003*(j-2)
        pipe(color,.00142,(x,-1.633,.835),(x,-1.612,.835),
             (x+.004,-1.601,.826),(-.469,-1.59,.824),n=8)
    case(plastic,(-.471,-1.63,.836),(.029,.022,.021),.004)
    case(satin,(-.471,-1.63,.847),(.013,.014,.003),.001)
    loom(.007,(-.469,-1.59,.824),(-.481,-1.553,.833),(-.501,-1.496,.866),(-.503,-1.429,.884),(-.504,-1.339,.889),
         (-.496,-1.256,.889),ties=(.014,.1,.237))
    for x,y,z in [(-.681,-1.61,.812),(-.522,-1.796,.784),(-.501,-1.658,.806)]:
        case(dark,(x,y,z-.007),(.044,.032,.013),.003)
        bolt(x,y,z,.007,True)
    # Ground lugs and strain relief on the stationary section of the leads.
    for s in (-1,1):
        anchor=(s*.557,-1.36,.91)
        tip=eye(anchor,s*pi*.76)
        loom(.0065,tip,(s*.514,-1.416,.915),(s*.494,-1.466,.893),(s*.466,-1.48,.809),
             (s*.45,-1.478,.769),(s*.365,-1.493,.717),mm(s*336,127,99),
             ties=(.026,.108,.239))
    loom(.008,(.338,-1.84,.671),(.361,-1.798,.673),(.382,-1.572,.714),
         (.45,-1.478,.769),ties=(.031,.179))
    loom(.011,(.411,-1.79,.746),(.407,-1.674,.721),(.396,-1.559,.68),
         (.348,-1.454,.646),(.255,-1.337,.638),mm(141,333,138.5),
         ties=(.06,.212,.382))
    case(rubber,mm(141,333,138.5),(.028,.026,.026),.005)
    for x in (.438,.452):
        collar(rubber,(x,-1.775,.742),(1,0,0),.017,.009)
    flush('Bay | Body grounds, starter and MAF wiring')

    # Radiator spigots are defined in ej_cooling.radiator, not at the top
    # surface of the tanks. Start the hose before the moulded retaining bead.
    for s in (-1,1):
        z=.49+s*170/900
        x=s*122/900
        if s>0:
            end=[(.159,-2.085,.754),(.216,-2.033,.763),(.192,-1.967,.674),(.177,-1.963,.626)]
        else:
            end=[(-.168,-2.058,.29),(-.196,-2.004,.324),(-.164,-1.937,.383),(-.109,-1.911,.401)]
        hose(.024,(x,-2.181,z),(x,-2.139,z),*end,marks=((.048,ink),(.054,ink),(-.049,amber)))
        cyl(alloy,end[-1],.026,.048,1)
        # Motor connector axis corresponds to the rotation of its shroud.
        port=(s*304.5/900,-2.208+70/900,.49-s*80/900)
        case(plastic,(port[0]+s*.017,port[1],port[2]),(.018,.017,.024),.003)
        for j,color in enumerate((rubber,red)):
            pipe(color,.002,add(port,(s*.018,0,j*.006-.003)),
                 add(port,(s*.033,0,j*.006-.003)),(s*.382,-2.116,port[2]),n=8)
        loom(.006,(s*.382,-2.116,port[2]),(s*.398,-2.115,.622),
             (s*.391,-2.13,.718),(s*.373,-2.187,.74),ties=(.035,-.028))
    loom(.008,(-.373,-2.187,.74),(-.233,-2.189,.744),(.125,-2.181,.744),
         (.373,-2.187,.74),(.431,-2.125,.714),(.39,-2.031,.74),ties=(.107,.369,.69,.832))
    hose(.005,(.23,-2.197,.716),(.258,-2.18,.72),(.333,-2.159,.733),
         (.368,-2.128,.739),(.366,-2.045,.745))
    # Crimped radiator top supports with rubber-isolated locating pins.
    for s in (-1,1):
        x=s*251/900
        case(dark,(x,-2.197,.722),(.071,.058,.012),.005)
        cyl(rubber,(x,-2.208,.731),.02,.009)
        cyl(satin,(x,-2.208,.737),.011,.005)
        bolt(x,-2.208,.74,.007)
        for u in (-1,1):
            bolt(x+u*.026,-2.183,.73,.005)
    flush('Bay | Radiator hoses, fan leads and top mounts')

    # Hard/soft transitions on the accessory ports. Each end of a flexible
    # pressure line shares its centre with the corresponding swaged union.
    def crimp(r,*points):
        line=hose(r,*points,clips=())
        for s in (-1,1):
            c,t=station(line,.013*s)
            collar(alloy,c,t,r+.0022,.03,18)
            for d in (.003,.009,.016,.023):
                c,t=station(line,s*d)
                collar(satin,c,t,r+.0027,.0019,18)

    # Power steering pump and return. Metal unions on pressure line.
    pipe(steel,.008,(-.135,-1.933,.753),(-.135,-1.933,.779),(-.139,-1.891,.777),
         (-.18,-1.881,.773),(-.237,-1.893,.77),(-.265,-1.879,.743))
    crimp(.010,(-.265,-1.879,.743),(-.291,-1.852,.714),
          (-.322,-1.79,.625),(-.312,-1.701,.559),(-.251,-1.608,.463),(-.192,-1.472,.403))
    pipe(satin,.007,(-.192,-1.472,.403),(-.169,-1.457,.383),(-.19,-1.37,.35),
         (-.257,-1.328,.372))
    hose(.014,(-.177,-1.933,.753),(-.177,-1.933,.821),(-.147,-1.917,.836),
         (.018,-1.881,.839),(.179,-1.888,.821),(.271,-1.84,.805),
         (.335,-1.811,.726),(.365,-1.782,.698),marks=((.076,amber),(-.084,ink)))
    hose(.009,(.365,-1.761,.67),(.359,-1.732,.643),(.325,-1.657,.521),
         (.289,-1.442,.367),(.126,-1.33,.342),(-.257,-1.328,.372))
    # Suction/discharge pipes at the compressor, including service caps.
    for j in (0,1):
        x=.189+.042*j
        r=.009+.003*j
        p=(.269+j*.043,-1.885,.787+j*.019)
        pipe(alloy,r-.002,(x,-1.933,.752),(x,-1.933,.794+j*.024),
             (x+.023,-1.907,.811+j*.023),p)
        end=(.406,-1.523,.756) if j else (.34,-2.131,.677)
        if j:
            crimp(r,p,(.354,-1.867,.786),(.411,-1.811,.706),(.443,-1.717,.718),end)
            pipe(alloy,r-.002,end,(.391,-1.483,.762),(.302,-1.427,.789),
                 (.302,-1.296,.789),(.282,-1.244,.794))
            cyl(rubber,(.282,-1.245,.794),.024,.018,1)
        else:
            crimp(r,p,(.309,-1.901,.753),(.305,-2.032,.667),end)
            pipe(alloy,r-.002,end,(.35,-2.205,.66),(.345,-2.242,.605))
        a=x+.02
        z=.819+j*.023
        cyl(satin,(a,-1.909,z-.007),.008,.026,n=6)
        cyl(blue if j else plastic,(a,-1.909,z+.009),.010,.013,n=14)
        for k in range(12):
            t=tau*k/12
            cyl(blue if j else plastic,(a+.01*cos(t),-1.909+.01*sin(t),z+.009),.001,.011,n=6)
    flush('Bay | Steering and air conditioning lines')

    # Right-hand-drive brake booster, tandem cylinder and smaller clutch reservoir.
    cyl(dark,(-.421,-1.286,.734),.107,.081,1,44)
    for y in (-1.325,-1.291):
        collar(plastic,(-.421,y,.734),(0,1,0),.11,.011,44)
    cyl(alloy,(-.426,-1.381,.736),.029,.13,1)
    for y in (-1.342,-1.428):
        collar(satin,(-.426,y,.736),(0,1,0),.033,.013)
        cyl(rubber,(-.426,y,.774),.015,.043)
    case(bay.tank,(-.426,-1.369,.818),(.093,.115,.087),.014)
    case(bay.tank,(-.426,-1.369,.825),(.099,.121,.008),.003)
    cyl(bay.tank,(-.426,-1.369,.863),.031,.02)
    for j in (0,1):
        y=-1.372-.04*j
        cyl(brass,(-.459,y,.736),.009,.025,0,6)
        pipe(satin,.0034,(-.469,y,.736),(-.494,y,.731),(-.49,y-.064,.666),
             (-.504,-1.639,.657-.018*j),(-.492,-1.851,.628-.018*j),
             (-.472,-1.901,.643-.018*j))
    # Vacuum booster hose with a separate non-return valve.
    cyl(rubber,(-.363,-1.328,.783),.016,.03,1)
    hose(.009,(-.363,-1.337,.783),(-.364,-1.366,.78),(-.35,-1.429,.811),
         (-.336,-1.497,.827),(-.264,-1.537,.879),(-.147,-1.528,.903),(-.098,-1.519,.879),(-.074,-1.534,.81),mm(-36,128,255))
    cyl(dark,(-.359,-1.39,.793),.015,.024,1)
    collar(ink,(-.359,-1.39,.793),(0,1,0),.0153,.003)
    cyl(alloy,(-.297,-1.275,.734),.022,.076,1)
    cyl(bay.tank,(-.297,-1.292,.797),.03,.079)
    bay_cap=(-.297,-1.292,.839)
    cyl(plastic,bay_cap,.032,.014,n=32)
    loop(dark,add(bay_cap,(0,0,.007)),.025,.0018)
    pipe(steel,.0035,(-.297,-1.308,.731),(-.298,-1.34,.731),
         (-.229,-1.322,.65),(-.125,-1.294,.631),(.051,-1.33,.556))
    flush('Bay | RHD brake and clutch hydraulics')

    # Overflow/bleed lines and paired heater pipes at the firewall.
    hose(.006,(.331,-1.438,.835),(.307,-1.454,.835),(.291,-1.484,.828),
         (.29,-1.528,.784),(.306,-1.72,.713),(.298,-1.917,.712),(.193,-1.978,.659))
    hose(.011,(.372,-1.388,.713),(.372,-1.404,.674),(.349,-1.477,.652),
         (.262,-1.514,.631),(.19,-1.536,.612),mm(152,121,94))
    for j in (0,1):
        x=.023+.048*j
        cyl(rubber,(x,-1.245,.71),.022,.02,1)
        cyl(satin,(x,-1.272,.71),.014,.055,1)
        hose(.015,(x,-1.278,.71),(x,-1.329,.71),(x+.012,-1.364,.663),
             (x+.014,-1.433,.643),mm(50+44*j,152,113))
        x=.373+.013*j
        pipe(satin,.004,(x,-1.244,.783), (x,-1.27,.793),(x,-1.325,.79),
             (x,-1.468,.794),(x,-1.521,.744),(x,-1.577,.675))
        cyl(rubber,(x,-1.245,.783),.008,.016,1)
    for y in (-1.5,-1.45):
        case(dark,(.38,y,.793),(.054,.018,.021),.004)
        bolt(.396,y,.805,.005)
    for s in (-1,1):
        # Fuel hard lines terminate at the paired rear rail couplings.
        end=mm(s*114,188,167)
        pipe(satin,.0045,end,mm(s*118,215,164),mm(s*119,266,138),
             mm(s*118,319,139),mm(s*97,383,155),mm(s*97,404,155))
        cyl(rubber,mm(s*97,399,155),.012,.025,1)
        collar(steel,end,sub(end,mm(s*166,215,203)),.009,.012)
    flush('Bay | Heater and return pipes')

    # Two distinct top fasteners and isolated saddles on the intercooler.
    for s in (-1,1):
        x=s*.231
        case(dark,(x,-1.365,.891),(.044,.045,.009),.003)
        fit(tri,satin,'strap',(x,-1.365,.898),(1/900,)*3)
        for d in (-1,1):
            bolt(x,-1.365+d*12/900,.9,.0056)
        for y in (-1.47,-1.323):
            case(satin,(s*.203,y,.923),(.026,.015,.006),.002)
            bolt(s*.203,y,.926,.005)
    # Two flange ears where the compressor meets the charge elbow.
    for x in (-.335,-.267):
        case(alloy,(x,-1.442,.828),(.023,.026,.014),.004)
        bolt(x,-1.442,.836,.007)
    flush('GT | Intercooler stays and flange')

    # Visible retaining clips and seals, not attached to the removable battery.
    for y,z in [(-1.509,.858),(-1.37,.888)]:
        case(plastic,(-.504,y,z),(.023,.011,.021),.003)
        case(dark,(-.515,y,z-.008),(.04,.014,.009),.003)
        bolt(-.527,y,z-.004,.005)
    for x,y,z in [(-.426,-1.369,.835),(.373,-1.39,.796)]:
        # Moulding line and paired level marks on the face nearest the grille.
        for j in range(2):
            box(bay.tank,(x,y-.059-j*.0002,z-.025*j),(.04,.01,.0025))
        case(plastic,(x+.031,y-.055,z-.024),(.024,.022,.021),.003)
        for i,col in enumerate((ink,rubber)):
            pipe(col,.0015,(x+.027+i*.005,y-.063,z-.024),
                 (x+.027+i*.005,y-.078,z-.027),(x+.011,y-.096,z-.042),n=8)
        loom(.0045,(x+.011,y-.096,z-.042),(x-.013,y-.128,z-.05),
             (x*.86,-1.536,.766),(x*.79,-1.55,.776),ties=(.022,))
    for x,y in ((.547,-1.548),(.674,-1.553),(.456,-1.739)):
        case(dark,(x,y,.782),(.046,.089,.012),.005)
        case(plastic,(x,y,.752),(.034,.031,.053),.005)
        bolt(x,y,.789,.007,True)
    # Front header panel retainers, lamp feeds and bonnet switch.
    for s in (-1,1):
        case(dark,(s*.473,-2.101,.7),(.086,.045,.009),.004)
        for u in (-1,1):
            bolt(s*.473+u*.026,-2.101,.706,.006)
        loom(.008,(s*.373,-2.187,.74),(s*.432,-2.153,.701),
             (s*.475,-2.128,.68),(s*.543,-2.135,.65),(s*.618,-2.112,.627),
             ties=(.063,.177))
        case(plastic,(s*.618,-2.112,.627),(.042,.028,.029),.004)
    # Washer feed follows the side panel, away from the battery service path.
    cyl(plastic,(-.655,-1.971,.684),.016,.071)
    hose(.0038,(-.655,-1.969,.707),(-.703,-1.915,.721),(-.739,-1.807,.782),
         (-.751,-1.68,.814),(-.749,-1.491,.843),(-.734,-1.32,.871),
         (-.677,-1.237,.891),clips=())
    for y,z in [(-1.704,.81),(-1.541,.836),(-1.365,.864)]:
        case(plastic,(-.746,y,z),(.022,.014,.014),.003)
    flush('Bay | Apron clips, level sensors and lamp feeds')

    for s in (-1,1):
        # Additional casting flanges along the manifold parting line.
        for y in (-40,69):
            x=s*84
            case(satin,mm(x,y,245),(.024,.032,.016),.003)
            bolt(*mm(x,y,253),.006)
    flush('GT | Line retainers and manifold flanges')
    print(len(gaps),'hose and loom routes vs intake runners. Minimum bound %.2f mm'%(min(gaps)*900))
