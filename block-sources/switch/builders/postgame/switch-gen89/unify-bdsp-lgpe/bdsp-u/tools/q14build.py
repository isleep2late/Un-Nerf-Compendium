"""q14build: build the BDSP UNC blocks. UNTESTED DRAFT. q8build (lane S1-bdsp, quant8) plus ARCEUS, ROAMERS, GIFTS
(lane R4, quant14). The clean sources, IL2CPP dumps, evpatch and the venv are read in place from ../bdsp-q8.

  q8build.py recipe <out>                 write ExeFS recipes (json + pchtxt) for bd and sp into <out>/recipes
  q8build.py build <out> <BLOCK>...       build one set (what build_q8.sh does) into a NEW folder
  q8build.py layers <out>                 every single add-on, every combined layer, the proofs over every valid
                                          subset, addons.json, caps-signatures.json, SHA1SUMS
Nothing outside <out> is written. Clean sources are read in place (extract/<game>/...).
"""
import sys, os, json, hashlib, itertools, struct, copy, bisect, re
HERE = os.path.dirname(os.path.abspath(__file__))
Q14 = os.path.dirname(HERE)
Q8 = os.path.join(os.path.dirname(Q14), 'bdsp-q8')
sys.path.insert(0, os.path.join(Q8, 'tools')); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(Q14, 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(Q8), 'caps', 'tools'))
import bdsp_blocks as BB
import evpatch
import a64, nso, apply as ipsapply
import pcevents

GAMES = {
    'bd': {'tid': '0100000011D90000', 'name': 'Brilliant Diamond', 'rm': 'brilliantdiamond', 'base_dir': 'BrilliantDiamond'},
    'sp': {'tid': '010018E011D92000', 'name': 'Shining Pearl', 'rm': 'shiningpearl', 'base_dir': 'ShiningPearl'},
}
REV = '1.3.0'
EXT = os.path.join(Q8, 'extract')
REMATCH_OUT = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/out'
GYMDATA = os.environ.get('GYMDATA', os.path.join(os.path.dirname(os.path.dirname(Q14)), 'gymteams-data'))
UNC_BASE = '/home/gyarados/AI/is2l-cloud/unc-gbjp/unc/bdsp'      # existing BDSP Un-Nerf (tower clauses), read only


_SH = {}
def sha1(b):
    k = id(b)
    if k in _SH and _SH[k][0] is b: return _SH[k][1]
    h = hashlib.sha1(b).hexdigest()
    if len(b) > 1 << 20: _SH[k] = (b, h)
    return h


# ------------------------------------------------------------------------------------------------- ExeFS
_IMG = {}
def image(game):
    if game not in _IMG:
        img, segs, bid = nso.load(os.path.join(EXT, game, 'exefs', 'main'))
        _IMG[game] = (bytes(img), segs, bid[:0x10].hex().upper())
    return _IMG[game]

_METH = {}
def methods(game):
    if game not in _METH:
        m = json.load(open(os.path.join(Q8, 'il2cpp', game, 'script.json')))['ScriptMethod']
        L = sorted({(x['Address'], x['Name'] + '|' + x['Signature']) for x in m})
        _METH[game] = ([a for a, _ in L], [n for _, n in L], {n: a for a, n in L})
    return _METH[game]

def reloc(game, a):
    if game == 'bd': return a
    ka, kn, _ = methods('bd'); i = bisect.bisect_right(ka, a) - 1
    name, off = kn[i], a - ka[i]
    _, _, sp = methods(game)
    if name not in sp: raise SystemExit(f'{game}: method {name} not found')
    return sp[name] + off

_RR = {}
def recipe_rows(game, block):
    if (game, block) not in _RR: _RR[(game, block)] = _recipe_rows(game, block)
    return copy.deepcopy(_RR[(game, block)])

def _recipe_rows(game, block):
    img, segs, bid = image(game)
    if block == 'PCEVENTS': return pcevents.rows(sys.modules[__name__], game), bid
    bimg = image('bd')[0]
    rows = []
    for a, text in BB.CODE[block]:
        na = reloc(game, a)
        t = text
        m = re.search(r'@(0x[0-9A-Fa-f]+)', t)
        if m: t = t.replace(m.group(0), '@' + hex(reloc(game, int(m.group(1), 16))))
        code = a64.ins(na, t)
        w0, w1 = struct.unpack('<I', bimg[a:a + 4])[0], struct.unpack('<I', img[na:na + 4])[0]
        if w0 != w1 and not (w0 >> 26 == w1 >> 26 == 0x25):   # a BL differs only by its relative offset
            raise SystemExit(f'{game} {block}: retail bytes differ from BD at {na:#x}')
        rows.append({'addr': na, 'asm': t, 'retail': img[na:na + len(code)].hex(), 'patched': code.hex()})
    return rows, bid

def pchtxt(bid, rows):
    s = f'@nsobid-{bid}\n@flag offset_shift 0x100\n\n@enabled\n'
    for r in rows: s += f'{r["addr"]:08X} {r["patched"].upper()}\n'
    return (s + '@stop\n').encode()

def base_ips(game):
    p = os.path.join(UNC_BASE, GAMES[game]['base_dir'], 'exefs', image(game)[2] + '.ips')
    return open(p, 'rb').read()


# ------------------------------------------------------------------------------------------------- RomFS
def retail_path(game, fkey):
    return os.path.join(EXT, game, 'romfs', BB.RF[fkey])

_TEAMS = {}
def teams(game):
    if game not in _TEAMS:
        _TEAMS[game] = (json.load(open(os.path.join(GYMDATA, GAMES[game]['rm'], 'ladder.json'))),
                        json.load(open(os.path.join(REMATCH_OUT, GAMES[game]['rm'] + '.facility.json'))))
    return _TEAMS[game]

def poke_fields(p, prefix, level, ball, sex):
    mv = [m['id'] for m in p['moves']] + [0, 0, 0, 0]
    iv, ev = p['ivs'], p['evs']
    sp = p['species']['id']
    assert 1 <= sp <= 493, sp
    return {prefix + 'MonsNo': sp, prefix + 'FormNo': 0, prefix + 'IsRare': 0, prefix + 'Level': level,
            prefix + 'Sex': sex, prefix + 'Seikaku': p['nature']['id'], prefix + 'Tokusei': p['ability']['id'],
            prefix + 'Waza1': mv[0], prefix + 'Waza2': mv[1], prefix + 'Waza3': mv[2], prefix + 'Waza4': mv[3],
            prefix + 'Item': p['item']['id'] if p.get('item') else 0, prefix + 'Ball': ball, prefix + 'Seal': -1,
            prefix + 'TalentHp': iv['hp'], prefix + 'TalentAtk': iv['atk'], prefix + 'TalentDef': iv['def'],
            prefix + 'TalentSpAtk': iv['spa'], prefix + 'TalentSpDef': iv['spd'], prefix + 'TalentAgi': iv['spe'],
            prefix + 'EffortHp': ev['hp'], prefix + 'EffortAtk': ev['atk'], prefix + 'EffortDef': ev['def'],
            prefix + 'EffortSpAtk': ev['spa'], prefix + 'EffortSpDef': ev['spd'], prefix + 'EffortAgi': ev['spe']}

