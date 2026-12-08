import sys, os, re, json
P = '/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-g123/wt/block-sources/gb-gen2/pc-events/proof'
sys.path.insert(0, P)
from pcev import Game
from prove import event_index
rom, sym, tree, work = sys.argv[1:5]
fails = []
def ok(n, c, d=""):
    print("PASS" if c else "FAIL", n, d, flush=True)
    if not c: fails.append(n)
def mapid(name):
    g = 0; n = 0
    for l in open(os.path.join(tree, 'constants/map_constants.asm')):
        if re.match(r'\s*newgroup', l): g += 1; n = 0
        m = re.match(r'\s*map_const\s+(\w+)', l)
        if m:
            n += 1
            if m.group(1) == name: return g, n
t = Game(rom, sym, work)
t.new_game()
t.put_party([25])
ef = t.a('wEventFlags')
def getf(k): return (t.r8(ef + k // 8) >> (k % 8)) & 1
def setf(k, v):
    b = t.r8(ef + k // 8); t.wr(ef + k // 8, [(b | (1 << (k % 8))) if v else (b & ~(1 << (k % 8)))])
CEL = event_index(tree, 'EVENT_ERIN_READY_FOR_REMATCH') + 1
E4 = event_index(tree, 'EVENT_BEAT_ELITE_FOUR')
def go(name, x, y):
    g, n = mapid(name)
    t.wr(t.a('wMapGroup'), [g]); t.wr(t.a('wMapNumber'), [n]); t.wr(t.a('wYCoord'), [y]); t.wr(t.a('wXCoord'), [x])
    t.wr(t.a('wDefaultSpawnpoint'), [0xFF]); t.wr(t.a('hMapEntryMethod'), [0xF1]); t.wr(t.a('wMapStatus'), [1]); t.wait(480)
setf(E4, 0)
go('ILEX_FOREST', 8, 23)
t.talk('pre', 'BBBB')
ok('before the Elite Four: no Celebi', len(t.party()) == 1)
setf(E4, 1)
go('ILEX_FOREST', 8, 23)
t.talk('gift', 'AAAAAAAABBBB')
p = t.party()
c = p[-1] if len(p) > 1 else {}
ok('after the Elite Four: Celebi given', c.get('species') == 251, str(c))
ok('Celebi is the PCNY template', c.get('level') == 5 and c.get('ot') == 'PCNYa' and c.get('caught') == '057f' and sorted(c.get('moves', [])) == sorted([73, 93, 215, 105]), str(c))
ok('flag set', getf(CEL) == 1)
go('ILEX_FOREST', 8, 23)
t.talk('again', 'AAAABBBB')
ok('second visit in the same cycle: nothing', len(t.party()) == 2)
t.start_menu_save()
open(os.path.join(work, 'given.sav'), 'wb').write(t.e.savedata())
t.wr(t.a('wPartyMon1') + 0x30 + 0x1D, [0, 0])
t.start_menu_save()
open(os.path.join(work, 'plant-nometdata.sav'), 'wb').write(t.e.savedata())
t.wr(t.a('wPartyMon1') + 0x30 + 0x1D, [5, 0x7f])
for _ in range(5):
    t.wr(t.a('wPartyCount'), [6]); t.wr(t.a('wPartySpecies'), [25, 251, 25, 25, 25, 25, 0xff])
setf(CEL, 0)
go('ILEX_FOREST', 8, 23)
t.talk('full', 'AAAABBBB')
ok('full party: nothing given, flag stays clear', t.r8(t.a('wPartyCount')) == 6 and getf(CEL) == 0)
t.wr(t.a('wPartyCount'), [2]); t.wr(t.a('wPartySpecies'), [25, 251, 0xff])
setf(CEL, 1)
go('HALL_OF_FAME', 4, 13)
for _ in range(60):
    t.keys('A', gap=60)
    if getf(CEL) == 0: break
t.shot('hof')
ok('Hall of Fame clears the flag', getf(CEL) == 0)
print('RESULT', 'FAIL' if fails else 'PASS', fails)
