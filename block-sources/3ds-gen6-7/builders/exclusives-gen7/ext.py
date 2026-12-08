import sys,os,hashlib
sys.path.insert(0,'/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-gen67/wt/block-sources/3ds-gen6-7/builders/postgame/gen67/tools-q7')
from ctr import Image
C='/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean/'
G={'S':'Pokemon Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds','M':'Pokemon Moon (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds','US':'Pokemon Ultra Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds','UM':'Pokemon Ultra Moon (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds'}
def main(keys,paths):
  for k in keys:
    im=Image(C+G[k]);os.makedirs(k,exist_ok=True)
    code,_=im.ncch.code();open(k+'/code.bin','wb').write(code)
    fs=im.romfs.files()
    print(k,hex(im.ncch.tid),len(code),hashlib.sha1(code).hexdigest(),[p for p in fs if p.endswith('.cro')][:40])
    for p in paths:
        if p in fs:
            d=os.path.join(k,p);os.makedirs(os.path.dirname(d),exist_ok=True);open(d,'wb').write(im.romfs.read(fs[p]))

if __name__=='__main__':
    main(sys.argv[1:],['a/0/3/2','a/1/3/7','a/1/4/1','Battle.cro'])