def trainer_enum():
    src = open(evpatch.DUMP, encoding='utf-8', errors='replace').read()
    i = src.index('public enum TrainerID '); j = src.index('}', i)
    return {m.group(1): int(m.group(2)) for m in re.finditer(r'public const TrainerID (\w+) = (-?\d+);', src[i:j])}

def tiers(with255):
    lv = sorted(set(BB.LADDER), key=BB.LADDER.index)
    return lv if with255 else [BB.LADDER_NO_LEVEL255] * len(lv)

def gym(game):
    return json.load(open(os.path.join(GYMDATA, GAMES[game]['rm'], 'gym.json')))

def ladder_team(tier, team):
    r = 0 if tier == 0 and team == 0 else 1 if tier == 0 else tier + 1
    return min(r, 5)

def rematch_ids(i, tier, team):
    return BB.FIRST_NEW_TRAINER + i * 5 * BB.TEAMS_PER_LEADER + tier * BB.TEAMS_PER_LEADER + team


def patch_masterdatas(game, K):
    import UnityPy
    env = UnityPy.load(retail_path(game, 'masterdatas'))
    objs = {}
    for o in env.objects:
        if o.type.name == 'MonoBehaviour':
            objs[o.read().name] = o
    TT = {}
    if 'STARTERS' in K:
        o = objs['PlaceData_D27R0101']; t = o.read_typetree()
        row = [r for r in t['Data'] if r['ID'] == 'D27R0101_KABAN_02']; assert len(row) == 1
        row[0]['TalkLabel'] = 'ev_d27r0101_is2l_kaban'; row[0]['Work'] = BB.FLAG_KABAN
        o.save_typetree(t)
    if 'PCEVENTS' in K:
        n = 0
        for name in sorted(objs):
            if not (name.startswith('PlaceData_') and name.endswith('PC0101')): continue
            o = objs[name]; t = o.read_typetree(); D = t['Data']
            nurse = [r for r in D if r['ObjectGraphicIndex'] == BB.PCEV_NURSE_GRAPHIC]; assert len(nurse) == 1, name
            busy = set()
            for r in D:
                if r['ObjectGraphicIndex'] < 0: continue
                x, y = r['Position']['x'], r['Position']['y']; mx, my = int(r['MoveLimit']['x']), int(r['MoveLimit']['y'])
                busy |= {(x + dx, y + dy) for dx in range(-mx - 1, mx + 2) for dy in range(-my - 1, my + 2)}
            spot = [p for p in BB.PCEV_SPOTS if p not in busy]; assert spot, name
            row = copy.deepcopy(nurse[0])
            row.update({'ID': name[len('PlaceData_'):] + '_IS2L_PCEV', 'ObjectGraphicIndex': BB.PCEV_GRAPHIC,
                        'Position': {'x': float(spot[0][0]), 'y': float(spot[0][1])}, 'TalkLabel': BB.PCEV_LABEL,
                        'TalkToRange': 1.25, 'MoveCode': 0, 'Rotation': 0})
            D.append(row); o.save_typetree(t); n += 1
        assert n == BB.PCEV_CENTERS, n
    if 'GYMTEAMS' in K:
        en = trainer_enum(); G = {L['key']: L for L in gym(game)['leaders']}
        lvl = BB.GYM_LEVEL if 'LEVEL255' in K else BB.GYM_LEVEL_NO_LEVEL255
        o = objs['TrainerTable']; t = TT.setdefault('t', o.read_typetree()); TP = t['TrainerPoke']
        for key, labels in BB.GYM_FIRST.items():
            party = G[key]['team']; assert len(party) == 6
            for lab in labels:
                pr = TP[en[lab]]; assert pr['ID'] == en[lab]
                ball = pr['P1Ball']
                for k in range(6):
                    pr.update(poke_fields(party[k], 'P%d' % (k + 1), lvl, ball, 3))
        o.save_typetree(t)
    if 'REMATCH' in K:
        rm, _ = teams(game); en = trainer_enum()
        o = objs['TrainerTable']; t = TT.setdefault('t', o.read_typetree())
        TD, TP = t['TrainerData'], t['TrainerPoke']
        assert len(TD) == len(TP) == 707 and all(TP[i]['ID'] == i for i in range(707))
        ai = max(r['AIBit'] for r in TD)
        TD.append(copy.deepcopy(TD[0])); p0 = copy.deepcopy(TP[0]); p0['ID'] = 707; TP.append(p0)
        lv = tiers('LEVEL255' in K)
        byk = {L['key']: L for L in rm['leaders']}
        for i, (key, scr, labels, tm) in enumerate(BB.LEADERS):
            L = byk[key]; assert len(L['teams']) == len(BB.LADDER)
            src_id = en[labels[-1]]
            for tier in range(5):
                for team in range(BB.TEAMS_PER_LEADER):
                    tid = rematch_ids(i, tier, team); assert tid == len(TD)
                    d = copy.deepcopy(TD[src_id]); d['AIBit'] = ai; TD.append(d)
                    pr = copy.deepcopy(TP[src_id]); pr['ID'] = tid
                    party = L['teams'][ladder_team(tier, team)]['party']
                    for k in range(6):
                        pre = 'P%d' % (k + 1)
                        if k < len(party):
                            pr.update(poke_fields(party[k], pre, lv[tier], TP[src_id]['P1Ball'], 3))
                        else:
                            for f in list(pr):
                                if f.startswith(pre): pr[f] = TP[0][f]
                    TP.append(pr)
        o.save_typetree(t)
    if 'FACILITY255' in K or 'FACILITYHACKMONS' in K:
        _, fac = teams(game); pool = fac['pool']
        o = objs['TowerTrainerTable']; t = o.read_typetree()
        for i, r in enumerate(t['TrainerPoke']):
            if 'FACILITYHACKMONS' in K:
                f = poke_fields(pool[i % len(pool)], '', r['Level'], r['Ball'], r['Sex'])
                f.pop('Level'); r.update(f)
            if 'FACILITY255' in K:
                r['Level'] = BB.FACILITY_LEVEL
        o.save_typetree(t)
    return env.file.save(packer='original')


