#!/usr/bin/env python3
"""Lane H1: add lane R8a's LEVEL255 display signature rows (read back from base and full build, as R8a's own gate does)
to out-h1/frp*/caps-signatures.json. R8c's gate wrote only the round 6 and E2 rows."""
import hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import h1_gen4 as R
import gate_h1_gen4 as G
B7 = R.B
for key in ('frp+pieces', 'frp'):
    rel, stem, origin = G.BASES[key]
    src = open(rel, 'rb').read()
    out = os.path.join(HERE, 'out-h1', key)
    full = open(os.path.join(out, stem + '_H1.h1-all.nds'), 'rb').read()
    B7.build(src, list(R.BLOCKS)) if False else R.build(src, list(R.BLOCKS), key)
    rows = json.load(open(os.path.join(out, 'caps-signatures.json')))
    rows = [r for r in rows if 'lane R8a' not in r.get('where', '')]
    n = 0
    for reg, addr, old, new, what, blk in R.R8A.LAST['edits']:
        m = B7.C6.load(bytearray(src), reg)
        mf = B7.C6.load(bytearray(full), reg)
        o = addr - m['ram']
        if bytes(m['data'][o:o + len(old) // 2]).hex() != old or bytes(mf['data'][o:o + len(new) // 2]).hex() != new:
            raise SystemExit('%s row %08X does not read back' % (key, addr))
        rows.append(dict(game=R.HACKS[key][3], revision='hack-%s (rev %d)' % (key, src[0x1E]), block='LEVEL255', hack=key,
                         where='%s RAM 0x%08X (lane R8a display: %s)%s' % (reg, addr, what, '' if m['comp'] else '; ROM file offset is the offset field'),
                         offset='ram:%08X' % addr if m['comp'] else m['off'] + o, retail_hex=old, patched_hex=new, ram='0x%08X' % addr))
        n += 1
    json.dump(rows, open(os.path.join(out, 'caps-signatures.json'), 'w'), indent=1)
    with open(os.path.join(out, 'SHA1SUMS'), 'w') as f:
        for fn in sorted(os.listdir(out)):
            if fn != 'SHA1SUMS':
                f.write('%s  %s\n' % (hashlib.sha1(open(os.path.join(out, fn), 'rb').read()).hexdigest(), fn))
    print(key, n, 'R8a rows read back; total', len(rows))
