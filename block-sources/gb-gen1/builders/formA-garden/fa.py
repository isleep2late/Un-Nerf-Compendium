import sys,re,os,subprocess,hashlib,json
sys.path.insert(0,'tools')
from jpmap import *
W='/home/gyarados/AI/is2l-cloud/unc-gbjp/work/oak/'
J=W+'rgb-jp/'; Y=W+'yellow-jp/c1caps/mod/'
def defs(p):
    d={}
    for l in open(p):
        m=re.match(r'DEF (\S+) EQU (\S+)',l)
        if m:
            try: d[m[1]]=int(m[2][1:],16) if m[2][0]=='$' else int(m[2])
            except ValueError: pass
    return d
def build(key):
    ek={'aka':'pocketred','midori':'pocketgreen','ao':'pocketblue'}[key]
    src='../../v106/marowak/jp2/%s_new.gb'%key; rom=bytearray(open(src,'rb').read())
    B=(J+'e3aka/build-neither/aka/') if key=='aka' else J+'c1caps/build-neither/%s/'%key
    A=defs(B+'addrs.inc'); U=load(B+'unnerf.sym'); m={k:v for k,v in json.load(open('fa-%s.json'%key)).items() if v}
    S=load('wk/en/%s.sym'%ek); L4=load('/home/gyarados/AI/is2l-cloud/results-logs/v104/quant4/L4-jp-rgb/%s.sym'%key)
    def one(rx,lo=0,hi=None):
        x=[q for q in re.finditer(rx,bytes(rom[lo:hi]),re.S)]; assert len(x)==1,(key,rx,len(x)); return lo+x[0].start(),x[0]
    N={}
    for k,v in m.items(): N[k]=v
    for k in list(N):
        if k in A: assert A[k]==N[k] or k in('SetMapTextPointer',),(key,k,hex(A[k]),hex(N[k]))
    for k in ('wCurrentTileBlockMapViewPointer','wTextPredefFlag','TextScriptEnd','SetMapTextPointer','RestoreMapTextPointer','DisplayTextID','Predef','wCurMap'):
        if k in A: N[k]=A[k]
    N['wGameProgressFlagsEnd']=L4['wGameProgressFlagsEnd'][1]
    N['Predef']=A['Predef']
    r,_=one(rb'\x21..\xf0\xec\x22\xf0\xed\x77\xc9\xfa',0,0x4000); N['RestoreMapTextPointer']=r; N['SetMapTextPointer']=r+10
    for k in ('hExperience','hJoyHeld','hRandomAdd','hRandomSub','hSpriteIndexOrTextID','hWarpDestinationMap'): N[k]=S[k][1]
    for k in list(N):
        if k.startswith('UnNerf') or k in('BillsHouse_Object','ViridianCityText7','WriteMonMoves'): del N[k]
    bs=N['Bankswitch']; assert rom[bs:bs+4]==bytes([0xF0,0xB8,0xF5,0x78]),rom[bs:bs+16].hex()
    ld=lambda x,o: x[o]|x[o+1]<<8
    pt,bk,song,tm={'aka':(0x1bcb,0xc883,0xc693,0x719fe),'midori':(0x1bcb,0xc883,0xc693,0x719fe),'ao':(0x167,0xc275,0xc085,0x719ed)}[key]
    def hdr(i): b=rom[bk+i]; a=ld(rom,pt+2*i); return b,a,off(b,a)
    b,a,o=hdr(0x58); assert b==7; house=ld(rom,o+7); assert rom[off(7,house)]==0xCD and ld(rom,off(7,house)+1)==N['EnableAutoTextBoxDrawing']
    b,a,o=hdr(0x24); assert b==0x14; r25=ld(rom,o+7)+3; assert rom[off(0x14,r25)]==0xCD and ld(rom,off(0x14,r25)+1)==N['EnableAutoTextBoxDrawing']
    b,a,o=hdr(1); assert b==6; tp=ld(rom,o+5); t7=ld(rom,off(6,tp)+12)+1; assert rom[off(6,t7)-1]==8 and rom[off(6,t7)]==0x21; omt=ld(rom,off(6,t7)+1)
    assert rom[0x28:0x2b]==b'\x54\x5d\x21' and rom[0x2d]==6 and rom[0x2f]==0xCD
    q,mm=one(rb'\xcd..\x57\x06.\x21..\xc3'+re.escape(bytes([bs&255,bs>>8])),0x80000)
    N['UnNerfMaxLevelExp']=q%0x4000+0x4000; mb=q//0x4000
    assert set(rom[0x26*0x4000:0x27*0x4000])=={0xFF}
    al={'wStatusFlags3':'wd72d','hTextID':'hSpriteIndexOrTextID','wCurPartySpecies':'wcf91','wCurEnemyLevel':'wCurEnemyLVL','wCurSpecies':'wd0b5'}
    d=['DEF %s EQU $%04x'%x for x in N.items()]+['DEF %s EQU %s'%x for x in al.items()]
    d+=['DEF BANK_UnNerfMaxLevelExp EQU $%02x'%mb]
    for n in ('UnNerfCabinLanding','UnNerfWildHook','UnNerfEncounterRate','UnNerfPartyStatExp','UnNerfGlitchWild','UnNerfBattleMovesFar'):
        d+=['DEF %s EQU $%04x'%(n,U[n][1]),'DEF BANK_%s EQU $%02x'%(n,U[n][0])]
    d+=['DEF SITE_HOUSE EQU $%04x'%house,'DEF SITE_ROUTE25 EQU $%04x'%r25,'DEF SITE_OLDMAN EQU $%04x'%t7,'DEF OLDMAN_TEXT EQU $%04x'%omt,'DEF OLD_DISPATCH EQU $%04x'%ld(rom,0x2b),'DEF OLD_DISPATCH_BANK EQU $%02x'%rom[0x2e]]
    ovl='DEF wOverworldMap EQU $%04x'%A['wOverworldMap']; d+=[ovl,'DEF wTileMap EQU $c3a0','DEF SCREEN_WIDTH EQU 20','DEF SCREEN_HEIGHT EQU 18','DEF NUM_MOVES EQU 4','DEF NUM_STATS EQU 5','DEF OVERWORLD EQU 0','DEF ROUTE_25 EQU $24','DEF BILLS_HOUSE EQU $58','DEF BILLS_GARDEN EQU $e7','DEF BILLS_GARDEN_WIDTH EQU 10','DEF BILLS_GARDEN_HEIGHT EQU 9','DEF BILLS_HOUSE_WIDTH EQU 4','DEF SPRITE_FACING_UP EQU 4','DEF BIT_WARP_FROM_CUR_SCRIPT EQU 3','DEF EEVEE EQU $66','DEF FLAREON EQU $67','DEF JOLTEON EQU $68','DEF VAPOREON EQU $69','DEF UNNERF_GARDEN_FAR_TEXT EQU 0','DEF UNNERF_GARDEN_BATTLE_CHAIN EQU 1','DEF UNNERF_GARDEN_NATIVE_BATTLE EQUS "UnNerfBattleMovesFar"']
    e=open('c/en/%s.gbc'%ek,'rb').read(); ES=load('c/en/%s.sym'%ek)
    o=off(*ES['UnNerfGardenNext']); assert e[o+3]==0x3E; d.append('DEF SFX_GET_ITEM_2 EQU $%02x'%e[o+4])
    o=off(*ES['UnNerfGardenHouse.off'])-15; k=e.index(bytes([0x3E]),o-8); 
    sw=int(subprocess.run("grep -c x /dev/null",shell=True,capture_output=True,text=True).stdout or 0)
    x=[z for z in re.finditer(rb'\x3e(.)\xcd'+ES['PlaySoundWaitForCurrent'][1].to_bytes(2,'little')+rb'\xcd'+ES['WaitForSoundToFinish'][1].to_bytes(2,'little'),e[off(*ES['UnNerfGardenHouse.circle']):off(*ES['UnNerfGardenHouse.off'])],re.S)]; assert len(x)==1
    d.append('DEF SFX_SWITCH EQU $%02x'%x[0][1][0])
    JJ=lambda o:'$%04x'%ld(rom,o)
    ev,_=one(rb'\xfa..\x3d\x06\x00\x21..\x87\xcb\x10\x4f\x09\x2a\x66\x6f'); le,_=one(rb'\x3d\x01\x00\x00\x21..\x87\xcb\x10\x4f\x09\x2a\x66\x6f'); wr,_=one(rb'\x21..\x06\x00\xfa..\x3d\x87\xcb\x10\x4f\x09\x2a\x66\x6f')
    assert ld(rom,ev+7)==ld(rom,le+5)==ld(rom,wr+1) and ev//0x4000==0x0e
    rh,_=one(rb'\xe5\xfa(..)\xf5\xfa..\xea\\1\x3e.\xcd..\x21\\1\x7e\xc1\x70\xa7\xe1\x28\x04\xfe\x98\x38\x06\x3e\x01\xea..\xc9\xe5\x11\x00\x90'.replace(b'\\\\',b'\\'),0,0x4000)
    nm,_=one(rb'\x5f\x16\x00\x19\x19\x19\x19\x19\x11..\xd5\x01\x05\x00\xcd..\x21..\x36\x50\xd1',0,0x4000)
    xs=[q for q in re.finditer(rb'\xd5\xfa..\x57(\x21..\x06.)\xcd..\xd1',bytes(rom[0xc000:0x10000]),re.S)]; assert len(xs)==2 and xs[0][1]==xs[1][1],(key,len(xs)); xb,xa=xs[0][1][4],xs[0][1][1]|xs[0][1][2]<<8
    fg=U['UnNerfFlagGuard'][1]; assert rom[fg:fg+4]==b'\x79\x3c\x20\x09' and rom[fg+13:fg+17]==b'\xe5\xd5\xc5\xc3'
    dm,_=one(rb'\xcd..\x47\xe6\x0f\x87\x87\x87\xea..\x78\xcb\x37\xe6\x0f\x87\x87\x87',0,0x4000)
    hs=0xf0; assert rom[hs:hs+6]==bytes([0xfa])+rom[hs+1:hs+3]+b'\xea'+rom[hs+4:hs+6] and rom[hs+6]==6 and rom[hs+8]==0x21; mh=ld(rom,hs+4)
    add=lambda b,i:'$%04x'%(ld(rom,b)+i)
    tbl=off(0x0e,ld(rom,ev+7)); z=off(0x0e,ld(rom,tbl+2*0x1e)); assert rom[z:z+2]==b'\0\0',(key,rom[z:z+4].hex())
    own=[q for q in re.finditer(rb'\x3d\x4f\x06\x02\x21(..)',bytes(rom[0xc000:0x10000]),re.S)]; ow={q[1] for q in own}; assert len(ow)==1,(key,ow); ow=int.from_bytes(ow.pop(),'little')
    d+=['DEF wEvoOldSpecies EQU '+JJ(ev+1),'DEF EvosMovesPointerTable EQU '+JJ(ev+7),'DEF wNameBuffer EQU '+JJ(nm+9),'DEF wNamedObjectIndex EQU '+JJ(rh+2),'DEF wPokedexNum EQU '+JJ(rh+2),'DEF wMonHIndex EQU '+JJ(hs+4),'DEF wMonHTypes EQU $%04x'%(mh+6),'DEF wMonHSpriteDim EQU $%04x'%(mh+10),'DEF wMonHGrowthRate EQU $%04x'%(mh+19),
        'DEF NUM_POKEMON EQU 151','DEF UNNERF_NAME_LENGTH EQU 5','DEF UNNERF_KANA EQU 1','DEF CalcExperience EQU $%04x'%xa,'DEF BANK_CalcExperience EQU $%02x'%xb,'DEF OLD_HEADER_FIX EQU '+JJ(hs+9),'DEF OLD_HEADER_FIX_BANK EQU $%02x'%rom[hs+7],'DEF wPokedexOwned EQU $%04x'%ow,'DEF wPokedexSeen EQU $%04x'%(ow+19)]
    ao_,mm=one(rb'\x21..\xcd(..)\x11'+mh.to_bytes(2,'little')+rb'\x01\x1c\x00',0,0x4000); N['AddNTimes']=int.from_bytes(mm[1],'little')
    d=list(dict.fromkeys(d)); seen=set(); d=[x for x in d if not (x.split()[1] in seen or seen.add(x.split()[1]))]
    wd='c/fa/wk-'+key; os.makedirs(wd,exist_ok=True)
    g=open('src/unnerf_garden.asm').read().replace('INCLUDE "data/maps/unnerf_garden_glitch.asm"','INCLUDE "glitch.inc"').replace('INCLUDE "data/maps/unnerf_glitch_learn.asm"','INCLUDE "learn.inc"').replace('INCLUDE "engine/overworld/unnerf_glitch_guards.asm"','INCLUDE "guards.asm"').replace('predef WriteMonMoves','ld a, $%02x\n\tcall Predef'%A['PREDEF_WRITE_MON_MOVES'])
    g=re.sub(r'BANK\((UnNerf\w+|UNNERF_GARDEN_NATIVE_BATTLE)\)',lambda z:'BANK_'+('UnNerfBattleMovesFar' if 'NATIVE' in z[1] else z[1]),g)
    q=open('src/unnerf_glitch_guards.asm').read()+open('tools/fa_guards.asm').read(); open(wd+'/guards.asm','w').write(q.replace('BANK(CalcExperience)','BANK_CalcExperience'))
    po=re.search(re.escape(e[off(*ES['PokedexOrder']):][:40]),bytes(rom)).start(); do=rom[po:po+255]; real={}
    for i in range(190): real.setdefault(do[i],i+1)
    gl=[(i,do[i-1],real[do[i-1]]) for i in range(0xbf,0xff) if 1<=do[i-1]<=151]
    open(wd+'/learn.inc','w').write('UnNerfGlitchLearn::\n'+''.join('\tdb $%02x, $%02x\n'%(a,c) for a,b_,c in gl)+'\tdb 0\n'); json.dump(gl,open(wd+'/slots.json','w'))
    open(wd+'/garden.asm','w').write(g); open(wd+'/glitch.inc','w').write(open('src/glitch_%s.asm'%key).read()); open(wd+'/defs.inc','w').write('\n'.join(d)+'\n')
    open(wd+'/main.asm','w').write('INCLUDE "%smacros/const.asm"\nINCLUDE "%smacros/coords.asm"\nINCLUDE "%smacros/scripts/text.asm"\nINCLUDE "%sconstants/charmap.asm"\nINCLUDE "defs.inc"\nSECTION "Garden", ROMX[$4000], BANK[$26]\nINCLUDE "garden.asm"\nINCLUDE "%s"\n'%(Y,Y,Y,Y,os.path.abspath('tools/fa_house.asm')))
    r=subprocess.run("rgbasm -o main.o main.asm && rgblink -O '%s' -m out.map -n out.sym -o out.gb main.o"%os.path.abspath(src),shell=True,cwd=wd,capture_output=True,text=True)
    if r.returncode: raise SystemExit(key+r.stdout+r.stderr)
    new=bytearray(open(wd+'/out.gb','rb').read()); Z=load(wd+'/out.sym'); al_=set(range(0x26*0x4000,0x27*0x4000))|{0x14e,0x14f}
    def put(o,bs_,old=None):
        if old is not None: assert rom[o:o+len(old)]==bytes(old),(key,hex(o),rom[o:o+8].hex(),bytes(old).hex())
        new[o:o+len(bs_)]=bytes(bs_); al_.update(range(o,o+len(bs_)))
    w=lambda a:[a&255,a>>8]
    def far(o,old,nn): put(o,[6,0x26,0x21]+w(Z[nn][1]),[6,U[old][0],0x21]+w(U[old][1]))
    far(off(A.get('RATE_SITE_BANK',4),A['RATE_SITE_ADDR']),'UnNerfEncounterRate','UnNerfGardenRate')
    far(off(A.get('REPEL_SITE_BANK',4),A['REPEL_SITE_ADDR']),'UnNerfWildHook','UnNerfGardenWildHook')
    far(off(3,A['PARTY_STATEXP_ADDR']),'UnNerfPartyStatExp','UnNerfGardenPartyStatExp')
    far(U['UnNerfBattleMoves'][1],'UnNerfBattleMovesFar','UnNerfGardenBattle')
    far(U['UnNerfInitBattleSpecies'][1],'UnNerfGlitchWild','UnNerfGardenInitSpecies')
    far(U['UnNerfLoadDestWarp'][1]+2,'UnNerfCabinLanding','UncGardenLanding')
    put(0x2b,w(Z['UncGardenDispatch'][1])+[6,0x26])
    for bb,s in ((7,house),(0x14,r25),(6,t7)): put(off(bb,s),[0xEF,0,0])
    put(pt+2*0xe7,w(Z['BillsGarden_h'][1])); put(bk+0xe7,[0x26]); put(song+2*0xe7,rom[song+2*0x24:song+2*0x24+2]); put(tm,[0xe8],[0xe7])
    F=lambda n:[6,0x26,0x21]+w(Z[n][1])+[0xCD,bs&255,bs>>8]
    put(ev,F('UnNerfEvoPtr')+[0]*6); put(le,F('UnNerfLearnPtr')+[0]*4); put(wr,F('UnNerfLearnPtr')+[0]*6)
    ant=rom[off(0,rh):rh+40]; m2=rom[rh+1:rh+4]; cs=rom[rh+6:rh+8]; pd=rom[rh+11:rh+16]
    body=[0x21]+list(rom[rh+2:rh+4])+[0xfa]+list(cs)+[0x46,0xc5,0xe5,0x77]+list(pd)+[0xe1,0x7e,0xc1,0x70,0x3d,0xfe,151,0x38,12,0xe1,0xfa]+w(N['wNumHoFTeams'])+[0xa7,0xc0,0x3e,1,0xea]+list(cs)+[0xc9]
    assert len(body)==36,(len(body)); put(rh+1,body)
    cd=list(rom[nm+15:nm+18]); an=N['AddNTimes']; put(nm,[1,5,0,0xcd]+w(an)+list(rom[nm+8:nm+11])+cd+F('UnNerfMonName')+[0]*4)
    for q in xs: put(0xc000+q.start(1),[0x21]+w(Z['UnNerfGlitchExp'][1])+[6,0x26])
    put(hs+6,[6,0x26,0x21]+w(Z['UnNerfHeaderGuardFA'][1]))
    put(fg,[0xe5,0xd5,0xc5]+F('UnNerfFlagFar')+[0x42,0x4b]+list(rom[fg+16:fg+19])+[0,0,0])
    Zr=lambda n:[0]*n
    cry,cm=one(rb'\x3d\x4f\x06\x00\x21(..)\x09\x09\x09\x3e\x0e\xcd..\x2a\x47\x2a\xea..\x7e\xea..\xcd..\x78\x0e\x14\x07\x80\x81\xc9',0,0x4000)
    old_=list(rom[cry:cry+35]); assert old_[-7:]==[0x78,0x0e,0x14,0x07,0x80,0x81,0xc9]
    ct=int.from_bytes(cm[1],'little')-3; put(cry,[0x4f,0x06,0x00,0x21]+w(ct)+old_[7:-7]+[0x78,0xfe,0x26,0x9f,0xa0,0xc3,0x3b,0x00])
    put(0x3b,[0x47,0x87,0x80,0x18,0x03],Zr(5)); put(0x43,[0xc6,0x14,0xc9],Zr(3))
    put(1,[0xcd]+list(rom[dm+1:dm+3])+[0xd5,0x5f,0x18,0x41],Zr(7)); put(0x49,[6,0x26,0x21]+w(Z['UnNerfClampDim'][1])+[0x18,3],Zr(7)); put(0x53,[0xcd,bs&255,bs>>8,0x18,3],Zr(5)); put(0x5b,[0x7b,0xd1,0xc9],Zr(5)); put(dm+1,[1,0])
    s=(sum(new)-new[0x14e]-new[0x14f])&0xffff; new[0x14e]=s>>8; new[0x14f]=s&255
    assert all(new[i]==rom[i] or i in al_ for i in range(len(rom)))
    open('c/fa/%s.gb'%key,'wb').write(new)
    sy={**{k:(0 if v<0x8000 or v>=0x8000 else 0,v) for k,v in N.items() if k!='UnNerfMaxLevelExp'},**{k:v for k,v in L4.items() if v[1]>=0x8000},**{k:v for k,v in U.items()},**Z}
    sy['hTextID']=(0,0xff8c); sy['CalcLevelFromExperience']=(mb,0x4016)
    sy['wEnemyMonMoves']=(0,N['wEnemyMonMoves'])
    en=open('wk/en/%s.gbc'%ek,'rb').read(); v=find(en,S,bytes(rom),'LoadMonData').most_common(1); sy['LoadMonData']=(0,v[0][0])
    open('c/fa/%s.sym'%key,'w').write(''.join('%02x:%04x %s\n'%(v[0],v[1],k) for k,v in sorted(sy.items())))
    print(key,hashlib.sha1(new).hexdigest(),'garden',len([1 for i in range(0x98000,0x9c000) if new[i]!=rom[i]]),'maxlevel %02x:%04x'%(mb,N['UnNerfMaxLevelExp']))
for k in sys.argv[1:]: build(k)
