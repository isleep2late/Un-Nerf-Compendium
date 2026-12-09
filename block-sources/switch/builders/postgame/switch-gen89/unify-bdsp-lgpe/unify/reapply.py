import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pkg_unify as P
import nso
D = P.D

def main(repo, out):
    rep = json.load(open(os.path.join(HERE, 'pkg-report.json')))
    bad = 0; lines = []
    for g, c in P.GAMES.items():
        r = rep[g]; base = os.path.join(repo, c['out'])
        img, _, _ = nso.load(os.path.join(c['ext'], 'exefs', 'main')); clean = bytes(img)
        ips = open(os.path.join(base, 'exefs', c['bid'] + '.ips'), 'rb').read()
        res = P.apply_rows(clean, P.ips_rows(ips))
        ok = P.sha1(res) == r['result_main'] and P.sha1(clean) == r['clean_main']
        pch = P.apply_rows(clean, P.pch_rows(open(os.path.join(base, 'exefs', 'unc.pchtxt')).read()))
        ok = ok and pch == res
        bad += not ok
        lines.append(f"{P.sha1(ips)}  {c['out']}/exefs/{c['bid']}.ips  clean {P.sha1(clean)}  result {P.sha1(res)}")
        lines.append(f"{P.sha1(open(os.path.join(base, 'exefs', 'unc.pchtxt'), 'rb').read())}  {c['out']}/exefs/unc.pchtxt  clean {P.sha1(clean)}  result {P.sha1(pch)}")
        root = os.path.join(out, g, 'atmosphere', 'contents', c['tid'], 'romfs')
        got = {}
        if c['fam'] == 'bdsp':
            for rr in r['romfs_rows']:
                t = rr['target']; pf = os.path.join(base, t + '.bps')
                src = open(os.path.join(c['ext'], t), 'rb').read(); patch = open(pf, 'rb').read()
                got[t] = D.bps_apply(patch, src)
                lines.append(f"{P.sha1(patch)}  {c['out']}/{t}.bps  clean {P.sha1(src)}  result {P.sha1(got[t])}")
        else:
            pk = open(os.path.join(base, 'romfs.is2lpack'), 'rb').read()
            for e, data in D.pack_read(pk):
                t = e['target']
                got[t] = D.bps_apply(data, open(os.path.join(c['ext'], t), 'rb').read()) if e['kind'] == 'bps' else data
            lines.append(f"{P.sha1(pk)}  {c['out']}/romfs.is2lpack  entries {len(got)}  bps {sum(1 for e, _ in D.pack_read(pk) if e['kind'] == 'bps')}")
        for rr in r['romfs_rows']:
            t = rr['target']
            if t not in got or P.sha1(got[t]) != rr['result']: bad += 1; print('romfs mismatch', g, t)
            built = open(os.path.join(c['built'], 'atmosphere', 'contents', c['tid'], t), 'rb').read()
            if built != got.get(t): bad += 1; print('built mismatch', g, t)
        for t, b in got.items():
            p = os.path.join(out, g, 'atmosphere', 'contents', c['tid'], t); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(b)
        print(g, 'main', 'ok' if ok else 'FAIL', 'romfs files', len(got))
    open(os.path.join(HERE, 'sha1sums-lines.txt'), 'w').write('\n'.join(lines) + '\n')
    print('reapply errors', bad)
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2]))
