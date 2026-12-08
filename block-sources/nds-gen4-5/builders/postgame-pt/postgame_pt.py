#!/usr/bin/env python3
import argparse
import filecmp
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(cmd, **kw):
    print('+', ' '.join(cmd), flush=True)
    return subprocess.run(cmd, check=True, **kw)


def entries(pristine, tree):
    out = set()
    for root, _, files in os.walk(os.path.join(tree, 'res/field')):
        for f in files:
            if not f.endswith('.s'):
                continue
            p = os.path.join(root, f)
            rel = os.path.relpath(p, tree)
            q = os.path.join(pristine, rel)
            if os.path.exists(q) and filecmp.cmp(p, q, shallow=False):
                continue
            m = re.match(r'res/field/maps/(\w+)/(scripts|init)\.s$', rel)
            if m:
                out.add(('scripts_init_' if m.group(2) == 'init' else 'scripts_') + m.group(1))
            m = re.match(r'res/field/scripts/(\w+)\.s$', rel)
            if m:
                out.add('scripts_' + m.group(1))
    return sorted(out)


class _Rom:
    def __init__(self, lines):
        self.lines = lines

    def add_lines(self, narc, bank, texts):
        return list(self.lines)


class _Asm:
    def __init__(self, tree):
        self.tree = tree

    def edit(self, rom, member, name, fn):
        p = os.path.join(self.tree, 'res/field/maps/%s/scripts.s' % name[len('scripts_'):])
        s = open(p, encoding='utf-8').read()
        t = fn(s)
        t = re.sub(r'\bSEQ_FANFA4\b', 'SEQ_FANFA4_sseq', t)
        t = re.sub(r'\bVAR_MAP_LOCAL_0\b', 'VAR_MAP_LOCAL_0x00', t)
        open(p, 'w', encoding='utf-8').write(t)


def merge_takeall(tree, report):
    sys.path.insert(0, os.path.join(HERE, '..', 'takeall-gen4'))
    import games4
    import takeall4
    rep = json.load(open(report))
    keep = []
    if 'starters' in rep:
        st = rep['starters']
        cfg = dict(games4.PT, starter_flags=['0x' + f.rsplit('0x', 1)[1] for f in st['flags']])
        takeall4.pt_starters(_Rom(st['lines']), _Asm(tree), cfg)
    if 'self_trade' in rep:
        keep.append(games4.PT['trade']['name'])
    return keep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('base')
    ap.add_argument('out')
    ap.add_argument('--pret', required=True)
    ap.add_argument('--work', required=True)
    ap.add_argument('--natdex', action='store_true')
    ap.add_argument('--takeall-report')
    a = ap.parse_args()
    py = sys.executable
    tree = os.path.join(a.work, 'tree')
    if os.path.exists(tree):
        shutil.rmtree(tree)
    shutil.copytree(a.pret, tree, ignore=shutil.ignore_patterns('.git', 'build'), symlinks=True)
    run([py, '-I', os.path.join(HERE, 'apply_postgame.py'), tree, os.path.join(HERE, 'pt_regen_table.tsv'), os.path.join(a.work, 'apply-report.txt')])
    run([py, '-I', os.path.join(HERE, 'legends_q4.py'), tree])
    keep = merge_takeall(tree, a.takeall_report) if a.takeall_report else []
    build = os.path.join(tree, 'build')
    run([py, '-I', os.path.join(HERE, 'genheaders.py'), tree, build])
    os.makedirs(os.path.join(build, 'tools/enumproc'), exist_ok=True)
    srcs = sorted(os.path.join(tree, 'tools/enumproc', f) for f in os.listdir(os.path.join(tree, 'tools/enumproc')) if f.endswith('.c'))
    run(['gcc', '-O1', '-o', os.path.join(build, 'tools/enumproc/enumproc')] + srcs)
    changed = entries(a.pret, tree)
    open(os.path.join(a.work, 'changed-entries.txt'), 'w').write('\n'.join(changed) + '\n')
    print('changed script files:', len(changed))
    binv = os.path.join(a.work, 'bin')
    if os.path.exists(binv):
        shutil.rmtree(binv)
    defs = ['--define', 'UNC_KEEP_NATDEX_GATE'] if a.natdex else []
    p = subprocess.run([py, '-I', os.path.join(HERE, 'asmscripts.py'), '--src', tree, '--gen', build,
                        '--enumproc', os.path.join(build, 'tools/enumproc/enumproc'), '--out', binv, '--rom', a.base] + defs,
                       capture_output=True, text=True)
    open(os.path.join(a.work, 'asm.log'), 'w').write(p.stdout + p.stderr)
    bad = []
    for l in p.stdout.splitlines():
        m = re.match(r'^(SAME|DIFF|FAIL) \d+ (\w+)', l)
        if not m:
            continue
        kind, ent = m.groups()
        if ent in changed and kind == 'FAIL':
            bad.append('changed entry failed to assemble: ' + ent)
        if ent not in changed and ent not in keep and kind == 'DIFF':
            bad.append('untouched entry assembles differently from the ROM: ' + ent)
    print(p.stdout.splitlines()[-1] if p.stdout else '')
    if bad:
        raise SystemExit('\n'.join(bad))
    run([py, '-I', os.path.join(HERE, 'build_rom.py'), a.base, binv, os.path.join(a.work, 'changed-entries.txt'), a.out])


if __name__ == '__main__':
    main()
