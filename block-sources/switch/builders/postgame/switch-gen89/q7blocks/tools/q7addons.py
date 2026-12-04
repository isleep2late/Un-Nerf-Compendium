import os, sys, json, shutil, subprocess, itertools, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import q7build as B
APPLIES = {'sword': ['LEVEL255', 'EVTOTAL', 'REMATCH', 'FACILITY255', 'FACILITYHACKMONS'],
           'shield': ['LEVEL255', 'EVTOTAL', 'REMATCH', 'FACILITY255', 'FACILITYHACKMONS'],
           'pla': ['LEVEL255', 'FACILITY255', 'FACILITYHACKMONS'],
           'scarlet': ['LEVEL255', 'EVTOTAL', 'REMATCH', 'FACILITY255', 'FACILITYHACKMONS'],
           'violet': ['LEVEL255', 'EVTOTAL', 'REMATCH', 'FACILITY255', 'FACILITYHACKMONS']}
REQ = {'FACILITY255': ['LEVEL255']}
PAIRS = {'sword': [('LEVEL255', 'REMATCH'), ('EVTOTAL', 'FACILITYHACKMONS'), ('REMATCH', 'FACILITYHACKMONS')],
         'pla': [('LEVEL255', 'FACILITYHACKMONS'), ('LEVEL255', 'FACILITY255'), ('FACILITY255', 'FACILITYHACKMONS')],
         'scarlet': [('LEVEL255', 'REMATCH'), ('EVTOTAL', 'FACILITYHACKMONS'), ('REMATCH', 'FACILITYHACKMONS')]}
PAIRS['shield'] = PAIRS['sword']; PAIRS['violet'] = PAIRS['scarlet']
MANI = json.load(open(os.path.join(B.PKG, 'manifest.json')))
def key(S): return '+'.join(b for b in B.ORDER if b in S) or 'none'
def norm(S):
    S = set(S)
    return frozenset(S)
class Game:
    def __init__(s, game, tmp):
        s.g = game; s.tmp = os.path.join(tmp, game); os.makedirs(s.tmp, exist_ok=True); s.cache = {}
    def build(s, S):
        k = key(S)
        if k not in s.cache:
            d = os.path.join(s.tmp, k)
            if os.path.exists(d): shutil.rmtree(d)
            info = B.build_game(s.g, list(S), d)
            s.cache[k] = (d, B.tree(d), info)
        return s.cache[k]
def diff(a, b):
    return {p: h for p, h in a.items() if b.get(p) != h}
def main(out):
    if os.path.exists(out): raise SystemExit('refusing existing ' + out)
    os.makedirs(out)
    tmp = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'q7addons'); shutil.rmtree(tmp, ignore_errors=True)
    games = os.environ.get('Q7_GAMES', 'sword,shield,pla,scarlet,violet').split(',')
    report = {}
    for game in games:
        G = Game(game, tmp); A = APPLIES[game]
        base_d, base_t, base_i = G.build([])
        gout = os.path.join(out, 'addons', B.PKGDIR[game]); os.makedirs(gout)
        layers = {}
        def save_layer(name, src_dir, files):
            d = os.path.join(gout, name)
            for p in files:
                os.makedirs(os.path.dirname(os.path.join(d, p)), exist_ok=True)
                shutil.copyfile(os.path.join(src_dir, p), os.path.join(d, p))
            B.write_sums(d)
            t = {p: h for p, h in B.tree(d).items() if p != 'SHA1SUMS'}
            layers[name] = t
            return t
        singles = {}
        for b in A:
            r = REQ.get(b, [])
            d1, t1, _ = G.build(r + [b]); _, t0, _ = G.build(r)
            files = diff(t1, t0)
            singles[b] = save_layer(b, d1, files)
        combined = {}; proofs = []
        subsets = [S for n in range(1, len(A) + 1) for S in itertools.combinations(A, n)
                   if all(set(REQ.get(b, [])) <= set(S) for b in S)]
        for S in subsets:
            dS, tS, iS = G.build(list(S))
            ov = dict(base_t)
            for b in B.ORDER:
                if b in S: ov.update(singles[b])
            ovr = dict(base_t)
            for b in reversed(B.ORDER):
                if b in S: ovr.update(singles[b])
            extra = diff(tS, ov)
            used = None
            if extra:
                h = hashlib.sha1(json.dumps(sorted(extra.items())).encode()).hexdigest()
                if h not in combined:
                    name = 'COMBINED-' + key(S)
                    combined[h] = name
                    save_layer(name, dS, extra)
                used = combined[h]
                ov.update(layers[used])
            ok = B.tree_sha(ov) == B.tree_sha(tS)
            order_free = not extra and B.tree_sha(ovr) == B.tree_sha(tS)
            proofs.append({'set': key(S), 'layers': [b for b in B.ORDER if b in S] + ([used] if used else []),
                           'overlay_tree_sha1': B.tree_sha(ov), 'source_build_tree_sha1': B.tree_sha(tS), 'match': ok,
                           'any_order': order_free, 'patched_main_sha1': iS['patched_main_sha1']})
            if not ok: print('MISMATCH', game, key(S), flush=True)
        # physical proof: singles, three pairs, full set applied to copies
        phys = []
        tests = [[b] + REQ.get(b, []) for b in A] + [list(p) + sum((REQ.get(b, []) for b in p), []) for p in PAIRS[game]] + [A]
        for S in tests:
            S = [b for b in B.ORDER if b in S]
            pr = [p for p in proofs if p['set'] == key(S)][0]
            cp = os.path.join(tmp, game + '-copy-' + key(S))
            subprocess.run(['cp', '-a', base_d, cp], check=True)
            for L in pr['layers']:
                for p in layers[L]:
                    dst = os.path.join(cp, p); os.makedirs(os.path.dirname(dst), exist_ok=True)
                    if os.path.lexists(dst): os.remove(dst)
                    shutil.copyfile(os.path.join(gout, L, p), dst)
            tc = B.tree(cp); dS, tS, iS = G.build(S)
            ms = B.main_sha_from_tree(game, cp)
            phys.append({'set': key(S), 'layers': pr['layers'], 'copy_tree_sha1': B.tree_sha(tc), 'source_tree_sha1': B.tree_sha(tS),
                         'copy_patched_main_sha1': ms, 'source_patched_main_sha1': iS['patched_main_sha1'],
                         'match': B.tree_sha(tc) == B.tree_sha(tS) and ms == iS['patched_main_sha1']})
            shutil.rmtree(cp)
            print(game, phys[-1]['set'], 'MATCH' if phys[-1]['match'] else 'DIFF', flush=True)
        # source builds kept: all blocks, and each proof set
        for S in [A] + tests:
            S = [b for b in B.ORDER if b in S]
            d = os.path.join(out, 'source', key(S), B.PKGDIR[game])
            if not os.path.exists(d):
                os.makedirs(os.path.dirname(d), exist_ok=True)
                subprocess.run(['cp', '-a', G.build(S)[0], d], check=True)
        report[game] = {'singles': list(singles), 'combined': list(combined.values()), 'subset_proofs': proofs, 'copy_proofs': phys,
                        'base': base_i}
        shutil.rmtree(G.tmp)
    json.dump(report, open(os.path.join(out, 'proofs.json'), 'w'), indent=1)
if __name__ == '__main__':
    main(sys.argv[1])
