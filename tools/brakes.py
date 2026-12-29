"""Disc, hub and floating caliper assembly. Z is the outboard axle direction."""
from math import sin,cos,tau,pi


def sector(inside,outside,angle,depth,n=20):
    curve=[]
    for r,s in ((outside,1),(inside,-1)):
        for i in range(n+1):
            t=s*(2*i/n-1)*angle
            curve.append((round(r*cos(t),5),round(r*sin(t),5)))
    return f'extrude2d({curve},{-depth/2},{depth/2})'


def parts(ring,lathe,holes):
    return {
        'brake_disc':ring(158,90,8,.6,96),
        'brake_vane':'extrude2d([(93,-2),(120,-1),(155,6),(155,10),(120,3),(93,2)],-7,7) | bevel(all,.65)',
        'rotor_hat':lathe([(29,17),(80,17),(83,14),(83,-12),(85,-14),(91,-14),
                            (92,-12),(92,12),(90,13),(89,22),(86,24),(29,24)],72)
                      + f' | cut(cyl(6.6,20,segs=18),at={[(x,y,20) for x,y,z in holes(5,50)]})'
                      + f' | cut(cyl(3.2,20,segs=16),at={[(x,y,20) for x,y,z in holes(5,73,.3)]})',
        'surface_line':ring(138,137.6,.13,.025,88),
        'hub_flange':ring(74,27.1,13,.8,56)+f' | cut(cyl(6.05,18,segs=18),at={holes(5,50)})',
        'hub_center':lathe([(16,-42),(26,-42),(27,-41),(27,14),(28.9,17),(28.9,32),(27.5,35),(16,35)],40),
        'hub_stud':'cyl(6,47,segs=24) | add(cyl(9,4,segs=24,z0=-26))',
        'stud_thread':'tube([(6.12*cos(i*pi/7),6.12*sin(i*pi/7),i*1.25/14) for i in range(225)],r=.34,segs=6)',
        'hub_bearing':lathe([(39,-14),(42,-14),(43,-13),(43,13),(42,14),(39,14),
                              (39,10),(40,8),(40.2,6.5),(40,5),(39,3),
                              (39,-3),(40,-5),(40.2,-6.5),(40,-8),(39,-10)],80),
        'inner_race':lathe([(27.15,-6.9),(31,-6.9),(31,-3.6),(30,-1.5),(29.8,0),
                            (30,1.5),(31,3.6),(31,6.9),(27.15,6.9)],72),
        'bearing_ball':lathe([(round(4.85*sin(i*pi/12),5),round(-4.85*cos(i*pi/12),5))
                              for i in range(13)],20),
        'cage_rail':ring(36.8,33.2,1.1,.2,72),
        'cage_web':'box(3,2,10.4) | bevel(all,.5)',
        'stub_axle':lathe([(0,-60),(22,-60),(22,-47),(15.8,-43),(15.8,28),
                           (13.8,29),(13.8,44),(12.8,45),(0,45)],40),
        'axle_thread':'tube([(14*cos(i*pi/10),14*sin(i*pi/10),i*1.5/20) for i in range(201)],r=.38,segs=6)',
        'hub_seal':ring(42,27.5,3,.4,36),
        'hub_nut':'cyl(21,13,segs=6) | bevel(all,1.3) | cut(cyl(14,18,segs=24))',
        'knuckle':ring(55,43.2,31,1.6,40)+f' | cut(cyl(3.5,40,segs=12),at={holes(4,49,.78)})',
        'dust_shield':sector(56,164,2.52,2,60),
        'brake_pad':sector(103,154,.41,10),
        'pad_plate':sector(100,155,.45,4),
        'pad_channel':sector(107,150,.021,1.2,4),
        'bridge':'box(22,126,69) | bevel(all,8,segs=3) | cut(box(44,56,48,at=(0,0,17)) | bevel(all,5))',
        'caliper_jaw':sector(103,164,.445,12)+' | cut(box(43,82,20,at=(108,0,0)) | bevel(vertical,9,segs=2))',
        'cylinder_housing':'box(58,116,44) | bevel(all,11,segs=3) | cut(cyl(21.3,40,segs=28),at=[(0,-26,10),(0,26,10)])',
        'brake_piston':lathe([(0,-13),(19.8,-13),(21,-12),(21,15),(20,16),(16,16),(16,-8),(0,-8)],32),
        'caliper_boot':ring(24,21,5,.65,32),
        'bleeder':lathe([(1.2,0),(4,0),(4,7),(5.5,9),(5.5,12),(3,13),(3,20),(4,21),(4,23),(1.2,23)],18),
        'bleeder_cap':'cyl(5,12,segs=16) | bevel(all,.65)',
        'carrier_arm':'box(79,24,17) | bevel(all,5,segs=2) | cut(cyl(5,27,segs=16),at=[(-27,0,0),(27,0,0)])',
        'slide_pin':'cyl(5,71,segs=18) | bevel(all,.7)',
        'slide_collar':ring(9,5.1,5,.85,20),
        'pad_spring':'tube([(120,-58,38),(120,-49,39),(131,-35,40),(134,-28,40),(134,28,40),(131,35,40),(120,49,39),(120,58,38)],r=1.9,segs=10)',
        'brake_line':'tube([(0,0,0),(0,0,-34),(-6,0,-48),(-20,1,-57),(-44,5,-58),(-61,15,-51),(-71,19,-37)],r=4,segs=12)',
        'banjo_bolt':'cyl(7.5,7,segs=6) | bevel(all,.45) | add(cyl(4,17,z0=2))',
    }


