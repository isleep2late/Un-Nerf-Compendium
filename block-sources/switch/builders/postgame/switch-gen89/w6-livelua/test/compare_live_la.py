# LA Reverie LIVE hook (stock Lua 5.3.6) vs livegen.c (lgrun) for the same seeds, every mut_* encounter.
import sys, os, json, subprocess, struct, random
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(W, 'src')); import pla_blocks as P
LGRUN = os.path.join(P.LIVEGEN, 'build', 'lgrun'); LUA = os.path.join(os.path.dirname(W), 'tools', 'lua-5.3.6', 'lua')
hook, per, blocks = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
ee = json.load(open(os.path.join(W, 'tmp', 'pla-ee.json')))
open(hook, 'w').write(P.live_hook(ee, blocks))
f255 = 'FACILITY255' in blocks and 'LEVEL255' in blocks
rng = random.Random('w6-la'); cases = []
for e in ee['Table']:
    if not e['EncounterName'].startswith('mut_'): continue
    s0 = rng.randrange((1 << 32) - per); lv = 255 if f255 else max(p['Level'] for p in e['Table'])
    for i in range(per): cases.append((e['EncounterName'], s0 + i, len(e['Table']), lv))
cases.append(('area01_other_encounter', 12345, 0, 0))
cf = os.path.join(W, 'tmp', 'cases-la.txt'); open(cf, 'w').write(''.join(f'{a} {b}\n' for a, b, _, _ in cases))
got = subprocess.run([LUA, os.path.join(W, 'test', 'live_la_run.lua'), hook, cf], check=True, capture_output=True, text=True).stdout.splitlines()
tab = os.path.join(P.LIVEGEN, 'tables', 'legendsarceus.lgt')
def expect(k, lv, seed):
    if k == 0: return []
    b = subprocess.run([LGRUN, tab, '0', '255', '255', str(k), '0', '0', str(seed), '1'], check=True, capture_output=True).stdout
    out = []
    for i in range(b[0]):
        m = b[1 + 40 * i: 41 + 40 * i]; u = lambda o: struct.unpack_from('<H', m, o)[0]
        out.append(','.join(map(str, [u(0), m[38], -1, lv, m[21], u(6), u(8), u(10), u(12), 'true', m[25], u(26)])))
    return out
bad = 0; sizes = {}
for (name, seed, k, lv), line in zip(cases, got):
    f = line.split(' ')
    if f[2] != name: bad += 1; print('CALL', line); continue
    exp = expect(k, lv, seed)
    if f[3:] != exp or len(exp) != k: bad += 1; print('DIFF', name, seed)
    sizes[k] = sizes.get(k, 0) + 1
print(json.dumps({'battles': len(cases), 'lines': len(got), 'differences': bad, 'by_size': sizes, 'blocks': blocks,
                  'lua': subprocess.run([LUA, '-v'], capture_output=True, text=True).stdout.strip()}))
sys.exit(1 if bad or len(got) != len(cases) else 0)
