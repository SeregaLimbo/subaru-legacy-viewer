"""Fit the donor's displaced steering wheel and detail the Legacy interior.

Dimensions are in the unscaled, Z-up coordinate system of LegacyB4.glb.
"""
import struct
from math import cos, sin, hypot, tau


def _column(v):
    # Match the slope of the column shell between its two end caps.
    x, y, z = v
    c, s = .1877, .0943
    length = hypot(c, s)
    return x, (s*y + c*z)/length, (s*z - c*y)/length


def _wheel_point(x, y, z):
    x, y, z = _column((x, y, z))
    return x - .4425, y - .478, z + .905


def right_hand_drive(d, buf, offset, parts):
    """Reflect complete cabin islands before fitting the loose steering wheel.

    The car faces -Y in donor space, so driver right is -X. Some materials
    also cover exterior trim. Never split an island at the cabin boundary.
    """
    for index in (5, 11, 12, 15, 16, 17, 18, 19, 20, 21, 22, 23, 26):
        mesh = d['meshes'][index]
        selected = set()
        for triangles, bounds, _ in parts(index):
            x, y, z, X, Y, Z = bounds
            if index in (5, 15, 19, 20, 21, 22, 26) or (
                    x > -.9 and X < .9 and y > -1.2 and Y < .25 and z > .25 and Z < 1.2):
                if Z > .1:  # Loose wheel islands are still at the origin.
                    selected.update(k for tri in triangles for k in tri)
        if not selected:
            continue
        prim = mesh['primitives'][0]
        for key in ('POSITION', 'NORMAL'):
            a = d['accessors'][prim['attributes'][key]]
            base = offset(a)
            for k in selected:
                loc = base + 12*k
                struct.pack_into('<f', buf, loc, -struct.unpack_from('<f', buf, loc)[0])
            if 'min' in a:
                xs = [struct.unpack_from('<f', buf, base+12*k)[0] for k in range(a['count'])]
                a['min'][0], a['max'][0] = min(xs), max(xs)
        for p in mesh['primitives']:
            assert p['attributes']['POSITION'] == prim['attributes']['POSITION']
            idx = d['accessors'][p['indices']]
            assert idx['componentType'] == 5125
            base = offset(idx)
            for loc in range(base, base+4*idx['count'], 12):
                i,j,k = struct.unpack_from('<3I', buf, loc)
                assert (i in selected) == (j in selected) == (k in selected)
                if i in selected:
                    struct.pack_into('<3I', buf, loc, i,k,j)


def _mount_wheel(d, buf, offset):
    # The rim, hub, switches and switch trim are three materials mixed in
    # with unrelated parts. Only the wheel islands are centred at the origin.
    for index, count in [(12, 16), (15, 164), (22, 2400)]:
        prim = d['meshes'][index]['primitives'][0]
        pos = d['accessors'][prim['attributes']['POSITION']]
        normal = d['accessors'][prim['attributes']['NORMAL']]
        points = [struct.unpack_from('<3f', buf, offset(pos)+12*i)
                  for i in range(pos['count'])]
        wheel = {i for i, (x, y, z) in enumerate(points)
                 if abs(x) < .21 and abs(y) < .21 and -.05 < z < .08}
        assert len(wheel) == count
        for i in wheel:
            points[i] = _wheel_point(*points[i])
            struct.pack_into('<3f', buf, offset(pos)+12*i, *points[i])
            start = offset(normal) + 12*i
            n = struct.unpack_from('<3f', buf, start)
            struct.pack_into('<3f', buf, start, *_column(n))
        pos.update(min=list(map(min, zip(*points))), max=list(map(max, zip(*points))))
        normal.pop('min', None)
        normal.pop('max', None)


def _surfaces(d, buf, offset, index, select):
    """Split one index stream by finish, reusing all source vertices and UVs."""
    mesh = d['meshes'][index]
    prim, = mesh['primitives']
    pos = d['accessors'][prim['attributes']['POSITION']]
    idx = d['accessors'][prim['indices']]
    assert idx['componentType'] == 5125
    start = offset(idx)
    groups = {}
    for tri in struct.iter_unpack('<3I', buf[start:start+4*idx['count']]):
        points = [struct.unpack_from('<3f', buf, offset(pos)+12*i) for i in tri]
        finish = select(points)
        groups.setdefault(finish if finish is not None else prim['material'], []).extend(tri)
    if len(groups) == 1:
        return
    mesh['primitives'] = []
    cursor = 0
    for j, (mat, ids) in enumerate(groups.items()):
        struct.pack_into(f'<{len(ids)}I', buf, start+cursor, *ids)
        accessor = prim['indices']
        if j:
            accessor = len(d['accessors'])
            d['accessors'].append(dict(idx, byteOffset=idx.get('byteOffset', 0)+cursor))
        d['accessors'][accessor].update(count=len(ids))
        mesh['primitives'].append(dict(prim, indices=accessor, material=mat))
        cursor += len(ids)*4


def _dashboard(d, buf, offset):
    # Project the demister slots onto the actual triangulated dash instead of
    # floating a straight grille above the compound curve near the A pillars.
    p = d['meshes'][20]['primitives'][0]
    pos = d['accessors'][p['attributes']['POSITION']]
    idx = d['accessors'][p['indices']]
    area = []
    start = offset(idx)
    for tri in struct.iter_unpack('<3I', buf[start:start+idx['count']*4]):
        (a,b,h), (c,e,j), (f,g,k) = [struct.unpack_from('<3f', buf, offset(pos)+12*i)
                                     for i in tri]
        det = (c-a)*(g-b) - (f-a)*(e-b)
        if abs(det) > 1e-8 and max(h,j,k) > .92 and min(b,e,g) < -.68:
            area.append((a,b,h,c-a,e-b,j-h,f-a,g-b,k-h,det))

    def surface(x, y, rise=.001):
        z = 0.
        for a,b,h,u,v,i,w,t,j,det in area:
            s = ((x-a)*t - (y-b)*w)/det
            r = ((y-b)*u - (x-a)*v)/det
            if min(s,r) >= -1e-6 and r+s <= 1.000001:
                z = max(z, h+s*i+r*j)
        assert z > .93, (x,y,z)
        return x, y, z+rise
    return surface


