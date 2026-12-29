"""Crossflow radiator and independent electric fans, dimensions in millimetres."""
from math import pi, tau, sin, cos



def fan_blade():
    # Four progressively twisted radial sections, with swept leading edge.
    sections=[]
    for r,offset,width,twist in [(38,0,31,20),(68,5,39,16),(101,18,53,13),(132,38,61,9),(138,43,56,8)]:
        row=[]
        for i in range(9):
            u=i/8-.5
            v=3*(1-4*u*u)+twist*u
            row.append((round(offset+width*u,4),round(v-1.25,4)))
        for i in range(8,-1,-1):
            u=i/8-.5
            v=3*(1-4*u*u)+twist*u
            row.append((round(offset+width*u,4),round(v+1.25,4)))
        sections.append((r,row))
    return f'loft({sections}) | rot(0,90,0) | rot(90,0,0)'


def parts(ring,lathe,holes):
    return {
        'fan_blade':fan_blade(),
        'fan_hub':lathe([(6,0),(41,0),(46,3),(46,23),(44,25),(36,25),(35,22),(8,22),(6,20)],44),
        'fan_motor':'cyl(40,38,segs=40) | bevel(all,2.7,segs=2) | cut(cyl(6,45))',
        'fan_motor_back':ring(39,7,5,.65,36)+f' | cut(cyl(4.5,8,segs=14),at={holes(10,27)})',
        'fan_spoke':'box(121,14,9) | bevel(all,2)',
        'fan_ring':ring(161,157,49,.65,72),
        'fan_guard':'box(333,332,5) | bevel(vertical,9,segs=2) | cut(cyl(156.5,10,segs=72))',
        'fan_bracket':'box(71,29,8) | bevel(vertical,8,segs=3) | cut(cyl(5,12,segs=16),at=[(-23,0,0),(23,0,0)])',
        'fan_lead':'tube([(0,0,0),(18,0,0),(30,6,0),(40,13,0),(86,40,0),(99,53,0),(106,80,-6)],r=3,segs=12)',
        'fan_socket':'box(22,28,13) | bevel(all,2,segs=2) | cut(box(16,16,8,at=(0,12,0)))',
        'fan_cap':'cyl(10,5,segs=6) | bevel(all,.65)',
        'cooling_tank':'box(660,36,39) | bevel(all,8,segs=3)',
        'tank_seal':'box(662,39,5) | bevel(vertical,5,segs=2)',
        'tank_crimp':'box(9,43,11) | bevel(all,1.3)',
        'cooling_core':'box(656,22,300) | bevel(all,2)',
        'cooling_tube':'box(654,26,2.25) | bevel(all,.67)',
        'fin_pack':'box(1.05,24,297) | bevel(all,.21)',
        'radiator_outlet':lathe([(15,0),(18,0),(18,32),(20,34),(20,38),(18,40),(15,40)],32),
        'rubber_mount':ring(15,5,16,1.8,28),
        'mount_pin':'cyl(4.8,29,segs=16) | bevel(all,.65)',
        'radiator_rail':'box(10,42,335) | bevel(all,2)',
        'thermostat':'cyl(17,35,segs=24) | bevel(all,1.9) | cut(cyl(13,40))',
        'fill_neck':ring(18,13,26,.8,32),
        'warning_disc':'cyl(16,.75,segs=28)',
        'pressure_tab':'box(12,46,3) | bevel(vertical,3,segs=2)',
    }


def fans(m,parent):
    from ej_mesh import rx, rz
    for side in (-1,1):
        # +Z in the fan plane points to the engine. The asymmetric offset
        # keeps the motor connectors on the outboard side.
        fan=m.node(parent,'Fan frame '+str(side),(side*166.5,20,0),rx(-pi/2))
        guard=m.node(fan,'EJ.Shell.Fan')
        m.part(guard,'fan_ring','black',(0,0,24))
        m.part(guard,'fan_guard','black',(0,0,4))
        for i in range(4):
            a=tau*(i+.48)/4
            m.part(guard,'fan_spoke','black',(98*cos(a),98*sin(a),52),rz(a))
        m.part(guard,'fan_motor','forged',(0,0,46))
        m.part(guard,'fan_motor_back','tempered',(0,0,66.5))
        m.part(guard,'fan_cap','machined',(0,0,71))
        for x in (-100,100):
            m.part(guard,'fan_bracket','black',(x,-161,8))
            for u in (-23,23):
                m.part(guard,'cap_screw','machined',(x+u,-161,15.7))
        for j in (0,1):
            m.part(guard,'fan_lead','seal' if j==0 else 'red',(side*32,7*j,56),rz(pi if side<0 else 0))
        m.part(guard,'fan_socket','black',(side*138,side*80,50),rz(-side*pi/2))
        rotor=m.node(fan,'EJ.Fan.'+str(side),(0,0,24))
        m.part(rotor,'fan_hub','black',(0,0,-13))
        m.part(rotor,'fan_cap','machined',(0,0,-15))
        count=7 if side>0 else 9
        for j in range(count):
            m.part(rotor,'fan_blade','black',rot=rz(j*tau/count))


def radiator(m,root):
    from ej_mesh import rx
    m.part(root,'cooling_core','tempered')
    for j in range(34):
        m.part(root,'cooling_tube','machined',(0,0,(j-16.5)*8.9))
    for j in range(164):
        m.part(root,'fin_pack','forged',((j-81.5)*4,0,0))
    for s in (-1,1):
        m.part(root,'radiator_rail','forged',(s*332,0,0))
        m.part(root,'cooling_tank','black',(0,0,s*170))
        m.part(root,'tank_seal','machined',(0,0,s*151))
        for j in range(28):
            m.part(root,'tank_crimp','casting',((j-13.5)*23,0,s*152))
        for x in (-251,251):
            m.part(root,'mount_pin','machined',(x,0,s*199))
            m.part(root,'rubber_mount','seal',(x,0,s*197))
        m.part(root,'radiator_outlet','black',(s*122,12,s*170),rx(-pi/2))
    m.part(root,'fill_neck','machined',(209,0,194))
    m.part(root,'radiator_cap','machined',(209,0,206))
    m.part(root,'pressure_tab','machined',(209,0,213))
    m.part(root,'warning_disc','gold',(209,0,216.5))
    fans(m,root)
