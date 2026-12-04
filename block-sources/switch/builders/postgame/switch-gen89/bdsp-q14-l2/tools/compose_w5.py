"""compose_w5 <q14 layers out> <new out>: the newest BDSP build (w5-live layers, LIVE/POOL variants) plus the
ARCEUS, ROAMERS, GIFTS add-ons and every COMBINED layer that holds one of them, from a q14build.py layers output.
UNTESTED DRAFT. Every W5 folder is copied unchanged. Proof for every valid subset of the 11 blocks and every variant
choice: the overlay of the composed folders equals the W5 overlay of the subset's old blocks with the q14 source build's
changes for the new blocks laid over it, and the IPS rows (Compendium base, W5, q14) never overlap with different bytes."""
import sys, os, json, shutil, itertools, hashlib, struct
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import q14build as Q
BB = Q.BB
W5 = os.path.join(os.path.dirname(Q.Q14), 'w5-live-l2', 'out-20261203-l2b')
NEW = ['ARCEUS', 'ROAMERS', 'GIFTS']
VAR = ['REMATCH', 'FACILITYHACKMONS']

def sha1(b): return hashlib.sha1(b).hexdigest()

def read_folder(d):
    T = {}
    for r, _, fs in os.walk(d):
        for f in fs:
            p = os.path.join(r, f); rel = os.path.relpath(p, d)
            if rel != 'SHA1SUMS': T[rel] = open(p, 'rb').read()
    return T

def keyset(name):
    return frozenset(name[len('COMBINED-'):].split('+')) if name.startswith('COMBINED-') else frozenset([name.split('@')[0]])

def overlay(entries):
    T = {}; coll = set(); comb = set()
    for kind, L in entries:
        for r, d in L.items():
            if r in T and kind != 'combined' and T[r] != d: coll.add(r)
            if kind == 'combined': comb.add(r)
            T[r] = d
    if coll - comb: raise SystemExit(f'collision without a combined layer: {sorted(coll - comb)}')
    return T

def ips_rows(d):
    assert d[:5] == b'IPS32'; p = 5; out = []
    while d[p:p + 4] != b'EEOF':
        off = struct.unpack('>I', d[p:p + 4])[0]; n = struct.unpack('>H', d[p + 4:p + 6])[0]; p += 6
        if n == 0:
            rl = struct.unpack('>H', d[p:p + 2])[0]; out.append((off - 0x100, d[p + 2:p + 3] * rl)); p += 3
        else:
            out.append((off - 0x100, d[p:p + n])); p += n
    return out

_PM = {}
def patched_main(game, T):
    key = (game, tuple(sorted((r, sha1(d)) for r, d in T.items() if r.startswith('atmosphere/exefs_patches/'))))
    if key in _PM: return _PM[key]
    img = bytearray(Q.image(game)[0]); owner = {}
    rows = [('base', o, d) for o, d in ips_rows(Q.base_ips(game))]
    for r in sorted(T):
        if r.startswith('atmosphere/exefs_patches/') and r.endswith('.ips'): rows += [(r, o, d) for o, d in ips_rows(T[r])]
    for src, o, d in rows:
        for k in range(len(d)):
            if o + k in owner and owner[o + k][1] != d[k]: raise SystemExit(f'{game}: IPS overlap at {o + k:#x}: {owner[o + k][0]} / {src}')
            owner[o + k] = (src, d[k])
        img[o:o + len(d)] = d
    _PM[key] = sha1(bytes(img)); return _PM[key]

