"""Fit the closed BL5 in donor space (X across, Y aft, Z up)."""
import json
import math
import re
import struct
from pathlib import Path

SPEC = json.loads((Path(__file__).resolve().parents[1] / 'docs/bl5_factory.json').read_text())
D = SPEC['dimensions_mm']
WIDTH, ASPECT, RIM = map(int, re.fullmatch(r'(\d+)/(\d+)R(\d+)', SPEC['tires']).groups())
RADIUS = RIM * 12.7 + WIDTH * ASPECT / 100


def blend(value, start, end):
    t = min(1., max(0., (value-start)/(end-start)))
    return t*t*(3-2*t)


def fit(d, buf, offset):
    nodes = d['nodes']
    m = nodes[0]['matrix']
    assert m[0] == m[9] == -m[6] == .9
    mm = 1000*m[0]
    ground = -m[13]/m[0]
    roof = ground+D['height']/mm
    floor = ground+D['clearance']/mm
    # Keep the axle midpoint. The catalogue does not dimension either overhang.
    centre = .03
    ends = (.04135-D['length']/(2*mm), .04135+D['length']/(2*mm))
    radial = RADIUS/(mm*.3674)
    lateral = WIDTH/(mm*(.9500-.6869))
    hub = ground+.3624*radial

    def axle(y):
        direction = 1 if y > 0 else -1
        track = D['track_rear' if y > 0 else 'track_front']
        return centre+direction*D['wheelbase']/(2*mm), track/(2*mm)

    def shell(x, y, z):
        # Taper out at the hinges, glass beltline and wheel openings.
        dx = D['width']/(2*mm)-.9651
        x += (dx if x > 0 else -dx)*blend(abs(x), .91, .9651)
        y += (ends[0]+2.5372)*blend(-y, 2.12, 2.5372)
        y += (ends[1]-2.6199)*blend(y, 2.22, 2.6199)
        z += (roof-1.5601)*blend(z, 1.18, 1.5601)
        return x,y,z

    def suspension(x,y,z):
        # Preserve the inner CV joints and upper mounting points.
        cy,track = axle(y)
        w = blend(abs(x), .25, .71)*(1-blend(z,.38,.72))
        return (x+w*(1 if x>0 else -1)*(track-.81845),
                y+w*(cy-(1.51 if y>0 else -1.45)),z+w*(hub-.337))

    def wheel(x,y,z):
        cy,track = axle(y)
        return ((1 if x>0 else -1)*(track+(abs(x)-.81845)*lateral),
                cy+(y-(1.51 if y>0 else -1.45))*radial,hub+(z-.337)*radial)

    def exhaust(x,y,z):
        return x,y,z+(floor-bottom)*(1-blend(z,bottom,.325))

    # Primitives split off the same donor mesh still share POSITION buffers.
    # Visit referenced vertices once, even across doors, roof and lid.
    jobs = {}
    def visit(i):
        n = nodes[i]
        name = n['name']
        if name.startswith(('Hood sleeve','Hood rod')):
            # Closed linkage, matching src/hood.rs before the first animation tick.
            length = math.hypot(.461,.132)
            half = -.5*math.atan2(.461,.132)
            sleeve = name.startswith('Hood sleeve')
            along = 0 if sleeve else .437/length
            n.update(translation=[-.697 if name.endswith('L') else .697,
                                  -1.944+along*.461, .784+along*.132],
                     rotation=[math.sin(half),0,0,math.cos(half)],
                     scale=[1,1,.447 if sleeve else length-.437])
            return
        if name.endswith(' tire and cap'):
            cy,track = axle(n['translation'][1])
            sign = -1 if '-X' in name else 1
            n['scale'] = [lateral,radial,radial]
            n['translation'] = [sign*(track-.81845*lateral),cy,hub]
            return
        if name.startswith(('Front brake ', 'Rear brake ')):
            x,y,_ = n['translation']
            cy,track = axle(y)
            n['translation'] = [(1 if x>0 else -1)*(track+(.842-.81845)*lateral),cy,hub]
            return
        for child in n.get('children', []):
            visit(child)
        if 'mesh' not in n or name.startswith('Display/'):
            return
        for p in d['meshes'][n['mesh']]['primitives']:
            mat = d['materials'][p['material']]['name']
            fn = shell
            if name.startswith('BIW | BS datum '):
                continue  # These seats are authored in final registered coordinates.
            if name == 'Object_29' or (name == 'Object_27' and mat == 'Turned steel') or (
                    name.startswith('Brake and liner') and mat == 'Polished edge'):
                fn = wheel
            elif name.startswith(('Gear | Downpipe', 'Gear | Split exhaust')):
                fn = exhaust
            elif name.startswith(('Gear | Front strut', 'Gear | Rear strut', 'Gear | Forged',
                                  'Gear | Rear lateral', 'Gear | Steering rack')):
                fn = suspension
            a = d['accessors'][p['indices']]
            fmt = {5123:'H',5125:'I'}[a['componentType']]
            ids = struct.unpack_from(f"<{a['count']}{fmt}",buf,offset(a))
            groups = jobs.setdefault(p['attributes']['POSITION'],{})
            groups.setdefault(fn,set()).update(ids)

    for i in nodes[0]['children']:
        if nodes[i]['name'] in ('BL5.Body','BL5.Gear','BL5.Unibody'):
            visit(i)
    bottom = min(d['accessors'][k]['min'][2] for k,v in jobs.items() if exhaust in v)
    xyz = struct.Struct('<3f')
    for k,groups in jobs.items():
        a = d['accessors'][k]
        base = offset(a)
        seen = set()
        for fn,ids in groups.items():
            assert not seen.intersection(ids)
            seen.update(ids)
            for j in ids:
                pos = base+12*j
                x,y,z = xyz.unpack_from(buf,pos)
                # Tiny donor disc below the centre tunnel, inside the new floor.
                if fn is shell and abs(x)<.03 and abs(y)<.014 and z<.08:
                    z += .15
                xyz.pack_into(buf,pos,*fn(x,y,z))
        rows = list(xyz.iter_unpack(memoryview(buf)[base:base+12*a['count']]))
        a.update(min=list(map(min,zip(*rows))),max=list(map(max,zip(*rows))))
    d['asset']['extras']['changes'] += ', BL5A4BD body dimensions and 215/45R17 wheel fit'