def corner(m,parent,phase=0.,scale=1.):
    from ej_mesh import rx,rz
    rotor=m.node(parent,'Rotor',rot=rz(phase))
    for s in (-1,1):
        m.part(rotor,'brake_disc','machined',(0,0,s*11))
        for r in (100,110,124,138,143,150,155):
            m.part(rotor,'surface_line','forged',(0,0,15.03*s),scale=(r/138,r/138,1))
    for j in range(42):
        m.part(rotor,'brake_vane','iron',rot=rz(j*tau/42))
    m.part(rotor,'rotor_hat','forged')
    m.part(parent,'dust_shield','tempered',(0,0,-20),rz(pi))
    hub=m.node(parent,'Wheel bearing and flange',rot=rz(phase),scale=(1/scale,1/scale,1.))
    m.part(hub,'hub_center','machined')
    m.part(hub,'hub_flange','forged',(0,0,10.5))
    m.part(hub,'stub_axle','forged')
    m.part(hub,'axle_thread','machined',(0,0,29))
    bearing=m.node(hub,'Wheel bearing',(0,0,-19))
    m.part(bearing,'hub_bearing','machined')
    for s in (-1,1):
        m.part(bearing,'hub_seal','seal',(0,0,s*15.5))
        m.part(bearing,'inner_race','forged',(0,0,s*6.95))
        for z in (-5.65,5.65):
            m.part(bearing,'cage_rail','bronze',(0,0,s*6.5+z))
        for j in range(15):
            a=(j+s*.25)*tau/15
            m.part(bearing,'bearing_ball','polished',(35*cos(a),35*sin(a),s*6.5))
            a+=pi/15
            m.part(bearing,'cage_web','bronze',(35*cos(a),35*sin(a),s*6.5),rz(a))
    m.part(hub,'knuckle','iron',(0,0,-19))
    m.part(hub,'hub_nut','nickel',(0,0,35))
    for j in range(5):
        x,y=50*cos(j*tau/5),50*sin(j*tau/5)
        m.part(hub,'hub_stud','nickel',(x,y,25))
        m.part(hub,'stud_thread','tempered',(x,y,27))
    fixed=m.node(parent,'Brake pads')
    for s in (-1,1):
        m.part(fixed,'brake_pad','friction',(0,0,s*20.35))
        m.part(fixed,'pad_plate','tempered',(0,0,s*27.35))
        m.part(fixed,'pad_channel','black',(0,0,s*15.67))
        m.part(fixed,'carrier_arm','iron',(123.64,s*74.74,-42),rz(s*.35))
        m.part(fixed,'slide_pin','polished',(149,s*84,-8))
        for j in range(4):
            m.part(fixed,'slide_collar','seal',(149,s*84,-25+j*5.5))
        m.part(fixed,'cover_bolt','machined',(149,s*84,27))
        m.part(fixed,'brake_piston','polished',(127,s*26,-45.5))
        m.part(fixed,'caliper_boot','black',(127,s*26,-34))
    caliper=m.node(parent,'Floating caliper')
    m.part(caliper,'cylinder_housing','casting',(127,0,-54))
    m.part(caliper,'caliper_jaw','casting',(0,0,35.5))
    m.part(caliper,'bridge','casting',(171,0,1))
    m.part(caliper,'pad_spring','machined',(0,0,3))
    m.part(caliper,'bleeder','nickel',(124,46,-71),rx(pi))
    m.part(caliper,'bleeder_cap','seal',(124,46,-93))
    m.part(caliper,'brake_line','seal',(115,-25,-76))
    m.part(caliper,'banjo_bolt','nickel',(115,-25,-79))


def wheels(m,body):
    from ej_mesh import ry,rz,mul
    for side in (-1,1):
        for axle,y,scale in [('Front',-1.45,1.),('Rear',1.51,.91)]:
            label=f'{axle} brake '+('right' if side<0 else 'left')
            root=m.node(body,label,(side*.842,y,.337),mul(ry(side*pi/2),rz(pi/2)),(scale/900,scale/900,1/900))
            corner(m,root,-pi/10+(pi if side<0 else 0),scale)
