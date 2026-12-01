import sys,glob,re
d="/path/to/AI/is2l-cloud/unc-gbjp/work/postgame/hgss/pokeheartgold/files/fielddata/script/scr_seq/"
m,lab,n=sys.argv[1],sys.argv[2],int(sys.argv[3])
f=[x for x in glob.glob(d+"scr_seq_*_%s.s"%m)][0]
L=open(f).read().split("\n")
for i,l in enumerate(L):
    if l.strip()==lab+":" or l.strip()=="scr_seq_%s_%s:"%(m,lab):
        print("\n".join(L[i:i+n])); break
