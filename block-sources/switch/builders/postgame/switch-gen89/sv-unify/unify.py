import os, sys, json, zlib, argparse, subprocess, tempfile, shutil, importlib.util, copy

HERE = os.path.dirname(os.path.abspath(__file__))
SG = os.path.dirname(HERE)
import importlib.util as _iu
_sp = _iu.spec_from_file_location('swsh_unify', os.path.join(SG, 'swsh-unify', 'unify.py'))
SU = _iu.module_from_spec(_sp)
sys.modules['swsh_unify'] = SU
_sp.loader.exec_module(SU)

REPO = SU.REPO
WORK = os.environ.get('SV_WORK', '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89')
Z2 = os.path.join(WORK, 'z2-live-l2')
APPTOOLS = os.environ.get('IS2L_UNNERF_TOOLS', '/home/gyarados/AI/is2l-cloud/v105-memcheck/isleep2late-Files/tools/unnerf')
sys.path.insert(0, APPTOOLS)
import trinityfd as T
import deltalib as D

GAMES = {
    'scarlet': dict(tid='0100A3D008C5C000', bid='421C5411B487EB4D049DD065FEC9547773E8E598', ver='3.0.1'),
    'violet': dict(tid='01008F6008C5E000', bid='709BFD66115298640155FCC4979DBA151C7CC79A', ver='3.0.1'),
}
ALL_BLOCKS = ['DENERF', 'CATCHEVERY', 'B3', 'LEVEL255', 'EVTOTAL', 'REMATCH', 'FACILITY255', 'FACILITYHACKMONS', 'GYMTEAMS', 'PCEVENTS']
PE = os.path.join(SG, 'sv-pcevents')
TITLES = {'LEVEL255': 'Level255', 'EVTOTAL': 'EvTotal', 'LIVECORE': 'LiveCore', 'LIVEHOOK': 'LiveHook'}
REQUIRES = {'FACILITY255': ['LEVEL255'], 'REMATCH': ['LEVEL255', 'FACILITYHACKMONS'], 'GYMTEAMS': ['LEVEL255'], 'PCEVENTS': ['B3', 'FACILITYHACKMONS']}

P_PERSONAL = 'romfs/avalon/data/personal_array.bin'
P_POKEDATA = ['romfs/world/data/encount/pokedata/pokedata/pokedata_array.bin',
              'romfs/world/data/encount/pokedata/pokedata_su1/pokedata_su1_array.bin',
              'romfs/world/data/encount/pokedata/pokedata_su2/pokedata_su2_array.bin']
P_MAIN = 'romfs/script/lua/bin/release/main/main.blua'
P_DYN = 'romfs/script/lua/bin/release/main_dynamic/main_dynamic.blua'
P_TRD = 'romfs/world/data/trainer/trdata/trdata_array.bin'
GYM_LEVEL = 255
GYM_IDS = {'katy': 'gym_mushi_leader_01', 'brassius': 'gym_kusa_leader_01', 'iono': 'gym_denki_leader_01',
           'kofu': 'gym_mizu_leader_01', 'larry_gym': 'gym_normal_leader_01', 'ryme': 'gym_ghost_leader_01',
           'tulip': 'gym_esper_leader_01', 'grusha': 'gym_koori_leader_01', 'rika': 'e4_jimen_01',
           'poppy': 'e4_hagane_01', 'larry_e4': 'e4_hikou_01', 'hassel': 'e4_dragon_01', 'champion': 'chairperson_01',
           'kieran': 'brother_02_01'}
GYM_HOOKED = {'nemona': 'rival_07_* is a FACILITYHACKMONS tournament id, so the hook already gives that battle a LIVE team',
              'crispin': 'hono4_02_01 is a REMATCH id', 'amarys': 'hagane4_02_01 is a REMATCH id',
              'lacey': 'fairy4_02_02 is a REMATCH id', 'drayton': 'dragon4_02_01 is a REMATCH id'}


def load(name, path):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def z2():
    os.environ['IS2L_GEN_MODE'] = 'NATIVE'
    for p in (os.path.join(Z2, 'src'), os.path.join(Z2, 'tools')):
        if p not in sys.path:
            sys.path.insert(0, p)
    import sv_blocks, q7build
    return sv_blocks, q7build


def addon_layer(game, block):
    return os.path.join(REPO, 'addons', f'{game}-3-0-1', 'layers', 'addons', game, block)


