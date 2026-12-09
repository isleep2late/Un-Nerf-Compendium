import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
WORKDIR = sys.argv[1]
sys.path.insert(0, os.path.join(WORKDIR, 'swsh-mod', 'tools'))
sys.path.insert(0, os.path.dirname(HERE))
from swshamx import Amx, fnv1_32
import sim
import simtest
import p_pcevents as P


class World(simtest.World):
    def __init__(self, amx, left, party, boxroom, answers):
        super().__init__(amx, answers=answers, party=party)
        self.left, self.boxroom, self.got, self.last = left, boxroom, [], 0

    def __call__(self, name, a):
        if name == 'PokePartyGetParam':
            assert a[0] == 0 and a[1] == P.EV_ID, a
            if a[2] == 0:
                return self.left
            if a[2] == 1:
                if not self.left:
                    return 0
                if self.party < 6:
                    self.party += 1; r = 1
                elif self.boxroom:
                    self.boxroom -= 1; r = 2
                else:
                    return 3
                self.left -= 1; self.last = 800 + self.left; self.got.append(r)
                return r
            if a[2] == 2:
                return self.last
            return 0
        return super().__call__(name, a)


bad = 0
def run(title, left, party, boxroom, answers, want_got, want_q, want_txt=None):
    global bad
    amx = Amx(os.path.join(WORKDIR, 'extract', 'sword', 'romfs', 'bin', 'script', 'amx', P.SCRIPT + '.amx'))
    P.apply(amx)
    amx.native_names = [simtest.BYHASH[h] for h in amx.natives]
    hook = amx.labels['pe_hook']
    w = World(amx, left, party, boxroom, answers)
    trace, _ = sim.run(amx, hook, w, {P.ORIG})
    orig = [t for t in trace if t[0] == 'call-original']
    q = w.log.count('YesNo')
    ok = w.got == want_got and q == want_q and len(orig) == 1 and trace[-1][0] == 'call-original'
    if want_txt:
        ok = ok and any(want_txt in l for l in w.log)
    ok = ok and not any('LABEL NOT IN LOADED FILE' in l for l in w.log)
    bad += not ok
    print('--', title, 'OK' if ok else 'FAIL')
    for l in w.log:
        print('   ', l)

run('nothing left: quiet', 0, 3, 5, [True], [], 0)
run('two left, yes yes', 2, 3, 5, [True, True], [1, 1], 2, 'Go check out your party')
run('five left, yes then no', 5, 1, 5, [True, False], [1], 2)
run('says no', 5, 1, 5, [False], [], 1)
run('party full, box room', 2, 6, 1, [True, True], [2], 2, 'Go check your Pok')
run('party and boxes full', 2, 6, 0, [True], [], 1, 'Box')
print('FAIL' if bad else 'ALL OK')
sys.exit(1 if bad else 0)
