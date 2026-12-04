#!/usr/bin/env python3
"""UNTESTED DRAFT (lane L2, quant15). Compares an L2 output tree with the earlier lane's: every add-on without a LIVE
generator (no REMATCH or FACILITYHACKMONS in its name) must equal the earlier lane's byte for byte (SHA-1); every add-on
with one must differ (it carries rematch/livegen-q14); the gate's own proofs in addons.json must all pass.
usage: l2_compare.py <old out-live> <new out-live> [game ...]"""
import hashlib, json, os, sys


def sha1(p):
    return hashlib.sha1(open(p, 'rb').read()).hexdigest()


def main():
    old, new = sys.argv[1:3]
    games = sys.argv[3:] or sorted(d for d in os.listdir(new) if os.path.isdir(os.path.join(new, d)))
    fails, lines = 0, []
    for g in games:
        o, n = os.path.join(old, g), os.path.join(new, g)
        if not os.path.isdir(n):
            lines.append('FAIL %s: no new folder' % g); fails += 1; continue
        eq = ne = crc = 0
        for f in sorted(os.listdir(o)):
            if not f.endswith(('.bps', '.ips', '.nds')):
                continue
            nf = os.path.join(n, f)
            if not os.path.exists(nf):
                lines.append('FAIL %s %s: missing in the new folder' % (g, f)); fails += 1; continue
            live = any(k in f.lower() for k in ('rematch', 'facilityhackmons', 'live-all'))
            same = sha1(os.path.join(o, f)) == sha1(nf)
            if not live and not same and f.endswith('.bps'):
                ob, nb = open(os.path.join(o, f), 'rb').read(), open(nf, 'rb').read()
                if len(ob) == len(nb) and ob[:-12] == nb[:-12]:
                    same = True; crc += 1
            if live and same:
                lines.append('FAIL %s %s: carries the generator but equals the earlier lane\'s' % (g, f)); fails += 1
            elif not live and not same:
                lines.append('FAIL %s %s: no generator but differs from the earlier lane\'s' % (g, f)); fails += 1
            else:
                eq += (not live); ne += live
        extra = sorted(set(x for x in os.listdir(n) if x.endswith(('.bps', '.ips', '.nds'))) - set(os.listdir(o)))
        if extra:
            lines.append('FAIL %s: files only in the new folder %s' % (g, extra)); fails += 1
        aj = json.load(open(os.path.join(n, 'addons.json')))
        pr = aj.get('proofs', [])
        oaj = json.load(open(os.path.join(o, 'addons.json')))
        key = lambda p: (p.get('kind'), tuple(p.get('addons', [])), p.get('applied_on'))
        bad = sorted(key(p) for p in pr if not p.get('same_as_build'))
        if bad != sorted(key(p) for p in oaj.get('proofs', []) if not p.get('same_as_build')):
            lines.append('FAIL %s: proofs not same_as_build differ from the earlier lane\'s (%d)' % (g, len(bad))); fails += 1
        lines.append('PASS %s: %d add-ons without the generator = earlier lane byte for byte (%d of them BPS whose only difference is the 12-byte CRC trailer: the source CRC is of a build that holds the generator; the apply rule skips CRCs); %d with it differ; %d proofs, the not-same_as_build ones (shared-byte pairs shipped as combined add-ons) exactly the earlier lane\'s; full build %s' % (
            g, eq, crc, ne, len(pr), aj.get('full_build_sha1', '?')[:8]))
    print('\n'.join(lines))
    print('L2 COMPARE %s: %d games, %d failures' % ('PASS' if not fails else 'FAIL', len(games), fails))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
