"""Exhaust and service consumables. Each runner can be exported on its own."""
from math import cos,sin,pi,tau


def path(points):
    for _ in range(3):
        curve=[points[0]]
        for a,b in zip(points,points[1:]):
            for f in (.25,.75):
                curve.append(tuple(round(i+(j-i)*f,4) for i,j in zip(a,b)))
        points=curve+[points[-1]]
    return points


def bent(points,r=19):
    return f'tube({path(points)},r={r},segs=22)'


def parts(ring,lathe,holes):
    # A two-wall pleat with a gap at the inner radius. Repeated around the
    # standpipe in the actual housing, not a fluted solid cylinder.
    return {
        'filter_outer':lathe([(31.2,0),(34,0),(34.5,2),(34.5,4),(33,5),(33,62),(32,65),
                              (29,68),(0,68),(0,66.4),(28.7,66.4),(31.3,64),(31.5,61),(31.5,5),(32.4,3),(31.2,2)],48),
        'filter_pleat':'extrude2d([(13.3,-1.05),(28.7,-.32),(28.7,.32),(13.3,1.05),(13.3,.67),(26.8,0),(13.3,-.67)],-20,20)',
        'filter_disc':ring(29.3,10.8,2,.25,40),
        'filter_center':ring(13,11.1,42,.35,40)+' | cut([cyl(2.1,34,axis=x,segs=10) | rot(0,0,i*30) for i in range(6)],at=[(0,0,-15),(0,0,-7.5),(0,0,0),(0,0,7.5),(0,0,15)])',
        'anti_drain':lathe([(10,0),(27,0),(27,1),(14,3),(13,6),(10,6)],36),
        'filter_gasket':ring(32,28,4,.65,36),
        'filter_relief':lathe([(0,0),(11,0),(11,2),(8,2),(6,4),(2,5),(0,5)],28),
        'filter_spring':'tube([(8*cos(2*pi*i/18),8*sin(2*pi*i/18),i*.18) for i in range(55)],r=.84,segs=8)',
        'spark_thread':'tube([(6.98*cos(2*pi*i/20),6.98*sin(2*pi*i/20),1.6+i*1.25/20) for i in range(241)],r=.4,segs=6)',
        'plug_gasket':ring(9.2,7.1,1.5,.15,28),
        'coil_collar':ring(14,11,3,.6,28),
        'exhaust_pad':'box(76,84,24) | bevel(all,5,segs=2) | cut(cyl(20,36)) | cut(cyl(5,32,segs=14),at=[(23,-26,0),(-23,26,0)])',
        'exhaust_flange_plate':'box(68,194,10) | bevel(vertical,19,segs=3) | cut(cyl(20,14),at=[(0,-57,0),(0,57,0)])'
                                 +' | cut(cyl(5,17,segs=16),at=[(23,-83,0),(-23,-31,0),(23,31,0),(-23,83,0)])',
        'exhaust_weld':ring(22.5,18.9,6,.9,28),
        'header_front_r':bent([(-228,-85.5,-100),(-228,-85.5,-188),(-180,-43,-231),
                               (-178,22,-231),(-178,104,-223),(-174,180,-175)]),
        'header_rear_r':bent([(-228,28.5,-100),(-228,28.5,-190),(-219,112,-199),
                              (-190,151,-196),(-174,180,-175)]),
        'header_front_l':bent([(228,-28.5,-100),(228,-28.5,-185),(158,16,-216),
                               (109,108,-207),(-33,108,-207),(-90,150,-189),(-136,191,-159)]),
        'header_rear_l':bent([(228,85.5,-100),(228,85.5,-186),(181,160,-201),
                              (87,168,-206),(-32,168,-202),(-136,191,-159)]),
        'uppipe_inner':bent([(-174,180,-175),(-187,224,-134),(-198,275,-97),
                             (-198,324,-42),(-194,329,46),(-194,329,121)],19.5),
        'uppipe_outer':bent([(-136,191,-159),(-137,248,-111),(-149,288,-77),
                             (-149,330,-24),(-166,329,46),(-166,329,121)],19.5),
        'lambda_sensor':lathe([(0,0),(5,0),(6,2),(6,19),(9,20),(9,34),(8,35),(6,42),
                              (6,55),(4,56),(4,59),(0,59)],24),
        'sensor_nut':'cyl(13,9,segs=6) | bevel(all,.65) | cut(cyl(8.7,12,segs=18))',
        'sensor_cable':bent([(0,0,0),(0,0,25),(8,5,45),(21,27,83),(19,35,142)],3.3),
        'header_shield':'extrude2d([(-34,3),(-31,-22),(-24,-35),(25,-35),(32,-20),(35,3),(32,3),(29,-20),(23,-32),(-22,-32),(-28,-20),(-31,3)],-51,51,plane="xz")',
        'downpipe':bent([(-140,276,198),(-229,276,198),(-234,327,68),(-234,352,-36),(-228,384,-125),(-228,461,-179)],34),
        'flex_joint':ring(37,32,5,.9,32),
    }


def exhaust(m,group):
    from ej_mesh import rx,ry
    for s in (-1,1):
        cy=s*28.5
        flange=m.node(group,'Header '+str(s),(s*228,cy,-97))
        m.part(flange,'exhaust_flange_plate','forged')
        for q in (-1,1):
            m.part(flange,'exhaust_pad','casting',(0,q*57,12))
            m.part(flange,'exhaust_weld','nickel',(0,q*57,-8))
            for j in (-1,1):
                m.part(flange,'cover_bolt','nickel',(23*j,q*57-26*j,-7),rx(pi))
        label='l' if s>0 else 'r'
        for end in ('front','rear'):
            m.part(group,'header_'+end+'_'+label,'nickel')
    for section in ('uppipe_inner','uppipe_outer'):
        m.part(group,section,'iron')
    m.part(group,'header_shield','machined',(-180,48,-219))
    m.part(group,'downpipe','iron')
    for i in range(6):
        m.part(group,'flex_joint','forged',(-234,349,-38+i*8),rx(.18))
    sensor=m.node(group,'Oxygen sensor',(-202,310,-69),ry(-1.07))
    m.part(sensor,'lambda_sensor','nickel')
    m.part(sensor,'sensor_nut','machined',(0,0,24))
    m.part(sensor,'sensor_cable','seal',(0,0,57))


def oil_filter(m,group):
    from ej_mesh import rz
    m.part(group,'filter_base','machined')
    m.part(group,'filter_gasket','seal',(0,0,-4.5))
    m.part(group,'filter_outer','blue',(0,0,3.5))
    m.part(group,'filter_band','white',(0,0,37))
    m.part(group,'anti_drain','red',(0,0,3.5))
    m.part(group,'filter_center','machined',(0,0,32))
    for z in (11,53):
        m.part(group,'filter_disc','forged',(0,0,z))
    for j in range(38):
        m.part(group,'filter_pleat','gold',(0,0,32),rz(j*tau/38))
    m.part(group,'filter_relief','tempered',(0,0,54))
    m.part(group,'filter_spring','spring',(0,0,59.3))
