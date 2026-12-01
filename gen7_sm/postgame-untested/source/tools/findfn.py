import sys, struct, capstone
LIM = {"X":0xd00,"Y":0xd00,"OR":0xd00,"AS":0xd00,"S":0xf80,"M":0xf80,"US":0x1340,"UM":0x1340}
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
def find(g):
    d = open("code-clean/%s.code.bin" % g, "rb").read()
    lim = LIM[g]
    res = []
    for o in range(0, len(d) - 4, 4):
        w = struct.unpack_from("<I", d, o)[0]
        if w != 0xe3510000:
            continue
        ins = list(md.disasm(d[o:o + 0x90], o + 0x100000))
        txt = [(i.mnemonic, i.op_str) for i in ins]
        ops = " | ".join("%s %s" % t for t in txt[:36])
        if "cmp r1, #0x3000" not in ops or ("cmp r1, #%#x" % lim) not in ops:
            continue
        end = None
        for j, i in enumerate(ins):
            if i.mnemonic in ("bx",) or (i.mnemonic == "pop" and "pc" in i.op_str):
                end = j; break
        body = " | ".join("%s %s" % t for t in txt[:end + 1]) if end is not None else ops
        kind = "?"
        if "tst" in body: kind = "check"
        elif "orr" in body and "strb" in body: kind = "set"
        elif "eor" in body and "strb" in body: kind = "reset"
        res.append((o + 0x100000, kind, txt[0], txt[1]))
    return res
for g in sys.argv[1:]:
    for a, k, i0, i1 in find(g):
        print(g, "%X" % a, k, i0, i1)