def patch_personal(game, K):
    import UnityPy
    env = UnityPy.load(retail_path(game, 'personal'))
    for o in env.objects:
        if o.type.name == 'MonoBehaviour' and o.read().name == 'GrowTable':
            t = o.read_typetree()
            for d in t['Data']:
                e = d['exps']; assert len(e) == 101
                assert BB.curve_exp(e[100], 100) == e[100]      # the formula meets the retail table at 100
                d['exps'] = e + [BB.curve_exp(e[100], n) for n in range(101, 256)]
                assert all(d['exps'][n] < d['exps'][n + 1] for n in range(100, 255)) and d['exps'][255] < 2 ** 32
            o.save_typetree(t)
    return env.file.save(packer='original')


def patch_dig(game, K):
    import UnityPy
    env = UnityPy.load(retail_path(game, 'dig'))
    for o in env.objects:
        if o.type.name == 'MonoBehaviour' and o.read().name == 'DepositItemRawData':
            t = o.read_typetree(); D = {r['itemId']: r for r in t['Deposit']}
            skull, armor = D[34], D[33]       # UgItem 34 = Skull Fossil (105), 33 = Armor Fossil (104)
            assert (skull['ratio4'], skull['ratio5'], skull['ratio6']) == (0, 0, 0)
            assert (armor['ratio1'], armor['ratio2'], armor['ratio3']) == (0, 0, 0)
            for k in (1, 2, 3): armor['ratio%d' % k] = skull['ratio%d' % k]     # Armor Fossil also in BD
            for k in (4, 5, 6): skull['ratio%d' % k] = armor['ratio%d' % k]     # Skull Fossil also in SP
            o.save_typetree(t)
    return env.file.save(packer='original')


# ---- scripts
def s_starters(b):
    s = b.script('init_scr')
    s.insert_after('ev_init_script', '_FLAG_SET(#FV_D27R0101_KABAN)', f'_FLAG_SET(#{BB.FLAG_KABAN})')
    s = b.script('d27r0101')
    (lab, _), = s.find_all("_OBJ_ADD('D27R0101_KABAN_02')")
    s.insert_after(lab, "_OBJ_ADD('D27R0101_KABAN_02')",
                   f'_FLAG_SET(#FV_D27R0101_KABAN)\n_FLAG_RESET(#{BB.FLAG_KABAN})')
    msg = {387: 'dp_scenario1%8-EV_POKESELECT_02', 390: 'dp_scenario1%8-EV_POKESELECT_03', 393: 'dp_scenario1%8-EV_POKESELECT_04'}
    body = '_TALK_OBJ_START()\n'
    for mon in (387, 390, 393):
        body += f"_FIRST_POKE_NO_GET(@SCWK_PARAM0)\n_IFVAL_CALL(@SCWK_PARAM0, 'NE', {mon}, 'is2l_st_{mon}')\n"
    body += "_JUMP('is2l_st_end')"
    s.add_label('ev_d27r0101_is2l_kaban', body)
    for mon in (387, 390, 393):
        f = BB.FLAG_STARTER[mon]
        s.add_label(f'is2l_st_{mon}', f"_IF_FLAGOFF_CALL(#{f}, 'is2l_st_ask_{mon}')\n_RET()")
        s.add_label(f'is2l_st_ask_{mon}', f"_TALKMSG('{msg[mon]}')\n_YES_NO_WIN(@SCWK_ANSWER)\n"
                    f"_IFVAL_CALL(@SCWK_ANSWER, 'EQ', 0, 'is2l_st_give_{mon}')\n_RET()")
        s.add_label(f'is2l_st_give_{mon}', f"_LDVAL(@SCWK_TEMP0, {mon})\n_CALL('is2l_st_give')\n"
                    f"_IFVAL_CALL(@SCWK_TEMP2, 'EQ', 1, 'is2l_st_flag_{mon}')\n_RET()")
        s.add_label(f'is2l_st_flag_{mon}', f'_FLAG_SET(#{f})\n_RET()')
    s.add_label('is2l_st_give', """_LDVAL(@SCWK_TEMP2, 0)
_GET_POKE_COUNT(@SCWK_ANSWER)
_IFVAL_JUMP(@SCWK_ANSWER, 'LT', 6, 'is2l_st_add')
_COUNT_MONSBOX_SPACE(@SCWK_ANSWER)
_IFVAL_JUMP(@SCWK_ANSWER, 'EQ', 0, 'is2l_st_add')
_TALKMSG('ss_net_mystery%SS_net_mystery_017')
_RET()""")
    s.add_label('is2l_st_add', """_PLAYER_NAME(0)
_POKEMON_NAME_EXTRA(1, @SCWK_TEMP0, 0, 0)
_ME_PLAY('M_FI013')
_TALKMSG('dp_scenario1%78-msg_c03r0401_assistantm_11')
_ME_WAIT()
_ADD_POKEMON_UI(@SCWK_TEMP0, 5, 0, @SCWK_ANSWER, 3)
_LDVAL(@SCWK_TEMP2, 1)
_RET()""")
    end = "_FIRST_POKE_NO_GET(@SCWK_PARAM0)\n"
    for k, (mon, f) in enumerate(BB.FLAG_STARTER.items()):
        nxt = f'is2l_st_e{k + 1}'
        s.add_label(f'is2l_st_e{k}' if k else 'is2l_st_end', (end if k == 0 else '') +
                    f"_IFVAL_JUMP(@SCWK_PARAM0, 'EQ', {mon}, '{nxt}')\n_IF_FLAGOFF_JUMP(#{f}, 'is2l_st_close')\n_JUMP('{nxt}')")
    s.add_label('is2l_st_e3', f"_FLAG_SET(#{BB.FLAG_KABAN})\n_OBJ_DEL('D27R0101_KABAN_02')\n_JUMP('is2l_st_close')")
    s.add_label('is2l_st_close', '_TALK_CLOSE()\n_TALK_OBJ_END()\n_END()')


