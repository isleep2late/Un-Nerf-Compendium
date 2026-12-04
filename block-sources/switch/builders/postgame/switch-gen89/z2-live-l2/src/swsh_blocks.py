# UNC Switch Gen 8 source: Sword / Shield 1.3.1 blocks REMATCH, FACILITY255, FACILITYHACKMONS.
# Each block is selected in ../build_q7.sh (one BLOCKS+= line per block, comment it out to drop it).
# ---------------------------------------------------------------- editable table (REMATCH)
LADDER = [100, 100, 150, 200, 250, 255]   # level by rematch round 1..6; round 7+ uses AFTER
AFTER = 255
N_TEAMS = 8                               # teams per leader taken from out/<game>.json (first N)
NO_LEVEL255_LEVEL = 100                   # every round without the LEVEL255 block
AI_FLAGS = 0x407                          # the Champion's own final-battle AI flags (strongest in the game)
# ----------------------------------------------------------------
import os, sys, json, struct, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
Q = os.path.dirname(HERE)
W = os.path.dirname(Q)
sys.path.insert(0, os.path.join(Q, 'tools'))
sys.path.insert(0, os.path.join(W, 'swsh-mod', 'tools'))
sys.path.insert(0, os.path.join(W, 'caps', 'tools'))
import swsh_msg as M
OUTJ = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/out'
TID = {'sword': '0100ABF008968000', 'shield': '01008DB008C2C000'}

TIERS = sorted(set(LADDER + [AFTER]))     # distinct levels -> trainer tiers
def round_tier(c):                         # c = won rematches so far (round c+1)
    lv = LADDER[c] if c < len(LADDER) else AFTER
    return TIERS.index(lv)
NT = len(TIERS)
TRAINER_BASE = 437                         # first id after the retail 0..436
RETAIL_IDS = {                             # the leader's own Champion Cup trainer ids (trname labels *_TN*)
    'milo': [258, 387, 289, 413], 'nessa': [259, 388], 'kabu': [260, 389], 'bea': [261, 390], 'allister': [262, 391],
    'opal': [263], 'gordie': [264, 392], 'melony': [265, 393], 'piers': [266, 394], 'raihan': [267, 395],
    'marnie': [268, 396], 'bede': [269, 397], 'hop': [252, 253, 254, 255, 256, 257, 381, 382, 383, 384, 385, 386],
    'champion': [249, 250, 251, 378, 379, 380]}
WORKS = [7873212203820778731, 7873213303332406942, 7873214402844035153, 7873206706262637676, 7873207805774265887,
         7874207261844120461, 7874206162332492250, 7874205062820864039, 7874203963309235828, 7874202863797607617,
         7874201764285979406, 7874200664774351195]          # WK_EV_05..WK_EV_16: per-leader won-rematch counters
W_LAST = 7874198465751094773                                   # WK_EV_18: trainer id of the battle in progress
MSG_ITEMGET = 844030868786481832                               # the tournament's own prize line (fun_9AB0)
TM_ITEM = lambda n: 327 + n if n <= 91 else {92: 618, 93: 619, 94: 620, 95: 690, 96: 691, 97: 692, 98: 693, 99: 694}[n]

def leaders(game):
    d = json.load(open(os.path.join(OUTJ, f'{game}.json')))
    return [l for l in d['leaders'] if l['key'] in RETAIL_IDS]

def new_id(k, t, j):
    return TRAINER_BASE + k * NT * N_TEAMS + t * N_TEAMS + j

def mon_bytes(m, level):
    b = bytearray(32)
    slot = m['ability_natural']['slot']
    b[0] = ((slot + 1) & 3) << 4
    b[1] = m['nature']['id']
    ev = m['evs']
    b[2:8] = bytes([ev['hp'], ev['atk'], ev['def'], ev['spa'], ev['spd'], ev['spe']])
    b[8] = 10
    struct.pack_into('<HHHH', b, 0xA, level, m['species']['id'], 0, (m['item'] or {}).get('id', 0))
    mv = [x['id'] for x in m['moves']] + [0] * 4
    struct.pack_into('<HHHH', b, 0x12, *mv[:4])
    iv = m['ivs']
    v = iv['hp'] | iv['atk'] << 5 | iv['def'] << 10 | iv['spe'] << 15 | iv['spa'] << 20 | iv['spd'] << 25
    struct.pack_into('<I', b, 0x1C, v)
    return bytes(b)

