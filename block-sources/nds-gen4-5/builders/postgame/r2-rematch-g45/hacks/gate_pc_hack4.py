#!/usr/bin/env python3
"""Lane R2-rom-g45 gate for the Gen 4 hacks: lane K4's gate_live_hack4.py (imported, not copied; its folder is not
written) with the REMATCH post-create step installed. Writes out-live/<key>/ or out-pool/<key>/ here.
Usage: gate_pc_hack4.py LIVE|POOL [keys]; run through results-logs/slot2.sh."""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LANE = os.path.join(HERE, '..')
K4 = os.path.abspath(os.path.join(LANE, '..', 'hacks-gen45-live'))
sys.dont_write_bytecode = True
sys.path.insert(0, LANE)
sys.path.insert(0, K4)
import gate_live_hack4 as G   # noqa: E402
import pc45, post             # noqa: E402

WORK = os.path.join(HERE, 'build', 'gen4-' + os.environ.get('K4_TAG', 'main'))
pc45.install_g4(G.LV, WORK)
if hasattr(G.LV, 'R8'):
    G.LV.R8.HERE = WORK
G.LV.B7.HERE = WORK
G.LV.TABLES = os.path.join(WORK, 'tables')
G.BASES = {k: (os.path.join(K4, v[0]),) + tuple(v[1:]) for k, v in G.BASES.items()}
G.HERE = HERE
os.makedirs(os.path.join(HERE, 'logs'), exist_ok=True)


def row(g, rev, source, r):
    if 4 == 4:
        return dict(game=g, revision=rev, block='REMATCH', variant=source,
                    where=('%s RAM 0x%08X (%s)' % (r['reg'], r['ram'], r['what'])) if r['reg'] != 'itcm' else 'ITCM RAM 0x%08X (%s)' % (r['ram'], r['what']),
                    offset='ram:%08X' % r['ram'], retail_hex=r['old'], patched_hex=r['new'], ram='0x%08X' % r['ram'])
    return dict(game=g, revision=rev, block='REMATCH', variant=source,
                where=('arm9, running memory (the ROM copy is BLZ-compressed)' if r['reg'] == 'arm9' else
                       'ITCM, running memory (code cave copied from the ARM9 autoload block)'),
                offset='0x%08X' % r['ram'], retail_hex=r['old'], patched_hex=r['new'], what=r['what'])


def main():
    source = sys.argv[1]
    keys = sys.argv[2:] or list(G.BASES)
    for key in keys:
        sys.argv = [sys.argv[0], source, key]
        G.main()
        outdir = os.path.join(HERE, 'out-' + source.lower(), key)
        n = post.finish(outdir, source, 4, 'lane K4 (hacks-gen45-live)', lambda g, rev, s, r: dict(row(g, rev, s, r), hack=key),
                        pc45.LAST_PC.get('blocks', []))
        print('%s %s: %d post-create rows' % (key, source, n))
    return 0


if __name__ == '__main__':
    sys.exit(main())
