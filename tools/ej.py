"""BL5 EJ visual assembly. Donor axes: nose -Y, crank along Y, +Z up."""
from math import cos, sin, sqrt, atan2, radians, pi, tau
from ej_mesh import Model, rx, ry, rz, mul
from ej_parts import ROOT, STUDS, holes
from ej_drive import timing, cam_drive, case_detail, clutch
from ej_exhaust import oil_filter, exhaust

RADIUS=37.5
ROD=130.5
Y_AXIS=rx(-pi/2)
# Side, journal Y, crankpin offset, firing TDC in a 720 degree cycle.
CYLINDERS=[(-1,-85.5,pi,0),(1,-28.5,0,2*pi),(-1,28.5,0,pi),(1,85.5,pi,3*pi)]
TILT=radians(16)
CAM_DISTANCE=112.1


def slider(side,angle):
    x=RADIUS*cos(angle)
    z=-RADIUS*sin(angle)
    reach=side*sqrt(ROD**2-z*z)
    return x,z,x+reach,atan2(z,reach)


def crank(m,parent):
    shaft=m.node(parent,'EJ.Crank')
    for y in (-114,-57,0,57,114):
        m.part(shaft,'journal','polished',(0,y,0))
        m.part(parent,'main_bearing','bronze',(0,y,0),Y_AXIS)
    for i,(_,y,phase,_) in enumerate(CYLINDERS,1):
        throw=m.node(shaft,f'Throw {i}',(0,y,0),ry(phase))
        m.part(throw,'crank_pin','polished',(RADIUS,0,0))
        for s in (-1,1):
            m.part(throw,'web','forged',(0,s*15.25,0),Y_AXIS)
    m.part(shaft,'snout','machined',(0,-153,0),Y_AXIS)
    m.part(shaft,'rear_flange','forged',(0,130,0),Y_AXIS)
    return shaft


def reciprocating(m,parent,i,side,y,phase):
    cx,cz,x,a=slider(side,phase)
    group=m.node(parent,f'Cylinder {i}')
    rod=m.node(group,f'EJ.Rod.{i}',(cx,y,cz),ry(a))
    # +Z in the rod prototype points along the crank.
    axis=m.node(rod,'I beam',rot=Y_AXIS)
    m.part(axis,'rod_big','forged')
    m.part(axis,'rod_shell','machined')
    m.part(axis,'rod_eye','forged',(ROD,0,0))
    m.part(axis,'rod_bush','bronze',(ROD,0,0))
    m.part(axis,'rod_beam','forged')
    for s in (-1,1):
        m.part(axis,'rod_flange','machined',rot=rx(pi if s<0 else 0))
        m.part(axis,'rod_cap','forged',(0,s*31,0))
        m.part(axis,'rod_bolt','tempered',(-11,s*31,0),ry(-pi/2))
    piston=m.node(group,f'EJ.Piston.{i}',(x,y,0),ry(side*pi/2))
    m.part(piston,'piston','casting')
    m.part(piston,'wrist_pin','polished',rot=Y_AXIS)
    for s in (-1,1):
        m.part(piston,'pin_boss','casting',(0,s*25,0),Y_AXIS)
        m.part(piston,'circlip','spring',(0,s*43.2,0),Y_AXIS)
    for z,angle in ((25.25,.25),(21.25,pi+.25)):
        m.part(piston,'compression_ring','tempered',(0,0,z),rz(angle))
    for z,angle in ((15.1,1.8),(17.7,-1.2)):
        m.part(piston,'oil_rail','polished',(0,0,z),rz(angle))
    m.part(piston,'oil_spacer','bronze',(0,0,16.4))


def lift(phase):
    # Support of the actual 56-sided cam profile against a flat tappet.
    return max(0,max((16+8.5*max(0,cos(t))**3)*cos(t+phase)
                     for t in (tau*j/56 for j in range(56)))-16)


