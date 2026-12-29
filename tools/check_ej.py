"""Geometric regression tests on the exact Sculta solids and assembled GLBs."""
from math import hypot, sin, cos, radians, pi, tau, dist, isclose
import json
import struct
from collections import Counter
from ej_parts import PARTS, ROOT, CAD
from ej_mesh import geometry
from ej import CYLINDERS, RADIUS, ROD, TILT, CAM_DISTANCE, slider, lift
from ej_export import SELECT


def glb(path):
    b=path.read_bytes()
    magic,version,total,length,kind=struct.unpack_from('<4sIIII',b)
    assert (magic,version,total,kind)==(b'glTF',2,len(b),0x4e4f534a),path
    d=json.loads(b[20:20+length])
    assert d['buffers'][0]['byteLength']<=len(b)-28-length
    seen=set()
    def visit(i):
        assert i not in seen,(path,i)
        seen.add(i)
        n=d['nodes'][i]
        if 'rotation' in n:
            assert abs(sum(v*v for v in n['rotation'])-1)<1e-5,n
        for child in n.get('children',[]):
            visit(child)
        if 'mesh' in n:
            for p in d['meshes'][n['mesh']]['primitives']:
                assert d['accessors'][p['indices']]['count']%3==0
    for root in d['scenes'][d.get('scene',0)]['nodes']:
        visit(root)
    assert len(seen)==len(d['nodes']),path
    return d


def check_trunk(car):
    nodes=car['nodes']
    body=next(n for n in nodes if n['name']=='BL5.Body')
    children={nodes[k]['name']:nodes[k] for k in body['children']}
    assert {'Boot/Lid','Boot/Floor','Boot/Lamp','Boot/Tray','Boot/Wheel'} <= children.keys()
    lid={nodes[k]['name'] for k in children['Boot/Lid']['children']}
    assert {'Rear badge and display plate','Boot/Catch','Lid | hinge arms and loom',
            'Lid | liner latch and grab handle'} <= lid
    # Shared position buffers include stationary body vertices. Inspect only
    # indices used by the moving primitives so bumper trim cannot follow the lid.
    raw=(ROOT/'assets/car.glb').read_bytes()
    start=28+struct.unpack_from('<I',raw,12)[0]
    def data_offset(accessor):
        view=car['bufferViews'][accessor['bufferView']]
        return start+view.get('byteOffset',0)+accessor.get('byteOffset',0)
    for k in children['Boot/Lid']['children']:
        for p in car['meshes'][nodes[k]['mesh']]['primitives']:
            a=car['accessors'][p['indices']]
            v=car['accessors'][p['attributes']['POSITION']]
            assert a['componentType']==5125 and v['componentType']==5126
            idx=struct.unpack_from('<%dI'%a['count'],raw,data_offset(a))
            pos=data_offset(v)
            assert all(struct.unpack_from('<f',raw,pos+12*j+8)[0]>.65 for j in idx),nodes[k]['name']
    def heights(name):
        mesh=car['meshes'][children[name]['mesh']]
        positions=[car['accessors'][p['attributes']['POSITION']] for p in mesh['primitives']]
        return (min(a['min'][2] for a in positions),max(a['max'][2] for a in positions))
    board=heights('Boot/Floor')
    tray=heights('Boot/Tray')
    wheel=heights('Boot/Wheel')
    assert max(tray[1],wheel[1]) < 0.595 < board[1]
    assert 0.4 < wheel[0] < tray[0]
    print('Lid, catch, carpet, tools and spare checked')


