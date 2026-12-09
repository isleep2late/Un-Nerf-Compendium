import os, sys, json, struct, zipfile, io, argparse, hashlib, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unify as U

FAILS = []


def check(msg, ok):
    print(('ok   ' if ok else 'FAIL ') + msg)
    if not ok:
        FAILS.append(msg)


def sections_of(text):
    out, cur, title, prev = [], None, None, None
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


def game_checks(game, ext, root, work, recipes):
    import nso
    t = U.GAMES[game]
    gr = os.path.join(root, t['tid'])
    m = json.load(open(os.path.join(gr, 'MANIFEST.json')))
    for target, r in sorted(m['romfs'].items()):
        b = open(os.path.join(gr, r['path']), 'rb').read()
        if r['kind'] == 'bps':
            src = open(os.path.join(ext, target), 'rb').read()
            check(f'{game} {target}: source is the clean file', hashlib.sha1(src).hexdigest() == r['source_sha1'])
            b = U.bps_apply(b, src)
        check(f'{game} {target} ({"+".join(r["blocks"])}) re-applied to clean matches {r["result_sha1"][:12]}',
              hashlib.sha1(b).hexdigest() == r['result_sha1'])
    if 'recipe' in m:
        z = zipfile.ZipFile(os.path.join(recipes, m['recipe']['name']))
        pre = f'atmosphere/contents/{t["tid"]}/'
        rows = json.loads(z.read(pre + 'is2l-delta/deltas.json'))['deltas']
        made = {}
        for r in rows:
            made[r['target']] = U.bps_apply(z.read(pre + r['patch']), open(os.path.join(ext, r['target']), 'rb').read())
        for n in z.namelist():
            if n.startswith(pre + 'romfs/'):
                made[n[len(pre):]] = z.read(n)
        ok = set(made) == set(m['romfs']) and all(hashlib.sha1(made[k]).hexdigest() == m['romfs'][k]['result_sha1'] for k in made)
        check(f'{game} recipe rebuilds all {len(made)} romfs files from the clean dump', ok)
    text = open(os.path.join(gr, 'exefs', 'is2l-unc.pchtxt')).read()
    secs = sections_of(text)
    check(f'{game} pchtxt: {len(secs)} sections, all enabled, titles under 11 characters',
          all(e and title and len(title) < 11 for title, e, _ in secs) and len(secs) == len(m['sections']))
    spans = sorted((a, a + len(d), title) for title, _, rows in secs for a, d in rows)
    over = [(x, y) for x, y in zip(spans, spans[1:]) if y[0] < x[1]]
    check(f'{game} pchtxt: no two patch rows write the same address ({len(spans)} rows)', not over)
    img, segs, bid = nso.load(os.path.join(ext, 'exefs', 'main'))
    check(f'{game} clean main {hashlib.sha1(bytes(img)).hexdigest()[:12]}', hashlib.sha1(bytes(img)).hexdigest() == m['main']['clean_sha1'])
    p = bytearray(img)
    for _, _, rows in secs:
        for a, d in rows:
            p[a:a + len(d)] = d
    check(f'{game} pchtxt re-applied to clean main matches {m["main"]["result_sha1"][:12]}', hashlib.sha1(bytes(p)).hexdigest() == m['main']['result_sha1'])
    q = bytearray(img)
    ip = open(os.path.join(gr, 'ips', f'{t["bid"]}.ips'), 'rb').read()
    i = 5
    while ip[i:i + 4] != b'EEOF':
        o, n = struct.unpack('>IH', ip[i:i + 6]); i += 6
        q[o - 0x100:o - 0x100 + n] = ip[i:i + n]; i += n
    check(f'{game} IPS32 re-applied to clean main gives the same image', q == p)
    src_rows = {}
    for key, fn in (('Forme', lambda: U.find_one(os.path.join(U.REPO, 'gen8_swsh', t['tid'], 'FormePersist'), '.pchtxt')),
                    ('NoClause', lambda: U.find_one(os.path.join(U.REPO, 'gen8_swsh', t['tid'], 'NoTowerClause'), '.pchtxt')),
                    ('DynaCandy', lambda: U.find_one(os.path.join(U.REPO, 'gen8_swsh', t['tid'], 'DynamaxCandyAll'), '.pchtxt')),
                    ('CatchEvery', lambda: U.find_one(os.path.join(U.REPO, 'gen8_swsh', t['tid'], 'CatchEvery'), '.pchtxt')),
                    ('Level255', lambda: U.find_one(U.addon_layer(game, 'LEVEL255'), '.pchtxt')),
                    ('EvTotal', lambda: U.find_one(U.addon_layer(game, 'EVTOTAL'), '.pchtxt')),
                    ('Fac255', lambda: U.find_one(U.addon_layer(game, 'FACILITY255'), '.pchtxt')),
                    ('LiveCore', lambda: U.find_one(os.path.join(U.addon_layer(game, 'FACILITYHACKMONS'), 'emulator', t['tid'], 'is2l-unc-livegen'), '.pchtxt')),
                    ('FacHackmon', lambda: U.find_one(os.path.join(U.addon_layer(game, 'FACILITYHACKMONS'), 'emulator', t['tid'], 'is2l-unc-live-facility'), '.pchtxt'))):
        src_rows[key] = U.read_pchtxt(open(fn()).read())[1]
    pk = U.read_pack(os.path.join(U.REPO, 'addons', f'switch-{game}', 'packs', 'REMATCH.is2lpack'))
    src_rows['RematchHk'] = U.read_pchtxt(pk['exefs/is2l-unc-live-rematch.pchtxt'][1].decode())[1]
    src_rows['RematchIds'] = U.read_pchtxt(pk['exefs/is2l-unc-rematch.pchtxt'][1].decode())[1]
    pce = 'PCEVENTS' in m['blocks']
    if pce:
        pd = os.path.join(U.REPO, 'gen8_swsh', 'pcevents', t['tid'], 'exefs')
        ps = U.read_sections(open(os.path.join(pd, 'pcevents.pchtxt')).read())
        old_stubs = sorted(a for a, d in src_rows['LiveCore'] if len(d) == 8)
        src_rows['LiveCore'] = ps['LiveCore']
        src_rows['PcEvents'] = ps['PcEvents']
        stubs = sorted(a for a, d in ps['LiveCore'] if len(d) == 8)
        check(f'{game} PCEVENTS core keeps the four LIVE stubs where the hook rows expect them', stubs == old_stubs)
        tg = []
        for key in ('FacHackmon', 'RematchHk', 'PcEvents'):
            for a, d in src_rows[key]:
                w = struct.unpack('<I', d[:4])[0]
                if len(d) == 4 and w >> 26 == 0x25:
                    o = w & 0x3FFFFFF
                    tg.append(a + ((o - 0x4000000 if o & 0x2000000 else o) << 2))
        ev_stub = [a for a, d in ps['PcEvents'] if len(d) == 8]
        check(f'{game} every LIVE hook row calls a stub ({len(tg)} hooks)', len(tg) == 5 and set(tg) == set(stubs + ev_stub))
    for title, _, rows in secs:
        check(f'{game} section {title}: rows equal its source patch', src_rows.get(title) == rows)
    sub = open(os.path.join(gr, 'exefs', 'subsdk9'), 'rb').read()
    if pce:
        check(f'{game} subsdk9 is the PCEVENTS build of the LIVE module', sub == open(os.path.join(pd, 'subsdk9'), 'rb').read())
    else:
        check(f'{game} subsdk9 is the LIVE module FACILITYHACKMONS and REMATCH both ship', sub == pk['exefs/subsdk9'][1] == open(
            os.path.join(U.addon_layer(game, 'FACILITYHACKMONS'), 'atmosphere', 'contents', t['tid'], 'exefs', 'subsdk9'), 'rb').read())
    return m, bytes(img), bytes(p)


