"""Parametric EJ visual reference parts. Sculta model units here are millimetres."""
from math import cos, sin, tau
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CAD = ROOT/'tools/cad/ej'


def lathe(profile, n=40):
    if profile[0][0] and profile[-1][0]:
        profile = profile + [profile[0]]
    return f'revolve({profile},segs={n})'


def ring(r, bore, depth, bevel=.3, n=40):
    a = depth/2
    b = bevel
    return lathe([(bore,-a+b),(bore+b,-a),(r-b,-a),(r,-a+b),
                  (r,a-b),(r-b,a),(bore+b,a),(bore,a-b)], n)


def holes(count, radius, offset=0):
    return [(round(radius*cos(tau*i/count+offset),4),
             round(radius*sin(tau*i/count+offset),4),0) for i in range(count)]


PARTS = {
    # Wrist pin is local Y. The crown faces +Z. The skirt is open underneath.
    'piston': lathe([(0,28),(22,28),(28,29),(31,31),(44.8,31),(45.88,30),
                     (45.88,26),(42.7,26),(42.7,24.5),(45.88,24.5),
                     (45.88,22),(42.7,22),(42.7,20.5),(45.88,20.5),
                     (45.88,18),(42,18),(42,14.8),(45.9,14.8),(45.9,-21),
                     (45.3,-22),(40,-22),(39.5,-21),(39.5,12),(37,19),
                     (32,23),(0,23)],64)
              +' | cut(cyl(11.04,120,axis=y,segs=36))'
              +' | cut(box(52,26,20),at=[(0,42,-20),(0,-42,-20)])'
              +' | cut(cyl(15,8,segs=24),at=[(-18,-18,33),(18,-18,33),(-18,18,33),(18,18,33)])',
    'pin_boss': ring(15,11.05,24,.55,48),
    'wrist_pin': ring(11,7.2,85,.5,40),
    'circlip': 'pipe(11.6,10.6,1.1) | cut(box(4,6,3,at=(0,11,0)))',
    'compression_ring': ring(45.97,42.85,1.32,.09,48)+' | cut(box(.5,6,3,at=(0,44,0)))',
    'oil_rail': ring(45.96,42.2,.46,.075,48)+' | cut(box(.6,6,3,at=(0,44,0)))',
    'oil_spacer': ring(45.1,42.2,2,.12,48)
                  +' | cut([box(5,3,1) | move(44,0,0) | rot(0,0,i*15) for i in range(24)])',
    'liner': lathe([(46,-60),(48,-60),(48.5,-59),(48.5,54),(50,54),(50,60),(46.4,60),(46,59.6)],128),
    # Rod eyes and web in the XY plane. The crank journal runs along local Z.
    'rod_eye':ring(16,12,19,.65,56),
    'rod_bush':ring(11.97,11.05,19.1,.2,48),
    'rod_big':ring(32,26,20,.75,60),
    'rod_shell':ring(25.95,24.08,19,.25,40),
    'rod_beam':'extrude2d([(24,-15),(67,-9),(111,-8),(120,-11),(120,11),(111,8),(67,9),(24,15)],-4,4) | bevel(all,.85,segs=2)',
    'rod_flange':'extrude2d([(24,12),(65,6),(108,5),(120,8),(120,12),(108,9),(65,10),(24,16)],-8,8) | bevel(all,.35,segs=2)',
    'rod_cap':'box(22,10,16) | bevel(all,1.6,segs=2) | cut(cyl(3.35,28,axis=x,segs=16))',
    'rod_bolt':'cyl(3.2,24,z0=-23,segs=16) | add(cyl(5,5,z0=0,segs=6) | bevel(all,.38))',
    'journal':'cyl(26,18,axis=y,segs=48) | cut(cyl(2.4,62,axis=x,segs=16))',
    'crank_pin':'cyl(24,22,axis=y,segs=48) | cut(cyl(2.3,60,axis=z,segs=16))',
    'web':'extrude2d([(-57,-29),(-48,-43),(-24,-40),(-8,-27),(40,-24),(55,-18),(61,-8),(61,8),(55,18),(40,24),(-8,27),(-24,40),(-48,43),(-57,29),(-63,0)],-4.25,4.25) | bevel(all,1.3,segs=2) | cut(cyl(8,12,at=(38,0,0)))',
    'main_bearing':ring(29,26.12,16,.22,40)+' | cut(cyl(2.7,70,axis=x,segs=12))',
    'snout':lathe([(0,-30),(14,-30),(15,-29),(15,12),(22,12),(22,30),(0,30)])
            +' | cut(box(6,7,37,at=(0,15,-14)))',
    'rear_flange':ring(39,12,14,.8,48)+f' | cut(cyl(3.7,18,segs=12),at={holes(8,31)})',
    'flywheel':lathe([(19,-7),(112,-7),(118,-10),(131,-10),(133,-8),(133,8),(130,10),(108,10),
                      (106,8),(64,8),(60,4),(43,4),(41,7),(19,7)],72)
               +f' | cut(cyl(4,24,segs=12),at={holes(8,31)})'
               +f' | cut(cyl(5,24,segs=12),at={holes(8,121)})',
    'pilot_bearing':ring(18.9,7.6,13,.4,32),
    'starter_tooth':'box(5.2,4.1,8) | bevel(all,.45)',
}