def clean_inner(game, target):
    p = os.path.join(WORK_CLEAN, game, target[len('romfs/'):])
    return open(p, 'rb').read()


def ladder_hook(text, LADDER, TIERS):
    old = 'local LADDER_TIER = {%s}' % ', '.join(str(TIERS.index(x)) for x in LADDER + [255])
    new = 'local LADDER_TIER = {%s}' % ', '.join(str(TIERS.index(x)) for x in LADDER)
    assert text.count(old) == 1, old
    return text.replace(old, new)


def q7fb(*a):
    subprocess.run([os.path.join(Z2, 'tools', 'q7fb.sh')] + list(a), check=True, stdout=subprocess.DEVNULL)


def tera_id(m, l):
    if l['theme_types'] == 'mixed':
        return m['types'][0]['id']
    return l['theme_types'][0]['id']


class Build:
    def __init__(self, game, ext, blocks, tmp):
        self.game, self.ext, self.blocks, self.tmp = game, ext, blocks, tmp
        g = GAMES[game]
        self.tid, self.bid, self.ver = g['tid'], g['bid'], g['ver']
        self.sections = []
        self.files = {}
        self.owner = {}
        self.extra_exefs = {}
        self.notes = {}

    def put(self, block, target, data, chain=False):
        if target in self.files and not chain:
            raise SystemExit(f'{self.game}: {target} written by {self.owner[target]} and {block}')
        self.files[target] = data
        self.owner.setdefault(target, []).append(block)

    def section(self, key, path):
        bid, rows = SU.read_pchtxt(open(path).read())
        assert bid == self.bid, (key, bid)
        self.sections.append((key, rows))


def b_denerf(B):
    p = os.path.join(B.tmp, 'personal_array.bin')
    open(p, 'wb').write(clean_inner(B.game, P_PERSONAL))
    m = load('sv_denerf', os.path.join(REPO, 'gen9_sv', 'sv_denerf_personal.py'))
    m.apply(p, True)
    B.put('DENERF', P_PERSONAL, open(p, 'rb').read())


def b_catchevery(B):
    m = load('sv_catch', os.path.join(REPO, 'gen9_sv', 'sv_catch_every.py'))
    for t in P_POKEDATA:
        out, targets = m.patch(clean_inner(B.game, t))
        assert targets, t
        B.put('CATCHEVERY', t, out)


def b_b3(B):
    z = os.path.join(REPO, 'switch-recipes', 'b3-20261202', f'is2l-{B.game}-{B.ver}-b3-20261202.recipe.zip')
    import zipfile
    zz = zipfile.ZipFile(z)
    pre = f'atmosphere/contents/{B.tid}/'
    for r in json.loads(zz.read(pre + 'is2l-delta/deltas.json'))['deltas']:
        if r.get('rule') == 'trpfd-loose':
            continue
        assert r['container'] == T.TRPFS
        b = SU.bps_apply(zz.read(pre + r['patch']), clean_inner(B.game, r['target']))
        assert SU.sha1(b) == r['result_sha1']
        B.put('B3', r['target'], b)
        B.notes.setdefault('b3_patch', {})[r['target']] = zz.read(pre + r['patch'])


def b_exefs(B, block):
    B.section(block, SU.find_one(os.path.join(addon_layer(B.game, block), 'emulator'), '.pchtxt'))


def b_live(B):
    lay = addon_layer(B.game, 'FACILITYHACKMONS')
    emu = os.path.join(lay, 'emulator', B.tid)
    B.section('LIVECORE', SU.find_one(os.path.join(emu, 'is2l-unc-livegen'), '.pchtxt'))
    B.section('LIVEHOOK', SU.find_one(os.path.join(emu, 'is2l-unc-live'), '.pchtxt'))
    B.extra_exefs['subsdk9'] = open(os.path.join(lay, 'atmosphere', 'contents', B.tid, 'exefs', 'subsdk9'), 'rb').read()


