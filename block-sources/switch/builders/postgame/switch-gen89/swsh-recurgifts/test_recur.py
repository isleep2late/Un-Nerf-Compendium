import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
WORKDIR = sys.argv[1]
sys.path.insert(0, os.path.join(WORKDIR, 'swsh-mod', 'tools'))
sys.path.insert(0, HERE)
from swshamx import Amx
import sim, simtest
import p_typenull as T, p_cosmog as C

bad = 0
def run(mod, title, works, flags, answers, party, boxfull, want):
    global bad
    amx = Amx(os.path.join(WORKDIR, 'extract', 'sword', 'romfs', 'bin', 'script', 'amx', mod.SCRIPT + '.amx'))
    mod.apply(amx)
    amx.native_names = [simtest.BYHASH[h] for h in amx.natives]
    hook = [v for k, v in amx.labels.items() if k.endswith('_hook')][0]
    w = simtest.World(amx, works=works, flags=flags, answers=answers, party=party, boxfull=boxfull)
    trace, _ = sim.run(amx, hook, w, {mod.ORIG})
    got = [int(l.split()[1]) for l in w.log if l.startswith('AddMember')]
    ok = got == want and trace[0][0] in ('WorkGet', 'FlagGet') and sum(1 for t in trace if t[0] == 'call-original') == 1 \
        and not any('LABEL NOT IN LOADED FILE' in l for l in w.log) and not any(l.startswith('FlagSet') or l.startswith('WorkSet') for l in w.log)
    bad += not ok
    print('--', mod.SCRIPT, title, 'OK' if ok else 'FAIL')
    for l in w.log:
        print('   ', l)

run(T, 'not given yet', {}, [], [True], 2, False, [])
run(T, 'given, yes', {T.WK_GIVEN: 1}, [], [True], 2, False, [T.GIFT])
run(T, 'given, no', {T.WK_GIVEN: 1}, [], [False], 2, False, [])
run(T, 'given, party and boxes full', {T.WK_GIVEN: 1}, [], [True], 6, True, [])
run(T, 'given, party full, box room', {T.WK_GIVEN: 1}, [], [True], 6, False, [T.GIFT])
run(C, 'not given yet', {}, [], [True], 2, False, [])
run(C, 'given, yes', {}, [C.FE_GIVEN], [True], 2, False, [C.GIFT])
run(C, 'given, no', {}, [C.FE_GIVEN], [False], 2, False, [])
run(C, 'given, party and boxes full', {}, [C.FE_GIVEN], [True], 6, True, [])
print('FAIL' if bad else 'ALL OK')
sys.exit(1 if bad else 0)
