#!/usr/bin/env python3
import shutil
import struct
import sys
import time

ENTRY_TABLE = 0
SPECIES = 0
VERSION_TABLE = 28


def u16(d, o):
    return struct.unpack_from('<H', d, o)[0]


def u32(d, o):
    return struct.unpack_from('<I', d, o)[0]


def fields(d, t):
    vt = t - struct.unpack_from('<i', d, t)[0]
    n = (u16(d, vt) - 4) // 2
    return {i: t + u16(d, vt + 4 + 2 * i) for i in range(n) if u16(d, vt + 4 + 2 * i)}


def entries(d):
    root = u32(d, 0)
    rf = fields(d, root)
    vo = rf[ENTRY_TABLE] + u32(d, rf[ENTRY_TABLE])
    return [vo + 4 + 4 * k + u32(d, vo + 4 + 4 * k) for k in range(u32(d, vo))]


def version_flags(d, t):
    f = fields(d, t)
    if VERSION_TABLE not in f:
        return None
    p = f[VERSION_TABLE] + u32(d, f[VERSION_TABLE])
    v = fields(d, p)
    return tuple(bool(d[v[i]]) if i in v else False for i in (0, 1))


def patch(d):
    d = bytearray(d)
    ents = entries(d)
    flags = [version_flags(d, t) for t in ents]
    if not ents or None in flags or (True, True) not in flags:
        raise SystemExit('refusing: not an SV pokedata table with a both-version control entry')
    targets = [t for t in ents if version_flags(d, t) in ((True, False), (False, True))]
    while len(d) % 4:
        d.append(0)
    vt = len(d)
    d += struct.pack('<HHHH', 8, 8, 4, 5)
    tbl = len(d)
    d += struct.pack('<i', tbl - vt) + b'\x01\x01\x00\x00'
    for t in targets:
        fo = fields(d, t)[VERSION_TABLE]
        struct.pack_into('<I', d, fo, tbl - fo)
    return bytes(d), targets


def summary(d):
    c = {}
    for t in entries(d):
        c[version_flags(d, t)] = c.get(version_flags(d, t), 0) + 1
    return c



def main(argv):
    if not argv:
        print('usage: sv_catch_every.py <pokedata_array.bin> [more files] | --check <file>')
        return 1
    if argv[0] == '--check':
        for p in argv[1:]:
            print(p, summary(open(p, 'rb').read()))
        return 0
    for p in argv:
        d = open(p, 'rb').read()
        before = summary(d)
        out, targets = patch(d)
        if not targets:
            print('%s: already open, nothing to do' % p)
            continue
        after = summary(out)
        if after.get((True, False)) or after.get((False, True)):
            raise SystemExit('refusing: exclusives remain after patch')
        if sum(before.values()) != sum(after.values()):
            raise SystemExit('refusing: entry count changed')
        bak = '%s.%s.bak' % (p, time.strftime('%Y%m%d-%H%M%S'))
        shutil.copyfile(p, bak)
        open(p, 'wb').write(out)
        print('%s: %d version-exclusive spawn entries opened to both versions; before %s after %s' % (p, len(targets), before, after))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
