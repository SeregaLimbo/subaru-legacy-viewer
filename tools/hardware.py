"""Reusable Sculta solids in donor units. Rebuild once with py tools/hardware.py."""
from math import sin, cos
from pathlib import Path
from functools import lru_cache
import shutil
import struct
import subprocess

CAD = Path(__file__).with_name('cad')
def connector(pins):
    sockets = ','.join(f'({.45*(i-(pins-1)/2)},-1.06,0)' for i in range(pins))
    return ('box(1.8,2.4,1.35) | bevel(all,.15,segs=3) '
            '| cut(box(1.48,1.5,1.03,at=(0,.8,0))) '
            f'| cut(box(.30,.58,.52),at=[{sockets}])')


PARTS = {
    'gear_arm':'extrude2d(fillet2d([(0,0,45),(354,36,32),(37,315,41)],segs=6),-16,16) | cut(extrude2d(fillet2d([(63,58,18),(218,75,15),(76,190,20)],segs=5),-25,25)) | cut(cyl(16,54,segs=24),at=[(48,49,0),(276,56,0),(65,232,0)])',
    'gear_flange':'cyl(55,12,segs=40) | bevel(all,1.3) | cut(cyl(24,22,segs=28)) | cut(cyl(5.5,26,segs=16),at=[(30,30,0),(30,-30,0),(-30,-30,0),(-30,30,0)])',
    'gear_bush':'revolve([(9,-25),(26,-25),(29,-22),(29,22),(26,25),(9,25),(9,-25)],segs=32)',
    'gear_brace':'box(460,72,25) | bevel(all,9,segs=3) | cut(box(102,34,41) | bevel(vertical,14),at=[(-112,0,0),(112,0,0)]) | cut(cyl(7,40,segs=20),at=[(-201,0,0),(201,0,0)])',
    'gear_coupler':'box(120,74,12) | bevel(vertical,23) | cut(cyl(31,20,segs=36)) | cut(cyl(5.5,22,segs=16),at=[(-46,0,0),(46,0,0)])',
    'gear_saddle':'box(106,45,11) | bevel(vertical,8) | add(box(41,45,64,at=(0,0,27)) | bevel(all,4)) | cut(cyl(7,24,segs=14),at=[(-38,0,0),(38,0,0)]) | cut(cyl(11,70) | rot(90,0,0) | move(0,0,40))',
    'gear_hanger':'box(50,88,21) | bevel(vertical,21) | cut(cyl(8,40,segs=20),at=[(0,-21,0),(0,21,0)])',
    'gear_plug':'cyl(15,9,segs=28) | bevel(all,1) | cut(box(14,14,9,at=(0,0,4)))',
    'boot_arm':'box(163,24,7) | bevel(vertical,10) | cut(cyl(5,14,segs=18),at=[(-70,0,0),(70,0,0)]) | cut(box(87,10,12) | bevel(vertical,4))',
    'boot_base':'box(122,76,8) | bevel(vertical,11) | cut(cyl(5,14,segs=16),at=[(-46,24,0),(46,24,0),(-46,-24,0),(46,-24,0)])',
    'boot_eye':'revolve([(14,-6),(20,-6),(22,-4),(22,4),(20,6),(14,6),(13,5),(13,-5),(14,-6)],segs=36) | add(box(74,16,12,at=(55,0,0)) | bevel(all,3))',
    'boot_disc':'cyl(158,7,segs=96) | cut(cyl(31,20,segs=48)) | cut([cyl(8,20,segs=18,at=(55,0,0)) | rot(0,0,i*72) for i in range(5)]) | cut([cyl(18,20,segs=20,at=(119,0,0)) | rot(0,0,i*30) for i in range(12)])',
    'boot_bracket':'box(106,46,5) | bevel(vertical,9) | cut(cyl(5,14,segs=16),at=[(-38,0,0),(38,0,0)]) | cut(box(40,23,10) | bevel(vertical,7))',
    'door_leaf':'box(42,72,6) | bevel(vertical,5) | cut(cyl(4.6,12,segs=16),at=[(0,-23,0),(0,23,0)])',
    'door_lock':'box(46,78,4) | bevel(vertical,6) | cut(box(35,19,10,at=(-9,0,0)) | bevel(vertical,4)) | cut(cyl(3.2,9,segs=16),at=[(-10,-25,0),(-10,25,0),(14,0,0)])',
    'door_pin':'revolve([(0,-32),(6,-32),(6,29),(9,29),(9,32),(8,33),(0,33)],segs=24)',
    'switch_key':'box(22,13,8) | bevel(all,1.8,segs=3)',
    'head_unit':'box(200,100,24) | bevel(all,7,segs=3)',
    'knurled_dial':'revolve([(0,-7),(15,-7),(16,-6),(16,5),(15,6),(13,6),(12,5),(0,5)],segs=48)',
    'belt_tongue':'box(39,44,3) | bevel(vertical,4) | cut(box(30,8,7,at=(0,12,0)) | bevel(vertical,2)) | cut(box(11,10,7,at=(0,-10,0)))',
    'seat_buckle':'box(46,27,64) | bevel(all,6,segs=3) | cut(box(35,5,19,at=(0,5,30)))',
    'pedal_plate':'box(62,11,70) | bevel(all,4.6,segs=2)',
    'spring_band': 'revolve([(.997,-.5),(1.052,-.5),(1.06,-.46),(1.06,.46),(1.052,.5),(.997,.5),(.997,-.5)],segs=32) | cut(box(.15,1,1.3,at=(0,1.1,0))) | add(box(.07,.38,.43,at=(.107,1.19,.25))) | add(box(.07,.38,.43,at=(-.107,1.19,-.25)))',
    'cable_eye': 'cyl(8,2,segs=24) | add(box(7,14,2,at=(0,11,0))) | cut(cyl(4.2,4,segs=20))',
    'solenoid_body': 'cyl(13,28,segs=32) | bevel(all,1.05) | add(cyl(14,3,segs=32,z0=8)) | add(cyl(14,3,segs=32,z0=-11))',
    'strap': 'box(14,38,3) | bevel(vertical,3) | cut(cyl(3.4,6,segs=18),at=[(0,-12,0),(0,12,0)])',
    'bolt': 'cyl(1,.77,segs=6,z0=.11) | bevel(all,.075,segs=2) | add(cyl(1.13,.19,segs=24,z0=0)) | cut(cyl(.61,.2,segs=20,z0=.815))',
    'washer': 'revolve([(.52,-.22),(1.24,-.22),(1.29,-.17),(1.29,-.05),(1.24,0),(.52,0),(.52,-.22)],segs=24)',
    'nut': 'cyl(1,.94,segs=6,z0=0) | bevel(all,.075,segs=2) | cut(cyl(.53,2))',
    'plug': connector(3),
    'injector': connector(2),
    'screw': 'cyl(1,1,segs=6) | bevel(all,.07,segs=2) | cut(box(2.2,.23,.42,at=(0,0,.4)))',
    'clamp': 'revolve([(1,-.5),(1.035,-.5),(1.043,-.45),(1.043,.45),(1.035,.5),(1,.5),(1,-.5)],segs=48) | cut([box(.16,.047,.16) | move(0,0,1.02) | rot(27.5+i*6.59,0,0) | rot(0,-90,0) | scale(1,1,3.85) for i in range(8)])',
}


