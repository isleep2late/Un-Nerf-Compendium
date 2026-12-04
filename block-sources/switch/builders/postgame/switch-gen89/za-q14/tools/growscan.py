"""growscan <image> <text end>: sites shaped like SV's growth-row read: cmp wN,#8 ; csel ..,hi ; madd ; ldr w,[x,x,lsl #2]."""
import sys, array, capstone
img = open(sys.argv[1], 'rb').read(); e = int(sys.argv[2], 16)
d = array.array('I'); d.frombytes(img[:e])
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
want = 0x7100001F | (8 << 10)
for i, w in enumerate(d):
    if (w & 0xFFFFFC1F) != want: continue
    a = i * 4
    L = list(md.disasm(img[a:a + 48], a))
    if len(L) < 3 or L[1].mnemonic != 'csel' or not L[1].op_str.endswith('hi'): continue
    if not any(x.mnemonic in ('madd', 'umaddl') for x in L[2:7]): continue
    ld = [x for x in L[2:12] if x.mnemonic == 'ldr' and ('lsl #2' in x.op_str or 'uxtw #2' in x.op_str or '#0x190' in x.op_str)]
    print(hex(a), '|', '; '.join(f'{x.mnemonic} {x.op_str}' for x in L[:10]), '|', [hex(x.address) for x in ld])
