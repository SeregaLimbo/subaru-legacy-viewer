"""Studio close-ups using the same normalized Sculta parts as the car."""
from hardware import PARTS, CAD
from pathlib import Path
import subprocess
import shutil

cli = shutil.which('sculta') or Path.home()/'src/sculta/target/release/sculta.exe'
out = CAD.parents[1]/'comparison'/'hardware'
out.mkdir(exist_ok=True)
steel = 'mat("Zinc",color=(.68,.74,.8),metallic=.8,roughness=.29)'
dark = 'mat("Phosphate",color=(.14,.17,.22),metallic=.7,roughness=.4)'
plastic = 'mat("Nylon",color=(.09,.11,.14),roughness=.42)'
def render(label,script):
    subprocess.run([cli,'eval','--strict','--scene','--critique','--profile','visual',
                    '--render',out/(label+'.png'),'--size','880','--aa','--view','iso'],
                   input=script,text=True,check=True)

render('fasteners',f"""
head = {PARTS['bolt']} | move(-1.5,0,0) | {steel}
seat = {PARTS['washer']} | move(-1.5,0,0) | {dark}
nut = {PARTS['nut']} | move(1.5,0,0) | {steel}
washer = {PARTS['washer']} | move(1.5,0,0) | {dark}
""")
render('clamp',f"""
band = {PARTS['clamp']} | scale(1,1,.26) | rot(0,90,0) | {steel}
body = box(.314,.686,.257) | bevel(all,.054,segs=3) | cut(cyl(.101,1,axis=y)) | move(0,0,1.1715) | {dark}
stem = cyl(.10,.7435,axis=y) | move(0,-.02875,0) | move(0,0,1.1715) | {steel}
head = {PARTS['screw']} | scale(.143,.143,.171) | rot(90,0,0) | move(0,-.486,1.1715) | {steel}
""")
render('connector',f"""
shell = {PARTS['plug']} | {plastic}
seal = box(1.45,.82,1) | bevel(all,.08) | move(0,.82,0) | {dark}
latch = box(.82,1.36,.27) | bevel(all,.07) | move(0,-.18,.636) | {steel}
lock = box(1.09,.27,.18) | bevel(all,.04) | move(0,.27,.861) | mat("Blue",color=(.04,.26,.65))
""" + ''.join(f"""
contact{i} = box(.18,.28,.075) | move({(i-1)*.45},-.91,0) | mat("Copper",color=(.9,.55,.18),metallic=.68)
pin{i} = cyl(.18,.455,axis=y) | move({x},1.27,0) | mat("Brass",color=(.84,.58,.21),metallic=.74)
wire{i} = tube([({x},1.4975,0),({x},2,0),({x},2.4,.15),({x},2.8,.52),({x},3.2,1.05)],r=.15) | mat("Wire{i}",color=({color}))
""" for i,(x,color) in enumerate(zip((-.39,0,.39),('.86,.06,.025','.84,.83,.76','.04,.047,.06'))) ))