def build():
    cli = shutil.which('sculta') or Path.home()/'src/sculta/target/release/sculta.exe'
    CAD.mkdir(exist_ok=True)
    for name, recipe in PARTS.items():
        subprocess.run([cli, 'eval', '--strict', '--out', CAD/(name+'.stl')],
                       input=f'{name} = {recipe}\n', text=True, check=True)


@lru_cache(None)
def faces(name):
    raw = (CAD/(name+'.stl')).read_bytes()
    count, = struct.unpack_from('<I', raw, 80)
    assert len(raw) == 84 + 50*count and count > 0
    return tuple((f[:3], f[3:6], f[6:]) for f in struct.iter_unpack('<12x9f2x', raw[84:]))


def fit(triangle, material, name, center, size, angle=0, axis=2):
    """Scale and orient the local +Z axis along X, Y or Z without reflection."""
    c, s = cos(angle), sin(angle)
    def point(p):
        x,y,z = (v*k for v,k in zip(p,size))
        x,y = c*x-s*y, s*x+c*y
        q = ((z,y,-x),(x,z,-y),(x,y,z))[axis]
        return tuple(v+k for v,k in zip(center,q))
    for a,b,d in faces(name):
        triangle(material,point(a),point(b),point(d))


if __name__ == '__main__':
    build()
