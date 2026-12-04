import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.abspath(os.path.join(HERE, '..', '..'))
DECOMP = os.path.join(WORK, 'swsh-amx')
os.chdir(DECOMP)
sys.path.insert(0, DECOMP)
from pawn_script import PawnDisassembler

bad = 0
for path in sorted(glob.glob(os.path.join(WORK, 'swsh-mod', os.environ.get('SWSH_OUT', 'out'), '*', '*', 'romfs', 'bin', 'script', 'amx', '*.amx'))):
    ver = path.split(os.sep)[-7]
    name = os.path.basename(path)[:-4]
    d = PawnDisassembler(path)
    text = d.infodump() + d.disasm()
    outdir = os.path.join(WORK, 'swsh-mod', os.environ.get('SWSH_VERIFY', 'verify'), ver)
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, name + '.pasm'), 'w').write(text)
    unknown = [n for n in d.native_functions if n.startswith('fun_')]
    orig = PawnDisassembler(os.path.join(WORK, 'extract', ver, 'romfs', 'bin', 'script', 'amx', name + '.amx'))
    oc = bytes(orig.code[:orig.codesize])
    nc = bytes(d.code[:len(oc)])
    diffs = [i for i in range(0, len(oc), 8) if oc[i:i + 8] != nc[i:i + 8]]
    od = bytes(orig.code[orig.codesize:orig.memsize])
    nd = bytes(d.code[d.codesize:d.codesize + len(od)])
    ok = not unknown and od == nd
    if not ok:
        bad += 1
    print(f"{ver} {name}: natives {len(d.native_functions)} unknown {unknown}; code {orig.codesize}->{d.codesize}; changed original cells {['0x%X' % x for x in diffs]}; data prefix same {od == nd}; {'OK' if ok else 'FAIL'}")
sys.exit(1 if bad else 0)