def rematch_files(game, ext, level255):
    out = {}
    ls = leaders(game)
    tr = os.path.join(ext, 'romfs', 'bin', 'trainer')
    names = {}
    for k, l in enumerate(ls):
        src = RETAIL_IDS[l['key']][0]
        d = bytearray(open(os.path.join(tr, 'trainer_data', f'trainer_data_{src:03d}.bin'), 'rb').read())
        d[3] = 6
        struct.pack_into('<I', d, 0xC, AI_FLAGS)
        for t, lv in enumerate(TIERS):
            level = lv if level255 else NO_LEVEL255_LEVEL
            for j in range(N_TEAMS):
                i = new_id(k, t, j)
                out[f'romfs/bin/trainer/trainer_data/trainer_data_{i:03d}.bin'] = bytes(d)
                party = l['teams'][j]['party']
                out[f'romfs/bin/trainer/trainer_poke/trainer_poke_{i:03d}.bin'] = b''.join(mon_bytes(m, level) for m in party)
                names[i] = src
    last = TRAINER_BASE + len(ls) * NT * N_TEAMS
    mdir = os.path.join(ext, 'romfs', 'bin', 'message')
    for lang in sorted(os.listdir(mdir)):
        dat = os.path.join(mdir, lang, 'common', 'trname.dat')
        if not os.path.exists(dat):
            continue
        m = M.read_dat(open(dat, 'rb').read())
        rows = list(m['rows'])
        tbl = M.read_tbl(open(dat[:-4] + '.tbl', 'rb').read())
        maxlab = tbl[-1]
        assert maxlab[1] == 'msg_trname_max' and len(tbl) == len(rows) + 1
        labels = tbl[:-1]
        for i in range(TRAINER_BASE, last):
            row = rows[names[i]]
            if i < len(rows):
                rows[i] = row
            else:
                rows.append(row)
                lab = 'TRNAME_IS2L_RM_%03d' % i
                labels.append((M.fnv1a64(lab), lab))
        labels.append(maxlab)
        out[f'romfs/bin/message/{lang}/common/trname.dat'] = M.write_dat(m, rows)
        out[f'romfs/bin/message/{lang}/common/trname.tbl'] = M.write_tbl(labels)
    out['romfs/bin/script/amx/tournament.amx'] = tournament_amx(game, ext, ls)
    return out

def tournament_amx(game, ext, ls):
    from swshamx import Amx
    amx = Amx(os.path.join(ext, 'romfs', 'bin', 'script', 'amx', 'tournament.amx'))
    calls_c9e8 = [0xAF70, 0xC6E8, 0xD8E8, 0xF858]
    for a in calls_c9e8:
        amx.expect(a, 'OP_CALL')
        assert a + amx.cell(a + 8) == 0xC9E8
    amx.expect(0xFC50, 'OP_CALL'); assert 0xFC50 + amx.cell(0xFC58) == 0x2A58
    amx.expect(0x10500, 'OP_CALL'); assert 0x10500 + amx.cell(0x10508) == 0x2918
    amx.expect(0xECB0, 'OP_CALL'); assert 0xECB0 + amx.cell(0xECB8) == 0x9AB0
    p = 'rm'
    body = f"""
{p}_c9e8:
 proc
 push_p_s 24
 push_p_c 8
 call @0xC9E8
 push_pri
 push_p_c 8
 call @{p}_map
 retn
{p}_map:
 proc
"""
    for k, l in enumerate(ls):
        for r in RETAIL_IDS[l['key']]:
            body += f" load_p_s_pri 24\n eq_p_c_pri {r}\n jnz @{p}_hit{k}\n"
    body += " load_p_s_pri 24\n retn\n"
    for k, l in enumerate(ls):
        body += f"""{p}_hit{k}:
 push_c {WORKS[k]}
 sysreq_n WorkGet 8
"""
        # pri = won rematches; pick the tier
        for c in range(len(LADDER)):
            body += f" const_p_alt {c + 1}\n jsless @{p}_t{k}_{round_tier(c)}\n"
        body += f" jump @{p}_t{k}_{round_tier(len(LADDER))}\n"
        for t in range(NT):
            body += f"""{p}_t{k}_{t}:
 push_p_c {N_TEAMS}
 sysreq_n GetPublicRand 8
 add_p_c {new_id(k, t, 0)}
 retn
"""
    body += f"""
{p}_battle:
 proc
 push_p_s 24
 push_c {W_LAST}
 sysreq_n WorkSet 16
 push_p_s 32
 push_p_s 24
 push_p_c 16
 call @0x2A58
 retn
{p}_result:
 proc
 stack_p -8
 push_p_c 0
 call @0x2918
 stor_p_s_pri -8
 jnz @{p}_done
 push_c {W_LAST}
 sysreq_n WorkGet 8
"""
    base = TRAINER_BASE
    body += f" const_p_alt {base}\n jsless @{p}_done\n"
    for k, l in enumerate(ls):
        body += f" const_p_alt {new_id(k + 1, 0, 0)}\n jsless @{p}_won{k}\n"
    body += f" jump @{p}_done\n"
    for k, l in enumerate(ls):
        tm = (l.get('reward') or {}).get('tm')
        body += f"""{p}_won{k}:
 push_c {WORKS[k]}
 sysreq_n WorkGet 8
 const_p_alt {len(LADDER)}
 jsgeq @{p}_give{k}
 push_p_c 1
 push_c {WORKS[k]}
 sysreq_n WorkAdd 16
{p}_give{k}:
"""
        if tm:
            body += f""" push_p_c 6
 push_p_c 4
 push_p_c 2
 push_p_c 0
 push_p_c 9
 push_p_c 1
 push_p_c {TM_ITEM(tm)}
 push_c {MSG_ITEMGET}
 push_p_c 64
 call @0x9AB0
"""
        body += f" jump @{p}_done\n"
    body += f"""{p}_done:
 push_p_c 0
 push_c {W_LAST}
 sysreq_n WorkSet 16
 load_p_s_pri -8
 stack_p 8
 retn
"""
    amx.append(body)
    for a in calls_c9e8:
        amx.retarget(a, f'{p}_c9e8')
    amx.retarget(0xFC50, f'{p}_battle')
    amx.retarget(0x10500, f'{p}_result')
    blob = amx.build()
    tmp = os.path.join(os.environ.get('TMPDIR', '/tmp'), f'q7-{game}-tournament.amx')
    amx.write(tmp)
    return open(tmp, 'rb').read()

