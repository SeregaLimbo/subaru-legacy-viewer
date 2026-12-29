"""Independently articulated cam timing, case details and manual clutch."""
from math import cos, sin, tau, pi
from ej_mesh import rx, ry, rz, mul
from ej_parts import holes

FACE=rx(pi/2)


def clutch(m,wheel):
    clutch=m.node(wheel,'EJ.Clutch',(0,0,14.7))
    m.part(clutch,'friction_disc','tempered')
    for s in (-1,1):
        m.part(clutch,'damper_plate','forged',(0,0,s*7.9))
    m.part(clutch,'clutch_hub','machined')
    m.part(clutch,'output_shaft','tempered',(0,0,-12))
    for j in range(24):
        a=j*tau/24
        section=m.node(clutch,'Friction sector',rot=rz(a))
        m.part(section,'spline','machined',(12.4,0,2))
        m.part(section,'rivet','bronze',(99,0,0))
        for s in (-1,1):
            m.part(section,'friction_pad','friction',(0,0,s*3.1))
    for j in range(6):
        pack=m.node(clutch,'Damper window',rot=rz(tau*j/6))
        m.part(pack,'damper_spring','red' if j%2 else 'gold',(45,-14.28,0),rx(-pi/2))
    clutch=m.node(clutch,'EJ.Shell.Pressure')
    m.part(clutch,'pressure_plate','machined',(0,0,10.7))
    m.part(clutch,'pressure_cover','forged',(0,0,13))
    for i in range(18):
        m.part(clutch,'diaphragm','tempered',(0,0,46.6),rz(tau*i/18))
    m.part(clutch,'throwout','machined',(0,0,51))
    for x,y,_ in holes(8,121):
        m.part(clutch,'cover_bolt','machined',(x,y,4.7))


def gear(m,parent,count,radius):
    for i in range(count):
        a=tau*i/count
        m.part(parent,'gear_tooth','forged',(radius*cos(a),radius*sin(a),0),rz(a))


def cam_drive(m,cam,center):
    # Both banks are staggered. Their sprockets share one belt plane.
    front=-193-center
    drive=m.node(cam,'EJ.Timing.Cam',(0,front,0),FACE)
    length=-front-127
    m.part(drive,'cam_drive','machined',(0,0,-length/2),scale=(1,1,length/50))
    m.part(drive,'cam_gear','tempered')
    gear(m,drive,48,43.4)
    m.part(drive,'cam_hub','forged',(0,0,14))
    m.part(drive,'cam_cap','machined',(0,0,19))
    m.part(drive,'cover_bolt','nickel',(0,0,25.5))
    for x,y,_ in holes(6,16):
        m.part(drive,'cap_screw','machined',(x,y,21.1))
    m.part(drive,'spline','gold',(0,39.6,10.9),scale=(1,3,.04))


def timing(m,parent,shaft):
    crank=m.node(shaft,'EJ.Timing.Crank',(0,-193,0),FACE)
    m.part(crank,'crank_extension','machined',(0,0,34))
    m.part(crank,'crank_gear','forged')
    gear(m,crank,24,20.85)
    m.part(crank,'cover_bolt','machined',(0,0,68))
    drive=m.node(parent,'EJ.Timing.Drive',(0,-193,0),FACE)
    m.part(drive,'timing_belt','seal')
    for s in (-1,1):
        roller=m.node(drive,'EJ.Idler.'+str(s),(s*74,15,0))
        m.part(roller,'belt_guide','black')
        m.part(roller,'bearing_race','machined',(0,0,12.6))
        m.part(drive,'guide_stud','nickel',(s*74,15,-13))
        m.part(drive,'filter_union','casting',(s*74,15,-24),scale=(.75,.75,1.7))
    m.part(drive,'tensioner','casting',(-74,-57,-30),rx(pi/2))
    m.part(drive,'tensioner_rod','polished',(-74,-9,-30),rx(-pi/2))
    # Front cover over the belt. Removable during timing inspection.
    guard=m.node(parent,'EJ.Lid.Timing',(0,-205,0),FACE)
    m.part(guard,'timing_arch','black')
    m.part(guard,'seal_crank','seal',(0,0,17))
    for s in (-1,1):
        m.part(guard,'cam_shield','black',(s*318,0,0))
        for z in (-48,48):
            m.part(guard,'timing_cap','tempered',(s*318,z,22))
        for x,z in [(356,-88),(356,88),(280,-88),(280,88),(275,0),(360,0)]:
            m.part(guard,'cover_bolt','machined',(s*x,z,22))
        for x,z in [(45,86),(46,-21),(152,85),(163,-28),(239,85),(243,-54)]:
            m.part(guard,'cover_bolt','machined',(s*x,z,20))
        for i in range(3):
            m.part(guard,'cover_rib','black',(s*153,44+12*i,20),rz(pi/2))


def case_detail(m,case,bank,lid,side):
    m.part(bank,'cam_bridge','casting',(0,0,280))
    m.part(bank,'cover_seal','seal',(0,0,307))
    for y in (-57,57):
        m.part(lid,'well_seal','seal',(0,y,370.5))
        m.part(bank,'intake_pad','casting',(-side*93,y,228),ry(-side*pi/2))
        m.part(bank,'inlet_seal','tempered',(-side*108,y,228),ry(-side*pi/2))
    axis_x=210+112.1*cos(16*tau/360)
    axis_z=17+112.1*sin(16*tau/360)
    for sign in (-1,1):
        x=sign*axis_z
        for y in (-104,0,104):
            m.part(bank,'cam_base_bearing','casting',(x,y,axis_x-10.5))
            m.part(bank,'cam_cap_bearing','casting',(x,y,axis_x+13))
            for offset in (-20,20):
                m.part(bank,'cap_screw','machined',(x+offset,y,axis_x+31.7))
        m.part(bank,'gallery','casting',(sign*68,0,173),rx(-pi/2))
        m.part(bank,'case_rib_long','casting',(sign*70,0,108))
        for y in (-102,-57,-12,12,57,102):
            m.part(bank,'bank_rib','casting',(sign*73,y,139),ry(pi/2))
        for y in (-117,117):
            m.part(bank,'gallery_plug','nickel',(sign*68,y*1.05,173),rx(-pi/2 if y>0 else pi/2))
        for y in (-105,0,105):
            m.part(bank,'case_boss','casting',(sign*73,y,91))
            m.part(bank,'cap_screw','machined',(sign*73,y,105.6))
        for x in (-34,34):
            m.part(bank,'head_core','machined',(x,sign*124,224),rx(-sign*pi/2))
        for z in (102,146,180):
            m.part(bank,'thread_plug','tempered',(0,sign*125,z),rx(-sign*pi/2))
    for x in (-71,71):
        for y in (-84,-30,30,84):
            m.part(bank,'case_boss','casting',(x,y,295))
            m.part(bank,'cover_bolt','machined',(x,y,307))
    for y in (-96,0,96):
        m.part(case,'head_core','machined',(side*50,y,94))
    if side==1:
        m.part(case,'filter_mount','casting',(150,-90,-69))
        m.part(case,'filter_brace','casting',(144,-90,-61))
        m.part(case,'filter_union','machined',(150,-90,-83))