def check_chassis(car):
    from ej_export import CHASSIS
    nodes=car['nodes']
    root=next(n for n in nodes if n['name']=='BL5.Gear')
    assert len(root['children'])==8
    for axle in ('Front','Rear'):
        for side,s in [('left',1),('right',-1)]:
            brake=next(n for n in nodes if n['name']==axle+' brake '+side)
            sign='+' if s>0 else '-'
            tire=next(n for n in nodes if n['name']==f'{axle} {sign}X tire and cap')
            x,y,z=tire['translation']
            # Brake origins follow the same lateral fit as their tire meshes.
            assert dist(brake['translation'],(x+s*.842*tire['scale'][0],y,z))<1e-5
            leg=next(n for n in nodes if n['name']==f'Gear | {axle} strut and driveshaft {s}')
            mesh=car['meshes'][leg['mesh']]
            bounds=[car['accessors'][p['attributes']['POSITION']] for p in mesh['primitives']]
            assert all(a['min'][0]*s>0 for a in bounds)
            assert min(a['min'][1] for a in bounds)<y<max(a['max'][1] for a in bounds)
    for name,key in SELECT.items():
        if key in CHASSIS:
            model=glb(ROOT/'assemblies'/(name+'.glb'))
            assert model['nodes'][0]['scale']==[.9]*3
            assert model['nodes'][0]['name']==key
    for m in car['meshes']:
        if m['name'].startswith('Gear | '):
            for p in m['primitives']:
                a=car['accessors'][p['attributes']['POSITION']]
                assert a['min'][2]>.1,m['name']
    print('Chassis corner positions, gear bounds and exports OK')


def check_doors(car):
    nodes = car['nodes']
    body = next(n for n in nodes if n['name']=='BL5.Body')
    children = [nodes[j] for j in body['children']]
    doors = {n['name']:n for n in children if n['name'].startswith('Door/')}
    assert len(doors)==4
    for i in range(4):
        leaf = doors[f'Door/{i}']
        names = [nodes[j]['name'] for j in leaf['children']]
        assert [s for s in names if s.startswith('Window/')] == [f'Window/{i}']
        assert f'Courtesy/{i}' in names and f'Door skin and trim {i}' in names
        for kind in ('InsideHandle','OutsideHandle'):
            assert [s for s in names if s.startswith(kind+'/')]==[f'{kind}/{i}']
        switches = {s for s in names if s.startswith('Control/Window')}
        expected = range(4) if i==0 else [i]
        assert switches == {f'Control/Window{j}' for j in expected}
        for label in ('hinge leaves and check arm','rotary catch','double lip door seal','perforated speaker grille'):
            assert f'Door {i} | {label}' in names
        assert any(n['name']==f'Body | hinge pins, striker and sill {i}' for n in children)
    print('Four door assemblies, controls and fixed strikers OK')


def annulus(part):
    values=[hypot(x,y) for x,y,z in geometry(part)[0]]
    return min(values),max(values)


