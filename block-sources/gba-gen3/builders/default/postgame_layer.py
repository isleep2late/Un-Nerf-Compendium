import argparse, hashlib, sys

SITES = {
    "emerald": {"man": 0x276B03, "pgEntry": 0x08E402B4, "orig": (0xE4D0E0, bytes.fromhex("260d80f801")), "flags": [(0xE40388, 0x1D, 0x864)]},
    "firered": {"man": 0x1BB1D2, "pgEntry": 0x08C80440 + 14, "orig": (0xC940AD, b"\x05" + (0x081BB1D2 + 14).to_bytes(4, "little")), "flags": [(0xC8045B, 0x2A7, 0x84B), (0xC80464, 0x2A8, 0x84A), (0xC8046D, 0x3D8, 0x82C)]},
    "leafgreen": {"man": 0x1BB1AE, "pgEntry": 0x08C80440 + 14, "orig": (0xC940AD, b"\x05" + (0x081BB1AE + 14).to_bytes(4, "little")), "flags": [(0xC8045B, 0x2A7, 0x84B), (0xC80464, 0x2A8, 0x84A), (0xC8046D, 0x3D8, 0x82C)]},
    "ruby": None,
    "sapphire": None,
}


def records(p):
    k, out = 5, []
    while p[k:k + 3] != b"EOF":
        o = int.from_bytes(p[k:k + 3], "big")
        n = int.from_bytes(p[k + 3:k + 5], "big")
        if n == 0:
            raise SystemExit("RLE record not supported")
        out.append((o, p[k + 5:k + 5 + n]))
        k += 5 + n
    return out


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("game", choices=sorted(SITES))
    ap.add_argument("--base", required=True)
    ap.add_argument("--postgame", required=True)
    ap.add_argument("--pre", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rom = bytearray(open(a.base, "rb").read())
    pre = open(a.pre, "rb").read()
    s = SITES[a.game]
    skipped = 0
    for o, d in records(open(a.postgame, "rb").read()):
        if s and o == s["man"]:
            skipped += 1
            continue
        if rom[o:o + len(d)] != pre[o:o + len(d)] and rom[o:o + len(d)] != d:
            raise SystemExit("record 0x%X: the default changed these bytes" % o)
        rom[o:o + len(d)] = d
    if s:
        if skipped != 1:
            raise SystemExit("Mystery Gift man record not found")
        at, want = s["orig"]
        if bytes(rom[at:at + len(want)]) != want:
            raise SystemExit("events layer fallback at 0x%X holds %s" % (at, rom[at:at + len(want)].hex()))
        rom[at:at + 5] = b"\x05" + s["pgEntry"].to_bytes(4, "little")
        for at, old, new in s.get("flags", []):
            if int.from_bytes(rom[at:at + 2], "little") != old:
                raise SystemExit("flag check at 0x%X" % at)
            rom[at:at + 2] = new.to_bytes(2, "little")
    open(a.out, "wb").write(rom)
    print(a.game, hashlib.sha1(rom).hexdigest())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
