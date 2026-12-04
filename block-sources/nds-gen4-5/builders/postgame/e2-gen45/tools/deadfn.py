# find functions in a module that nothing references (no BL/BLX target, no literal pointer anywhere)
import sys, struct
sys.path.insert(0, '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/caps-gen4')
import caps_gen4 as C6
rom, reg = sys.argv[1], sys.argv[2]
d = bytearray(open(rom,'rb').read())
u32 = lambda o: struct.unpack_from('<I', d, o)[0]
ovn = u32(0x54)//32
mods = {}
for r in ['arm9'] + ['ov%d' % i for i in range(ovn)]:
    try: m = C6.load(d, r)
    except SystemExit: continue
    mods[r] = (m['ram'], bytes(m['data']))
base, code = mods[reg]
end = base + len(code)
refs = {}
def bl_targets(ram, b):
    for p in range(0, len(b)-3, 2):
        h1 = b[p] | b[p+1]<<8; h2 = b[p+2] | b[p+3]<<8
        if (h1 & 0xF800) == 0xF000 and (h2 & 0xE800) == 0xE800:
            off = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
            if off & 0x400000: off -= 0x800000
            t = ram + p + 4 + off
            if (h2 & 0xF800) == 0xE800: t &= ~3
            yield t
for r, (ram, b) in mods.items():
    for t in bl_targets(ram, b):
        if base <= t < end: refs[t] = refs.get(t, 0) + 1
    for p in range(0, len(b)-3, 4):
        v = struct.unpack_from('<I', b, p)[0]
        if base <= (v & ~1) < end: refs[v & ~1] = refs.get(v & ~1, 0) + 1
# function starts: push {.., lr} (b5xx) at even address
starts = [base+p for p in range(0, len(code)-1, 2) if code[p+1] == 0xB5]
out = []
for i, s in enumerate(starts):
    if s in refs: continue
    prev = code[s-base-2:s-base]
    if prev not in (b'\x70\x47', b'\xc0\x46', b'\x00\x00') and not (prev[1] == 0xBD): continue
    nxt = starts[i+1] if i+1 < len(starts) else end
    out.append((s, nxt - s))
for s, n in out:
    print('%08X %d' % (s, n))
