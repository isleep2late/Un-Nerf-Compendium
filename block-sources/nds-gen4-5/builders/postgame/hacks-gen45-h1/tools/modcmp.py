#!/usr/bin/env python3
"""Compare the code modules (arm9 + every overlay, decompressed) of a hack ROM with its retail ROM."""
import sys, struct
sys.path.insert(0, '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/caps-gen4')
import caps_gen4 as g4
def mods(path):
    d = bytearray(open(path,'rb').read())
    out = {'arm9': g4.load(d,'arm9')}
    n = g4.u32(d,0x54)//32
    for i in range(n):
        try: out['ov%d'%i] = g4.load(d,'ov%d'%i)
        except SystemExit as e: out['ov%d'%i] = {'err':str(e)}
    return d, out
if __name__ == '__main__':
    _, a = mods(sys.argv[1]); _, b = mods(sys.argv[2])
    for k in sorted(set(a)|set(b), key=lambda k:(k!='arm9', int(k[2:]) if k!='arm9' else 0)):
        x, y = a.get(k), b.get(k)
        if not x or not y or 'err' in x or 'err' in y: print(k, 'missing/err', x and x.get('err'), y and y.get('err')); continue
        dx, dy = x['data'], y['data']
        same = dx == dy
        nd = sum(1 for i in range(min(len(dx),len(dy))) if dx[i]!=dy[i]) if not same else 0
        if not same: print('%-6s ram %08X/%08X size %X/%X diffbytes %d' % (k, x['ram'], y['ram'], len(dx), len(dy), nd))
    print('done')