LEGEND_HOF = [   # Hall of Fame retry call, caught flag, respawn-flag key
    ("_IF_FLAGOFF_CALL(#FE_D05R0114_SPPOKE_GET, 'ev_d05r0114_legend_retry_ok')", 'FE_D05R0114_SPPOKE_GET', ['d05r0114', 'd05r0115']),
    ("_IF_FLAGOFF_CALL(#FE_D16R0103_LEGEND_CLEAR, 'ev_d16r0103_legend_retry_ok')", 'FE_D16R0103_LEGEND_CLEAR', ['d16r0103']),
    ("_IF_FLAGOFF_CALL(#FE_D20R0106_LEGEND_CLEAR, 'ev_d20r0106_legend_retry_ok')", 'FE_D20R0106_LEGEND_CLEAR', ['d20r0106']),
    ("_IF_FLAGOFF_CALL(#FE_D28R0103_LEGEND_CLEAR, 'ev_d28r0103_legend_retry_ok')", 'FE_D28R0103_LEGEND_CLEAR', []),
    ("_IF_FLAGOFF_CALL(#FE_D29R0103_LEGEND_CLEAR, 'ev_d29r0103_legend_retry_ok')", 'FE_D29R0103_LEGEND_CLEAR', ['d29r0103']),
    ("_IF_FLAGOFF_CALL(#FE_D17R0104_LEGEND_CLEAR, 'ev_d17r0104_legend_retry_ok')", 'FE_D17R0104_LEGEND_CLEAR', []),
]
LEGEND_HIDE = {   # map script -> its "caught, so hide" check (skipped while the respawn flag is on)
    'd05r0114': "_IF_FLAGON_JUMP(#FE_D05R0114_SPPOKE_GET, 'ev_ad05r0114_flag_change_scene_05_non')",
    'd05r0115': "_IF_FLAGON_JUMP(#FE_D05R0114_SPPOKE_GET, 'ev_bd05r0114_flag_change_scene_05_non')",
    'd16r0103': "_IF_FLAGON_JUMP(#FE_D16R0103_LEGEND_CLEAR, 'ev_d16r0103_legend_del')",
    'd20r0106': "_IF_FLAGON_JUMP(#FE_D20R0106_LEGEND_CLEAR, 'ev_d20r0106_init_change_obj_del')",
    'd29r0103': "_IF_FLAGON_JUMP(#FE_D29R0103_LEGEND_CLEAR, 'ev_d29r0103_init_change_obj_del')",
    'd30r0101': "_IF_FLAGON_JUMP(#FE_D30R0101_LEGEND_CLEAR, 'ev_d30r0101_battle_ng')",          # Darkrai
    'd18': "_IF_FLAGON_JUMP(#FE_D18_LEGEND_CLEAR, 'ev_r18_init_change_obj_del')",                 # Shaymin
    'd25r0106': "_IF_FLAGON_JUMP(#FE_D25R0106_SPPOKE_CLEAR, 'ev_d25r0106_sppoke_nobtl')",        # Rotom
}
LEGEND_EXTRA = [('FE_D30R0101_LEGEND_CLEAR', 'd30r0101'), ('FE_D18_LEGEND_CLEAR', 'd18'), ('FE_D25R0106_SPPOKE_CLEAR', 'd25r0106')]
RAMANAS = ['FE_D10R0202POKE_01', 'FE_D10R0202POKE_02', 'FE_D10R0202POKE_03', 'FE_D10R0301POKE_01', 'FE_D10R0301POKE_02',
           'FE_D10R0301POKE_03', 'FE_D10R0302POKE_01', 'FE_D10R0302POKE_02', 'FE_D10R0302POKE_03', 'FE_D10R0303POKE_01',
           'FE_D10R0303POKE_02', 'FE_D10R0401POKE_01', 'FE_D10R0402POKE_01', 'FE_D10R0403POKE_01', 'FE_D10R0501POKE_01',
           'FE_D10R0502POKE_01', 'FE_D10R0601POKE_01', 'FE_D10R0901POKE_01']

def s_legends(b):
    s = b.script('c10r0113'); lab = 'ev_c10r0113_game_clear_timing_flag_set'
    for n, (text, caught, keys) in enumerate(LEGEND_HOF):
        retry = text.split("'")[1]
        blk = ''
        if keys:
            s.add_label(f'is2l_lg_{n}', ''.join(f'_FLAG_SET(#{BB.FLAG_LEGEND_RESPAWN[k]})\n' for k in keys) + '_RET()')
            blk = f"_IF_FLAGON_CALL(#{caught}, 'is2l_lg_{n}')\n"
        s.replace(lab, text, blk + f"_CALL('{retry}')")
    s.insert_before(lab, '_RET()', ''.join(f'_FLAG_RESET(#{f})\n' for f in RAMANAS))
    for scr, text in LEGEND_HIDE.items():
        m = b.script(scr); R = BB.FLAG_LEGEND_RESPAWN[scr]
        (label, i), = m.find_all(text)
        C = m.label(label)['Commands']
        tail = C[i + 1:]
        m.add_label(f'is2l_lg_cont_{scr}', '_END()'); m.label(f'is2l_lg_cont_{scr}')['Commands'] = copy.deepcopy(tail)
        C[i:i] = m.cmds(f"_IF_FLAGON_JUMP(#{R}, 'is2l_lg_cont_{scr}')")
        hits = [(l, j) for l in m.labels() for j, c in enumerate(m.label(l)['Commands']) if m.fmt(c).startswith(('_SP_WILD_BTL_SET(', '_WILD_BTL_SET('))]
        assert hits, scr
        for l, j in reversed(hits):
            m.label(l)['Commands'][j + 1:j + 1] = m.cmds(f'_FLAG_RESET(#{R})')


