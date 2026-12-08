import sys, os, re, json
P = '/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-g123/wt/block-sources/gb-gen2/pc-events/proof'
sys.path.insert(0, P)
from pcev import Game
from prove import event_index
rom, sym, tree, work, label = sys.argv[1:6]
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
    raise SystemExit(name)
rows = []
cur = None
for l in open(os.path.join(tree, 'data/events/unnerf_regen_table.asm')):
    m = re.match(r'\s*map_id (\w+)', l)
    if m: cur = m.group(1)
    e = re.match(r'\s*dw (EVENT_\w+)', l)
    if e: rows.append((cur, e.group(1)))
t = Game(rom, sym, work)
t.new_game()
t.put_party([25])
BASE = t.e.save_state()
ef = t.a('wEventFlags')
def getf(name):
    k = event_index(tree, name); return (t.r8(ef + k // 8) >> (k % 8)) & 1
def setf(name, v):
    k = event_index(tree, name); b = t.r8(ef + k // 8)
    t.wr(ef + k // 8, [(b | (1 << (k % 8))) if v else (b & ~(1 << (k % 8)))])
def go(name, x=4, y=4):
    g, n = mapid(name)
    t.wr(t.a('wMapGroup'), [g]); t.wr(t.a('wMapNumber'), [n]); t.wr(t.a('wYCoord'), [y]); t.wr(t.a('wXCoord'), [x])
    t.wr(t.a('wDefaultSpawnpoint'), [0xFF]); t.wr(t.a('hMapEntryMethod'), [0xF1]); t.wr(t.a('wMapStatus'), [1]); t.wait(400)
maps = {}
for mp, fl in rows: maps.setdefault(mp, []).append(fl)
bad_before = []; bad_after = []
notloaded = []
for mp, fls in maps.items():
    t.e.load_state(BASE)
    setf('EVENT_BEAT_ELITE_FOUR', 0)
    for f in fls: setf(f, 1)
    go(mp)
    if (t.r8(t.a('wMapGroup')), t.r8(t.a('wMapNumber'))) != mapid(mp): notloaded.append(mp)
    bad_before += [f for f in fls if getf(f) != 1]
    t.e.load_state(BASE)
    setf('EVENT_BEAT_ELITE_FOUR', 1)
    for f in fls: setf(f, 1)
    go(mp)
    bad_after += [f for f in fls if getf(f) != 0]
legs = [f for _, f in rows if re.search('LUGIA|HO_OH|SNORLAX|GYARADOS|SUDOWOODO|SUICUNE|ELECTRODE|MASTER_BALL', f)]
ok('every regen map loaded', not notloaded, str(notloaded))
ok('%d regen rows on %d maps: still set before the Elite Four' % (len(rows), len(maps)), not bad_before, str(bad_before))
ok('%d regen rows: cleared on map entry after the Elite Four' % len(rows), not bad_after, str(bad_after))
ok('legendary / Master Ball rows among them', bool(legs), ' '.join(legs))
tab = []
lines = open(os.path.join(tree, 'data/events/unnerf_roamers.asm')).read().split('\n')
for i, l in enumerate(lines):
    m = re.match(r'\s*db (\w+), (\d+)', l)
    if m: tab.append(m.group(1))
t.e.load_state(BASE)
setf('EVENT_BEAT_ELITE_FOUR', 1)
setf('EVENT_RELEASED_THE_BEASTS', 1)
r1 = t.a('wRoamMon1Species'); step = t.a('wRoamMon2Species') - r1
for i in range(len(tab)): t.wr(r1 + i * step, [0])
go('ROUTE_29')
got = [t.r8(r1 + i * step) for i in range(len(tab))]
ok('caught/defeated roamers re-created after the Elite Four (%s)' % ','.join(tab), all(got), str(got))
lv = [t.r8(r1 + i * step + 1) for i in range(len(tab))]
ok('roamer levels 40', all(x == 40 for x in lv), str(lv))
def tms():
    return sum(t.rd(t.a('wTMsHMs'), 50))
def talk_at(mp, x, y):
    t.e.load_state(BASE)
    setf('EVENT_BEAT_ELITE_FOUR', 1)
    for f, v in PRE.get(mp, []): setf(f, v)
    if mp == 'VIOLET_GYM': t.wr(t.a('wJohtoBadges'), [0xff])
    go(mp, x, y)
    b = tms()
    t.talk('%s' % mp, 'AAAAAAAAAABBBBBB')
    return tms() - b
PRE = {'VIOLET_GYM': [('EVENT_BEAT_FALKNER', 1), ('EVENT_GOT_TM31_MUD_SLAP', 1)],
       'OLIVINE_GYM': [('EVENT_BEAT_JASMINE', 1), ('EVENT_GOT_TM23_IRON_TAIL', 1), ('EVENT_OLIVINE_GYM_JASMINE', 0)],
       'ROUTE_31': [('EVENT_GOT_TM50_NIGHTMARE', 1)]}
ok('Falkner gives TM31 again after the Elite Four', talk_at('VIOLET_GYM', 5, 2) == 1)
ok('Jasmine gives a TM again after the Elite Four', talk_at('OLIVINE_GYM', 5, 4) == 1)
ok('Route 31 man gives TM50 again after the Elite Four', talk_at('ROUTE_31', 17, 8) == 1)
print('RESULT', label, 'FAIL' if fails else 'PASS', fails)
