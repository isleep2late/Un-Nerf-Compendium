#!/usr/bin/env python3
"""build_layers.py <coredir> <out> - LIVE (default) / POOL add-ons for Sword/Shield, BDSP, Let's Go (+ Polished hack).
UNTESTED DRAFT. Writes only under <out> (refuses an existing folder). Source add-ons (read only):
  swsh-q8/out-20261202-q8b/layers/addons/<game>, bdsp-q8/out-20261202-q8/layers/addons/<game>,
  lgpe-q8/out-20261202-q8/<retail|hack>/layers/<game> (+ addons/<game>/addons.json).
Per game:
  REMATCH            LIVE: the POOL files + is2l-unc-rematch id-clamp fix (SwSh, Let's Go; BDSP's own rows kept)
                     + is2l-unc-live-rematch (hook) + the LIVE core (is2l-unc-livegen IPS + exefs/subsdk9)
  REMATCH@POOL       the POOL files + the id-clamp fix (the baked teams, as built before)
  FACILITYHACKMONS   LIVE: the POOL files (SwSh: the tower table re-stored with every field, same values)
                     + is2l-unc-live-facility (hooks) + the LIVE core
  FACILITYHACKMONS@POOL  the POOL folder unchanged
The core files are byte-identical in every LIVE add-on of a game, so LIVE add-ons stack without a COMBINED layer.
Every other add-on and COMBINED layer is copied unchanged."""
import os, sys, json, struct, hashlib, shutil, itertools, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_cfg as C, ips

SRC = {
    'sword': ('swsh', f'{C.SG}/swsh-q8/out-20261202-q8b/layers/addons/sword', f'{C.SG}/swsh-q8/out-20261202-q8b/layers/addons/sword/addons.json'),
    'shield': ('swsh', f'{C.SG}/swsh-q8/out-20261202-q8b/layers/addons/shield', f'{C.SG}/swsh-q8/out-20261202-q8b/layers/addons/shield/addons.json'),
    'bd': ('bdsp', f'{C.SG}/bdsp-q8/out-20261202-q8/layers/addons/bd', f'{C.SG}/bdsp-q8/out-20261202-q8/layers/addons/bd/addons.json'),
    'sp': ('bdsp', f'{C.SG}/bdsp-q8/out-20261202-q8/layers/addons/sp', f'{C.SG}/bdsp-q8/out-20261202-q8/layers/addons/sp/addons.json'),
    'lgp': ('lgpe', f'{C.SG}/lgpe-q8/out-20261202-q8/retail/layers/lgp', f'{C.SG}/lgpe-q8/out-20261202-q8/retail/layers/addons/lgp/addons.json'),
    'lge': ('lgpe', f'{C.SG}/lgpe-q8/out-20261202-q8/retail/layers/lge', f'{C.SG}/lgpe-q8/out-20261202-q8/retail/layers/addons/lge/addons.json'),
    'lgp-hack': ('lgpe', f'{C.SG}/lgpe-q8/out-20261202-q8/hack/layers/lgp', f'{C.SG}/lgpe-q8/out-20261202-q8/hack/layers/addons/lgp/addons.json'),
    'lge-hack': ('lgpe', f'{C.SG}/lgpe-q8/out-20261202-q8/hack/layers/lge', f'{C.SG}/lgpe-q8/out-20261202-q8/hack/layers/addons/lge/addons.json'),
}
BDSP_BASE = {'bd': '/home/gyarados/AI/is2l-cloud/unc-gbjp/unc/bdsp/BrilliantDiamond/exefs/94CEAE325C205C4B9D6F7235552F28FD.ips',
             'sp': '/home/gyarados/AI/is2l-cloud/unc-gbjp/unc/bdsp/ShiningPearl/exefs/38F59CBDA2EB9C44B72F94C4D25935A2.ips'}
TOWER = 'romfs/bin/field/param/battle_tower/battle_tower_poke_table.bin'

def sha1(b): return hashlib.sha1(b).hexdigest()
def core_game(g): return g.replace('-hack', '')


def files_of(folder):
    out = {}
    for dp, dn, fn in os.walk(folder):
        for f in fn:
            p = os.path.join(dp, f); r = os.path.relpath(p, folder)
            if r == 'SHA1SUMS' or r == 'addons.json': continue
            out[r] = p
    return out


