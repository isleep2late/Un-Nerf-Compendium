# UNC Switch Gen 9 source: Scarlet / Violet 3.0.1 blocks REMATCH, FACILITY255, FACILITYHACKMONS (Academy Ace Tournament).
# Each block is selected in ../build_q7.sh (one BLOCKS+= line per block, comment it out to drop it).
# ---------------------------------------------------------------- editable table
LADDER = [100, 100, 150, 200, 250, 255]   # REMATCH level by round 1..6; round 7+ uses AFTER
AFTER = 255
N_TEAMS = 8
NO_LEVEL255_LEVEL = 100
FACILITY_LEVEL = 255                      # Academy Ace Tournament level with FACILITY255 (+LEVEL255)
# ----------------------------------------------------------------
import os, json, copy
OUTJ = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/out'
TIERS = sorted(set(LADDER + [AFTER]))
# the leader's retail post-game battles (talk rematch at the Gym, Blueberry club room, BB League rematch)
REMATCH_IDS = {
    'katy': ['gym_mushi_leader_02', 'su2_bukatu_mushi'], 'brassius': ['gym_kusa_leader_02', 'su2_bukatu_kusa'],
    'iono': ['gym_denki_leader_02', 'su2_bukatu_denki'], 'kofu': ['gym_mizu_leader_02', 'su2_bukatu_mizu'],
    'larry_gym': ['gym_normal_leader_02'], 'ryme': ['gym_ghost_leader_02', 'su2_bukatu_ghost'],
    'tulip': ['gym_esper_leader_02', 'su2_bukatu_esper'], 'grusha': ['gym_koori_leader_02', 'su2_bukatu_Koori'],
    'rika': ['su2_bukatu_zimen'], 'poppy': ['su2_bukatu_hagane'], 'larry_e4': ['su2_bukatu_hikou'],
    'hassel': ['su2_bukatu_doragon'], 'champion': ['su2_bukatu_omodaka'],
    'nemona': ['su2_bukatu_nemo_honoo', 'su2_bukatu_nemo_kusa', 'su2_bukatu_nemo_mizu'],
    'crispin': ['hono4_02_01', 'su2_bukatu_akamatu'], 'amarys': ['hagane4_02_01', 'su2_bukatu_nerine'],
    'lacey': ['fairy4_02_02', 'su2_bukatu_taro'], 'drayton': ['dragon4_02_01', 'su2_bukatu_kakitubata'],
    'kieran': ['su2_bukatu_suguri'],
}
# Academy Ace Tournament entrants (roster read from the game's own table C2B267B516D61F270.SAC5D2D7A605F0B68)
TOURNAMENT_IDS = {
    'nemona': ['rival_07_hono', 'rival_07_kusa', 'rival_07_mizu', 'rival_08_hono', 'rival_08_kusa', 'rival_08_mizu'],
    'arven': ['pepper_03'], 'penny': ['botan_02'], 'geeta': ['chairperson_02', 'chairperson_03'],
    'clavell': ['clavel_02_hono', 'clavel_02_kusa', 'clavel_02_mizu'], 'hassel': ['e4_dragon_02'],
    'jacq': ['zinia_02'], 'dendra': ['kihada_02'], 'raifort': ['rehoru_01'], 'saguaro': ['sawaro_01'],
    'salvatore': ['seizi_01'], 'tyme': ['taimu_01'], 'miriam': ['mimoza_01'],
}
TM_ITEM = lambda n: 327 + n if n <= 99 else 2060 + n      # TM020 347, TM048 375, TM114 2174 (itemname.dat)

def _poke(m, level, tera):
    stat = lambda d: {'HP': d['hp'], 'ATK': d['atk'], 'DEF': d['def'], 'SPA': d['spa'], 'SPD': d['spd'], 'SPE': d['spe']}
    mv = [x['id'] for x in m['moves']] + [0] * 4
    return {'DevId': m['species']['id'], 'FormId': 0, 'Sex': 0, 'Item': (m['item'] or {}).get('id', 0), 'Level': level,
            'BallId': 4, 'WazaType': 1,
            'Waza1': {'WazaId': mv[0], 'PointUp': 3}, 'Waza2': {'WazaId': mv[1], 'PointUp': 3},
            'Waza3': {'WazaId': mv[2], 'PointUp': 3}, 'Waza4': {'WazaId': mv[3], 'PointUp': 3},
            'GemType': tera['id'] + 2, 'Seikaku': m['nature']['id'] + 1, 'Tokusei': 2 + m['ability_natural']['slot'],
            'TalentType': 2, 'TalentValue': stat(m['ivs']), 'TalentVnum': 0, 'EffortValue': stat(m['evs']),
            'RareType': 1, 'ScaleType': 6, 'ScaleValue': 128}

def _clone(base, trid, party, level, teras):
    t = copy.deepcopy(base)
    t['TrId'] = trid
    t['IsStrong'] = True
    t['ChangeGem'] = True
    for k in ('AiBasic', 'AiHigh', 'AiExpert', 'AiItem', 'AiChange'):
        t[k] = True
    for i in range(6):
        t[f'Poke{i + 1}'] = _poke(party[i], level, teras[i])
    return t

