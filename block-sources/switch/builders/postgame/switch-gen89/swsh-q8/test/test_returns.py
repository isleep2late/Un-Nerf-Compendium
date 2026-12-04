# Build gate test for RETURNS (no game): each output disassembles with the decomp's own disassembler, only the one
# CALL cell of the original code changed, original data unchanged, every native known; the new code run in the
# lane's stub interpreter: flags reset only when the Champion flag and every `need` flag are set, works zeroed,
# the retail zone init always runs afterwards, stack balanced.
import sys, os, itertools
HERE = os.path.dirname(os.path.abspath(__file__)); Q8 = os.path.dirname(HERE); W = os.path.dirname(Q8)
sys.path.insert(0, os.path.join(Q8, 'src')); sys.path.insert(0, os.path.join(W, 'swsh-mod', 'tools'))
import swsh_returns as R
import sim
from swshamx import Amx, fnv1_32
import json
BYHASH = {fnv1_32(x): x for x in json.load(open(os.path.join(W, 'swsh-amx', 'known_strings.json')))}
sys.path.insert(0, os.path.join(W, 'swsh-amx'))
cwd = os.getcwd(); os.chdir(os.path.join(W, 'swsh-amx'))
from pawn_script import PawnDisassembler
os.chdir(cwd)
fails = 0; checks = 0
def ok(c, m):
    global fails, checks
    checks += 1
    if not c: fails += 1; print('FAIL', m)
built = sys.argv[1] if len(sys.argv) > 1 else None
tmp = os.environ.get('TMPDIR', '/tmp')
for game in ('sword', 'shield'):
    files, notes = R.returns_files(game)
    for rel, data in files.items():
        script = os.path.basename(rel)[:-4]
        p = os.path.join(tmp, f'q8t-{game}-{script}.amx'); open(p, 'wb').write(data)
        if built:
            b = open(os.path.join(built, game, 'atmosphere', 'contents', R.TID[game], rel), 'rb').read()
            ok(b == data, f'{game} {script} built file equals generator output')
        os.chdir(os.path.join(W, 'swsh-amx'))
        d = PawnDisassembler(p); d.infodump(); d.disasm()
        o = PawnDisassembler(R.source(game, script)); o.infodump(); o.disasm()
        os.chdir(cwd)
        oc = bytes(o.code[:o.codesize]); nc = bytes(d.code[:len(oc)])
        diffs = [i for i in range(0, len(oc), 8) if oc[i:i + 8] != nc[i:i + 8]]
        info = notes[script]
        ok(diffs == [info['call_at'] + 8], f'{game} {script} only the CALL cell changed: {[hex(x) for x in diffs]}')
        ok(bytes(o.code[o.codesize:o.memsize]) == bytes(d.code[d.codesize:d.codesize + o.memsize - o.codesize]), f'{game} {script} data prefix same')
        ok(not [n for n in d.native_functions if n.startswith('fun_')], f'{game} {script} natives known')
        rows = [spec for s, _, spec in R.TABLE if s == script]
        allf = sorted({R.CLEAR} | {f for r in rows for f in r['need']})
        amx = Amx(p)
        amx.native_names = [BYHASH[h] for h in amx.natives]
        for k in range(len(allf) + 1):
            for on in itertools.combinations(allf, k):
                on = set(on); state = set(on)
                def natives(name, a):
                    if name == 'FlagGet': return 1 if a[0] in state else 0
                    if name == 'FlagReset': state.discard(a[0]); return 0
                    return 0
                trace, _ = sim.run(amx, info['hook'], natives, {info['orig']}, args=(0,))
                ok(trace[-1] == ('call-original', hex(info['orig'])), f'{game} {script} retail init runs last')
                exp_reset = []; exp_works = []
                for r in rows:
                    if R.CLEAR in on and all(f in on for f in r['need']):
                        exp_reset += r['reset']; exp_works += r['works']
                got_reset = [t[1] for t in trace if t[0] == 'FlagReset']
                got_works = [(t[1], t[2]) for t in trace if t[0] == 'WorkSet']
                ok(sorted(got_reset) == sorted(exp_reset), f'{game} {script} {sorted(on)} resets {got_reset} expected {exp_reset}')
                ok(sorted(got_works) == sorted((w, 0) for w in exp_works), f'{game} {script} works {got_works}')
                ok(not [t for t in trace if t[0] in ('FlagSet', 'PokePartyAddMember')], f'{game} {script} nothing set or given')
print(f'{checks} checks, {fails} FAIL')
sys.exit(1 if fails else 0)