def ips_name(src_folder_files):
    """the IPS file name the source lane used for this game's build id (exefs_patches/<name>/<BID>.ips)"""
    for r in src_folder_files:
        if r.startswith('atmosphere/exefs_patches/') and r.endswith('.ips'):
            return os.path.basename(r)
    return None


def pchtxt(bid, rows, title):
    L = [f'# {title}', f'@nsobid-{bid}', '@flag offset_shift 0x100', '', '@enabled']
    for a, d in rows: L.append(f'{a:08X} {d.hex().upper()}')
    L.append('@stop'); return ('\n'.join(L) + '\n').encode()


def live_files(game, coredir, ipsfile, bid_pch):
    """LIVE delta files per block, computed from build/core (rows.json, subsdk9) - not from any add-on folder."""
    cg = core_game(game); d = os.path.join(coredir, cg)
    rows = json.load(open(os.path.join(d, 'rows.json')))
    tid = C.GAMES[cg]['tid']
    R = lambda L: [(r['addr'], bytes.fromhex(r['data'])) for r in L]
    def ipsb(rr):
        t = tempfile.mktemp(); ips.write(t, rr); b = open(t, 'rb').read(); os.unlink(t); return b
    core = {f'atmosphere/exefs_patches/is2l-unc-livegen/{ipsfile}': ipsb(R(rows['core'])),
            f'atmosphere/contents/{tid}/exefs/subsdk9': open(os.path.join(d, 'subsdk9'), 'rb').read(),
            f'emulator/{tid}/is2l-unc-livegen/exefs/{bid_pch}.pchtxt': pchtxt(bid_pch, R(rows['core']), 'is2l UNC LIVE core'),
            f'emulator/{tid}/is2l-unc-livegen/exefs/subsdk9': open(os.path.join(d, 'subsdk9'), 'rb').read()}
    out = {'core': core, 'REMATCH': {}, 'FACILITYHACKMONS': {}, 'clamp': {}}
    for blk, L in rows['hooks'].items():
        nm = 'is2l-unc-live-' + ('rematch' if blk == 'REMATCH' else 'facility')
        out[blk][f'atmosphere/exefs_patches/{nm}/{ipsfile}'] = ipsb(R(L))
        out[blk][f'emulator/{tid}/{nm}/exefs/{bid_pch}.pchtxt'] = pchtxt(bid_pch, R(L), f'is2l UNC LIVE {blk} hooks')
    if rows['clamp']:
        out['clamp'][f'atmosphere/exefs_patches/is2l-unc-rematch/{ipsfile}'] = ipsb(R(rows['clamp']))
        out['clamp'][f'emulator/{tid}/is2l-unc-rematch/exefs/{bid_pch}.pchtxt'] = pchtxt(bid_pch, R(rows['clamp']), 'is2l UNC REMATCH trainer id range')
    if C.GAMES[cg]['fam'] == 'swsh':
        out['tower'] = {f'atmosphere/contents/{tid}/{TOWER}': open(os.path.join(d, 'battle_tower_poke_table.live.bin'), 'rb').read()}
    return out, rows


def write_folder(folder, files):
    os.makedirs(folder)
    for r, src in sorted(files.items()):
        p = os.path.join(folder, r); os.makedirs(os.path.dirname(p), exist_ok=True)
        if isinstance(src, bytes): open(p, 'wb').write(src)
        else:
            try: os.link(src, p)
            except OSError: shutil.copyfile(src, p)
    lines = ''.join(f'{sha1(open(os.path.join(folder, r), "rb").read())}  {r}\n' for r in sorted(files))
    open(os.path.join(folder, 'SHA1SUMS'), 'w').write(lines)
    return sha1(lines.encode())


def content(src): return src if isinstance(src, bytes) else open(src, 'rb').read()


def tree_sha1(files):
    return sha1(''.join(f'{sha1(content(files[r]))}  {r}\n' for r in sorted(files)).encode())


def overlay(layers):
    """layers: list of {path: src}; later wins only if a COMBINED layer; two singles with one path must agree"""
    T = {}; coll = set(); comb = set()
    for kind, L in layers:
        for r, s in L.items():
            if r in T and kind != 'combined' and content(T[r]) != content(s):
                coll.add(r)
            if kind == 'combined': comb.add(r)
            T[r] = s
    if coll - comb:
        raise SystemExit(f'collision without a combined layer: {sorted(coll - comb)}')
    return T


