"""Local-space optical details for the supplied Sketchfab Legacy B4.

The original OBJ uses Z up. The nose is at negative Y. Keep the lamp
materials independent of the glass so Bevy can switch just the bulbs on.
"""
from math import cos, sin, sqrt, tau
import struct


def refine_optics(d, buf, offset, material, box, quad, triangle, ring, flush, batches):
    mats = {m['name']: i for i, m in enumerate(d['materials'])}
    meshes = {m['name']: m for m in d['meshes']}
    chrome = mats['Polished edge']
    seal = mats['Seal']
    enamel = mats['Badge enamel']
    mask = material('Optics | graphite baffle', '20242b', .15, .41)
    polished = material('Optics | aluminium reflector', 'e1e3e1', .81, .21)
    satin = material('Optics | satin reflector', '79828a', .57, .32)
    capsule = material('Optics | quartz capsule', 'c5c6bb', .31, .18)
    tint = material('Optics | smoked crystal', '475161', .27, .12)
    amber = material('Optics | amber flutes', 'ed8c25', .23, .19)
    ruby = material('Optics | ruby surround', '8a0710', .22, .21)
    red = material('Optics | stop reflector', 'b00d1b', .23, .15)
    clear = material('Optics | reversing lens', '848c94', .52, .26)
    grille = material('Grille | injection moulding', '33363a', .22, .42)
    plate = material('Display plate | lettering', 'dddfe0', .18, .4)

    # Projector glass is used exclusively in the two dipped beam assemblies.
    projector = d['materials'][mats['Projector glass']]
    projector['name'] = 'Low beam lens'
    tail = material('Tail lamp lens', 'c40819', .2, .15)
    for i in (7, 8):
        d['meshes'][i]['primitives'][0]['material'] = tail
    # The donor has bright bare aluminium behind a transparent lens in the
    # whole rear housing. Keep a clear, distinct middle reversing section.
    d['meshes'][36]['primitives'][0]['material'] = red
    d['meshes'][1]['primitives'][0]['material'] = seal

    def faces(mesh_index):
        for group in d['meshes'][mesh_index]['primitives']:
            pos = d['accessors'][group['attributes']['POSITION']]
            idx = d['accessors'][group['indices']]
            assert pos['componentType'] == 5126 and idx['componentType'] == 5125
            start = offset(idx)
            for ids in struct.iter_unpack('<3I', buf[start:start+idx['count']*4]):
                yield [struct.unpack_from('<3f', buf, offset(pos)+12*k) for k in ids]

    # Fit the markings to the inside of the actual glass. Sampling the
    # triangles in XY follows the compound curvature at the C-pillars.
    glass = [face for face in faces(14)
             if all(abs(x) < .73 and (y < 0 or y > 1.2) for x, y, z in face)]

    def on_glass(x, y):
        for (u,v,h), (a,b,c), (e,f,g) in glass:
            det = (a-u)*(f-v) - (b-v)*(e-u)
            if abs(det) < 1e-10:
                continue
            s = ((x-u)*(f-v)-(y-v)*(e-u))/det
            t = ((a-u)*(y-v)-(b-v)*(x-u))/det
            if s >= -1e-5 and t >= -1e-5 and s+t <= 1.00001:
                return x, y, h+s*(c-h)+t*(g-h)-.0018
        raise ValueError(f'No glass at {x}, {y}')

    trace = material('Rear defroster | fired conductor', '835039', .32, .43)
    bus = material('Rear defroster | bus bars', '382c24', .2, .55)
    def rear(u, v):
        x = u * (.581 + .079*v)
        return on_glass(x, 1.422 + v*.554 - .105*x*x)

    for row in range(13):
        v = row/12
        for j in range(48):
            a, b = j/24-1, (j+1)/24-1
            quad(trace, rear(a,v), rear(b,v), rear(b,v+.0021), rear(a,v+.0021))
    for side in (-1, 1):
        for j in range(24):
            a, b = j/24, (j+1)/24
            quad(bus, rear(side,a), rear(side,b), rear(side*.994,b), rear(side*.994,a))
    flush('Rear glass | heated grid')

    # The ceramic frit feathers out in progressively smaller dots.
    def header(x):
        return -.334 + .18*x*x - .058*max(0, 1-(x/.125)**2)**2

    for j in range(96):
        a, b = (j-48)*.0128, (j-47)*.0128
        quad(seal, on_glass(a,-.3+.18*a*a), on_glass(b,-.3+.18*b*b),
             on_glass(b,header(b)), on_glass(a,header(a)))
    for row in range(4):
        for col in range(-102, 102):
            x = col*.006 + (row%2)*.003
            r = .00242-.00042*row
            _, y, z = on_glass(x, header(x)-.004-row*.005)
            quad(seal, (x-r,y,z), (x,y+r,z+.45*r), (x+r,y,z), (x,y-r,z-.45*r))
    flush('Windshield | ceramic frit')

    def refractive_ribs(face, axis, spacing, width, finish, outward):
        # Intersect a series of shallow prism ridges with the donor surface
        # instead of fitting a single rectangle over a curved lamp.
        lo = min(pt[axis] for pt in face)
        hi = max(pt[axis] for pt in face)
        for band in range(int(lo//spacing), int(hi//spacing)+1):
            value = (band+.5)*spacing
            ends = []
            for j in range(3):
                a, b = face[j-1], face[j]
                if (a[axis] < value) == (b[axis] < value):
                    continue
                t = (value-a[axis])/(b[axis]-a[axis])
                ends.append(tuple(u+t*(v-u) for u, v in zip(a,b)))
            if len(ends) != 2:
                continue
            a, b = ends
            slope = -1.6 * (1 if a[0] > 0 else -1) if axis == 0 else -.24
            def lift(p, amount, dy):
                q = list(p)
                q[axis] += amount
                q[1] += outward * (dy+slope*amount)
                return tuple(q)
            quad(finish, lift(a,-width,.0008), lift(b,-width,.0008),
                 lift(b,width,.0014), lift(a,width,.0014))

    for i in (7, 8, 36):
        for face in faces(i):
            refractive_ribs(face, 2, .009, .0009, ruby if i != 36 else tail, 1)
    for face in faces(35):
        if max(p[1] for p in face) < -1.96:
            refractive_ribs(face, 0, .006, .0007, amber, -1)
    for face in faces(16):
        if min(p[1] for p in face) > 2.2:
            if .86 < sum(p[2] for p in face)/3 < .93:
                signal = sum(abs(p[0]) for p in face)/3 > .695
                refractive_ribs(face, 2, .0075, .00072, amber if signal else clear, -1)
    flush('Prismatic lens ribs')

    for side in (-1, 1):
        def projector_point(depth, radius, angle):
            return (side*(.673+radius*cos(angle)), -depth, .675+radius*sin(angle))

        # Matte retaining ring with a narrow polished lip and scalloped bezel.
        ring(mask, projector_point, [(2.193,.061), (2.202,.057), (2.204,.049)], n=40)
        ring(chrome, projector_point, [(2.204,.056), (2.205,.054)], n=40)
        for k in range(12):
            a = tau*k/12
            ring(satin, projector_point, [(2.205,.051), (2.206,.047)], a, a+.27, n=3)

        def main(depth, radius, angle):
            dx, dz = radius*cos(angle), radius*sin(angle)
            return side*(.544+dx*1.1), -depth+.45*dx, .666+dz

        # Inboard high-beam bowl. Alternating flutes sit behind a central
        # bulb shield and in front of the plain donor reflector.
        ring(mask, main, [(2.254,.051), (2.258,.047), (2.256,.044)], n=32)
        ring(polished, main, [(2.259,.049), (2.26,.046)], n=32)
        for k in range(32):
            a, b = tau*k/32, tau*(k+1)/32
            ring(polished if k%2 else satin, main,
                 [(2.257,.045), (2.232,.034), (2.217,.014)], a, b, n=1)
        ring(mask, main, [(2.218,.015), (2.244,.012)], n=20)
        ring(capsule, main, [(2.244,.012), (2.25,.009), (2.253,0)], n=20)
        ring(chrome, main, [(2.251,.009), (2.252,.007)], n=20)

        def fog(depth, radius, angle):
            dx, dz = radius*cos(angle), radius*sin(angle)
            return side*(.710+dx), -depth+.58*dx-.40*dz, .336+dz

        # Recessed fog lamps lie behind the sloping bumper covers.
        ring(mask, fog, [(2.256,.035), (2.264,.033), (2.263,.029)], n=28)
        ring(chrome, fog, [(2.264,.032), (2.265,.03)], n=28)
        ring(tint, fog, [(2.263,.029), (2.259,.021), (2.257,.01)], n=28)
        ring(capsule, fog, [(2.257,.01), (2.26,.007), (2.261,0)], n=20)
        for k in range(14):
            a = tau*k/14
            ring(satin, fog, [(2.264,.028), (2.258,.012)], a, a+.19, n=1)
        flush('Headlamp reflectors and fog lamp %s' % side)

    # Swap the rectangular upper insert for a gently curved honeycomb.
    # Keep the existing central badge, chrome wings and lower intake.
    inserts = meshes['Grille inserts']
    inserts['primitives'] = [p for p in inserts['primitives']
                             if p['material'] != mats['Satin graphite']]
    def edge(x, z, depth):
        return x, -depth+.12*x*x, z

    pitch = .025
    step = pitch*sqrt(3)/2
    for row in range(-2,3):
        for col in range(-14,14):
            x = pitch*(col+.5*(row%2))
            z = .642+step*row
            if abs(x) > .344 or (abs(x) < .053 and abs(row) < 2):
                continue
            def rim(k, scale, depth):
                angle = tau*(k+.5)/6
                radius = pitch*scale/sqrt(3)
                return edge(x+radius*cos(angle),z+radius*sin(angle),depth)
            for k in range(6):
                quad(grille, rim(k,1,2.354), rim(k+1,1,2.354),
                     rim(k+1,.84,2.352), rim(k,.84,2.352))
                quad(mask, rim(k,.84,2.352), rim(k+1,.84,2.352),
                     rim(k+1,.84,2.342), rim(k,.84,2.342))
    flush('Upper grille | moulded honeycomb')

    # Rear badge and small dealer-style LEGACY plate. The rear view has
    # negative X to the right in the original OBJ frame.
    def oval(depth, radius, angle):
        return -.054*radius*cos(angle),depth,1.0515+.027*radius*sin(angle)
    ring(chrome, oval, [(2.534,1.05), (2.54,1.), (2.541,.92)], n=32)
    ring(enamel, oval, [(2.541,.92), (2.544,0)], n=32)
    for x,z,r in [(-.019,.005,.017),(-.012,-.010,.007),(.006,-.005,.006),
                  (.019,.007,.007),(.023,-.012,.006),(.035,.001,.006)]:
        def tip(k):
            a = tau*k/8
            f = r*(.19 if k%2 else 1)
            return -x+f*cos(a),2.5448,1.0515+z+f*.56*sin(a)
        for k in range(8):
            triangle(chrome,(-x,2.5448,1.0515+z),tip(k),tip(k+1))

    d['meshes'][4]['primitives'][0]['material'] = mask
    glyphs = {
        'L': [[(0,1),(0,0),(.9,0)]],
        'E': [[(.92,1),(0,1),(0,0),(.92,0)],[(0,.5),(.79,.5)]],
        'G': [[(.92,.9),(.76,1),(.2,1),(0,.81),(0,.19),(.2,0),(.91,0),(.91,.48),(.51,.48)]],
        'A': [[(0,0),(.46,1),(.56,1),(1,0)],[(.14,.33),(.86,.33)]],
        'C': [[(.91,.9),(.7,1),(.2,1),(0,.81),(0,.19),(.2,0),(.7,0),(.91,.1)]],
        'Y': [[(0,1),(.5,.46),(1,1)],[(.5,.46),(.5,0)]],
    }
    for i,letter in enumerate('LEGACY'):
        def point(u,v):
            x = (.5-u)*.024+(.5-v)*.004+(.037*(2.5-i))
            z = .82+.033*v
            return x, 2.523-.034*abs(x)-.15*(z-.809), z
        for path in glyphs[letter]:
            for (a,b),(c,e) in zip(path,path[1:]):
                length = sqrt((c-a)**2+(e-b)**2)
                u,v = (e-b)*.074/length, (a-c)*.055/length
                quad(plate,point(a-u,b-v),point(a+u,b+v),point(c+u,e+v),point(c-u,e-v))
    flush('Rear badge and display plate')


def finish_lenses(d,buf,offset,material,quad,triangle,ring,flush):
    """Build the lens returns from the actual fitted polycarbonate perimeter."""
    from collections import Counter,defaultdict
    from engine import add,sub,scale,unit,cross
    rubber=material('Optics | bonded black edge','121419',.04,.55)
    dark=material('Optics | inner retainer','3a3b40',.39,.26)
    bright=material('Optics | machined rim','caced2',.84,.17)
    garnet=material('Optics | garnet prisms','ac0715',.26,.19)
    crystal=material('Optics | clear facet','bec7ce',.38,.14,.48)
    names={m['name']:i for i,m in enumerate(d['materials'])}
    for p in d['meshes'][16]['primitives']:
        start=offset(d['accessors'][p['attributes']['POSITION']])
        idx=d['accessors'][p['indices']]
        def point(i):
            return struct.unpack_from('<3f',buf,start+12*i)
        faces=list(struct.iter_unpack('<3I',buf[offset(idx):offset(idx)+idx['count']*4]))
        edges=Counter(tuple(sorted((a,b))) for tri in faces for a,b in zip(tri,tri[1:]+tri[:1]))
        adj=defaultdict(list)
        for (a,b),count in edges.items():
            if count==1:
                adj[a].append(b)
                adj[b].append(a)
        seen=set()
        for root in sorted(adj):
            x,y,z=point(root)
            if root in seen or abs(y)<1.9 or z<.5:continue
            loop=[root]
            while True:
                i=loop[-1]
                seen.add(i)
                nxt=next((k for k in adj[i] if k not in seen),None)
                if nxt is None:break
                loop.append(nxt)
            assert root in adj[loop[-1]]
            s=1 if x>0 else -1
            rear=y>0
            pts=[point(i) for i in loop]
            centre=scale(tuple(map(sum,zip(*pts))),1/len(pts))
            rows=[]
            for j,q in enumerate(pts):
                tangent=unit(sub(pts[(j+1)%len(pts)],pts[j-1]))
                normal=unit((s*(.55 if rear else .48),1 if rear else -1,.16))
                inside=unit(cross(normal,tangent))
                if sum(a*b for a,b in zip(inside,sub(centre,q)))<0:inside=scale(inside,-1)
                rows.append([add(q,add(scale(normal,h*.001),scale(inside,w*.001)))
                             for w,h in [(0,-14),(0,-1),(.8,.3),(2.6,.45),(3.3,0),(4,-2),(5,-9)]])
            for a,b in zip(rows,rows[1:]+rows[:1]):
                for j,m in enumerate((dark,rubber,rubber,dark,bright,dark)):
                    quad(m,a[j],a[j+1],b[j+1],b[j])
            if not rear:
                # Stepped projector collar with interrupted radial knurling.
                def mount(depth,r,t):
                    return s*(.673+r*cos(t)),-depth,.675+r*sin(t)
                ring(dark,mount,[(2.195,.060),(2.201,.059),(2.205,.057)],n=72)
                ring(bright,mount,[(2.205,.057),(2.206,.056)],n=72)
                for j in range(60):
                    t=tau*j/60
                    ring(bright,mount,[(2.205,.055),(2.206,.0535)],t,t+.031,n=1)
            else:
                # Unwrap the curved tail lens on an oblique plane. Intersect
                # each prism corner independently so cells wrap around the wing.
                def uv(q):return .8*s*q[0]-.6*q[1],q[2]
                surfaces=[]
                for tri in faces:
                    if tri[0] not in loop and not (point(tri[0])[1]>2 and point(tri[0])[0]*s>0):
                        continue
                    a,b,c=map(point,tri)
                    u,v=uv(a)
                    du,dv=uv(sub(b,a))
                    eu,ev=uv(sub(c,a))
                    det=du*ev-dv*eu
                    if abs(det)>1e-10:surfaces.append((u,v,du,dv,eu,ev,det,a,sub(b,a),sub(c,a)))
                def sample(x,z,depth):
                    for u,v,du,dv,eu,ev,det,a,b,c in surfaces:
                        f=((x-u)*ev-(z-v)*eu)/det
                        g=((z-v)*du-(x-u)*dv)/det
                        if f>=0 and g>=0 and f+g<=1:
                            return add(add(a,add(scale(b,f),scale(c,g))),(-s*.6*depth,-.8*depth,0))
                for band in range(33):
                    z=.768+band*.0088
                    if .835<z<.938:continue
                    for col in range(47):
                        u=-1.05+(col+.5*(band%2))*.010
                        mid=sample(u,z,.002)
                        if not mid:continue
                        cell=[sample(u+dx,z+dz,.0044) for dx,dz in
                              [(-.0043,-.0035),(.0043,-.0035),(.0043,.0035),(-.0043,.0035)]]
                        if None in cell:continue
                        for k in range(4):
                            triangle(garnet if k%2 else names['Tail lamp lens'],cell[k-1],cell[k],mid)
                for col in range(69):
                    u=-1.05+col*.007
                    for z in (.846,.865,.884,.903):
                        cell=[sample(u+du,z+dz,.003) for du,dz in
                              [(0,0),(.0011,0),(.0011,.018),(0,.018)]]
                        if None not in cell:quad(crystal,*cell)
            flush(('Tail' if rear else 'Head')+' lamp | bonded lens and facets '+str(s))
