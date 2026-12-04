import sys, os, json
Q = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(Q, 'src'))
import sv_blocks
tr = json.load(open(sys.argv[1]))
blocks = sys.argv[4:]
_, rm, fh = sv_blocks.trdata(tr, sys.argv[2], blocks)
open(sys.argv[3], 'w').write(sv_blocks.lua_hook(rm, fh))
