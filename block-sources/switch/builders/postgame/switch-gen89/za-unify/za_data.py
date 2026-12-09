import struct, random, hashlib, copy

P_TRD = 'romfs/world/ik_data/trainer/trdata/trdata_array.bin'
P_PKD = 'romfs/world/ik_data/field/pokemon/pokemon_data/pokemon_data/pokemon_data_array.bin'
P_TRG = 'romfs/ik_event/bin/trigger/map/trigger_map_t2.bin'
P_FLG = 'romfs/ik_event/bin/flag/event_flag.bin'

FACILITY_PREFIX = ('za_rank_inf', 'Ev_sys_rest')
REMATCH_FIRST = 'za_inf_'
REMATCH_STRONG = 'za_inf_strong_'
REMATCH_LEVELS = {'first': 100, 'strong': 255}
FACILITY_LEVEL = 255

POOL_SPECIES = [3, 6, 9, 65, 94, 115, 127, 130, 142, 149, 150, 181, 208, 212, 214, 229, 248, 254, 257, 260, 282, 303,
                306, 308, 310, 319, 323, 334, 354, 359, 362, 373, 376, 384, 428, 445, 448, 460, 475, 530, 531, 545,
                560, 604, 609, 652, 655, 658, 668, 670, 678, 681, 687, 689, 691, 697, 699, 700, 701, 706, 707, 713,
                715, 716, 717, 718, 719, 720, 721, 780, 870]
POOL_MOVES = [53, 56, 57, 58, 59, 63, 76, 85, 87, 89, 94, 126, 157, 188, 200, 242, 247, 337, 370, 394, 396, 399, 400,
              405, 406, 407, 409, 411, 412, 413, 414, 416, 430, 434, 437, 442, 444, 482, 529, 542, 583, 585, 591,
              592, 601, 613, 616, 617, 618, 619]

EVENT_FLAGS = ['flag_Ev_m04_4009', 'flag_Ev_m01_0013', 'flag_Ev_m02_0080', 'flag_Ev_m04_2009', 'flag_Ev_m09_3009',
               'flag_Ev_m10_9110', 'flag_Ev_sub_011_020', 'flag_Ev_sub_030_010_boxfull', 'flag_Ev_sub_043_010_boxfull',
               'flag_Ev_sub_062_030', 'flag_Ev_sub_117_060', 'flag_Ev_sub_117_070', 'flag_Ev_sub_117_080',
               'flag_Ev_m02_0060', 'flag_Ev_m02_0100', 'flag_Ev_m02_2049', 'flag_Ev_m02_2099', 'flag_Ev_m03_1509',
               'flag_Ev_m04_0029', 'flag_Ev_m04_0079', 'flag_Ev_m04_1509', 'flag_Ev_m04_2509', 'flag_Ev_m04_3509',
               'flag_Ev_m05_0400', 'flag_Ev_m06_2800', 'flag_Ev_m08_3800', 'flag_Ev_m04_3607', 'flag_Ev_m04_0030_btl01',
               'flag_Ev_m04_5010_btl01', 'flag_Ev_sub_008_020', 'flag_Ev_sub_023_010', 'flag_Ev_sub_027_010',
               'flag_Ev_sub_069_010', 'flag_Ev_sub_074_030', 'flag_Ev_sub_089_020', 'flag_Ev_sub_110_011',
               'flag_Ev_sub_111_011', 'flag_Ev_sub_111_012', 'flag_Ev_sub_113_010', 'flag_Ev_sub_113_020',
               'flag_Ev_sub_113_030', 'flag_Ev_sub_113_040']
PC_PHASE = '30600'
RARE_NEVER = 0x1FFFFFFF
RARE_ALWAYS = 0x2FFFFFFF
WA9_SIZE = 0x2C8
MET_LABELS = {40001: 'MAPNAME_SUTEKINABASYO', 40010: 'MAPNAME_POKEMONSENTAH', 40030: 'MAPNAME_POKEMONIBENTO',
              30018: 'MAPNAME_MEGATURTLE', 30026: 'MAPNAME_LUMIOSE'}


