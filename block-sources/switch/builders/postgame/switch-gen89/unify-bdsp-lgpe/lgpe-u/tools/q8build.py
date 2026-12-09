# Build Let's Go block sets (source builds), add-on layers and proofs. UNTESTED DRAFT (is2l quant8 R8d).
import sys, os, json, hashlib, shutil, itertools, subprocess
H = os.path.dirname(os.path.abspath(__file__)); Q = os.path.dirname(H); W = os.path.dirname(Q)
sys.path.insert(0, os.path.join(Q, 'src')); sys.path.insert(0, os.path.join(W, 'caps', 'tools')); sys.path.insert(0, H)
import lgpe_blocks as B, apply, l255build
ORDER = ['LEVEL255', 'EVTOTAL', 'REMATCH', 'GIFTSBOTH', 'GYMTEAMS', 'FACILITY255', 'PCEVENTS']
FOLDER = {'LEVEL255': 'is2l-unc-level255', 'EVTOTAL': 'is2l-unc-evtotal'}
EXT = os.path.join(W, 'extract')
HACK = "/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Unnerfed Hacks/Pokemon Lets Go Polished Pikachu + Enhanced Eevee (LayeredFS mod, Nov 2018) [Un-Nerf]"
def sha1(b): return hashlib.sha1(b).hexdigest()
def variant_files(variant, game, blocks, cache):
    """Files (relpath -> bytes) that the block set writes on top of the variant's base."""
    key = (variant, game, tuple(blocks))
    if key in cache: return cache[key]
    tid = l255build.GAMES[game]['tid']
    romfs = os.path.join(EXT, game, 'romfs')
    hack_romfs = os.path.join(HACK, 'atmosphere', 'contents', tid, 'romfs') if variant == 'hack' else None
    files = {}
    for blk in FOLDER:
        if blk not in blocks: continue
        j = json.load(open(os.path.join(Q, 'recipes', game, blk + '.json')))
        bid = j['build_id']
        files[f'atmosphere/exefs_patches/{FOLDER[blk]}/{bid}.ips'] = apply.ips32(j['rows'])
        files[f'emulator/{tid}/{FOLDER[blk]}/exefs/{bid}.pchtxt'] = open(os.path.join(Q, 'recipes', game, blk + '.pchtxt'), 'rb').read()
    rf, info = B.build_romfs(game, romfs, hack_romfs, blocks)
    for p, b in rf.items(): files[f'atmosphere/contents/{tid}/{p}'] = b
    cache[key] = (files, info)
    return files, info
def base_tree(variant, game):
    if variant == 'retail': return {}
    tid = l255build.GAMES[game]['tid']; root = os.path.join(HACK, 'atmosphere', 'contents', tid)
    out = {}
    for d, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(d, f); out['atmosphere/contents/' + tid + '/' + os.path.relpath(p, root)] = open(p, 'rb').read()
    return out
def tree_sha(t): return sha1(''.join(f'{sha1(t[k])}  {k}\n' for k in sorted(t)).encode())
def overlay(*ts):
    o = {}
    for t in ts: o.update(t)
    return o
def write_tree(root, t):
    for k, b in t.items():
        p = os.path.join(root, k); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(b)
    with open(os.path.join(root, 'SHA1SUMS'), 'w') as f:
        for k in sorted(t): f.write(f'{sha1(t[k])}  {k}\n')
def subsets(bl):
    return [list(c) for n in range(1, len(bl) + 1) for c in itertools.combinations(bl, n)]
def main_all(out, variant, blocks):
    if os.path.exists(out): raise SystemExit('refusing existing folder ' + out)
    blocks = [b for b in ORDER if b in blocks]
    report = {'variant': variant, 'blocks': blocks, 'games': {}}
    for game in ('lgp', 'lge'):
        allf, info = variant_files(variant, game, blocks, {})
        write_tree(os.path.join(out, 'all-blocks', game), allf)
        report['games'][game] = {'tid': l255build.GAMES[game]['tid'], 'all_blocks_tree_sha1': tree_sha(allf), 'changed_scripts': info, 'files': len(allf)}
        print(game, variant, 'all-blocks', len(allf), 'files', tree_sha(allf))
    json.dump(report, open(os.path.join(out, 'gate.json'), 'w'), indent=1)
    return 0
