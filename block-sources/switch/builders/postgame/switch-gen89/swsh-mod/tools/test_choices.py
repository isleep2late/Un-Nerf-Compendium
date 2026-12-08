import sys,io,contextlib
import os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import simtest
from p_diglett import WK_STAGE,GIFTS
from routines import WK_FIRST_POKETYPE as FIRST
HASH={g:sp for k,sp,g,f in GIFTS}
bad=0
def talk(title,stage,first,flags,answers,party=1,boxfull=False):
    with contextlib.redirect_stdout(io.StringIO()) as o:
        w=simtest.scenario('p_diglett',title,works={WK_STAGE:stage,FIRST:first},flags=flags,answers=answers,party=party,boxfull=boxfull)
    print(o.getvalue().rstrip())
    return w,[HASH[int(l.split()[1])] for l in w.log if l.startswith('AddMember')],w.log.count('YesNo')
def check(c,msg):
    global bad
    bad+=not c; print('  ->',msg,'OK' if c else 'FAIL')
w,g,q=talk('reward not given yet (stage 8)',8,0,[],[True]); check(g==[] and q==0,'no offer')
for first,reward in ((0,722),(1,725),(2,728)):
    fl=set(); got=[]
    for n in range(3):
        w,g,q=talk(f'first={first} talk {n+1}, yes',9,first,set(fl),[True]); fl=w.flags; got+=g
        check(len(g)==(1 if n<2 else 0) and q==(1 if n<2 else 0),'one per talk')
    check(sorted(got+[reward])==[722,725,728],f'all three after the reward {reward}: {got}')
w,g,q=talk('stage 11, says no',11,0,[],[False]); check(g==[] and q==1,'no gives nothing, asks again later')
w,g,q=talk('party 6 and box full',9,0,[],[True],party=6,boxfull=True); check(g==[] and not w.flags,'boxes full: nothing, no marker')
print('FAIL' if bad else 'ALL OK')
