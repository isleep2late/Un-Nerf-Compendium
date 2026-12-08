import json,struct,re,sys,capstone
from functools import lru_cache
md=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB)
class Mem:
    def __init__(s,d,prefs):
        m=json.load(open(d+'/meta.json'))
        s.arm9=(m['arm9'],open(d+'/arm9.bin','rb').read())
        s.ov={int(k):(v,open(d+'/ov%03d.bin'%int(k),'rb').read()) for k,v in m['ov'].items()}
        s.prefs=prefs
    def seg(s,a):
        b,dat=s.arm9
        if b<=a<b+len(dat): return (b,dat)
        for o in s.prefs:
            b,dat=s.ov[o]
            if b<=a<b+len(dat): return (b,dat)
        return None
    def code(s,a,n=0x800):
        sg=s.seg(a)
        if not sg: return None,None
        b,dat=sg; return dat[a-b:a-b+n],sg
NOWRITE=('str','strb','strh','cmp','cmn','tst','push','pop','b','bl','blx','bx','beq','bne','bhi','bls','blo','bhs','bge','blt','bgt','ble','bmi','bpl','bcs','bcc','stm','stmia')
def analyse(mem,prims,flows,pcoff,start,depth=0,seen=None):
    if depth>5: return [],set()
    seen=seen or set()
    code,sg=mem.code(start)
    if code is None: return [],set()
    base=start
    insns={}
    work=[start]; limit=start+len(code)
    while work:
        a=work.pop()
        if a in insns or a<start or a>=limit-4: continue
        cur=a
        while cur<limit-4 and cur not in insns:
            got=list(md.disasm(code[cur-base:cur-base+4],cur,1))
            if not got: break
            i=got[0]; insns[cur]=i; cur+=i.size
            mn=i.mnemonic
            if mn.startswith('pop') and 'pc' in i.op_str: break
            if mn=='bx': break
            if mn in('b','b.w'):
                t=int(i.op_str.lstrip('#'),16)
                if start<=t<start+0x1000: work.append(t)
                break
            if re.match(r'b(eq|ne|hi|ls|lo|hs|cs|cc|ge|lt|gt|le|mi|pl)$',mn):
                work.append(int(i.op_str.lstrip('#'),16))
            if mn=='add' and i.op_str.startswith('pc'): break
            if mn=='mov' and i.op_str.startswith('pc'): break
    vm={'r0'}; slots=set(); reads=[]; flow=set(); cond=False
    for a in sorted(insns):
        i=insns[a]; mn=i.mnemonic; ops=[o.strip() for o in i.op_str.split(',')]
        if re.match(r'b(eq|ne|hi|ls|lo|hs|cs|cc|ge|lt|gt|le|mi|pl)$',mn): cond=True
        if mn in('bl','blx') and ops[0].startswith('#'):
            t=int(ops[0].lstrip('#'),16)
            if t in prims:
                if 'r0' in vm: reads.append((prims[t],cond))
            elif t in flows:
                if 'r0' in vm: flow.add(flows[t])
            elif 'r0' in vm and t not in seen:
                r,f=analyse(mem,prims,flows,pcoff,t,depth+1,seen|{t})
                reads+= [(k,c or cond) for k,c in r]; flow|=f
            vm-= {'r0','r1','r2','r3','r12'}
            continue
        if mn.startswith('str') and len(ops)>=2 and ops[1].startswith('[sp'):
            m=re.match(r'\[sp(?:, #(0x[0-9a-f]+|\d+))?\]',','.join(ops[1:]).replace(' ',''))
            off=','.join(ops[1:])
            if ops[0] in vm: slots.add(off)
            else: slots.discard(off)
            continue
        if mn.startswith('ldr') and len(ops)>=2:
            src=','.join(ops[1:])
            if src.startswith('[sp'):
                if src in slots: vm.add(ops[0])
                else: vm.discard(ops[0])
                continue
            m=re.match(r'\[(r\d+),#(0x[0-9a-f]+|\d+)\]',src.replace(' ',''))
            if m and m.group(1) in vm and int(m.group(2),0)==pcoff and mn=='ldr':
                k='u8'
                addrs=sorted(insns); idx=addrs.index(a)
                for a2 in addrs[idx+1:idx+5]:
                    j=insns[a2]; o2=[x.strip() for x in j.op_str.split(',')]
                    if j.mnemonic=='adds' and len(o2)==3 and o2[1]==ops[0] and o2[2] in('#1','#2','#4'):
                        k={'#1':'u8','#2':'u16','#4':'u32'}[o2[2]]; break
                reads.append((k,cond))
            vm.discard(ops[0]); continue
        if mn in('adds','add','mov','movs','subs') and len(ops)==3 and ops[2] in('#0','#0x0') and mn in('adds','subs') or (mn in('mov','movs') and len(ops)==2 and ops[1].startswith('r')):
            src=ops[1]
            if src in vm: vm.add(ops[0])
            else: vm.discard(ops[0])
            continue
        if ops and re.match(r'r\d+$',ops[0]) and mn not in NOWRITE and not mn.startswith(('str','cmp','tst','b')):
            vm.discard(ops[0])
    return reads,flow
def table(d,prefs,tabov,tab,n,prims,flows,pcoff):
    mem=Mem(d,prefs)
    b,dat=mem.ov[tabov]
    ptrs=struct.unpack_from('<%dI'%n,dat,tab-b)
    out={}
    for c,p in enumerate(ptrs):
        if p==0: out[c]=None; continue
        r,f=analyse(mem,prims,flows,pcoff,p&~1)
        out[c]={'reads':[k for k,_ in r],'cond':any(cc for _,cc in r),'flow':sorted(f),'addr':hex(p)}
    return out
B2=dict(d='xb2',prefs=[12,36,33,27,104],tabov=12,tab=0x216b538,n=755,
 prims={0x20159e8:'u16',0x2015a04:'u32',0x21548e8:'var',0x2154910:'any'},
 flows={0x2015a68:'jump',0x2015a6c:'call',0x2015a88:'wait',0x2015924:'end',0x2015a7c:'return'},pcoff=0x20)
B1=dict(d='xb',prefs=[10,21,20,18],tabov=10,tab=0x217062c,n=609,
 prims={0x2011330:'u16',0x201134c:'u32',0x2159ae8:'var',0x2159b10:'any'},
 flows={0x20113b0:'jump',0x20113b4:'call',0x20113d0:'wait',0x2011290:'end',0x20113c4:'return'},pcoff=0x14)
if __name__=='__main__':
    cfg=B2 if sys.argv[1]=='b2' else B1
    t=table(**cfg)
    json.dump(t,open(sys.argv[2],'w'),indent=0)
