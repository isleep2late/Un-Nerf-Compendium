#!/usr/bin/env python3
import hashlib
import os
import shutil
import struct
import sys

CLEAN = {
    'p': '30f5cd54b1a5dc1593f1958d5b79f0023491bdab',
    'e': 'e266ba60df9a36972594ec2b04d43beacc90130a',
}

EDITS = [
    ('p', 0x6CC4, 16, 15),
    ('p', 0x6CAC, 10, 69),
    ('p', 0x511C, 16, 69),
    ('p', 0x4F4C, 16, 69),
    ('p', 0x4DC4, 16, 69),
    ('p', 0x4C3C, 21, 23),
    ('p', 0x492C, 21, 23),
    ('p', 0x4724, 16, 37),
    ('p', 0x4594, 16, 37),
    ('p', 0x43CC, 16, 37),
    ('p', 0x436C, 59, 38),
    ('p', 0x4224, 16, 37),
    ('p', 0x4218, 19, 38),
    ('p', 0x38AC, 16, 69),
    ('p', 0x38A0, 17, 70),
    ('p', 0x36D4, 16, 69),
    ('p', 0x36C8, 17, 70),
    ('p', 0x34FC, 16, 69),
    ('p', 0x34F0, 17, 70),
    ('p', 0x34E4, 128, 127),
    ('p', 0x335C, 16, 69),
    ('p', 0x3350, 17, 70),
    ('p', 0x3338, 48, 127),
    ('p', 0x23F4, 19, 69),
    ('p', 0x23E8, 20, 70),
    ('p', 0x23DC, 16, 71),
    ('p', 0x1E94, 16, 69),
    ('p', 0x1E70, 54, 52),
    ('p', 0x1CE4, 16, 69),
    ('p', 0x1CC0, 54, 52),
    ('p', 0x10D4, 19, 109),
    ('p', 0x10C8, 20, 110),
    ('p', 0xF74, 19, 109),
    ('p', 0xF68, 20, 110),
    ('p', 0xE14, 19, 109),
    ('p', 0xE08, 20, 110),
    ('p', 0xCB4, 19, 109),
    ('p', 0xCA8, 20, 110),
    ('e', 0x6CC4, 16, 12),
    ('e', 0x6CAC, 10, 43),
    ('e', 0x511C, 16, 43),
    ('e', 0x4F4C, 16, 43),
    ('e', 0x4DC4, 16, 43),
    ('e', 0x4C3C, 21, 56),
    ('e', 0x4C30, 19, 27),
    ('e', 0x4934, 21, 56),
    ('e', 0x4910, 54, 27),
    ('e', 0x4734, 16, 58),
    ('e', 0x45A4, 16, 58),
    ('e', 0x43DC, 16, 58),
    ('e', 0x4234, 16, 58),
    ('e', 0x38BC, 16, 43),
    ('e', 0x38B0, 17, 44),
    ('e', 0x36E4, 16, 43),
    ('e', 0x36D8, 17, 44),
    ('e', 0x350C, 16, 43),
    ('e', 0x3500, 17, 44),
    ('e', 0x34F4, 128, 123),
    ('e', 0x336C, 16, 43),
    ('e', 0x3360, 17, 44),
    ('e', 0x3348, 48, 123),
    ('e', 0x2404, 19, 43),
    ('e', 0x23F8, 20, 44),
    ('e', 0x23EC, 16, 45),
    ('e', 0x1EA4, 16, 43),
    ('e', 0x1CEC, 16, 43),
    ('e', 0x10D4, 19, 88),
    ('e', 0x10C8, 20, 89),
    ('e', 0xF74, 19, 88),
    ('e', 0xF68, 20, 89),
    ('e', 0xE14, 19, 88),
    ('e', 0xE08, 20, 89),
    ('e', 0xCB4, 19, 88),
    ('e', 0xCA8, 20, 89),
]


def patch(kind, data):
    d = bytearray(data)
    n = 0
    for k, off, old, new in EDITS:
        if k != kind:
            continue
        cur = struct.unpack_from('<i', d, off)[0]
        if cur == new:
            continue
        if cur != old:
            raise SystemExit('refusing: unexpected species %d at 0x%X' % (cur, off))
        struct.pack_into('<i', d, off, new)
        n += 1
    return bytes(d), n


def main(argv):
    if not argv:
        print('usage: lgpe_catch_every.py <romfs>/bin/field/param/encount/encount_data_p.bin <romfs>/bin/field/param/encount/encount_data_e.bin')
        return 1
    for path in argv:
        name = os.path.basename(path)
        if name not in ('encount_data_p.bin', 'encount_data_e.bin'):
            raise SystemExit('refusing: %s is not encount_data_p.bin or encount_data_e.bin' % path)
        kind = name[-5]
        data = open(path, 'rb').read()
        if hashlib.sha1(data).hexdigest() != CLEAN[kind]:
            out, n = patch(kind, data)
            if n:
                raise SystemExit('refusing: %s is not the clean 1.0.2 file' % path)
            print(path, 'already patched, left unchanged')
            continue
        out, n = patch(kind, data)
        if not os.path.exists(path + '.bak'):
            shutil.copyfile(path, path + '.bak')
        open(path, 'wb').write(out)
        print(path, 'slots changed:', n, 'sha1', hashlib.sha1(out).hexdigest())
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
