#!/usr/bin/env python3
"""Un-Nerf round 7 blocks (lane E2 revision) for Pokemon Diamond, Pearl, Platinum, HeartGold and SoulSilver (USA). UNTESTED DRAFT.

One line per block below; comment a line out (#) to leave that block out, then run
    python3 blocks7_gen4.py <newest Un-Nerf post-game ROM> --out <new ROM>
LEVEL255 and EVTOTAL are round 6's blocks (../caps-gen4/caps_gen4.py, imported unchanged).
The ladder and the team count sit in the table right under BLOCKS.
"""
import argparse, hashlib, json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R7 = os.path.join(HERE, '..', '..', 'blocks7-gen4')
sys.path.insert(0, os.path.join(R7, 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'caps-gen4'))
sys.path.insert(0, HERE)
from g4lib import *          # noqa
import caps_gen4 as C6       # round 6 LEVEL255 / EVTOTAL
import e2gen4 as E2          # lane E2: FACILITY255 mode check, FACILITYHACKMONS EV split, ITCM cave

BLOCKS = [
    "LEVEL255",
    "EVTOTAL",
    "REMATCH",
    "FACILITY255",
    "FACILITYHACKMONS",
]

# ---- REMATCH table (edit here) -------------------------------------------------------------
LADDER = [100, 100, 150, 200, 250, 255]   # level by won rematches 0,1,2,3,4,5; 6 and more use the last value
N_TEAMS = 6
PICK = "LADDER"
REMATCH_PROMPT = "Do you want a rematch?\nI have a brand new team!"
# --------------------------------------------------------------------------------------------

REMATCH_JSON = os.path.join(HERE, '..', '..', '..', 'rematch', 'out')
LADDER_JSON = os.path.join(HERE, '..', '..', '..', '..', '..', 'shared', 'gymteams', 'data')
GAMES = {
    'ADAE': ('DP', 'diamond', 'Diamond', 5), 'APAE': ('DP', 'pearl', 'Pearl', 5),
    'CPUE': ('PT', 'platinum', 'Platinum', 1),
    'IPKE': ('HG', 'heartgold', 'HeartGold', 0), 'IPGE': ('HG', 'soulsilver', 'SoulSilver', 0),
}
DPPT_OP = dict(end=0x02, cmp=0x11, std=0x14, goto=0x16, goto_if=0x1C, checkflag=0x20, addvar=0x26, setvar=0x28,
               msgbank=0x1FB, close=0x34, yesno=0x3E, lockall=0x60, releaseall=0x61, faceplayer=0x68, canfit=0x7D,
               battle=0xE5, blackout=0xEB, won=0xEC, random=0x1B7)
HG_OP = dict(end=0x02, cmp=0x11, std=0x14, goto=0x16, goto_if=0x1C, checkflag=0x20, addvar=0x27, setvar=0x29,
             msgbank=0x1B8, close=0x35, yesno=0x3F, lockall=0x60, releaseall=0x61, faceplayer=0x68, canfit=0x7F,
             battle=0xD5, blackout=0xDB, won=0xDC, random=0x17C)
