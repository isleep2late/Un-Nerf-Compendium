# LIVE hook (stock Lua 5.4.7) vs livegen.c (lgrun) for the same seeds: every field the hook hands to IS2L_LIVE_WRITE.
import sys, os, json, subprocess, struct, random
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(W, 'src')); import sv_blocks as S
LG = S.LIVEGEN; LGRUN = os.path.join(LG, 'build', 'lgrun', 'lgrun') if os.path.isfile(os.path.join(LG, 'build', 'lgrun', 'lgrun')) else os.path.join(LG, 'build', 'lgrun')
LUA = os.path.join(os.path.dirname(W), 'tools', 'lua-5.4.7', 'lua')
game, hook, per = sys.argv[1], sys.argv[2], int(sys.argv[3])
lead = json.load(open(os.path.join(S.OUTJ, f'{game}.json')))['leaders']
theme = {l['key']: (255 if l['theme_types'] == 'mixed' else l['theme_types'][0]['id']) for l in lead}
rng = random.Random(f'w6-{game}')
cases = []
for k, ids in S.REMATCH_IDS.items():
    for c in range(8):
        lv = (S.LADDER + [S.AFTER])[min(c, len(S.LADDER))]
        s0 = rng.randrange((1 << 32) - per)
        for i in range(per): cases.append(('rm', ids[i % len(ids)], c, s0 + i, theme[k], lv))
tr = {t['TrId']: t for t in json.load(open(os.path.join(W, 'tmp', f'{game}-tr.json')))['Table']}
for k, ids in S.TOURNAMENT_IDS.items():
    s0 = rng.randrange((1 << 32) - per)
    for i in range(per): cases.append(('fh', ids[i % len(ids)], 0, s0 + i, 255, S.FACILITY_LEVEL))
cf = os.path.join(W, 'tmp', f'cases-{game}.txt')
open(cf, 'w').write(''.join(f'{a} {b} {c} {d}\n' for a, b, c, d, _, _ in cases))
got = subprocess.run([LUA, os.path.join(W, 'test', 'live_sv_run.lua'), hook, cf], check=True, capture_output=True, text=True).stdout.splitlines()
tab = os.path.join(LG, 'tables', f'{game}.lgt')
def expect(th, lv, seed):
    b = subprocess.run([LGRUN, tab, '0', str(th), '255', '6', '0', '0', str(seed), '1'], check=True, capture_output=True).stdout
    n = b[0]; out = []
    for i in range(n):
        m = b[1 + 40 * i: 41 + 40 * i]
        u = lambda o: struct.unpack_from('<H', m, o)[0]
        tera, slot = m[24], m[20]
        out.append(','.join(map(str, [u(0), m[38], u(14), lv, u(6), u(8), u(10), u(12), 0 if tera == 255 else tera + 2, m[21] + 1,
                                      2 if slot == 255 else 2 + slot, m[25], u(26)])))
    return out
bad = 0; carriers = set()
for (kind, trid, c, seed, th, lv), line in zip(cases, got):
    f = line.split(' ')
    if f[4] == '-' or f[5] != f[4]: bad += 1; print('NO-WRITE/CARRIER', line); continue
    carriers.add(f[4])
    if f[6:] != expect(th, lv, seed): bad += 1; print('DIFF', kind, trid, c, seed); 
print(json.dumps({'game': game, 'battles': len(cases), 'lines': len(got), 'differences': bad, 'distinct_carriers': len(carriers),
                  'lua': subprocess.run([LUA, '-v'], capture_output=True, text=True).stdout.strip()}))
sys.exit(1 if bad or len(got) != len(cases) else 0)
