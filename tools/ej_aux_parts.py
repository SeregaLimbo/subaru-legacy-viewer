"""Peripheral solids, mm. Rotors and impellers spin about local Z."""
from math import sin, cos, tau


def stator_cover():
    return ('revolve([(17,0),(60,0),(66,-5),(66,-32),(70,-32),(70,-4),(63,4),(27,4),(23,11),(17,11),(17,0)],segs=64)'
            ' | cut([box(9,8,19) | move(68,0,-18) | rot(0,0,i*15) for i in range(24)])'
            ' | cut([box(27,8,14) | move(44,0,2) | rot(0,0,i*20+5) for i in range(18)])')


def blower():
    return ('extrude2d([(10,-2),(14,-3),(22,-1),(32,5),(36,12),(35,13),(31,6),(22,1),(14,-1)],0,16)'
            ' | cut(box(55,40,16) | rot(0,22,0) | move(25,0,19))')


def volute():
    # A progressively expanding scroll around the rotor.
    points=[]
    for i in range(50):
        t=tau*(-1.15+.90*i/49)
        r=43+10*i/49
        points.append((round(r*cos(t),4),round(r*sin(t),4),0))
    return f'tube({points},r=15,segs=18)'


def parts(ring,lathe,holes):
    return {
        'alternator_face':stator_cover(),
        'alternator_band':ring(69,57,38,.85,48),
        'alternator_core':ring(57,42,38,.6,48),
        'stator_loop':'box(10,21,62) | bevel(all,4,segs=3) | cut(box(16,12,52) | bevel(all,3,segs=2))',
        'coil_wrap':'box(9,17,60) | bevel(all,4,segs=2) | cut(box(15,13,56) | bevel(all,3,segs=2))',
        'field_winding':ring(33,14,32,1,44),
        'rotor_pole':'extrude2d([(-10,-19),(10,-19),(5,13),(2,16),(-2,16),(-5,13)],32,40,plane="yz") | bevel(all,.8)',
        'rotor_plate':ring(38,10,5,.65,36),
        'alt_spindle':'cyl(9.9,156,segs=28) | bevel(all,.85)',
        'alt_bearing':ring(17,10,11,.5,28),
        'collector_ring':ring(13,10,6,.45,24),
        'alt_fan':ring(47,10,2,.25,40),
        'cooling_vane':'box(21,2.1,10) | bevel(all,.65)',
        'rectifier':ring(53,21,12,.8,40)+f' | cut(cyl(5,16,segs=16),at={holes(12,40)})',
        'diode':lathe([(0,-7),(4.9,-7),(4.9,4),(6,4),(6,7),(2,7),(2,11),(0,11)],20),
        'alt_ear':'box(34,28,21) | bevel(vertical,9,segs=3) | cut(cyl(5.3,25,segs=20,at=(6,0,0)))',
        'rear_vent':ring(61,14,6,1,48)+' | cut([box(23,6,10) | move(42,0,0) | rot(0,0,i*15) for i in range(24)])',
        'stud_terminal':'cyl(4.5,26,segs=16) | add(cyl(8,6,segs=6) | bevel(all,.4))',
        'adjuster':'box(115,22,12) | bevel(vertical,8,segs=3) | cut(box(82,9,16) | bevel(vertical,4,segs=3))',
        'mount_leg':'extrude2d([(-23,-58),(22,-58),(16,47),(8,58),(-8,58),(-16,47)],-8,8) | bevel(all,3) | cut(cyl(6,21,at=(0,43,0)))',
        'volute':volute(),
        'compressor_inlet':lathe([(31,-13),(41,-13),(45,-8),(46,3),(44,9),(36,14),(34,21),
                                  (34,30),(36,31),(36,34),(35,35),(30,35),(29,33),(29,13),(31,9)],48),
        'impeller_hub':lathe([(0,0),(36,0),(36,2),(21,4),(14,7),(10,13),(8,21),(5,24),(0,24)],40),
        'impeller_blade':blower(),
        'chra':lathe([(5,-29),(31,-29),(32,-26),(32,-22),(24,-20),(24,-13),(28,-10),
                      (28,9),(24,12),(24,18),(33,22),(33,27),(5,27)],40),
        'chra_band':ring(35,25,5,.55,36),
        'chra_spindle':'cyl(4.95,114,segs=20) | bevel(all,.4)',
        'journal_bush':ring(9,5,11,.3,24),
        'exhaust_flange':ring(49,31,9,.65,44)+f' | cut(cyl(4,14,segs=14),at={holes(5,41)})',
        'turbo_backplate':ring(56,5.1,5,.65,40),
        'waste_can':lathe([(0,-30),(20,-30),(23,-26),(23,-7),(26,-6),(26,-3),(23,-2),
                           (23,17),(20,21),(10,23),(8,28),(0,28)],32),
        'actuator_stem':'cyl(3.2,88,segs=18)',
        'clevis':'box(12,10,29) | bevel(all,1) | cut(cyl(3.8,20,axis=x,at=(0,0,7)))',
        'banjo':ring(11,5.8,12,.7,24),
        'oil_feed':'tube([(0,0,0),(20,0,0),(27,0,-3),(31,0,-10),(31,0,-42),(30,5,-55),(23,12,-62),(5,21,-72)],r=4,segs=12)',
        'turbo_clamp':ring(47,44,8,.6,48),
        'hub_nut':'cyl(7,6,segs=6) | bevel(all,.55) | cut(cyl(3,10,segs=16))',
    }
