import json,os,struct,re,hashlib
from cmdan import Mem,B1,B2,md
T=json.load(open(os.path.expanduser('~/AI/pret/pokebw2/tools/script/field_commands.json')))['commands']
a1=json.load(open('an_b1.json')); a2=json.load(open('an_b2.json'))
def sig(mem,addr):
    code,_=mem.code(addr&~1,0x200)
    if code is None: return None
    out=[]
    for i in md.disasm(code,addr&~1):
        if i.mnemonic in('bl','blx'): out.append('bl')
        elif 'pc' in i.op_str and i.mnemonic.startswith('ldr'): out.append(i.mnemonic+' lit')
        elif i.mnemonic.startswith('b') and i.op_str.startswith('#'): out.append(i.mnemonic+' rel%d'%(int(i.op_str[1:],16)-i.address))
        else: out.append(i.mnemonic+' '+i.op_str)
        if (i.mnemonic.startswith('pop') and 'pc' in i.op_str) or i.mnemonic=='bx': break
    return hashlib.sha1('|'.join(out).encode()).hexdigest()
m1=Mem(B1['d'],B1['prefs']); m2=Mem(B2['d'],B2['prefs'])
s2={}
for k,v in a2.items():
    if v: s2.setdefault(sig(m2,int(v['addr'],16)),[]).append(k)
res={}; matched=0
for k,v in a1.items():
    if not v: continue
    sg=sig(m1,int(v['addr'],16)); cands=s2.get(sg,[])
    names=[T[c]['handler'] for c in cands if c in T]
    argsets={json.dumps(T[c]['args']) for c in cands if c in T}
    if len(argsets)==1:
        c=cands[0]; res[k]={'handler':T[c]['handler'] if len(cands)==1 else T[c]['handler']+'?', 'args':T[c]['args'],'src':'b2match:'+','.join(cands)}
        if 'flow' in T[c]: res[k]['flow']=T[c]['flow']
        matched+=1
    else:
        res[k]={'handler':'bw1_%d'%int(k),'args':v['reads'],'src':'analysis'}
        if v['flow']: res[k]['flow']=[{'jump':'jump','call':'call','end':'end','return':'return','wait':'wait'}[f] for f in v['flow']]
print(matched,len(res))
json.dump(res,open('bw1_cmds.json','w'),indent=0)
for k,v in res.items():
    i=int(k)
    if i<0x40 and str(i) in T:
        v['handler']=T[str(i)]['handler']; v['args']=T[str(i)]['args']; v['src']='vmcore'
        if 'flow' in T[str(i)]: v['flow']=T[str(i)]['flow']
        else: v.pop('flow',None)
    elif v['src']=='analysis':
        a=v['args']
        while len(a)>=2 and a[-1]=='u8' and a[-2]=='u32': a.pop()
json.dump(res,open('bw1_cmds.json','w'),indent=0)
def collapse(a):
    o=[]
    for x in a:
        if x=='u8' and o and o[-1]=='u8': continue
        o.append(x)
    return o
for k,v in res.items():
    if v['src']=='analysis' and k in T and T[k]['args']!=v['args'] and collapse(T[k]['args'])==collapse(v['args']):
        v['args']=T[k]['args']; v['src']='analysis+b2same-id'
json.dump(res,open('bw1_cmds.json','w'),indent=0)
for k,v in res.items():
    if v['src']=='analysis' and k in T and k in a2 and a2[k] and a2[k]['reads']==a1[k]['reads'] and T[k]['args']!=v['args']:
        v['args']=T[k]['args']; v['src']='analysis=b2analysis-same-id'
json.dump(res,open('bw1_cmds.json','w'),indent=0)