def slots(t):
    return [t['poke%d' % i] for i in range(1, 7) if t['poke%d' % i] and t['poke%d' % i]['devId']]


def is_facility(trid):
    return trid.startswith(FACILITY_PREFIX)


def rematch_tier(trid):
    if trid.startswith(REMATCH_STRONG):
        return 'strong'
    if trid.startswith(REMATCH_FIRST):
        return 'first'
    return None


def pool(tr):
    sp, mv = set(), set()
    for t in tr['values']:
        for p in slots(t):
            sp.add(p['devId'])
            for k in range(1, 5):
                if p['waza%d' % k]['wazaId']:
                    mv.add(p['waza%d' % k]['wazaId'])
    return [s for s in POOL_SPECIES if s in sp], [m for m in POOL_MOVES if m in mv]


def edit_trainers(tr, blocks):
    tr = copy.deepcopy(tr)
    note = {'facility255': [], 'hackmons': [], 'rematch': {}}
    species, moves = pool(tr)
    if 'FACILITYHACKMONS' in blocks:
        assert len(species) >= 24 and len(moves) >= 16, (len(species), len(moves))
        note['pool'] = {'species': species, 'moves': moves}
    for t in tr['values']:
        trid = t['trid']
        if is_facility(trid) and 'FACILITYHACKMONS' in blocks:
            rnd = random.Random(int.from_bytes(hashlib.sha1(trid.encode()).digest()[:8], 'big'))
            picks = rnd.sample(species, len(slots(t)))
            for p, s in zip(slots(t), picks):
                p['devId'] = s
                p['formId'] = 0
                p['sex'] = 0
                p['item'] = 0
                for k, m in enumerate(rnd.sample(moves, 4), 1):
                    p['waza%d' % k] = {'wazaId': m, 'isPlusWaza': 0}
                p['talentValue'] = {k: 31 for k in p['talentValue']}
            t['megEvolution'] = 0
            note['hackmons'].append(trid)
        if is_facility(trid) and 'FACILITY255' in blocks:
            for p in slots(t):
                p['level'] = FACILITY_LEVEL
            note['facility255'].append(trid)
        tier = rematch_tier(trid)
        if tier and 'REMATCH' in blocks:
            for p in slots(t):
                p['level'] = REMATCH_LEVELS[tier]
            note['rematch'][trid] = REMATCH_LEVELS[tier]
    return tr, note


