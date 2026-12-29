"""Export reusable engine subtrees from the assembled vehicle without copying body data."""
from copy import deepcopy
from math import pi
from ej_mesh import Model, rx
from ej_parts import ROOT

# Rebase the selected node to its local pivot, convert Z up to Y up.
# The same unscaled mm prototypes are shared across repeated instances.
SELECT = {
    'unibody':'BL5.Unibody',
    'running-gear':'BL5.Gear','gearbox':'5MT with front and centre differentials',
    'propeller-shaft':'Gear | Propeller shaft and carrier bearing',
    'rear-drive':'Gear | Rear final drive finned cover and plugs',
    'exhaust-system':'Catalyst to rear silencers',
    'front-suspension':'Front corner assemblies',
    'rear-suspension':'Rear corner assemblies',
    'exhaust-valve':'Exhaust 1.0','exhaust-camshaft':'EJ.Cam.Exhaust.-1',
    'cylinder':'Cylinder 1','fuel-rail':'Fuel rail -1','connector':'Harness connector',
    'compressor-wheel':'Cold wheel','turbine-wheel':'Hot wheel',
    'starter-rotor':'EJ.StarterRotor','bendix':'EJ.Bendix',
    'friction-disc':'EJ.Clutch','brake-pads':'Brake pads',
    'wheel-bearing':'Wheel bearing','hub':'Wheel bearing and flange',
    'front-brake':'Front brake right','brake-rotor':'Rotor','brake-caliper':'Floating caliper',
    'exhaust':'EJ.Dressing.Exhaust','oxygen-sensor':'Oxygen sensor',
    'injector':'Port injector','throttle':'Throttle assembly','coil':'Pencil coil',
    'plenum':'Intake manifold','bypass':'Bypass valve',
    'radiator':'EJ.Radiator','fan':'EJ.Fan.1',
    'ej20':'EJ.Assembly', 'short-block':'EJ.Core', 'turbo':'EJ.Module.Turbo',
    'alternator':'EJ.Module.Alternator', 'clutch':'EJ.Module.Flywheel',
    'piston':'EJ.Piston.1','rod':'EJ.Rod.1','crankshaft':'EJ.Crank',
    'heads':'EJ.Top','intake-valve':'Intake 1.0','spark-plug':'Ignition plug',
    'camshaft':'EJ.Cam.Intake.-1','sump':'Wet sump','timing-belt':'EJ.Timing.Drive',
    'starter':'EJ.Module.Starter','pulleys':'EJ.Dressing.Drive',
    'filter':'Oil filter','valve-cover':'EJ.Lid.-1',
}


CHASSIS={SELECT[key] for key in ('unibody','running-gear','gearbox','propeller-shaft',
         'rear-drive','exhaust-system','front-suspension','rear-suspension')}


def extract(d,buf,index,skip=()):
    target=Model()
    cache={}
    def copy(key,i):
        if (key,i) in cache:
            return cache[key,i]
        item=deepcopy(d[key][i])
        if key=='meshes':
            for p in item['primitives']:
                p['attributes']={k:copy('accessors',a) for k,a in p['attributes'].items()}
                p['indices']=copy('accessors',p['indices'])
                p['material']=copy('materials',p['material'])
        elif key=='materials':
            assert not any('Texture' in k for k in item['pbrMetallicRoughness'])
        elif key=='accessors':
            item['bufferView']=copy('bufferViews',item['bufferView'])
        elif key=='bufferViews':
            start=item.get('byteOffset',0)
            item['byteOffset']=len(target.buf)
            target.buf.extend(buf[start:start+item['byteLength']])
            target.buf.extend(b'\0'*(-len(target.buf)%4))
        cache[key,i]=target.append(key,item)
        return cache[key,i]

    def visit(i):
        item=deepcopy(d['nodes'][i])
        if i==index:
            for field in ('rotation','scale','translation','matrix'):
                item.pop(field,None)
            # Chassis meshes use donor metres and retain their in-car alignment.
            scale=.9 if item['name'] in CHASSIS else .001
            item.update(rotation=rx(-pi/2),scale=(scale,)*3)
        if 'mesh' in item:
            item['mesh']=copy('meshes',item['mesh'])
        node=target.append('nodes',item)
        if 'children' in item:
            item['children']=[visit(k) for k in item['children'] if d['nodes'][k]['name'] not in skip]
            if not item['children']:
                del item['children']
        return node

    visit(index)
    return target


def write_kit(d,buf):
    export_parts(d,buf)
    names={}
    for i,n in enumerate(d['nodes']):
        names.setdefault(n['name'],i)
    for name,key in SELECT.items():
        skip=('cylinder_head','plug_well','cam_carrier','head_gasket','fire_ring','EJ.Top','EJ.Lid.Timing','EJ.Timing.Drive','EJ.Timing.Crank','EJ.Lid.-1','EJ.Lid.1') if name=='short-block' else ()
        if name=='friction-disc':
            skip=('EJ.Shell.Pressure',)
        model=extract(d,buf,names[key],skip)
        path=ROOT/('assets' if name=='ej20' else 'assemblies')/(name+'.glb')
        model.save(path)


def export_parts(d,buf):
    """Export one base prototype per CAD shape and finish, with its local pivot."""
    import csv
    from collections import defaultdict
    from ej_parts import PARTS
    out=ROOT/'assemblies/parts'
    out.mkdir(exist_ok=True,parents=True)
    by_mesh=defaultdict(list)
    for i,node in enumerate(d['nodes']):
        if 'mesh' in node:
            by_mesh[node['mesh']].append(i)
    rows=[]
    for index,ids in by_mesh.items():
        mesh=d['meshes'][index]
        shape=mesh['name'].removeprefix('EJ / ')
        if shape not in PARTS:
            continue
        prim=mesh['primitives'][0]
        finish=d['materials'][prim['material']]['name'].removeprefix('EJ | ')
        filename=f'{shape}--{finish}.glb'
        # Strip instance stretch and any child assemblies. Base shape is in mm.
        source=dict(d,nodes=[dict(name=shape,mesh=index)])
        model=extract(source,buf,0)
        model.save(out/filename,verbose=False)
        bounds=d['accessors'][prim['attributes']['POSITION']]
        dims=[round(b-a,3) for a,b in zip(bounds['min'],bounds['max'])]
        rows.append([filename,shape,finish,len(ids),*dims,' '.join(map(str,ids))])
    assert len({r[0] for r in rows})==len(rows)
    with (out/'catalog.csv').open('w',newline='',encoding='utf-8-sig') as file:
        writer=csv.writer(file,delimiter=';')
        writer.writerow(['file','shape','finish','instances','x_mm','y_mm','z_mm','car_node_indices'])
        writer.writerows(sorted(rows))
    print(len(rows),'prototypes with finishes,',sum(r[3] for r in rows),'placed instances')
