#!/usr/bin/env python3
"""Move the DSi (TWL) binaries of a DSi-enhanced Black / White image to the last 512 KiB of the cartridge and raise
the NTR region end (header 0x90/0x92) to them, so the space between the NTR data and the old TWL area can be read
in DS mode.

    python3 twl_move.py <in.nds> <out.nds>
"""
import hashlib, struct, sys

NEW = 0x0FF80000


def u32(b, o):
    return struct.unpack_from('<I', b, o)[0]


def crc16(b):
    c = 0xFFFF
    for x in b:
        c ^= x
        for _ in range(8):
            c = (c >> 1) ^ 0xA001 if c & 1 else c >> 1
    return c


def main():
    src, out = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    if bytes(d[0xC:0x10]) not in (b'IRBO', b'IRAO') or not d[0x12] & 2:
        raise SystemExit('not DSi-enhanced Black / White')
    if len(d) != 0x10000000 or 0x20000 << d[0x14] != 0x10000000:
        raise SystemExit('image is not 256 MiB')
    a9, a9s = u32(d, 0x1C0), u32(d, 0x1CC)
    a7, a7s = u32(d, 0x1D0), u32(d, 0x1DC)
    old = struct.unpack_from('<H', d, 0x90)[0] << 19
    if a9 == NEW:
        raise SystemExit('already moved')
    if old != 0x0C400000 or struct.unpack_from('<H', d, 0x92)[0] << 19 != old or not old <= a9 < a7:
        raise SystemExit('unexpected TWL layout')
    end = struct.unpack_from('<I', d, 0x210)[0]
    if any(x != 0xFF for x in d[NEW:]):
        raise SystemExit('last 512 KiB is not free')
    na7 = NEW + ((a7 - a9 + 0x3FF) & ~0x3FF)
    if na7 + a7s > len(d):
        raise SystemExit('TWL binaries do not fit')
    b9, b7 = bytes(d[a9:a9 + a9s]), bytes(d[a7:a7 + a7s])
    fat, fsz = struct.unpack_from('<II', d, 0x48)
    for i in range(fsz // 8):
        s, e = struct.unpack_from('<II', d, fat + 8 * i)
        if e > s and s >= old and s < end:
            raise SystemExit('file %d lies in the old TWL area' % i)
    d[old:end] = b'\xff' * (end - old)
    d[NEW:NEW + a9s] = b9
    d[na7:na7 + a7s] = b7
    struct.pack_into('<I', d, 0x1C0, NEW)
    struct.pack_into('<I', d, 0x1D0, na7)
    struct.pack_into('<HH', d, 0x90, NEW >> 19, NEW >> 19)
    struct.pack_into('<I', d, 0x210, na7 + a7s)
    struct.pack_into('<H', d, 0x15E, crc16(d[0:0x15E]))
    open(out, 'wb').write(d)
    print('TWL', hex(a9), '->', hex(NEW), hex(a7), '->', hex(na7), hashlib.sha1(d).hexdigest())


if __name__ == '__main__':
    main()
