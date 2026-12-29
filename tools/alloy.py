"""Five-spoke cast wheel in mm, matching the viewer's 17-inch tire and 5x100 hub."""
from math import cos, sin, tau, pi, sqrt, atan2, hypot
from body_fit import WIDTH, RADIUS


def build(material, quad, triangle, ring, batches):
    from chassis import smooth
    silver=material('Alloy | silver metallic','b4b8be',.67,.285)
    bevel=material('Alloy | turned lip','d8dadc',.84,.198)
    inner=material('Alloy | inner barrel','696e75',.58,.43)
    seat=material('Alloy | recess','51565c',.54,.35)
    chrome=material('Alloy | capped nuts','d5d9de',.88,.17)
    black=material('Alloy | valve rubber','16191e',.02,.65)
    blue=material('Alloy | domed enamel','0c2450',.38,.115)
    # Undo the nonuniform tire scale. Local X runs outwards on both sides.
    def xyz(x,y,z):
        return (.81845+x*.2631/WIDTH,y*.3674/RADIUS,z*.3674/RADIUS)
    def axle(x,r,a):
        return xyz(x,r*cos(a),r*sin(a))
    def lathe(m,points,n=240):
        ring(m,axle,points,n=n)
    lathe(inner,[(86,209),(78,203),(60,201),(37,199),(31,195),
                 (24,193),(-8,193),(-15,196),(-25,204),(-81,206),
                 (-92,210),(-94,216),(-91,222),(-86,224),(-84,216),
                 (-63,216),(-57,214),(-48,216),(78,216),(86,209)])
    lathe(silver,[(77,204),(86,203),(93,204),(97,205),(100,207),
                  (102,210),(102.8,214),(102.8,220),(101,224),(98,228),
                  (92,230),(90,234),(86,232),(86,224),(87,216),(76,216)])
    lathe(bevel,[(102.8,214),(103.1,215),(103.1,218),(102.8,219)])
    lathe(seat,[(102.9,220),(102.7,221),(101.9,223)])
    lathe(inner,[(43.25,29.3),(43.25,73),(46,76),(62,76)])
    lathe(silver,[(62,76),(68,75.5),(70,74),(71,72)])
    lathe(seat,[(43.25,29.3),(74,29.3),(75,30)])
    # Five annular sectors, each with a genuine open bore and tapered seat.
    # A circular boundary around each nut maps to the four sides of a sector.
    for j in range(5):
        phase=-pi/10+j*tau/5
        def local(x,r,w):
            c,s=cos(phase),sin(phase)
            return xyz(x,r*c-w*s,r*s+w*c)
        def nut(x,r,t):
            return local(x,50+r*cos(t),r*sin(t))
        def section(k):
            # Traverse the boundaries of one sector counterclockwise.
            t=(k%96)/24
            if t<1:r,a=72,(2*t-1)*pi/5
            elif t<2:r,a=72-42*(t-1),pi/5
            elif t<3:r,a=30,(5-2*t)*pi/5
            else:r,a=30+42*(t-3),-pi/5
            u,v=r*cos(a),r*sin(a)
            theta=atan2(v,u-50)
            return [nut(44,6.6,theta),nut(53,6.6,theta),nut(57,11.3,theta),
                    nut(58,14.4,theta),nut(68,15.2,theta),nut(70.4,16,theta),
                    nut(72,17.4,theta),nut(73,19,theta),
                    local(71+4*(72-r)/42,u,v)]
        rows=[section(k) for k in range(96)]
        for a,b in zip(rows,rows[1:]+rows[:1]):
            for k in range(8):
                quad(seat if k<5 else silver,a[k],a[k+1],b[k+1],b[k])
        ring(chrome,nut,[(53,6.6),(57.1,10.6),(59,11),(60,10.8)],n=48)
        ring(chrome,nut,[(59,10.8),(60,10.97),(73,10.97),(75,9.5)],n=6)
        ring(chrome,nut,[(75,9.5),(76,9.2),(76.7,8),(77.3,5),(77.5,0)],n=48)
        # Each station defines the face height, half-width and back depth.
        # Cubic interpolation blends the recessed centre into the broad lip.
        stations=[(61,74,25,48),(73,76,26,50),(88,81,24,55),
                  (106,88,21.5,62),(129,94,20,68),(155,98,21,71),
                  (179,100,24,74),(194,100.8,28,76),(203,101.4,35,78),(211,101.6,44,80)]
        def spoke(row):
            r,x,w,back=row
            angle=phase+pi/5
            def pt(depth,t):
                return xyz(depth,r*cos(angle)-t*sin(angle),r*sin(angle)+t*cos(angle))
            # Convex crown, chamfered sides and rounded underside.
            half=[(x-1.6*t*t,w*.76*t) for t in (0,.25,.5,.75,1)]
            half.extend([(x-2.1,w*.84),(x-3.1,w*.91),(x-4.9,w*.97),
                         (x-7,w),(back+4,w-2),(back+1,w-3),(back,w-6)])
            return [pt(h,t) for h,t in half]+[pt(back,0)]+[pt(h,-t) for h,t in half[:0:-1]]
        rows=[]
        for i in range(len(stations)-1):
            a,b,c,d=[stations[max(0,min(k,len(stations)-1))] for k in (i-1,i,i+1,i+2)]
            for k in range(6):
                t=k/6
                rows.append(spoke([v+.5*t*(w-u+t*(2*u-5*v+4*w-z+t*(3*v-u-3*w+z)))
                                   for u,v,w,z in zip(a,b,c,d)]))
        rows.append(spoke(stations[-1]))
        for a,b in zip(rows,rows[1:]):
            for k in range(len(a)):
                quad(inner if 10<=k<=14 else silver,a[k-1],b[k-1],b[k],a[k])
        for row in (rows[0],rows[-1]):
            for k in range(2,len(row)):triangle(silver,row[0],row[k-1],row[k])
    # Snap cap and shallow convex six-star enamel insert.
    lathe(black,[(73,30.1),(75.2,30.3),(75.4,29)],144)
    lathe(bevel,[(74,29.5),(76,29.6),(77.2,28),(77.4,26.8),(76.8,26)],144)
    lathe(blue,[(76.8,26),(77.5,22),(77.9,16),(78.2,10),(78.3,0)],144)
    def dome(y,z):
        return xyz(78.55-.0024*(y*y+z*z),y,z)
    for k in range(120):
        def oval(i,f):
            return dome(22*f*cos(tau*i/120),11.8*f*sin(tau*i/120))
        quad(chrome,oval(k,1),oval(k+1,1),oval(k+1,.925),oval(k,.925))
    for y,z,r in [(-9,2,8),(-4,-5.5,3.8),(2,5.3,3.1),(7,-4,4),(12,3,3.4),(16,-1.7,3)]:
        def tip(k):
            f=r*(.23 if k%2 else 1)
            return dome(y+f*cos(k*pi/4),z+.56*f*sin(k*pi/4))
        for k in range(8):triangle(chrome,dome(y,z),tip(k),tip(k+1))
    # Offset angled valve stem and textured dust cap between two spokes.
    def valve(x,r,t):
        return xyz(x,189-.56*(x-90)+r*cos(t),-58+r*sin(t))
    ring(black,valve,[(78,8),(87,7.6),(93,6),(100,4.7)],n=40)
    ring(bevel,valve,[(99,4.8),(102,4.8),(103,4.3)],n=40)
    ring(black,valve,[(102,5),(110,5),(111,4),(111,0)],n=40)
    for k in range(22):
        ring(black,valve,[(103,5.23),(109.6,5.23)],k*tau/22,(k+.45)*tau/22,n=2)
    smooth(batches)
