#!/usr/bin/env python3
import json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dpscript as D
import romfs
import build_postgame as B


def main():
    rom = open(sys.argv[1], 'rb').read()
    rep = json.load(open(sys.argv[2]))
    root = os.path.expanduser('~/AI/pret/pokediamond')
    fid = romfs.fnt_lookup(rom, 'fielddata/script/scr_seq_release.narc')
    s, e = romfs.fat_entry(rom, fid)
    files, _, _ = romfs.narc_unpack(rom[s:e])
    if romfs.crc16(rom[:0x15E]) != romfs.u16(rom, 0x15E):
        raise SystemExit('header CRC wrong')
    maps = D.maps(root)
    a9o = romfs.u32(rom, 0x20)
    orig = [open(D.scr_path(i, root), 'rb').read() for i in range(1051)]
    _, edits, _ = B.plan(root, orig)
    bad = 0
    for mid, ed in sorted(edits.items()):
        m = ed['map']
        o = a9o + 0x0EEDBC + 24 * mid
        scr, ini = struct.unpack_from('<HH', rom, o + 4)
        ents, _ = D.init_entries(files[ini])
        t2 = [x for x in ents if x[0] == 2]
        if not t2:
            print('FAIL no OnTransition', m['name'])
            bad += 1
            continue
        b = files[scr]
        offs, _ = D.script_offsets(b)
        d = D.disasm(b, offs[t2[0][1] - 1])
        cl = [a[0] for p, (c, n, a) in sorted(d.items()) if c == 0x1F]
        if any(c == 'BAD' or n == 'BAD' for c, n, a in d.values()):
            print('FAIL bad opcode', m['name'])
            bad += 1
        want = list(ed['clear']) + ([0x1DC] if 'cyrus' in ed['extra'] else [])
        cs, ws = set(cl), set(want)
        if ws - cs or (cs - ws) - orig_clears(orig, m):
            print('FAIL clear set', m['name'], [hex(x) for x in cl], [hex(x) for x in want])
            bad += 1
        nbad = sum(1 for oo in offs if any(n == 'BAD' for c, n, a in D.disasm(b, oo).values()))
        ob = orig[scr] if scr < len(orig) else orig[368]
        ooffs, _ = D.script_offsets(ob)
        obad = sum(1 for oo in ooffs if any(n == 'BAD' for c, n, a in D.disasm(ob, oo).values()))
        if nbad > obad:
            print('FAIL unparsable script in file %d after edit (%s)' % (scr, m['name']))
            bad += 1
    b = files[373]
    offs, _ = D.script_offsets(b)
    for oo in offs:
        dd = D.disasm(b, oo)
        if any(n == 'BAD' for c, n, a in dd.values()):
            print('FAIL deliveryman script unparsable')
            bad += 1
    print('verify: %d edited maps, %d failures' % (len(edits), bad))
    sys.exit(1 if bad else 0)


def orig_clears(orig, m):
    b = orig[m['scr']]
    offs, _ = D.script_offsets(b)
    ents, _ = D.init_entries(orig[m['ini']])
    o2 = [x for x in ents if x[0] == 2]
    if not o2:
        return set()
    d = D.disasm(b, offs[o2[0][1] - 1])
    return {a[0] for c, n, a in d.values() if c == 0x1F}


if __name__ == '__main__':
    main()
