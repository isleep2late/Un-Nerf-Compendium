import capstone, struct, sys
d = open(sys.argv[1],"rb").read()
lo, hi = int(sys.argv[2],16), int(sys.argv[3],16)
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM); md.skipdata=True
for a,s,m,o in md.disasm_lite(d[lo:hi], lo): print("%06X %s %s" % (a,m,o))
