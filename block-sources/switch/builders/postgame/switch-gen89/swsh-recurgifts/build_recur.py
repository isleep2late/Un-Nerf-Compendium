import os, sys, json, hashlib, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
SGC = os.path.dirname(HERE)
ap = argparse.ArgumentParser()
ap.add_argument('--work', default='/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89')
ap.add_argument('--out', required=True)
A = ap.parse_args()
if os.path.exists(A.out):
    raise SystemExit('refusing an existing out folder')
for p in ('swsh-mod/tools', 'tools/scripts'):
    sys.path.insert(0, os.path.join(A.work, p))
sys.path.insert(0, os.path.join(SGC, 'swsh-unify'))
sys.path.insert(0, HERE)
import unify as U
from swshamx import Amx
import p_typenull, p_cosmog

os.makedirs(os.path.join(A.out, 'gen8_swsh', 'recur_gifts'))
rep = {}
for mod in (p_typenull, p_cosmog):
    outs = {}
    for game in U.GAMES:
        amx = Amx(os.path.join(A.work, 'extract', game, 'romfs', 'bin', 'script', 'amx', mod.SCRIPT + '.amx'))
        notes = mod.apply(amx)
        outs[game] = (amx.orig, amx.build(), notes, len(amx.natives))
    assert outs['sword'][:2] == outs['shield'][:2]
    src, new, notes, nn = outs['sword']
    bps = U.bps_make(src, new)
    open(os.path.join(A.out, 'gen8_swsh', 'recur_gifts', mod.SCRIPT + '.amx.bps'), 'wb').write(bps)
    rep[mod.SCRIPT] = {'source_sha1': hashlib.sha1(src).hexdigest(), 'result_sha1': hashlib.sha1(new).hexdigest(),
                       'bps_sha1': hashlib.sha1(bps).hexdigest(), 'natives': nn, 'notes': notes}
json.dump(rep, open(os.path.join(A.out, 'report.json'), 'w'), indent=1)
print(json.dumps(rep, indent=1))
