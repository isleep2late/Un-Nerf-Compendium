import re, os, sys, json, glob, subprocess

W = '/path/to/AI/is2l-cloud/unc-gbjp/work/oak/en-rby/b11/'
SINGLE_TM = [3, 4, 8, 10, 12, 14, 16, 19, 20, 22, 25, 26, 30, 40, 43, 44, 45, 47]
REGEN_ITEMS = ['RARE_CANDY', 'HP_UP', 'PROTEIN', 'IRON', 'CARBOS', 'CALCIUM']
EVENTS = [
    ('PEWTER_GYM', ['EVENT_GOT_TM34']), ('CERULEAN_GYM', ['EVENT_GOT_TM11']), ('VERMILION_GYM', ['EVENT_GOT_TM24']),
    ('CELADON_GYM', ['EVENT_GOT_TM21']), ('FUCHSIA_GYM', ['EVENT_GOT_TM06']), ('SAFFRON_GYM', ['EVENT_GOT_TM46']),
    ('CINNABAR_GYM', ['EVENT_GOT_TM38']), ('VIRIDIAN_GYM', ['EVENT_GOT_TM27']), ('VIRIDIAN_CITY', ['EVENT_GOT_TM42']),
    ('CELADON_CITY', ['EVENT_GOT_TM41']), ('CELADON_MART_3F', ['EVENT_GOT_TM18']),
    ('CELADON_MART_ROOF', ['EVENT_GOT_TM13', 'EVENT_GOT_TM48', 'EVENT_GOT_TM49']), ('COPYCATS_HOUSE_2F', ['EVENT_GOT_TM31']),
    ('MR_PSYCHICS_HOUSE', ['EVENT_GOT_TM29']), ('ROUTE_12_GATE_2F', ['EVENT_GOT_TM39']),
    ('CINNABAR_LAB_METRONOME_ROOM', ['EVENT_GOT_TM35']), ('SILPH_CO_2F', ['EVENT_GOT_TM36']),
    ('ROUTE_22', ['EVENT_2ND_ROUTE22_RIVAL_BATTLE', 'EVENT_ROUTE22_RIVAL_WANTS_BATTLE']),
    ('SILPH_CO_11F', ['EVENT_GOT_MASTER_BALL']),
]
MONS = [
    ('CERULEAN_CAVE_B1F', 'TOGGLE_MEWTWO', 27, 13, ['EVENT_BEAT_MEWTWO']),
    ('SEAFOAM_ISLANDS_B4F', 'TOGGLE_ARTICUNO', 6, 1, ['EVENT_BEAT_ARTICUNO']),
    ('POWER_PLANT', 'TOGGLE_ZAPDOS', 4, 9, ['EVENT_BEAT_ZAPDOS']),
    ('VICTORY_ROAD_2F', 'TOGGLE_MOLTRES', 11, 5, ['EVENT_BEAT_MOLTRES']),
    ('ROUTE_12', 'TOGGLE_ROUTE_12_SNORLAX', 10, 62, ['EVENT_FIGHT_ROUTE12_SNORLAX', 'EVENT_BEAT_ROUTE12_SNORLAX']),
    ('ROUTE_16', 'TOGGLE_ROUTE_16_SNORLAX', 26, 10, ['EVENT_FIGHT_ROUTE16_SNORLAX', 'EVENT_BEAT_ROUTE16_SNORLAX']),
]
GIVER_TOGGLES = [('VIRIDIAN_GYM', 'TOGGLE_VIRIDIAN_GYM_GIOVANNI'), ('CERULEAN_CITY', 'TOGGLE_CERULEAN_ROCKET')]


def tm_names(tree):
    out = {}
    n = 0
    for l in open(tree + '/constants/item_constants.asm'):
        m = re.match(r'\s*add_tm\s+(\w+)', l)
        if m:
            n += 1
            out['TM_' + m.group(1)] = n
    return out


def toggles(tree):
    names = []
    for l in open(tree + '/constants/toggle_constants.asm'):
        m = re.match(r'\s*const\s+(TOGGLE_\w+)', l)
        if m:
            names.append(m.group(1))
    states = []
    cur = None
    for l in open(tree + '/data/maps/toggleable_objects.asm'):
        m = re.match(r'\s*toggleable_objects_for\s+(\w+)', l)
        if m:
            cur = m.group(1)
        m = re.match(r'\s*toggle_object_state\s+([\w$]+),\s*(ON|OFF)', l)
        if m:
            states.append((cur, m.group(1), m.group(2)))
        m = re.match(r'\s*db\s+(\w+),\s*(\w+),\s*(ON|OFF)', l)
        if m:
            states.append((m.group(1), m.group(2), m.group(3)))
    return names, states


