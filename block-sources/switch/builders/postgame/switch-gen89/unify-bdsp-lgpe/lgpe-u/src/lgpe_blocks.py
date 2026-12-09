# UNC Switch Let's Go Pikachu / Eevee 1.0.2 source: blocks REMATCH and GIFTSBOTH (LEVEL255 is lgpe_level255.py).
# UNTESTED DRAFT (is2l quant8 R8d). Each block is selected in ../build_q8.sh (one BLOCKS+= line per block).
# Let's Go has Awakening Values, not EVs: there is no EVTOTAL block. It has no battle facility: no FACILITY255 /
# FACILITYHACKMONS. Every script site below is found by content (trainer-id constants, native names, flag/object
# hashes), never by a fixed script index or address.
# ---------------------------------------------------------------- editable table (REMATCH)
LADDER = [100, 100, 150, 200, 250, 255]   # level by rematch round 1..6; round 7+ uses AFTER
AFTER = 255
N_TEAMS = 8                               # teams per leader taken from rematch/out/<game>.json (first N)
NO_LEVEL255_LEVEL = 100                   # every round without the LEVEL255 block
AI_FLAGS = 0x67                           # the Champion rival's own AI flags (strongest the game uses)
TRAINER_BASE = 602                        # first id after the retail 0..601
# retail post-game rematch trainer ids per generator leader key (trname / trainer_id_hash_table):
RETAIL_IDS = {'brock': [420], 'misty': [421], 'erika': [422], 'lt_surge': [423], 'sabrina': [424], 'koga': [425],
              'blaine': [426], 'giovanni': [427],            # Viridian Gym rematch: Blue (TRID_GREEN_02) holds the gym
              'lorelei': [414], 'bruno': [415], 'agatha': [416], 'lance': [417],
              'champion': [418, 419]}                        # TRID_PRIVAL_09 / TRID_ERIVAL_09 (the rival, Champion rematch)
# TM each leader gives at the first gym win (read from the gym scripts' ItemAdd / give calls)
REWARD_ITEM = {'brock': 328, 'misty': 356, 'lt_surge': 363, 'erika': 380, 'koga': 354, 'sabrina': 360,
               'blaine': 373, 'giovanni': 368}
# won-rematch counters, 4 bits per leader, packed into two event works no script uses
COUNTER_WORKS = ['WK_EV_SUB_044', 'WK_EV_18']
# ---------------------------------------------------------------- editable table (GIFTSBOTH)
FOSSILS = {101: 'FV_R04_D0103_KAINOKASEKI', 102: 'FV_R04_D0103_KOURANOKASEKI'}   # Helix, Dome: their object vanish flags
FOSSIL_SECOND_FLAG = 'FE_SUB_85_CLEAR'    # set once the second fossil has been put back (no script uses it)
DOJO_GIFTS = (0xb4dfcfceacd06da9, 0xa98a6ef977519f03)   # add_poke.bin: Hitmonlee, Hitmonchan
DOJO_NEVER_FLAG = 'FE_SUB_84_CLEAR'       # never set: the ball scripts test it instead of "dojo gift taken"
# ----------------------------------------------------------------
import os, sys, json, struct, subprocess, tempfile, re, shutil, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); Q = os.path.dirname(HERE); W = os.path.dirname(Q)
sys.path.insert(0, os.path.join(W, 'q7blocks', 'tools')); sys.path.insert(0, os.path.join(W, 'swsh-mod', 'tools'))
sys.path.insert(0, os.path.join(W, 'tools', 'src', 'swsh-pawn-decomp'))
import swsh_msg as M
from swshamx import Amx
GYMDATA = os.environ.get('GYMDATA', os.path.normpath(os.path.join(HERE, *(['..'] * 7), 'shared', 'gymteams', 'data')))
GYM_FIRST = {'brock': [5], 'misty': [9], 'lt_surge': [15], 'erika': [18], 'sabrina': [35], 'koga': [36], 'blaine': [37],
             'giovanni': [38], 'lorelei': [41], 'bruno': [42], 'agatha': [43], 'lance': [44], 'champion': [45, 46]}