def b_pcevents(B):
    p = os.path.join(PE, 'tools')
    if p not in sys.path:
        sys.path.insert(0, p)
    import build_pcev as BP
    r = BP.build_core(B.game, os.path.join(B.tmp, 'pcev'))
    keys = [k for k, _ in B.sections]
    i, j = keys.index('LIVECORE'), keys.index('LIVEHOOK')
    assert [a for a, _ in B.sections[i][1]] == [a for a, _ in r['core']]
    assert [(a, bytes(d)) for a, d in B.sections[j][1]] == r['hooks']
    B.notes['pcev_core_retail'] = [(a, bytes(d)) for a, d in B.sections[i][1]]
    B.sections[i] = ('LIVECORE', r['core'])
    B.extra_exefs['subsdk9'] = r['subsdk9']
    B.notes['pcev_lua'] = BP.lua_hook(B.game)
    tab = open(BP.table_path(B.game), 'rb').read()
    B.notes['pcev'] = {'cards': len(BP.cards(B.game)), 'table_sha1': SU.sha1(tab), 'subsdk9_sha1': SU.sha1(r['subsdk9']),
                       'static': '0x%X' % BP.PE_STATIC, 'text_size': '0x%X' % BP.TEXT_SIZE, 'blob': r['facts']['blob']['size'],
                       'core_rows_changed': sum(1 for (a, d), (b, e) in zip(B.notes['pcev_core_retail'], r['core']) if d != e)}


def battle_romfs(B, gym):
    S, Q = z2()
    blocks = [b for b in ('LEVEL255', 'REMATCH', 'FACILITY255', 'FACILITYHACKMONS') if b in B.blocks]
    tj = os.path.join(B.tmp, 'tr.json')
    src = os.path.join(Z2, 'data', B.game, 'C9BA95BBE9B76E05.bin')
    assert open(src, 'rb').read() == clean_inner(B.game, P_TRD)
    q7fb('dump', 'sv-trdata', src, tj)
    j, rm, fh = S.trdata(json.load(open(tj)), B.game, blocks)
    stock = copy.deepcopy(j)
    hook_retail = S.lua_hook(rm, fh)
    hook = ladder_hook(hook_retail, S.LADDER, S.TIERS)
    gym_rows = {}
    if gym:
        d = json.load(open(os.path.join(REPO, 'block-sources', 'shared', 'gymteams', 'data', B.game, 'gym.json')))
        by = {t['TrId']: t for t in j['Table']}
        for l in d['leaders']:
            if l['key'] in GYM_HOOKED:
                continue
            trid = GYM_IDS[l['key']]
            assert trid not in rm and trid not in fh, trid
            t = by[trid]
            for i, m in enumerate(l['team']):
                p = S._poke(m, GYM_LEVEL, {'id': tera_id(m, l)})
                t[f'Poke{i + 1}'] = p
            gym_rows[l['key']] = trid
    out = {}
    for name, jj in (('stock', stock), ('final', j)):
        nj = os.path.join(B.tmp, f'tr.{name}.json'); nb = nj + '.bin'
        json.dump(jj, open(nj, 'w'))
        q7fb('build', 'sv-trdata', nj, nb)
        out[name] = open(nb, 'rb').read()
    B.notes['trdata_stock'] = out['stock']
    B.notes['gym'] = gym_rows
    B.notes['hook_retail'] = hook_retail
    B.notes['hook'] = hook
    B.put('REMATCH+FACILITY255+FACILITYHACKMONS', P_TRD, out['stock'])
    if gym:
        B.put('GYMTEAMS', P_TRD, out['final'], chain=True)
    b3blua = os.path.join(WORK, 'sv-work', 'build-sv-b3-20261202', 'main_dynamic.blua')
    assert open(b3blua, 'rb').read() == B.files[P_DYN]
    B.notes['dyn_retail_hook'] = Q.sv_main_dynamic(hook_retail)
    if 'pcev_lua' in B.notes:
        B.put('REMATCH+FACILITYHACKMONS+PCEVENTS', P_DYN, Q.sv_main_dynamic(B.notes['pcev_lua'] + hook), chain=True)
    else:
        B.put('REMATCH+FACILITYHACKMONS', P_DYN, Q.sv_main_dynamic(hook), chain=True)


