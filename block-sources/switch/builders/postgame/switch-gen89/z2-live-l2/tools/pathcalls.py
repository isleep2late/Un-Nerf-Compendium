import sys,capstone,re,subprocess
im=open(sys.argv[1],'rb').read()
md=capstone.Cs(capstone.CS_ARCH_ARM64,capstone.CS_MODE_ARM)
out=subprocess.run(['python3','xref.py',sys.argv[1],'343fc90',sys.argv[2]],capture_output=True,text=True).stdout
sites=[int(x,16) for x in re.findall(r"'bl', '(0x[0-9a-f]+)'",out)]
def strs_before(s,n=0x60):
    pages={}; res=[]
    for i in md.disasm(im[s-n:s],s-n):
        ops=[o.strip() for o in i.op_str.split(',')]
        if i.mnemonic=='adrp': pages[ops[0]]=int(ops[1].lstrip('#'),16)
        elif i.mnemonic=='add' and len(ops)==3 and ops[1] in pages and ops[2].startswith('#'):
            a=pages[ops[1]]+int(ops[2].lstrip('#'),16)
            if 0x3440000<=a<0x4383000:
                e=im.index(b'\0',a); res.append(im[a:e][:100].decode('latin1'))
    return res
if __name__=='__main__':
    for s in sites: print(hex(s), strs_before(s)[-1:])