def cards(pkl):
    out = []
    for i in range(len(pkl) // WA9_SIZE):
        d = pkl[i * WA9_SIZE:(i + 1) * WA9_SIZE]
        if d[0x11] != 1 or d[0x275] == 1:
            continue
        cid = struct.unpack_from('<H', d, 8)[0]
        sp = struct.unpack_from('<H', d, 0x270)[0]
        iv = list(d[0x29A:0x2A0])
        c = {'card': cid, 'index': i, 'species': sp, 'form': d[0x272], 'gender': d[0x273], 'level': d[0x274],
             'nature': d[0x276], 'pid_type': d[0x278], 'item': struct.unpack_from('<H', d, 0x25E)[0],
             'moves': list(struct.unpack_from('<4H', d, 0x260)), 'iv': iv, 'alpha': d[0x2AE] != 0,
             'scale': struct.unpack_from('<H', d, 0x2AC)[0], 'met': MET_LABELS[struct.unpack_from('<H', d, 0x25A)[0]]}
        out.append(c)
    multi = {}
    for c in out:
        multi[c['card']] = multi.get(c['card'], 0) + 1
    for c in out:
        c['id'] = 'is2l_event_%04d' % c['card'] + ('_f%02d' % c['form'] if multi[c['card']] > 1 else '')
    return sorted(out, key=lambda c: (c['card'], c['form']))


def poke_row(c):
    iv = c['iv']
    fixed = all(v < 32 for v in iv)
    vnum = iv[0] - 0xFB if 0xFC <= iv[0] <= 0xFE else 0
    tv = {'hp': iv[0], 'atk': iv[1], 'def': iv[2], 'spAtk': iv[4], 'spDef': iv[5], 'agi': iv[3]} if fixed else \
        {k: -1 for k in ('hp', 'atk', 'def', 'spAtk', 'spDef', 'agi')}
    m = c['moves']
    return {'id': c['id'], 'devNo': c['species'], 'minLevel': c['level'], 'maxLevel': c['level'],
            'sex': {0: 0, 1: 1, 2: 2}.get(c['gender'], -1), 'formNo': c['form'],
            'rare': RARE_ALWAYS if c['pid_type'] == 2 else RARE_NEVER, 'tokusei': 255,
            'seikaku': c['nature'] if c['nature'] < 25 else -1,
            'talentScale': c['scale'] if c['scale'] <= 255 else -1, 'talentVNum': vnum,
            'oyabunProbability': 100.0 if c['alpha'] else 0.0, 'oyabunAdditionalLevel': 0, 'activationCondition': None,
            'talentValue': tv, 'wazaList': {'waza1': m[0], 'waza2': m[1], 'waza3': m[2], 'waza4': m[3]},
            'holdItem': {'holdItem': c['item']} if c['item'] else None}


def edit_pokedata(pk, cs):
    pk = copy.deepcopy(pk)
    db = [d for d in pk['values'] if any(e['id'].startswith('sub_addpoke_') for e in d['root'])]
    assert len(db) == 1
    have = {e['id'] for d in pk['values'] for e in d['root']}
    for c in cs:
        assert c['id'] not in have
        db[0]['root'].append(poke_row(c))
    return pk


def edit_triggers(trs, cs, flag_names):
    trs = copy.deepcopy(trs)
    assert len(cs) <= len(EVENT_FLAGS)
    used = set()
    for t in trs:
        for sq in t['seqs']:
            for g in sq['conds']:
                for c in g:
                    used.update(c['args'] or [])
            for g in sq['cmds']:
                for m in g:
                    used.update(m['args'] or [])
    plan = []
    for c, f in zip(cs, EVENT_FLAGS):
        assert f in flag_names and f not in used, f
        plan.append((c, f))
    ladies = []
    for t in trs:
        if t['type'] != 1 or not t['args'] or not t['args'][0].endswith('_pclady'):
            continue
        arg = None
        for sq in t['seqs']:
            for g in sq['cmds']:
                for m in g:
                    if m['type'] == 22 and m['args'] and m['args'][0] == 'PokemonCenterEvent':
                        arg = m['args'][1]
        if arg is None:
            continue
        new = []
        for c, f in plan:
            new.append({'conds': [[{'name': 'phase_condition', 'op': 5, 'args': [PC_PHASE]}],
                                  [{'name': 'flag_condition', 'op': 2, 'args': [f]}],
                                  [{'name': 'add_item_whole_condition', 'op': 1, 'args': ['1']}]],
                        'cmds': [[{'type': 22, 'args': ['PokemonCenterEvent', arg]},
                                  {'type': 8, 'args': ['flag_PokemonCenterEvent', 'TRUE']},
                                  {'type': 10, 'args': [c['id'], 'NONE', 'NONE', 'NONE', c['met']]},
                                  {'type': 8, 'args': [f, 'TRUE']}]]})
        t['seqs'] = new + t['seqs']
        ladies.append({'npc': t['args'][0], 'center': arg})
    assert ladies
    return trs, {'ladies': ladies, 'gifts': [{'id': c['id'], 'card': c['card'], 'species': c['species'], 'form': c['form'],
                                              'level': c['level'], 'met': c['met'], 'flag': f} for c, f in plan]}