def trdata(tr_json, game, blocks):
    tab = tr_json['Table']
    by = {t['TrId']: t for t in tab}
    level255 = 'LEVEL255' in blocks
    rm = {}; fh = {}; extra = []
    if 'REMATCH' in blocks:
        d = json.load(open(os.path.join(OUTJ, f'{game}.json')))
        tera = {l['key']: l for l in json.load(open(os.path.join(OUTJ, f'{game}.tera.json')))['leaders']}
        for l in d['leaders']:
            if l['key'] not in REMATCH_IDS:
                continue
            base = by[REMATCH_IDS[l['key']][0]]
            for ti, lv in enumerate(TIERS):
                for j in range(N_TEAMS):
                    trid = f"is2l_rm_{l['key']}_{ti}_{j}"
                    teras = [x['tera_type'] for x in sorted(tera[l['key']]['teams'][j]['tera'], key=lambda x: x['slot'])]
                    extra.append(_clone(base, trid, l['teams'][j]['party'], lv if level255 else NO_LEVEL255_LEVEL, teras))
            tm = (l.get('reward') or {}).get('tm')
            for r in REMATCH_IDS[l['key']]:
                rm[r] = {'key': l['key'], 'tm': TM_ITEM(tm) if tm else 0}
    f255 = 'FACILITY255' in blocks and level255
    if 'FACILITYHACKMONS' in blocks:
        d = json.load(open(os.path.join(OUTJ, f'{game}.tournament.json')))
        for e in d['entrants']:
            base = by[TOURNAMENT_IDS[e['key']][0]]
            for j, tm in enumerate(e['teams'][:N_TEAMS]):
                p = tm['party']
                lv = FACILITY_LEVEL if f255 else max(base[f'Poke{i}']['Level'] for i in range(1, 7))
                extra.append(_clone(base, f"is2l_fh_{e['key']}_{j}", p, lv, [m['tera_type'] for m in p]))
            for r in TOURNAMENT_IDS[e['key']]:
                fh[r] = e['key']
    elif f255:
        for ids in TOURNAMENT_IDS.values():
            for r in ids:
                for i in range(1, 7):
                    if by[r][f'Poke{i}']['DevId']:
                        by[r][f'Poke{i}']['Level'] = FACILITY_LEVEL
    tab.extend(extra)
    return tr_json, rm, fh

def lua_hook(rm, fh):
    L = ['local bc = C8CD510D3A2887FE4', 'if bc == nil then', '  return', 'end']
    L.append('local NT = %d' % N_TEAMS)
    L.append('local LADDER_TIER = {%s}' % ', '.join(str(TIERS.index(x)) for x in LADDER + [AFTER]))
    L.append('local RM = {')
    for k, v in sorted(rm.items()):
        L.append('  ["%s"] = { key = "%s", tm = %d },' % (k, v['key'], v['tm']))
    L.append('}')
    L.append('local FH = {')
    for k, v in sorted(fh.items()):
        L.append('  ["%s"] = "%s",' % (k, v))
    L.append('}')
    L += [
        'local function rnd(n)',
        '  local m = math',
        '  if m ~= nil and m.random ~= nil then',
        '    return m.random(n) - 1',
        '  end',
        '  return 0',
        'end',
        'local function work(name)',
        '  local wc = C10578806AC30DCA3.S971699EB064C6350',
        '  if wc == nil or wc.h == nil or wc.h[name] == nil then',
        '    return 0',
        '  end',
        '  return wc.h[name]',
        'end',
        'local function pick(trid)',
        '  local r = RM[trid]',
        '  if r ~= nil then',
        '    local c = work("WEVT_IS2L_REMATCH_" .. r.key)',
        '    if c > #LADDER_TIER - 1 then',
        '      c = #LADDER_TIER - 1',
        '    end',
        '    return "is2l_rm_" .. r.key .. "_" .. LADDER_TIER[c + 1] .. "_" .. rnd(NT), r',
        '  end',
        '  local f = FH[trid]',
        '  if f ~= nil then',
        '    return "is2l_fh_" .. f .. "_" .. rnd(NT), nil',
        '  end',
        '  return nil, nil',
        'end',
        'local function won(r, obj)',
        '  local name = "WEVT_IS2L_REMATCH_" .. r.key',
        '  local c = work(name)',
        '  if c < #LADDER_TIER - 1 then',
        '    c37452BA0.f8A7498B1(name, c + 1)',
        '  end',
        '  if r.tm ~= 0 then',
        '    C91B01B95BE1E08A7.S68A52B972B3AE11E(r.tm, 1, obj)',
        '  end',
        'end',
        'local function wrap(fname)',
        '  local orig = bc[fname]',
        '  if orig == nil then',
        '    return',
        '  end',
        '  bc[fname] = function(obj, trid, ...)',
        '    local id, r = pick(trid)',
        '    if id == nil then',
        '      return orig(obj, trid, ...)',
        '    end',
        '    local res = orig(obj, id, ...)',
        '    if res == 1 and r ~= nil then',
        '      won(r, obj)',
        '    end',
        '    return res',
        '  end',
        'end',
        'wrap("S4D805526D04B788C")',
        'wrap("SD6E344187E39D60F")',
        'wrap("SF2802BC05A9206B2")',
    ]
    return '\n'.join(L) + '\n'
