"""Wheel finishing pass in Sketchfab coordinates (X axle, Z up).

One shared tire and trim mesh. The cast wheel is fitted after body registration.
"""
import struct
from math import cos, sin, tau, pi, sqrt


def _tire(d, buf, sidewall, tread):
    """Revolve the bead, sidewalls and shoulders, including a flat footprint."""
    # X, radius, depth of a shoulder cut, tread U. Radius is measured from
    # Z=.337. The two middle land pairs split into four longitudinal channels.
    section = [
        (.6918, .274, 0, 0),
        (.6869, .303, 0, 0),
        (.6900, .329, 0, 0),
        (.6932, .335, 0, 0),
        (.7010, .348, .002, .068),
        (.7130, .357, .004, .149),
        (.7280, .362, .004, .219),
        (.7470, .365, .002, .275),
        (.7490, .359, 0, .285),
        (.7550, .359, 0, .305),
        (.7570, .365, .001, .315),
        (.7890, .367, .001, .408),
        (.7910, .361, 0, .418),
        (.7970, .361, 0, .438),
        (.7990, .367, 0, .448),
        (.8175, .3674, 0, .50),
        (.8360, .367, 0, .552),
        (.8380, .361, 0, .562),
        (.8440, .361, 0, .582),
        (.8460, .367, .001, .592),
        (.8780, .365, .001, .685),
        (.8800, .359, 0, .695),
        (.8860, .359, 0, .715),
        (.8880, .365, .002, .725),
        (.9070, .362, .004, .781),
        (.9220, .357, .004, .851),
        (.9340, .348, .003, .932),
        (.9425, .335, 0, 1),
        (.9460, .331, 0, 1),
        (.9490, .327, 0, 1),
        (.9500, .323, 0, 1),
        (.9500, .297, 0, 1),
        (.9485, .288, 0, 1),
        (.9440, .277, 0, 1),
        (.9425, .274, 0, 1),
    ]
    steps = 960
    stride = steps + 1
    positions, normals, uv = [], [], []
    faces = {sidewall: [], tread: []}
    for row, (x, radius, cut, u) in enumerate(section):
        x0, r0 = section[max(row-1, 0)][:2]
        x1, r1 = section[min(row+1, len(section)-1)][:2]
        length = sqrt((x1-x0)**2 + (r1-r0)**2)
        nx, nr = (r0-r1)/length, (x1-x0)/length
        # Sweep diagonal sipes only over the shoulder. The inner and outer
        # beads remain circular, so they cannot cut into the alloy lip.
        sweep = (.5 - abs(u-.5)) * .118
        for i in range(stride):
            angle = tau * (i % steps) / steps + sweep
            c, s = cos(angle), sin(angle)
            # Rounded shoulders on either side of each transverse groove.
            slot=(1.,.96,.28,.05,0.,0.,0.,0.,0.,0.,0.,0.,0.,.05,.28,.96)
            r = radius - cut*slot[i%16]
            z = max(-.3624, r*s)
            positions.append((x, r*c, z))
            tangent=cut*(slot[(i+1)%16]-slot[(i-1)%16])*steps/(2*tau*r)
            inv=1/sqrt(1+tangent*tangent)
            normals.append((0,0,-1) if z == -.3624 else
                           (nx*inv,(nr*c-tangent*s)*inv,(nr*s+tangent*c)*inv))
            uv.append((u, 10*i/steps))
            if row and i:
                a = (row-1)*stride+i-1
                b = a+stride
                group = tread if 3 < row <= 27 else sidewall
                faces[group].extend((a, a+1, b+1, a, b+1, b))

    def attribute(values, kind, fmt):
        start = len(buf)
        if kind == 'SCALAR':
            buf.extend(struct.pack(f'<{len(values)}H', *values))
        else:
            for value in values:
                buf.extend(struct.pack(fmt, *value))
        view = dict(buffer=0, byteOffset=start, byteLength=len(buf)-start,
                    target=34963 if kind == 'SCALAR' else 34962)
        d['bufferViews'].append(view)
        entry = dict(bufferView=len(d['bufferViews'])-1, count=len(values),
                     componentType=5123 if kind == 'SCALAR' else 5126, type=kind)
        if values is positions:
            entry.update(min=list(map(min, zip(*values))), max=list(map(max, zip(*values))))
        d['accessors'].append(entry)
        return len(d['accessors'])-1

    attrs = dict(POSITION=attribute(positions, 'VEC3', '<3f'),
                 NORMAL=attribute(normals, 'VEC3', '<3f'),
                 TEXCOORD_0=attribute(uv, 'VEC2', '<2f'))
    return [dict(material=m, attributes=attrs, indices=attribute(ids, 'SCALAR', '<H'))
            for m, ids in faces.items()]


