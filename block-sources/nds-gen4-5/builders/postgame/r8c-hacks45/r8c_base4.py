#!/usr/bin/env python3
"""Base Un-Nerf pieces for Following Renegade Platinum 2.0 (lane R8c), as retail Platinum Un-Nerf q4c has them.
UNTESTED DRAFT.

One line per piece below; comment a line out (#) to leave it out:
    python3 r8c_base4.py <FRP Un-Nerf ROM> --out <new ROM> [--report r.json]
  STARTERS  Rowan's briefcase stays on Route 201 after the first pick; A on it opens the starter screen and gives a
            starter you do not have yet (level 5); full party: the refusal line. Barry and the story keep the first pick.
  FOSSILS   Armor and Skull Fossil both dig up in the Underground for every trainer ID (25 before / 12 after the
            National Dex, both rows), as in q4c.
  REGIS     Regirock, Regice, Registeel come back with their ruins after a battle you did not catch them in.
Platinum's other battled legendaries already come back after the Champion in retail (Platinum's own rule), and FRP
keeps those scripts; Platinum has no other either/or gift.

How it is found (never by a retail address or offset):
  * the starter code is the q4c build's own assembled block (Route 201 script file, the inserted chunk found by a byte
    diff against retail), appended to FRP's own Route 201 script file; the briefcase and on-transition entries are
    found in FRP by the retail entry's first bytes and hooked with a jump stub (the original entry runs unchanged after);
  * the fossil weights by the masked signature of the q4c Underground overlay (tools/sigloc.py);
  * the ruins state checks by their CompareVarToValue + GoToIf byte pattern in each script file."""
import argparse, difflib, hashlib, json, os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PG = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(HERE, 'tools'))
sys.path.insert(0, os.path.join(PG, 'blocks7-gen4', 'tools'))
sys.path.insert(0, os.path.join(PG, 'caps-gen4'))
from g4lib import Narc, fnt_id, file_range, read_file, msg_decode, msg_encode, u16, fix_header_crc
import caps_gen4 as C6
import sigloc

PIECES = [
    "STARTERS",
    "FOSSILS",
    "REGIS",
]
RETAIL = os.path.join(HERE, 'roms', 'pt.nds')
Q4C = os.path.join(PG, 'platinum', 'base', 'unnerf-full-q4c.nds')     # Un-Nerf Full q4c: fix + all starters + fossils
Q4A = os.path.join(PG, 'platinum', 'base', 'unnerf-full-q4a.nds')     # the same without the starters/fossils
SCR, MSG = 'fielddata/script/scr_seq.narc', 'msgdata/pl_msg.narc'
ROUTE201_SCR, ROUTE201_MSG = 427, 466
STARTER_FLAGS = (0x169, 0x16A, 0x16B)          # FLAG_UNUSED_0x0169..016B, the flags q4c uses
REVEAL_VAR = 0x4000


def entries(f):
    o, p = [], 0
    while u16(f, p) != 0xFD13:
        o.append(p + 4 + struct.unpack_from('<i', f, p)[0])
        p += 4
    return o


def jump_positions(chunk):
    """Walk the chunk instruction by instruction with the lengths of the commands it uses (Platinum scrcmd.inc)."""
    L = {0x60: 2, 0x61: 2, 0x02: 2, 0x1B: 2, 0x11: 6, 0x1C: 7, 0x1D: 7, 0x16: 6, 0x1A: 6, 0x177: 4, 0xBC: 10, 0xBD: 2,
         0xB4: 2, 0xB5: 2, 0xA1: 2, 0xDE: 4, 0x29: 6, 0x1E: 4, 0x1F: 4, 0x20: 4, 0x96: 10, 0x4E: 4, 0xCD: 3, 0xDA: 8,
         0x2C: 3, 0x4F: 2, 0x31: 2, 0x34: 2, 0x65: 4, 0x28: 6}
    out, p = [], 0
    while p < len(chunk):
        op = u16(chunk, p)
        if op not in L:
            raise SystemExit('chunk: unknown command 0x%X at %d' % (op, p))
        if op in (0x16, 0x1A, 0x1C, 0x1D):
            out.append(p)
        p += L[op]
    if p != len(chunk):
        raise SystemExit('chunk walk overran')
    return out