def valve(radius):
    return lathe([(0,1.3),(radius-4,1.3),(radius-2,0),(radius-.6,0),
                  (radius,.6),(radius,1.6),(radius-1.6,3.2),(9,4.6),
                  (6,6.6),(4,9),(3,13),(3,86),(2.6,86.5),(2.6,88.8),
                  (3,89),(3,93.3),(2.7,93.6),(0,93.6)],32)


def cam_lobe():
    # Smooth polar lift with dwell on the base circle.
    p=[]
    for i in range(56):
        t=tau*i/56
        r=16+8.5*max(0,cos(t))**3
        p.append((round(r*cos(t),5),round(r*sin(t),5)))
    return f'extrude2d({p},-6.3,6.3)'


def spring(height):
    pts=[]
    for i in range(121):
        a=tau*i/20
        pts.append((round(11.25*cos(a),5),round(11.25*sin(a),5),round(height*i/120,5)))
    return f'tube({pts},r=1.72,segs=8)'


PARTS.update({
    'inlet_valve':valve(16.5),
    'exhaust_valve':valve(15),
    'valve_seat':lathe([(13.1,-1.7),(14,-2.5),(17.3,-2.5),(17.3,2.5),(16.4,2.5),(13.1,.2)],28),
    'guide':lathe([(3.1,-22),(4.5,-22),(5.5,-19),(5.5,9),(6.1,9),(6.1,12),(5,12),(5,19),(3.1,19)],24),
    'stem_seal':ring(6.6,3.1,7,.35,24),
    'spring':spring(34),
    'spring_base':ring(13.7,6.3,1.8,.22,28),
    'retainer':lathe([(4,-3),(8,-3),(8,-1),(13.4,-1),(13.4,1.2),(11,2.5),(5.5,2.5)],28),
    'collet':lathe([(2.65,-2),(3.85,-2),(5,2),(3,2),(3,.9),(2.65,.9)],20)+' | cut(box(.32,12,8))',
    'bucket':lathe([(0,2.5),(14.6,2.5),(15,2),(15,-20),(14.4,-20.5),(13.7,-20.5),(13.7,-.2),(4.5,-.2),(4.5,0),(0,0)],36),
    'camshaft':lathe([(0,-142),(9,-142),(10,-141),(10,-133),(16,-133),(16,-129),
                       (12,-129),(12,128),(11,130),(0,130)],32),
    'cam_bearing':ring(15,12.02,16,.55,32),
    'lobe':cam_lobe(),
    'cam_gear':ring(52,10.1,21,.75,56)+f' | cut(cyl(11.4,29,segs=22),at={holes(6,33)})',
    'cam_hub':ring(21,8.4,7,.75,36),
    'gear_tooth':'box(3.2,4.6,19.5) | bevel(all,.48)',
    'spark_shell':lathe([(2.8,0),(6,0),(6.9,.9),(6.9,17),(9,17),(9,20),
                          (7,20),(7,30),(6,32),(2.8,32)],28),
    'spark_hex':'cyl(9.2,7,segs=6) | bevel(all,.5) | cut(cyl(6,11))',
    'ceramic':lathe([(0,-1),(2.5,-1),(2.7,2),(2.7,31),(6,33),(6,41),(5.5,42),(5.5,57),(5,58),(0,58)],24),
    'porcelain_rib':'torus(5.5,.85,segs=24,rings=8)',
    'contact':lathe([(0,0),(2.7,0),(2.7,3),(3.3,4),(3.3,7),(2.9,8),(0,8)],16),
    'spark_tip':'cyl(1.05,3,segs=12)',
    'ground':'extrude2d([(-6,1),(-6,-4),(-5,-5),(1,-5),(1,-3.6),(-4.5,-3.6),(-4.5,1)],-1.1,1.1,plane="xz")',
    'spark_boot':lathe([(6.4,0),(10,0),(10,6),(9,7),(9,37),(12,40),(12,58),(4,58),(4,31),(6.4,31)],28),
})

