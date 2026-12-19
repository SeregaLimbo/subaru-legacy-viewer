"""Body finish for the supplied Legacy B4, in its original Z-up coordinates."""
from collections import defaultdict
from math import dist, hypot, sqrt
import struct


def _dot(a, b):
    return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]


def _unit(a):
    length = max(1e-10, sqrt(_dot(a, a)))
    return tuple(x / length for x in a)


def _blend(a, b, t=.5):
    return tuple(x + t*(y-x) for x, y in zip(a, b))


def _average(samples):
    return _unit(tuple(sum(v[k]*w for v, w in samples) for k in range(3)))


def _polish(points, normals, triangles):
    # The OBJ splits vertices at texture seams. Weld *shading* only where
    # the normals agree, so return edges, rebates and styling creases survive.
    groups = defaultdict(list)
    representative = []
    for i, p in enumerate(points):
        copies = groups[p]
        for j in copies:
            if _dot(normals[i], normals[j]) > .967:
                representative.append(j)
                break
        else:
            copies.append(i)
            representative.append(i)

    links = defaultdict(set)
    samples = defaultdict(list)
    for i, parent in enumerate(representative):
        samples[parent].append((normals[i], 1.))
    for tri in triangles:
        a, b, c = (representative[i] for i in tri)
        for i, j in ((a, b), (b, c), (c, a)):
            links[i].add(j)
            links[j].add(i)

    field = {i: _average(values) for i, values in samples.items()}
    # Diffuse residual shading noise locally. Long diagonals across a door
    # should not pull its surface towards a handle or into the sill.
    weights = {}
    for i, adjacent in links.items():
        local = []
        for j in sorted(adjacent):
            agreement = _dot(field[i], field[j])
            if agreement > .91 and j != i:
                w = min(1., (agreement-.91)/.065)
                w *= 1. / (1. + (dist(points[i], points[j])/.14)**2)
                local.append((j, w))
        if len(local) > 1:
            weights[i] = local
    for _ in range(3):
        result = field.copy()
        for i, local in weights.items():
            near = [(field[j], w) for j, w in local]
            result[i] = _average(near + [(field[i], 2.8)])
        field = result
    return [field[parent] for parent in representative]


def _arc(a, b):
    # In the source the rolled lips have only about a dozen straight edges
    # per wheel. Lift the chord midpoint to the local radius, tapering to zero
    # towards the doors and towards the inside of the wheel well.
    x, y, z = _blend(a, b)
    if abs(x) < .911 or min(a[2], b[2]) < .34:
        return None
    cy = -1.45 if y < 0 else 1.51
    ra, rb = (hypot(p[1]-cy, p[2]-.337) for p in (a, b))
    if min(ra, rb) < .345 or max(ra, rb) > .464:
        return None
    r = hypot(y-cy, z-.337)
    rise = (ra+rb)*.5-r
    if not .00022 < rise < .009:
        return None
    strength = min(1., (.464-r)/.032, (abs(x)-.911)/.035)
    scale = 1. + strength*rise/r
    return x, cy+(y-cy)*scale, .337+(z-.337)*scale


def _arches(points, normals, uv, faces):
    # Share every inserted vertex along an edge. Cyclic permutations
    # preserve the original winding even at the ends of the wheel arch.
    for _ in range(2):
        midpoints = {}
        def middle(i, j):
            key = min(i,j), max(i,j)
            if key not in midpoints:
                p = _arc(points[i], points[j])
                if p is None:
                    midpoints[key] = None
                else:
                    midpoints[key] = len(points)
                    points.append(p)
                    normals.append(_unit(_blend(normals[i], normals[j])))
                    uv.append(_blend(uv[i], uv[j]))
            return midpoints[key]
        result = []
        for a,b,c in faces:
            ab, bc, ca = middle(a,b), middle(b,c), middle(c,a)
            count = sum(k is not None for k in (ab,bc,ca))
            if count == 0:
                result.append((a,b,c))
                continue
            if count == 3:
                result.extend(((a,ab,ca), (ab,b,bc), (ca,bc,c), (ab,bc,ca)))
                continue
            while ab is None or ca is not None:
                a,b,c = b,c,a
                ab,bc,ca = bc,ca,ab
            if count == 1:
                result.extend(((a,ab,c), (ab,b,c)))
            else:
                result.extend(((a,ab,bc), (ab,b,bc), (a,bc,c)))
        faces = result
    return faces


def _weatherstrips(points, seal, quad, flush):
    # Follow the valleys of the existing V-shaped door grooves. The rubber
    # is recessed behind the outer faces, leaving both painted bevels exposed.
    paths = [
        (3267,3789,3777,3775,3779,3781,3787,3785,3783),
        (6473,6471,6455,6457,6459,6475,6450,6451,6453,6448,6446,6461,6463,6469,6464,3816),
        (21,3741,17,25,3719,3721,3723,7,15,13,3729,3731),
    ]
    for side in (-1, 1):
        for path in paths:
            last = None
            for index in path:
                x, y, z = points[index]
                edge = [(side*(x+.0021), y+dy, z) for dy in (-.0033, .0033)]
                if last:
                    quad(seal, last[0], last[1], edge[1], edge[0])
                last = edge
    flush('Door seals | front and rear')


def refine_panels(d, buf, offset, material, box, quad, triangle, ring, flush, batches):
    def unpack(index, fmt):
        acc = d['accessors'][index]
        start = offset(acc)
        stop = start + acc['count']*struct.calcsize(fmt)
        return list(struct.iter_unpack(fmt, buf[start:stop]))

    def replace(index, values, fmt):
        acc = d['accessors'][index]
        if acc['count'] == len(values):
            start = offset(acc)
            for i, row in enumerate(values):
                struct.pack_into(fmt, buf, start+i*struct.calcsize(fmt), *row)
            return
        start = len(buf)
        for row in values:
            buf.extend(struct.pack(fmt, *row))
        acc['bufferView'] = len(d['bufferViews'])
        acc['byteOffset'] = 0
        acc['count'] = len(values)
        element = acc['type'] == 'SCALAR'
        d['bufferViews'].append(dict(buffer=0, byteOffset=start, byteLength=len(buf)-start,
                                     target=34963 if element else 34962))
        if not element:
            acc.update(min=list(map(min, zip(*values))), max=list(map(max, zip(*values))))

    # The trunk and mirrors still share vertex streams with the detached hood.
    hood = next(m for m in d['meshes'] if m['name'] == 'Hood')
    for index in (29, 30):
        mesh = d['meshes'][index]['primitives'][0]
        attrs = mesh['attributes']
        points = unpack(attrs['POSITION'], '<3f')
        normals = unpack(attrs['NORMAL'], '<3f')
        idx = mesh['indices']
        vertices = [i for i, in unpack(idx, '<I')]
        if index == 30:
            vertices.extend(i for i, in unpack(hood['primitives'][0]['indices'], '<I'))
        faces = list(zip(*[iter(vertices)]*3))
        normals = _polish(points, normals, faces)
        if index == 29:
            seal = next(i for i, m in enumerate(d['materials']) if m['name'] == 'Seal')
            _weatherstrips(points, seal, quad, flush)
            uv = unpack(attrs['TEXCOORD_0'], '<2f')
            faces = _arches(points, normals, uv, faces)
            replace(attrs['POSITION'], points, '<3f')
            replace(attrs['TEXCOORD_0'], uv, '<2f')
            replace(idx, [(i,) for tri in faces for i in tri], '<I')
        replace(attrs['NORMAL'], normals, '<3f')
