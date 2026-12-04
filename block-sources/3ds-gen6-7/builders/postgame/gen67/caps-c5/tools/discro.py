import sys, struct, capstone
d = open(sys.argv[1], "rb").read()
co, cs = struct.unpack_from("<II", d, 0xB0)
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
md.skipdata = True
with open(sys.argv[2], "w") as o:
    for i in md.disasm_lite(d[co:co + cs], co):
        o.write("%08X %s %s\n" % (i[0], i[2], i[3]))