# The deck is perpendicular to local Z. Leave real apertures in all covers.
STUDS = [(i,j,0) for i in (-59,59) for j in (-106,0,106)]
BORES = [(0,-57,0),(0,57,0)]
stud_cuts = f' | cut(cyl(6.5,160,segs=16),at={STUDS})'
bolt_cuts = f' | cut(cyl(4.5,90,segs=16),at={STUDS})'
PARTS.update({
    'cylinder_bank': 'box(144,248,120) | bevel(all,6,segs=2)'
                     + f' | cut(cyl(48.65,132,segs=72),at={BORES})'
                     + f' | cut(cyl(50.15,10,segs=72),at=[(0,-57,58),(0,57,58)])'
                     + stud_cuts
                     + f' | cut(cyl(5,130,segs=12),at={[(i,j,0) for i in (-51,51) for j in (-82,-32,32,82)]})',
    'head_gasket':'box(143,247,1.3) | bevel(vertical,9,segs=3)'
                  + f' | cut(cyl(46.7,4,segs=48),at={BORES})' + stud_cuts
                  + f' | cut(cyl(5,6,segs=12),at={[(i,j,0) for i in (-51,51) for j in (-82,-32,32,82)]})',
    'fire_ring':ring(47.8,46.4,1.35,.1,48),
    'cylinder_head':'box(160,248,51) | bevel(all,4,segs=2)'
                    + f' | cut(cyl(46,16,segs=48),at=[(0,-57,-20),(0,57,-20)])'
                    + f' | cut(cyl(8,62,segs=20),at={BORES})'
                    + ' | cut([cyl(14,86,segs=24) | rot(0,s*16,0) | move(s*22,y,0) for s in [-1,1] for y in [-75,-39,39,75]])'
                    + stud_cuts,
    'cam_carrier':'box(170,252,13) | bevel(all,3) | cut(box(145,232,25) | bevel(vertical,9,segs=2))',
    'valve_cover':'box(179,264,63) | bevel(all,10,segs=3) | cut(box(170,254,64,at=(0,0,-5)) | bevel(all,8,segs=2))'
                  + f' | cut(cyl(17,80,segs=28),at={BORES})',
    'plug_well':ring(16.8,13.7,88,.8,32),
    'cover_rib':'box(7,188,5) | bevel(all,1.6,segs=2)',
    'head_stud':'cyl(5.8,148,segs=20) | bevel(all,.65)',
    'cover_bolt':'cyl(6.5,6,segs=6,z0=0) | bevel(all,.5) | add(cyl(8,1.7,z0=-1.5,segs=20))',
    'crankcase':'box(160,292,184) | bevel(all,10,segs=2) | cut(cyl(77,260,axis=y,segs=56))'
                +' | cut(cyl(29.3,312,axis=y,segs=36))'
                +' | cut(box(190,204,108) | bevel(vertical,12,segs=2))'
                +' | cut(box(119,208,38,at=(0,0,-83)))',
    'case_rib':'box(9,248,14) | bevel(all,2)',
    'cap_bridge':'box(136,14,138) | bevel(all,4) | cut(cyl(29.1,22,axis=y,segs=36))',
    'oil_pan':'box(232,252,73) | bevel(all,21,segs=3) | cut(box(216,236,77,at=(0,0,12)) | bevel(all,16,segs=3))',
    'pan_lip':'box(247,269,6) | bevel(vertical,17,segs=4) | cut(box(207,229,12) | bevel(vertical,19,segs=3))',
    'pan_rib':'box(157,7,7) | bevel(all,2)',
    'drain':'cyl(10,9,segs=6) | bevel(all,.65) | add(cyl(13,2,z0=4))',
    'strainer':'cyl(39,14,segs=32) | bevel(all,3,segs=2) | cut(cyl(34,12,z0=-12))',
    'pickup':'tube([(0,0,0),(0,0,22),(3,0,29),(11,0,34),(68,0,43),(83,-5,57)],r=9,segs=14)',
    'oil_filter':lathe([(0,0),(31,0),(34,2),(34,5),(33,6),(33,62),(32,65),(29,68),(0,68)],40),
    'filter_base':ring(35,10,7,.65,36)+f' | cut(cyl(3.3,11,segs=12),at={holes(8,22)})',
    'filter_band':ring(33.25,32.8,15,.1,40),
})

