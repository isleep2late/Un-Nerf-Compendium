#!/usr/bin/env python3
"""Un-Nerf round 7 blocks for Pokemon Black, White, Black 2, White 2 (USA/Europe). UNTESTED DRAFT.

One line per block below; comment a line out (#) to leave it out, then run
    python3 blocks7_gen5.py "<newest Un-Nerf post-game ROM>" --out <new ROM>
LEVEL255 and EVTOTAL are round 6's blocks (../bcaps/caps.py, imported unchanged).
"""
import argparse, hashlib, json, os, struct, sys, re

HERE = os.path.dirname(os.path.abspath(__file__))
G5DIR = os.path.join(HERE, '..', '..', 'gen5')
sys.path.insert(0, os.path.join(G5DIR, 'bcaps'))
sys.path.insert(0, HERE)
import e2gen5 as E2
from gen5_postgame import Rom, narc_parse, narc_build, crc16, u32   # noqa
import caps as C6

BLOCKS = [
    "LEVEL255",
    "EVTOTAL",
    "REMATCH",
    "FACILITY255",
    "FACILITYHACKMONS",
]

# ---- REMATCH table (edit here) -------------------------------------------------------------
LADDER = [100, 100, 150, 200, 250, 255]   # level by won rematches 0..5; 6 and more use the last value
N_TEAMS = 6
PICK = "LADDER"
# --------------------------------------------------------------------------------------------
REMATCH_JSON = os.path.join(HERE, '..', '..', '..', 'rematch', 'out')
LADDER_JSON = os.path.join(HERE, '..', '..', '..', '..', '..', 'shared', 'gymteams', 'data')


def team_json(gj):
    if PICK == "LADDER":
        return os.path.join(LADDER_JSON, gj, 'ladder.json')
    return os.path.join(REMATCH_JSON, gj + '.json')
GAMES = {'IRBO': ('black', 'Black', 'bw1'), 'IRAO': ('white', 'White', 'bw1'),
         'IREO': ('black2', 'Black 2', 'bw2'), 'IRDO': ('white2', 'White 2', 'bw2')}
# facility set tables (16-byte sets: species, 4 moves, EV flags, nature, item, form)
SUBWAY = {'bw1': 'a/2/1/4', 'bw2': 'a/2/1/1'}
PWT = {'bw2': ['a/2/5/0', 'a/2/5/3', 'a/2/5/6', 'a/2/6/1']}     # B2W2 tournament set tables (verify), filled from the PWT teams
# setPartyLv50 (White 2 symbol map, overlay 12): for each party member SetLevel(mon, 50); the same code in BW1 by pattern
F255_PAT = rb'\x05\x1C\x00\x24....\x00\x28\x0D\xDD\x32\x26\x28\x1C\x21\x1C'
F255_AT = 12        # offset of "movs r6, #50" inside the pattern
USED_FIXED = 0x800000   # header used size = base used + this, for every non-empty mix (one value: common bytes)


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def set16(m):
    mv = [x['id'] for x in m['moves']] + [0] * (4 - len(m['moves']))
    return struct.pack('<H4HBBHH', m['species']['id'], *mv, 0x3F, m['nature']['id'],
                       m['item']['id'] if m.get('item') else 0, m['species'].get('form', 0))


def hackmons_files(rom, fam, gj):
    P = json.load(open(os.path.join(REMATCH_JSON, gj + '.facility.json')))
    pool = P['pool']
    out = {}
    files, fntb, ver = narc_parse(rom.file(SUBWAY[fam]))
    if any(len(f) != 16 for f in files):
        raise SystemExit('subway set table has a set that is not 16 bytes')
    files = [files[0]] + [set16(pool[(i - 1) % len(pool)]) for i in range(1, len(files))]   # set 0 is the empty set
    out[SUBWAY[fam]] = narc_build(files, fntb, ver)
    if fam in PWT:
        pwt = [f for f in P['facilities'] if f['key'] == 'pwt'][0]
        flat = [m for t in pwt['teams'] for m in t['party']]
        for path in PWT[fam]:
            files, fntb, ver = narc_parse(rom.file(path))
            files = [files[0]] + [set16(flat[(i - 1) % len(flat)]) for i in range(1, len(files))]
            out[path] = narc_build(files, fntb, ver)
    return out, len(pool)