def main(q14out, out):
    if os.path.exists(out): raise SystemExit('refusing existing folder ' + out)
    sigs_w5 = json.load(open(os.path.join(W5, 'caps-signatures.json')))
    sigs_q14 = json.load(open(os.path.join(q14out, 'caps-signatures.json')))
    new_sigs = [r for r in sigs_q14 if keyset(r['block']) & set(NEW)]
    summary = {}
    for game in Q.GAMES:
        tid = Q.GAMES[game]['tid']
        w5meta = json.load(open(os.path.join(W5, 'layers', game, 'addons.json')))
        q14meta = json.load(open(os.path.join(q14out, 'layers', 'addons', game, 'addons.json')))
        dst = os.path.join(out, 'layers', game); os.makedirs(dst)
        folders = {}
        for a in w5meta['addons']:
            name = os.path.basename(a['folder'])
            shutil.copytree(os.path.join(W5, 'layers', game, name), os.path.join(dst, name))
            folders[name] = (a, read_folder(os.path.join(dst, name)))
        added = []
        for a in q14meta['addons']:
            if not (keyset(a['block']) & set(NEW)): continue
            name = a['block']
            shutil.copytree(os.path.join(q14out, 'layers', 'addons', game, name), os.path.join(dst, name))
            a = dict(a, folder=f'layers/{game}/{name}', source='bdsp-q14 (lane R4, quant14)')
            folders[name] = (a, read_folder(os.path.join(dst, name))); added.append(a)
        for n, (a, _) in folders.items():
            s = Q.sha1sums(os.path.join(dst, n)) if not os.path.exists(os.path.join(dst, n, 'SHA1SUMS')) else sha1(open(os.path.join(dst, n, 'SHA1SUMS'), 'rb').read())
            assert s == a['sha1'], (game, n)
        combos = sorted(n[len('COMBINED-'):] for n in folders if n.startswith('COMBINED-'))
        meta = dict(w5meta)
        addons = []
        for a in w5meta['addons'] + added:
            a = dict(a)
            if a['kind'] == 'single add-on':
                b = a['block']; a['conflicts'] = [c for c in combos if b in c.split('+')]
                a['conflicts_note'] = 'a listed set shares files with this add-on; when all of them are on, also install COMBINED-<set>' if a['conflicts'] else ''
            addons.append(a)
        meta['addons'] = addons
        meta['all_blocks_build'] = 'all-blocks-recipe/<variant>/' + game
        meta['r4_note'] = ('bdsp-q14 (quant14 R4) adds ARCEUS, ROAMERS, GIFTS over this W5 folder; every W5 folder is copied '
                           'unchanged; the q8 add-ons rebuilt by q14build are byte-identical to the ones W5 copied.')
        # proofs
        allsets = [list(c) for r in range(1, len(BB.ORDER) + 1) for c in itertools.combinations(BB.ORDER, r) if Q.valid(c)]
        proofs = []
        for S in allsets:
            vs = [v for v in VAR if v in S]
            for choice in itertools.product(['LIVE', 'POOL'], repeat=len(vs)):
                V = dict(zip(vs, choice))
                def pick(names):
                    ent = []
                    for n in names:
                        K = keyset(n)
                        if not K <= set(S): continue
                        if '@' in n or (not n.startswith('COMBINED-') and next(iter(K)) in VAR):
                            b = next(iter(K)); want = 'POOL' if n.endswith('@POOL') else 'LIVE'
                            if V[b] != want: continue
                        ent.append(n)
                    ent.sort(key=lambda n: (len(keyset(n)), min(BB.ORDER.index(b) for b in keyset(n)), n))
                    return [('combined' if n.startswith('COMBINED-') else 'single', folders[n][1]) for n in ent], ent
                old = [b for b in S if b not in NEW]
                e_all, used = pick(folders)
                composed = overlay(e_all)
                w5names = [n for n in folders if not (keyset(n) & set(NEW))]
                base = dict(overlay(pick(w5names)[0])) if old else {}
                src_new, src_old = Q.tree_for_set(game, S), Q.tree_for_set(game, old)
                for p, d in src_new.items():
                    if src_old.get(p) != d: base[p] = d
                ok = {p: sha1(d) for p, d in composed.items()} == {p: sha1(d) for p, d in base.items()}
                pm = patched_main(game, composed)
                if not ok: raise SystemExit(f'{game} {S} {V}: composed overlay differs')
                proofs.append({'set': S, 'variant': V, 'layers': used, 'layered_tree_sha1': Q.tree_sha1(composed),
                               'expected_tree_sha1': Q.tree_sha1(base), 'patched_main_sha1': pm, 'ok': ok})
        meta['proofs'] = proofs
        meta['proofs_note'] = ('layered = overlay of the composed folders (singles, then COMBINED by size); expected = the W5 '
                               'overlay of the set\'s W5 blocks with the q14 source build\'s changed files for ARCEUS/ROAMERS/GIFTS '
                               'laid over it; patched_main_sha1: clean main + Compendium base IPS + every IPS, refusing overlapping '
                               'rows with different bytes.')
        json.dump(meta, open(os.path.join(dst, 'addons.json'), 'w'), indent=1)
        for v in ('LIVE', 'POOL'):
            V = {b: v for b in VAR}
            ent = [n for n in folders if (('@POOL' in n) == (v == 'POOL') or not any(n.split('@')[0] == b for b in VAR))]
            ent = [n for n in ent if not (not n.startswith('COMBINED-') and n.split('@')[0] in VAR and (('@POOL' in n) != (v == 'POOL')))]
            ent.sort(key=lambda n: (len(keyset(n)), min(BB.ORDER.index(b) for b in keyset(n)), n))
            T = overlay([('combined' if n.startswith('COMBINED-') else 'single', folders[n][1]) for n in ent])
            Q.write_tree(os.path.join(out, 'all-blocks-recipe', v, game), T)
            json.dump({'game': game, 'variant': v, 'layers': ent, 'tree_sha1': Q.tree_sha1(T), 'patched_main_sha1_with_unc_base': patched_main(game, T)},
                      open(os.path.join(out, 'all-blocks-recipe', v, game, 'gate.json'), 'w'), indent=1)
        summary[game] = {'w5_folders': len(w5meta['addons']), 'added': [a['block'] for a in added], 'proofs': len(proofs),
                         'all_ok': all(p['ok'] for p in proofs)}
    json.dump(sigs_w5 + new_sigs, open(os.path.join(out, 'caps-signatures.json'), 'w'), indent=1)
    summary['signature_rows'] = {'w5': len(sigs_w5), 'added': len(new_sigs)}
    json.dump(summary, open(os.path.join(out, 'summary.json'), 'w'), indent=1)
    summary['SHA1SUMS'] = Q.sha1sums(out)
    print(json.dumps(summary))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