def valvetrain(m,parent):
    for side in (-1,1):
        bank=m.node(parent,'Right head' if side<0 else 'Left head')
        center=side*28.5
        for port in (-1,1):
            inlet=port>0
            kind='Intake' if inlet else 'Exhaust'
            lean=side*(pi/2-port*TILT)
            dx=side*cos(TILT)
            dz=port*sin(TILT)
            cam=m.node(bank,f'EJ.Cam.{kind}.{side}',
                       (side*210+CAM_DISTANCE*dx,center,port*17+CAM_DISTANCE*dz))
            m.part(cam,'camshaft','machined',rot=Y_AXIS)
            cam_drive(m,cam,center)
            for y in (-104,0,104):
                m.part(cam,'cam_bearing','polished',(0,y,0),Y_AXIS)
            for i,(s,y,_,tdc) in enumerate(CYLINDERS,1):
                if s!=side: continue
                peak=tdc+radians(470 if inlet else 250)
                angle=atan2(dz,-dx)-peak/2
                for j,offset in enumerate((-18,18)):
                    yy=y+offset
                    m.part(cam,'lobe','tempered',(0,yy-center,0),mul(ry(angle),Y_AXIS))
                    valve=m.node(bank,f'{kind} {i}.{j}',(side*210,yy,port*17),ry(lean))
                    m.part(valve,'valve_seat','iron',(0,0,1.4))
                    m.part(valve,'guide','bronze',(0,0,33))
                    m.part(valve,'stem_seal','seal',(0,0,53))
                    m.part(valve,'spring_base','machined',(0,0,48.5))
                    d=lift(-peak/2)
                    tag=f'{i}.{kind}.{j}'
                    m.part(valve,'spring','spring',(0,0,51.2),scale=(1,1,1-d/34),
                           label='EJ.Spring.'+tag)
                    poppet=m.node(valve,'EJ.Valve.'+tag,(0,0,-d))
                    m.part(poppet,'inlet_valve' if inlet else 'exhaust_valve',
                           'machined' if inlet else 'nickel')
                    m.part(poppet,'retainer','tempered',(0,0,87.9))
                    m.part(poppet,'collet','bronze',(0,0,87.9))
                    m.part(poppet,'bucket','polished',(0,0,93.6))
        for s,y,_,_ in CYLINDERS:
            if side!=s: continue
            spark=m.node(bank,'Ignition plug',(side*211,y,0),ry(side*pi/2))
            m.part(spark,'spark_shell','nickel')
            m.part(spark,'spark_thread','machined')
            m.part(spark,'plug_gasket','copper',(0,0,17.1))
            m.part(spark,'spark_hex','machined',(0,0,24))
            m.part(spark,'ceramic','porcelain')
            for j in range(6):
                m.part(spark,'porcelain_rib','porcelain',(0,0,43+2.35*j))
            m.part(spark,'contact','bronze',(0,0,58))
            m.part(spark,'spark_tip','polished',(0,0,-1.2))
            m.part(spark,'ground','nickel')
            m.part(spark,'spark_boot','seal',(0,0,38))


def cases(m,parent):
    case=m.node(parent,'EJ.Case')
    m.part(case,'crankcase','casting')
    for y in (-114,-57,0,57,114):
        m.part(case,'cap_bridge','forged',(0,y,0))
    for x in (-62,-34,34,62):
        m.part(case,'case_rib','casting',(x,0,94))
    for side in (-1,1):
        center=side*28.5
        bank=m.node(case,'Cylinder half',(0,center,0),ry(side*pi/2))
        m.part(bank,'cylinder_bank','casting',(0,0,140))
        m.part(bank,'head_gasket','tempered',(0,0,200.65))
        m.part(bank,'cylinder_head','casting',(0,0,226.8))
        for y in (-57,57):
            m.part(bank,'liner','machined',(0,y,140))
            m.part(bank,'fire_ring','nickel',(0,y,200.65))
            m.part(bank,'plug_well','machined',(0,y,296.3))
        for x,y,_ in STUDS:
            m.part(bank,'head_stud','tempered',(x,y,186))
        for x in (259,301):
            m.part(bank,'cam_carrier','casting',(0,0,x))
        lid=m.node(parent,'EJ.Lid.'+str(side),(0,center,0),ry(side*pi/2))
        m.part(lid,'valve_cover','black',(0,0,339))
        case_detail(m,case,bank,lid,side)
        for x in (-62,-50,-38,38,50,62):
            m.part(lid,'cover_rib','black',(x,0,371))
        for x in (-69,69):
            for y in (-109,0,109):
                m.part(lid,'cover_bolt','machined',(x,y,371))
    sump=m.node(case,'Wet sump')
    m.part(sump,'oil_pan','black',(0,0,-130))
    m.part(sump,'pan_lip','tempered',(0,0,-94))
    for y in range(-90,91,18):
        m.part(sump,'pan_rib','black',(0,y,-167))
    for x in (-115,115):
        for y in range(-108,109,36):
            m.part(sump,'cover_bolt','machined',(x,y,-98),rx(pi))
    m.part(sump,'drain','nickel',(90,0,-171))
    m.part(sump,'strainer','machined',(-25,0,-137))
    m.part(sump,'pickup','machined',(-25,0,-130))
    filter_node=m.node(case,'Oil filter',(150,-90,-93),rx(pi))
    oil_filter(m,filter_node)


def flywheel(m,root):
    wheel=m.node(root,'EJ.Module.Flywheel',(0,147,0),Y_AXIS)
    clutch(m,wheel)
    m.part(wheel,'flywheel','machined')
    m.part(wheel,'pilot_bearing','tempered')
    for x,y,_ in holes(8,31):
        m.part(wheel,'cover_bolt','tempered',(x,y,8))
    for j in range(120):
        a=tau*j/120
        m.part(wheel,'starter_tooth','forged',(134.6*cos(a),134.6*sin(a),0),rz(a))


def assemble(m,root):
    from ej_aux import auxiliary
    from ej_intake import manifold
    auxiliary(m,root)
    manifold(m,m.node(root,'EJ.Dressing.Intake'))
    exhaust(m,m.node(root,'EJ.Dressing.Exhaust'))
    parent=m.node(root,'EJ.Core')
    shaft=crank(m,parent)
    for i,(s,y,phase,_) in enumerate(CYLINDERS,1):
        reciprocating(m,parent,i,s,y,phase)
    valvetrain(m,m.node(parent,'EJ.Top'))
    cases(m,parent)
    flywheel(m,root)
    timing(m,parent,shaft)


def standalone():
    m=Model()
    root=m.node(None,'EJ20',rot=rx(-pi/2),scale=(.001,)*3)
    assemble(m,root)
    m.save(ROOT/'assemblies/engine-core.glb')


if __name__=='__main__':
    standalone()