def patched_main(game, tree, base_ips=None):
    cg = core_game(game)
    img, te, bid = C.load(cg)
    img = bytearray(img); owner = {}
    all_rows = []
    if base_ips: all_rows += [('base', o, d) for o, d in ips.read(base_ips)]
    for r in sorted(tree):
        if r.startswith('atmosphere/exefs_patches/') and r.endswith('.ips'):
            t = tempfile.mktemp(); open(t, 'wb').write(content(tree[r]))
            all_rows += [(r, o, d) for o, d in ips.read(t)]; os.unlink(t)
    for src, o, d in all_rows:
        for k in range(len(d)):
            if o + k in owner and owner[o + k][0] != src and img[o + k] != d[k]:
                raise SystemExit(f'{game}: {src} overlaps {owner[o + k][0]} at 0x{o + k:x}')
            owner[o + k] = (src, d[k])
        img[o:o + len(d)] = d
    return sha1(bytes(img))


def build_game(game, coredir, out, sig_rows, summary):
    fam, sdir, sjson = SRC[game]
    cg = core_game(game)
    A = json.load(open(sjson))
    bidfull = A['main_build_id']
    tid = A['title_id']
    srcfolders = {}
    for a in A['addons']:
        fo = a['folder']
        # the folder paths in each addons.json are relative to the lane's out root
        root = os.path.dirname(os.path.dirname(os.path.dirname(sdir))) if fam != 'lgpe' else os.path.dirname(os.path.dirname(os.path.dirname(sdir)))
        p = os.path.join(root, fo)
        if not os.path.isdir(p): p = os.path.join(sdir, os.path.basename(fo))
        assert os.path.isdir(p), (game, fo)
        srcfolders[a['block']] = (a, files_of(p))
    ipsfile = None
    for a, F in srcfolders.values():
        ipsfile = ipsfile or ips_name(F)
    if ipsfile is None: ipsfile = bidfull + '.ips'
    bid_pch = ipsfile[:-4]
    L, rows = live_files(game, coredir, ipsfile, bid_pch)
    lay = os.path.join(out, 'layers', game)
    newA = {k: v for k, v in A.items() if k not in ('addons', 'proofs', 'real_copies')}
    newA['live_note'] = ('REMATCH and FACILITYHACKMONS have two variants: LIVE (default; the team/set is generated in the game at '
                         'battle start by the is2l livegen module from the game\'s own RNG) and POOL (the baked teams/sets as '
                         'built before). Install one variant per block. LIVE add-ons share the core files byte for byte.')
    newA['source_addons_json'] = sjson
    entries = []; folders = {}
    for blk, (a, F) in srcfolders.items():
        a2 = dict(a)
        if blk == 'REMATCH':
            pool = dict(F); pool.update(L['clamp'])
            live = dict(pool); live.update(L['REMATCH']); live.update(L['core'])
            for var, files in (('LIVE', live), ('POOL', pool)):
                name = 'REMATCH' if var == 'LIVE' else 'REMATCH@POOL'
                folders[name] = files
                e = dict(a2); e.update({'block': 'REMATCH', 'variant': var, 'default': var == 'LIVE',
                                        'folder': f'layers/{game}/{name}', 'files': sorted(files),
                                        'sha1': write_folder(os.path.join(lay, name), files)})
                e['variant_note'] = 'install exactly one of REMATCH (LIVE) / REMATCH@POOL'
                entries.append(e)
        elif blk == 'FACILITYHACKMONS' and 'FACILITYHACKMONS' in L and L['FACILITYHACKMONS']:
            pool = dict(F)
            live = dict(F)
            if 'tower' in L:
                for r in list(live):
                    if r.endswith(TOWER): del live[r]
                live.update(L['tower'])
            live.update(L['FACILITYHACKMONS']); live.update(L['core'])
            for var, files in (('LIVE', live), ('POOL', pool)):
                name = 'FACILITYHACKMONS' if var == 'LIVE' else 'FACILITYHACKMONS@POOL'
                folders[name] = files
                e = dict(a2); e.update({'block': 'FACILITYHACKMONS', 'variant': var, 'default': var == 'LIVE',
                                        'folder': f'layers/{game}/{name}', 'files': sorted(files),
                                        'sha1': write_folder(os.path.join(lay, name), files)})
                e['variant_note'] = 'install exactly one of FACILITYHACKMONS (LIVE) / FACILITYHACKMONS@POOL'
                entries.append(e)
        else:
            name = os.path.basename(a['folder'])
            folders[name] = F
            e = dict(a2); e.update({'folder': f'layers/{game}/{name}', 'sha1': write_folder(os.path.join(lay, name), F)})
            entries.append(e)
    newA['addons'] = entries
    # ---------------------------------------------------------------- proofs
    singles = [e['block'] for e in A['addons'] if e.get('kind', 'single add-on') == 'single add-on']
    combos = {e['block'].replace('COMBINED-', ''): os.path.basename(e['folder']) for e in A['addons'] if e.get('kind') != 'single add-on'}
    lb = [b for b in ('REMATCH', 'FACILITYHACKMONS') if b in singles]
    others = [b for b in singles if b not in lb]
    pairs = []
    if 'REMATCH' in singles and 'LEVEL255' in singles: pairs.append(['LEVEL255', 'REMATCH'])
    if len(lb) == 2: pairs.append(['REMATCH', 'FACILITYHACKMONS'])
    for b in others:
        if len(pairs) >= 3: break
        cand = [lb[-1], b]
        if cand not in pairs and sorted(cand) != sorted(pairs[0]): pairs.append(cand)
    sets = [[b] for b in singles] + pairs + [singles]
    base = BDSP_BASE.get(cg)
    proofs = []
    for S in sets:
        for var in ('LIVE', 'POOL'):
            if var == 'POOL' and not any(b in lb for b in S): continue
            def fold(b):
                return b if (b not in lb or var == 'LIVE') else b + '@POOL'
            req = set(S)
            for bset, cname in combos.items():
                if set(bset.split('+')) <= req: pass
            layers = [('single', folders[fold(b)]) for b in S]
            layers += [('combined', folders[cname]) for bset, cname in sorted(combos.items(), key=lambda kv: (len(kv[0].split('+')), kv[0])) if set(bset.split('+')) <= req]
            T = overlay(layers)
            # independent source: the source lane's own folders for S + the LIVE delta from build/core
            src_layers = [('single', srcfolders[b][1]) for b in S]
            src_layers += [('combined', files_of(os.path.join(sdir, cname)) if os.path.isdir(os.path.join(sdir, cname)) else srcfolders['COMBINED-' + bset][1] if 'COMBINED-' + bset in srcfolders else srcfolders[bset][1])
                           for bset, cname in sorted(combos.items(), key=lambda kv: (len(kv[0].split('+')), kv[0])) if set(bset.split('+')) <= req]
            Ts = overlay(src_layers)
            if 'REMATCH' in S: Ts.update(L['clamp'])
            if var == 'LIVE':
                for b in S:
                    if b in lb and L.get(b): Ts.update(L[b]); Ts.update(L['core'])
                    if b == 'FACILITYHACKMONS' and 'tower' in L: Ts.update(L['tower'])
            t1, t2 = tree_sha1(T), tree_sha1(Ts)
            m1 = patched_main(game, T, base); m2 = patched_main(game, Ts, base)
            # real copy, both orders
            rc = []
            for order in (S, list(reversed(S))):
                with tempfile.TemporaryDirectory(dir=os.path.join(C.W, 'build')) as tmp:
                    for b in order:
                        shutil.copytree(os.path.join(lay, fold(b)), tmp, dirs_exist_ok=True, ignore=shutil.ignore_patterns('SHA1SUMS'))
                    for bset, cname in sorted(combos.items(), key=lambda kv: (len(kv[0].split('+')), kv[0])):
                        if set(bset.split('+')) <= req:
                            shutil.copytree(os.path.join(lay, cname), tmp, dirs_exist_ok=True, ignore=shutil.ignore_patterns('SHA1SUMS'))
                    rc.append(tree_sha1(files_of(tmp)))
            ok = t1 == t2 and m1 == m2 and all(x == t1 for x in rc)
            proofs.append({'set': S, 'variant': var, 'layered_tree_sha1': t1, 'source_tree_sha1': t2, 'copy_tree_sha1': rc,
                           'patched_main_sha1': m1, 'source_patched_main_sha1': m2, 'ok': ok})
            assert ok, proofs[-1]
    newA['proofs'] = proofs
    newA['proofs_note'] = ('layered = overlay of this folder\'s add-ons (+COMBINED when all its blocks are on); source = the '
                           'source lane\'s add-ons + the LIVE delta computed from w5-live/build/core; copy = the add-on folders '
                           'copied into one folder in the listed order and reversed. patched_main_sha1: clean main + base IPS '
                           '+ every IPS in the tree, refusing overlapping rows with different bytes.')
    newA['live_core'] = {'subsdk9_sha1': sha1(L['core'][f'atmosphere/contents/{tid}/exefs/subsdk9']),
                         'facts': os.path.join(coredir, cg, 'facts.json')}
    os.makedirs(lay, exist_ok=True)
    json.dump(newA, open(os.path.join(lay, 'addons.json'), 'w'), indent=1)
    # ---------------------------------------------------------------- signature rows (round 7 shape + variant)
    G = A['game']; rev = A['revision']
    def exrow(block, var, r, what):
        return {'game': G, 'revision': f'{rev} (title {tid}, main build id {bidfull})', 'block': block, 'variant': var,
                'where': 'exefs main NSO, decompressed image offset; IPS32 offset = offset + 0x100; running memory = main module base + offset (' + what + ')',
                'offset': '0x%X' % r['addr'], 'retail_hex': r['retail'], 'patched_hex': r['data']}
    if not game.endswith('-hack'):
        for r in rows['core']:
            sig_rows.append(exrow('LIVECORE', 'LIVE', r, r['what']))
        for blk, Lr in rows['hooks'].items():
            for r in Lr: sig_rows.append(exrow(blk, 'LIVE', r, r['what']))
        for r in rows['clamp']: sig_rows.append(exrow('REMATCH', 'LIVE+POOL', r, r['what']))
        sub = L['core'][f'atmosphere/contents/{tid}/exefs/subsdk9']
        sig_rows.append({'game': G, 'revision': f'{rev} (title {tid}, exefs subsdk9)', 'block': 'LIVECORE', 'variant': 'LIVE',
                         'where': 'exefs file subsdk9 (new NSO, absent in retail; text offset 0x8 = "IS2LLIVE"); full file SHA-1 ' + sha1(sub),
                         'offset': '0x108', 'retail_hex': '', 'patched_hex': sub[0x108:0x110].hex()})
        if 'tower' in L:
            tb = L['tower'][f'atmosphere/contents/{tid}/{TOWER}']
            sig_rows.append({'game': G, 'revision': f'{rev} (title {tid}, romfs LayeredFS)', 'block': 'FACILITYHACKMONS', 'variant': 'LIVE',
                             'where': f'romfs file {TOWER[6:]} (every field stored; same values as POOL); full file SHA-1 {sha1(tb)}',
                             'offset': '0x0', 'retail_hex': '', 'patched_hex': tb[:16].hex()})
    summary[game] = {'addons_json': os.path.join(lay, 'addons.json'), 'addons_json_sha1': sha1(open(os.path.join(lay, 'addons.json'), 'rb').read()),
                     'proofs': len(proofs), 'proofs_ok': sum(p['ok'] for p in proofs)}
    print(game, summary[game])