# Cam timing drive and clutch. Keep rotating discs separate from their guards.
PARTS.update({
    'cam_gear':ring(43,10.1,21,.75,56)+f' | cut(cyl(9.7,29,segs=22),at={holes(6,27.5)})',
    'cam_drive':ring(13,5,50,.6,28),
    'crank_gear':ring(20.8,15.1,21,.5,40),
    'cam_cap':ring(13,5.1,10,.65,28),
    'belt_guide':ring(27,8.2,25,.7,36),
    'bearing_race':ring(17.5,9.1,3,.35,32),
    'pump_gear':ring(33,10.5,22,.55,36)+f' | cut(cyl(4.5,30,segs=16),at={holes(5,23)})',
    'tensioner':'box(32,34,81) | bevel(all,5,segs=2) | cut(cyl(9,53,z0=4))',
    'tensioner_rod':'cyl(8.7,36,segs=20) | bevel(all,.65)',
    'cam_shield':'box(117,221,43) | bevel(all,17,segs=3) | cut(box(110,214,44,at=(0,0,-4)) | bevel(all,14,segs=3)) | cut(cyl(14,50,segs=24),at=[(0,-48,0),(0,48,0)])',
    'timing_cap':'cyl(16,6,segs=32) | bevel(all,.8,segs=2) | cut(cyl(12,5,z0=1))',
    'friction_disc':ring(116,54,3,.35,64)+f' | cut(cyl(8.5,6,segs=18),at={holes(6,75)})',
    'friction_pad':'extrude2d([(83,-8),(109,-12),(114,7),(84,6)],-1.6,1.6) | bevel(all,.65) | cut(cyl(2.5,6,segs=12,at=(99,0,0)))',
    'rivet':'cyl(2.36,8,segs=12) | cut(cyl(1.4,10,segs=10))',
    'damper_plate':ring(69,18,3,.24,48)+ ' | cut([box(20,35,7) | move(45,0,0) | rot(0,0,i*60) for i in range(6)])',
    'damper_spring':spring(34)+' | scale(.7,.7,.84)',
    'clutch_hub':ring(24,12,23,.5,36)+' | cut([box(3,2,26) | move(12.4,0,0) | rot(0,0,i*15) for i in range(24)])',
    'pressure_plate':ring(118,78,12,1,64),
    'pressure_cover':lathe([(62,17),(91,17),(104,14),(121,2),(121,-13),(130,-13),(130,-9),(125,-9),(125,5),(105,18),(92,21),(62,21)],64)
                     +' | cut([box(17,25,30) | move(85,0,15) | rot(0,0,i*30) for i in range(12)])',
    'diaphragm':'extrude2d([(25,-3.3),(77,-11),(77,11),(25,3.3)],-1.1,1.1) | bevel(all,.3) | rot(0,11,0)',
    'throwout':ring(34,20,16,.6,40),
    'output_shaft':'cyl(11.9,82,z0=0,segs=32) | add(cyl(7.4,25,z0=-23))',
    'spline':'box(2.5,1.75,28) | bevel(all,.23)',
})

def timing_belt():
    from math import atan2, acos, ceil, copysign, hypot
    # Positive radii are toothed wheels. Negative radii are backside idlers.
    x=210+112.1*cos(16*tau/360)
    z=17+112.1*sin(16*tau/360)
    wheels=[(-x,-z,45),(-74,15,-30),(0,0,22.5),(74,15,-30),
            (x,-z,45),(x,z,45),(-x,z,45)]
    tangent=[atan2(b-y,a-x)-acos((r-t)/hypot(a-x,b-y))
             for (x,y,r),(a,b,t) in zip(wheels,wheels[1:]+wheels[:1])]
    def edge(offset):
        pts=[]
        for i,(x,y,r) in enumerate(wheels):
            arc=(tangent[i]-tangent[i-1])%copysign(tau,r)
            assert abs(arc)<tau*.4
            count=ceil(abs(arc)*14)
            for k in range(count+1):
                t=tangent[i-1]+arc*k/count
                pts.append((round(x+(r+offset)*cos(t),5),round(y+(r+offset)*sin(t),5)))
        return pts
    return f'extrude2d({edge(3)},-10,10) | cut(extrude2d({edge(0)},-12,12))'