def objects(tree):
    res = {}
    for f in sorted(glob.glob(tree + '/data/maps/objects/*.asm')):
        consts, evs = [], []
        for l in open(f):
            l2 = l.split(';')[0]
            m = re.match(r'\s*const_export\s+(\w+)', l2)
            if m:
                consts.append(m.group(1))
            m = re.match(r'\s*object_event\s+(.*)', l2)
            if m:
                evs.append([a.strip() for a in m.group(1).split(',')])
        for i, c in enumerate(consts):
            res[c] = (os.path.basename(f)[:-4], evs[i] if i < len(evs) else None)
    return res


def refs(tree, name):
    out = subprocess.run(['grep', '-rlw', name, tree + '/scripts', tree + '/engine', tree + '/home'], capture_output=True, text=True).stdout.split()
    return out


def build(tree):
    tms = tm_names(tree)
    names, states = toggles(tree)
    assert len(names) == len(states), (len(names), len(states))
    objs = objects(tree)
    rows = []
    for idx, (mp, oc, st) in enumerate(states):
        o = objs.get(oc)
        if not o or not o[1] or len(o[1]) != 7:
            continue
        item = o[1][6]
        if item in tms and tms[item] in SINGLE_TM:
            kind = 'TM%02d' % tms[item]
        elif item in REGEN_ITEMS:
            kind = item
        else:
            continue
        assert o[1][2] == 'SPRITE_POKE_BALL' and st == 'ON', (oc, o, st)
        assert not refs(tree, names[idx]), (names[idx], refs(tree, names[idx]))
        rows.append(dict(map=mp, toggle=names[idx], index=idx, obj=oc, item=item, kind=kind, x=int(o[1][0]), y=int(o[1][1])))
    got = sorted(int(r['kind'][2:]) for r in rows if r['kind'].startswith('TM'))
    assert got == sorted(SINGLE_TM), got
    return rows, names


def text(rows):
    L = ['UnNerfRegenToggles:']
    for r in rows:
        L.append('\tunnerf_regen_toggle %s, %s, %s' % (r['map'], r['toggle'], r['item']))
    for mp, t in GIVER_TOGGLES:
        L.append('\tunnerf_regen_giver %s, %s' % (mp, t))
    L.append('\tunnerf_regen_giver INDIGO_PLATEAU_LOBBY, UNNERF_TOGGLE_LANCE_BALL')
    L.append('\tunnerf_regen_giver SS_ANNE_B1F_ROOMS, UNNERF_TOGGLE_CABIN_BALL')
    L.append('\tdb -1')
    L.append('')
    L.append('UnNerfRegenEvents:')
    for mp, evs in EVENTS:
        L.append('\tunnerf_regen_event %s, %s' % (mp, ', '.join(evs)))
    L.append('\tdb -1')
    L.append('')
    L.append('UnNerfRegenMons:')
    for mp, t, x, y, evs in MONS:
        L.append('\tunnerf_regen_mon %s, %s, %d, %d, %s' % (mp, t, x, y, ', '.join(evs)))
    L.append('\tdb -1')
    L.append('')
    L.append('UnNerfRoomBalls:')
    L.append('\tunnerf_room_ball LANCES_ROOM, UNNERF_LANCESROOM_BALL, UNNERF_TOGGLE_LANCE_BALL')
    L.append('\tunnerf_room_ball SS_ANNE_B1F_ROOMS, UNNERF_SSANNEB1FROOMS_BALL, UNNERF_TOGGLE_CABIN_BALL')
    L.append('\tdb -1')
    return '\n'.join(L) + '\n'


if __name__ == '__main__':
    allrows = {}
    for tree, key in (('pokered', 'red'), ('pokeyellow', 'yellow')):
        rows, names = build(W + tree)
        allrows[key] = dict(rows=rows, num=len(names), events=EVENTS, givers=GIVER_TOGGLES, mons=MONS)
        p = W + tree + '/data/maps/unnerf_regen.asm'
        t = text(rows)
        if len(sys.argv) > 1 and sys.argv[1] == 'check':
            assert open(p).read() == t, p
            print('same', p)
        else:
            open(p, 'w').write(t)
            print('wrote', p, len(rows), 'ball rows')
    json.dump(allrows, open(W + 'items/regen_rows.json', 'w'), indent=1)
