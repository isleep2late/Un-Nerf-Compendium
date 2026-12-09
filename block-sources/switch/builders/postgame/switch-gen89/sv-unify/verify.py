import os, sys, json, struct, zipfile, argparse, hashlib, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unify as U
SU = U.SU
T = U.T
FAILS = []


def check(msg, ok):
    print(('ok   ' if ok else 'FAIL ') + msg)
    if not ok:
        FAILS.append(msg)


def sections_of(text):
    out, prev, cur = [], None, None
    for line in text.splitlines():
        s = line.strip()
        if s.startswith('@enabled') or s.startswith('@disabled'):
            cur = (prev, s.startswith('@enabled'), [])
            out.append(cur)
        elif s.startswith('@stop'):
            break
        elif s.startswith('@') or len(s) < 11:
            cur = None
        elif cur is not None:
            a, h = s.split(None, 1)
            cur[2].append((int(a, 16), bytes.fromhex(h)))
        prev = s
    return out


def game(g, ext, clean, root, recipes, addons):
    import nso
    t = U.GAMES[g]
    gr = os.path.join(root, t['tid'])
    m = json.load(open(os.path.join(gr, 'MANIFEST.json')))
    final = {}
    for target, r in sorted(m['romfs'].items()):
        if r['kind'] == 'trpfd-loose':
            continue
        src = open(os.path.join(clean, g, target[len('romfs/'):]), 'rb').read()
        check(f'{g} {target}: source is the clean inner file', SU.sha1(src) == r['source_sha1'])
        b = SU.bps_apply(open(os.path.join(gr, r['path']), 'rb').read(), src)
        final[target] = b
        check(f'{g} {target} ({"+".join(r["blocks"])}) re-applied to clean matches {r["result_sha1"][:12]}', SU.sha1(b) == r['result_sha1'])
    fd_src = open(os.path.join(ext, T.TRPFD), 'rb').read()
    rule = json.load(open(os.path.join(gr, m['romfs'][T.TRPFD]['path'])))
    fd = T.loose(fd_src, [int(h, 16) for h in rule['loose']])
    check(f'{g} data.trpfd loose rule re-applied to clean matches {rule["result"]["sha1"][:12]} ({len(rule["loose"])} loose files)',
          SU.sha1(fd) == rule['result']['sha1'] == m['romfs'][T.TRPFD]['result_sha1'])
    check(f'{g} data.trpfd: every changed inner file is loose, nothing else', sorted(rule['loose']) == sorted('%016X' % T.fnv(T.inner_path(x)) for x in final)
          and T.moved_hashes(fd_src, fd) == sorted(T.fnv(T.inner_path(x)) for x in final))
    z = zipfile.ZipFile(os.path.join(recipes, m['recipe']['name']))
    pre = f'atmosphere/contents/{t["tid"]}/'
    ok = True
    for r in json.loads(z.read(pre + 'is2l-delta/deltas.json'))['deltas']:
        if r.get('rule'):
            rr = json.loads(z.read(pre + r['patch']))
            ok &= SU.sha1(T.loose(fd_src, [int(h, 16) for h in rr['loose']])) == r['result_sha1']
        else:
            ok &= SU.sha1(SU.bps_apply(z.read(pre + r['patch']), open(os.path.join(clean, g, r['target'][6:]), 'rb').read())) == r['result_sha1']
    check(f'{g} recipe zip rebuilds every file from the clean dump', ok)
    secs = sections_of(open(os.path.join(gr, 'exefs', 'is2l-unc.pchtxt')).read())
    check(f'{g} pchtxt: {len(secs)} sections, all enabled, titles under 11 characters', all(e and len(ti) < 11 for ti, e, _ in secs))
    spans = sorted((a, a + len(d)) for _, _, rs in secs for a, d in rs)
    check(f'{g} pchtxt: no two rows overlap ({len(spans)} rows)', all(y[0] >= x[1] for x, y in zip(spans, spans[1:])))
    img, _, _ = nso.load(os.path.join(ext, 'exefs', 'main'))
    p = bytearray(img)
    for _, _, rs in secs:
        for a, d in rs:
            p[a:a + len(d)] = d
    check(f'{g} pchtxt on clean main = {m["main"]["result_sha1"][:12]}', SU.sha1(bytes(p)) == m['main']['result_sha1'])
    q = bytearray(img)
    ip = open(os.path.join(gr, 'ips', t['bid'] + '.ips'), 'rb').read()
    i = 5
    while ip[i:i + 4] != b'EEOF':
        o, n = struct.unpack('>IH', ip[i:i + 6]); i += 6
        q[o - 0x100:o - 0x100 + n] = ip[i:i + n]; i += n
    check(f'{g} IPS32 on clean main gives the same image', q == p)
    src = {'Level255': U.SU.find_one(os.path.join(U.addon_layer(g, 'LEVEL255'), 'emulator'), '.pchtxt'),
           'EvTotal': U.SU.find_one(os.path.join(U.addon_layer(g, 'EVTOTAL'), 'emulator'), '.pchtxt'),
           'LiveCore': U.SU.find_one(os.path.join(U.addon_layer(g, 'FACILITYHACKMONS'), 'emulator', t['tid'], 'is2l-unc-livegen'), '.pchtxt'),
           'LiveHook': U.SU.find_one(os.path.join(U.addon_layer(g, 'FACILITYHACKMONS'), 'emulator', t['tid'], 'is2l-unc-live'), '.pchtxt')}
    pe = 'PCEVENTS' in m['blocks']
    for ti, _, rs in secs:
        want = SU.read_pchtxt(open(src[ti]).read())[1]
        if pe and ti == 'LiveCore':
            diff = [(a, d, e) for (a, d), (b, e) in zip(want, rs) if d != e]
            words = sum(1 for a, d, e in diff for k in range(0, len(d), 4) if d[k:k + 4] != e[k:k + 4])
            check(f'{g} section LiveCore: same rows as the add-on, one instruction differs (the module data offset): {words}',
                  [a for a, _ in want] == [a for a, _ in rs] and len(diff) == 1 and len(diff[0][1]) == len(diff[0][2]) and words == 1)
        else:
            check(f'{g} section {ti}: rows equal its add-on pchtxt', want == rs)
    sub = open(os.path.join(gr, 'exefs', 'subsdk9'), 'rb').read()
    if pe:
        pc = m['pcevents']
        tab = open(os.path.join(U.PE, 'data', g + '.pcev'), 'rb').read()
        check(f'{g} subsdk9 is the PCEVENTS build of the LIVE module and carries the {pc["cards"]}-card table', SU.sha1(sub) == pc['subsdk9_sha1']
              and SU.sha1(tab) == pc['table_sha1'] and tab in sub and struct.unpack_from('<H', tab, 4)[0] == pc['cards'])
        lua_hook = open(os.path.join(root, 'aux', g, 'pcev_lua.lua')).read()
        r = subprocess.run([os.path.join(U.WORK, 'tools', 'lua-5.4.7', 'lua'), os.path.join(U.PE, 'test', 'mock_pcev.lua'), os.path.join(root, 'aux', g, 'pcev_lua.lua')], capture_output=True, text=True)
        check(f'{g} PCEVENTS Lua hook mock test: {r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-200:]}', r.returncode == 0)
    else:
        check(f'{g} subsdk9 is the FACILITYHACKMONS LIVE module', sub == open(os.path.join(U.addon_layer(g, 'FACILITYHACKMONS'), 'atmosphere', 'contents', t['tid'], 'exefs', 'subsdk9'), 'rb').read())
    comb = os.path.join(U.addon_layer(g, 'COMBINED-LEVEL255+REMATCH+FACILITY255+FACILITYHACKMONS'), 'atmosphere', 'contents', t['tid'])
    aux = os.path.join(root, 'aux', g)
    for tg, f in ((U.P_TRD, 'trdata_stock.bin'), (U.P_DYN, 'dyn_retail_hook.bin')):
        want = SU.bps_apply(open(os.path.join(comb, tg + '.bps'), 'rb').read(), open(os.path.join(clean, g, tg[6:]), 'rb').read())
        check(f'{g} {os.path.basename(tg)} rebuilt with the shipped add-on settings equals the add-on COMBINED layer', open(os.path.join(aux, f), 'rb').read() == want)
    b3 = zipfile.ZipFile(os.path.join(addons, 'switch-recipes', 'b3-20261202', f'is2l-{g}-3.0.1-b3-20261202.recipe.zip'))
    rows = {r['target']: r for r in json.loads(b3.read(pre + 'is2l-delta/deltas.json'))['deltas']}
    check(f'{g} main.blua is the b3 file', SU.sha1(final[U.P_MAIN]) == rows[U.P_MAIN]['result_sha1'])
    h0 = open(os.path.join(aux, 'hook_retail.lua')).read(); h1 = open(os.path.join(aux, 'hook.lua')).read()
    d = [(a, b) for a, b in zip(h0.splitlines(), h1.splitlines()) if a != b]
    check(f'{g} hook differs from the add-on hook in the ladder line only: {d}', len(d) == 1 and 'LADDER_TIER' in d[0][1] and len(h0.splitlines()) == len(h1.splitlines()))
    lua = os.path.join(U.WORK, 'tools', 'lua-5.4.7', 'lua')
    sim = r'''
local LADDER_TIER = %s
local TIERS = {100, 150, 200, 250, 255}
local w = 0
local out = {}
for n = 0, 9 do
  local c = w
  if c > #LADDER_TIER - 1 then c = #LADDER_TIER - 1 end
  out[#out + 1] = TIERS[LADDER_TIER[c + 1] + 1]
  if w < #LADDER_TIER - 1 then w = w + 1 end
end
print(table.concat(out, ","))
''' % [l for l in h1.splitlines() if 'LADDER_TIER =' in l][0].split('=', 1)[1]
    r = subprocess.run([lua, '-'], input=sim.encode(), capture_output=True).stdout.decode().strip()
    check(f'{g} REMATCH pick by wins 0..9 (counter stops at 5) = {r}', r == '100,100,150,200,250,255,255,255,255,255')
    return final


