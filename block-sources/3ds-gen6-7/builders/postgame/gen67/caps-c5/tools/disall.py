import sys, json, capstone
code = open(sys.argv[1], "rb").read()
meta = json.load(open(sys.argv[2]))[sys.argv[3]]
tsize = meta["text"][1]
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
md.skipdata = True
with open(sys.argv[4], "w") as o:
    for i in md.disasm_lite(code[:tsize], 0x100000):
        o.write("%08X %s %s\n" % (i[0], i[2], i[3]))
