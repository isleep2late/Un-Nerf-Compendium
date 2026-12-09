import argparse, json, os, struct, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from x4lib import *
import plan4

ENC = 'fielddata/encountdata/%s_enc_data.narc'
GAMES = {
    'ADAE': dict(name='Diamond', ver=10, met=0x79, own='d', others=[(11, 'p')], honey=[2, 3, 4], ohoney={11: [5, 6, 7]}, static={484: 11}),
    'APAE': dict(name='Pearl', ver=11, met=0x79, own='p', others=[(10, 'd')], honey=[5, 6, 7], ohoney={10: [2, 3, 4]}, static={483: 10}),
    'CPUE': dict(name='Platinum', ver=12, met=0x7A, own='pl', others=[(10, 'd'), (11, 'p')], honey=[2, 3, 4], ohoney={10: [2, 3, 4], 11: [5, 6, 7]}),
}
PT_SHARED = sorted(set(range(0, 60)) | set(range(63, 80)) | set(range(106, 183)))


def narc_tables(d, tag):
    n = ndspy.narc.NARC(read_file(d, ENC % tag))
    return n, [plan4.parse(f) for f in n.files]


def ints(b):
    return list(struct.unpack('<%di' % (len(b) // 4), b))


def find_addwild(d):
    o6 = overlay(d, 6)
    b = bytes(d[o6['off']:o6['end']])
    hits = []
    for k in range(0, len(b) - 4, 4):
        if b[k:k + 4] != bytes.fromhex('a6010000'):
            continue
        for p in range(max(0, k - 0x100), k, 2):
            if b[p + 1] == 0x49 and ((p + 4) & ~3) + b[p] * 4 == k:
                win = range(p, min(k, p + 0x90), 2)
                getm = [bl_target(b, q, o6['ram']) for q in range(p - 8, p, 2) if b[q:q + 2] == b'\x05\x21' and bl_target(b, q + 4, o6['ram'])]
                getm = [bl_target(b, q + 4, o6['ram']) for q in range(p - 8, p, 2) if b[q:q + 2] == b'\x05\x21' and bl_target(b, q + 4, o6['ram'])]
                setm = [bl_target(b, q + 4, o6['ram']) for q in win if b[q:q + 2] == b'\x70\x21' and bl_target(b, q + 4, o6['ram'])]
                site = [q for q in win if bl_target(b, q, o6['ram']) and b[q + 4:q + 8] == bytes.fromhex('03b0f0bd')]
                if len(getm) == 1 and len(setm) == 1 and len(site) == 1:
                    hits.append(dict(site=o6['ram'] + site[0], site_off=o6['off'] + site[0], party_add=bl_target(b, site[0], o6['ram']),
                                     get=getm[0], set=setm[0]))
    if len(hits) != 1:
        raise SystemExit('AddWildMonToParty found %d times' % len(hits))
    return hits[0]


def find_capture(a, ram, met):
    hits = []
    for o in range(0, len(a) - 12, 2):
        if a[o:o + 2] == bytes([met, 0x21]) and a[o - 1] == 0x1C and a[o + 7] == 0x1C and a[o + 8:o + 10] == bytes([met + 0x21, 0x21]) and a[o - 3] == 0x4A:
            t = bl_target(a, o + 2, ram)
            if t:
                hits.append(dict(site=ram + o + 2, set_box=t))
    if len(hits) != 1:
        raise SystemExit('capture MET_GAME site found %d times' % len(hits))
    return hits[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rom')
    ap.add_argument('--out', required=True)
    ap.add_argument('--report')
    args = ap.parse_args()
    d = bytearray(open(args.rom, 'rb').read())
    h = header(d)
    g = GAMES.get(h['code'])
    if not g:
        raise SystemExit('not Diamond, Pearl or Platinum (USA): %s' % h['code'])
    ram = h['arm9_ram']
    a, mp = arm9_plain(d)
    ex = [ints(f) for f in ndspy.narc.NARC(read_file(d, 'arc/encdata_ex.narc')).files]
    common = ex[0] + ex[8] + ex[9] + ex[10]
    own_narc, own = narc_tables(d, g['own'])
    srcs = {v: narc_tables(d, t)[1] for v, t in g['others']}
    w_own = plan4.wild(own, common + sum((ex[i] for i in g['honey']), []))
    w_src = {v: plan4.wild(T, common + sum((ex[i] for i in g['ohoney'][v]), [])) for v, T in srcs.items()}
    cand = set().union(*w_src.values()) - w_own
    if g['own'] == 'pl':
        shared = PT_SHARED
    else:
        shared = range(len(own))
    count = {(s, v): sum(1 for k in shared if s in plan4.species_of(srcs[v][k])) for s in cand for v in srcs}
    excl = {}
    for s in sorted(cand):
        vs = sorted(srcs, key=lambda v: (-count[(s, v)], v))
        excl[s] = vs[0]
    pairs = [(k, [(v, k, srcs[v][k]) for v in sorted(srcs)]) for k in shared]
    new, recs, missing, lost = plan4.plan(own, excl, pairs, common + sum((ex[i] for i in g['honey']), []))
    placed = sorted({r['species'] for r in recs})
    blob = narc_put(read_file(d, ENC % g['own']), {i: plan4.build(t) for i, t in enumerate(new) if t != own[i]})
    if any(plan4.build(t) != own_narc.files[i] for i, t in enumerate(own)):
        raise SystemExit('encounter record round trip failed')
    write_file_same_size(d, ENC % g['own'], blob)
    aw = find_addwild(d)
    cap = find_capture(a, ram, g['met'])
    cave, lit = find_arena(a, mp, ram)
    excl.update(g.get('static', {}))
    listed = placed + sorted(g.get('static', {}))
    origins = sorted({excl[s] for s in listed})
    defs = dict(MET_GAME=g['met'])
    if len(origins) == 1:
        defs['ORIGIN'] = origins[0]
        tab = b''.join(struct.pack('<H', s) for s in listed) + b'\0\0'
        tab += b'\0' * ((-len(tab)) % 4)
    else:
        tab = b''.join(struct.pack('<HH', s, excl[s]) for s in listed) + b'\0\0\0\0'
    with tempfile.TemporaryDirectory() as work:
        code, syms, dis = compile_cave(os.path.join(HERE, 'src', 'x4.c'), cave,
                                       dict(defs, GetMonData=aw['get'], SetMonData=aw['set'], Party_AddMon=aw['party_add'],
                                            SetBoxMonData=cap['set_box']), tab, work)
    co = cap['site'] - ram
    if bl_target(a, co, ram) != cap['set_box']:
        raise SystemExit('capture site moved')
    a[co:co + 4] = bl(cap['site'], syms['x4_cap'])
    info = install_cave(d, a, mp, code, cave, lit)
    if bl_target(d, aw['site_off'], aw['site'] - aw['site_off']) != aw['party_add']:
        raise SystemExit('overlay site moved')
    d[aw['site_off']:aw['site_off'] + 4] = bl(aw['site'], syms['x4_add'])
    fix_header_crc(d)
    open(args.out, 'wb').write(d)
    rep = dict(game=g['name'], met=g['met'], placed=placed, missing=missing, removed_from_tables=lost, origin={str(s): excl[s] for s in listed},
               records=recs, cave=cave, x4_add=syms['x4_add'], x4_cap=syms['x4_cap'], addwild=aw, capture=cap, install=info,
               sha1=sha1(d))
    if args.report:
        json.dump(rep, open(args.report, 'w'), indent=1)
    print('%s: placed %d species in %d slots, missing %s, cave %X (%d bytes), sha1 %s' % (
        g['name'], len(placed), len(recs), missing, cave, info['chunk'], rep['sha1']))


if __name__ == '__main__':
    main()