def main(out, variant, blocks):
    if os.environ.get('LGPE_ALL_ONLY', '1') == '1': return main_all(out, variant, blocks)
    if os.path.exists(out): raise SystemExit('refusing existing folder ' + out)
    blocks = [b for b in ORDER if b in blocks]
    cache = {}; report = {'variant': variant, 'blocks': blocks, 'games': {}}
    for game in ('lgp', 'lge'):
        base = base_tree(variant, game)
        src = {tuple(S): overlay(base, variant_files(variant, game, S, cache)[0]) for S in subsets(blocks)}
        # all-blocks source build (what build_q8.sh builds)
        allf, info = variant_files(variant, game, blocks, cache)
        write_tree(os.path.join(out, 'all-blocks', game), allf)
        # layers: singles, then combined layers for shared bytes
        layers = {}
        for b in blocks: layers[(b,)] = variant_files(variant, game, [b], cache)[0]
        for S in subsets(blocks):
            if len(S) < 2: continue
            parts = [layers[(b,)] for b in S] + [layers[tuple(C)] for C in subsets(S) if 1 < len(C) < len(S) and tuple(C) in layers]
            got = overlay(base, *parts); want = src[tuple(S)]
            diff = {k: v for k, v in want.items() if got.get(k) != v}
            assert set(got) - set(want) == set(), (S, set(got) - set(want))
            if diff: layers[tuple(S)] = diff
        ldir = os.path.join(out, 'layers', game)
        for S, t in layers.items():
            name = S[0] if len(S) == 1 else 'COMBINED-' + '+'.join(S)
            write_tree(os.path.join(ldir, name), t)
        # proofs: every subset, layered == source build (tree SHA-1)
        proofs = []
        for S in subsets(blocks):
            parts = [layers[(b,)] for b in S] + [layers[tuple(C)] for C in subsets(S) if len(C) > 1 and tuple(C) in layers]
            got = overlay(base, *parts)
            proofs.append({'set': S, 'source_tree_sha1': tree_sha(src[tuple(S)]), 'layered_tree_sha1': tree_sha(got), 'ok': tree_sha(got) == tree_sha(src[tuple(S)])})
        # applied to real copies: singles, pairs, full set, both orders of singles
        real = []
        for S in [[b] for b in blocks] + [list(c) for c in itertools.combinations(blocks, 2)] + [blocks]:
            for order in ([S, list(reversed(S))] if len(S) > 1 else [S]):
                d = os.path.join(out, 'scratch-apply'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
                write_tree(d, base) if base else None
                for b in order:
                    for k, v in layers[(b,)].items():
                        p = os.path.join(d, k); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(v)
                for C in subsets(S):
                    if len(C) > 1 and tuple(C) in layers:
                        for k, v in layers[tuple(C)].items():
                            p = os.path.join(d, k); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(v)
                t = {}
                for dd, _, fs in os.walk(d):
                    for f in fs:
                        if f == 'SHA1SUMS': continue
                        p = os.path.join(dd, f); t[os.path.relpath(p, d)] = open(p, 'rb').read()
                real.append({'order': order, 'tree_sha1': tree_sha(t), 'source_tree_sha1': tree_sha(src[tuple(S)]), 'ok': tree_sha(t) == tree_sha(src[tuple(S)])})
                shutil.rmtree(d)
        # LEVEL255 patched main image SHA-1
        img, segs, bid = l255build.image(game)
        rows = json.load(open(os.path.join(Q, 'recipes', game, 'LEVEL255.json')))['rows']
        pimg = apply.apply_ips32(img, apply.ips32(rows)); assert bytes(pimg) == bytes(apply.apply(img, rows))
        report['games'][game] = {'tid': l255build.GAMES[game]['tid'], 'build_id': bid, 'retail_main_sha1': sha1(bytes(img)),
            'level255_main_sha1': sha1(bytes(pimg)), 'all_blocks_tree_sha1': tree_sha(allf), 'changed_scripts': info,
            'layers': {('+'.join(S)): tree_sha(t) for S, t in layers.items()}, 'proofs': proofs, 'real_copies': real,
            'base': 'retail 1.0.2 (no files)' if variant == 'retail' else 'hack Un-Nerf folder ' + os.path.basename(HACK), 'base_tree_sha1': tree_sha(base) if base else None}
        print(game, variant, 'proofs', sum(p['ok'] for p in proofs), '/', len(proofs), 'real', sum(r['ok'] for r in real), '/', len(real), 'layers', [ '+'.join(S) for S in layers])
    json.dump(report, open(os.path.join(out, 'gate.json'), 'w'), indent=1)
    ok = all(p['ok'] for g in report['games'].values() for p in g['proofs'] + g['real_copies'])
    print('GATE', 'PASS' if ok else 'FAIL'); return 0 if ok else 3
if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3:]))
