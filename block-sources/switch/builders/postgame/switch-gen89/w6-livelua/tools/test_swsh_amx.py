import sys, os, struct
Q = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(Q, 'tools')); sys.path.insert(0, os.path.join(Q, 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(Q), 'swsh-mod', 'tools'))
import sim_q7 as sim, swsh_blocks as SB
from swshamx import Amx, fnv1_32
NAT = ['WorkGet', 'WorkSet', 'WorkAdd', 'GetPublicRand']
def load(game, path):
    a = Amx(path)
    names = {}
    import glob
    src = open(os.path.join(os.path.dirname(Q), 'swsh-amx', 'disasm', 'tournament.pasm')).read()
    for l in src.splitlines():
        if l.startswith('native '):
            n = l[7:].split('(')[0]; names[fnv1_32(n)] = n
    a.native_names = [names.get(h, '?%x' % h) for h in a.natives]
    return a
def find_label(a, name):
    raise NotImplementedError
FAILS = []
def check(t, ok):
    print(('ok   ' if ok else 'FAIL ') + t)
    if not ok: FAILS.append(t)
def run(game, path):
    a = load(game, path)
    ls = SB.leaders(game)
    # locate the appended routines by the retargeted calls
    rm_c9e8 = 0xAF70 + a.cell(0xAF78)
    rm_battle = 0xFC50 + a.cell(0xFC58)
    rm_result = 0x10500 + a.cell(0x10508)
    class N:
        def __init__(s, works, rand):
            s.w = dict(works); s.rand = rand; s.log = []
        def __call__(s, name, args):
            s.log.append((name, args))
            if name == 'WorkGet': return s.w.get(args[0], 0)
            if name == 'WorkSet': s.w[args[0]] = args[1]; return 0
            if name == 'WorkAdd': s.w[args[0]] = s.w.get(args[0], 0) + args[1]; return 0
            if name == 'GetPublicRand': return s.rand % args[0]
            return 0
    # rm_c9e8 calls the retail 0xC9E8 (stubbed -> pri 0): drive rm_map through a direct pri; emulate by calling rm_map
    rm_map = None
    # rm_c9e8 body: proc, push_p_s, push_p_c, call C9E8, push_pri, push_p_c, call rm_map
    p = rm_c9e8 + 8 + 8 + 8 + 16 + 8 + 8
    rm_map = p + a.cell(p + 8)
    for k, l in enumerate(ls):
        for c in range(0, 9):
            for r in SB.RETAIL_IDS[l['key']][:1]:
                n = N({SB.WORKS[k]: c}, 5)
                _, pri = sim.run(a, rm_map, n, set(), args=(r,))
                t = SB.round_tier(min(c, len(SB.LADDER)))
                check(f'{game} {l["key"]} id {r} won {c}: tier {t} team 5 -> {SB.new_id(k, t, 5)}', pri == SB.new_id(k, t, 5))
    n = N({}, 0); _, pri = sim.run(a, rm_map, n, set(), args=(104,))
    check(f'{game} other trainer 104 unchanged', pri == 104)
    # battle start records the id, result 0 (won) counts and gives the TM
    for k, l in enumerate(ls):
        tid = SB.new_id(k, 2, 3)
        n = N({SB.WORKS[k]: 2}, 0)
        tr, _ = sim.run(a, rm_battle, n, {0x2A58}, args=(tid, 0))
        check(f'{game} battle start records {tid}', n.w.get(SB.W_LAST) == tid)
        tr, pri = sim.run(a, rm_result, n, {0x2918, 0x9AB0})
        tm = (l.get('reward') or {}).get('tm')
        gave = any(x[0] == 'call-original' and x[1] == hex(0x9AB0) for x in tr)
        check(f'{game} {l["key"]} won: counter 2->3, TM given={bool(tm)}', n.w[SB.WORKS[k]] == 3 and gave == bool(tm) and n.w[SB.W_LAST] == 0 and pri == 0)
        n.w[SB.WORKS[k]] = 6; n.w[SB.W_LAST] = tid
        sim.run(a, rm_result, n, {0x2918, 0x9AB0})
        check(f'{game} {l["key"]} counter stays at 6', n.w[SB.WORKS[k]] == 6)
    n = N({SB.W_LAST: 104}, 0); tr, _ = sim.run(a, rm_result, n, {0x2918, 0x9AB0})
    check(f'{game} retail trainer win: nothing counted', not any(x[0] == 'WorkAdd' for x in tr))
if __name__ == '__main__':
    for g, p in zip(sys.argv[1::2], sys.argv[2::2]):
        run(g, p)
    print('FAILS', len(FAILS)); sys.exit(1 if FAILS else 0)
