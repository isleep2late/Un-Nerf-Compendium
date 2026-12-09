#!/usr/bin/env python3
"""UNC unified default for Pokemon Black / White (USA, Europe), built in one pass from the clean dump.

    python3 bw.py black|white <clean own dump> <clean other-version dump> <out.nds> [--work DIR] [--rematch DIR] [--venv PY]

Run it with the ndspy venv python (the blocks step needs ndspy) through results-logs/slot2.sh.
"""
import argparse, hashlib, json, os, shutil, subprocess, sys

STEPS = [
    "NOBANLIST",
    "ARCEUS",
    "EXCLUSIVES",
    "TAKEALL",
    "POSTGAME",
    "OTHERLEGEND",
    "TWLMOVE",
    "LEVEL255",
    "EVTOTAL",
    "REMATCH",
    "FACILITY255",
    "FACILITYHACKMONS",
    "PCEVENTS",
    "GYMTEAMS",
]

BLOCK_STEPS = ["LEVEL255", "EVTOTAL", "REMATCH", "FACILITY255", "FACILITYHACKMONS"]
HERE = os.path.dirname(os.path.abspath(__file__))
BS = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
REPO = os.path.dirname(BS)
REMATCH = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch'
VENV = '/home/gyarados/AI/Games/is2l/bundle-2026-10-12/scratch/unnerf-easy/venv/bin/python'


def sha1(p):
    return hashlib.sha1(open(p, 'rb').read()).hexdigest()


def run(cmd):
    print('+', ' '.join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def tree(work, rematch):
    t = os.path.join(work, 'tree')
    if not os.path.isdir(t):
        shutil.copytree(BS, os.path.join(t, 'block-sources'), symlinks=True)
        shutil.copytree(rematch, os.path.join(t, 'block-sources', 'nds-gen4-5', 'builders', 'rematch'),
                        symlinks=True, ignore=shutil.ignore_patterns('logs'), dirs_exist_ok=True)
    return os.path.join(t, 'block-sources')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('game', choices=['black', 'white'])
    ap.add_argument('clean')
    ap.add_argument('other_clean')
    ap.add_argument('out')
    ap.add_argument('--work', default=None)
    ap.add_argument('--rematch', default=REMATCH)
    ap.add_argument('--venv', default=VENV)
    a = ap.parse_args()
    work = os.path.abspath(a.work or os.path.splitext(a.out)[0] + '.work')
    os.makedirs(work, exist_ok=True)
    src = tree(work, a.rematch)
    b = os.path.join(src, 'nds-gen4-5', 'builders')
    bc = os.path.join(b, 'postgame', 'gen5', 'bcaps')
    if not os.path.exists(os.path.join(bc, 'blz')):
        run(['gcc', '-O2', '-w', '-o', os.path.join(bc, 'blz'), os.path.join(bc, 'blz.c')])
    g5 = os.path.join(REPO, 'gen5_bw')
    cur = os.path.join(work, '0.nds')
    shutil.copyfile(a.clean, cur)
    log = []
    n = [0]

    def nxt():
        n[0] += 1
        return os.path.join(work, '%d.nds' % n[0])

    def done(name, p):
        log.append((name, sha1(p)))
        print(name, log[-1][1], flush=True)
        return p

    blocks = [s for s in STEPS if s in BLOCK_STEPS]
    for s in STEPS:
        if s in BLOCK_STEPS:
            if s != blocks[0]:
                continue
            o = nxt()
            run([a.venv, '-I', os.path.join(b, 'postgame', 'w3-live45', 'gen5', 'live_gen5.py'), cur, '--out', o,
                 '--blocks', ','.join(blocks), '--source', 'LIVE'])
            cur = done('+'.join(blocks), o)
            continue
        o = nxt()
        if s == 'NOBANLIST':
            run([sys.executable, '-I', os.path.join(g5, 'bw_nobanlist.py'), cur, '--out', o])
        elif s == 'ARCEUS':
            run([sys.executable, '-I', os.path.join(g5, 'bw_arceus_typefix.py'), cur, '--out', o])
        elif s == 'EXCLUSIVES':
            run([sys.executable, '-I', os.path.join(b, 'exclusives-gen5', 'exclusives5.py'), a.game, a.clean,
                 a.other_clean, cur, o, o + '.json'])
        elif s == 'TAKEALL':
            run([sys.executable, '-I', os.path.join(b, 'takeall-gen5', 'takeall5.py'), cur, o, o + '.json'])
        elif s == 'POSTGAME':
            run([sys.executable, '-I', os.path.join(b, 'takeall-gen5', 'gen5_postgame.py'), cur, '--out', o,
                 '--report', o + '.json', '--no-choices'])
        elif s == 'OTHERLEGEND':
            run([sys.executable, '-I', os.path.join(b, 'exclusives-gen5', 'other_legend5.py'), cur, o, '--report',
                 o + '.json'])
        elif s == 'TWLMOVE':
            run([sys.executable, '-I', os.path.join(HERE, 'twl_move.py'), cur, o])
        elif s == 'PCEVENTS':
            run([a.venv, '-I', os.path.join(b, 'pcevents-gen5', 'bw.py'), cur, o, o + '.json', '--work', o + '.pce',
                 '--pgf', os.path.join(REPO, 'PKHaX', 'PKHeX.Core', 'Resources', 'legality', 'mgdb', 'pgf.pkl')])
        elif s == 'GYMTEAMS':
            run([sys.executable, '-I', os.path.join(src, 'shared', 'gymteams', 'apply.py'), a.game, cur, o,
                 '--builders', bc])
        else:
            raise SystemExit('unknown step ' + s)
        cur = done(s, o)
    shutil.copyfile(cur, a.out)
    json.dump({'game': a.game, 'steps': log, 'out': sha1(a.out)}, open(os.path.join(work, 'steps.json'), 'w'), indent=1)
    print('OUT', a.game, sha1(a.out))


if __name__ == '__main__':
    main()
