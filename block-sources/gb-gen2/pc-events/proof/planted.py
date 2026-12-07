#!/usr/bin/env python3
import os
import sys

BANK = 0x79
PLANTS = {
    "norecord": (bytes([0xB6, 0x77, 0xFA]), bytes([0xB6, 0x00, 0xFA])),
    "wrongot": (bytes([0x8F, 0x82, 0x8D, 0x98, 0xA0, 0x50]), bytes([0x8F, 0x82, 0x8D, 0x98, 0xB9, 0x50])),
    "nofullcheck": (bytes([0xFE, 0x06, 0x38]), bytes([0xFE, 0x06, 0x18])),
    "novisitlimit": (bytes([0xA7, 0x28, 0x06, 0x3E, 0x04]), bytes([0xA7, 0x18, 0x06, 0x3E, 0x04])),
}


def plant(src, dst, name):
    rom = bytearray(open(src, "rb").read())
    lo, hi = BANK * 0x4000, (BANK + 1) * 0x4000
    old, new = PLANTS[name]
    hits = [i for i in range(lo, hi - len(old)) if rom[i:i + len(old)] == old]
    if len(hits) != 1:
        raise SystemExit("%s: pattern found %d times in bank $%02x" % (name, len(hits), BANK))
    rom[hits[0]:hits[0] + len(new)] = new
    open(dst, "wb").write(rom)
    print("%s: %s at %06x -> %s" % (name, os.path.basename(src), hits[0], dst))


if __name__ == "__main__":
    src, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    base = os.path.splitext(os.path.basename(src))[0]
    for name in PLANTS:
        plant(src, os.path.join(outdir, "%s-%s.gbc" % (base, name)), name)
