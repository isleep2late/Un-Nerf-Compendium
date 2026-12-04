import sys, capstone, re
md=capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
def loops(img, sites):
    out=[]
    for a in sites:
        prev=next(md.disasm(img[a-4:a],a-4)); cur=next(md.disasm(img[a:a+4],a))
        m=re.fullmatch(r'w8, (w\d+), #0xff', prev.op_str)
        assert prev.mnemonic=='and' and m and cur.op_str=='w8, #0x65', (hex(a), prev.op_str, cur.op_str)
        r=m.group(1)
        out.append((a-4, f'mov w8, {r}')); out.append((a, 'cmp w8, #0x100'))
        for x in md.disasm(img[a+8:a+8+4*4], a+8):
            if x.mnemonic=='and' and x.op_str==f'w8, {r}, #0xff':
                out.append((x.address, f'mov w8, {r}')); break
        else: raise SystemExit(f'no post-loop and at {a:#x}')
    return out
