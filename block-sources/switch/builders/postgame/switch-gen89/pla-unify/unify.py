import os, sys, json, zlib, struct, re, argparse, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SG = os.path.dirname(HERE)
import importlib.util as _iu
_sp = _iu.spec_from_file_location('swsh_unify', os.path.join(SG, 'swsh-unify', 'unify.py'))
SU = _iu.module_from_spec(_sp)
sys.modules['swsh_unify'] = SU
_sp.loader.exec_module(SU)
_tp = _iu.spec_from_file_location('pla_teams', os.path.join(SG, 'pla-v106', 'teams', 'teams.py'))
TEAMS = _iu.module_from_spec(_tp)
_tp.loader.exec_module(TEAMS)

REPO = SU.REPO
TID = '01001F5010DFA000'
BID = 'AEE8F150DDA1B5A838806E1A5EA6827AD9F3C51E'
VER = '1.1.1'
GAME = 'legends-arceus'
ALL_BLOCKS = ['B3', 'LEVEL255', 'EFFORT', 'FACILITY255', 'FACILITYHACKMONS', 'TEAMS', 'REMATCH', 'PCEVENTS', 'RESPAWNPLUS', 'RANKFILTER']
REQUIRES = {'PCEVENTS': ['B3'], 'RESPAWNPLUS': ['B3'], 'FACILITY255': ['LEVEL255'], 'TEAMS': ['LEVEL255'], 'REMATCH': ['LEVEL255']}
TITLES = {'LEVEL255': 'Level255', 'EFFORT': 'Effort', 'LIVECORE': 'LiveCore', 'LIVEHOOK': 'LiveHook'}
P_EE = 'romfs/bin/pokemon/data/poke_event_encount.bin'
P_RC = 'romfs/bin/haxe/release/event/arceuschallenge.blua'
P_SUB199 = 'romfs/bin/event/event_progress/trigger/trigger_quest_sub199.bin'
P_BODY = 'romfs/bin/haxe/release/event/ev_sub199_0000.blua'
P_ADD = 'romfs/bin/pokemon/data/poke_add.bin'
P_PAK = 'romfs/bin/archive/field/resident_release.gfpak'
PLA_WORK = os.environ.get('PLA_WORK', '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89')


def respawnplus(b3_pak):
    import tempfile, subprocess, shutil
    tmp = tempfile.mkdtemp(prefix='pla-respawn-')
    try:
        b3r = os.path.join(PLA_WORK, 'pla-mod', 'work', 'resident')
        chk = os.path.join(tmp, 'b3.gfpak')
        subprocess.run([os.path.join(PLA_WORK, 'tools', 'nxtool.sh'), 'gfpak-repack', os.path.join(PLA_WORK, 'extract', 'pla', 'romfs', 'bin', 'archive', 'field', 'resident_release.gfpak'), b3r, chk], check=True, stdout=subprocess.DEVNULL)
        assert open(chk, 'rb').read() == b3_pak, 'B3 resident dir does not rebuild the B3 gfpak'
        o = os.path.join(tmp, 'out')
        subprocess.run(['bash', os.path.join(SG, 'pla-v106', 'respawn', 'build.sh'), o, b3r], check=True, stdout=subprocess.DEVNULL)
        return open(os.path.join(o, 'resident_release.gfpak'), 'rb').read()
    finally:
        shutil.rmtree(tmp)


def pcevents(b3_sub199):
    import tempfile, subprocess, shutil
    tmp = tempfile.mkdtemp(prefix='pla-pcev-')
    try:
        t = os.path.join(tmp, 'b3_sub199.bin')
        open(t, 'wb').write(b3_sub199)
        o = os.path.join(tmp, 'out')
        subprocess.run(['bash', os.path.join(SG, 'pla-v106', 'events', 'build.sh'), o], check=True, env=dict(os.environ, B3_SUB199=t), stdout=subprocess.DEVNULL)
        r = {k: open(os.path.join(o, os.path.basename(k)), 'rb').read() for k in (P_SUB199, P_BODY, P_ADD)}
        r['cards'] = json.load(open(os.path.join(o, 'work', 'cards.json')))
        r['item_cards'] = json.load(open(os.path.join(o, 'work', 'item_cards.json')))
        return r
    finally:
        shutil.rmtree(tmp)


def layer(block):
    return os.path.join(REPO, 'addons', 'legends-arceus-1-1-1', 'layers', 'addons', GAME, block)