def refine_cabin(d, buf, offset, material, box, quad, triangle, ring, flush, batches):
    _mount_wheel(d, buf, offset)
    mats = {m['name']: i for i,m in enumerate(d['materials'])}
    seal = mats['Seal']
    graphite = mats['Satin graphite']
    silver = mats['Polished edge']
    mirror = material('Mirrors | silvered glass', '9faebc', .96, .064)
    repeater = material('Mirrors | clear ribbed indicator', '78828c', .46, .22)
    vent = material('Defroster | inside', '08090a', .0, .87)
    thread = material('Seats | piping', '8b8d8c', .0, .68)
    leather = material('Wheel | stitched leather', '363739', .0, .57)

    def reflecting(tri):
        if all(z > .985 and (abs(x) > .9 or abs(x) < .16 and z > 1.31)
               for x, y, z in tri):
            return mirror

    _surfaces(d, buf, offset, 12, reflecting)
    _surfaces(d, buf, offset, 22, lambda tri: leather if all(
        x < -.21 and z > .68 for x,y,z in tri) else None)

    # The side repeaters share a material with the tail lights in the donor.
    # Keep the underside dark, carry the narrow light guide around the corner.
    def housing(tri):
        if min(abs(x) for x,y,z in tri) < .9:
            return None
        for row in (1.020, 1.030):
            ends = []
            for i,(x,y,z) in enumerate(tri):
                a,b,c = tri[i-1]
                if (z < row) == (c < row):
                    continue
                t = (row-z)/(c-z)
                u, v = x+t*(a-x), y+t*(b-y)
                # The outboard end of the lens turns towards the rear.
                ends.append((u*1.0018, v-.0017, row))
            if len(ends) == 2:
                a, b = ends
                quad(repeater, a, b, (b[0],b[1],row+.004), (a[0],a[1],row+.004))
        return graphite

    _surfaces(d, buf, offset, 37, housing)
    flush('Mirror indicator light guides')

    # Fit the same six-star oval as the grille to the recess in the horn pad.
    def emblem(depth, radius, angle):
        return _wheel_point(.028*radius*cos(angle), .0136*radius*sin(angle), depth)
    ring(silver, emblem, [(.0743,1.),(.075,.96),(.075,.90)], n=32)
    ring(mats['Badge enamel'], emblem, [(.075,.90),(.0754,0)], n=32)
    for x,y,r in [(-.009,.003,.008),(-.006,-.006,.003),(.002,-.002,.003),
                  (.008,.005,.004),(.010,-.006,.003),(.016,0,.0028)]:
        def tip(i):
            ga = tau*i/8
            f = r*(.22 if i%2 else 1.)
            return _wheel_point(-x+f*cos(ga), -y+.56*f*sin(ga), .0756)
        for i in range(8):
            triangle(silver, _wheel_point(-x,-y,.0756), tip(i), tip(i+1))
    flush('Horn pad | enamel and chrome')

    # Follow the inner circumference of the 24-sided factory rim. Interpolate
    # along each chord so that the thread remains seated in the leather.
    for k in range(24):
        a, b = tau*k/24, tau*(k+1)/24
        def stitch(t, z):
            x = .1662 * ((1-t)*cos(a) + t*cos(b))
            y = .0012 + .1662 * ((1-t)*sin(a) + t*sin(b))
            return _wheel_point(x, y, z + .0013*y)
        for i in range(6):
            u, v = i/6, (i+.65)/6
            quad(thread, stitch(u,.039), stitch(u,.041),
                 stitch(v,.046), stitch(v,.044))
    flush('Steering wheel | inner stitching')

    dash = _dashboard(d, buf, offset)
    for sign in (-1, 1):
        def grille(x, dy, rise):
            return dash(sign*x, -1.005 + .275*x*x + dy, rise)
        for i in range(32):
            a = .052 + .017*i
            b = a + .017
            quad(vent, grille(a,0,.0013), grille(b,0,.0013),
                 grille(b,.037,.0013), grille(a,.037,.0013))
            for y in (.011,.023):
                quad(graphite, grille(a,y,.002), grille(b,y,.002),
                     grille(b,y+.003,.002), grille(a,y+.003,.002))
            if i%2 == 0:
                quad(seal, grille(a,0,.0025), grille(a+.003,0,.0025),
                     grille(a+.003,.037,.0025), grille(a,.037,.0025))
    # Small domed sun-load sensor between the slots.
    h = dash(0,-.988)[2]
    def sun(x,r,a):
        return r*cos(a), -.988+r*sin(a), x+h
    ring(seal, sun, [(-.003,.018),(.002,.017),(.002,.012)], n=24)
    ring(mats['Optics | smoked crystal'], sun, [(.002,.012),(.007,.009),(.01,0)], n=24)
    flush('Dashboard | defroster and sunlight sensor')

    for side in (-1,1):
        for edge in (-1,1):
            def post(z,r,t):
                return side*(.4775+.0585*edge+r*cos(t)), .355+r*sin(t), z
            ring(seal,post,[(1.025,.021),(1.034,.021),(1.036,.016),(1.036,.011)],n=16)
        flush('Seat/Collars' if side<0 else 'Front seats | Passenger collars')