def build(game, ext, blocks, out, recipe_dir, tag, tmp):
    B = Build(game, ext, blocks, tmp)
    for blk in blocks:
        for need in REQUIRES.get(blk, []):
            if need not in blocks:
                raise SystemExit(f'{blk} needs {need}')
    if 'DENERF' in blocks: b_denerf(B)
    if 'CATCHEVERY' in blocks: b_catchevery(B)
    if 'B3' in blocks: b_b3(B)
    if 'LEVEL255' in blocks: b_exefs(B, 'LEVEL255')
    if 'EVTOTAL' in blocks: b_exefs(B, 'EVTOTAL')
    if 'FACILITYHACKMONS' in blocks: b_live(B)
    if 'PCEVENTS' in blocks: b_pcevents(B)
    if {'REMATCH', 'FACILITYHACKMONS', 'FACILITY255'} & set(blocks):
        assert 'B3' in blocks
        battle_romfs(B, 'GYMTEAMS' in blocks)
    n = SU.check_overlap(B.sections)
    import nso
    img, segs, bidraw = nso.load(os.path.join(ext, 'exefs', 'main'))
    assert bidraw[:20].hex().upper() == B.bid
    rows = [r for _, rs in B.sections for r in rs]
    pimg = bytearray(img)
    for a, d in rows:
        pimg[a:a + len(d)] = d
    root = os.path.join(out, B.tid)
    man = {'game': game, 'title_id': B.tid, 'build_id': B.bid, 'blocks': blocks,
           'main': {'clean_sha1': SU.sha1(bytes(img)), 'result_sha1': SU.sha1(bytes(pimg)), 'rows': n},
           'sections': [{'title': TITLES[k], 'block': k, 'rows': len(r), 'bytes': sum(len(d) for _, d in r)} for k, r in B.sections],
           'exefs': {}, 'romfs': {}, 'pcevents': B.notes.get('pcev', {}), 'gym': B.notes.get('gym', {}), 'gym_not_written': {k: v for k, v in GYM_HOOKED.items()} if 'GYMTEAMS' in blocks else {}}
    ex = os.path.join(root, 'exefs')
    os.makedirs(ex)
    titled = [(k, r) for k, r in B.sections]
    pch = merged(B.bid, titled).encode()
    open(os.path.join(ex, 'is2l-unc.pchtxt'), 'wb').write(pch)
    man['exefs']['is2l-unc.pchtxt'] = {'sha1': SU.sha1(pch), 'sha256': SU.sha256(pch), 'size': len(pch)}
    for name, b in sorted(B.extra_exefs.items()):
        open(os.path.join(ex, name), 'wb').write(b)
        man['exefs'][name] = {'sha1': SU.sha1(b), 'sha256': SU.sha256(b), 'size': len(b)}
    os.makedirs(os.path.join(root, 'ips'))
    ip = SU.ips32(rows)
    open(os.path.join(root, 'ips', f'{B.bid}.ips'), 'wb').write(ip)
    man['ips'] = {'name': f'{B.bid}.ips', 'sha1': SU.sha1(ip), 'sha256': SU.sha256(ip), 'size': len(ip)}
    rec, deltas = {}, []
    pre = f'atmosphere/contents/{B.tid}/'
    for target in sorted(B.files):
        data = B.files[target]
        src = clean_inner(game, target)
        b3p = B.notes.get('b3_patch', {}).get(target)
        if b3p is not None and SU.bps_apply(b3p, src) == data:
            p = b3p
        else:
            p = D.bps_encode(src, data)
        assert SU.bps_apply(p, src) == data
        rel = target + '.bps'
        op = os.path.join(root, rel)
        os.makedirs(os.path.dirname(op), exist_ok=True)
        open(op, 'wb').write(p)
        man['romfs'][target] = {'blocks': B.owner[target], 'kind': 'bps', 'container': T.TRPFS, 'path': rel,
                                'source_sha1': SU.sha1(src), 'source_size': len(src), 'source_crc32': '%08x' % zlib.crc32(src),
                                'patch_sha1': SU.sha1(p), 'result_sha1': SU.sha1(data), 'result_sha256': SU.sha256(data), 'result_size': len(data)}
        rec[pre + 'is2l-delta/' + rel] = p
        deltas.append({'container': T.TRPFS, 'patch': 'is2l-delta/' + rel, 'result_sha1': SU.sha1(data), 'result_sha256': SU.sha256(data),
                       'source_crc32': '%08x' % zlib.crc32(src), 'source_sha1': SU.sha1(src), 'source_size': len(src), 'target': target})
    fd_src = open(os.path.join(ext, T.TRPFD), 'rb').read()
    inner = sorted(T.inner_path(t) for t in B.files)
    fd = T.loose(fd_src, [T.fnv(x) for x in inner])
    rule = T.rule_json([T.fnv(x) for x in inner], {'crc32': '%08x' % zlib.crc32(fd_src), 'sha1': SU.sha1(fd_src), 'size': len(fd_src)},
                       {'sha1': SU.sha1(fd), 'sha256': SU.sha256(fd), 'size': len(fd)}, names=inner)
    rb = (json.dumps(rule, indent=1, sort_keys=True) + '\n').encode()
    rel = T.TRPFD + '.loose.json'
    os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
    open(os.path.join(root, rel), 'wb').write(rb)
    man['romfs'][T.TRPFD] = {'blocks': sorted({b for t in B.files for b in B.owner[t]}), 'kind': 'trpfd-loose', 'path': rel,
                             'source_sha1': SU.sha1(fd_src), 'source_size': len(fd_src), 'source_crc32': '%08x' % zlib.crc32(fd_src),
                             'result_sha1': SU.sha1(fd), 'result_sha256': SU.sha256(fd), 'result_size': len(fd), 'loose': inner}
    rec[pre + 'is2l-delta/' + rel] = rb
    deltas.append({'container': None, 'patch': 'is2l-delta/' + rel, 'result_sha1': SU.sha1(fd), 'result_sha256': SU.sha256(fd), 'rule': T.RULE,
                   'source_crc32': '%08x' % zlib.crc32(fd_src), 'source_sha1': SU.sha1(fd_src), 'source_size': len(fd_src), 'target': T.TRPFD})
    rec[pre + 'is2l-delta/deltas.json'] = (json.dumps({'schema': 2, 'deltas': sorted(deltas, key=lambda r: r['target'])}, indent=1, sort_keys=True) + '\n').encode()
    if recipe_dir:
        os.makedirs(recipe_dir, exist_ok=True)
        zb = SU.zip_bytes(rec)
        zn = f'is2l-{game}-{B.ver}-{tag}.recipe.zip'
        open(os.path.join(recipe_dir, zn), 'wb').write(zb)
        man['recipe'] = {'name': zn, 'sha1': SU.sha1(zb), 'sha256': SU.sha256(zb), 'size': len(zb)}
    aux = os.path.join(out, 'aux', game)
    os.makedirs(aux, exist_ok=True)
    for k in ('hook', 'hook_retail', 'pcev_lua'):
        if k in B.notes:
            open(os.path.join(aux, k + '.lua'), 'w').write(B.notes[k])
    for k in ('trdata_stock', 'dyn_retail_hook'):
        if k in B.notes:
            open(os.path.join(aux, k + '.bin'), 'wb').write(B.notes[k])
    json.dump(man, open(os.path.join(root, 'MANIFEST.json'), 'w'), indent=1, sort_keys=True)
    open(os.path.join(root, 'MANIFEST.json'), 'a').write('\n')
    return man