ENG = {
    'DP': dict(op=DPPT_OP, give=2044, bagfull=2017, msg='msgdata/msg.narc', scr='fielddata/script/scr_seq_release.narc',
               trdata='poketool/trainer/trdata.narc', trpoke='poketool/trainer/trpoke.narc',
               trtbl='poketool/trmsg/trtbl.narc', trtblofs='poketool/trmsg/trtblofs.narc',
               names_bank=559, trmsg_bank=558, mon='dp', bt='battle/b_tower/btdpm.narc',
               # saved vars free in DP scripts and code (Platinum's unused list, checked against every DP script)
               vars=[0x406C, 0x406D, 0x406E, 0x406F, 0x408F, 0x40A2, 0x40AF, 0x40B0, 0x40B3, 0x40C0, 0x40C9, 0x40D2,
                     0x40EA, 0x40EB, 0x40EC, 0x40EE, 0x40FA, 0x4109, 0x411C],
               leaders=dict(roark=246, gardenia=315, maylene=317, crasher_wake=316, fantina=318, byron=250, candice=319,
                            volkner=320, aaron=261, bertha=262, flint=263, lucian=264, champion=267)),
    'PT': dict(op=DPPT_OP, give=2044, bagfull=2017, msg='msgdata/pl_msg.narc', scr='fielddata/script/scr_seq.narc',
               trdata='poketool/trainer/trdata.narc', trpoke='poketool/trainer/trpoke.narc',
               trtbl='poketool/trmsg/trtbl.narc', trtblofs='poketool/trmsg/trtblofs.narc',
               names_bank=618, trmsg_bank=617, mon='pt', bt='battle/b_pl_tower/pl_btdpm.narc',
               vars=[0x406C, 0x406D, 0x406E, 0x406F, 0x408F, 0x40A2, 0x40AF, 0x40B0, 0x40B3, 0x40C0, 0x40C9, 0x40D2,
                     0x40EA, 0x40EB, 0x40EC, 0x40EE, 0x40FA, 0x4109, 0x411C],
               leaders=dict(roark=246, gardenia=315, maylene=317, crasher_wake=316, fantina=318, byron=250, candice=319,
                            volkner=320, aaron=261, bertha=262, flint=263, lucian=264, champion=267)),
    'HG': dict(op=HG_OP, give=2033, bagfull=2009, msg='a/0/2/7', scr='a/0/1/2', trdata='a/0/5/5', trpoke='a/0/5/6',
               trtbl='a/0/5/7', trtblofs='a/1/3/1', names_bank=729, trmsg_bank=728, mon='hg', bt='a/2/0/3',
               vars=None,   # filled from HG_VARS below
               leaders=dict(falkner=20, bugsy=21, whitney=30, morty=31, pryce=32, jasmine=33, chuck=34, clair=35,
                            will=245, koga=247, bruno=418, karen=246, champion=244, lt_surge=255, sabrina=258,
                            misty=254, erika=256, janine=257, brock=253, blaine=259, blue=261, red=260)),
}
# HGSS saved vars that no decomp source names (VAR_UNK_*, never referenced); checked against every script at build time
HG_VARS = list(range(0x4152, 0x4170))
GAME_CLEAR_FLAG = 0x964        # FLAG_GAME_COMPLETED (Pt) / FLAG_GAME_CLEAR (HGSS) / DP's champion flag
VAR_RESULT, VAR_8004, VAR_8005 = 0x800C, 0x8004, 0x8005
AI_STRONG = 0x7                # basic | evaluate attack | expert; OR-ed with every leader's own AI bits
REGION_ALIGN = 0x200


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def al(x):
    return (x + REGION_ALIGN - 1) & ~(REGION_ALIGN - 1)


# ============================================================================================
# script assembler (Gen 4 field script byte code)
class Asm:
    def __init__(self, op):
        self.op, self.b, self.fix, self.lab = op, bytearray(), [], {}

    def h(self, *xs):
        for x in xs:
            self.b += struct.pack('<H', x & 0xFFFF)

    def c(self, name, *args):
        self.h(self.op[name], *args)

    def label(self, n):
        self.lab[n] = len(self.b)

    def rel(self, target):
        self.fix.append((len(self.b), target))
        self.b += b'\0\0\0\0'

    def goto(self, t):
        self.c('goto'); self.rel(t)

    def goto_if(self, cond, t):     # 0 lt 1 eq 2 gt 3 le 4 ge 5 ne
        self.c('goto_if'); self.b.append(cond); self.rel(t)

    def link(self, base, ext):
        for at, t in self.fix:
            dst = base + self.lab[t] if t in self.lab else ext[t]
            struct.pack_into('<i', self.b, at, dst - (base + at + 4))
        return bytes(self.b)


def script_entries(f):
    offs, p = [], 0
    while p + 4 <= len(f) and u16(f, p) != 0xFD13:
        offs.append(p + 4 + struct.unpack_from('<i', f, p)[0])
        p += 4
    return offs