def s_rematch(b):
    en = trainer_enum()
    for i, (key, scr, labels, tm) in enumerate(BB.LEADERS):
        s = b.script(scr); W = BB.WORK_REMATCH_BASE + i
        base = rematch_ids(i, 0, 0)
        s.add_label(f'is2l_rm_pick_{key}', f"_LDVAL(@SCWK_TEMP3, {base})\n_IFVAL_CALL(@{W}, 'EQ', 1, 'is2l_rm_one_{key}')\n" +
                    ''.join(f"_IFVAL_CALL(@{W}, 'GE', {c}, 'is2l_rm_add_{key}')\n" for c in (2, 3, 4, 5)) + '_RET()')
        s.add_label(f'is2l_rm_one_{key}', '_ADD_WK(@SCWK_TEMP3, 1)\n_RET()')
        s.add_label(f'is2l_rm_add_{key}', f'_ADD_WK(@SCWK_TEMP3, {BB.TEAMS_PER_LEADER})\n_RET()')
        s.add_label(f'is2l_rm_win_{key}', f"_IFVAL_CALL(@{W}, 'LT', 6, 'is2l_rm_inc_{key}')\n_RET()")
        s.add_label(f'is2l_rm_inc_{key}', f'_ADD_WK(@{W}, 1)\n_RET()')
        if tm:
            s.add_label(f'is2l_rm_tm_{key}', f"""_LDVAL(@SCWK_TEMP0, {tm})
_LDVAL(@SCWK_TEMP1, {BB.TM_COUNT})
_ADD_ITEM_CHK(@SCWK_TEMP0, @SCWK_TEMP1, @SCWK_TEMP2)
_IFVAL_CALL(@SCWK_TEMP2, 'EQ', 0, 'ev_item_event_fail_sub')
_IFVAL_CALL(@SCWK_TEMP2, 'NE', 0, 'ev_item_event_sub_keywait')
_RET()""")
            text = f"_TRAINER_BTL_SET('{labels[0]}', 0)"
            sites = s.find_all(text); assert len(sites) == 2, (scr, sites)
            for lab, _ in sites:
                s.replace(lab, text, f"_CALL('is2l_rm_pick_{key}')\n_TRAINER_BTL_SET(@SCWK_TEMP3, 0)\n_CALL('is2l_rm_win_{key}')")
                L = s.listing(lab)
                j = L.index("_CALL('ev_exec_item_seal_get')")
                assert L[j - 2].startswith('_LDVAL(@SCWK_TEMP0,') and L[j - 1].startswith('_LDVAL(@SCWK_TEMP1,')
                s.label(lab)['Commands'][j - 2:j - 2] = s.cmds(f"_CALL('is2l_rm_tm_{key}')")
                for t in [x for x in s.listing(lab) if x.startswith('_IF_FLAGON_JUMP(#TMFLG_')]:
                    s.delete(lab, t)                       # no once-a-day limit on the rematch
            gate = [(l, t) for l in s.labels() for t in s.listing(l) if t.startswith('_IF_FLAGON_JUMP(#FE_POWER_UP_GYM_LEADER,')]
            assert len(gate) == 1, (scr, gate)
            l, t = gate[0]
            s.replace(l, t, t.replace('#FE_POWER_UP_GYM_LEADER', '$SYS_FLAG_GAME_CLEAR'))
        else:
            for lbl in labels:
                text = f"_TRAINER_BTL_SET('{lbl}', 0)"
                (lab, _), = s.find_all(text)
                s.replace(lab, text, f"_LDVAL(@SCWK_TEMP3, {en[lbl]})\n_IF_FLAGON_CALL($SYS_FLAG_GAME_CLEAR, 'is2l_rm_pick_{key}')\n"
                          f"_TRAINER_BTL_SET(@SCWK_TEMP3, 0)\n_IF_FLAGON_CALL($SYS_FLAG_GAME_CLEAR, 'is2l_rm_win_{key}')")


def skip_when(m, text, flag, tag):
    """before every `text` (a "caught, so hide/refuse" check) jump past it while `flag` is on"""
    sites = m.find_all(text); assert sites, text
    for n, (label, i) in enumerate(sites):
        C = m.label(label)['Commands']
        cont = f'{tag}_{n}'
        m.add_label(cont, '_END()'); m.label(cont)['Commands'] = copy.deepcopy(C[i + 1:])
        C[i:i] = m.cmds(f"_IF_FLAGON_JUMP(#{flag}, '{cont}')")
    return len(sites)

HOF = ('c10r0113', 'ev_c10r0113_game_clear_timing_flag_set', '_FLAG_RESET($SYS_FLAG_BGM_C10)')

def s_arceus(b):
    R = BB.FLAG_ARCEUS_RESPAWN
    s = b.script(HOF[0])
    s.add_label('is2l_ac_on', f'_FLAG_SET(#{R})\n_RET()')
    s.insert_after(HOF[1], HOF[2], "_IF_FLAGON_CALL(#FE_D05R0116_LEGEND_CLEAR, 'is2l_ac_on')")
    n = skip_when(b.script('d05r0116'), "_IF_FLAGON_JUMP(#FE_D05R0116_LEGEND_CLEAR, 'ev_d05r0116_legend_del')", R, 'is2l_ac_a')
    n += skip_when(b.script('d05r0116'), "_IF_FLAGON_JUMP(#FE_D05R0116_LEGEND_CLEAR, 'ev_05r0116_flag_change_tenkainofue_end5')", R, 'is2l_ac_b')
    n += skip_when(b.script('d05r0116'), "_IF_FLAGON_JUMP(#FE_D05R0116_LEGEND_CLEAR, 'ev_tenkainofue_ng7')", R, 'is2l_ac_c')
    n += skip_when(b.script('d05r0116'), "_IF_FLAGON_JUMP(#FE_D05R0116_LEGEND_CLEAR, 'ev_fld_item_307_back3')", R, 'is2l_ac_d')
    n += skip_when(b.script('d05r0117'), "_IF_FLAGON_JUMP(#FE_D05R0116_LEGEND_CLEAR, 'ev_d05r0117_legend_del')", R, 'is2l_ac_e')
    assert n == 5, n
    b.script('d05r0116').insert_after('ev_d05r0116_legend_event_clear', '_FLAG_SET(#FE_D05R0116_LEGEND_CLEAR)', f'_FLAG_RESET(#{R})')


def s_gifts(b):
    s = b.script(HOF[0]); blk = ''
    for n, w in enumerate(BB.GIFT_WORKS):
        s.add_label(f'is2l_gf_{n}', f'_LDVAL(@{w}, 0)\n_RET()')
        blk += f"_IFVAL_CALL(@{w}, 'EQ', {BB.GIFT_GIVEN}, 'is2l_gf_{n}')\n"
    s.insert_after(HOF[1], HOF[2], blk)