def merged(bid, sections, disabled=()):
    out = [f'@nsobid-{bid}', '@flag offset_shift 0x100', '']
    for key, rows in sections:
        out.append(TITLES[key])
        out.append('@disabled' if key in disabled else '@enabled')
        out += [f'{a:08X} {d.hex().upper()}' for a, d in rows]
        out.append('')
    out.append('@stop')
    return '\n'.join(out) + '\n'


WORK_CLEAN = None


def main():
    global WORK_CLEAN
    ap = argparse.ArgumentParser()
    ap.add_argument('--extract', required=True)
    ap.add_argument('--clean', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--recipes')
    ap.add_argument('--tag', default='unify-20261209')
    ap.add_argument('--game', action='append')
    ap.add_argument('blocks', nargs='+')
    a = ap.parse_args()
    WORK_CLEAN = a.clean
    sys.path.insert(0, os.path.join(WORK, 'tools', 'scripts'))
    for b in a.blocks:
        assert b in ALL_BLOCKS, b
    if os.path.exists(a.out):
        raise SystemExit('refusing an existing out folder')
    for g in a.game or list(GAMES):
        with tempfile.TemporaryDirectory() as tmp:
            m = build(g, os.path.join(a.extract, g), a.blocks, a.out, a.recipes, a.tag, tmp)
        print(g, 'main', m['main'], 'romfs files', len(m['romfs']), 'recipe', m.get('recipe', {}).get('sha1'))


if __name__ == '__main__':
    main()