def _lettering(quad, rubber):
    """Raised sidewall marks, laid out on the local tangent of the tire."""
    # Stroked mould markings, matching the tire selected in the project.
    glyphs = {
        'A': ('05203055', '1343'), 'B': ('05004051524303', '43544505'),
        'D': ('05003051543505',), 'E': ('50000555', '0343'),
        'I': ('0050', '2025', '0555'), 'L': ('000555',),
        'R': ('05004051524303', '2355'), 'S': ('5010010243544505',),
        'T': ('0050', '2025'), 'U': ('000415455450',),
        '1': ('012025','0545'), '2': ('0110405152030555',),
        '4': ('4045','400353'), '5': ('5000024253544505',),
        '7': ('005015',), '/': ('0550',),
    }

    def polar(a, r):
        return (.9505, r*cos(a), r*sin(a))

    for text, sign in [('215/45R17', 1), ('TUBELESS', -1)]:
        for i, char in enumerate(text):
            a = sign * (pi/2 - (i-(len(text)-1)/2)*.064)
            for path in glyphs[char]:
                pts = [(int(x), int(y)) for x, y in zip(path[::2], path[1::2])]
                for (x,y),(u,v) in zip(pts, pts[1:]):
                    dx, dy = u-x, v-y
                    length = sqrt(dx*dx+dy*dy)
                    if not length:
                        continue
                    h, k = -.36*dy/length, .36*dx/length
                    def pt(x,y):
                        return polar(a-sign*(x-2.5)*.009, .310+sign*(2.5-y)*.0034)
                    quad(rubber, pt(x+h,y+k), pt(x-h,y-k), pt(u-h,v-k), pt(u+h,v+k))

    for base in (0, pi):
        for j in range(-20,21):
            a = base+j*.024
            quad(rubber, polar(a,.303), polar(a+.006,.303),
                 polar(a+.025,.317), polar(a+.019,.317))


def refine_wheels(d, buf, offset, material, box, quad, triangle, ring, flush, batches):
    mats = {m['name']: i for i, m in enumerate(d['materials'])}
    rubber, tread = mats['Sidewall'], mats['tyre__spec']
    raised = material('Moulded rubber lettering', '393a3b', 0, .74)

    # Replace the thirty-sided shells, retaining the non-tire primitives
    # grouped in these two OBJ meshes by the original exporter.
    for index, mesh in enumerate(d['meshes']):
        if mesh['name'].startswith('Brake and liner') or index in (25,31):
            mesh['primitives'] = [p for p in mesh['primitives'] if p['material'] not in (rubber, tread,mats['Turned steel'])]
            assert mesh['primitives']

    def axle(x, radius, angle):
        return (x, radius*cos(angle), radius*sin(angle))

    # Two fine bead lines, a raised shoulder ring and the pressed markings.
    ring(raised, axle, [(.947,.287),(.950,.289),(.948,.291)], n=96)
    ring(rubber, axle, [(.949,.294),(.951,.296),(.949,.298)], n=96)
    ring(rubber, axle, [(.949,.322),(.951,.324),(.948,.326)], n=96)
    _lettering(quad, raised)

    for r in (.280,.282,.329,.331):
        x=.945 if r<.29 else .949
        ring(raised,axle,[(x-.001,r-.0007),(x+.00055,r),(x-.001,r+.0007)],n=320)
    flush('Wheel trim and tire')

    # Positive and negative sides share vertex buffers, including the flat
    # contact patch. A half-turn about Z avoids mirroring the lettering.
    first = d['nodes'][1]['children'][-1]
    mesh_id = d['nodes'][first]['mesh']
    d['meshes'][mesh_id]['primitives'].extend(_tire(d, buf, rubber, tread))
    for j, (side, y) in enumerate(((1,-1.45),(1,1.51),(-1,-1.45),(-1,1.51))):
        name = ('Front' if y < 0 else 'Rear') + (' +X' if side > 0 else ' -X')
        node = dict(mesh=mesh_id, name=name+' tire and cap', translation=[0,y,.337])
        if side < 0:
            node['rotation'] = [0,0,1,0]
        if not j:
            d['nodes'][first] = node
        else:
            d['nodes'][1]['children'].append(len(d['nodes']))
            d['nodes'].append(node)
