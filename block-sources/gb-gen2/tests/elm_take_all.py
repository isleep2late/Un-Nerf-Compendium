import sys
rom,sym=sys.argv[1],sys.argv[2]; tag=sys.argv[3]
Y={}
for l in open(sym):
    t=l.split()
    if len(t)==2 and ':' in t[0]: Y[t[1]]=int(t[0].split(':')[1],16)
from pyboy import PyBoy
pb=PyBoy(rom,window="null",sound_emulated=False,log_level="ERROR"); pb.set_emulation_speed(0); M=pb.memory
G=Y['wMapGroup']; PC=Y['wPartyCount']; PM=Y['wPartyMons']; OT=Y['wPartyMonOTs']; NK=Y['wPartyMonNicknames']; BC=Y['sBoxCount']
def st(): return (M[G],M[G+1],M[G+3],M[G+2])
def press(b,h=6,w=20): pb.button_press(b); pb.tick(h); pb.button_release(b); pb.tick(w)
def step(d):
    a=st(); press(d,18,14)
    for _ in range(3):
        if st()!=a: return True
        pb.tick(8)
    return st()!=a
def goto(x,y,mash='b',lim=200):
    for _ in range(lim):
        g,m,cx,cy=st()
        if (cx,cy)==(x,y): return True
        d=('right' if cx<x else 'left') if cx!=x else ('down' if cy<y else 'up')
        if not step(d):
            alt=('down' if cy<y else 'up') if cy!=y else None
            if alt and step(alt): continue
            press(mash)
    return False
def party(): return [M[PC+1+i] for i in range(M[PC])]
def box(): return [M[1,BC+1+i] for i in range(M[1,BC])]
pb.tick(600)
for i in range(600):
    press('a' if i%3 else 'start')
    if st()[0]==24: break
print('room',st())
for d in ['right','right','right','up','up','up']: press(d,20,20)
m0=st()[:2]
for i in range(31): press('a')
m0=st()[:2]
for k in range(40):
    if st()[:2]!=m0: break
    if not goto(7,7,'a',lim=10):
        for _ in range(10): press('a')
    else: press('down',20,40)
for k in range(10):
    if st()[:2]!=m0: break
    press('right',20,30); goto(8,6,'a',lim=15); press('left',20,30); press('down',20,30); press('down',20,30)
pb.tick(60); print('town',st()); pb.screen.image.save(f'{tag}_town.png')
for d in ['down']+['left']*7+['up','up','up']:
    press(d,20,20)
    if st()[3]==4: break
goto(6,4); press('up',20,40); pb.tick(60)
for i in range(800):
    press('a',6,30)
    if i>40 and i%20==0:
        a=st(); press('up',20,20)
        if st()!=a: break
print('lab',st()); pb.screen.image.save(f'{tag}_lab.png')
goto(7,4); press('up',4,20)
for i in range(80): press('a',6,25)
for i in range(150): press('b',6,25)
first=party(); print('first',first)
import io; s0=io.BytesIO(); pb.save_state(s0)
def take(x):
    goto(x,4); press('up',4,30); press('a',6,60)
    for i in range(6): press('a',6,40)
    for b in ['a']*3+['b']*25: press(b,6,30)
res={}
for x in (6,7,8): take(x)
res['all']=party(); print('all three',res['all'], 'take again',end=' '); take(6); print(party())
def fill():
    sp=M[PC+1]
    for k in range(1,6):
        M[PC+1+k]=sp
        for j in range(48): M[PM+48*k+j]=M[PM+j]
        for j in range(11): M[OT+11*k+j]=M[OT+j]; M[NK+11*k+j]=M[NK+j]
    M[PC]=6; M[PC+7]=0xff
s0.seek(0); pb.load_state(s0); fill(); b0=len(box())
for x in (6,7,8): take(x)
print('fullparty',party(),'box',box())
s0.seek(0); pb.load_state(s0); fill(); M[1,BC]=20
take(6); take(7); take(8)
print('boxfull party',party(),'boxcount',M[1,BC])
goto(6,4); press('up',4,30); press('a',6,60); pb.screen.image.save(f'{tag}_still.png')
