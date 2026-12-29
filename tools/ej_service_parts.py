"""Parametric hardware for service assemblies. All distances in millimetres."""
from math import tau, cos, sin


def parts(ring,lathe,holes):
    return {
        # Keep the shaft, reduction drive, overrunning clutch, pinion and
        # terminal stack individually replaceable.
        'starter_can':lathe([(34,-51),(39,-51),(40,-49),(40,49),(39,51),(34,51)],48),
        'starter_rear':lathe([(8,-7),(18,-7),(22,-4),(37,-4),(40,0),(40,7),(8,7)],40)
                       +f' | cut(cyl(2.8,20,segs=12),at={holes(4,32)})',
        'starter_magnet':ring(33.8,28,66,.5,40),
        'starter_armature':ring(26.9,7.1,63,.5,48)
                  +' | cut([box(9,3.8,72) | move(24,0,0) | rot(0,0,i*20) for i in range(18)])',
        'armature_wire':'box(6.6,3.3,70) | bevel(all,.85,segs=2)',
        'armature_end':'tube([(23,0,30),(23,0,34),(21,1,37),(18,3,40),(15,5,41),(12,10,40),(10,13,38),(9,17,33),(9,18,30)],r=1.6,segs=8)',
        'starter_axle':'cyl(7,160,segs=28) | bevel(all,.6)',
        'commutator':ring(14,7,18,.4,32),
        'contact_bar':'box(2.4,4.6,17.4) | bevel(all,.25)',
        'brush':'box(9.8,10,13) | bevel(all,.6)',
        'brush_cage':'box(15,13,16) | bevel(all,.65) | cut(box(18,10.4,13.4))',
        'brush_wire':'tube([(0,0,0),(5,0,0),(8,1,0),(9,4,0),(9,8,2),(7,10,5),(5,10,10)],r=1.5,segs=8)',
        'starter_face':lathe([(8,0),(40,0),(40,8),(36,12),(33,14),(33,35),(28,41),(24,48),(17,48),(17,12),(8,12)],44),
        'starter_mount':'box(112,42,12) | bevel(vertical,18,segs=4) | cut(cyl(29,22)) | cut(cyl(5.5,23,segs=20),at=[(44,0,0),(-44,0,0)])',
        'bendix':lathe([(7,-27),(15,-27),(15,-24),(13,-24),(13,-17),(16,-17),(16,7),(14,10),(10,12),(10,27),(7,27)],32),
        'starter_gear':'gear(10,module=2.65,h=13,bore=7.1)',
        'solenoid':lathe([(9,-36),(23,-36),(25,-34),(25,32),(24,34),(22,35),(9,35)],36),
        'solenoid_coil':ring(22,10,60,.75,36),
        'solenoid_cap':'cyl(24,15,segs=32) | bevel(all,2,segs=2) | cut(cyl(4.6,20),at=[(-12,0,0),(12,0,0)])',
        'plunger':'cyl(8.7,99,segs=28) | bevel(all,.65)',
        'shift_arm':'box(11,63,8) | bevel(all,2) | cut(cyl(4,16,axis=x,at=(0,0,0)))',
        'starter_rail':'cyl(2.4,118,segs=12)',
        'terminal_nut':'cyl(7.5,6,segs=6) | bevel(all,.5) | cut(cyl(4.6,11,segs=16))',
        'lead':'tube([(-10,0,0),(-10,0,-12),(-10,-5,-18),(-10,-20,-22),(-10,-33,-20),(-10,-38,-15),(-10,-40,0)],r=3,segs=12)',
        # Alternator, pump and compressor pulleys use circumferential grooves.
        'pulley':lathe([(10,-19),(34,-19),(37,-18),(37,-15),(35,-14),(35,14),
                        (37,15),(37,18),(36,19),(30,19),(29,18),(29,13),(10,13)],48)
                   +f' | cut(cyl(4.6,48,segs=18),at={holes(6,21)})',
        'pulley_ridge':ring(36.8,34.8,1.3,.21,40),
        'pulley_nut':'cyl(15,11,segs=6) | bevel(all,.9) | cut(cyl(7,15,segs=18))',
        'pulley_shaft':'cyl(9.8,68,segs=24) | bevel(all,.75)',
        'damper':ring(79.9,44,56,.9,64),
        'damper_insert':ring(43.8,35,41,.65,48),
        'outlet':lathe([(12,-22),(15,-22),(17,-19),(19,6),(19,16),(21,17),(21,20),(20,21),(16,21),(16,8)],32),
        'waste_lever':'box(13,49,7) | bevel(all,1.35) | cut(cyl(4,14,segs=16),at=[(0,-16,0),(0,16,0)])',
        'turbo_stud':'cyl(3.9,14,segs=16) | add(cyl(6,4,segs=6,z0=6) | bevel(all,.35))',
        'turbo_flange':'box(66,52,10) | bevel(vertical,8,segs=3) | cut(box(41,32,14) | bevel(vertical,6,segs=2)) | cut(cyl(3.6,16,segs=12),at=[(-26,-19,0),(-26,19,0),(26,-19,0),(26,19,0)])',
        'volute_outlet':'pipe(18,14,43,segs=32)',
        'turbo_gasket':ring(39,30,1.45,.2,40),
        'bracket':'box(21,62,7) | bevel(vertical,6,segs=2) | cut(cyl(4,12,segs=16),at=[(0,-21,0),(0,21,0)])',
        'rib_clamp':ring(36.7,34.2,6,.45,40),
        'alt_rectifier_cover':'cyl(19,5,segs=28) | bevel(all,.7)',
        'cam_oil_port':'cyl(7,22,segs=18) | add(cyl(9,4,segs=6,z0=10)) | cut(cyl(3.3,30))',
        'compressor_girdle':ring(58,51,5,.65,48)+f' | cut(cyl(2.2,12,segs=12),at={holes(8,54.5)})',
        'radiator_cap':lathe([(0,0),(19,0),(19,3),(22,4),(22,8),(20,10),(0,10)],32),
    }