GYM_LEVEL = 255
FACILITY_PREFIX = 'TRID_MASTER_'
FACILITY_COUNT = 146
FACILITY_LEVEL = 255
FACILITY_AV = 200
NXTOOL = os.path.join(W, 'tools', 'nxtool.sh')
TIERS = sorted(set(LADDER + [AFTER])); NT = len(TIERS)
def round_tier(c):
    return TIERS.index(LADDER[c] if c < len(LADDER) else AFTER)
def s64(h): return h - (1 << 64) if h >> 63 else h
def H(name): return s64(M.fnv1a64(name))
JSON = {'lgp': 'letsgopikachu', 'lge': 'letsgoeevee'}

def leaders(game):
    d = json.load(open(os.path.join(GYMDATA, JSON[game], 'ladder.json')))
    ls = [l for l in d['leaders'] if l['key'] in RETAIL_IDS]
    assert len(ls) == len(RETAIL_IDS), [l['key'] for l in d['leaders']]
    return ls
def ladder_team(t, j):
    return min(0 if t == 0 and j == 0 else 1 if t == 0 else t + 1, len(LADDER) - 1)
def round_slot(c):
    c = min(c, len(LADDER))
    return (round_tier(c), 1 if c == 1 else 0) if c < len(LADDER) else (round_tier(c), 0)