def rel(at, target):
    return struct.pack('<i', target - (at + 4))


def starters(d, rep):
    rs = Narc(read_file(bytearray(open(RETAIL, 'rb').read()), fnt_id(bytearray(open(RETAIL, 'rb').read()), SCR))).files[ROUTE201_SCR]
    qd = bytearray(open(Q4C, 'rb').read())
    qs = Narc(read_file(qd, fnt_id(qd, SCR))).files[ROUTE201_SCR]
    qm = msg_decode(Narc(read_file(qd, fnt_id(qd, MSG))).files[ROUTE201_MSG])[1]
    er, eq = entries(rs), entries(qs)
    hdr = 4 * len(er) + 2
    sm = difflib.SequenceMatcher(None, rs[hdr:], qs[hdr:], autojunk=False)
    ins = [op for op in sm.get_opcodes() if op[0] == 'insert' and op[4] - op[3] > 100]
    if len(ins) != 1:
        raise SystemExit('q4c Route 201: the starter chunk is not one insert')
    q0, q1 = hdr + ins[0][3], hdr + ins[0][4]
    chunk = bytearray(qs[q0:q1])
    # q4c hooks: entry 0 starts with Call <reveal>, the briefcase entry with GetPlayerStarterSpecies .. GoToIf 5 <chunk>
    hook_on = [i for i, o in enumerate(eq) if qs[o:o + 2] == b'\x1a\x00']
    hook_bc = [i for i, o in enumerate(eq) if qs[o:o + 4] == b'\xde\x00\x00\x80']
    if len(hook_on) != 1 or len(hook_bc) != 1:
        raise SystemExit('q4c Route 201 hooks not found')
    o = eq[hook_on[0]]
    reveal = o + 6 + struct.unpack_from('<i', qs, o + 2)[0] - q0
    o = eq[hook_bc[0]]
    if qs[o + 10:o + 13] != b'\x1c\x00\x05' or o + 17 + struct.unpack_from('<i', qs, o + 13)[0] != q0:
        raise SystemExit('q4c briefcase hook does not jump to the chunk')
    if not 0 < reveal < len(chunk):
        raise SystemExit('reveal label outside the chunk')
    if bytes(chunk[reveal:reveal + 2]) != b'\xde\x00' or bytes(chunk[reveal + 4:reveal + 6]) != b'\x11\x00' or chunk[reveal + 2:reveal + 4] != chunk[reveal + 6:reveal + 8]:
        raise SystemExit('q4c reveal does not start with GetPlayerStarterSpecies var, CompareVarToValue var')
    if u16(chunk, reveal + 2) >= 0x8000:
        struct.pack_into('<H', chunk, reveal + 2, REVEAL_VAR)
        struct.pack_into('<H', chunk, reveal + 6, REVEAL_VAR)
    if not 0x4000 <= u16(chunk, reveal + 2) < 0x8000:
        raise SystemExit('the on-entry reveal must use a saved variable')
    # internal jumps of the chunk must stay inside it (every GoTo/Call/GoToIf/CallIf the chunk holds, at the
    # positions listed in JUMPS, which were read once from the q4c source order and are checked here by opcode)
    for pos in jump_positions(chunk):
        op = u16(chunk, pos)
        k = pos + (2 if op in (0x16, 0x1A) else 3)
        t = k + 4 + struct.unpack_from('<i', chunk, k)[0]
        if not 0 <= t < len(chunk):
            raise SystemExit('chunk jump at %d leaves the chunk' % pos)
    # message ids used by the chunk: q4c appended 2 messages (ids = retail count, +1)
    nret = len(msg_decode(Narc(read_file(bytearray(open(RETAIL, 'rb').read()), fnt_id(bytearray(open(RETAIL, 'rb').read()), MSG))).files[ROUTE201_MSG])[1])
    new_strings = qm[nret:nret + 2]
    if len(qm) != nret + 2:
        raise SystemExit('q4c Route 201 text is not retail + 2')
    # FRP files
    sfid, mfid = fnt_id(d, SCR), fnt_id(d, MSG)
    sn, mn = Narc(read_file(d, sfid)), Narc(read_file(d, mfid))
    f = bytearray(sn.files[ROUTE201_SCR])
    ef = entries(f)
    for fl in STARTER_FLAGS:
        pat = struct.pack('<H', fl)
        for op in (0x1E, 0x1F, 0x20):
            if any(struct.pack('<H', op) + pat in m for m in sn.files):
                raise SystemExit('flag 0x%X is already used by an FRP script' % fl)
    seed, ml = msg_decode(mn.files[ROUTE201_MSG])
    k0 = len(ml)
    cnt = 0
    for i, (old_id) in enumerate((nret, nret + 1)):
        pat = b'\x2c\x00' + bytes([old_id])
        hits = [m.start() for m in re.finditer(re.escape(pat), bytes(chunk))]
        if len(hits) != 1:
            raise SystemExit('message %d used %d times in the chunk' % (old_id, len(hits)))
        chunk[hits[0] + 2] = k0 + i
        cnt += 1
    ml += [list(s) for s in new_strings]
    # find FRP's briefcase and on-transition entries by the retail entry's first 12 bytes
    def find_entry(retail_idx):
        sig = rs[er[retail_idx]:er[retail_idx] + 12]
        hits = [i for i, o in enumerate(ef) if f[o:o + 12] == sig]
        if len(hits) != 1:
            raise SystemExit('FRP Route 201: entry like retail %d found %d times' % (retail_idx, len(hits)))
        return hits[0]
    i_on, i_bc = find_entry(hook_on[0]), find_entry(hook_bc[0])
    # the hide flag the chunk clears/sets must be the flag FRP's briefcase entry sets
    hide = [u16(chunk, m.start() + 2) for m in re.finditer(rb'\x1f\x00', bytes(chunk)) if m.start() % 1 == 0]
    bc_code = bytes(f[ef[i_bc]:ef[i_bc] + 40])
    hide_flag = [u16(bc_code, m.start() + 2) for m in re.finditer(rb'\x1e\x00', bc_code)]
    if not hide_flag or not any(h == hide_flag[0] for h in hide):
        raise SystemExit('FRP briefcase hide flag does not match the chunk')
    while len(f) % 4:
        f.append(0)
    at = len(f)
    f += chunk
    while len(f) % 4:
        f.append(0)
    sb = len(f)
    stub = bytearray(b'\xde\x00\x00\x80' + b'\x11\x00\x00\x80\x00\x00' + b'\x1c\x00\x05')
    stub += rel(sb + len(stub), at)
    stub += b'\x16\x00'
    stub += rel(sb + len(stub), ef[i_bc])
    f += stub
    so = len(f)
    stub2 = bytearray(b'\x1a\x00') + rel(so + 2, at + reveal) + b'\x16\x00'
    stub2 += rel(so + len(stub2), ef[i_on])
    f += stub2
    struct.pack_into('<i', f, 4 * i_bc, sb - (4 * i_bc + 4))
    struct.pack_into('<i', f, 4 * i_on, so - (4 * i_on + 4))
    sn.files[ROUTE201_SCR] = bytes(f)
    mn.files[ROUTE201_MSG] = msg_encode(seed, ml)
    a = C6.replace_file(d, sfid, sn.build())
    b = C6.replace_file(d, mfid, mn.build())
    rep.append(dict(piece='STARTERS', script_file=ROUTE201_SCR, chunk_at=at, chunk_len=len(chunk), reveal=at + reveal,
                    briefcase_entry=i_bc + 1, on_transition_entry=i_on + 1, hide_flag='0x%X' % hide_flag[0],
                    messages=[k0, k0 + 1], scr_seq_at='0x%X' % a, pl_msg_at='0x%X' % b,
                    note='q4c also drops SetFlag hide from the first pick; here the first pick is untouched and the '
                         'on-transition reveal clears the hide flag on the next entry while a starter is left'))


