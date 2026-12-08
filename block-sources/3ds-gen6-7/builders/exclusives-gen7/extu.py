import sys,os,hashlib,struct
T='/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-gen67/wt/block-sources/3ds-gen6-7/builders/postgame/gen67/tools-q7'
sys.path.insert(0,T)
from ctr import Ncch,RomFS,align
C='/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean/DLC/'
U={"S12":"Pokemon Sun Update v1.2 for Citra - pokemonerdotcom.cia","M12":"Pokemon Moon Update v1.2 for Citra - pokemonerdotcom.cia","US12":"Pokemon Ultra Sun v1.2 Update for Citra.cia","UM12":"Pokemon Ultra Moon v1.2 Update for Citra.cia"}
for k in sys.argv[1:]:
    f=open(C+U[k],'rb'); h=f.read(0x20)
    hs,_t,_v,cert,tik,tmd,meta=struct.unpack_from("<IHHIIII",h,0)
    a=align(hs,64);a=align(a+cert,64);a=align(a+tik,64);base=align(a+tmd,64)
    n=Ncch(f,base);code,_=n.code();os.makedirs(k,exist_ok=True);open(k+'/code.bin','wb').write(code)
    r=RomFS(f,base+n.romfs);fs=r.files()
    print(k,hex(n.tid),len(code),hashlib.sha1(code).hexdigest(),len(fs),[p for p in fs if p.startswith('a/0/8') or p.endswith('.cro')][:20])
    for p in fs:
        if p in('a/0/8/2','a/0/8/3','a/0/3/2','a/1/3/7','a/1/4/1') or p=='Battle.cro':
            d=os.path.join(k,p);os.makedirs(os.path.dirname(d),exist_ok=True);open(d,'wb').write(r.read(fs[p]))
