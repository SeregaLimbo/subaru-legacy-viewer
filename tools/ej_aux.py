"""Peripheral assemblies, modelled about their shafts in millimetres."""
from math import cos, sin, tau, pi
from ej_mesh import rx, ry, rz, mul
from ej_parts import holes
from ej_service import turbo_detail, starter, accessory_drive

ALT_CENTER=(31.5,-205.2,199.8)
TURBO_CENTER=(-226,276.3,198.0)


def alternator(m,assembly):
    # The local shaft is +Z. Positive Z faces the front of the car.
    rotor=m.node(assembly,'EJ.AltRotor')
    case=m.node(assembly,'EJ.Shell.Alternator')
    m.part(rotor,'alt_spindle','polished',(0,0,9))
    m.part(rotor,'field_winding','copper')
    for s in (-1,1):
        m.part(rotor,'rotor_plate','forged',(0,0,s*18.5))
        m.part(rotor,'alt_fan','machined',(0,0,s*24))
        for j in range(6):
            a=tau*j/6+(tau/12 if s==1 else 0)
            m.part(rotor,'rotor_pole','tempered',rot=mul(rz(a),rx(pi if s==1 else 0)))
        for j in range(11):
            a=tau*j/11
            m.part(rotor,'cooling_vane','machined',(31*cos(a),31*sin(a),s*30),rz(a+.45))
        m.part(assembly,'alt_bearing','tempered',(0,0,55*s))
        m.part(case,'alternator_face','casting',(0,0,51*s),rx(pi if s==-1 else 0))
        for j in range(3):
            a=tau*j/3+.7
            m.part(case,'alt_ear','casting',(74*cos(a),74*sin(a),s*40),rz(a))
            m.part(case,'cap_screw','machined',(80*cos(a),80*sin(a),s*54),rx(pi if s<0 else 0))
    m.part(case,'alternator_band','forged')
    m.part(assembly,'alternator_core','iron')
    for j in range(18):
        a=tau*j/18
        m.part(assembly,'stator_loop','copper',(52*cos(a),52*sin(a),0),rz(a))
        m.part(assembly,'coil_wrap','bronze',(52*cos(a),52*sin(a),0),rz(a))
    for z in (-52,-60):
        m.part(rotor,'collector_ring','bronze',(0,0,z))
    m.part(assembly,'rectifier','tempered',(0,0,-59))
    for x,y,_ in holes(12,40):
        m.part(assembly,'diode','nickel',(x,y,-59),rx(pi))
    m.part(case,'rear_vent','black',(0,0,-71))
    m.part(assembly,'stud_terminal','copper',(39,33,-75))
    m.part(case,'adjuster','machined',(7,77,43),rz(.18))
    m.part(case,'mount_leg','casting',(-43,-73,0),rz(-.28))


def turbo(m,assembly):
    # Positive axial direction points to the compressor inlet.
    core=m.node(assembly,'Turbo | bearing cartridge')
    rotor=m.node(assembly,'EJ.TurboRotor')
    shell=m.node(assembly,'EJ.Shell.Turbo')
    m.part(core,'chra','iron')
    m.part(rotor,'chra_spindle','polished')
    for s in (-1,1):
        hot=s<0
        side='Hot' if hot else 'Cold'
        m.part(core,'journal_bush','bronze',(0,0,13*s))
        m.part(core,'chra_band','tempered',(0,0,s*24))
        m.part(shell,'turbo_backplate','iron' if hot else 'machined',(0,0,s*30))
        m.part(shell,'volute','iron' if hot else 'casting',(0,0,s*45),rz(pi if hot else 0))
        orient=ry(pi if hot else 0)
        impeller=m.node(rotor,side+' wheel',(0,0,33*s),orient)
        m.part(impeller,'impeller_hub','nickel' if hot else 'machined')
        for j in range(11 if hot else 12):
            a=tau*j/(11 if hot else 12)
            short=(j%2 and not hot)
            m.part(impeller,'impeller_blade','nickel' if hot else 'polished',
                   (0,0,2.4),rz(a),(1,1,.6 if short else 1))
        m.part(impeller,'hub_nut','tempered',(0,0,26))
        m.part(shell,'compressor_inlet','iron' if hot else 'casting',(0,0,s*49),orient)
        m.part(shell,'turbo_clamp','machined',(0,0,s*55))
    m.part(shell,'exhaust_flange','iron',(0,0,-84))
    for x,y,_ in holes(5,41):
        m.part(shell,'cap_screw','nickel',(x,y,-92),rx(pi))
    for y in (-1,1):
        m.part(core,'banjo','bronze',(0,29*y,0),rx(pi/2))
        m.part(core,'cover_bolt','machined',(0,36*y,0),rx(-y*pi/2))
    m.part(core,'oil_feed','bronze',(0,30,0),ry(.4))
    turbo_detail(m,shell)
    m.part(shell,'waste_can','nickel',(49,70,21))
    m.part(shell,'actuator_stem','machined',(49,70,-53))
    m.part(shell,'clevis','forged',(49,70,-98),rx(pi))
    m.part(shell,'mount_leg','tempered',(49,43,0),scale=(.54,.6,.65))


def auxiliary(m,parent):
    alt=m.node(parent,'EJ.Module.Alternator',ALT_CENTER,rx(pi/2))
    alternator(m,alt)
    turbo_node=m.node(parent,'EJ.Module.Turbo',TURBO_CENTER,ry(-pi/2))
    turbo(m,turbo_node)
    starter(m,parent)
    accessory_drive(m,parent)