def facility_pool(game):
    return json.load(open(os.path.join(OUTJ, f'{game}.facility.json')))

def tower_poke_json(game, ext, tool):
    import subprocess, tempfile
    src = os.path.join(ext, 'romfs', 'bin', 'field', 'param', 'battle_tower', 'battle_tower_poke_table.bin')
    tj = os.path.join(os.environ.get('TMPDIR', '/tmp'), f'q7-{game}-tower.json')
    subprocess.run([tool, 'dump', 'swsh-tower-poke', src, tj], check=True)
    return tj

def facility_files(game, ext, tool, hackmons):
    import subprocess
    out = {}
    if not hackmons:
        return out
    tj = tower_poke_json(game, ext, tool)
    a = json.load(open(tj))
    pool = facility_pool(game)['pool']
    for i, e in enumerate(a['Table']):
        m = pool[i % len(pool)]
        e['Species'] = m['species']['id']; e['Form'] = 0
        e['HeldItem'] = (m['item'] or {}).get('id', 0)
        e['Nature'] = m['nature']['id']
        for s, k in (('HP', 'hp'), ('ATK', 'atk'), ('DEF', 'def'), ('SPA', 'spa'), ('SPD', 'spd'), ('SPE', 'spe')):
            e['IV' + s] = m['ivs'][k]
        mv = [x['id'] for x in m['moves']] + [0] * 4
        e['Move0'], e['Move1'], e['Move2'], e['Move3'] = mv[:4]
    nj = tj + '.new.json'; nb = tj + '.new.bin'
    json.dump(a, open(nj, 'w'))
    subprocess.run([tool, 'build', 'swsh-tower-poke', nj, nb], check=True, stdout=subprocess.DEVNULL)
    out['romfs/bin/field/param/battle_tower/battle_tower_poke_table.bin'] = open(nb, 'rb').read()
    return out

# FACILITY255 (ExeFS): the tower set builder writes the opponent's level as a constant 50
# (Sword 1.3.1 0xE48CE8: mov w8,#0x32 ; strh w8,[x2,#0x2e]); this block makes it 255.
F255_SITES = {'sword': [(0xE48CE8, 'mov w8, #0x32', '48068052', 'mov w8, #0xff', 'e81f8052')]}

def f255_rows(game, img, segs, simg=None, ssegs=None):
    import reloc
    rows = []
    for a, ra, rh, pa, ph in F255_SITES['sword']:
        na = a if game == 'sword' else reloc.find(simg, ssegs[0][1], img, segs[0][1], a)
        assert isinstance(na, int), na
        assert bytes(img[na:na + 4]).hex() == rh, (game, hex(na))
        rows.append({'addr': hex(na), 'asm': pa + ' (battle tower opponent level, retail ' + ra + ')', 'retail': rh, 'patched': ph})
    return rows
