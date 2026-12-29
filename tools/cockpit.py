"""BL5 cockpit. Local measurements in thousandths of the donor Z-up frame."""
from math import sin,cos,pi,tau,hypot
from hardware import faces
from cabin import _wheel_point

# Five columns of seven pixels per character. Lit labels have real geometry.
FONT=dict(zip('0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.-+/: ',
    '3e5149453e 00427f4000 4261514946 2141454b31 1814127f10 2745454539 3c4a494930 0171090503 3649494936 064949291e 7e1111117e 7f49494936 3e41414122 7f4141221c 7f49494941 7f09090901 3e4149497a 7f0808087f 00417f4100 2040413f01 7f08142241 7f40404040 7f020c027f 7f0408107f 3e4141413e 7f09090906 3e4151215e 7f09192946 2649494932 01017f0101 3f4040403f 1f2040201f 7f2018207f 6314081463 0304780403 6151494543 0060600000 0808080808 08083e0808 2010080402 0036360000 0000000000'.split()))


def build(d,material,box,quad,tri,ring,flush):
    def mat(name,color,met=0,rough=.52,glow=0):
        return material('Cabin | '+name,color,met,rough,1,None,glow)
    satin=mat('satin titanium','aaaeb1',.58,.35)
    chrome=mat('dial rims','e1e3df',.82,.19)
    trim=mat('warm graphite','46454a',.26,.39)
    key=mat('soft touch','25262a',.04,.5)
    black=mat('recess','0c0d10',0,.78)
    face=mat('glass fascia','12171c',.16,.22)
    ink=mat('symbols','ece8db',0,.48,.23)
    white=mat('electroluminescent','f0f8ff',0,.42,1)
    red=mat('ruby','ff4332',.05,.38,.9)
    wine=mat('release','b92225',.04,.38)
    aqua=mat('fluorescent','72ffe1',0,.3,1)
    blue=mat('cool','43aee4',.1,.42,.8)
    orange=mat('amber','ffac42',0,.42,.85)
    fabric=mat('Alcantara','474649',0,.88)
    skin=mat('bolster','27272a',0,.54)
    seam=mat('double stitching','9a958e',0,.72)
    belt=mat('belt webbing','35353a',0,.67)
    pile=mat('cut pile','242529',0,.98)
    def xyz(x,y,z):
        return x/1000,y/1000,z/1000
    def cad(m,name,p,s=(1,1,1),frame=xyz):
        def pt(v):
            return frame(*(a+b*c for a,b,c in zip(p,v,s)))
        for a,b,c in faces(name):tri(m,pt(a),pt(b),pt(c))
    def block(m,x,y,z,w,l,h):
        box(m,xyz(x,y,z),xyz(w,l,h))
    def rect(f,m,x,v,w,h,z):
        quad(m,*(f(x+a*w/2,v+b*h/2,z) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]))
    def text(f,m,s,x,v,h,z):
        p=h/7
        for i,ch in enumerate(s):
            glyph=bytes.fromhex(FONT[ch])
            for j in range(7):
                start=None
                for k,byte in enumerate(glyph+b'\0'):
                    if (byte>>j)&1:
                        if start is None:start=k
                    elif start is not None:
                        cx=x+p*((i-(len(s)-1)/2)*6+(start+k-1)/2-2)
                        rect(f,m,cx,v+p*(3-j),p*(k-start),p,z)
                        start=None
    def line(f,m,x,y,u,v,w,z):
        l=hypot(u-x,v-y)
        a,b=(y-v)*w/(2*l),(u-x)*w/(2*l)
        quad(m,f(x-a,y-b,z),f(u-a,v-b,z),f(u+a,v+b,z),f(x+a,y+b,z))
    def dial(f,m,x,v,profile,n=48):
        ring(m,lambda z,r,a:f(x+r*cos(a),v+r*sin(a),z),profile,n=n)
    def disc(f,m,x,v,r,z,n=32):
        dial(f,m,x,v,[(z,r),(z,0)],n)
    def button(f,x,v,w,h,label='',m=key,color=ink,size=5,z=0):
        cad(m,'switch_key',(x,v,z),(w/22,h/13,.95),f)
        if label:text(f,color,label,x,v,min(size,w/(len(label)*.92)),z+3.89)
    def knob(f,x,v,r,z=0):
        cad(key,'knurled_dial',(x,v,z),(r/16,r/16,1.35),f)
        dial(f,chrome,x,v,[(z+5,r+.3),(z+7,r+.3),(z+8,r-1),(z+8,r-2)],48)
        for k in range(40):
            a=k*tau/40
            line(f,trim,x+(r-4)*cos(a),v+(r-4)*sin(a),x+(r-2)*cos(a),v+(r-2)*sin(a),.75,z+8.1)
        disc(f,key,x,v,r-4,z+8.2)

    # Recessed overlapping combination meter. Driver's right is negative X.
    def gauge(x,y,z):return xyz(-444-x,-727-.205*y+z,964+y)
    for x in (-139,139):
        dial(gauge,chrome,x,-17,[(-3,32),(2,32),(3,30),(3,28)],40)
        disc(gauge,black,x,-17,28,2.7)
        for i in range(9):
            a=(.25+i/16)*pi
            line(gauge,red if (i==8 and x<0) or (i==0 and x>0) else white,
                 x+19*cos(a),-17+19*sin(a),x+24*cos(a),-17+24*sin(a),1.25,3)
        text(gauge,ink,'E   F' if x<0 else 'C   H',x,-17,6,3)
        line(gauge,red,x,-25,x+(6 if x<0 else -2),-1,2.2,4)
        disc(gauge,trim,x,-25,4,5)
    for x in (-58,58):
        dial(gauge,trim,x,0,[(-18,60),(2,60),(3,59),(3,56)],64)
        dial(gauge,chrome,x,0,[(3,59),(4,58),(4,56)],64)
        disc(gauge,black,x,0,56,3,64)
        accel=x<0
        for i in range(46):
            a=(225-i*6)*pi/180
            r=45 if i%5==0 else 50
            color=red if accel and i>=35 else white
            line(gauge,color,x+r*cos(a),r*sin(a),x+54*cos(a),54*sin(a),1.5 if i%5==0 else .7,4.2)
            if i%5==0:
                text(gauge,color,str(i//5 if accel else 4*i),x+37*cos(a),37*sin(a),8 if accel else 6.3,4.5)
        text(gauge,ink,'X1000' if accel else 'KM/H',x,15,4.8,4.6)
        rect(gauge,face,x,-23,41,12,4.5)
        text(gauge,orange,'  14 C' if accel else '083517',x,-23,6.1,4.7)
        disc(gauge,satin,x,0,8,7)
        disc(gauge,key,x,0,6.5,8)
    line(gauge,red,65,7,23,-35,2.2,6)
    flush('Cockpit | Luminescent cluster')
    # Pivot-local needle. The engine system supplies crank speed in rpm.
    def needle(x,v,z):return xyz(-x,z,v)
    line(needle,red,6,6,-35,-35,2.6,0)
    line(needle,white,-25,-25,-35,-35,.65,.3)
    flush('Display/RPM')
    d['nodes'][-1]['translation']=gauge(-58,0,14)

    # Centre stack and the separate navigation binnacle above the vents.
    def nav(x,v,z):return xyz(-x,-606-.36*v+z,931+v)
    cad(trim,'head_unit',(0,0,-13),(1.22,1.28,1.2),nav)
    cad(key,'head_unit',(0,0,-5),(1.16,1.2,.7),nav)
    rect(nav,black,0,0,190,108,4)
    for s in (-1,1):
        for j,label in enumerate(['MAP','INFO','MENU','BACK'] if s<0 else ['+','-','DEST','SET']):
            button(nav,s*105,39-26*j,16,22,label,size=4)
    flush('Control/Map')
    display=mat('navigation LCD','203647',.03,.37,.45)
    road=mat('map streets','657985',0,.48,.4)
    water=mat('bay','327399',0,.5,.5)
    park=mat('park','426862',0,.67,.4)
    for info in (False,True):
        rect(nav,display,0,0,184,102,4.5)
        if not info:
            rect(nav,park,-53,18,42,35,4.6)
            rect(nav,park,22,-21,31,15,4.6)
            for x in range(-80,82,16):line(nav,road,x-7,-39,x+8,43,.75,4.9)
            for v in range(-30,43,13):line(nav,road,-90,v+6,91,v-6,.7,4.9)
            line(nav,water,-32,37,77,-36,8,5)
            for path,col in [([(-90,18),(-55,4),(-4,4),(25,32),(91,31)],ink),
                             ([(-52,-39),(-34,-15),(-5,4),(4,40)],orange),
                             ([(37,-39),(30,6),(47,40)],ink)]:
                for a,b in zip(path,path[1:]):line(nav,col,*a,*b,2.6,5.4)
            for color,r,z in [(black,7,6),(red,5,6.2)]:
                tri(color,nav(-5,4+r,z),nav(-5-r,4-r,z),nav(-5+r,4-r,z))
            text(nav,white,'TOKYO',-55,26,6,6)
            text(nav,ink,'BAY',61,-13,5,6)
        else:
            text(nav,white,'TRIP INFORMATION',0,22,9,5)
            text(nav,aqua,'0 KM/H',0,0,12,5)
            text(nav,ink,'OUTSIDE   14 C',0,-24,7,5)
        for v in (-44,44):rect(nav,black,0,v,184,14,7)
        text(nav,white,'DVD NAVI          12:45',0,44,7,7.3)
        text(nav,ink,'N    200 M      MAP / INFO',0,-44,5.8,7.3)
        flush('Display/Info' if info else 'Display/Map')
    def stereo(x,v,z):return xyz(-x,-543-.21*v+z,691+v)
    cad(trim,'head_unit',(0,0,-28),(1.61,2.44,2.25),stereo)
    cad(face,'head_unit',(0,38,-10),(1.53,1.54,1.1),stereo)
    for x in (-148,148):rect(stereo,satin,x,36,2,144,3.8)
    text(stereo,ink,'MCINTOSH',0,101,8,4)
    rect(stereo,black,0,85,154,5,4)
    rect(stereo,satin,0,88,154,.8,4.2)
    rect(stereo,black,0,51,172,42,4)
    flush('Control/Power')
    for i in range(6):
        button(stereo,(i-2.5)*29,14,27,17,str(i+1),size=7,z=5)
        flush('Control/Preset'+str(i+1))
    for j,label in enumerate(['FM','AM','CD','AUX','SCAN','RPT','DISP']):
        button(stereo,(j-3)*34,-12,32,19,label,z=5)
    for x in (-113,113):
        button(stereo,x,94,37,15,'LOAD' if x<0 else 'EJECT',z=5)
    flush('Control/Tune')
    for x in (-119,119):
        knob(stereo,x,48,23,10)
        text(stereo,ink,'VOL' if x<0 else 'TUNE',x,48,6,18.5)
        flush('Control/Power' if x<0 else 'Control/Tune')
    for j,freq in enumerate(('80.0','81.3','82.5','83.0','84.7','89.7')):
        text(stereo,aqua,'FM'+str(j+1),-60,51,9,5)
        text(stereo,aqua,freq,0,51,18,5)
        text(stereo,aqua,'MHZ',60,51,8,5)
        flush('Display/FM'+str(j))
    text(stereo,ink,'AUDIO OFF',0,51,9,5)
    flush('Display/Off')
    cad(key,'head_unit',(0,-77,-5),(1.39,.81,1.1),stereo)
    rect(stereo,black,0,-60,141,25,10)
    for x in (-104,104):
        knob(stereo,x,-73,25,13)
        text(stereo,white,'AUTO' if x<0 else 'OFF',x,-73,6,21.5)
        for j in range(25):
            a=(212-10*j)*pi/180
            line(stereo,blue if j<12 else red,x+28*cos(a),-73+28*sin(a),x+31*cos(a),-73+31*sin(a),2,10)
    for i,label in enumerate(['A/C','MODE','FAN','REAR','FRONT']):
        button(stereo,(i-2)*31,-94,29,18,label,z=9)
    flush('Control/Climate')
    for i,temp in enumerate((22,23,24,21)):
        text(stereo,white,str(temp)+'.0',-44,-60,12,11.8)
        text(stereo,white,str(temp)+'.0',44,-60,12,11.8)
        text(stereo,aqua,'AUTO',0,-60,8,11.8)
        flush('Display/AC'+str(i))

    # Wheel coordinates are local to the inclined steering shaft.
    def wheel(x,v,z):return _wheel_point(-x*.001,-v*.001,z*.001)
    for s in (-1,1):
        x=s*116
        cad(trim,'switch_key',(x,11,49),(1.72,4.35,1.1),wheel)
        for j,label in enumerate(['VOL +','MODE','VOL -'] if s<0 else ['+','SET','-']):
            button(wheel,x,28-17*j,31,14,label,size=5.5,z=54)
        flush('Control/Power' if s<0 else 'Control/Tune')
    text(wheel,ink,'SRS AIRBAG',0,-32,4.3,74)
    for s in (-1,1):
        for j in range(10):
            x=s*(76+j*9)
            line(wheel,trim,x,1,x,5,1.6,47)
    # Stalk bezels, etched bands and stalk end switches.
    for s in (-1,1):
        def stalk(z,r,a):return xyz(-443+s*z,-583+cos(a)*r,908+z*.10+r*sin(a))
        ring(key,stalk,[(57,9),(129,11),(131,14),(159,14),(161,16),(195,16),(198,14),(198,0)],n=24)
        for i in [133,154,165,184]:
            ring(satin,stalk,[(i,16.3),(i+1,16.3)],n=24)
        def stalkprint(x,v,z):return xyz(-443+s*174-x,-566+z,926+v)
        text(stalkprint,ink,'OFF' if s<0 else 'INT',0,0,5,0)
    flush('Cockpit | Turn and wiper controls')
    # Hazard rocker, dashboard accent and glovebox lock.
    def dash(x,v,z):return xyz(-x,-565+z-.2*v,833+v)
    button(dash,0,0,42,19,'',key,z=0)
    for a,b in [((-8,-5),(8,-5)),((-8,-5),(0,6)),((0,6),(8,-5))]:
        line(dash,red,*a,*b,1.6,4)
    for s in (-1,1):
        for j in range(6):
            rect(dash,satin,s*(48+17*j),0,13,.9,1)
    flush('Control/Hazard')
    for s in (-1,1):
        tri(aqua,gauge(126*s,28,5),gauge(118*s,34,5),gauge(118*s,22,5))
        rect(gauge,aqua,s*115,28,7,5,5)
    flush('Display/Hazard')
    # Mirror selector, power fold key and illumination wheel below the outer vent.
    def lower(u,v,z):return xyz(-713-u,-614-.04*v+z,777+v)
    cad(trim,'head_unit',(0,0,-12),(.72,.67,1.3),lower)
    button(lower,-47,0,24,44,'',z=5)
    for j in range(-4,5):
        rect(lower,satin,-47,3*j,12,1,9)
    button(lower,-15,0,28,40,'FOLD',z=5)
    button(lower,26,15,41,12,'L   R',z=5)
    dial(lower,key,25,-9,[(4,17),(10,17),(11,0)],28)
    for k in range(4):
        a=k*pi/2
        disc(lower,ink,25+11*cos(a),-9+11*sin(a),1.25,12,8)
    flush('Cockpit | Mirror and illumination switches')

    # Three separate pedals in RHD order, with pads and a fixed left footrest.
    for x,y,z,w,h in [(-343,-844,341,68,146),(-449,-857,394,66,65),
                      (-562,-857,394,66,65),(-696,-835,342,58,136)]:
        def pedal(u,v,d):return xyz(x-u,y-v*.30+d,z+v+d*.30)
        cad(satin,'pedal_plate',(0,0,0),(w/62,1,h/70),
            lambda a,b,c:pedal(-a,c,b))
        for k in range(-int(h/24),int(h/24)+1):
            for col in (-1,1):
                button(pedal,col*w*.218,k*10.4,w*.35,6.6,'',black,z=4)
        for u in (-1,1):
            disc(pedal,trim,u*(w/2-6),h/2-7,2.4,6,10)
    flush('Cockpit | Manual pedal pads')

    # Fitted mats with chamfered corners, piped edge and anti-slip heel patch.
    for s in (-1,1):
        edge=[(320,-907),(748,-907),(778,-876),(778,-480),(730,-376),(276,-376),
              (244,-413),(244,-585),(287,-740)]
        def floor(x,v,z):return xyz(s*x,v,261+z+max(0,-v-826)*.17)
        for i,(x,y) in enumerate(edge):
            X,Y=edge[i-1]
            # Split the front lip at the footwell bend rather than spanning it.
            def strip(t,k):
                xx=x+(X-x)*t
                yy=y+(Y-y)*t
                return floor(493+(xx-493)*k,-623+(yy+623)*k,0)
            for k in range(12):
                quad(pile,strip(0,k/12),strip(0,(k+1)/12),strip(1,(k+1)/12),strip(1,k/12))
            line(floor,trim,x,y,X,Y,9,2)
            line(floor,seam,x,y,X,Y,1.6,3)
        for x in (314,710):
            disc(floor,key,x,-450,15,2)
            disc(floor,satin,x,-450,9,3)
            disc(floor,black,x,-450,6,4)
        if s<0:
            rect(floor,black,572,-683,285,175,3)
            for i in range(17):
                rect(floor,trim,572,-759+i*9.5,271,4,4)
        def badge(u,v,z):return floor(473-s*u,-507-v,z)
        rect(badge,key,0,0,154,33,3)
        text(badge,seam,'LEGACY',0,0,17,4)
    flush('Cockpit | Bound floor mats')

    # Pattern on the shifter cap, leather bellows and console gaiter trim.
    def cap(x,v,z):return xyz(-24-x,-375-v,734+z)
    dial(cap,chrome,0,0,[(-6,23),(0,23),(2,20)],36)
    disc(cap,key,0,0,20,2)
    for i,letter in enumerate('12345R'):
        x=i//2*10-10
        text(cap,white,letter,x,10 if i%2==0 else -10,5.6,2.3)
        line(cap,satin,x,-6,x,6,.86,2.4)
    line(cap,satin,-10,0,10,0,1.2,2.4)
    def boot(z,r,a):
        f=1+.045*cos(a*8+z*.016)+.06*cos(a*4)
        return xyz(-21+(r*f)*cos(a),-391+(z-590)*.19+r*f*sin(a),z)
    ring(skin,boot,[(533,89),(550,82),(559,79),(565,83),(584,61),(590,65),
                    (605,53),(612,54),(637,31),(643,32),(650,22)],n=64)
    ring(chrome,boot,[(644,30),(650,30),(654,23)],n=48)
    for i in range(18):
        x,y,z=boot(542+6*i,87-3.5*i,.8)
        block(seam,x*1000,y*1000,z*1000,1.6,3,3)
    # Manual parking brake release, twin heated-seat switches.
    block(satin,-74,-278,596,21,30,17)
    def tunnel(x,v,z):return xyz(54-x,-164-v,540+z)
    cad(trim,'head_unit',(0,0,-12),(.54,.81,1.2),tunnel)
    for s in (-1,1):
        button(tunnel,s*22,0,30,51,'HI',z=5)
        text(tunnel,ink,'LO',s*22,-18,5,9)
        rect(tunnel,black,s*22,16,13,4,9)
    flush('Control/Heat')
    rect(tunnel,orange,22,16,13,4,9.3)
    flush('Display/Heat')
    text(gauge,orange,'ON',0,-50,5,8)
    flush('Display/Ignition')

    # Door armrest and power window bank, on the sloping switch panel.
    for s in (-1,1):
        def door(u,v,z):return xyz(s*(846+u),-452-v*.4+z,690+v+z*.4)
        cad(trim,'switch_key',(0,0,2),(3.38,10.8,1.6),door)
        flush('Cockpit | Switch housing '+str(s))
        if s<0:
            for i in (-1,1):
                for j in (-1,1):
                    button(door,i*16,17+j*20,28,34,'AUTO' if i==1 and j>0 else '',z=10)
                    rect(door,satin,i*16,9+j*20,19,2,14.2)
                    flush('Control/Window'+str((1-i)//2+(1-j)))
            button(door,0,-36,53,22,'LOCK',z=10)
            flush('Control/Lock')
            rect(door,orange,18,-36,6,3,14)
            flush('Display/Lock')
        else:
            button(door,0,10,40,52,'',z=10)
            flush('Control/Window1')
        # Recessed tweeter at the front of the door card.
        def tweeter(u,v,z):return xyz(s*(806-z-.16*v),-666+u,1008+v)
        ring(key,lambda z,r,t:tweeter(r*cos(t),r*sin(t),z),
             [(-36,37),(-4,36),(0,34),(1,32),(1,28)],n=48)
        disc(tweeter,trim,0,0,32,1)
        disc(tweeter,black,0,0,28,2)
        for j in range(-5,6):
            rect(tweeter,key,0,j*4.5,2*(27**2-(j*4.5)**2)**.5,2,3)
        flush('Cockpit | Door panels and power windows '+str(s))

    # Separate centre cushions, raised edges and twin rows of topstitching.
    for s in (-1,1):
        cx=477*s
        profile=[(-421,555),(-384,572),(-316,565),(-215,523),(-116,487),(20,469),(126,465)]
        def cushion(u,v,h):
            for (a,b),(c,e) in zip(profile,profile[1:]):
                if a<=v<=c:
                    z=b+(e-b)*(v-a)/(c-a)
                    return xyz(cx+u,v,z+10+abs(u/156)**3*15+h)
            raise ValueError(v)
        def panel(pt,lo,hi,width):
            for j in range(5):
                step=(hi-lo)/5
                def pos(i,k):
                    u=i/9
                    v=lo+step*(j+.015+.97*k/6)
                    return pt(width*u,v,(2+6*sin(pi*k/6))*(1-u*u))
                for i in range(-9,9):
                    for k in range(6):
                        quad(fabric,pos(i,k),pos(i+1,k),pos(i+1,k+1),pos(i,k+1))
            for side in (-1,1):
                for inset in (3,8):
                    for j in range(58):
                        v=lo+(hi-lo)*j/58
                        rect(pt,seam,side*(width-inset),v+2,1.35,4,2)
                for j in range(24):
                    a=lo+(hi-lo)*j/24
                    b=lo+(hi-lo)*(j+1)/24
                    def bolster(t,v):
                        return pt(side*(width+t*59),v,21*sin(pi*t)-13*t)
                    for k in range(6):
                        quad(skin,bolster(k/6,a),bolster(k/6,b),bolster((k+1)/6,b),bolster((k+1)/6,a))
        panel(cushion,-419,114,151)
        def back(u,z,h):
            return xyz(cx+u,139+.377*(z-636)-h-.00034*u*u,z)
        panel(back,624,949,143)
        # Embroidered seat label on the upper backrest.
        def label(u,v,z):return back(-u,966+v,z)
        text(label,seam,'LEGACY',0,0,14,5)
        flush('Seat/Cushion' if s<0 else 'Passenger | Cushion')
        for t in (-1,1):
            block(trim,cx+t*192,-67,293,39,535,32)
            block(satin,cx+t*192,-88,308,22,510,9)
            block(black,cx+t*192,-318,314,48,68,17)
            cad(satin,'bolt',(cx+t*192,-323,324),(8,)*3)
        flush('Cockpit | Fixed rails '+str(s))
        def switches(u,v,z):return xyz(s*(768+z),-176+u,388+v)
        cad(trim,'switch_key',(0,0,0),(8.5,4.7,1.3),switches)
        button(switches,-53,0,42,18,z=7)
        flush('Control/Forward' if s<0 else 'Passenger | Front switch')
        button(switches,-10,0,42,18,z=7)
        button(switches,42,4,16,39,z=7)
        disc(switches,key,73,0,11,7)
        flush('Control/Back' if s<0 else 'Passenger | Rear switch')

        # Webbing runs down the B-pillar over the guide, into the sill anchor.
        path=[(819,302,477),(811,309,738),(795,317,1048),(758,322,1176),
              (738,316,1185),(731,299,1175),(755,193,1012),(758,143,829),
              (766,81,640),(777,49,478),(776,41,340)]
        def weave(i,d,lift=0):
            x,y,z=path[i]
            return xyz(s*(x+d*.23-lift),y+d,z)
        for i in range(len(path)-1):
            if s<0 and i==5:flush('Safety | Driver retractor')
            for a,b,m in [(-26,26,belt),(-24,-22,trim),(22,24,trim),(-19,-18,seam),(18,19,seam)]:
                h=0 if m==belt else .55
                quad(m,weave(i,a,h),weave(i,b,h),weave(i+1,b,h),weave(i+1,a,h))
        def sideview(u,v,z):return xyz(s*(758-z),193+u,1001+v)
        cad(satin,'belt_tongue',(0,0,6),(1.54,1.37,1),sideview)
        button(sideview,0,18,64,23,z=10)
        flush('Display/Parked' if s<0 else 'Safety | Passenger strap')
        def guide(u,v,z):return xyz(s*(750-z),311+u,1183+v)
        cad(key,'switch_key',(0,0,0),(4,4.3,4),guide)
        dial(guide,trim,0,0,[(16,16),(19,16),(19,0)],28)
        disc(guide,key,0,0,10,19.5)
        flush('Safety | '+('Driver' if s<0 else 'Passenger')+' belt')
        cad(key,'seat_buckle',(s*195,-30,532))
        block(wine,s*195,-37,564,35,10,9)
        block(black,s*195,-24,557,34,4,11)
        block(black,s*195,-30,459,24,18,92)
        flush('Control/Belt' if s<0 else 'Safety | Passenger receiver')


    # A second webbing pose is latched at the driver's inboard receiver.
    # Width vector follows the local normal in the visible plane.
    shoulder=[(-731,299,1175),(-694,91,1126),(-600,36,1014),(-475,12,873),
              (-336,-12,721),(-268,-31,650),(-195,-30,578)]
    lap=[(-195,-30,578),(-262,-76,613),(-363,-111,593),(-534,-114,586),
         (-678,-61,613),(-739,-22,558),(-776,41,340)]
    for path in (shoulder,lap):
        def strap(i,u,h):
            x,y,z=path[i]
            a,_,b=path[max(0,i-1)]
            c,_,e=path[min(len(path)-1,i+1)]
            length=hypot(c-a,e-b)
            return xyz(x-u*(e-b)/length,y-h,z+u*(c-a)/length)
        for i in range(len(path)-1):
            for a,b,m,h in [(-26,26,belt,0),(-24,-22,seam,.5),(22,24,seam,.5),(-19,-18,trim,.5),(18,19,trim,.5)]:
                quad(m,strap(i,a,h),strap(i+1,a,h),strap(i+1,b,h),strap(i,b,h))
    cad(satin,'belt_tongue',(-195,582,-26),frame=lambda x,z,y:xyz(x,y,z))
    block(key,-195,-28,600,56,22,32)
    flush('Display/Belt')
    # Red seat-belt reminder, between dials.
    disc(gauge,red,0,45,2.4,4)
    line(gauge,red,0,41,0,34,4,4)
    line(gauge,red,-5,41,5,34,1.4,4.1)
    flush('Display/Warning')

    # Nodes with alternative dial readouts start collapsed in static GLB viewers.
    for n in d['nodes']:
        name=n.get('name','')
        if name.startswith('Display/') and name.split('/')[1] not in ('Map','FM0','AC0','RPM','Warning','Parked'):
            n['scale']=[0,0,0]