def find_talk_entry(eng, f, tid):
    op = eng['op']
    pat = struct.pack('<HH', op['battle'], tid) + (b'\0\0' if op is DPPT_OP else b'\0\0\0\0')
    p = f.find(pat)
    if p < 0:
        return None
    ents = script_entries(f)
    cands = sorted([(o, i) for i, o in enumerate(ents) if o <= p], reverse=True)
    lock = struct.pack('<H', op['lockall'])
    for o, i in cands:
        if lock in f[o:o + 10]:
            return i, o, p
    return cands[0][1], cands[0][0], p


def rematch_stub(eng, var, base_id, tm, prompt_bank, orig_entry_abs):
    a = Asm(eng['op'])
    a.c('checkflag', GAME_CLEAR_FLAG); a.goto_if(0, 'orig')
    a.c('lockall'); a.c('faceplayer')
    a.c('msgbank', prompt_bank, 0)
    a.c('yesno', VAR_RESULT)
    a.c('cmp', VAR_RESULT, 0); a.goto_if(5, 'decline')
    a.c('close')
    a.c('setvar', VAR_8005, base_id)
    if PICK == "LADDER":
        a.c('addvar', VAR_8005, var)
    else:
        a.c('random', VAR_8004, N_TEAMS)
        a.c('addvar', VAR_8005, VAR_8004)
    for t, won in enumerate(tier_thresholds()):
        a.c('cmp', var, won); a.goto_if(0, 'battle')
        a.c('addvar', VAR_8005, N_TEAMS)
    a.label('battle')
    if eng['op'] is DPPT_OP:
        a.c('battle', VAR_8005, 0)
    else:
        a.c('battle', VAR_8005, 0); a.b += b'\0\0'
    a.c('won', VAR_RESULT)
    a.c('cmp', VAR_RESULT, 0); a.goto_if(1, 'lost')
    a.c('cmp', var, len(LADDER) - 1); a.goto_if(4, 'reward')
    a.c('addvar', var, 1)
    a.label('reward')
    if tm:
        a.c('setvar', VAR_8004, tm); a.c('setvar', VAR_8005, 1)
        a.c('canfit', VAR_8004, VAR_8005, VAR_RESULT)
        a.c('cmp', VAR_RESULT, 0); a.goto_if(1, 'full')
        a.c('std', eng['give'])
        a.c('close'); a.c('releaseall'); a.c('end')
        a.label('full')
        a.c('std', eng['bagfull'])
    a.c('close'); a.c('releaseall'); a.c('end')
    a.label('decline')
    a.c('close'); a.c('releaseall'); a.c('end')
    a.label('lost')
    a.c('blackout'); a.c('releaseall'); a.c('end')
    a.label('orig')
    a.goto('ORIG')
    return a


def team_json(gj):
    if PICK == "LADDER":
        return os.path.join(LADDER_JSON, gj, 'ladder.json')
    return os.path.join(REMATCH_JSON, gj + '.json')


def tier_thresholds():
    """won-rematch counts at which the next tier of trainers starts (tiers = distinct consecutive ladder steps)."""
    th = []
    for k in range(1, len(LADDER)):
        if LADDER[k] != LADDER[k - 1]:
            th.append(k)
    return th


def tier_levels():
    lv = [LADDER[0]]
    for k in tier_thresholds():
        lv.append(LADDER[k])
    return lv


# ============================================================================================
def trpoke_mon(eng, m, level):
    sp = m['species']['id'] | (m['species'].get('form', 0) << 10)
    item = m['item']['id'] if m.get('item') else 0
    mv = [x['id'] for x in m['moves']] + [0] * (4 - len(m['moves']))
    if eng['mon'] == 'dp':
        return struct.pack('<HHHH4H', 255, level, sp, item, *mv)
    if eng['mon'] == 'pt':
        return struct.pack('<HHHH4HH', 255, level, sp, item, *mv, 0)
    slot = (m.get('ability_natural') or {}).get('slot', 0)
    ab = (min(slot, 1) + 1) << 4
    return struct.pack('<BBHHH4HH', 255, ab, level, sp, item, *mv, 0)


class Fs:
    """Files this build rewrites. Each grown file goes to a fixed ROM offset so every block mix gives the same layout."""
    def __init__(self, d):
        self.d = d
        self.base_end = used_end(d)


