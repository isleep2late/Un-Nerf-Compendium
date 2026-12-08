import argparse, json, os, struct, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from x4lib import *
import planhg
import ndspy.codeCompression as cc

GAMES = {
    'IPKE': dict(name='HeartGold', ver=7, own='a/0/3/7', other='a/1/3/6', over=8,
                 excl=[37, 52, 53, 165, 166, 216, 217, 225, 227, 303, 316]),
    'IPGE': dict(name='SoulSilver', ver=8, own='a/1/3/6', other='a/0/3/7', over=7,
                 excl=[56, 57, 58, 167, 168, 207, 226, 231, 232, 302, 343]),
}
MET_GAME = 0x7A


def ov_plain(d, n):
    h = header(d)
    e = h['ovt9'] + 32 * n
    ovid, ram, size, bss, sinit, send, fid, flag = struct.unpack_from('<8I', d, e)
    s, en = file_span(d, fid)
    data = bytes(d[s:en])
    if flag & 0x01000000:
        data = cc.decompress(data)
    return ram, data


def find_addwild(ram, b):
    hits = []
    for k in range(0, len(b) - 0x40, 2):
        if b[k:k + 2] != b'\xc9\x28':
            continue
        if b[k - 8:k - 4] != b'\x05\x21\x00\x22':
            continue
        get = bl_target(b, k - 4, ram)
        win = range(k, k + 0x30, 2)
        setm = [bl_target(b, q + 4, ram) for q in win if b[q:q + 2] == b'\x70\x21']
        site = [q for q in win if bl_target(b, q, ram) and b[q + 4:q + 6] == b'\xf8\xbd' and b[q - 2:q] == b'\x21\x1c']
        if get and len(setm) == 1 and len(site) == 1:
            hits.append(dict(site=ram + site[0], get=get, set=setm[0], party_add=bl_target(b, site[0], ram)))
    if len(hits) != 1:
        raise SystemExit('addGeneratedMonToBattleSetupParty found %d times' % len(hits))
    return hits[0]


def find_capture(a, ram):
    hits = []
    for o in range(0, len(a) - 12, 2):
        if a[o:o + 2] == bytes([MET_GAME, 0x21]) and a[o - 1] == 0x1C and a[o + 7] == 0x1C and a[o + 8:o + 10] == bytes([MET_GAME + 0x21, 0x21]) and a[o - 3] == 0x4A:
            hits.append(dict(site=ram + o + 2, set_box=bl_target(a, o + 2, ram)))
    if len(hits) != 1:
        raise SystemExit('capture site found %d times' % len(hits))
    return hits[0]


def headers(a):
    best = None
    for st in range(0, len(a) - 24 * 500, 4):
        n = 0
        while st + 24 * (n + 1) <= len(a):
            e = st + 24 * n
            b0, b1, mat = a[e], a[e + 1], struct.unpack_from('<H', a, e + 4)[0]
            if not (b0 < 160 or b0 == 255) or b1 > 200 or mat > 400:
                break
            n += 1
        if n >= 500:
            return st, n
    raise SystemExit('map headers not found')


def analyse(d):
    h = header(d)
    g = GAMES[h['code']]
    own_n = ndspy.narc.NARC(read_file(d, g['own']))
    O = [planhg.parse(f) for f in own_n.files]
    X = [planhg.parse(f) for f in ndspy.narc.NARC(read_file(d, g['other'])).files]
    wo, wx = planhg.wild(O, ()), planhg.wild(X, ())
    if not set(g['excl']) <= wx - wo:
        raise SystemExit('exclusive list does not match the tables')
    excl = {s: g['over'] for s in g['excl']}
    new, recs, missing, lost = planhg.plan(O, [(g['over'], X)], excl, ())
    edits = []
    for i, (a, b) in enumerate(zip(O, new)):
        nb = planhg.build(b)
        if planhg.build(a) != own_n.files[i]:
            raise SystemExit('encounter round trip')
        for o in range(0, 0xC4, 2):
            if nb[o:o + 2] != own_n.files[i][o:o + 2]:
                edits.append((i, o, own_n.files[i][o:o + 2].hex(), nb[o:o + 2].hex()))
    placed = sorted({r['species'] for r in recs})
    return g, new, recs, missing, edits, placed, excl


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rom')
    ap.add_argument('--json', required=True)
    args = ap.parse_args()
    d = bytearray(open(args.rom, 'rb').read())
    h = header(d)
    g, new, recs, missing, edits, placed, excl = analyse(d)
    ram = h['arm9_ram']
    a = bytearray(cc.decompress(bytes(d[h['arm9_off']:h['arm9_off'] + h['arm9_size']])))
    mp = arm9_module_params(a, ram)
    o2ram, o2 = ov_plain(d, 2)
    aw = find_addwild(o2ram, o2)
    cap = find_capture(a, ram)
    cave, lit = find_arena(a, mp, ram)
    tab = b''.join(struct.pack('<H', s) for s in placed) + b'\0\0'
    tab += b'\0' * ((-len(tab)) % 4)
    with tempfile.TemporaryDirectory() as work:
        code, syms, dis = compile_cave(os.path.join(HERE, 'src', 'x4.c'), cave,
                                       dict(MET_GAME=MET_GAME, ORIGIN=g['over'], GetMonData=aw['get'], SetMonData=aw['set'],
                                            Party_AddMon=aw['party_add'], SetBoxMonData=cap['set_box']), tab, work)
    st, n = headers(a)
    hdr = [(a[st + 24 * k], a[st + 24 * k + 18]) for k in range(n)]
    out = dict(ov=2, game=g['name'], code=h['code'], ver=g['ver'], placed=placed, missing=missing, origin={str(s): excl[s] for s in placed},
               records=recs, edits=edits, narc=g['own'], cave=cave, arena_literal=ram + lit, blob=code.hex(), x4_add=syms['x4_add'],
               x4_cap=syms['x4_cap'], addwild=aw, capture=cap, met=MET_GAME, headers=hdr,
               site_ov2=dict(addr=aw['site'], old=o2[aw['site'] - o2ram:aw['site'] - o2ram + 4].hex(), new=bl(aw['site'], syms['x4_add']).hex()),
               site_arm9=dict(addr=cap['site'], old=bytes(a[cap['site'] - ram:cap['site'] - ram + 4]).hex(), new=bl(cap['site'], syms['x4_cap']).hex()))
    json.dump(out, open(args.json, 'w'), indent=1)
    print('%s: placed %d species in %d slots (%d byte edits), missing %s, cave %X, blob %d bytes' % (
        g['name'], len(placed), len(recs), len(edits), missing, cave, len(code)))


if __name__ == '__main__':
    main()