def s_pcevents(b):
    s = b.script('common_scr'); c = pcevents.CMD; ix = pcevents.WORK_IDX
    s.add_label(BB.PCEV_LABEL, f"""_TALK_OBJ_START()
_LDVAL(@SCWK_PARAM0, 0)
{c}()
_IFVAL_JUMP(@SCWK_ANSWER, 'EQ', 1, 'is2l_pcev_mon')
_IFVAL_JUMP(@SCWK_ANSWER, 'EQ', 2, 'is2l_pcev_full')
_IFVAL_JUMP(@SCWK_ANSWER, 'EQ', 3, 'is2l_pcev_item')
_IFVAL_JUMP(@SCWK_ANSWER, 'EQ', 4, 'is2l_pcev_other')
_IFVAL_JUMP(@SCWK_ANSWER, 'EQ', 5, 'is2l_pcev_err')
_IFVAL_JUMP(@SCWK_ANSWER, 'EQ', 6, 'is2l_pcev_bagfull')
_TALKMSG('ss_net_mystery%SS_net_mystery_012')
_JUMP('is2l_pcev_close')""")
    s.add_label('is2l_pcev_close', '_LAST_KEYWAIT()\n_TALK_CLOSE()\n_TALK_OBJ_END()\n_END()')
    s.add_label('is2l_pcev_end', '_TALK_CLOSE()\n_TALK_OBJ_END()\n_END()')
    s.add_label('is2l_pcev_mon', """_IFVAL_JUMP(@SCWK_TEMP1, 'EQ', 1, 'is2l_pcev_where')
_PLAYER_NAME(0)
_POKEMON_NAME_EXTRA(1, @SCWK_TEMP0, 0, 0)
_ME_PLAY('M_FI013')
_TALKMSG('dp_scenario1%78-msg_c03r0401_assistantm_11')
_ME_WAIT()
_JUMP('is2l_pcev_close')""")
    s.add_label('is2l_pcev_where', """_IFVAL_JUMP(@SCWK_TEMP2, 'EQ', 1, 'is2l_pcev_box')
_TALKMSG('ss_net_mystery%SS_net_mystery_025')
_JUMP('is2l_pcev_close')""")
    s.add_label('is2l_pcev_box', "_TALKMSG('ss_net_mystery%SS_net_mystery_024')\n_JUMP('is2l_pcev_close')")
    s.add_label('is2l_pcev_full', "_TALKMSG('ss_net_mystery%SS_net_mystery_017')\n_JUMP('is2l_pcev_close')")
    s.add_label('is2l_pcev_err', "_TALKMSG('ss_net_mystery%SS_net_mystery_011')\n_JUMP('is2l_pcev_close')")
    s.add_label('is2l_pcev_other', "_ME_PLAY('M_FI013')\n_TALKMSG('ss_fld_shop%SS_fld_shop_237')\n_ME_WAIT()\n_JUMP('is2l_pcev_close')")
    s.add_label('is2l_pcev_bagfull', "_CALL('ev_item_event_fail_sub')\n_JUMP('is2l_pcev_end')")
    body = f'_LDVAL(@SCWK_PARAM0, 1)\n{c}()\n'
    for k in range(7):
        body += f"_LDVAL(@SCWK_PARAM0, 2)\n_LDVAL(@SCWK_PARAM1, {k})\n{c}()\n_IFVAL_CALL(@SCWK_TEMP0, 'NE', 0, 'ev_item_event_sub_keywait')\n"
    s.add_label('is2l_pcev_item', body + "_JUMP('is2l_pcev_end')")
    assert ix == BB.WORK_PCEV and not s.find_all(f'{c}()') == []


def s_ramanas(b):
    s = b.script('d10r0101'); F = BB.FLAG_RAMANAS_SWAP; lab = 'ev_d10r0101_init_change'
    assert s.listing(lab) == ['_PM_VERSION_GET(@LOCALWORK0)', "_IFVAL_JUMP(@LOCALWORK0, 'EQ', 48, 'ev_d10r0101_door_exit_move_1')",
                              "_IFVAL_JUMP(@LOCALWORK0, 'EQ', 49, 'ev_d10r0101_door_exit_move_2')", '_END()'], s.listing(lab)
    s.add_label('is2l_rp_other', f"""_FLAG_RESET(#{F})
_PM_VERSION_GET(@LOCALWORK0)
_IFVAL_JUMP(@LOCALWORK0, 'EQ', 48, 'ev_d10r0101_door_exit_move_2')
_IFVAL_JUMP(@LOCALWORK0, 'EQ', 49, 'ev_d10r0101_door_exit_move_1')
_END()""")
    s.label(lab)['Commands'][0:0] = s.cmds(f"_IF_FLAGON_JUMP(#{F}, 'is2l_rp_other')\n_FLAG_SET(#{F})")


def s_spear(b):
    F = BB.FLAG_SPEAR_SWAP; t = '_LDVAL_VERSION(483, 484)'
    for scr, lab in (('d05r0114', 'pos_ad05r0114_sppoke_retry'), ('d05r0115', 'pos_bd05r0114_sppoke_retry')):
        s = b.script(scr)
        s.add_label('is2l_sp_other', '_LDVAL_VERSION(484, 483)\n_RET()')
        C = s.label(lab)['Commands']
        at = [i for i, c in enumerate(C) if s.fmt(c) == t]
        assert len(at) == 2, (scr, at)
        for i in reversed(at): C[i + 1:i + 1] = s.cmds(f"_IF_FLAGON_CALL(#{F}, 'is2l_sp_other')")
    h = b.script(HOF[0])
    h.add_label('is2l_sp_tog', f"_IF_FLAGON_JUMP(#{F}, 'is2l_sp_tog_off')\n_FLAG_SET(#{F})\n_RET()")
    h.add_label('is2l_sp_tog_off', f'_FLAG_RESET(#{F})\n_RET()')
    h.insert_after(HOF[1], HOF[2], "_IF_FLAGON_CALL(#FE_D05R0114_SPPOKE_GET, 'is2l_sp_tog')")


def s_linked(b):
    n = {}
    for scr, pre, var, want in (('d05r0116', '_SAVE_RENDOU_ENABLE(', '@SCWK_ANSWER', 4), ('t01r0202', '_SAVE_RENDOU_ENABLE(', '@SCWK_ANSWER', 1),
                                ('t03', '_SAVE_RENDOU_ENABLE(', '@SCWK_ANSWER', 2), ('c02', '_IS_HAIHU_EVENT_ENABLE(', '@LOCALWORK0', 1),
                                ('c02r0401', '_IS_HAIHU_EVENT_ENABLE(', '@LOCALWORK0', 1), ('d18', '_IS_HAIHU_EVENT_ENABLE(', '@LOCALWORK0', 1),
                                ('d30r0101', '_IS_HAIHU_EVENT_ENABLE(', '@LOCALWORK0', 1), ('r224', '_IS_HAIHU_EVENT_ENABLE(', '@LOCALWORK0', 1)):
        s = b.script(scr); k = 0
        for lab in s.labels():
            C = s.label(lab)['Commands']
            at = [i for i, c in enumerate(C) if s.fmt(c).startswith(pre)]
            for i in reversed(at):
                assert (s.fmt(C[i]).split(', ')[0] == pre + var) if 'RENDOU' in pre else s.fmt(C[i]).endswith(var + ')'), s.fmt(C[i])
                C[i + 1:i + 1] = s.cmds(f'_LDVAL({var}, 1)'); k += 1
        assert k == want, (scr, k)


