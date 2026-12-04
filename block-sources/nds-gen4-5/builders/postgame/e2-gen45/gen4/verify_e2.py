"""Check an E2 Gen 4 build: autoload list, cave bytes in the ITCM block, every BL into the cave lands on a helper."""
import sys, struct, json
sys.path.insert(0, '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/caps-gen4')
import caps_gen4 as C6
import e2gen4 as E2
d = bytearray(open(sys.argv[1], 'rb').read())
rep = json.load(open(sys.argv[2]))
m = C6.load(d, 'arm9'); a = m['data']; ram = m['ram']
mp = E2.mp_of(a)
lst = E2.u32(a, mp) - ram; lend = E2.u32(a, mp + 4) - ram; start = E2.u32(a, mp + 8) - ram
p, blocks = lst, []
while p < lend:
    blocks.append(struct.unpack_from('<3I', a, p)); p += 12
print('autoload', [tuple(hex(x) for x in b) for b in blocks])
itcm = bytes(a[start:start + blocks[0][1]])
print('itcm block size', hex(len(itcm)))
for k, v in sorted(rep.get('cave_syms', {}).items()):
    off = v - 0x01FF8000
    print(k, hex(v), itcm[off:off + 8].hex())
ov = C6.load(d, rep['fac_module'])
b = bytes(ov['data'])
for s in rep['f255_sites']:
    at = int(s['ram'], 16) - ov['ram']
    assert b[at:at + len(s['new']) // 2].hex() == s['new'], s
    t = E2.bl_target(b, at, ov['ram'])
    if t and t < 0x02000000:
        name = [k for k, v in rep['cave_syms'].items() if v == t]
        print('BL %s -> %X %s' % (s['ram'], t, name))
        assert name, 'BL into the cave hits no helper'
print('ovt at', hex(E2.u32(d, 0x50)), 'arm9 size', hex(E2.u32(d, 0x2C)), 'used', hex(E2.u32(d, 0x80)))
