#!/usr/bin/env python3
"""Lane R2-rom-g45 gate for Black, White, Black 2, White 2: lane W3-gen4-5's Gen 5 gate (imported, not copied; its
folder is not written) with the REMATCH post-create step installed. Writes out-live/<Game>/ or out-pool/<Game>/ here.
Usage: gate_pc5.py LIVE|POOL [games]; run through results-logs/slot2.sh."""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LANE = os.path.join(HERE, '..')
sys.dont_write_bytecode = True
sys.path.insert(0, LANE)
sys.path.insert(0, os.path.join(LANE, '..', 'w3-live45', 'gen5'))
import gate_live_gen5 as G   # noqa: E402
import pc45, post            # noqa: E402

pc45.install_g5(G.LV, os.path.join(HERE, 'build'))
G.B7.HERE = HERE
G.HERE = HERE


def row(g, rev, source, r):
    return dict(game=g, revision=rev, block='REMATCH', variant=source,
                where=('arm9, running memory (the ROM copy is BLZ-compressed)' if r['reg'] == 'arm9' else
                       'ITCM, running memory (code cave copied from the ARM9 autoload block)'),
                offset='0x%08X' % r['ram'], retail_hex=r['old'], patched_hex=r['new'], what=r['what'])


def main():
    source = sys.argv[1]
    games = sys.argv[2:] or list(G.GAMES)
    for game in games:
        sys.argv = [sys.argv[0], source, game]
        G.main()
        n = post.finish(os.path.join(HERE, 'out-' + source.lower(), game.replace(' Version ', '')), source, 5,
                        'lane W3-gen4-5 (w3-live45/gen5)', row, list(G.B7.BLOCKS))
        print('%s %s: %d post-create rows' % (game, source, n))
    return 0


if __name__ == '__main__':
    sys.exit(main())