PARTS.update({
    'timing_belt':timing_belt(),
    'timing_arch':'extrude2d([(-270,-84),(-117,-26),(-54,-33),(-37,-50),(37,-50),(54,-33),(117,-26),(270,-84),(270,104),(-270,104)],-19,19) | cut(cyl(32,43)) | cut(box(548,210,39,at=(0,-5,-5)))',
    'guide_stud':'cyl(8,58,segs=24) | add(cyl(12,5,z0=26,segs=6) | bevel(all,.65))',
    'seal_crank':ring(32,15.2,6,.5,40),
    'crank_extension':ring(15,6,68,.65,36),
    'cam_bridge':'box(170,252,42) | bevel(vertical,9,segs=3) | cut(box(150,232,54) | bevel(vertical,6,segs=3)) | cut(cyl(9,280,axis=y,segs=24),at=[(-46,0,17),(46,0,17)])',
    'cam_cap_bearing':'box(54,16,30) | bevel(all,3) | cut(cyl(15.15,24,axis=y,segs=26,at=(0,0,-13))) | cut(cyl(3.4,34,segs=12),at=[(-20,0,0),(20,0,0)])',
    'cam_base_bearing':'box(54,16,21) | bevel(all,2) | cut(cyl(15.15,24,axis=y,segs=26,at=(0,0,10.5)))',
    'cap_screw':'cyl(5,5,segs=6) | bevel(all,.38) | add(cyl(6,1.3,z0=-3.6,segs=20))',
    'case_boss':ring(11.5,5.6,22,.75,24),
    'case_rib_long':'box(8,215,22) | bevel(all,2)',
    'bank_rib':'box(105,6,14) | bevel(all,2)',
    'gallery':'cyl(11.5,237,segs=26) | bevel(all,1.15) | cut(cyl(7,245,segs=24))',
    'gallery_plug':'cyl(8.7,7,segs=6) | bevel(all,.7) | add(cyl(10,1.6,z0=-4.5,segs=20))',
    'filter_mount':'box(70,80,24) | bevel(all,9,segs=3) | cut(cyl(10,30))',
    'filter_brace':'extrude2d([(-49,-10),(26,-10),(30,12),(-20,26),(-49,26)],-21,21,plane="xz") | bevel(all,2)',
    'cover_seal':'box(178,262,2) | bevel(vertical,11,segs=3) | cut(box(163,247,6) | bevel(vertical,10,segs=3))',
    'well_seal':ring(20,12.9,8,.6,28),
    'thread_plug':'cyl(8.3,4,segs=28) | bevel(all,.42) | cut(cyl(4,4,segs=6,z0=0))',
    'head_core':'cyl(15,6,segs=32) | bevel(all,.75) | cut(cyl(12.5,5,z0=.25))',
    'intake_pad':'box(71,83,29) | bevel(all,6,segs=2) | cut(cyl(21,36)) | cut(cyl(4.5,34,segs=16),at=[(-25,29,0),(25,-29,0)])',
    'inlet_seal':ring(25,21,2,.35,32),
    'filter_union':ring(34,9,13,.65,36),
})

import ej_aux_parts
PARTS.update(ej_aux_parts.parts(ring,lathe,holes))

import ej_service_parts
PARTS.update(ej_service_parts.parts(ring,lathe,holes))

import ej_cooling
PARTS.update(ej_cooling.parts(ring,lathe,holes))

import ej_intake
PARTS.update(ej_intake.parts(ring,lathe,holes))

import ej_exhaust
PARTS.update(ej_exhaust.parts(ring,lathe,holes))

import brakes
PARTS.update(brakes.parts(ring,lathe,holes))

def build(names=None):
    cli = shutil.which('sculta') or Path.home()/'src/sculta/target/release/sculta.exe'
    CAD.mkdir(parents=True,exist_ok=True)
    failed = []
    with tempfile.TemporaryDirectory() as temp:
        for name in names or PARTS:
            dest = Path(temp)/(name+'.stl')
            result = subprocess.run([cli,'eval','--strict','--out',dest],
                         input='part = '+PARTS[name]+'\n',text=True,capture_output=True)
            log = result.stdout+result.stderr
            if result.returncode or not all(k in log for k in ('WT=ok','NM=0','B=0')) or 'WARN:' in log:
                print(name,log[:450])
                failed.append(name)
            else:
                (CAD/dest.name).write_bytes(dest.read_bytes())
    print('Verified',len(names or PARTS)-len(failed),'parts. Failed:',failed)
    if failed:
        raise SystemExit(1)


if __name__ == '__main__':
    build(sys.argv[1:])
