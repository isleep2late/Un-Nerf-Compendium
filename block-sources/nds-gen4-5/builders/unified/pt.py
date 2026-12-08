#!/usr/bin/env python3
STEPS = [
    "UNNERF",
    "CATCHEVERY",
    "TAKEALL",
    "SELFTRADE",
    "POSTGAME",
    "LEVEL255",
    "EVTOTAL",
    "FACILITY255",
    "FACILITYHACKMONS",
    "REMATCH",
    "PCEVENTS",
    "GYMTEAMS",
]

import argparse
import hashlib
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(HERE, '..')
SHARED = os.path.join(HERE, '..', '..', '..', 'shared')
UNNERF_XDELTA = os.path.join(HERE, 'pt', 'Platinum_UnNerf_Full.15f1441d.xdelta')
CLEAN = ('c5072bf51a5ecc51ade99d3506c023f5bac3eeb3', 'ce81046eda7d232513069519cb2085349896dec7')
BLOCKS = ('LEVEL255', 'EVTOTAL', 'FACILITY255', 'FACILITYHACKMONS', 'REMATCH')


def sha1(p):
    return hashlib.sha1(open(p, 'rb').read()).hexdigest()


def run(cmd):
    print('+', ' '.join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('clean')
    ap.add_argument('out')
    ap.add_argument('--work', required=True)
    ap.add_argument('--pret', required=True)
    ap.add_argument('--pt-tree')
    ap.add_argument('--pkl', required=True)
    ap.add_argument('--events', required=True)
    ap.add_argument('--python', default=sys.executable)
    ap.add_argument('--xdelta3', default=os.environ.get('XDELTA3', 'xdelta3'))
    ap.add_argument('--steps')
    a = ap.parse_args()
    steps = a.steps.split(',') if a.steps else list(STEPS)
    py = a.python
    os.makedirs(a.work, exist_ok=True)
    if sha1(a.clean) not in CLEAN:
        raise SystemExit('input is not the Platinum rev 0 dump (c5072bf5 or ce81046e)')
    n = [0]
    cur = [a.clean]

    def nxt(tag):
        n[0] += 1
        return os.path.join(a.work, '%02d_%s.nds' % (n[0], tag))

    def done(p):
        cur[0] = p
        print('=', os.path.basename(p), sha1(p), flush=True)

    if 'UNNERF' in steps:
        o = nxt('unnerf')
        run([a.xdelta3, '-d', '-f', '-s', cur[0], UNNERF_XDELTA, o])
        done(o)
    if 'CATCHEVERY' in steps:
        o = nxt('catchevery')
        run([py, os.path.join(B, 'exclusives-gen4', 'exclusives4.py'), cur[0], '--out', o, '--report', o + '.json'])
        done(o)
    rep = None
    if 'TAKEALL' in steps or 'SELFTRADE' in steps:
        o = nxt('takeall')
        rep = o + '.json'
        cmd = [py, os.path.join(B, 'takeall-gen4', 'takeall4.py'), cur[0], o, rep]
        if a.pt_tree:
            cmd += ['--pt-tree', a.pt_tree]
        if 'TAKEALL' not in steps:
            cmd.append('--no-choices')
        if 'SELFTRADE' not in steps:
            cmd.append('--no-self-trade')
        run(cmd)
        done(o)
    if 'POSTGAME' in steps:
        o = nxt('postgame')
        cmd = [py, os.path.join(B, 'postgame-pt', 'postgame_pt.py'), cur[0], o, '--pret', a.pret, '--work', os.path.join(a.work, 'postgame')]
        if rep:
            cmd += ['--takeall-report', rep]
        run(cmd)
        done(o)
    blocks = [b for b in BLOCKS if b in steps]
    if blocks:
        o = nxt('blocks')
        run([py, os.path.join(B, 'postgame', 'w3-live45', 'gen4', 'live_gen4.py'), cur[0], '--out', o, '--blocks', ','.join(blocks), '--source', 'LIVE'])
        done(o)
    if 'PCEVENTS' in steps:
        o = nxt('pcevents')
        run([py, os.path.join(B, 'pcevents4', 'build_pce4.py'), cur[0], '--out', o, '--pkl', a.pkl, '--events', a.events, '--lang', 'ENG',
             '--table-out', o + '.tsv'])
        done(o)
    if 'GYMTEAMS' in steps:
        o = nxt('gymteams')
        run([py, os.path.join(SHARED, 'gymteams', 'apply.py'), 'platinum', cur[0], o])
        done(o)
    shutil.copyfile(cur[0], a.out)
    print('result', sha1(a.out))


if __name__ == '__main__':
    main()
