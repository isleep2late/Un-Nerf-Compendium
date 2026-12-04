import sys,os; sys.path.insert(0,os.path.dirname(__file__)); from probe import *
PG=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')
d,A,ram=load(os.path.join(PG,sys.argv[1])); trp=int(sys.argv[2])
for q in range(0,len(A)-10,2):
    if A[q+1]==0x4B and A[q+2:q+6]==bytes.fromhex('021c081c') and (trp<0 or A[q+6]==trp) and A[q+7]==0x21 and A[q+8:q+10]==bytes.fromhex('1847'):
        W=ram+q; print('wrapper %X'%W)
for c in callers(A,ram,W): print('caller %X'%c)
c=callers(A,ram,W)[int(sys.argv[3]) if len(sys.argv)>3 else 0]
print(dis(A,ram,c-0x60,0x380))