import gen5_postgame as G5
TRD = {'bw1': ('a/0/9/2', 'a/0/9/3'), 'bw2': ('a/0/9/1', 'a/0/9/2')}
NAMES = {'bw1': 190, 'bw2': 382}
GAME_CLEAR = 0x0960
R_RES, R_TID, R_RND = 0x8010, 0x8011, 0x8012
EXTRA = {"Random": (0xCB, ["u16", "u16"]), "YesNoWin": (0x47, ["u16"]), "WorkAdd": (0x26, ["u16", "u16"]),
         "CallTrainerBattle": (0x85, ["u16", "u16", "u16"]), "TrainerBattleIsVictory": (0x8D, ["u16"]),
         "CallTrainerBattleEnd": (0x8E, []), "CallTrainerLose": (0x8C, [])}


def text_append(blob, new):
    """Append strings to a single-section Gen 5 text file; existing bytes of every old string stay as they are."""
    n = G5.u16(blob, 2)
    base = G5.u32(blob, 0xC)
    seclen = G5.u32(blob, base)
    k = len(new)
    tbl = bytearray()
    for i in range(n):
        off, cnt, unk = struct.unpack_from('<IHH', blob, base + 4 + 8 * i)
        tbl += struct.pack('<IHH', off + 8 * k, cnt, unk)
    old_data = bytes(blob[base + 4 + 8 * n:base + seclen])
    data = bytearray(old_data)
    while len(data) % 4:
        data.append(0)
    for j, (cs, unk) in enumerate(new):
        i = n + j
        key = (0x7C89 + i * 0x2983) & 0xFFFF
        tbl_off = 4 + 8 * (n + k) + len(data)
        enc = bytearray()
        for c in cs:
            enc += struct.pack('<H', c ^ key)
            key = ((key << 3) | (key >> 13)) & 0xFFFF
        tbl += struct.pack('<IHH', tbl_off, len(cs), unk)
        data += enc
        while len(data) % 4:
            data.append(0)
    sec = struct.pack('<I', 4 + len(tbl) + len(data)) + bytes(tbl) + bytes(data)
    head = bytearray(blob[:base])
    struct.pack_into('<H', head, 2, n + k)
    struct.pack_into('<I', head, 4, len(sec))
    out = bytes(head) + sec
    if [c for c, u in text_decode(out)] != [c for c, u in text_decode(blob)] + [c for c, u in new]:
        raise SystemExit('trainer name text: append check failed')
    return out


def text_decode(blob):
    n = G5.u16(blob, 2)
    base = G5.u32(blob, 0xC)
    out = []
    for i in range(n):
        off, cnt, unk = struct.unpack_from('<IHH', blob, base + 4 + 8 * i)
        key = (0x7C89 + i * 0x2983) & 0xFFFF
        cs = []
        for j in range(cnt):
            cs.append(G5.u16(blob, base + off + 2 * j) ^ key)
            key = ((key << 3) | (key >> 13)) & 0xFFFF
        out.append((cs, unk))
    return out


def text_encode(blob, strings):
    """Single-section Gen 5 text file; header and section layout as the original (checked by a round trip)."""
    base = G5.u32(blob, 0xC)
    n = len(strings)
    tbl, data = bytearray(), bytearray()
    off0 = 4 + 8 * n
    for i, (cs, unk) in enumerate(strings):
        key = (0x7C89 + i * 0x2983) & 0xFFFF
        tbl += struct.pack('<IHH', off0 + len(data), len(cs), unk)
        for c in cs:
            data += struct.pack('<H', c ^ key)
            key = ((key << 3) | (key >> 13)) & 0xFFFF
    sec = struct.pack('<I', 4 + len(tbl) + len(data)) + bytes(tbl) + bytes(data)
    head = bytearray(blob[:base])
    struct.pack_into('<H', head, 2, n)
    struct.pack_into('<I', head, 4, len(sec))
    return bytes(head) + sec


def tiers():
    th = [k for k in range(1, len(LADDER)) if LADDER[k] != LADDER[k - 1]]
    return th, [LADDER[0]] + [LADDER[k] for k in th]


