import sys,os
H=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(os.path.dirname(H),'postgame','gen67','tools-q7'))
from ctr import Image
def main():
    key,rom,out=sys.argv[1:4]
    img=Image(rom);n=img.ncch;files=img.romfs.files()
    d=os.path.join(out,key);os.makedirs(d,exist_ok=True)
    code,_=n.code()
    open(os.path.join(d,'code.bin'),'wb').write(code)
    open(os.path.join(d,'exheader.bin'),'wb').write(n.exh)
    for f in ('DllField.cro','static.crs'):
        open(os.path.join(d,f),'wb').write(img.romfs.read(files[f]))
    print(key,'%016X'%n.tid,len(code))
main()
