#!/usr/bin/env python3
"""Diamond / Pearl (USA): the post-game Spear Pillar encounter gives the other version's dragon when the own one is in the party.

    python3 other_dragon.py <in.nds> <out.nds>

Script file 230 (Spear Pillar): the helper that sets the dragon's overworld sprite (variable 0x4021) and the species choice of
the post-game encounter script follow the same rule. The origin game comes from the catch-every table (exclusives4.py, static).
"""
import hashlib, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'postgame', 'dp'))
import dpscript as D
import romfs

FILE = 230
RETAIL_HEADER = 0x38
SPRITE = 0x86
PICK = 0x1E8
CALLS = (0x1209, 0x1221, 0x123D, 0x128D)
DIALGA, PALKIA = 0x1E3, 0x1E4
SPR_DIALGA, SPR_PALKIA = 0x9A, 0x9B


def rel(at, dst):
    return struct.pack('<i', dst - (at + 4))


def header_len(b):
    p = 0
    while struct.unpack_from('<H', b, p)[0] != 0xFD13:
        p += 4
    return p


def patch(b):
    b = bytearray(b)
    sh = header_len(b) - RETAIL_HEADER
    sprite, pick, calls = SPRITE + sh, PICK + sh, tuple(c + sh for c in CALLS)
    if bytes(b[sprite:sprite + 6]) != struct.pack('<3H', 0x28, 0x4021, SPR_DIALGA):
        raise SystemExit('Spear Pillar sprite helper is not the retail one')
    for c in calls:
        if bytes(b[c:c + 6]) != struct.pack('<H', 0x1A) + rel(c + 2, pick):
            raise SystemExit('Spear Pillar call at %X is not the retail one' % c)
    a = D.Asm()
    a.label('sprite').setvar(0x4021, SPR_DIALGA).h(0x246, 0x4000).cmpvar(0x4000, 10).goto_if(1, 'd')
    a.setvar(0x4021, SPR_PALKIA).cmpvar(0x4098, 5).goto_if(5, 'r')
    a.h(0x1C0, 0x4000, PALKIA).cmpvar(0x4000, 0).goto_if(1, 'r')
    a.setvar(0x4021, SPR_DIALGA).ret()
    a.label('d').cmpvar(0x4098, 5).goto_if(5, 'r')
    a.h(0x1C0, 0x4000, DIALGA).cmpvar(0x4000, 0).goto_if(1, 'r')
    a.setvar(0x4021, SPR_PALKIA)
    a.label('r').ret()
    a.label('pick').h(0x29, 0x8004, 0x8005).cmpvar(0x4021, SPR_DIALGA).goto_if(1, 'p')
    a.h(0x29, 0x8004, 0x8006)
    a.label('p').ret()
    b, base = D.append_code(b, a)
    b[sprite:sprite + 6] = struct.pack('<H', 0x16) + rel(sprite + 2, base + a.labels['sprite'])
    for c in calls:
        b[c:c + 6] = struct.pack('<H', 0x1A) + rel(c + 2, base + a.labels['pick'])
    return bytes(b)


def main():
    src, dst = sys.argv[1], sys.argv[2]
    rom = bytearray(open(src, 'rb').read())
    if bytes(rom[0x0C:0x10]) not in (b'ADAE', b'APAE'):
        raise SystemExit('not Diamond/Pearl USA')
    fid = romfs.fnt_lookup(rom, 'fielddata/script/scr_seq_release.narc')
    s, e = romfs.fat_entry(rom, fid)
    files, btnf, head = romfs.narc_unpack(bytes(rom[s:e]))
    files = list(files)
    files[FILE] = patch(files[FILE])
    rom, where = romfs.replace_file(bytes(rom), fid, romfs.narc_pack(files, btnf, head))
    open(dst, 'wb').write(rom)
    print('OTHERDRAGON file %d: %d bytes, archive at 0x%X, sha1 %s' % (FILE, len(files[FILE]), where, hashlib.sha1(rom).hexdigest()))


if __name__ == '__main__':
    main()