def fossils(d, rep):
    ref = bytearray(open(Q4A, 'rb').read())
    new = bytearray(open(Q4C, 'rb').read())
    ma, mc = C6.load(ref, 'ov23'), C6.load(new, 'ov23')
    a, c = bytes(ma['data']), bytes(mc['data'])
    diffs = [i for i in range(len(a)) if a[i] != c[i]]
    sites = sorted(set(i - (i % 2) for i in diffs))
    m = C6.load(d, 'ov23')
    h = bytes(m['data'])
    for o in sites:
        p, sig, lead = sigloc.locate(a, h, o, 2)
        if h[p:p + 2] == c[o:o + 2]:
            raise SystemExit('fossil weight already set')
        if h[p:p + 2] != a[o:o + 2]:
            raise SystemExit('FRP changes this fossil weight; not touched')
        m['data'][p:p + 2] = c[o:o + 2]
        rep.append(dict(piece='FOSSILS', reg='ov23', hack_ram='0x%08X' % (m['ram'] + p), retail_hex=a[o:o + 2].hex(),
                        patched_hex=c[o:o + 2].hex(), signature=sig))
    fat, fatsz = C6.u32(d, 0x48), C6.u32(d, 0x4C)
    starts = sorted(s for s, e in (struct.unpack_from('<2I', d, fat + 8 * i) for i in range(fatsz // 8)) if e > s)
    rep.append(dict(piece='FOSSILS', repack=C6.repack(d, m, starts)))


def regis(d, rep):
    sfid = fnt_id(d, SCR)
    sn = Narc(read_file(d, sfid))
    n = 0
    for fi, f in enumerate(sn.files):
        for mt in re.finditer(rb'\x11\x00(\x69\x40|\x6a\x40|\x6b\x40)\x18\x01\x1c\x00\x00', f):
            g = bytearray(sn.files[fi])
            g[mt.start() + 8] = 3       # GoToIf lt -> le: DID_NOT_CATCH resets the ruins too
            sn.files[fi] = bytes(g)
            rep.append(dict(piece='REGIS', script_file=fi, offset=mt.start() + 8, var='0x%04X' % u16(f, mt.start() + 2),
                            retail_hex='00', patched_hex='03'))
            n += 1
    if n != 3:
        raise SystemExit('Regi ruins checks: %d found, expected 3' % n)
    C6.replace_file(d, sfid, sn.build())


def build(src, pieces):
    d = bytearray(src)
    if bytes(d[0x0C:0x10]) != b'CPUE':
        raise SystemExit('not a Platinum (USA) based ROM')
    rep = []
    if 'REGIS' in pieces:
        regis(d, rep)
    if 'STARTERS' in pieces:
        starters(d, rep)
    if 'FOSSILS' in pieces:
        fossils(d, rep)
    fix_header_crc(d)
    return bytes(d), rep


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('rom')
    ap.add_argument('--out')
    ap.add_argument('--report')
    ap.add_argument('--pieces')
    a = ap.parse_args()
    pieces = [x.strip() for x in a.pieces.split(',') if x.strip()] if a.pieces is not None else list(PIECES)
    src = open(a.rom, 'rb').read()
    out, rep = build(src, pieces)
    if a.report:
        json.dump(dict(pieces=pieces, input_sha1=hashlib.sha1(src).hexdigest(), output_sha1=hashlib.sha1(out).hexdigest(),
                       edits=rep), open(a.report, 'w'), indent=1)
    if a.out:
        if os.path.abspath(a.out) == os.path.abspath(a.rom):
            raise SystemExit('refusing to overwrite the input')
        open(a.out, 'wb').write(out)
    print('ok', hashlib.sha1(out).hexdigest(), [r.get('piece') for r in rep])


if __name__ == '__main__':
    main()
