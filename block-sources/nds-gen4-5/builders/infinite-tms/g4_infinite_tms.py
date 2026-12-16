import hashlib, importlib.util, struct, sys

TMS = struct.pack("<5H", 264, 337, 352, 347, 46)


def bl_target(d, o):
    a, b = struct.unpack_from("<HH", d, o)
    if a >> 11 != 0x1E or b >> 11 != 0x1F:
        return None
    off = ((a & 0x7FF) << 12) | ((b & 0x7FF) << 1)
    if off & 0x400000:
        off -= 0x800000
    return o + 4 + off


def find(d, base):
    t = d.find(TMS)
    assert t > 0 and d.find(TMS, t + 1) < 0
    refs = []
    for k in (0, 92 * 2):
        lit = struct.pack("<I", t + base + k)
        p = d.find(lit)
        while p > 0:
            refs.append(p)
            p = d.find(lit, p + 1)
    calls = {}
    for o in range(0, len(d) - 4, 2):
        tg = bl_target(d, o)
        if tg is not None and any(0 < r - tg < 0x40 for r in refs):
            calls.setdefault(tg, []).append(o)
    out = []
    for tg, cs in calls.items():
        for o in cs:
            cmpi, br = struct.unpack_from("<HH", d, o + 4)
            if cmpi == 0x2800 and br >> 8 == 0xD1:
                skip = o + 6 + 4 + 2 * (br & 0xFF)
                if skip - (o + 8) <= 24 and any(bl_target(d, q) is not None for q in range(o + 8, skip, 2)):
                    out.append((o + 6, tg, len(cs)))
    return out


def patch(hgss_tool, inp, outp):
    spec = importlib.util.spec_from_file_location("hgss_unnerf", hgss_tool)
    H = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(H)
    src = open(inp, "rb").read()
    d = bytearray(src)
    m = H.load(d, "arm9")
    s = find(bytes(m["data"]), m["ram"])
    assert len(s) == 1, s
    o, tg, n = s[0]
    m["data"][o + 1] = 0xE0
    fat, fatsz = H.u32(src, 0x48), H.u32(src, 0x4C)
    starts = sorted(a for a, b in (struct.unpack_from("<2I", src, fat + 8 * i) for i in range(fatsz // 8)) if b > a)
    note = H.repack(d, "arm9", m, starts)
    if d[:0x15E] != src[:0x15E]:
        struct.pack_into("<H", d, 0x15E, H.crc16(d[:0x15E]))
    m2 = H.load(d, "arm9")
    assert bytes(m2["data"]) == bytes(m["data"])
    open(outp, "wb").write(d)
    print(outp, "branch %08X" % (o + m["ram"]), "IsHMMove %08X callers %d" % (tg + m["ram"], n), note, hashlib.sha1(d).hexdigest())


if __name__ == "__main__":
    patch(sys.argv[1], sys.argv[2], sys.argv[3])