def build_rematch(rom, fam, gj, with_level255):
    J = json.load(open(team_json(gj)))
    cmds = dict(G5.BW1_CMDS if fam == 'bw1' else G5.BW2_CMDS, **EXTRA)
    scr_path = C6.SCRIPT_ARC[fam]
    S, sfnt, sver = narc_parse(rom.file(scr_path))
    S = [bytearray(x) for x in S]
    T, tfnt, tver = narc_parse(rom.file(TRD[fam][0]))
    P, pfnt, pver = narc_parse(rom.file(TRD[fam][1]))
    X, xfnt, xver = narc_parse(rom.file('a/0/0/2'))
    xshared = os.environ.get('E2_SHARE_TEXT') == '1'
    names = text_decode(X[NAMES[fam]])
    n_names0 = len(names)
    if len(names) != len(T) or len(P) != len(T):
        raise SystemExit('trainer tables do not line up')

    def plain(cs):
        if cs and cs[0] == 0xF100:
            bits = nb = 0
            o = []
            for w in cs[1:]:
                bits |= w << nb
                nb += 16
                while nb >= 9:
                    c = bits & 0x1FF
                    bits >>= 9
                    nb -= 9
                    if c == 0x1FF:
                        return ''.join(chr(x) for x in o)
                    o.append(c)
            return ''.join(chr(x) for x in o)
        return ''.join(chr(c) for c in cs if c != 0xFFFF)
    pn = [plain(cs) for cs, u in names]
    # free saved work vars: never seen in any script file (2-byte windows)
    seen = set()
    for m in S:
        for i in range(len(m) - 1):
            v = m[i] | m[i + 1] << 8
            if 0x4000 <= v < 0x4100:
                seen.add(v)
    free = [v for v in range(0x40FF, 0x4040, -1) if v not in seen]
    th, tl = tiers()
    rows, readme = [], []
    n0 = len(T)
    leaders = [L for L in J['leaders']]
    if len(free) < len(leaders):
        raise SystemExit('only %d free work vars' % len(free))
    for li, L in enumerate(leaders):
        nm = L['name'].split(' (')[0]
        hit = None
        for tid in [i for i, x in enumerate(pn) if x == nm]:
            pat = struct.pack('<HH', 0x85, tid)
            for fi, m in enumerate(S):
                p = m.find(pat)
                if p >= 0:
                    hit = (tid, fi, p)
                    break
            if hit:
                break
        if not hit:
            raise SystemExit('no battle script for %s' % nm)
        tid, fi, p = hit
        m = S[fi]
        ents, q = [], 0
        while G5.u16(m, q) != 0xFD13:
            ents.append(q + 4 + G5.s32(m, q))
            q += 4
        ent = max(i for i, o in enumerate(ents) if o <= p)
        msg = None
        for r in range(p - 2, ents[ent] - 1, -2):
            c = G5.u16(m, r)
            if c in (60, 61) and G5.u16(m, r + 2) == 0x400:
                msg = bytes(m[r:r + (12 if c == 60 else 10)])
                break
        lead_td = T[tid]
        ai = struct.unpack_from('<I', lead_td, 12)[0] | 7
        base_id = len(T)
        for lvl in tl:
            if not with_level255:
                lvl = min(lvl, 100)
            for team in L['teams'][:N_TEAMS]:
                td = bytearray(lead_td + b'\0' * (20 - len(lead_td)))
                td[0] = 3
                td[3] = len(team['party'])
                struct.pack_into('<I', td, 12, ai)
                T.append(bytes(td))
                mons = b''
                for mon in team['party']:
                    slot = (mon.get('ability_natural') or {}).get('slot', 0)
                    mv = [x['id'] for x in mon['moves']] + [0] * (4 - len(mon['moves']))
                    mons += struct.pack('<BBBBHHH4H', 255, (min(slot, 2) + 1) << 4, lvl, 0, mon['species']['id'],
                                        mon['species'].get('form', 0), mon['item']['id'] if mon.get('item') else 0, *mv)
                P.append(mons)
                names.append(names[tid])
        var = free[li]
        a = G5.Asm(cmds)
        a.if_flag_clear_goto(GAME_CLEAR, 'orig')
        a.ActorsPauseAll()
        a.ActorSetEyeToEye()
        if msg:
            a.raw(msg)
        a.YesNoWin(R_RES)
        a.ActorMsgClose()
        a.unless_var_goto(R_RES, G5.CMP_EQ, 0, 'decline')
        a.WorkSetConst(R_TID, base_id)
        if PICK == "LADDER":
            a.WorkAdd(R_TID, var)
        else:
            a.Random(R_RND, N_TEAMS)
            a.WorkAdd(R_TID, R_RND)
        for k in th:
            a.unless_var_goto(var, G5.CMP_GE, k, 'battle')
            a.WorkAdd(R_TID, N_TEAMS)
        a.label('battle')
        a.CallTrainerBattle(R_TID, 0, 0)
        a.TrainerBattleIsVictory(R_RES)
        a.unless_var_goto(R_RES, G5.CMP_EQ, 1, 'lost')
        a.CallTrainerBattleEnd()
        a.unless_var_goto(var, G5.CMP_LT, len(LADDER) - 1, 'reward')
        a.WorkAdd(var, 1)
        a.label('reward')
        item = (L.get('reward') or {}).get('item_id')
        if item:
            a.raw(struct.pack('<16H', cmds['VMStackPush'][0], 0x8000, cmds['VMStackPush'][0], 0x8001, 42, 0x8000, item,
                              42, 0x8001, 1, 28, G5.GIVE_ITEM_GLOBAL, cmds['VMStackPop'][0], 0x8001, cmds['VMStackPop'][0], 0x8000))
        a.FinishAllEvents()
        a.ActorsUnpauseAll()
        a.VMHalt()
        a.label('decline')
        a.FinishAllEvents()
        a.ActorsUnpauseAll()
        a.VMHalt()
        a.label('lost')
        a.CallTrainerLose()
        a.VMHalt()
        a.label('orig')
        a.VMJump(('x', ents[ent]))
        while len(m) % 4:
            m.append(0)
        at = len(m)
        m += a.assemble(at)
        struct.pack_into('<i', m, 4 * ent, at - (4 * ent + 4))
        readme.append('| %s | %s | %d | script file %d entry %d | work 0x%04X | trainers %d-%d | %s |' % (
            L['key'], L['name'], tid, fi, ent + 1, var, base_id, len(T) - 1, ('item %d (verify)' % item) if item else 'no TM'))
        rows.append(dict(leader=L['key'], script_file=fi, entry=ent + 1, var=var, first_trainer=base_id, trainer=tid,
                         message_copied=bool(msg)))
    X[NAMES[fam]] = text_append(X[NAMES[fam]], names[n_names0:])
    files = {scr_path: narc_build([bytes(x) for x in S], sfnt, sver), TRD[fam][0]: narc_build(T, tfnt, tver),
             TRD[fam][1]: narc_build(P, pfnt, pver), 'a/0/0/2': narc_build(X, xfnt, xver, xshared)}
    return files, readme, rows, dict(n_trainers_before=n0, n_trainers_after=len(T))