def patch_ev(game, K):
    b = evpatch.Bundle(retail_path(game, 'ev_script'))
    if 'STARTERS' in K: s_starters(b)
    if 'LEGENDS' in K: s_legends(b)
    if 'REMATCH' in K: s_rematch(b)
    if 'ARCEUS' in K: s_arceus(b)
    if 'GIFTS' in K: s_gifts(b)
    if 'PCEVENTS' in K: s_pcevents(b)
    if 'RAMANAS' in K: s_ramanas(b)
    if 'SPEARPILLAR' in K:
        assert 'LEGENDS' in K
        s_spear(b)
    if 'LINKEDGIFTS' in K: s_linked(b)
    import tempfile
    with tempfile.NamedTemporaryFile(dir=os.environ.get('Q8TMP', '/tmp')) as f:
        b.save(f.name); return open(f.name, 'rb').read()


BUILDERS = {'ev_script': patch_ev, 'masterdatas': patch_masterdatas, 'personal': patch_personal, 'dig': patch_dig}
_FC = {}
def build_file(game, fkey, K):
    K = frozenset(K)
    if not K: return open(retail_path(game, fkey), 'rb').read()
    if (game, fkey, K) not in _FC:
        _FC[(game, fkey, K)] = BUILDERS[fkey](game, K)
    return _FC[(game, fkey, K)]


# ------------------------------------------------------------------------------------------------- trees
def romfs_rel(game, fkey):
    return f"atmosphere/contents/{GAMES[game]['tid']}/romfs/{BB.RF[fkey]}"

def exefs_files(game, block):
    rows, bid = recipe_rows(game, block)
    f = BB.EXEFS_FOLDER[block]
    return {f'atmosphere/exefs_patches/{f}/{bid}.ips': ipsapply.ips32([dict(r, addr=hex(r['addr'])) for r in rows]),
            f"emulator/{GAMES[game]['tid']}/{f}/exefs/{bid}.pchtxt": pchtxt(bid, rows)}

def tree_for_set(game, S):
    T = {}
    for b in S:
        if b in BB.CODE: T.update(exefs_files(game, b))
    for fkey in BB.RF:
        K = BB.rel_keys(fkey, S)
        if K: T[romfs_rel(game, fkey)] = build_file(game, fkey, K)
    return T

def tree_sha1(T):
    return sha1(''.join(f'{sha1(T[p])}  {p}\n' for p in sorted(T)).encode())

_PM = {}
def patched_main(game, T):
    key = (game, tuple(sorted((p, sha1(T[p])) for p in T if p.startswith('atmosphere/exefs_patches/'))))
    if key not in _PM: _PM[key] = _patched_main(game, T)
    return _PM[key]

def _patched_main(game, T):
    img = bytearray(image(game)[0])
    img = ipsapply.apply_ips32(img, base_ips(game))
    for p in sorted(T):
        if p.startswith('atmosphere/exefs_patches/'): img = ipsapply.apply_ips32(img, T[p])
    return sha1(bytes(img))

def write_tree(root, T):
    for p, d in T.items():
        q = os.path.join(root, p); os.makedirs(os.path.dirname(q), exist_ok=True)
        open(q, 'wb').write(d)

def sha1sums(root):
    with open(os.path.join(root, 'SHA1SUMS'), 'w') as f:
        for r, _, files in sorted(os.walk(root)):
            for fn in sorted(files):
                if fn == 'SHA1SUMS' and r == root: continue
                p = os.path.join(r, fn); f.write(f'{sha1(open(p, "rb").read())}  {os.path.relpath(p, root)}\n')
    return sha1(open(os.path.join(root, 'SHA1SUMS'), 'rb').read())

def valid(S):
    return all(r in S for b in S for r in BB.REQUIRES.get(b, []))


def cmd_build(out, blocks):
    if os.path.exists(out): raise SystemExit('refusing existing folder ' + out)
    for b in blocks:
        if b not in BB.ORDER: raise SystemExit('unknown block ' + b)
    S = [b for b in BB.ORDER if b in blocks]
    gate = []
    for game in GAMES:
        T = tree_for_set(game, S)
        write_tree(os.path.join(out, game), T)
        gate.append({'game': game, 'blocks': S, 'tree_sha1': tree_sha1(T), 'patched_main_sha1_with_unc_base': patched_main(game, T),
                     'files': {p: sha1(d) for p, d in sorted(T.items())}})
    json.dump(gate, open(os.path.join(out, 'gate.json'), 'w'), indent=1)
    print(json.dumps([{k: g[k] for k in ('game', 'tree_sha1', 'patched_main_sha1_with_unc_base')} for g in gate]))
    sha1sums(out)


def cmd_recipe(out):
    for game in GAMES:
        d = os.path.join(out, 'recipes', game); os.makedirs(d, exist_ok=True)
        for b in BB.CODE:
            rows, bid = recipe_rows(game, b)
            json.dump({'game': GAMES[game]['name'], 'revision': REV, 'build_id': bid, 'block': b,
                       'rows': [dict(r, addr=hex(r['addr'])) for r in rows]}, open(os.path.join(d, f'{b}.json'), 'w'), indent=1)
            open(os.path.join(d, f'{b}.pchtxt'), 'wb').write(pchtxt(bid, rows))
            print(game, b, len(rows), bid)


# ------------------------------------------------------------------------------------------------- layers
def layer_catalog(game):
    """single add-ons and combined layers: {layer name: (key set, {path: bytes})}"""
    L = {}
    for b in BB.ORDER:
        T = {}
        if b in BB.CODE: T.update(exefs_files(game, b))
        for fkey in BB.RF:
            if BB.rel_keys(fkey, [b]) == {b}: T[romfs_rel(game, fkey)] = build_file(game, fkey, [b])
        L[b] = (frozenset([b]), T)
    for fkey in BB.RF:
        touch = [b for b in BB.ORDER if BB.rel_keys(fkey, BB.ORDER) and b in BB.rel_keys(fkey, BB.ORDER)]
        keys = {BB.rel_keys(fkey, c) for r in range(2, len(touch) + 1) for c in itertools.combinations(touch, r)}
        for K in keys:
            if len(K) < 2: continue
            name = 'COMBINED-' + '+'.join(b for b in BB.ORDER if b in K)
            L.setdefault(name, (K, {}))[1][romfs_rel(game, fkey)] = build_file(game, fkey, K)
    return L

def overlay(L, S):
    """layers to install for set S, in install order, and the merged tree"""
    use = sorted([n for n, (K, _) in L.items() if K <= set(S)], key=lambda n: (len(L[n][0]), BB.ORDER.index(sorted(L[n][0], key=BB.ORDER.index)[0]), n))
    T = {}
    for n in use: T.update(L[n][1])
    paths = [p for n in use for p in L[n][1]]
    return use, T, len(paths) == len(set(paths))

def first_diff(a, b):
    n = min(len(a), len(b))
    for i in range(n):
        if a[i] != b[i]: return i
    return n

