"""Prepare the supplied Sketchfab Legacy B4 for Bevy. See README for attribution."""
from pathlib import Path
import struct,json
root=Path(__file__).resolve().parents[1]
b=(root/'originals/LegacyB4.glb').read_bytes()
end=20+struct.unpack_from('<I',b,12)[0]
d=json.loads(b[20:end])
buf=bytearray(b[end+8:])
def offset(a):
    return d['bufferViews'][a['bufferView']].get('byteOffset',0)+a.get('byteOffset',0)

assert d['asset']['extras']['title']=='Subaru Legacy B4 2003-2009'
del d['extensionsRequired'],d['extensionsUsed']
d['asset']['extras']['changes']='Metallic roughness conversion, paint and alignment, repaired geometry, split hood, engine bay and battery, reshaped tires, wheel trim, grilles, optics, badges and glass details'
# The source is Z-up. Retain the root rotation and original child hierarchy.
s=.90
node=d['nodes'][0]
node['matrix']=[v*s for v in node['matrix'][:12]]+[0,.045,.036,1]
for mesh in d['meshes']:
    p=mesh['primitives'][0]
    pos=d['accessors'][p['attributes']['POSITION']]
    if pos['min'][1] >= -2.65:
        continue
    idx=d['accessors'][p['indices']]
    assert idx['componentType']==5125
    xyz=[struct.unpack_from('<3f',buf,offset(pos)+12*i) for i in range(pos['count'])]
    keep=[]
    for tri in struct.iter_unpack('<3I',buf[offset(idx):offset(idx)+4*idx['count']]):
        if all(xyz[i][1]>=-2.65 for i in tri):
            keep.extend(tri)
    assert keep
    struct.pack_into('<%dI'%len(keep),buf,offset(idx),*keep)
    idx['count']=len(keep)

def finish(ids,color,metal=0,rough=.52,alpha=1,texture=None,glow=0):
    for i in ids:
        m=d['materials'][i]
        m.clear()
        m.update(name=names[i],doubleSided=True)
        rgb=[(int(color[j:j+2],16)/255)**2.2 for j in (0,2,4)]
        p=dict(baseColorFactor=rgb+[alpha],metallicFactor=metal,roughnessFactor=rough)
        m['pbrMetallicRoughness']=p
        if texture is not None:
            p['baseColorTexture']=dict(index=texture)
        if alpha<1:
            m['alphaMode']='BLEND'
        if glow:
            m['emissiveFactor']=[x*glow for x in rgb]

names=[m['name'] for m in d['materials']]
finish(range(36),'24262b')
finish([0,1,4,8],'34373a',.42,.61)
finish([3],'d6dde4',.83,.19)
finish([5,6],'192933',.13,.09,.49)
finish([7,10,11,13,15,21],'17191b',.08,.48)
finish([9],'263344',.1,.11,.21)
finish([12,14],'414347',0,.76)
finish([16,18,19],'686d76',.34,.4)
finish([17,29,30,33,34],'ce1022',.21,.2)
finish([20],'b7bdc3',.64,.315)
finish([22],'dbdfe3')
finish([23],'808080',.26,.59,texture=0)
finish([24],'ffffff',texture=1)
finish([25],'1a3868',.58,.255)
finish([26],'ffffff',0,.82,texture=3)
finish([27,28,31,32,35],'acb6be',.67,.19)

from detail import refine
refine(d,buf,offset,finish,names)
import coachwork
coachwork.finish(d,buf,offset)
d['asset']['extras']['changes'] += ', right-hand drive and preliminary GT turbo plumbing'
from ej_export import write_kit
write_kit(d,buf)
nodes = {node['name']: node for node in d['nodes']}
for name in ('Hood', 'Battery', 'GT | Intercooler core', 'GT | Turbocharger and charge pipe'):
    assert name in nodes, name
for node in (nodes['Steering wheel | inner stitching'], nodes['Horn pad | enamel and chrome'], d['nodes'][7]):
    for primitive in d['meshes'][node['mesh']]['primitives']:
        positions = d['accessors'][primitive['attributes']['POSITION']]
        assert positions['max'][0] < 0, node['name']
meta=json.dumps(d,separators=(',',':')).encode()
meta+=b' '*(-len(meta)%4)
(root/'assets/car.glb').write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(meta)+len(buf),len(meta),0x4e4f534a)+meta+struct.pack('<II',len(buf),0x004e4942)+buf)
