import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from emu import *
g=GAME
open(g+'.sav','wb').write(b'\xff'*131072)
e=Emu('../roms/%s-clean.gba'%g, g+'.sav'); e.load(open(g+'-ow.state','rb').read())
e.run(10,0); e.press(START,4,30)
for _ in range(3): e.press(DOWN,4,10)
e.press(A,4,60); e.press(A,4,60)
for i in range(600): e.run(1, A if (i//10)%2==0 else 0)
e.run(300,0); shot(e, g+'-saved.png'); e.close()