def verify():
    car=glb(ROOT/'assets/car.glb')
    check_doors(car)
    check_trunk(car)
    check_chassis(car)
    d=glb(ROOT/'assets/ej20.glb')
    for key in SELECT:
        if key!='ej20':glb(ROOT/'assemblies'/(key+'.glb'))
    for part in PARTS:
        assert (CAD/(part+'.stl')).is_file(),part
    import csv
    folder=ROOT/'assemblies/parts'
    with (folder/'catalog.csv').open(encoding='utf-8-sig') as file:
        variants=list(csv.DictReader(file,delimiter=';'))
    seen=set()
    for entry in variants:
        part=glb(folder/entry['file'])
        assert len(part['nodes'])==len(part['meshes'])==1
        assert part['nodes'][0]['scale']==[.001]*3
        assert part['nodes'][0]['name']==entry['shape']
        indices=list(map(int,entry['car_node_indices'].split()))
        assert len(indices)==int(entry['instances'])
        for i in indices:
            assert i not in seen
            seen.add(i)
            mesh=car['meshes'][car['nodes'][i]['mesh']]
            assert mesh['name']=='EJ / '+entry['shape']
            assert car['materials'][mesh['primitives'][0]['material']]['name']=='EJ | '+entry['finish']
    assert seen=={i for i,n in enumerate(car['nodes']) if 'mesh' in n and
                  car['meshes'][n['mesh']]['name'].removeprefix('EJ / ') in PARTS}
    print(len(set(v['shape'] for v in variants)), 'shapes,',len(variants),'variants,',len(seen),'instances')
    names=Counter(n['name'] for n in car['nodes'])
    motor_names=Counter(n['name'] for n in d['nodes'])
    for name in ('Purge control and manifold pressure','PCV and boost control',
                 'Bypass and throttle harness','Generator and sensor loom',
                 'Intercooler stays and flange','Line retainers and manifold flanges'):
        assert names['GT | '+name]==motor_names['GT | '+name]==1,name
    for name in ('Body to engine connections','Body grounds, starter and MAF wiring','Radiator hoses, fan leads and top mounts',
                 'Steering and air conditioning lines','RHD brake and clutch hydraulics',
                 'Heater and return pipes','Apron clips, level sensors and lamp feeds'):
        assert names['Bay | '+name]==1 and not motor_names['Bay | '+name],name
    from bay_routes import station
    test=[(0,0,0),(2,0,0),(2,3,0)]
    assert station(test,3)==station(test,-2)==((2,1,0),(0,1,0))
    print('Engine and chassis route groups OK')
    for name,count in {'piston':4,'wrist_pin':4,'compression_ring':8,'oil_rail':8,
                       'rod_eye':4,'rod_big':4,'crank_pin':4,'journal':5,'liner':4,
                       'camshaft':4,'lobe':16,'bucket':16,'inlet_valve':8,
                       'exhaust_valve':8,'ceramic':4,'fan_blade':16,'starter_gear':1,
                       'bearing_ball':120,'inner_race':8,'hub_bearing':4,'hub_stud':20,
                       'brake_piston':8,'brake_pad':8,'brake_vane':168,'brake_disc':8,
                       'Battery':1,'Battery leads':1,'Hood':1,'EJ.Assembly':1}.items():
        assert names[name]==count,(name,names[name])
    assert sum(v for k,v in names.items() if k.startswith('EJ.Spring.'))==16
    assert names['EJ.Fan.-1']==names['EJ.Fan.1']==1
    print(len(d['nodes']),'engine nodes;',len(d['meshes']),'engine meshes')
    print(len(car['nodes']),'vehicle nodes;',len(car['meshes']),'vehicle meshes')
    brake=glb(ROOT/'assemblies/front-brake.glb')
    radius=annulus('brake_disc')[1]
    margins=[]
    for part in brake['nodes']:
        name=part['name']
        if name in ('slide_pin','slide_collar','bridge'):
            x,y,z=part['translation']
            margins.append(min(hypot(x+i,y+j) for i,j,k in geometry(name)[0])-radius)
    assert len(margins)==11 and min(margins)>1
    print('Front caliper bridge and guides clear the rotor by >= %.2f mm'%min(margins))
    # Bounding circles in the rotor plane. Account for the polygonal shroud.
    blade=annulus('fan_blade')[1]
    guard=annulus('fan_ring')[0]*cos(pi/72)
    assert guard>blade+1
    print('Fan radial clearance >= %.2f mm'%(guard-blade))
    # A polygonal bore has a smaller inscribed radius than the nominal radius.
    liner=annulus('liner')[0]*cos(pi/128)
    piston=annulus('piston')[1]
    print('Bore inscribed %.4f, skirt %.4f, compression ring %.4f'%(liner,piston,annulus('compression_ring')[1]))
    assert liner>max(piston,annulus('compression_ring')[1],annulus('oil_rail')[1])
    assert annulus('rod_bush')[0]*cos(pi/48)>annulus('wrist_pin')[1]
    assert annulus('rod_eye')[0]*cos(pi/56)>=annulus('rod_bush')[1]
    assert annulus('rod_big')[0]*cos(pi/60)>=annulus('rod_shell')[1]
    crown=max(z for x,y,z in geometry('piston')[0])
    assert ROD+RADIUS+crown<=200
    minimum=1e6
    for side,y,offset,tdc in CYLINDERS:
        pin_positions=[]
        for degree in range(721):
            angle=radians(degree)
            cx,z,x,a=slider(side,angle+offset)
            pin_positions.append(x)
            assert dist((cx+ROD*cos(a),z-ROD*sin(a)),(x,0))<1e-7
            for event in (250,470):
                displacement=lift((angle-tdc-radians(event))/2)
                assert -.0001<=displacement<=8.501
                # Conservative flat crown and tilted disk envelopes.
                margin=210-displacement*cos(TILT)-16.5*sin(TILT)-abs(x)-crown
                minimum=min(minimum,margin)
        assert isclose(max(pin_positions)-min(pin_positions),75.)
    assert minimum>0
    print('Minimum longitudinal valve / flat crown bound %.3f mm'%minimum)
    print('720 degree sweep OK')


if __name__=='__main__':
    verify()
