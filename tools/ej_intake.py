"""Metering, fuel injection, ignition and intake manifold components (mm)."""
from math import pi, tau, sin, cos


def parts(ring,lathe,holes):
    # The plenum has a split line and asymmetric injector harness mounts.
    plan=[(-61,-127),(61,-127),(81,-107),(89,-52),(79,-12),(83,50),(66,101),
          (41,128),(-41,128),(-66,101),(-83,50),(-79,-12),(-89,-52),(-81,-107)]
    return {
        'intake_lower':f'extrude2d({plan},-41,-1) | bevel(all,8,segs=3)',
        'intake_upper':f'extrude2d({plan},1,44) | bevel(all,11,segs=4)',
        'plenum_seam':f'extrude2d({plan},-4,4) | bevel(all,1.3)',
        'plenum_bead':'box(5,182,12) | bevel(all,2,segs=2)',
        'plenum_support':'box(131,9,10) | bevel(all,2)',
        'plenum_tab':'box(24,22,10) | bevel(vertical,4,segs=2) | cut(cyl(4,16,segs=18))',
        'manifold_badge':'box(96,42,6) | bevel(all,2,segs=2)',
        'pressure_sensor':'box(39,29,18) | bevel(all,4,segs=2) | cut(cyl(3.2,22,segs=14,at=(12,0,0)))',
        'electrical_socket':'box(22,28,16) | bevel(all,2.4,segs=2) | cut(box(17,18,11,at=(0,12,0)))',
        'electrical_lock':'box(13,16,5) | bevel(all,1.2)',
        'pin':'box(1.7,15,1.7) | bevel(all,.3)',
        'fuel_rail':'box(19,223,21) | bevel(all,4,segs=2) | cut(cyl(5,230,axis=y,segs=18))',
        'rail_fitting':lathe([(4,-20),(8,-20),(8,-16),(7,-15),(7,-10),(10,-7),(10,4),(9,6),(8,7),(8,15),(9,16),(9,18),(4,18)],24),
        'rail_bolt':'cyl(12,9,segs=6) | bevel(all,.55) | cut(cyl(7.5,15,segs=18))',
        'injector_tip':lathe([(0,0),(3.8,0),(5,1.5),(5.5,4),(5.5,10),(7,10),(7,22),(6,23),(0,23)],24)
                       +f' | cut(cyl(.46,5,segs=8),at={holes(6,2.5)})',
        'injector_barrel':lathe([(2,0),(9,0),(10,1),(10,5),(8,6),(8,9),(10.5,10),
                         (10.5,25),(12,26),(12,29),(11,30),(7,30),(7,42),(2,42)],28),
        'injector_screen':ring(5.4,3.8,6,.22,20),
        'injector_ring':'torus(6.6,1.4,segs=24,rings=8)',
        'injector_clip':'box(24,24,1.5) | bevel(vertical,3) | cut(cyl(7.2,5)) | cut(box(13,16,5,at=(0,9,0)))',
        'coil_case':'box(56,58,33) | bevel(all,6,segs=3) | cut(cyl(3.4,39,at=(-19,19,0)))',
        'coil_potting':'box(41,42,5) | bevel(all,1.6,segs=2)',
        'coil_neck':lathe([(6,0),(10.5,0),(10.5,22),(12.5,24),(12.5,43),(16,44),(16,51),(10,53),(6,53)],28),
        'coil_shield':ring(13.45,12.55,17,.22,32),
        'coil_lip':ring(19,10,5,.65,36),
        'coil_pickup':'box(43,15,16) | bevel(all,2) | cut(cyl(4,20,segs=16,at=(12,0,0)))',
        'throttle':ring(39,31,54,1.4,48),
        'butterfly':'cyl(30.7,1.75,segs=44) | cut(cyl(2,5,segs=12),at=[(-13,0,0),(13,0,0)])',
        'throttle_axle':'cyl(3.6,104,segs=20)',
        'throttle_base':'box(92,88,9) | bevel(vertical,9,segs=3) | cut(cyl(31,13,segs=44)) | cut(cyl(4,14,segs=14),at=[(35,34,0),(-35,34,0),(35,-34,0),(-35,-34,0)])',
        'throttle_motor':'cyl(22,58,segs=30) | bevel(all,1.6,segs=2)',
        'throttle_controller':'box(27,95,54) | bevel(all,7,segs=3)',
        'throttle_lid':'box(5,86,47) | bevel(all,1.7)',
        'vacuum_nipple':lathe([(2,0),(6,0),(6,7),(4.5,8),(4.5,16),(5.4,17),(5.4,20),(4,22),(2,22)],20),
        'rail_support':'box(47,18,7) | bevel(vertical,4) | cut(cyl(3.5,12,segs=12,at=(15,0,0)))',
        'hose_band':ring(12,10.5,5,.45,24),
        'turbo_bypass':lathe([(6,-25),(26,-25),(27,-23),(27,-14),(32,-9),(32,-5),(29,-4),
                            (28,15),(24,18),(15,21),(11,22),(9,25),(6,25)],36),
        'bypass_port':ring(15,12,36,.65,28),
        'bypass_flange':'box(81,52,7) | bevel(vertical,8) | cut(cyl(19,11)) | cut(cyl(4,12,segs=14),at=[(33,0,0),(-33,0,0)])',
    }


