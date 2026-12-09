#!/usr/bin/env python3
import csv
import glob
import json
import os
import re
import sys

SRC = os.path.abspath(sys.argv[1])
TABLE = sys.argv[2]
REPORT = sys.argv[3]
MAPS = os.path.join(SRC, 'res/field/maps')
GATE = 'FLAG_GAME_COMPLETED'
MARK = 'UncPostgame_'

log = []


def rd(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def wr(p, t):
    with open(p, 'w', encoding='utf-8') as f:
        f.write(t)


def replace_once(path, old, new, count=1):
    t = rd(path)
    n = t.count(old)
    if n != count:
        raise SystemExit('apply: %s: expected %d match(es) of %r, found %d' % (path, count, old[:80], n))
    wr(path, t.replace(old, new))
    log.append('edit %s' % os.path.relpath(path, SRC))


regen = {}
order = []


def want(stem, line):
    if stem not in regen:
        regen[stem] = []
        order.append(stem)
    if line not in regen[stem]:
        regen[stem].append(line)


with open(TABLE, encoding='utf-8') as f:
    for row in csv.DictReader(f, delimiter='\t'):
        want(row['map'], '    ClearFlag %s' % row['flag'])

vis = rd(os.path.join(SRC, 'res/field/scripts/visible_items.s'))
lab = {}
for m in re.finditer(r'^(VisibleItems_\w+):\n\s+SetVar VAR_0x8008, (ITEM_\w+)\n\s+SetVar VAR_0x8009, (\d+)', vis, re.M):
    lab[m.group(1)] = m.group(2)
extra_items = {'ITEM_RARE_CANDY', 'ITEM_HP_UP', 'ITEM_PROTEIN', 'ITEM_IRON', 'ITEM_CALCIUM', 'ITEM_ZINC',
               'ITEM_CARBOS', 'ITEM_PP_UP', 'ITEM_PP_MAX'}
for ev in sorted(glob.glob(os.path.join(MAPS, '*/events.json'))):
    stem = ev.split('/')[-2]
    d = json.load(open(ev, encoding='utf-8'))
    for o in d.get('object_events', []):
        s = o.get('script', '')
        if s in lab and lab[s] in extra_items:
            want(stem, '    ClearFlag %s' % o['hidden_flag'])

items_txt = [l.strip() for l in open(os.path.join(SRC, 'generated/items.txt'), encoding='utf-8')]
item_id = {n: i for i, n in enumerate(items_txt) if n.startswith('ITEM_')}
hidden_item = {}
for m in re.finditer(r'HIDDEN_ITEM_ENTRY\((ITEM_\w+),\s*\d+,\s*\d+,\s*(FLAG_\w+)\)', rd(os.path.join(SRC, 'include/data/field/hidden_items.h'))):
    hidden_item[m.group(2)] = m.group(1)
n_hidden = 0
for ev in sorted(glob.glob(os.path.join(MAPS, '*/events.json'))):
    stem = ev.split('/')[-2]
    d = json.load(open(ev, encoding='utf-8'))
    for b in d.get('bg_events', []):
        fl = b.get('hidden_item')
        it = hidden_item.get(fl)
        if it and (it in extra_items or it.startswith('ITEM_TM')):
            want(stem, '    ClearFlag %s' % fl)
            n_hidden += 1
log.append('hidden items regenerating: %d' % n_hidden)

GIFT_GUARD = ('#ifndef UNC_NO_GIFT_REGIVE', '#endif')
GIFT_MONS = [('hearthome_city_northwest_house', 'FLAG_RECEIVED_HEARTHOME_CITY_NORTHWEST_HOUSE_EEVEE'),
             ('veilstone_city_northeast_house', 'FLAG_RECEIVED_VEILSTONE_CITY_NORTHEAST_HOUSE_PORYGON')]
for stem, fl in GIFT_MONS:
    st = rd(os.path.join(MAPS, stem, 'scripts.s'))
    if not re.search(r'GoToIfSet %s,' % fl, st) or 'GetPartyCount' not in st:
        raise SystemExit('apply: %s: %s is not a party-checked gift' % (stem, fl))
    want(stem, GIFT_GUARD[0] + '\n    ClearFlag %s\n' % fl + GIFT_GUARD[1])
n_gift_items = 0
for sp_ in sorted(glob.glob(os.path.join(MAPS, '*/scripts.s'))):
    stem = sp_.split('/')[-2]
    lines = rd(sp_).splitlines()
    text = '\n'.join(lines)
    for i, l in enumerate(lines):
        m = re.match(r'^\s+SetFlag (FLAG_RECEIVED_\w+)$', l)
        if not m:
            continue
        fl = m.group(1)
        win = lines[max(0, i - 8):i]
        its = [re.match(r'^\s+SetVar VAR_0x8004, (ITEM_\w+)$', x) for x in win]
        its = [x.group(1) for x in its if x]
        if not its or not any('GoToIfCannotFitItem' in x for x in win):
            continue
        if item_id.get(its[-1], 9999) >= 328:
            continue
        if not re.search(r'GoToIf(Un)?[Ss]et %s,' % fl, text):
            continue
        line = GIFT_GUARD[0] + '\n    ClearFlag %s\n' % fl + GIFT_GUARD[1]
        if stem in regen and line in regen[stem]:
            continue
        want(stem, line)
        n_gift_items += 1
log.append('story gift items re-armed behind UNC_NO_GIFT_REGIVE: %d, gift Pokemon: Eevee (Bebe), Porygon' % n_gift_items)

want('galactic_hq_4f', '    ClearFlag FLAG_HIDE_GALACTIC_HQ_4F_CYRUS')
want('galactic_hq_4f', '    SetVar VAR_GALACTIC_HQ_4F_STATE, 0')
want('acuity_cavern', '    ClearFlag FLAG_HIDE_ACUITY_CAVERN_UXIE')
want('valor_cavern', '    ClearFlag FLAG_HIDE_VALOR_CAVERN_AZELF')
want('turnback_cave_giratina_room', '    ClearFlag FLAG_HIDE_TURNBACK_CAVE_GIRATINA_ROOM_GIRATINA')
want('snowpoint_temple_b5f', '    ClearFlag FLAG_HIDE_SNOWPOINT_TEMPLE_B5F_REGIGIGAS')
want('old_chateau_back_middle_west_room', '    ClearFlag FLAG_CAUGHT_OLD_CHATEAU_ROTOM')
want('old_chateau_back_middle_west_room', '    ClearFlag FLAG_DAILY_BATTLED_OLD_CHATEAU_ROTOM')
want('verity_cavern', '    GoToIfEq VAR_ROAMING_MESPRIT_STATE, ROAMER_STATE_CAPTURED, UncPostgame_RearmRoamer')
want('verity_cavern', '    GoToIfEq VAR_ROAMING_MESPRIT_STATE, ROAMER_STATE_DEFEATED, UncPostgame_RearmRoamer')
want('fullmoon_island_forest', '    GoToIfEq VAR_ROAMING_CRESSELIA_STATE, ROAMER_STATE_CAPTURED, UncPostgame_RearmRoamer')
want('fullmoon_island_forest', '    GoToIfEq VAR_ROAMING_CRESSELIA_STATE, ROAMER_STATE_DEFEATED, UncPostgame_RearmRoamer')
want('mt_coronet_6f', '    Call UncPostgame_RearmRifts')

tails = {
    'verity_cavern': [
        'UncPostgame_RearmRoamer:',
        '    ClearFlag FLAG_HIDE_VERITY_CAVERN_MESPRIT',
        '    SetVar VAR_ROAMING_MESPRIT_STATE, ROAMER_STATE_RESET',
        '    Return',
    ],
    'fullmoon_island_forest': [
        'UncPostgame_RearmRoamer:',
        '    ClearFlag FLAG_HIDE_FULLMOON_ISLAND_FOREST_CRESSELIA',
        '    SetVar VAR_ROAMING_CRESSELIA_STATE, ROAMER_STATE_RESET',
        '    Return',
    ],
    'mt_coronet_6f': [
        'UncPostgame_RearmRifts:',
        '    GoToIfEq VAR_SPEAR_PILLAR_DIALGA_STATE, 0, UncPostgame_DialgaArmed',
        '    GoToIfEq VAR_SPEAR_PILLAR_PALKIA_STATE, 0, UncPostgame_OnlyPalkiaArmed',
        '    SetVar VAR_SPEAR_PILLAR_DIALGA_STATE, 0',
        '    SetVar VAR_SPEAR_PILLAR_PALKIA_STATE, 0',
        '    Return',
        '',
        'UncPostgame_OnlyPalkiaArmed:',
        '    CheckItem ITEM_LUSTROUS_ORB, 1, VAR_MAP_LOCAL_0x01',
        '    GoToIfEq VAR_MAP_LOCAL_0x01, TRUE, UncPostgame_RiftsReturn',
        '    CheckPartyHasHeldItem ITEM_LUSTROUS_ORB, VAR_MAP_LOCAL_0x01',
        '    GoToIfEq VAR_MAP_LOCAL_0x01, TRUE, UncPostgame_RiftsReturn',
        '    SetVar VAR_SPEAR_PILLAR_DIALGA_STATE, 0',
        '    Return',
        '',
        'UncPostgame_DialgaArmed:',
        '    GoToIfEq VAR_SPEAR_PILLAR_PALKIA_STATE, 0, UncPostgame_RiftsReturn',
        '    CheckItem ITEM_ADAMANT_ORB, 1, VAR_MAP_LOCAL_0x01',
        '    GoToIfEq VAR_MAP_LOCAL_0x01, TRUE, UncPostgame_RiftsReturn',
        '    CheckPartyHasHeldItem ITEM_ADAMANT_ORB, VAR_MAP_LOCAL_0x01',
        '    GoToIfEq VAR_MAP_LOCAL_0x01, TRUE, UncPostgame_RiftsReturn',
        '    SetVar VAR_SPEAR_PILLAR_PALKIA_STATE, 0',
        'UncPostgame_RiftsReturn:',
        '    Return',
    ],
}

manual = []


def init_entries(init_text):
    return [int(x) for x in re.findall(r'^\s*InitScriptEntry_OnTransition\s+(\d+)', init_text, re.M)]


def script_labels(stext):
    labels = []
    for line in stext.splitlines():
        if re.match(r'^\s*ScriptEntryEnd\b', line):
            break
        m = re.match(r'^\s*ScriptEntry\s+(\w+)', line)
        if m:
            labels.append(m.group(1))
    return labels


def apply_regen(stem):
    sp = os.path.join(MAPS, stem, 'scripts.s')
    ip = os.path.join(MAPS, stem, 'init.s')
    if not (os.path.exists(sp) and os.path.exists(ip)):
        manual.append('%s: no own scripts.s/init.s, skipped' % stem)
        return
    st = rd(sp)
    it = rd(ip)
    if MARK + 'Regen:' in st:
        raise SystemExit('apply: %s already patched; start from a pristine tree' % stem)
    ent = init_entries(it)
    labels = script_labels(st)
    call = '    CallIfSet %s, %sRegen\n' % (GATE, MARK)
    if ent and ent[0] < 10000:
        lbl = labels[ent[0] - 1]
        m = re.search(r'^%s:\n' % re.escape(lbl), st, re.M)
        if not m:
            raise SystemExit('apply: %s: label %s not found' % (stem, lbl))
        st = st[:m.end()] + call + st[m.end():]
        how = 'prepended to %s' % lbl
    elif ent:
        gid = ent[0]
        st = re.sub(r'^(\s*ScriptEntryEnd\b)', '    ScriptEntry %sOnTransition\n\\1' % MARK, st, count=1, flags=re.M)
        newidx = len(labels) + 1
        it = re.sub(r'^(\s*InitScriptEntry_OnTransition\s+)\d+', r'\g<1>%d' % newidx, it, count=1, flags=re.M)
        st = st.rstrip('\n') + '\n\n%sOnTransition:\n%s    CallCommonScript %d\n    End\n' % (MARK, call, gid)
        how = 'new OnTransition %d chaining to global script %d' % (newidx, gid)
    else:
        st = re.sub(r'^(\s*ScriptEntryEnd\b)', '    ScriptEntry %sOnTransition\n\\1' % MARK, st, count=1, flags=re.M)
        newidx = len(labels) + 1
        it = re.sub(r'^(\s*InitScriptEntryEnd\b)', '    InitScriptEntry_OnTransition %d\n\\1' % newidx, it, count=1, flags=re.M)
        st = st.rstrip('\n') + '\n\n%sOnTransition:\n%s    End\n' % (MARK, call)
        how = 'new OnTransition %d' % newidx
    body = '\n'.join(regen[stem])
    st = st.rstrip('\n') + '\n\n%sRegen:\n%s\n    Return\n' % (MARK, body)
    if stem in tails:
        st += '\n' + '\n'.join(tails[stem]) + '\n'
    wr(sp, st)
    wr(ip, it)
    log.append('regen %s (%s): %s' % (stem, how, '; '.join(x.strip() for x in regen[stem])))


NEIGHBOURS = {
    'iron_island_b2f_right_room': ['iron_island_b1f_right_room'],
    'route_223': ['sunyshore_city', 'pokemon_league'],
    'victory_road_2f': ['victory_road_1f'],
    'route_220': ['route_219', 'route_221'],
    'snowpoint_temple_b1f': ['snowpoint_temple_1f'],
    'victory_road_b1f': ['victory_road_1f'],
    'wayward_cave_b1f': ['wayward_cave_1f'],
    'mt_coronet_5f': ['mt_coronet_6f', 'mt_coronet_2f'],
    'mt_coronet_b1f': ['mt_coronet_1f_north_room_1', 'mt_coronet_1f_north_room_2'],
}
for stem in list(order):
    if os.path.exists(os.path.join(MAPS, stem, 'scripts.s')):
        continue
    hosts = [h for h in NEIGHBOURS.get(stem, []) if os.path.exists(os.path.join(MAPS, h, 'scripts.s'))]
    if not hosts:
        continue
    for h in hosts:
        for line in regen[stem]:
            want(h, line)
    log.append('redirect %s -> %s (the map has no script file of its own)' % (stem, ', '.join(hosts)))
    order.remove(stem)
    del regen[stem]

for stem in order:
    apply_regen(stem)

M = lambda s, f='scripts.s': os.path.join(MAPS, s, f)

replace_once(M('stark_mountain_room_3'),
             '    GoToIfSet FLAG_CAUGHT_HEATRAN, StarkMountainRoom3_HideHeatran\n', '')
replace_once(M('stark_mountain_room_3'),
             'StarkMountainRoom3_OnTransition:\n    SetVar VAR_MAP_LOCAL_0x00, VAR_STARK_MOUNTAIN_ROOM_3_STATE\n',
             'StarkMountainRoom3_OnTransition:\n    CallIfEq VAR_STARK_MOUNTAIN_ROOM_3_STATE, 2, UncPostgame_RearmHeatran\n'
             '    SetVar VAR_MAP_LOCAL_0x00, VAR_STARK_MOUNTAIN_ROOM_3_STATE\n')
t = rd(M('stark_mountain_room_3')).rstrip('\n')
wr(M('stark_mountain_room_3'), t + '\n\nUncPostgame_RearmHeatran:\n    GoToIfUnset FLAG_GAME_COMPLETED, UncPostgame_RearmHeatranEnd\n'
   '    GoToIfUnset FLAG_TALKED_TO_BATTLEGROUND_BUCK, UncPostgame_RearmHeatranEnd\n'
   '    SetVar VAR_STARK_MOUNTAIN_ROOM_3_STATE, 1\nUncPostgame_RearmHeatranEnd:\n    Return\n')

for stem, chk in (('rock_peak_ruins', 'RockPeakRuins_FromSomewhereSomethingSpokeOut'),
                  ('iceberg_ruins', 'IcebergRuins_ItsAStatueOfAPokemon'),
                  ('iron_ruins', 'IronRuins_ItsAStatueOfAPokemon')):
    replace_once(M(stem), '    CheckPartyHasFatefulEncounterRegigigas VAR_RESULT\n    GoToIfEq VAR_RESULT, 0, %s\n' % chk, '')

for stem, var, reset, without in (
        ('route_228', 'VAR_MAP_LOCAL_0x01', 'Route228_ResetRockPeakRuinsState', 'Route228_RemoveWarpRockPeakRuinsWithoutRegirock'),
        ('mt_coronet_1f_north_room_2', 'VAR_MAP_LOCAL_0x01', 'MtCoronet1FNorthRoom2_ResetIcebergRuinsState', 'MtCoronet1FNorthRoom2_RemoveWarpIcebergRuinsWithoutRegice'),
        ('iron_island_b3f', 'VAR_MAP_LOCAL_0x04', 'IronIslandB3F_ResetIronRuinsState', 'IronIslandB3F_RemoveWarpIronRuinsWithoutRegisteel')):
    replace_once(M(stem), '    CheckPartyHasFatefulEncounterRegigigas %s\n' % var,
                 '    GoToIfSet FLAG_GAME_COMPLETED, %s\n    CheckPartyHasFatefulEncounterRegigigas %s\n' % (without, var), count=2)
    t = rd(M(stem))
    m = re.search(r'^    CallIfNe VAR_\w+_RUINS_STATE, RUINS_STATE_CAUGHT_REGI, %s\n' % reset, t, re.M)
    if not m:
        raise SystemExit('apply: %s: ruins reset call not found' % stem)
    wr(M(stem), t[:m.end()] + '    CallIfSet FLAG_GAME_COMPLETED, %s\n' % reset + t[m.end():])
    log.append('edit %s' % os.path.relpath(M(stem), SRC))

replace_once(M('mt_coronet_6f'), '    GoToIfSet FLAG_CAUGHT_DIALGA, MtCoronet6F_TrySetWarpSpearPillarPalkia\n', '')
replace_once(M('mt_coronet_6f'), '    GoToIfSet FLAG_CAUGHT_PALKIA, MtCoronet6F_SetWarpSpearPillarNormal\n', '')
replace_once(M('spear_pillar_dialga'), '    GoToIfSet FLAG_CAUGHT_DIALGA, SpearPillarDialga_TimeEmanatesFromRift\n', '')
replace_once(M('spear_pillar_palkia'), '    GoToIfSet FLAG_CAUGHT_PALKIA, SpearPillarPalkia_SpaceEmanatesFromRift\n', '')

replace_once(M('newmoon_island_forest'), '    GoToIfSet FLAG_CAUGHT_DARKRAI, NewmoonIslandForest_HideDarkrai\n', '')
replace_once(M('flower_paradise'), '    GoToIfSet FLAG_CAUGHT_SHAYMIN, FlowerParadise_HideShaymin\n', '')
replace_once(M('hall_of_origin'), '    GoToIfSet FLAG_CAUGHT_ARCEUS, HallOfOrigin_HideArceus\n', '')
replace_once(M('spear_pillar'), '    GoToIfSet FLAG_CAUGHT_ARCEUS, SpearPillar_TryEnableHallOfOriginEnd\n', '')
replace_once(M('spear_pillar_dialga'), '    GoToIfSet FLAG_CAUGHT_ARCEUS, SpearPillarDialga_TryEnableHallOfOriginEnd\n', '')
replace_once(M('spear_pillar_palkia'), '    GoToIfSet FLAG_CAUGHT_ARCEUS, SpearPillarPalkia_TryEnableHallOfOriginEnd\n', '')
COMMON = os.path.join(SRC, 'res/field/scripts/common.s')
replace_once(COMMON, '    GoToIfSet FLAG_CAUGHT_ARCEUS, CommonScript_CantUseAzureFlute\n', '')

replace_once(M('eterna_city_south_house'),
             '    GoToIfSet FLAG_CAUGHT_ROAMING_LEGENDARY_BIRDS, EternaCitySouthHouse_PokedexRatingsCheckOak2\n',
             '    GoToIfSet FLAG_CAUGHT_ROAMING_LEGENDARY_BIRDS, UncPostgame_TryRearmBirds\n')
t = rd(M('eterna_city_south_house')).rstrip('\n')
wr(M('eterna_city_south_house'), t + '\n\nUncPostgame_TryRearmBirds:\n'
   '    GoToIfUnset FLAG_GAME_COMPLETED, EternaCitySouthHouse_PokedexRatingsCheckOak2\n'
   '    Call UncPostgame_ResetCaughtBird\n'
   '    GoToIfEq VAR_ROAMING_MOLTRES_STATE, ROAMER_STATE_RESET, EternaCitySouthHouse_TryReactivateRoamingLegendaryBirds\n'
   '    GoToIfEq VAR_ROAMING_ZAPDOS_STATE, ROAMER_STATE_RESET, EternaCitySouthHouse_TryReactivateRoamingLegendaryBirds\n'
   '    GoToIfEq VAR_ROAMING_ARTICUNO_STATE, ROAMER_STATE_RESET, EternaCitySouthHouse_TryReactivateRoamingLegendaryBirds\n'
   '    GoTo EternaCitySouthHouse_PokedexRatingsCheckOak2\n\n'
   'UncPostgame_ResetCaughtBird:\n'
   '    CallIfEq VAR_ROAMING_MOLTRES_STATE, ROAMER_STATE_CAPTURED, UncPostgame_ResetMoltres\n'
   '    CallIfEq VAR_ROAMING_MOLTRES_STATE, ROAMER_STATE_DEFEATED, UncPostgame_ResetMoltres\n'
   '    CallIfEq VAR_ROAMING_ZAPDOS_STATE, ROAMER_STATE_CAPTURED, UncPostgame_ResetZapdos\n'
   '    CallIfEq VAR_ROAMING_ZAPDOS_STATE, ROAMER_STATE_DEFEATED, UncPostgame_ResetZapdos\n'
   '    CallIfEq VAR_ROAMING_ARTICUNO_STATE, ROAMER_STATE_CAPTURED, UncPostgame_ResetArticuno\n'
   '    CallIfEq VAR_ROAMING_ARTICUNO_STATE, ROAMER_STATE_DEFEATED, UncPostgame_ResetArticuno\n'
   '    Return\n\n'
   'UncPostgame_ResetMoltres:\n    SetVar VAR_ROAMING_MOLTRES_STATE, ROAMER_STATE_RESET\n    Return\n\n'
   'UncPostgame_ResetZapdos:\n    SetVar VAR_ROAMING_ZAPDOS_STATE, ROAMER_STATE_RESET\n    Return\n\n'
   'UncPostgame_ResetArticuno:\n    SetVar VAR_ROAMING_ARTICUNO_STATE, ROAMER_STATE_RESET\n    Return\n')

NATDEX = [
    (M('canalave_city'), 'CanalaveCity_SetMapLocalFalse'),
    (M('newmoon_island_forest'), 'NewmoonIslandForest_HideDarkrai'),
    (M('flower_paradise'), 'FlowerParadise_HideShaymin'),
    (M('route_224'), 'Route224_DontHideProfOak'),
    (M('spear_pillar'), 'SpearPillar_TryEnableHallOfOriginEnd'),
    (M('spear_pillar_dialga'), 'SpearPillarDialga_TryEnableHallOfOriginEnd'),
    (M('spear_pillar_palkia'), 'SpearPillarPalkia_TryEnableHallOfOriginEnd'),
    (COMMON, 'CommonScript_CantUseAzureFlute'),
]
for path, target in NATDEX:
    old = '    GetNationalDexEnabled VAR_MAP_LOCAL_0x00\n    GoToIfEq VAR_MAP_LOCAL_0x00, FALSE, %s\n' % target
    replace_once(path, old, '#ifdef UNC_KEEP_NATDEX_GATE\n' + old + '#endif\n')
replace_once(M('canalave_city_harbor_inn'),
             '    GoToIfSet FLAG_GAME_COMPLETED, CanalaveCityHarborInn_CheckNationalDexEnabled\n',
             '#ifdef UNC_KEEP_NATDEX_GATE\n    GoToIfSet FLAG_GAME_COMPLETED, CanalaveCityHarborInn_CheckNationalDexEnabled\n'
             '#else\n    GoToIfSet FLAG_GAME_COMPLETED, CanalaveCityHarborInn_CheckMemberCard\n#endif\n')

DELIV = os.path.join(SRC, 'res/field/scripts/mystery_gift_deliveryman.s')
replace_once(DELIV,
             '    GoToIfEq VAR_AVAILABLE_MYSTERY_GIFT_EXISTS, FALSE, MysteryGiftDeliveryman_HideDeliveryman\n',
             '    GoToIfEq VAR_AVAILABLE_MYSTERY_GIFT_EXISTS, FALSE, UncPostgame_TryShowDeliveryman\n')
replace_once(DELIV,
             '    CheckAvailableMysteryGift VAR_RESULT\n    GoToIfEq VAR_RESULT, FALSE, MysteryGiftDeliveryman_NoMoreGifts\n',
             '    CheckAvailableMysteryGift VAR_RESULT\n    GoToIfEq VAR_RESULT, FALSE, UncPostgame_TryGiveEventGift\n')
t = rd(DELIV)
t = t.replace('\n    .balign 4, 0\n', '\n', 1) if t.rstrip().endswith('.balign 4, 0') else t
wr(DELIV, t.rstrip('\n') + '\n' + rd(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'deliveryman_postgame.inc')) + '\n    .balign 4, 0\n')
log.append('edit %s' % os.path.relpath(DELIV, SRC))

with open(REPORT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(log) + '\n')
    if manual:
        f.write('\nNOT APPLIED:\n' + '\n'.join(manual) + '\n')
print('applied: %d regen maps, %d log lines, %d skipped' % (len(order), len(log), len(manual)))
for x in manual:
    print('SKIPPED', x)
