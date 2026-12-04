import sys, struct, re, capstone
f, val = sys.argv[1], int(sys.argv[2], 0)
ctx = int(sys.argv[3]) if len(sys.argv) > 3 else 6
d = open(f, "rb").read()
if f.endswith(".cro"):
    base = 0
    co, cs = struct.unpack_from("<II", d, 0xB0)
else:
    base = 0x100000
    co, cs = 0, int(sys.argv[4], 0)
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
md.skipdata = True
ins = list(md.disasm_lite(d[co:co + cs], co + base))
for k, i in enumerate(ins):
    m = re.match(r"(\w+), \[pc, #(-?0x[0-9a-f]+|\d+)\]", i[3])
    if i[2].startswith("ldr") and m:
        t = i[0] + 8 + int(m.group(2), 0)
        if 0 <= t - base < len(d) - 4 and struct.unpack_from("<I", d, t - base)[0] == val:
            print("---- lit %X" % t)
            for j in ins[max(0, k - ctx):k + ctx]:
                print("%08X %s %s" % (j[0], j[2], j[3]))
