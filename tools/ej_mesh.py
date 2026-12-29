"""Indexed GLB meshes for the Sculta components. All local coordinates in mm."""
import json
import struct
from math import sin, cos, sqrt, acos
from collections import defaultdict
from functools import lru_cache

from ej_parts import CAD

PALETTE = {
    # sRGB, metallic, roughness
    'casting': ('a5a59f',.54,.48), 'machined': ('c6c8c8',.8,.29),
    'forged': ('7a8188',.77,.37), 'polished': ('d5d9de',.88,.18),
    'tempered': ('52525d',.73,.34), 'spring': ('474953',.78,.27),
    'bronze': ('ca9457',.76,.32), 'copper': ('b2643e',.7,.28),
    'seal': ('24272b',.06,.64), 'enamel': ('283348',.35,.27),
    'porcelain': ('e6e5dd',.05,.21), 'iron': ('625a56',.69,.55),
    'nickel': ('c6b095',.76,.26), 'blue': ('204878',.38,.33),
    'black': ('2d3035',.46,.39), 'gold': ('caa558',.71,.32),
    'friction': ('59504a',.22,.68), 'red': ('b43524',.17,.37),
    'white': ('f0eee3',.1,.42),
}
ORIGIN=(0,0,0)
IDENTITY=(0,0,0,1)


def q(axis, angle):
    return tuple(sin(angle/2) if i==axis else 0 for i in range(3))+(cos(angle/2),)


def rx(a): return q(0,a)
def ry(a): return q(1,a)
def rz(a): return q(2,a)


def mul(a,b):
    x,y,z,w=a
    i,j,k,l=b
    return (w*i+x*l+y*k-z*j,w*j+y*l+z*i-x*k,w*k+z*l+x*j-y*i,w*l-x*i-y*j-z*k)


def normal(a,b,c):
    x,y,z=(u-v for u,v in zip(b,a))
    i,j,k=(u-v for u,v in zip(c,a))
    return unit((y*k-z*j,z*i-x*k,x*j-y*i))


def unit(v):
    size=sqrt(sum(k*k for k in v))
    return tuple(k/size for k in v) if size>1e-10 else None


@lru_cache(None)
def geometry(name):
    raw=(CAD/(name+'.stl')).read_bytes()
    assert len(raw)==84+50*struct.unpack_from('<I',raw,80)[0]
    groups=defaultdict(list)
    vertices=[]
    normals=[]
    idx=[]
    for f in struct.iter_unpack('<12x9f2x', raw[84:]):
        points=(f[:3],f[3:6],f[6:])
        n=normal(*points)
        if not n:
            continue
        for j,p in enumerate(points):
            # Angle weighting keeps triangulated circular faces round even
            # where Boolean cutouts make neighbouring triangles asymmetric.
            u=unit(tuple(x-y for x,y in zip(points[j-1],p)))
            v=unit(tuple(x-y for x,y in zip(points[(j+1)%3],p)))
            if not u or not v:
                raise ValueError(f'Coincident points in {name}')
            radians=acos(max(-1.,min(1.,sum(x*y for x,y in zip(u,v)))))
            weighted=tuple(x*max(1e-6,radians) for x in n)
            for index,reference in groups[p]:
                if sum(a*b for a,b in zip(reference,n))>.9238:
                    normals[index]=tuple(a+b for a,b in zip(normals[index],weighted))
                    break
            else:
                index=len(vertices)
                groups[p].append((index,n))
                vertices.append(p)
                normals.append(weighted)
            idx.append(index)
    return vertices,list(map(unit,normals)),idx


class Model:
    def __init__(self,d=None,buf=None):
        self.d=d if d is not None else {
            'asset':{'version':'2.0','generator':'Legacy BL5 / Sculta engine assembly'},
            'scene':0,'scenes':[{'nodes':[0]}],'buffers':[{}],
            'nodes':[],'meshes':[],'materials':[],'accessors':[],'bufferViews':[]}
        self.buf=buf if buf is not None else bytearray()
        self.mats={}
        self.meshes={}
        self.shapes={}

    def append(self,key,value):
        self.d[key].append(value)
        return len(self.d[key])-1

    def material(self,name):
        if name not in self.mats:
            color,metal,rough=PALETTE[name]
            rgb=[(c/255)**2.2 for c in bytes.fromhex(color)]
            self.mats[name]=self.append('materials',dict(name='EJ | '+name,
                pbrMetallicRoughness=dict(baseColorFactor=rgb+[1],metallicFactor=metal,
                                          roughnessFactor=rough)))
        return self.mats[name]

    def array(self,values,kind):
        values=list(values)
        indices=kind=='INDEX'
        start=len(self.buf)
        if indices:
            self.buf.extend(struct.pack(f'<{len(values)}I',*values))
        else:
            pack=struct.Struct('<3f').pack
            for v in values:
                self.buf.extend(pack(*v))
        view=self.append('bufferViews',dict(buffer=0,byteOffset=start,
             byteLength=len(self.buf)-start,target=34963 if indices else 34962))
        acc=dict(bufferView=view,count=len(values),componentType=5125 if indices else 5126,
                 type='SCALAR' if indices else 'VEC3')
        if kind=='POSITION':
            acc.update(min=list(map(min,zip(*values))),max=list(map(max,zip(*values))))
        return self.append('accessors',acc)

    def mesh(self,part,finish):
        key=part,finish
        if key not in self.meshes:
            if part not in self.shapes:
                v,n,i=geometry(part)
                self.shapes[part]=dict(attributes={
                    'POSITION':self.array(v,'POSITION'),'NORMAL':self.array(n,'NORMAL')},
                    indices=self.array(i,'INDEX'))
            primitive=dict(self.shapes[part],material=self.material(finish))
            self.meshes[key]=self.append('meshes',dict(name='EJ / '+part,primitives=[primitive]))
        return self.meshes[key]

    def node(self,parent,name,pos=ORIGIN,rot=IDENTITY,scale=None,**extra):
        node=dict(name=name)
        if pos!=ORIGIN: node['translation']=pos
        if rot!=IDENTITY: node['rotation']=rot
        if scale is not None: node['scale']=scale
        if extra: node['extras']=extra
        index=self.append('nodes',node)
        if parent is not None:
            self.d['nodes'][parent].setdefault('children',[]).append(index)
        return index

    def part(self,parent,part,finish,pos=ORIGIN,rot=IDENTITY,scale=None,label=None):
        node=self.node(parent,label or part,pos,rot,scale)
        self.d['nodes'][node]['mesh']=self.mesh(part,finish)
        return node

    def save(self,path,verbose=True):
        self.d['buffers'][0]['byteLength']=len(self.buf)
        meta=json.dumps(self.d,separators=(',',':'),allow_nan=False).encode()
        meta+=b' '*(-len(meta)%4)
        buf=self.buf+b'\0'*(-len(self.buf)%4)
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(meta)+len(buf),len(meta),0x4e4f534a)
                         +meta+struct.pack('<II',len(buf),0x004e4942)+buf)
        if verbose: print(path.name,len(self.d['meshes']),'meshes',len(self.d['nodes']),'nodes',path.stat().st_size,'bytes')