MSG_GROW = {}


def plan_layout(d, eng, msg_fid):
    """Fixed layout after the base build's last file: [msg growth reserve if msg is last][LEVEL255 growth slot][REMATCH files]."""
    base_end = used_end(d)
    s, e = file_range(d, msg_fid)
    msg_last = (e == base_end)
    growth_at = al(base_end + (MSG_GROW.get('n', 0x40000) + 0x1000 if msg_last else 0))
    rematch_at = growth_at + 0x2200
    return dict(base_end=base_end, msg_last=msg_last, growth_at=growth_at, rematch_at=rematch_at)


def build_rematch(d, g, eng, gamejson, layout, with_level255):
    """Returns {fid: blob} for the files REMATCH rewrites, the README lines and the signature info."""
    J = json.load(open(team_json(gamejson)))
    leaders = {L['key']: L for L in J['leaders']}
    fids = {k: fnt_id(d, eng[k]) for k in ('msg', 'scr', 'trdata', 'trpoke', 'trtbl', 'trtblofs')}
    msg = Narc(read_file(d, fids['msg']))
    scr = Narc(read_file(d, fids['scr']))
    trd = Narc(read_file(d, fids['trdata']))
    trp = Narc(read_file(d, fids['trpoke']))
    tbl = Narc(read_file(d, fids['trtbl']))
    ofs = Narc(read_file(d, fids['trtblofs']))
    n0 = len(trd.files)
    seed_n, names = msg_decode(msg.files[eng['names_bank']])
    seed_m, trmsgs = msg_decode(msg.files[eng['trmsg_bank']])
    if len(names) != n0 or len(trp.files) != n0 or len(ofs.files[0]) > 2 * n0 or len(trmsgs) * 4 != len(tbl.files[0]):
        raise SystemExit('trainer tables do not line up (%d trainers, %d names, %d trpoke)' % (n0, len(names), len(trp.files)))
    vars_ = eng['vars'] or HG_VARS
    # every chosen var must be absent from every script file (2-byte window scan, both alignments)
    for v in vars_:
        pat = struct.pack('<H', v)
        for fi, f in enumerate(scr.files):
            if pat in f:
                vars_ = [x for x in vars_ if x != v]
                break
    keys = [L['key'] for L in J['leaders'] if L['key'] in eng['leaders']]
    if len(vars_) < len(keys):
        raise SystemExit('only %d free saved vars for %d leaders' % (len(vars_), len(keys)))
    ai = AI_STRONG
    for k in keys:
        ai |= u32(trd.files[eng['leaders'][k]], 0x0C)
    tiers = tier_levels()
    prompt_bank = len(msg.files)
    msg.files.append(msg_encode(0x5A17, [text_to_chars(REMATCH_PROMPT)]))
    tbl0 = bytearray(tbl.files[0])
    ofs0 = bytearray(ofs.files[0])
    while len(ofs0) < 2 * n0:            # HGSS: the offset table stops before the last trainers; they have no lines
        ofs0 += struct.pack('<H', len(tbl0))
    rows, readme = [], []
    for li, k in enumerate(keys):
        L = leaders[k]
        tid = eng['leaders'][k]
        base_id = len(trd.files)
        teams = L['teams'][:N_TEAMS]
        if len(teams) < N_TEAMS:
            raise SystemExit('%s has %d teams, the table asks for %d' % (k, len(teams), N_TEAMS))
        lead_td = trd.files[tid]
        lead_msgs = []
        o = u16(ofs.files[0], 2 * tid)
        while o < len(tbl.files[0]) and u16(tbl.files[0], o) == tid:
            lead_msgs.append((u16(tbl.files[0], o + 2), o // 4))
            o += 4
        for ti, lvl in enumerate(tiers):
            if not with_level255:
                lvl = min(lvl, 100)
            for team in teams:
                new_id = len(trd.files)
                td = bytearray(lead_td)
                td[0] = 3                              # moves and items
                td[3] = len(team['party'])
                struct.pack_into('<II', td, 0x0C, ai, 0)
                trd.files.append(bytes(td))
                trp.files.append(b''.join(trpoke_mon(eng, m, lvl) for m in team['party']))
                names.append(list(names[tid]))
                ofs0 += struct.pack('<H', len(tbl0))
                for mtype, mi in lead_msgs:
                    tbl0 += struct.pack('<HH', new_id, mtype)
                    trmsgs.append(list(trmsgs[mi]))
        # script hook
        hit = None
        for fi, f in enumerate(scr.files):
            r = find_talk_entry(eng, f, tid)
            if r:
                hit = (fi,) + r
                break
        if not hit:
            raise SystemExit('no talk script with a battle against trainer %d (%s)' % (tid, k))
        fi, ent, ent_off, bpos = hit
        f = bytearray(scr.files[fi])
        while len(f) % 4:
            f.append(0)
        tm = (L.get('reward') or {}).get('item_id')
        a = rematch_stub(eng, vars_[li], base_id, tm, prompt_bank, ent_off)
        base = len(f)
        f += a.link(base, {'ORIG': ent_off})
        struct.pack_into('<i', f, 4 * ent, base - (4 * ent + 4))
        scr.files[fi] = bytes(f)
        readme.append('| %s | %s | %d | script file %d entry %d | var 0x%04X | trainers %d-%d | %s |' % (
            k, L['name'], tid, fi, ent + 1, vars_[li], base_id, len(trd.files) - 1, ('TM item %d' % tm) if tm else 'no TM'))
        rows.append(dict(leader=k, script_file=fi, entry=ent + 1, var=vars_[li], first_trainer=base_id, trainer=tid))
    tbl.files[0] = bytes(tbl0)
    ofs.files[0] = bytes(ofs0)
    msg.files[eng['names_bank']] = msg_encode(seed_n, names)
    msg.files[eng['trmsg_bank']] = msg_encode(seed_m, trmsgs)
    out = {fids['msg']: msg.build(), fids['scr']: scr.build(), fids['trdata']: trd.build(), fids['trpoke']: trp.build(),
           fids['trtbl']: tbl.build(), fids['trtblofs']: ofs.build()}
    return out, readme, rows, dict(ai=ai, prompt_bank=prompt_bank, n_trainers_before=n0, n_trainers_after=len(trd.files))


# ============================================================================================
def build_hackmons(d, eng, gamejson):
    """Battle Tower/Frontier set table: member i becomes pool[i % len(pool)]; same count, same size, rewritten in place."""
    P = json.load(open(os.path.join(REMATCH_JSON, gamejson + '.facility.json')))
    pool = P['pool']
    fid = fnt_id(d, eng['bt'])
    n = Narc(read_file(d, fid))
    for i in range(len(n.files)):
        m = pool[i % len(pool)]
        old = n.files[i]
        if len(old) != 16:
            raise SystemExit('facility set %d is %d bytes, expected 16' % (i, len(old)))
        sp = m['species']['id']
        mv = [x['id'] for x in m['moves']] + [0] * (4 - len(m['moves']))
        n.files[i] = struct.pack('<H4HBBHH', sp, *mv, 0x3F, m['nature']['id'], m['item']['id'] if m.get('item') else 0,
                                 m['species'].get('form', 0))
    return fid, n.build(), len(n.files), len(pool)


# ============================================================================================
# apply: one pass over every code module (round 6 sites, lane E2 sites), then files, then the ITCM cave
def apply_blocks(src, blocks):
    d = bytearray(src)
    code = bytes(d[0x0C:0x10]).decode('ascii', 'replace')
    if code not in GAMES:
        raise SystemExit('game code %r is not D/P/Pt/HG/SS (USA)' % code)
    g, gj, name, rev = GAMES[code]
    eng = ENG[g]
    msg_fid = fnt_id(d, eng['msg'])
    layout = plan_layout(d, eng, msg_fid)
    notes = []
    rem = None
    if 'REMATCH' in blocks:
        rem = build_rematch(d, g, eng, gj, layout, 'LEVEL255' in blocks)
    hm = build_hackmons(d, eng, gj) if 'FACILITYHACKMONS' in blocks else None
    # the ITCM cave (and the moved overlay table) go into every non-empty mix, so the ARM9, the header and its CRC are the
    # same for every mix and the add-ons stack; without FACILITY255 nothing calls the cave
    e2 = E2.plan(d, g, bool(blocks), 'FACILITYHACKMONS' in blocks, os.path.join(HERE, 'build', gj))
    if 'FACILITY255' not in blocks:
        e2['edits'] = [x for x in e2['edits'] if x[5] != 'FACILITY255']
    caps = [b for b in blocks if b in ('LEVEL255', 'EVTOTAL')]
    regs, plan = {}, []
    for blk, sid, reg, addr, old, new, what in C6.SITES[C6.site_set(src, {'DP': 'DP', 'PT': 'PT', 'HG': 'HGSS'}[g])]['sites']:
        if blk not in caps:
            continue
        plan.append((reg, addr, old, new, sid))
    for reg, addr, old, new, what, blk in e2['edits']:
        plan.append((reg, addr, old, new, what))
    seen = {}
    for reg, addr, old, new, what in plan:
        if reg not in regs:
            regs[reg] = C6.load(d, reg)
        m = regs[reg]
        o = addr - m['ram']
        if bytes(m['data'][o:o + len(old) // 2]).hex() != old:
            raise SystemExit('site %s at %08X is not retail' % (what, addr))
        for k in range(o, o + len(new) // 2):
            if (reg, k) in seen:
                raise SystemExit('sites %s and %s overlap' % (seen[(reg, k)], what))
            seen[(reg, k)] = what
        m['data'][o:o + len(new) // 2] = bytes.fromhex(new)
    if regs:
        fat, fatsz = u32(src, 0x48), u32(src, 0x4C)
        starts = sorted(s for s, e in (struct.unpack_from('<2I', src, fat + 8 * i) for i in range(fatsz // 8)) if e > s)
        for reg in sorted(regs, key=lambda r: (r != 'arm9', int(r[2:]) if r != 'arm9' else 0)):
            notes.append(C6.repack(d, regs[reg], starts))
    if 'LEVEL255' in caps:
        gid = fnt_id(d, C6.SITES[C6.site_set(src, {'DP': 'DP', 'PT': 'PT', 'HG': 'HGSS'}[g])]['narc'])
        s, e = file_range(d, gid)
        head, btnf, files = C6.narc_parse(bytes(d[s:e]))
        blob = C6.narc_build(head, btnf, C6.growth_tables(files))
        if len(blob) > 0x2200:
            raise SystemExit('growth table does not fit its slot')
        move_file(d, gid, blob, layout['growth_at'])
    # -------- REMATCH files at fixed offsets
    if rem:
        files, readme, rows, info = rem
        at = layout['rematch_at']
        for fid in sorted(files):
            blob = files[fid]
            if fid == msg_fid and layout['msg_last']:
                s, e = file_range(d, fid)
                if s + len(blob) > layout['growth_at']:
                    raise SystemExit('message archive outgrows its reserve')
                d[s:s + len(blob)] = blob
                struct.pack_into('<II', d, u32(d, 0x48) + 8 * fid, s, s + len(blob))
                continue
            move_file(d, fid, blob, at)
            at = al(at + len(blob))
    if hm:
        write_in_place(d, hm[0], hm[1])
    cave = None
    if blocks:
        cave = E2.install_cave(d, e2['cave_blob'], layout['ovt_at'])
        notes.append('ITCM cave 0x%08X (%d bytes); ARM9 0x%X bytes; overlay table 0x%X -> 0x%X' % (
            cave['cave'], cave['cave_size'], cave['arm9_size'], cave['ovt_from'], cave['ovt_to']))
    if blocks:
        # one header value for every non-empty block mix: used size = end of the moved overlay table slot
        struct.pack_into('<I', d, 0x80, layout['ovt_at'] + al(u32(src, 0x54)))
        fix_header_crc(d)
    f255 = [(r, a, o, n, w) for r, a, o, n, w, bk in e2['edits'] if bk == 'FACILITY255']
    evs = [(r, a, o, n, w) for r, a, o, n, w, bk in e2['edits'] if bk == 'FACILITYHACKMONS']
    return d, dict(game=g, gj=gj, name=name, rev=rev, layout=layout, rematch=rem, hackmons=hm, f255=f255, fh_code=evs,
                   cave=cave, cave_syms=e2['cave_syms'], cave_blob=e2['cave_blob'], notes=notes)


def full_end(src):
    """End of the REMATCH region in a build with every block (same for every mix: the header's used size)."""
    d = bytearray(src)
    g, gj, name, rev = GAMES[bytes(d[0x0C:0x10]).decode()]
    eng = ENG[g]
    msg_fid = fnt_id(d, eng['msg'])
    layout = plan_layout(d, eng, msg_fid)
    files = build_rematch(d, g, eng, gj, layout, True)[0]
    s, e = file_range(d, msg_fid)
    MSG_GROW['n'] = al(len(files[msg_fid]) - (e - s))
    layout = plan_layout(d, eng, msg_fid)
    at = layout['rematch_at']
    for fid in sorted(files):
        if fid == msg_fid and layout['msg_last']:
            continue
        at = al(at + len(files[fid]))
    return at


def build(src, blocks):
    """Build with the given blocks; returns (rom bytes, info). Same layout for every mix (see plan_layout)."""
    global plan_layout
    fe = full_end(src)
    _pl = plan_layout

    def _fixed(d, eng, msg_fid):
        x = _pl(d, eng, msg_fid)
        x['full_end'] = fe
        x['ovt_at'] = (fe + 0x1FF) & ~0x1FF      # fixed slot for the ARM9 overlay table when FACILITY255 grows ARM9
        return x
    plan_layout = _fixed
    try:
        d, info = apply_blocks(src, list(blocks))
    finally:
        plan_layout = _pl
    info['full_end'] = fe
    return d, info


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('rom')
    ap.add_argument('--out')
    ap.add_argument('--blocks', help='comma list; default is the BLOCKS list at the top of this file')
    ap.add_argument('--report', help='write a JSON report here')
    a = ap.parse_args()
    blocks = [b.strip() for b in a.blocks.split(',') if b.strip()] if a.blocks is not None else list(BLOCKS)
    for b in blocks:
        if b not in ('LEVEL255', 'EVTOTAL', 'REMATCH', 'FACILITY255', 'FACILITYHACKMONS'):
            raise SystemExit('unknown block %r' % b)
    if 'FACILITY255' in blocks and 'LEVEL255' not in blocks:
        raise SystemExit('FACILITY255 needs LEVEL255')
    src = bytes(open(a.rom, 'rb').read())
    d, info = build(src, blocks)
    fe = info['full_end']
    if a.out:
        if os.path.abspath(a.out) == os.path.abspath(a.rom):
            raise SystemExit('refusing to overwrite the input')
        open(a.out, 'wb').write(d)
    rep = dict(game=info['name'], blocks=blocks, sha1=sha1(d), base_sha1=sha1(src), full_end=fe,
               layout={k: v for k, v in info['layout'].items()}, notes=info['notes'],
               f255_sites=[dict(reg=r, ram='%08X' % ad, old=o, new=n, what=w) for r, ad, o, n, w in info['f255']],
               fh_code_sites=[dict(reg=r, ram='%08X' % ad, old=o, new=n, what=w) for r, ad, o, n, w in info['fh_code']],
               cave=info['cave'], cave_syms=info['cave_syms'] or {}, fac_module=E2.facility_module(None, info['game']))
    if info['rematch']:
        rep['rematch'] = dict(rows=info['rematch'][2], readme=info['rematch'][1], info=info['rematch'][3])
    if info['hackmons']:
        rep['hackmons'] = dict(file_id=info['hackmons'][0], sets=info['hackmons'][2], pool=info['hackmons'][3])
    if a.report:
        json.dump(rep, open(a.report, 'w'), indent=1)
    print(info['name'], ','.join(blocks) or '(none)', sha1(d))
    return 0


if __name__ == '__main__':
    sys.exit(main())