def gym_readback(g, final, tmp):
    tb = os.path.join(tmp, f'{g}.trd.bin'); tj = tb + '.json'
    open(tb, 'wb').write(final[U.P_TRD])
    U.q7fb('dump', 'sv-trdata', tb, tj)
    by = {x['TrId']: x for x in json.load(open(tj))['Table']}
    d = json.load(open(os.path.join(U.REPO, 'block-sources', 'shared', 'gymteams', 'data', g, 'gym.json')))
    for l in d['leaders']:
        if l['key'] in U.GYM_HOOKED:
            continue
        t = by[U.GYM_IDS[l['key']]]
        got = [(t[f'Poke{i}']['DevId'], t[f'Poke{i}']['Level'], t[f'Poke{i}']['Item'], [t[f'Poke{i}'][f'Waza{k}']['WazaId'] for k in range(1, 5)]) for i in range(1, 7)]
        want = [(m['species']['id'], 255, (m['item'] or {}).get('id', 0), ([x['id'] for x in m['moves']] + [0] * 4)[:4]) for m in l['team']]
        check(f'{g} gym {l["key"]} {U.GYM_IDS[l["key"]]}: reads back ' + ', '.join(f'{x[0]}@{x[2]} Lv{x[1]}' for x in got), got == want)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--extract', required=True)
    ap.add_argument('--clean', required=True)
    ap.add_argument('--root', required=True)
    ap.add_argument('--recipes', required=True)
    a = ap.parse_args()
    import tempfile
    for g in U.GAMES:
        final = game(g, os.path.join(a.extract, g), a.clean, a.root, a.recipes, U.REPO)
        with tempfile.TemporaryDirectory() as tmp:
            gym_readback(g, final, tmp)
    print('FAILS', len(FAILS))
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    main()
