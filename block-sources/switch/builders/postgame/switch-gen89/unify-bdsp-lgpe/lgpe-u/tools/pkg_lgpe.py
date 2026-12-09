import sys, os, json
H = os.path.dirname(os.path.abspath(__file__)); Q = os.path.dirname(H); W = os.path.dirname(Q)
sys.path.insert(0, os.path.join(W, 'unify'))
import pkg_unify as P, reapply
EXTRA = [('EVTOTAL', 'is2l-unc-evtotal', 'built'), ('PCEVENTS', 'is2l-unc-pcevents', 'live')]
PCEV_LIVE = os.environ.get('LGPE_PCEV_LIVE')
def setup(out_root):
    P.GAMES = {k: v for k, v in P.GAMES.items() if v['fam'] == 'lgpe'}
    for c in P.GAMES.values():
        g = 'lgp' if 'Pikachu' in c['out'] else 'lge'
        c['built'] = os.path.join(out_root, 'all-blocks', g)
        if PCEV_LIVE: c['live'] = os.path.join(PCEV_LIVE, g)
    secs = list(P.SECTIONS['lgpe'])
    for e in EXTRA:
        c = next(iter(P.GAMES.values()))
        if e not in secs and os.path.isdir(os.path.join(c[e[2]], 'atmosphere', 'exefs_patches', e[1])):
            secs.insert(1 if e[0] == 'EVTOTAL' else len(secs), e)
    P.SECTIONS['lgpe'] = secs
if __name__ == '__main__':
    repo, out_root, re_out = sys.argv[1:4]
    setup(out_root)
    rp = os.path.join(P.HERE, 'pkg-report.json')
    report = {}
    for g in P.GAMES:
        r = P.pack_game(g, repo, report)
        print(g, 'sections', r['sections'], 'overlaps', len(r['overlaps']), 'rows', r['ips_rows'], 'clean', r['clean_main'], 'result', r['result_main'], 'romfs', r['romfs'], r['romfs_bps'], r['romfs_new'])
        assert not r['overlaps'], r['overlaps']
    json.dump(report, open(rp, 'w'), indent=1)
    sys.exit(reapply.main(repo, re_out))