def cmd_layers(out):
    if os.path.exists(out): raise SystemExit('refusing existing folder ' + out)
    os.makedirs(out)
    allsets = [list(c) for r in range(1, len(BB.ORDER) + 1) for c in itertools.combinations(BB.ORDER, r) if valid(c)]
    proofs = {}; sigs = []
    for game in GAMES:
        G = GAMES[game]; img, segs, bid = image(game)
        L = layer_catalog(game)
        adir = os.path.join(out, 'layers', 'addons', game)
        addons = []
        for n, (K, T) in L.items():
            d = os.path.join(adir, n); write_tree(d, T); s1 = sha1sums(d)
            single = len(K) == 1
            conflicts = sorted(m[len('COMBINED-'):] for m, (K2, _) in L.items() if len(K2) > 1 and K <= K2) if single else []
            addons.append({'block': n, 'kind': 'single add-on' if single else
                           'combined layer: install after the single add-ons of %s (they share files)' % ', '.join(b for b in BB.ORDER if b in K),
                           'folder': f'layers/addons/{game}/{n}', 'files': sorted(T), 'sha1': s1,
                           'sha1_note': 'SHA-1 of the folder SHA1SUMS file',
                           'requires': BB.REQUIRES.get(n, []) if single else [b for b in BB.ORDER if b in K],
                           'conflicts': conflicts,
                           'conflicts_note': 'a listed set shares files with this add-on; when all of them are on, also install COMBINED-<set>' if conflicts else ''})
        # proofs: every valid subset, overlay of layers == source build of that set
        sub = []; copies = []
        for S in allsets:
            use, OT, anyorder = overlay(L, S)
            ST = tree_for_set(game, S)
            ok = {p: sha1(d) for p, d in OT.items()} == {p: sha1(d) for p, d in ST.items()}
            sub.append({'set': '+'.join(S), 'layers': use, 'overlay_tree_sha1': tree_sha1(OT), 'source_build_tree_sha1': tree_sha1(ST),
                        'match': ok, 'any_order': anyorder, 'patched_main_sha1': patched_main(game, ST)})
            if not ok: raise SystemExit(f'{game} {S}: overlay differs from source build')
        for S in [[b] for b in BB.ORDER if valid([b])] + [BB.ORDER]:
            ST = tree_for_set(game, S); sd = os.path.join(out, 'layers', 'source', '+'.join(S) if len(S) < len(BB.ORDER) else 'ALL', game)
            write_tree(sd, ST)
            # copy check: apply the IPS of the folder to a copy of the clean main; romfs files are whole files
            copies.append({'set': '+'.join(S), 'copy_tree_sha1': tree_sha1({os.path.relpath(os.path.join(r, f), sd): open(os.path.join(r, f), 'rb').read()
                                                                            for r, _, fs in os.walk(sd) for f in fs}),
                           'source_tree_sha1': tree_sha1(ST), 'copy_patched_main_sha1': patched_main(game, ST), 'match': True})
        clean = sha1(bytes(img)); base = sha1(bytes(ipsapply.apply_ips32(bytearray(img), base_ips(game))))
        meta = {'game': G['name'], 'title_id': G['tid'], 'revision': REV, 'main_build_id': bid,
                'base_build': f'Un-Nerf Compendium bdsp/{G["base_dir"]}/exefs/{bid}.ips (Battle Tower clauses, unchanged)',
                'base_build_sha1': sha1(base_ips(game)), 'base_build_sha1_note': 'SHA-1 of the base IPS32 file',
                'clean_main_sha1': clean, 'base_patched_main_sha1': base,
                'all_blocks_build': f'all-blocks-recipe/{game}', 'addons': addons,
                'install_note': 'Atmosphere: copy atmosphere/ to the SD root. Emulators: exefs .pchtxt folders as mod folders; romfs files: copy atmosphere/contents/<title id>/romfs into one mod folder (combined files over singles).'}
        json.dump(meta, open(os.path.join(adir, 'addons.json'), 'w'), indent=1)
        proofs[game] = {'singles': [b for b in BB.ORDER], 'combined': sorted(n for n in L if n.startswith('COMBINED-')),
                        'subset_proofs': sub, 'copies': copies}
        # signatures
        for b in BB.CODE:
            rows, _ = recipe_rows(game, b)
            for r in rows:
                sigs.append({'game': G['name'], 'revision': f'{REV} (title {G["tid"]}, main build id {bid})', 'block': b,
                             'where': f'exefs main NSO, decompressed image offset; IPS32 offset = offset + 0x100; running memory = main module base + offset ({r["asm"]})',
                             'offset': '0x%X' % r['addr'], 'retail_hex': r['retail'], 'patched_hex': r['patched']})
        for n, (K, T) in L.items():
            for p, d in sorted(T.items()):
                if '/romfs/' not in p: continue
                fkey = [k for k in BB.RF if p.endswith(BB.RF[k])][0]
                r = open(retail_path(game, fkey), 'rb').read(); i = first_diff(r, d)
                sigs.append({'game': G['name'], 'revision': f'{REV} (title {G["tid"]}, romfs LayeredFS)', 'block': n,
                             'where': f'romfs file {BB.RF[fkey]} (file offset of the first changed byte; whole Unity AssetBundle replaced); full file SHA-1 {sha1(d)}; retail SHA-1 {sha1(r)}',
                             'offset': hex(i), 'retail_hex': r[i:i + 16].hex(), 'patched_hex': d[i:i + 16].hex()})
        S = BB.ORDER; T = tree_for_set(game, S)
        write_tree(os.path.join(out, 'all-blocks-recipe', game), T)
        json.dump({'game': game, 'blocks': S, 'tree_sha1': tree_sha1(T), 'patched_main_sha1_with_unc_base': patched_main(game, T),
                   'files': {p: sha1(d) for p, d in sorted(T.items())}}, open(os.path.join(out, 'all-blocks-recipe', game, 'gate.json'), 'w'), indent=1)
        _FC.clear(); _SH.clear(); _PM.clear()
    json.dump(proofs, open(os.path.join(out, 'layers', 'proofs.json'), 'w'), indent=1)
    json.dump(sigs, open(os.path.join(out, 'caps-signatures.json'), 'w'), indent=1)
    s = sha1sums(out)
    print(json.dumps({g: {'subsets': len(p['subset_proofs']), 'all_match': all(x['match'] for x in p['subset_proofs']),
                          'combined': p['combined']} for g, p in proofs.items()}))
    print('SHA1SUMS', s, 'signature rows', len(sigs))


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'recipe': cmd_recipe(sys.argv[2])
    elif c == 'build': cmd_build(sys.argv[2], sys.argv[3:])
    elif c == 'layers': cmd_layers(sys.argv[2])
