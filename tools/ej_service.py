"""Mounting and rotating frames for starter, accessory pulleys and turbo pipes."""
from math import sin, cos, pi, tau, atan2
from ej_mesh import rx, ry, rz, mul
from ej_parts import holes

FACE=rx(pi/2)


def starter(m,parent):
    # Terminal end to rear of car. Retracted pinion points toward the flywheel.
    motor=m.node(parent,'EJ.Module.Starter',(129,274,74.5),FACE)
    rotor=m.node(motor,'EJ.StarterRotor')
    case=m.node(motor,'EJ.Shell.Starter')
    m.part(case,'starter_can','black')
    m.part(case,'starter_rear','casting',(0,0,-58))
    m.part(case,'starter_face','casting',(0,0,51))
    m.part(case,'starter_mount','casting',(0,0,80),rz(-.4))
    m.part(case,'starter_magnet','iron')
    for x,y,_ in holes(4,32):
        m.part(case,'starter_rail','tempered',(x,y,-3))
        m.part(case,'cap_screw','machined',(x,y,-68),rx(pi))
    for s in (-1,1):
        m.part(case,'cap_screw','machined',(44*s*cos(.4),-44*s*sin(.4),90))
    m.part(rotor,'starter_axle','machined',(0,0,14))
    m.part(rotor,'starter_armature','forged',(0,0,5))
    for i in range(18):
        a=tau*i/18
        m.part(rotor,'armature_wire','copper',(23.5*cos(a),23.5*sin(a),5),rz(a))
        for s in (-1,1):
            m.part(rotor,'armature_end','copper',(0,0,5),mul(rz(a),rx(pi if s<0 else 0)))
    m.part(rotor,'commutator','tempered',(0,0,-44))
    for x,y,_ in holes(18,15):
        m.part(rotor,'contact_bar','bronze',(x,y,-44),rz(atan2(y,x)))
    for i in range(4):
        cage=m.node(motor,'Brush holder',(0,0,-44),rz(tau*i/4))
        m.part(cage,'brush','black',(21.2,0,0))
        m.part(cage,'brush_cage','nickel',(24,0,0))
        m.part(cage,'brush_wire','copper',(26,0,0))
    gear=m.node(rotor,'EJ.Bendix',(0,0,90))
    m.part(gear,'bendix','forged')
    m.part(gear,'starter_gear','machined',(0,0,20))
    m.part(gear,'starter_axle','tempered',(0,0,22),scale=(.99,.99,.1))
    m.part(case,'solenoid','tempered',(0,64,5))
    m.part(motor,'solenoid_coil','copper',(0,64,5))
    m.part(case,'solenoid_cap','seal',(0,64,-38.5))
    for x in (-12,12):
        m.part(motor,'stud_terminal','copper',(x,64,-50))
        m.part(motor,'terminal_nut','nickel',(x,64,-59))
    m.part(motor,'lead','copper',(-2,64,-62))
    m.part(motor,'plunger','polished',(0,64,8))
    m.part(motor,'shift_arm','forged',(0,35,63),rx(-.24))
    m.part(case,'bracket','casting',(0,53,51))


def accessory_drive(m,parent):
    # Radii match the belt path generated in engine.py, after the 0.9 scale.
    drive=m.node(parent,'EJ.Dressing.Drive')
    specs=[('Crank',0,0,80.1),('Pump',-140.4,165.6,46.8),
           ('Alternator',31.5,199.8,37.8),('AC',189,147.6,57.6)]
    for name,x,z,r in specs:
        group=m.node(drive,'EJ.Pulley.'+name,(x,-294.75,z),FACE)
        size=r/37
        m.part(group,'pulley','tempered',(0,0,0),scale=(size,size,1.35))
        m.part(group,'pulley_shaft','machined',(0,0,-7),scale=(size,size,1.16))
        m.part(group,'pulley_nut','nickel',(0,0,25),scale=(1.03,1.03,1))
        for j in range(12):
            m.part(group,'pulley_ridge','black',(0,0,-19.8+j*3.6),scale=(size,size,1))
        if name=='Crank':
            m.part(group,'damper','black',(0,0,-1),scale=(1,1,.92))
            m.part(group,'damper_insert','seal',(0,0,-6))
            m.part(group,'crank_extension','machined',(0,0,-50))
        elif name=='Alternator':
            m.part(group,'alt_bearing','machined',(0,0,-27))


def turbo_detail(m,shell):
    # Local +X is up on the installed car. Cast inlet and return flanges.
    for s in (-1,1):
        orient=ry(s*pi/2)
        m.part(shell,'volute_outlet','casting' if s>0 else 'iron',(s*20,-53*s,s*45),orient)
        if s>0:
            m.part(shell,'volute_outlet','casting',(s*58,-53*s,s*45),orient)
            m.part(shell,'outlet','casting',(80,-53,45),orient)
        else:
            m.part(shell,'volute_outlet','iron',(-57,53,-45),orient)
            m.part(shell,'turbo_flange','iron',(-77,53,-45),orient)
            for x in (-26,26):
                for y in (-19,19):
                    m.part(shell,'turbo_stud','nickel',(-79,53+y,-45+x),orient)
        m.part(shell,'compressor_girdle','tempered',(0,0,s*32))
        for x,y,_ in holes(8,54.5):
            m.part(shell,'starter_rail','machined',(x,y,32*s),scale=(.9,.9,.13))
    m.part(shell,'waste_lever','machined',(49,54,-101))
    m.part(shell,'cap_screw','nickel',(49,38,-107),rx(pi))
    m.part(shell,'turbo_gasket','copper',(0,0,-89))
    m.part(shell,'rib_clamp','machined',(0,0,74))
