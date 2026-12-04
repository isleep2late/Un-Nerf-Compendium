# Build gate test: the FACILITYHACKMONS fb_pokemon.bin re-reads, only the written fields changed, every entry
# holds its pool set and shares a type with the retail species.
import sys, os, struct, json
HERE = os.path.dirname(os.path.abspath(__file__)); Q8 = os.path.dirname(HERE); W = os.path.dirname(Q8)
sys.path.insert(0, os.path.join(Q8, 'src'))
import swsh_q8_blocks as Q
fails = 0; checks = 0
def ok(c, m):
    global fails, checks
    checks += 1
    if not c: fails += 1; print('FAIL', m)
for game in ('sword', 'shield'):
    ext = os.path.join(W, 'extract', game)
    src = os.path.join(ext, 'romfs', Q.KUMITE_FB[len('romfs/'):])
    old = open(src, 'rb').read()
    new, log = Q.kumite_hackmons(game, ext)
    if len(sys.argv) > 1:
        built = open(os.path.join(sys.argv[1], game, 'atmosphere', 'contents', {'sword': '0100ABF008968000', 'shield': '01008DB008C2C000'}[game], Q.KUMITE_FB), 'rb').read()
        ok(built == new, game + ' built file equals the generator output')
    ok(len(new) == len(old), game + ' size kept')
    A = Q.kumite_tables(bytearray(old)); N = Q.kumite_tables(bytearray(new))
    ok(len(A) == len(N) == 150, game + ' 150 entries')
    allowed = set()
    for m in A:
        t, f = m['t'], m['f']
        for k in (1, 4, 5, 6):
            if k in f: allowed.update(range(t + f[k], t + f[k] + 4))
        for nm, n in (('mv', 4), ('iv', 6)):
            s, sf = m[nm]
            for k in range(n): allowed.update(range(s + sf[k], s + sf[k] + 4))
    diff = {i for i in range(len(old)) if old[i] != new[i]}
    ok(diff <= allowed, game + f' only written fields changed ({len(diff - allowed)} stray bytes)')
    pool = {p['pool_index']: p for p in json.load(open(os.path.join('/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/out', game + '.facility.json')))['pool']}
    ty = Q._types(ext)
    for m, l in zip(N, log):
        t, f = m['t'], m['f']; p = pool[l['pool_index']]
        u = lambda o: struct.unpack_from('<I', new, o)[0]
        ok(u(t + f[5]) == p['species']['id'], f'{game} {l["entry"]} species')
        mv = ([x['id'] for x in p['moves']] + [0] * 4)[:4]
        ok([u(m['mv'][0] + m['mv'][1][k]) for k in range(4)] == mv, f'{game} {l["entry"]} moves')
        ok(all(u(m['iv'][0] + m['iv'][1][k]) == 31 for k in range(6)), f'{game} {l["entry"]} ivs')
        ok(u(t + f[4]) == (p['item'] or {}).get('id', 0), f'{game} {l["entry"]} item')
        if 6 in f: ok(u(t + f[6]) == p['nature']['id'], f'{game} {l["entry"]} nature')
        ok(bool(ty(l['retail_species']) & {x['id'] for x in p['types']}), f'{game} {l["entry"]} type shared')
print(f'{checks} checks, {fails} FAIL')
sys.exit(1 if fails else 0)
