#!/usr/bin/env python3
"""mk_trdata.py <game> <out.bin> [blocks...] - the NATIVE trdata_array.bin (carriers with every written field present)."""
import os, sys, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); Z = os.path.dirname(HERE)
os.environ['IS2L_GEN_MODE'] = 'NATIVE'
sys.path.insert(0, os.path.join(Z, 'src'))
import sv_blocks
game, out = sys.argv[1], sys.argv[2]
blocks = sys.argv[3:] or ['LEVEL255', 'EVTOTAL', 'REMATCH', 'FACILITY255', 'FACILITYHACKMONS']
tmp = out + '.tmp'; os.makedirs(tmp, exist_ok=True)
tj = os.path.join(tmp, 'tr.json')
subprocess.run([os.path.join(HERE, 'q7fb.sh'), 'dump', 'sv-trdata', os.path.join(Z, 'data', game, 'C9BA95BBE9B76E05.bin'), tj], check=True)
j, rm, fh = sv_blocks.trdata(json.load(open(tj)), game, blocks)
nj = os.path.join(tmp, 'tr.new.json'); json.dump(j, open(nj, 'w'))
subprocess.run([os.path.join(HERE, 'q7fb.sh'), 'build', 'sv-trdata', nj, out], check=True)
json.dump({'rm': rm, 'fh': fh}, open(out + '.ids.json', 'w'))