def rank_filter(src):
    eq = struct.pack('<I', 31 | (1 << 6) | (2 << 14) | (4 << 23))
    lb = struct.pack('<I', 3 | (4 << 6))
    rt = struct.pack('<I', 38 | (4 << 6) | (2 << 23))
    hits = [m.start() for m in re.finditer(re.escape(eq) + b'....' + re.escape(lb + rt), src, re.S)]
    assert len(hits) == 1, hits
    o = bytearray(src)
    o[hits[0] + 10] |= 0x80
    return bytes(o), hits[0] + 8


def build(ext, blocks, out, recipe_dir, tag):
    import nso
    sections, files, owner, extra, b3p = [], {}, {}, {}, {}

    def put(block, target, data):
        if target in files:
            raise SystemExit(f'{target} written by {owner[target]} and {block}')
        files[target] = data
        owner[target] = [block]

    def section(key, path):
        bid, rows = SU.read_pchtxt(open(path).read())
        assert bid == BID
        sections.append((key, rows))

    def clean(t):
        return open(os.path.join(ext, t), 'rb').read()

    if 'B3' in blocks:
        z = zipfile.ZipFile(os.path.join(REPO, 'switch-recipes', 'b3-20261202', f'is2l-{GAME}-{VER}-b3-20261202.recipe.zip'))
        pre = f'atmosphere/contents/{TID}/'
        for r in json.loads(z.read(pre + 'is2l-delta/deltas.json'))['deltas']:
            b = SU.bps_apply(z.read(pre + r['patch']), clean(r['target']))
            assert SU.sha1(b) == r['result_sha1']
            put('B3', r['target'], b)
            b3p[r['target']] = z.read(pre + r['patch'])
    if 'RESPAWNPLUS' in blocks:
        files[P_PAK] = respawnplus(files[P_PAK])
        owner[P_PAK] = ['B3', 'RESPAWNPLUS']
        b3p.pop(P_PAK)
    pcev = []
    pcev_items = []
    if 'PCEVENTS' in blocks:
        ev = pcevents(files[P_SUB199])
        for t in (P_SUB199, P_BODY):
            files[t] = ev[t]
            owner[t] = ['B3', 'PCEVENTS']
            b3p.pop(t)
        put('PCEVENTS', P_ADD, ev[P_ADD])
        pcev = ev['cards']
        pcev_items = ev['item_cards']
    if 'LEVEL255' in blocks:
        section('LEVEL255', SU.find_one(os.path.join(layer('LEVEL255'), 'emulator'), '.pchtxt'))
    if 'EFFORT' in blocks:
        section('EFFORT', SU.find_one(os.path.join(layer('EFFORT'), 'emulator'), '.pchtxt'))
    if 'FACILITYHACKMONS' in blocks:
        emu = os.path.join(layer('FACILITYHACKMONS'), 'emulator', TID)
        section('LIVECORE', SU.find_one(os.path.join(emu, 'is2l-unc-livegen'), '.pchtxt'))
        section('LIVEHOOK', SU.find_one(os.path.join(emu, 'is2l-unc-live'), '.pchtxt'))
        extra['subsdk9'] = open(os.path.join(layer('FACILITYHACKMONS'), 'atmosphere', 'contents', TID, 'exefs', 'subsdk9'), 'rb').read()
    fac = [b for b in ('LEVEL255', 'FACILITY255', 'FACILITYHACKMONS') if b in blocks and b != 'LEVEL255']
    if fac:
        name = 'COMBINED-LEVEL255+FACILITY255+FACILITYHACKMONS' if len(fac) == 2 else fac[0]
        if 'FACILITY255' in fac:
            assert 'LEVEL255' in blocks
        p = os.path.join(layer(name), 'atmosphere', 'contents', TID, P_EE + '.bps')
        put('+'.join(fac), P_EE, SU.bps_apply(open(p, 'rb').read(), clean(P_EE)))
    tnotes = {}
    if 'TEAMS' in blocks or 'REMATCH' in blocks:
        tf, tnotes = TEAMS.build(ext, blocks)
        for t in sorted(tf):
            put(tf[t][0], t, tf[t][1])
    n = SU.check_overlap(sections)
    img, segs, bidraw = nso.load(os.path.join(ext, 'exefs', 'main'))
    assert bidraw[:20].hex().upper() == BID
    rows = [r for _, rs in sections for r in rs]
    pimg = bytearray(img)
    for a, d in rows:
        pimg[a:a + len(d)] = d
    root = os.path.join(out, TID)
    man = {'game': GAME, 'title_id': TID, 'build_id': BID, 'blocks': blocks,
           'main': {'clean_sha1': SU.sha1(bytes(img)), 'result_sha1': SU.sha1(bytes(pimg)), 'rows': n},
           'sections': [{'title': TITLES[k], 'block': k, 'rows': len(r), 'bytes': sum(len(d) for _, d in r)} for k, r in sections],
           'exefs': {}, 'romfs': {}, 'optional': {}, 'trainers': tnotes, 'pcevents': pcev, 'pcevents_items': pcev_items}
    os.makedirs(os.path.join(root, 'exefs'))
    out_txt = [f'@nsobid-{BID}', '@flag offset_shift 0x100', '']
    for k, r in sections:
        out_txt += [TITLES[k], '@enabled'] + [f'{a:08X} {d.hex().upper()}' for a, d in r] + ['']
    pch = ('\n'.join(out_txt + ['@stop']) + '\n').encode()
    open(os.path.join(root, 'exefs', 'is2l-unc.pchtxt'), 'wb').write(pch)
    man['exefs']['is2l-unc.pchtxt'] = {'sha1': SU.sha1(pch), 'sha256': SU.sha256(pch), 'size': len(pch)}
    for k, b in extra.items():
        open(os.path.join(root, 'exefs', k), 'wb').write(b)
        man['exefs'][k] = {'sha1': SU.sha1(b), 'sha256': SU.sha256(b), 'size': len(b)}
    os.makedirs(os.path.join(root, 'ips'))
    ip = SU.ips32(rows)
    open(os.path.join(root, 'ips', f'{BID}.ips'), 'wb').write(ip)
    man['ips'] = {'name': f'{BID}.ips', 'sha1': SU.sha1(ip), 'sha256': SU.sha256(ip), 'size': len(ip)}
    rec, deltas = {}, []
    pre = f'atmosphere/contents/{TID}/'
    for t in sorted(files):
        src, data = clean(t), files[t]
        p = b3p[t] if t in b3p else SU.bps_make(src, data)
        assert SU.bps_apply(p, src) == data
        rel = t + '.bps'
        os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
        open(os.path.join(root, rel), 'wb').write(p)
        man['romfs'][t] = {'blocks': owner[t], 'kind': 'bps', 'path': rel, 'source_sha1': SU.sha1(src), 'source_size': len(src),
                           'source_crc32': '%08x' % zlib.crc32(src), 'patch_sha1': SU.sha1(p), 'result_sha1': SU.sha1(data),
                           'result_sha256': SU.sha256(data), 'result_size': len(data)}
        rec[pre + 'is2l-delta/' + rel] = p
        deltas.append({'container': None, 'patch': 'is2l-delta/' + rel, 'result_sha1': SU.sha1(data), 'result_sha256': SU.sha256(data),
                       'source_crc32': '%08x' % zlib.crc32(src), 'source_sha1': SU.sha1(src), 'source_size': len(src), 'target': t})
    if 'RANKFILTER' in blocks:
        src = clean(P_RC)
        data, at = rank_filter(src)
        p = SU.bps_make(src, data)
        rel = 'optional/RankFilter/' + P_RC + '.bps'
        os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
        open(os.path.join(root, rel), 'wb').write(p)
        man['optional']['RankFilter'] = {'enabled': False, 'target': P_RC, 'path': rel, 'instruction_offset': at,
                                         'effect': 'CheckValidCondition returns true for every Reverie challenge and wish, whatever the current challenge rank',
                                         'source_sha1': SU.sha1(src), 'patch_sha1': SU.sha1(p), 'result_sha1': SU.sha1(data), 'result_size': len(data)}
    rec[pre + 'is2l-delta/deltas.json'] = (json.dumps({'schema': 2, 'deltas': deltas}, indent=1, sort_keys=True) + '\n').encode()
    os.makedirs(recipe_dir, exist_ok=True)
    zb = SU.zip_bytes(rec)
    zn = f'is2l-{GAME}-{VER}-{tag}.recipe.zip'
    open(os.path.join(recipe_dir, zn), 'wb').write(zb)
    man['recipe'] = {'name': zn, 'sha1': SU.sha1(zb), 'sha256': SU.sha256(zb), 'size': len(zb)}
    json.dump(man, open(os.path.join(root, 'MANIFEST.json'), 'w'), indent=1, sort_keys=True)
    open(os.path.join(root, 'MANIFEST.json'), 'a').write('\n')
    return man


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--extract', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--recipes', required=True)
    ap.add_argument('--tag', default='unify-20261208')
    ap.add_argument('blocks', nargs='+')
    a = ap.parse_args()
    for b in a.blocks:
        assert b in ALL_BLOCKS, b
        for r in REQUIRES.get(b, []):
            assert r in a.blocks, (b, r)
    if os.path.exists(a.out):
        raise SystemExit('refusing an existing out folder')
    m = build(a.extract, a.blocks, a.out, a.recipes, a.tag)
    print(GAME, 'main', m['main'], 'romfs files', len(m['romfs']), 'recipe', m['recipe']['sha1'])


if __name__ == '__main__':
    main()
