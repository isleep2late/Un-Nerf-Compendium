"""ctx100 <image> <text end> <imm>: every 'cmp wN,#imm' with 4 instructions before and 2 after."""
import sys, array, capstone
img = open(sys.argv[1], 'rb').read(); e = int(sys.argv[2], 16); v = int(sys.argv[3], 0)
d = array.array('I'); d.frombytes(img[:e]); md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
for i, w in enumerate(d):
    if (w & 0x7FFFFC1F) == (0x7100001F | (v << 10)):
        a = i * 4; L = list(md.disasm(img[a - 16:a + 12], a - 16))
        print(hex(a), ' ; '.join(f'{x.mnemonic} {x.op_str}' for x in L))