def socket(m,parent,position,rotation,pins=3):
    root=m.node(parent,'Harness connector',position,rotation)
    m.part(root,'electrical_socket','seal')
    m.part(root,'electrical_lock','blue',(0,1,8.5))
    for i in range(pins):
        m.part(root,'pin','bronze',((i-(pins-1)*.5)*4,5,0))


def injector(m,parent):
    m.part(parent,'injector_tip','machined')
    m.part(parent,'injector_barrel','blue',(0,0,17))
    m.part(parent,'injector_screen','bronze',(0,0,57))
    for z in (12,54):
        m.part(parent,'injector_ring','seal',(0,0,z))
    m.part(parent,'injector_clip','tempered',(0,0,49))
    socket(m,parent,(0,13,35),(0,0,0,1),2)


def coil(m,parent):
    from ej_mesh import rx
    m.part(parent,'coil_neck','seal')
    m.part(parent,'coil_shield','machined',(0,0,32))
    m.part(parent,'coil_lip','black',(0,0,46))
    m.part(parent,'coil_case','black',(0,0,65))
    m.part(parent,'coil_potting','seal',(0,0,82))
    m.part(parent,'coil_pickup','casting',(21,0,60))
    m.part(parent,'cap_screw','machined',(33,0,72))
    socket(m,parent,(0,31,66),rx(.15))


def throttle(m,parent):
    from ej_mesh import ry,rx
    m.part(parent,'throttle','casting')
    m.part(parent,'throttle_base','machined',(0,0,-23))
    blade=m.node(parent,'EJ.ThrottlePlate')
    m.part(blade,'butterfly','bronze')
    m.part(blade,'throttle_axle','machined',rot=ry(pi/2))
    for x in (-13,13):
        m.part(blade,'cap_screw','tempered',(x,0,4.1),scale=(.51,)*3)
    for x in (-35,35):
        for y in (-34,34):
            m.part(parent,'cap_screw','machined',(x,y,-15))
    m.part(parent,'throttle_motor','casting',(20,46,0),ry(pi/2))
    m.part(parent,'throttle_controller','black',(53,14,0))
    m.part(parent,'throttle_lid','seal',(67,14,0))
    socket(m,parent,(53,63,0),rx(-.32),4)


def manifold(m,parent):
    from ej_mesh import ry,rx,rz,mul
    chamber=m.node(parent,'Intake manifold',(0,35,236))
    m.part(chamber,'intake_lower','casting')
    m.part(chamber,'intake_upper','casting')
    m.part(chamber,'plenum_seam','tempered',scale=(1.03,1.02,1))
    for x in (-57,-38,-19,0,19,38,57):
        m.part(chamber,'plenum_bead','casting',(x,-3,44))
    for y in (-90,83):
        m.part(chamber,'plenum_support','casting',(0,y,44))
    for s in (-1,1):
        for y in (-92,1,92):
            x=s*(92 if y==1 else 85)
            m.part(chamber,'plenum_tab','casting',(x,y,0))
            m.part(chamber,'cap_screw','machined',(x,y,8.5))
    m.part(chamber,'manifold_badge','tempered',(0,0,51))
    m.part(chamber,'pressure_sensor','black',(26,65,57))
    m.part(chamber,'cap_screw','machined',(38,65,69.6))
    socket(m,chamber,(1,65,56),rz(pi/2))
    for x in (-46,-17):
        m.part(chamber,'vacuum_nipple','nickel',(x,-73,47))
    throttle(m,m.node(parent,'Throttle assembly',(0,177,261),rx(-pi/2)))
    bypass=m.node(parent,'Bypass valve',(233,247,297))
    m.part(bypass,'bypass_flange','machined',(0,0,-25))
    m.part(bypass,'turbo_bypass','casting')
    m.part(bypass,'bypass_port','casting',(0,30,0),rx(-pi/2))
    m.part(bypass,'vacuum_nipple','bronze',(0,0,22))
    for x in (-33,33):
        m.part(bypass,'cap_screw','tempered',(x,0,-18))
    for side in (-1,1):
        bank=m.node(parent,'Fuel rail '+str(side),(side*284,side*28.5,0))
        m.part(bank,'fuel_rail','machined',(0,0,204))
        for end in (-1,1):
            m.part(bank,'rail_fitting','nickel',(0,end*115,204),rx(-end*pi/2))
            m.part(bank,'rail_bolt','forged',(0,end*116,204),rx(-end*pi/2))
            m.part(bank,'rail_support','casting',(side*12,end*85,193),rz(pi if side<0 else 0))
            m.part(bank,'cap_screw','machined',(side*27,end*85,200))
            group=m.node(bank,'Port injector',(-side*18,end*57,143),ry(side*.29))
            injector(m,group)
            # Turn the plug boot to the side and point the connector upwards.
            position=(side*(319-284),end*57,0)
            orient=mul(ry(side*pi/2),rz(side*pi/2))
            coil(m,m.node(bank,'Pencil coil',position,orient))
