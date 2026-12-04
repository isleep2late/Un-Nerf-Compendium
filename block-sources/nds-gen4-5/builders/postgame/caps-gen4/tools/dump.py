import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ndscode import *
d = open(sys.argv[1], 'rb').read()
out = sys.argv[2]
os.makedirs(out, exist_ok=True)
a = load_arm9(d)
open(os.path.join(out, 'arm9_%08X.bin' % a['ram']), 'wb').write(a['data'])
print('arm9', hex(a['ram']), len(a['data']), 'compressed', a['compressed'])
for o in overlays(d):
    m = load_overlay(d, o[0])
    open(os.path.join(out, 'ov%03d_%08X.bin' % (o[0], m['ram'])), 'wb').write(m['data'])
