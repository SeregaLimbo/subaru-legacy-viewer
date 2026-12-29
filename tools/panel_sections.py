"""JDM S913, EB-00176..178. Match the rolled edges in final donor space."""
from collections import defaultdict
from functools import lru_cache
import struct
from math import dist

def fit(d,buf,offset):
    fmt=struct.Struct('<3f')
    refs=defaultdict(list)
    coords={}
    indices={}
    # Stable vertex IDs from the original split meshes. Normal splits and
    # primitive boundaries retain separate indices at the same paint corner.
    meshes={n['name']:n['mesh'] for n in d['nodes'] if 'mesh' in n}
    hood_pos=d['meshes'][meshes['Hood']]['primitives'][0]['attributes']['POSITION']
    doors=[meshes['Door skin and trim '+str(i)] for i in (2,3)]
    for i in [29,30,meshes['Hood'],16,12,18,*doors]:
        for p in d['meshes'][i]['primitives']:
            a=p['attributes']['POSITION']
            if i in doors and a!=116:
                continue
            idx=d['accessors'][p['indices']]
            for j in set(struct.unpack_from(f"<{idx['count']}I",buf,offset(idx))):
                k=a,j
                if k in coords:continue
                xyz=fmt.unpack_from(buf,offset(d['accessors'][a])+12*j)
                coords[k]=tuple(round(v*1000,3) for v in xyz)
                refs[a,coords[k]].append(k)
                indices.setdefault(a,[]).append(k)

    @lru_cache(None)
    def ref(a,j,s):
        x,y,z=coords[a,j]
        if s>0 or x==0:return (a,j)
        target=(-x,y,z)
        if (a,target) in refs:return refs[a,target][0]
        k=min(indices[a],key=lambda k:dist(coords[k],target))
        assert dist(coords[k],target)<.35,(a,j,target,coords[k])
        return k

    result={}
    def setpoint(k,xyz):
        a=k[0]
        for copy in refs[a,coords[k]]:
            if copy in result:
                assert dist(result[copy],xyz)<.01,(copy,result[copy],xyz)
            result[copy]=xyz
    runs=d['asset']['extras']['EB2_runs']
    for s in (1,-1):
        def path(a,*ids):return [ref(a,j,s) for j in ids]
        def record(name,l,r,axis,h,nom):
            if h==0 and s<0:l,r=l[::-1],r[::-1]
            runs.append([name,s,axis,h,nom,[l,r]])
        def join(name,l,r,axis,h,nom,weight=.5):
            # Weight 0 anchors the first part, 1 anchors the second.
            assert len(l)==len(r)
            gap=nom/.9*(s if axis==0 else 1)
            for a,b in zip(l,r):
                p,q=list(coords[a]),list(coords[b])
                p[h]=q[h]=p[h]+weight*(q[h]-p[h])
                p[axis]+=weight*(q[axis]-p[axis]-gap)
                q[axis]=p[axis]+gap
                setpoint(a,p)
                setpoint(b,q)
            record(name,l,r,axis,h,nom)

        join('front-E',path(116,3921,3923,3925,3927,3929,3931,3933),
             path(116,8699,8697,8695,8693,8691,8689,8687),2,1,1)
        join('rear-E',path(116,5190,9323,5188,5194,5192,5198,5196,5200,5202),
             path(116,433,9156,432,439,437,443,441,445,447),2,1,1)
        join('rear-A',path(116,5467,5462,5464,5465,5466,5475),
             path(120,1960,1958,1954,1950,1952,1956),2,0,7,1)
        join('front-B',path(116,3851,3849,3847),path(hood_pos,205,203,199),2,0,5,1)
        runs[-1][-1][1]=path(hood_pos,205,203,206,200,199)[::s]
        grille=path(48,1974,1976,1970,1972,1968,1966)
        join('front-A',path(116,4311,4313,4307,4309,4304,4302),grille,2,0,1,1)
        # Keep the black grille return under the bright trim.
        for a,b in zip(path(72,1761,1759,1757,1755,1753,1751),grille):
            setpoint(a,result[b])
        hood=path(hood_pos,314,313,312,309,310,304,303)
        lens=path(64,88,85,84,81,122,120,79)
        for a,b in zip(hood,lens):
            x,y,z=coords[a]
            setpoint(b,(x,y+5/.9,z-6/.9))
        record('front-C1',lens,hood,2,0,6)
        record('front-C2',hood,lens,1,0,5)
        join('front-D',path(64,98,99),path(116,8752,8753),1,2,1,0)
        for a,b in zip(path(64,70,100),path(116,8756,8758)):
            _,y,z=result.get(b,coords[b])
            setpoint(a,(coords[a][0],y-1/.9,z))
        runs[-1][-1]=[path(64,70,98,99,100),path(116,8756,8752,8753,8758)]
        join('rear-B',path(120,1494,1496,1492,1490),path(64,250,252,257,280),0,2,4,0)
        join('rear-C',path(120,1488,1484),path(64,281,283),0,2,3.5,0)
        door=path(116,7778,7777,7779,7780,7823,10112,9373,10113,7776,7775,7895)
        quarter=path(116,10,8,12,14,6,9464,9106,9465,4,2,0)
        join('side-G',door[:2],quarter[:2],1,2,5,0)
        join('side-D',door[2:],quarter[2:],1,2,4.6,0)
        intermediate=path(116,9597,9155,9598)
        a,b=[result[k] for k in quarter[3:5]]
        for k in intermediate:
            x,_,z=coords[k]
            setpoint(k,(x,a[1]+(b[1]-a[1])*(z-a[2])/(b[2]-a[2]),z))
        runs[-1][-1][1][2:2]=intermediate
        record('side-GD',door[1:3],quarter[1:3],1,2,4.8)
        record('rear-BC',path(120,1490,1488),path(64,280,281),0,2,3.75)
    for (a,j),xyz in result.items():
        fmt.pack_into(buf,offset(d['accessors'][a])+12*j,*(v*.001 for v in xyz))
    for a in {k[0] for k in result}:
        acc=d['accessors'][a]
        start=offset(acc)
        pts=list(fmt.iter_unpack(memoryview(buf)[start:start+12*acc['count']]))
        acc.update(min=list(map(min,zip(*pts))),max=list(map(max,zip(*pts))))