def new_id(k, t, j): return TRAINER_BASE + k * NT * N_TEAMS + t * N_TEAMS + j
def counter_loc(k): return COUNTER_WORKS[k // 7], 4 * (k % 7)

def mon_bytes(m, level):
    b = bytearray(0x28)
    b[1] = m['nature']['id']
    av = m['avs']; b[8:14] = bytes([av['hp'], av['atk'], av['def'], av['spa'], av['spd'], av['spe']])
    iv = m['ivs']
    v = iv['hp'] | iv['atk'] << 5 | iv['def'] << 10 | iv['spe'] << 15 | iv['spa'] << 20 | iv['spd'] << 25
    struct.pack_into('<I', b, 0x10, v)
    struct.pack_into('<HHHH', b, 0x16, level, m['species']['id'], 0, (m['item'] or {}).get('id', 0))
    mv = [x['id'] for x in m['moves']] + [0] * 4
    struct.pack_into('<HHHH', b, 0x20, *mv[:4])
    return bytes(b)

# ---------------------------------------------------------------- REMATCH data files
def rematch_data(game, romfs, hack_romfs, level255):
    """romfs: retail romfs root; hack_romfs: the hack's romfs root or None (its trainer_data wins for copied headers)."""
    out = {}
    ls = leaders(game)
    tr = os.path.join(romfs, 'bin', 'trainer')
    src_of = {}
    for k, l in enumerate(ls):
        src = RETAIL_IDS[l['key']][0]
        p = os.path.join(tr, 'trainer_data', f'trainer_data_{src:03d}.bin')
        if hack_romfs and os.path.exists(os.path.join(hack_romfs, 'bin', 'trainer', 'trainer_data', f'trainer_data_{src:03d}.bin')):
            p = os.path.join(hack_romfs, 'bin', 'trainer', 'trainer_data', f'trainer_data_{src:03d}.bin')
        d = bytearray(open(p, 'rb').read())
        d[3] = 6; struct.pack_into('<I', d, 0xC, AI_FLAGS); struct.pack_into('<HB', d, 0x14, 0, 0)
        for t, lv in enumerate(TIERS):
            level = lv if level255 else NO_LEVEL255_LEVEL
            for j in range(N_TEAMS):
                i = new_id(k, t, j); src_of[i] = src
                out[f'romfs/bin/trainer/trainer_data/trainer_data_{i:03d}.bin'] = bytes(d)
                out[f'romfs/bin/trainer/trainer_poke/trainer_poke_{i:03d}.bin'] = b''.join(mon_bytes(m, level) for m in l['teams'][ladder_team(t, j)]['party'])
                for sub in ('trainer/trainer_msg', 'trainer_msg'):
                    sp = os.path.join(romfs, 'bin', sub, f'trmsg_{src:03d}.bin')
                    if os.path.exists(sp):
                        out[f'romfs/bin/{sub}/trmsg_{i:03d}.bin'] = open(sp, 'rb').read()
    last = TRAINER_BASE + len(ls) * NT * N_TEAMS
    tbl = M.read_tbl(open(os.path.join(tr, 'trainer_id_hash_table.tbl'), 'rb').read())
    assert len(tbl) == TRAINER_BASE
    for i in range(TRAINER_BASE, last):
        n = 'TRID_IS2L_RM_%04d' % i; tbl.append((M.fnv1a64(n), n))
    out['romfs/bin/trainer/trainer_id_hash_table.tbl'] = M.write_tbl(tbl)
    mdir = os.path.join(romfs, 'bin', 'message')
    for lang in sorted(os.listdir(mdir)):
        dat = os.path.join(mdir, lang, 'common', 'trname.dat')
        if not os.path.exists(dat): continue
        m = M.read_dat(open(dat, 'rb').read()); rows = list(m['rows'])
        labels = M.read_tbl(open(dat[:-4] + '.tbl', 'rb').read())
        maxlab = labels[-1]; assert maxlab[1] == 'msg_trname_max' and len(labels) == len(rows) + 1
        labels = labels[:-1]
        for i in range(TRAINER_BASE, last):
            row = rows[src_of[i]]
            if i < len(rows): rows[i] = row
            else:
                rows.append(row); lab = 'trname_%d' % i; labels.append((M.fnv1a64(lab), lab))
        labels.append(maxlab)
        out[f'romfs/bin/message/{lang}/common/trname.dat'] = M.write_dat(m, rows)
        out[f'romfs/bin/message/{lang}/common/trname.tbl'] = M.write_tbl(labels)
    return out

# ---------------------------------------------------------------- AMX helpers
LINE = re.compile(r'^(OP_\w+)\s*(.*?)\s*//\s*([0-9A-F]+)$')
def disasm(path):
    path = os.path.abspath(path)
    cwd = os.getcwd(); os.chdir(os.path.join(W, 'tools', 'src', 'swsh-pawn-decomp'))
    try:
        from pawn_script import PawnDisassembler
        d = PawnDisassembler(path); text = d.disasm()
    finally:
        os.chdir(cwd)
    ins = []; fn = None; fstart = {}
    for l in text.splitlines():
        if re.match(r'^fun_[0-9A-F]+$', l): fn = int(l[4:], 16); fstart[fn] = []; continue
        m = LINE.match(l)
        if m: ins.append((int(m.group(3), 16), m.group(1), m.group(2), fn))
    return ins
def calls_to(ins, target):
    return [a for a, op, arg, f in ins if op == 'OP_CALL' and arg == f'fun_{target:04X}']

def rematch_amx(amx_path, game, ls):
    """Return patched bytes for a script that battles a retail rematch trainer, else None."""
    ins = disasm(amx_path)
    ids = {r: k for k, l in enumerate(ls) for r in RETAIL_IDS[l['key']]}
    pushed = {int(arg) for a, op, arg, f in ins if op == 'OP_PUSH_P_C' and arg.lstrip('-').isdigit()}
    if not (pushed & set(ids)): return None
    helpers = sorted({f for a, op, arg, f in ins if op == 'OP_SYSREQ_N' and arg.startswith('CallTrainerBattleCore,')})
    if not helpers: return None
    amx = Amx(amx_path)
    for h in helpers:
        sites = calls_to(ins, h)
        nb = set()
        for s in sites:
            prev = [x for x in ins if x[0] < s][-1]
            assert prev[1] == 'OP_PUSH_P_C', (amx_path, hex(s), prev)
            nb.add(int(prev[2]))
        assert len(nb) == 1, (amx_path, h, nb)
        nargs = nb.pop() // 8
        p = f'rm{h:x}'
        body = f'{p}:\n proc\n stack_p -48\n'
        for r, k in sorted(ids.items()):
            body += f' load_p_s_pri 24\n eq_p_c_pri {r}\n jnz @{p}_hit{k}\n'
        body += f' jump @{p}_fwd\n'
        for k in sorted(set(ids.values())):
            w, sh = counter_loc(k)
            body += f'{p}_hit{k}:\n push_c {H(w)}\n sysreq_n WorkGet 8\n shr_p_c_pri {sh}\n const_p_alt 15\n and\n'
            for c in range(len(LADDER)):
                body += f' const_p_alt {c + 1}\n jsless @{p}_r{k}_{c}\n'
            body += f' jump @{p}_r{k}_{len(LADDER)}\n'
            for c in range(len(LADDER) + 1):
                t, j = round_slot(c)
                body += f'{p}_r{k}_{c}:\n const_pri {new_id(k, t, j)}\n stor_p_s_pri 24\n'
                body += f' push_p_c {k}\n pop_alt\n stor_p_s_alt -16\n jump @{p}_battle\n'
        # forward unchanged (not a rematch id)
        body += f'{p}_fwd:\n'
        for i in range(nargs - 1, -1, -1): body += f' push_p_s {24 + 8 * i}\n'
        body += f' push_p_c {8 * nargs}\n call @0x{h:X}\n stack_p 48\n retn\n'
        # rematch battle, then count a win and give the TM again
        body += f'{p}_battle:\n'
        for i in range(nargs - 1, -1, -1): body += f' push_p_s {24 + 8 * i}\n'
        body += f' push_p_c {8 * nargs}\n call @0x{h:X}\n stor_p_s_pri -24\n'
        body += f' zero_pri\n addr_alt -48\n fill 24\n push_p_adr -48\n sysreq_n GetTrainerBattleResult_ 8\n load_p_s_pri -48\n eq_p_c_pri 1\n jzer @{p}_out\n'
        for k in sorted(set(ids.values())):
            body += f' load_p_s_pri -16\n eq_p_c_pri {k}\n jnz @{p}_won{k}\n'
        body += f' jump @{p}_out\n'
        for k in sorted(set(ids.values())):
            w, sh = counter_loc(k); key = ls[k]['key']
            mask = ~(15 << sh) & 0xFFFFFFFF
            body += (f'{p}_won{k}:\n push_c {H(w)}\n sysreq_n WorkGet 8\n stor_p_s_pri -8\n shr_p_c_pri {sh}\n const_p_alt 15\n and\n'
                     f' const_p_alt {len(LADDER)}\n jsgeq @{p}_cap{k}\n add_p_c 1\n{p}_cap{k}:\n shl_p_c_pri {sh}\n stor_p_s_pri -32\n'
                     f' load_p_s_pri -8\n const_alt {mask}\n and\n load_p_s_alt -32\n or\n push_pri\n push_c {H(w)}\n sysreq_n WorkSet 16\n')
            item = REWARD_ITEM.get(key)
            if item:
                body += (f' push_p_c 1\n push_p_c {item}\n sysreq_n ItemAddCheck 16\n jzer @{p}_out\n'
                         f' push_p_c 1\n push_p_c {item}\n sysreq_n ItemAdd 16\n')
            body += f' jump @{p}_out\n'
        body += f'{p}_out:\n load_p_s_pri -24\n stack_p 48\n retn\n'
        amx.append(body)
        for s in sites: amx.retarget(s, p)
    return amx

def gifts_amx(amx_path, amx=None):
    """GIFTSBOTH: both Mt. Moon fossils and both Fighting Dojo Pokemon. Returns the Amx (patched) or None."""
    ins = disasm(amx_path)
    amx = amx or Amx(amx_path)
    hit = False
    # fossils: the function that ends with ItemAdd(arg) after deleting both fossil objects
    for a, op, arg, f in ins:
        if op == 'OP_SYSREQ_N' and arg.startswith('ItemAdd,'):
            body = [x for x in ins if x[3] == f]
            dels = [x for x in body if x[1] == 'OP_CALL']
            if len(body) < 20 and len(dels) == 2 and any(x[1] == 'OP_PUSH_P_S' and x[2] == '24' for x in body):
                callers = calls_to(ins, f)
                pushes = [[x for x in ins if x[0] < c][-1] for c in callers]
                if callers and any(p[1] == 'OP_PUSH_P_C' and p[2] == '8' for p in pushes):
                    two = [[x for x in ins if x[0] < c][-2] for c in callers]
                    if any(t[1] == 'OP_PUSH_P_C' and int(t[2]) in FOSSILS for t in two if t[2].lstrip('-').isdigit()):
                        p = f'gb{f:x}'
                        F2 = H(FOSSIL_SECOND_FLAG)
                        amx.append(f'''{p}:
 proc
 push_p_s 24
 push_p_c 8
 call @0x{f:X}
 push_c {F2}
 sysreq_n FlagGet 8
 jnz @{p}_done
 push_c {F2}
 sysreq_n FlagSet 8
 load_p_s_pri 24
 eq_p_c_pri 101
 jzer @{p}_dome
 push_c {H(FOSSILS[102])}
 sysreq_n FlagReset 8
 jump @{p}_done
{p}_dome:
 push_c {H(FOSSILS[101])}
 sysreq_n FlagReset 8
{p}_done:
 zero_pri
 retn
''')
                        for c in callers: amx.retarget(c, p)
                        hit = 'fossil'
    # dojo: the two ball functions start with FlagGet(<gift taken>) and contain PokePartyAddMember(<gift>)
    gifts = {s64(g) for g in DOJO_GIFTS}
    addf = set()
    for i, (a, op, arg, f) in enumerate(ins):
        if op == 'OP_SYSREQ_N' and arg.startswith('PokePartyAddMember,') and ins[i - 1][1] == 'OP_PUSH_C' and int(ins[i - 1][2]) in gifts:
            addf.add(int(ins[i - 1][2]))
    if addf == gifts:
        starts = []
        for a, op, arg, f in ins:
            if op == 'OP_PUSH_C' and ins[[x[0] for x in ins].index(a) + 1][1] == 'OP_SYSREQ_N' and \
               ins[[x[0] for x in ins].index(a) + 1][2].startswith('FlagGet,') and a - f <= 8:
                starts.append((a, int(arg)))
        flags = {v for _, v in starts}
        # the gift-taken flag is the one FlagSet right after each PokePartyAddMember
        setf = set()
        for i, (a, op, arg, f) in enumerate(ins):
            if op == 'OP_SYSREQ_N' and arg.startswith('FlagSet,') and any(ins[j][1] == 'OP_SYSREQ_N' and ins[j][2].startswith('PokePartyAddMember,') for j in range(max(0, i - 12), i)):
                setf.add(int(ins[i - 1][2]))
        assert len(setf) == 1, setf
        G = setf.pop()
        sites = [a for a, v in starts if v == G]
        # keep the dojo master's own check; only the two ball functions (the ones that add a gift) are changed
        ballfns = {f for a, op, arg, f in ins if op == 'OP_SYSREQ_N' and arg.startswith('PokePartyAddMember,')}
        sites = [a for a in sites if [x for x in ins if x[0] == a][0][3] in ballfns]
        assert len(sites) == 2, sites
        for a in sites:
            amx.expect(a, 'OP_PUSH_C', G)
            struct.pack_into('<q', amx.code, a + 8, H(DOJO_NEVER_FLAG))
        hit = (hit + '+dojo') if hit else 'dojo'
    return amx if hit else None

# ---------------------------------------------------------------- script archive
def script_pak(game, romfs, blocks, work):
    pak = os.path.join(romfs, 'bin', 'archive', 'script_amx.gfpak')
    ud = os.path.join(work, 'amx'); os.makedirs(ud)
    subprocess.run([NXTOOL, 'gfpak-unpack', pak, ud], check=True, capture_output=True)
    ls = leaders(game)
    changed = {}
    for fn in sorted(os.listdir(ud)):
        if not fn.endswith('.bin'): continue
        p = os.path.join(ud, fn); amx = None
        if 'REMATCH' in blocks: amx = rematch_amx(p, game, ls)
        if 'GIFTSBOTH' in blocks:
            g = gifts_amx(p, amx)
            amx = g or amx
        if amx is not None:
            tmp = os.path.join(work, 'new-' + fn); amx.write(tmp); changed[fn] = tmp
    if not changed: return None, {}
    for fn, tmp in changed.items(): shutil.copyfile(tmp, os.path.join(ud, fn))
    outp = os.path.join(work, 'script_amx.gfpak')
    subprocess.run([NXTOOL, 'gfpak-repack', pak, ud, outp], check=True, capture_output=True)
    return open(outp, 'rb').read(), {fn: hashlib.sha1(open(t, 'rb').read()).hexdigest() for fn, t in changed.items()}

def gym_data(game, romfs, hack_romfs, level255):
    out = {}
    G = {l['key']: l for l in json.load(open(os.path.join(GYMDATA, JSON[game], 'gym.json')))['leaders']}
    lv = GYM_LEVEL if level255 else NO_LEVEL255_LEVEL
    for key, ids in GYM_FIRST.items():
        party = G[key]['team']; assert len(party) == 6
        for i in ids:
            p = os.path.join(romfs, 'bin', 'trainer', 'trainer_data', f'trainer_data_{i:03d}.bin')
            if hack_romfs and os.path.exists(os.path.join(hack_romfs, 'bin', 'trainer', 'trainer_data', f'trainer_data_{i:03d}.bin')):
                p = os.path.join(hack_romfs, 'bin', 'trainer', 'trainer_data', f'trainer_data_{i:03d}.bin')
            d = bytearray(open(p, 'rb').read()); d[3] = 6
            out[f'romfs/bin/trainer/trainer_data/trainer_data_{i:03d}.bin'] = bytes(d)
            out[f'romfs/bin/trainer/trainer_poke/trainer_poke_{i:03d}.bin'] = b''.join(mon_bytes(m, lv) for m in party)
    return out

def facility_data(game, romfs, hack_romfs, level255, taken):
    out = {}
    tr = os.path.join(romfs, 'bin', 'trainer')
    tbl = M.read_tbl(open(os.path.join(tr, 'trainer_id_hash_table.tbl'), 'rb').read())
    lv = FACILITY_LEVEL if level255 else NO_LEVEL255_LEVEL
    for i, (h, name) in enumerate(tbl):
        if not name.startswith(FACILITY_PREFIX): continue
        rel = f'romfs/bin/trainer/trainer_poke/trainer_poke_{i:03d}.bin'
        assert rel not in taken, rel
        p = os.path.join(tr, 'trainer_poke', f'trainer_poke_{i:03d}.bin')
        hp = os.path.join(hack_romfs, 'bin', 'trainer', 'trainer_poke', f'trainer_poke_{i:03d}.bin') if hack_romfs else None
        if hp and os.path.exists(hp): p = hp
        d = bytearray(open(p, 'rb').read()); assert d and len(d) % 0x28 == 0
        for k in range(0, len(d), 0x28):
            d[k + 8:k + 14] = bytes([FACILITY_AV] * 6)
            struct.pack_into('<I', d, k + 0x10, sum(31 << (5 * n) for n in range(6)))
            struct.pack_into('<H', d, k + 0x16, lv)
        out[rel] = bytes(d)
    assert len(out) == FACILITY_COUNT, len(out)
    return out

def build_romfs(game, romfs, hack_romfs, blocks):
    """All RomFS files the selected blocks write (paths relative to the title folder)."""
    out = {}; info = {}
    if 'GYMTEAMS' in blocks:
        out.update(gym_data(game, romfs, hack_romfs, 'LEVEL255' in blocks))
    if 'REMATCH' in blocks:
        out.update(rematch_data(game, romfs, hack_romfs, 'LEVEL255' in blocks))
    if 'FACILITY255' in blocks:
        out.update(facility_data(game, romfs, hack_romfs, 'LEVEL255' in blocks, out))
    if 'REMATCH' in blocks or 'GIFTSBOTH' in blocks:
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as w:
            pak, info = script_pak(game, romfs, blocks, w)
        if pak: out['romfs/bin/archive/script_amx.gfpak'] = pak
    return out, info