if __name__ == '__main__':
    coredir, out = sys.argv[1], sys.argv[2]
    assert not os.path.exists(out), 'refusing an existing folder'
    os.makedirs(out)
    sig, summary = [], {}
    for g in (sys.argv[3:] or list(SRC)):
        build_game(g, coredir, out, sig, summary)
    # caps-signatures: the source lanes' rows with the variant marked, plus the LIVE rows
    allrows = []
    for f in (f'{C.SG}/swsh-q8/out-20261202-q8b/caps-signatures.json', f'{C.SG}/bdsp-q8/out-20261202-q8/caps-signatures.json',
              f'{C.SG}/lgpe-q8/out-20261202-q8/caps-signatures.json'):
        for r in json.load(open(f)):
            r = dict(r)
            if r['block'] in ('REMATCH', 'FACILITYHACKMONS'):
                r['variant'] = 'POOL' if (r['block'] == 'FACILITYHACKMONS' and TOWER[6:] in r['where'] and 'Sword' in r['game'] + 'Shield') else 'LIVE+POOL'
            allrows.append(r)
    for r in allrows:
        if r['block'] == 'FACILITYHACKMONS' and r.get('variant') == 'POOL' and not ('Sword' in r['game'] or 'Shield' in r['game']):
            r['variant'] = 'LIVE+POOL'
    allrows += sig
    json.dump(allrows, open(os.path.join(out, 'caps-signatures.json'), 'w'), indent=1)
    summary['caps_signatures'] = {'rows': len(allrows), 'live_rows': len(sig), 'sha1': sha1(open(os.path.join(out, 'caps-signatures.json'), 'rb').read())}
    json.dump(summary, open(os.path.join(out, 'summary.json'), 'w'), indent=1)
    print(json.dumps(summary['caps_signatures']))
