"""Generate original mono PCM cues for the garage. No third-party samples."""
from math import exp, sin, tau, tanh, pi
from pathlib import Path
from random import Random
import struct
import wave

RATE=44100
OUT=Path(__file__).resolve().parents[1]/'assets'/'sounds'


def save(name,values,loop=False):
    if not loop:
        for i in range(len(values)):
            values[i]*=min(1,i/30,(len(values)-1-i)/500)
    scale=24600/max(abs(v) for v in values)
    data=struct.pack(f'<{len(values)}h',*(round(x*scale) for x in values))
    with wave.open(str(OUT/(name+'.wav')),'wb') as w:
        w.setparams((1,2,RATE,0,'NONE',''))
        w.writeframes(data)


def percussion(name,hits):
    rng=Random(name)
    out=[0.]*(2+int(RATE*max(start+duration*7 for start,duration,*_ in hits)))
    for start,decay,f0,strength,noise in hits:
        low=0.
        for i in range(int(RATE*decay*7)):
            t=i/RATE
            low+=min(.96,4*f0/RATE)*(rng.uniform(-1,1)-low)
            tone=sum(a*sin(tau*f0*k*(t+.001*(1-exp(-t*190)))) for k,a in
                     ((1,.54),(1.61,.26),(2.23,.14),(3.74,.07)))
            out[round(RATE*start)+i]+=strength*exp(-t/decay)*(tone+noise*low*exp(-t/decay))
    save(name,out)


def generate():
    OUT.mkdir(exist_ok=True)
    percussion('relay',[(0,.005,1470,.66,.9),(.014,.009,850,1.,1.4)])
    percussion('release',[(0,.014,530,.65,1.3),(.039,.022,274,1,1.2),(.054,.011,1130,.39,.8)])
    percussion('door',[(0,.028,184,.65,1.4),(.017,.062,76,1.6,2.1),(.025,.016,580,.42,1.4),(.063,.028,136,.29,1.1)])
    percussion('lid',[(0,.038,148,1.1,1.2),(.012,.012,926,.5,1.7),(.025,.067,98,.86,.75),(.065,.022,284,.21,.6)])
    percussion('battery',[(0,.032,115,1.,1.1),(.041,.009,841,.23,.7),(.112,.016,587,.34,.8)])
    percussion('stop',[(0,.04,83,.93,1.),(.097,.05,60,.75,1.),(.19,.035,129,.45,1.),(.24,.016,461,.24,.8)])
    rng=Random(5)
    starter=[]
    for i in range(int(.85*RATE)):
        t=i/RATE
        f=tau*(208*t+45*t*t+.92*sin(37*t))
        starter.append(min(1,t*17)*min(1,(.85-t)*14)*(.65+.25*sin(37*t))*(
            sin(f)+.38*sin(2*f)+.32*sin(f*.25)+.38*rng.uniform(-1,1)))
    save('starter',starter)
    # 26 crank revolutions in two seconds at 780 rpm. Periodic phase
    # modulation and harmonics keep the loop continuous at any playback rate.
    out=[]
    for i in range(2*RATE):
        t=i/RATE
        phase=26*pi*t+.022*sin(5*pi*t)+.014*sin(9*pi*t)
        p=phase*2
        exhaust=sum(a*sin(k*p+offset) for k,a,offset in
                    [(1,.25,0),(2,.48,.36),(3,.52,.7),(4,.39,1.3),(5,.21,2.2),
                     (6,.12,.8),(8,.12,2.1),(11,.07,.8),(15,.041,1.6)])
        out.append(tanh((.89+.10*sin(.5*phase)+.055*sin(phase))*exhaust+
                        .07*sin(phase*8.5)+.028*sin(21*phase+.3*sin(7*pi*t))))
    save('idle',out,True)


if __name__=='__main__':
    generate()
