import sys, os, struct, zlib, hashlib, argparse

NOP = b"\x00\x00\x00\x00"
JR_RA = bytes.fromhex("03e00008")
MOVE_V0_ZERO = bytes.fromhex("00001025")

SPECIES_TABLE_STRIDE = 0x1C
SPECIES_FLAG_OFF = 8
CUP_BITS_ALL = 0x1F

SIG_DUPCHECK = bytes.fromhex("90a6000424830030" "54c0000490620004" "03e0000800001025")
SIG_LEVEL = bytes.fromhex("90820024" "87aa002a" "0049082a" "14200004" "0142082a" "54200003")
SIG_SUM = bytes.fromhex("27bdffe8" "27a30008" "00001025" "240503e7")
SIG_PICK3 = bytes.fromhex("8c8e001c" "00001025" "3c0b8481" "91cf0000" "31f80002")

SEEDS = {"6101/6102": 0xF8CA4DDC, "6103": 0xA3886759, "6105": 0xDF26F436, "6106": 0x1FEA617A}


def rol(v, n):
    n &= 31
    return ((v << n) | (v >> (32 - n))) & 0xFFFFFFFF


def n64_crc(rom, cic):
    seed = SEEDS[cic]
    t1 = t2 = t3 = t4 = t5 = t6 = seed
    data = rom[0x1000:0x1000 + 0x100000]
    words = struct.unpack(">%dI" % (len(data) // 4), data)
    bc = rom[0x40:0x1000]
    for i, d in enumerate(words):
        if (t6 + d) & 0xFFFFFFFF < t6:
            t4 = (t4 + 1) & 0xFFFFFFFF
        t6 = (t6 + d) & 0xFFFFFFFF
        t3 ^= d
        r = rol(d, d & 0x1F)
        t5 = (t5 + r) & 0xFFFFFFFF
        if t2 > d:
            t2 ^= r
        else:
            t2 ^= t6 ^ d
        if cic == "6105":
            t1 = (t1 + (struct.unpack(">I", bc[0x710 + (i * 4 & 0xFF):0x714 + (i * 4 & 0xFF)])[0] ^ d)) & 0xFFFFFFFF
        else:
            t1 = (t1 + (t5 ^ d)) & 0xFFFFFFFF
    if cic == "6103":
        return (t6 ^ t4) + t3 & 0xFFFFFFFF, (t5 ^ t2) + t1 & 0xFFFFFFFF
    if cic == "6106":
        return (t6 * t4 + t3) & 0xFFFFFFFF, (t5 * t2 + t1) & 0xFFFFFFFF
    return t6 ^ t4 ^ t3, t5 ^ t2 ^ t1


def detect_cic(rom):
    want = struct.unpack(">II", rom[0x10:0x18])
    for cic in SEEDS:
        if n64_crc(rom, cic) == want:
            return cic, 0
    for cic in SEEDS:
        c = n64_crc(rom, cic)
        if c[0] == want[0]:
            return cic, (want[1] - c[1]) & 0xFFFFFFFF
    raise SystemExit("could not match header CRC with any CIC seed")


def find_one(rom, sig, name, start=0):
    i = rom.find(sig, start)
    if i < 0:
        raise SystemExit("signature not found: " + name)
    if rom.find(sig, i + 1) >= 0:
        raise SystemExit("signature not unique: " + name)
    return i


def find_s1_species_table(rom):
    hits = []
    for b in range(0, 0x100000 - 152 * SPECIES_TABLE_STRIDE, 4):
        e1 = rom[b + SPECIES_TABLE_STRIDE: b + SPECIES_TABLE_STRIDE + 8]
        if e1[0] != 0x80 or e1[4] != 0x80:
            continue
        ok = True
        for s in (1, 25, 150, 151):
            o = b + s * SPECIES_TABLE_STRIDE
            if rom[o] != 0x80 or rom[o + 4] != 0x80:
                ok = False
                break
        if not ok:
            continue
        f = [rom[b + s * SPECIES_TABLE_STRIDE + SPECIES_FLAG_OFF] for s in range(1, 152)]
        if f[149] == 0x20 and f[150] == 0x20 and f[0] == 0x3D and f[24] == 0x3F and all(x & 0x20 for x in f):
            hits.append(b)
    if len(hits) != 1:
        raise SystemExit("species cup-flag table not uniquely found: %r" % hits)
    return hits[0]


def patch_s1(rom, levels):
    out = bytearray(rom)
    log = []
    tb = find_s1_species_table(rom)
    for s in (150, 151):
        o = tb + s * SPECIES_TABLE_STRIDE + SPECIES_FLAG_OFF
        old = out[o]
        out[o] = old | CUP_BITS_ALL
        log.append("species flags #%d @0x%X %02X->%02X" % (s, o, old, out[o]))
    fn = find_one(rom, SIG_DUPCHECK, "species clause function")
    n = 0
    for o in range(fn, fn + 0x200, 4):
        w = struct.unpack(">I", rom[o:o + 4])[0]
        nx = struct.unpack(">I", rom[o + 4:o + 8])[0]
        if (w >> 26) == 0x20 and ((w >> 21) & 31) == 8 and (w & 0xFFFF) == 1 and (nx >> 26) == 5 and (nx & 0x1F0000) == 0 and ((nx >> 21) & 31) == ((w >> 16) & 31):
            out[o + 4:o + 8] = NOP
            log.append("species clause branch @0x%X %08X->NOP" % (o + 4, nx))
            n += 1
    if n != 6:
        raise SystemExit("expected 6 species-clause branches, got %d" % n)
    if levels:
        hits = []
        lv = rom.find(SIG_LEVEL)
        while lv >= 0:
            hits.append(lv)
            lv = rom.find(SIG_LEVEL, lv + 1)
        if len(hits) != 2:
            raise SystemExit("expected 2 level range checks, got %d" % len(hits))
        for lv in hits:
            out[lv + 12:lv + 16] = NOP
            out[lv + 20:lv + 24] = NOP
            log.append("level range branches @0x%X,0x%X ->NOP" % (lv + 12, lv + 20))
        pk = find_one(rom, SIG_PICK3, "battle pick level sum")
        out[pk:pk + 8] = JR_RA + MOVE_V0_ZERO
        log.append("battle pick level sum @0x%X -> return 0" % pk)
        sm = find_one(rom, SIG_SUM, "level sum check")
        out[sm:sm + 8] = JR_RA + MOVE_V0_ZERO
        log.append("level sum function @0x%X -> return 0" % sm)
    return out, log


def write_crc(out, cic, delta):
    c1, c2 = n64_crc(out, cic)
    out[0x10:0x18] = struct.pack(">II", c1, (c2 + delta) & 0xFFFFFFFF)


def bps_num(v):
    r = bytearray()
    while True:
        x = v & 0x7F
        v >>= 7
        if v == 0:
            r.append(0x80 | x)
            return bytes(r)
        r.append(x)
        v -= 1


def make_bps(src, dst):
    assert len(src) == len(dst)
    p = bytearray(b"BPS1") + bps_num(len(src)) + bps_num(len(dst)) + bps_num(0)
    i = 0
    n = len(dst)
    while i < n:
        j = i
        while j < n and src[j] == dst[j]:
            j += 1
        if j > i:
            p += bps_num(((j - i - 1) << 2) | 0)
            i = j
            continue
        while j < n and src[j] != dst[j]:
            j += 1
        p += bps_num(((j - i - 1) << 2) | 1) + dst[i:j]
        i = j
    crc = lambda b: zlib.crc32(b) & 0xFFFFFFFF
    p += struct.pack("<II", crc(src), crc(dst))
    p += struct.pack("<I", crc(p))
    return bytes(p)


def make_ips(src, dst):
    p = bytearray(b"PATCH")
    i = 0
    n = len(dst)
    while i < n:
        if src[i] == dst[i]:
            i += 1
            continue
        j = i
        while j < n and src[j] != dst[j] and j - i < 0xFFFF:
            j += 1
        if i > 0xFFFFFF:
            return None
        if i == 0x454F46:
            i -= 1
        p += struct.pack(">I", i)[1:] + struct.pack(">H", j - i) + dst[i:j]
        i = j
    p += b"EOF"
    return bytes(p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clean")
    ap.add_argument("outdir")
    ap.add_argument("--levels", action="store_true")
    a = ap.parse_args()
    rom = open(a.clean, "rb").read()
    if rom[:4] != b"\x80\x37\x12\x40":
        raise SystemExit("not a big-endian .z64")
    cic, delta = detect_cic(rom)
    name = os.path.splitext(os.path.basename(a.clean))[0]
    out, log = patch_s1(rom, a.levels)
    write_crc(out, cic, delta)
    tag = "[Un-Nerf Levels UNTESTED]" if a.levels else "[Un-Nerf UNTESTED]"
    os.makedirs(a.outdir, exist_ok=True)
    base = os.path.join(a.outdir, "%s %s" % (name, tag))
    open(base + ".z64", "wb").write(out)
    open(base + ".bps", "wb").write(make_bps(rom, bytes(out)))
    ips = make_ips(rom, bytes(out))
    if ips:
        open(base + ".ips", "wb").write(ips)
    print("CIC", cic, "crc2 header delta 0x%X" % delta)
    for l in log:
        print(l)
    print("in  md5", hashlib.md5(rom).hexdigest())
    print("out md5", hashlib.md5(out).hexdigest(), "sha1", hashlib.sha1(out).hexdigest())


if __name__ == "__main__":
    main()