_FULL_USED = {}


def build(src, blocks, blz=os.path.join(G5DIR, 'bcaps', 'blz'), _fix=True):
    key = sha1(src)
    if _fix and key not in _FULL_USED:
        _FULL_USED[key] = u32(build(src, ["LEVEL255", "EVTOTAL", "REMATCH", "FACILITY255", "FACILITYHACKMONS"], blz, False)[0], 0x80)
    rom = Rom(bytearray(src))
    gj, name, fam = GAMES[rom.code]
    base_used = u32(src, 0x80)
    c = C6.Caps(rom, blz)
    info = dict(game=name, f255=[], hackmons=None, rematch=None)
    if 'FACILITY255' in blocks and 'LEVEL255' not in blocks:
        raise SystemExit('FACILITY255 needs LEVEL255')
    rem = build_rematch(rom, fam, gj, 'LEVEL255' in blocks) if 'REMATCH' in blocks else None
    sites = E2.find_sites(c, fam)
    lc = [b.lower() for b in blocks if b in ('LEVEL255', 'EVTOTAL')]
    old_h, old_cs = dict(C6.HELPERS), C6.CAVE_SIZE
    try:
        if 'FACILITY255' in blocks:
            C6.HELPERS.update(E2.helpers(fam, sites, os.path.join(HERE, 'build', gj)))
            C6.CAVE_SIZE = old_cs + E2.EXTRA_CAVE
        if 'level255' in lc:
            c.make_cave()
            c.growth()
            for p in C6.LEVEL255:
                if c.fam in p["fam"]:
                    c.bytes_patch("LEVEL255", p)
        if 'FACILITY255' in blocks:
            for skey, h in (('opp', 'E2OPP' if fam == 'bw2' else 'E1OPP'), ('ply', 'E2PLY' if fam == 'bw2' else 'E1PLY')) + \
                    ((('cmp', 'E1CMP'),) if fam == 'bw1' else ()):
                k, ram, p = sites[skey][0], sites[skey][1], sites[skey][2]
                v = c.ov[k]
                old = bytes(v['data'][p:p + 4])
                new = C6.thumb_blx(ram + p, c.cave_code[h])
                v['data'][p:p + 4] = new
                c.mark(k)
                what = {'opp': 'opponent party level by Subway mode (multi/wireless multi 50, else 255)',
                        'ply': "player's party level by Subway/Trial House mode (multi/wireless multi 50, else 255)",
                        'cmp': "player's party level check by Subway mode (skip when already at the mode's level)"}[skey]
                info['f255'].append(('ov%d' % k, ram + p, old.hex(), new.hex(), what + ' -> ITCM helper %s 0x%08X' % (h, c.cave_code[h])))
                c.row('FACILITY255', c.where('ov%d' % k, k), ram + p, old.hex(), new.hex(), what)
            for h in [x for x in c.cave_code if x.startswith('E')]:
                off = c.cave_code[h] - c.cave
                c.row('FACILITY255', 'ITCM, running memory (code cave copied from the ARM9 autoload block)', c.cave_code[h], '',
                      c.cave_blob[off:off + 8].hex(), 'mode helper %s' % h)
        if 'level255' in lc:
            c.install_cave()
        if 'evtotal' in lc:
            for p in C6.EVTOTAL:
                if c.fam not in p["fam"]:
                    continue
                kind = p.get("kind", "bytes")
                if kind == "lit":
                    c.lit_patch("EVTOTAL", p)
                elif kind == "script":
                    c.script_patch("EVTOTAL", p)
                else:
                    c.bytes_patch("EVTOTAL", p)
        info['fh_code'] = []
        if 'FACILITYHACKMONS' in blocks:
            for k, ram, L, user in sites['ev']:
                v = c.ov[k]
                v['data'][L:L + 4] = struct.pack('<I', E2.EV_NEW)
                c.mark(k)
                info['fh_code'].append(('ov%d' % k, ram + L, struct.pack('<I', E2.EV_OLD).hex(), struct.pack('<I', E2.EV_NEW).hex(),
                                        'frontier EV split literal 510 -> 1530 (user 0x%08X): 255 per flagged stat' % (ram + user)))
                c.row('FACILITYHACKMONS', c.where('ov%d' % k, k), ram + L, struct.pack('<I', E2.EV_OLD).hex(),
                      struct.pack('<I', E2.EV_NEW).hex(), 'frontier EV split 510 -> 1530')
        c.write_back()
    finally:
        C6.HELPERS.clear()
        C6.HELPERS.update(old_h)
        C6.CAVE_SIZE = old_cs
    d = rom.d
    if rem:
        for path in sorted(rem[0]):
            rom.replace_fid(rom.paths[path], rem[0][path], path)
        info['rematch'] = rem
    if 'FACILITYHACKMONS' in blocks:
        files, npool = hackmons_files(rom, fam, gj)
        for path, blob in files.items():
            a, b = rom.fat(rom.paths[path])
            if len(blob) != b - a:
                raise SystemExit('%s changed size' % path)
            d[a:b] = blob
        info['hackmons'] = (sorted(files), npool)
    if blocks and _fix:
        struct.pack_into('<I', d, 0x80, max(_FULL_USED[key], base_used))
        struct.pack_into('<H', d, 0x15E, crc16(d[0:0x15E]))
    info['caps_rows'] = c.rows
    return bytes(d), info


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('rom')
    ap.add_argument('--out')
    ap.add_argument('--blocks')
    a = ap.parse_args()
    blocks = [b.strip() for b in a.blocks.split(',') if b.strip()] if a.blocks is not None else list(BLOCKS)
    src = open(a.rom, 'rb').read()
    d, info = build(src, blocks)
    if a.out:
        if os.path.abspath(a.out) == os.path.abspath(a.rom):
            raise SystemExit('refusing to overwrite the input')
        open(a.out, 'wb').write(d)
    print(info['game'], ','.join(blocks), sha1(d))


if __name__ == '__main__':
    sys.exit(main())