def romfs_final(game, ext, root, target):
    t = U.GAMES[game]
    gr = os.path.join(root, t['tid'])
    m = json.load(open(os.path.join(gr, 'MANIFEST.json')))
    r = m['romfs'][target]
    b = open(os.path.join(gr, r['path']), 'rb').read()
    return U.bps_apply(b, open(os.path.join(ext, target), 'rb').read()) if r['kind'] == 'bps' else b


def decode_mon(b):
    return dict(nature=b[1], level=struct.unpack_from('<H', b, 0xA)[0], species=struct.unpack_from('<H', b, 0xC)[0],
                form=struct.unpack_from('<H', b, 0xE)[0], item=struct.unpack_from('<H', b, 0x10)[0],
                moves=list(struct.unpack_from('<4H', b, 0x12)), ivs=struct.unpack_from('<I', b, 0x1C)[0], slot=(b[0] >> 4) & 3)


def gym_readback(game, ext, root):
    d = json.load(open(os.path.join(U.REPO, 'block-sources', 'shared', 'gymteams', 'data', game, 'gym.json')))
    for l in d['leaders']:
        for i in U.GYM_IDS[l['key']]:
            td = romfs_final(game, ext, root, f'romfs/bin/trainer/trainer_data/trainer_data_{i:03d}.bin')
            tp = romfs_final(game, ext, root, f'romfs/bin/trainer/trainer_poke/trainer_poke_{i:03d}.bin')
            rd = open(os.path.join(ext, f'romfs/bin/trainer/trainer_data/trainer_data_{i:03d}.bin'), 'rb').read()
            ok = td[3] == 6 and td[:3] == rd[:3] and td[4:] == rd[4:] and len(tp) == 6 * 0x20
            got = [decode_mon(tp[k * 0x20:(k + 1) * 0x20]) for k in range(len(tp) // 0x20)]
            want = [dict(nature=mm['nature']['id'], level=U.GYM_LEVEL, species=mm['species']['id'], form=0, item=(mm['item'] or {}).get('id', 0),
                         moves=([x['id'] for x in mm['moves']] + [0] * 4)[:4],
                         ivs=sum(mm['ivs'][s] << (5 * n) for n, s in enumerate(['hp', 'atk', 'def', 'spe', 'spa', 'spd'])),
                         slot=(mm['ability_natural']['slot'] + 1) & 3) for mm in l['team']]
            check(f'{game} gym {l["key"]} trainer {i}: reads back ' + ', '.join(f'{g["species"]}@{g["item"]} Lv{g["level"]}' for g in got),
                  ok and got == want)


def rematch_sim(game, ext, root, work):
    sys.path.insert(0, os.path.join(work, 'tools', 'scripts'))
    sys.path.insert(0, os.path.join(U.SG, 'q7blocks', 'tools'))
    import sim_q7 as sim
    import swsh_blocks as SB
    from swshamx import Amx, fnv1_32
    import tempfile
    b = romfs_final(game, ext, root, 'romfs/bin/script/amx/tournament.amx')
    with tempfile.NamedTemporaryFile(suffix='.amx', delete=False) as f:
        f.write(b)
    a = Amx(f.name)
    os.unlink(f.name)
    names = {fnv1_32(n): n for n in ('WorkGet', 'WorkSet', 'WorkAdd', 'GetPublicRand')}
    a.native_names = [names.get(h, '?%x' % h) for h in a.natives]
    rm_c9e8 = 0xAF70 + a.cell(0xAF78)
    rm_battle = 0xFC50 + a.cell(0xFC58)
    rm_result = 0x10500 + a.cell(0x10508)
    p = rm_c9e8 + 8 + 8 + 8 + 16 + 8 + 8
    rm_map = p + a.cell(p + 8)

    class N:
        def __init__(s, works):
            s.w = dict(works); s.log = []
        def __call__(s, name, args):
            s.log.append((name, args))
            if name == 'WorkGet': return s.w.get(args[0], 0)
            if name == 'WorkSet': s.w[args[0]] = args[1]; return 0
            if name == 'WorkAdd': s.w[args[0]] = s.w.get(args[0], 0) + args[1]; return 0
            if name == 'GetPublicRand': return 3 % args[0]
            return 0
    ls = U.ladder(game)
    for k, l in enumerate(ls):
        bad = []
        for won in range(0, 10):
            for r in SB.RETAIL_IDS[l['key']]:
                n = N({SB.WORKS[k]: won})
                _, pri = sim.run(a, rm_map, n, set(), args=(r,))
                want = U.rm_id(k, min(won, 5))
                if pri != want or any(x[0] == 'GetPublicRand' for x in n.log):
                    bad.append((won, r, pri, want))
        lv = []
        for c in range(6):
            tp = romfs_final(game, ext, root, f'romfs/bin/trainer/trainer_poke/trainer_poke_{U.rm_id(k, c):03d}.bin')
            lv.append(sorted({decode_mon(tp[j:j + 0x20])['level'] for j in range(0, len(tp), 0x20)}))
        check(f'{game} REMATCH {l["key"]}: won 0..9 -> team min(won,5) (ids {U.rm_id(k, 0)}..{U.rm_id(k, 5)}), levels {lv}',
              not bad and lv == [[x] for x in U.LADDER])
        tid = U.rm_id(k, 2)
        n = N({SB.WORKS[k]: 2})
        sim.run(a, rm_battle, n, {0x2A58}, args=(tid, 0))
        sim.run(a, rm_result, n, {0x2918, 0x9AB0})
        c3 = n.w[SB.WORKS[k]] == 3
        n.w[SB.WORKS[k]] = 6; n.w[SB.W_LAST] = tid
        sim.run(a, rm_result, n, {0x2918, 0x9AB0})
        check(f'{game} REMATCH {l["key"]}: a win counts 2->3, the counter stops at 6 (then the 255 team stays)', c3 and n.w[SB.WORKS[k]] == 6)
    n = N({}); _, pri = sim.run(a, rm_map, n, set(), args=(104,))
    check(f'{game} REMATCH: other trainer 104 unchanged', pri == 104)
    n = N({SB.W_LAST: 104}); tr, _ = sim.run(a, rm_result, n, {0x2918, 0x9AB0})
    check(f'{game} REMATCH: a retail trainer win counts nothing', not any(x[0] == 'WorkAdd' for x in n.log))
    check(f'{game} REMATCH: the LIVE id range (RematchIds clamp 0x394) covers every picked id',
          max(U.rm_id(k, 5) for k in range(len(ls))) <= U.RM_LAST == 0x394)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--extract', required=True)
    ap.add_argument('--work', required=True)
    ap.add_argument('--root', required=True)
    ap.add_argument('--images')
    ap.add_argument('--recipes')
    a = ap.parse_args()
    sys.path.insert(0, os.path.join(a.work, 'tools', 'scripts'))
    for g in U.GAMES:
        ext = os.path.join(a.extract, g)
        m, clean, patched = game_checks(g, ext, a.root, a.work, a.recipes or os.path.join(a.root, 'recipes'))
        if a.images:
            os.makedirs(a.images, exist_ok=True)
            open(os.path.join(a.images, f'{g}.main.bin'), 'wb').write(clean)
            open(os.path.join(a.images, f'{g}.main.catch.bin'), 'wb').write(patched)
        gym_readback(g, ext, a.root)
        rematch_sim(g, ext, a.root, a.work)
    print('FAILS', len(FAILS))
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    main()
