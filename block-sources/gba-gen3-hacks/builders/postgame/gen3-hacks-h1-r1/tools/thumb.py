"""Small Thumb (ARMv4T) decoders used by the semantic site scanners."""
import struct
GBA = 0x08000000


def hw(rom, o):
    return struct.unpack_from("<H", rom, o)[0]


def bl_target(rom, o):
    h1, h2 = struct.unpack_from("<HH", rom, o)
    if (h1 & 0xF800) != 0xF000 or (h2 & 0xF800) != 0xF800:
        return None
    off = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
    if off & 0x400000:
        off -= 0x800000
    return o + 4 + off


def ldr_lit(rom, o):
    """(reg, literal offset) when the halfword at o is LDR Rd,[PC,#imm]."""
    h = hw(rom, o)
    if (h & 0xF800) != 0x4800:
        return None
    return (h >> 8) & 7, ((o + 4) & ~3) + (h & 0xFF) * 4


def cmp_imm(h):
    """(reg, imm) when h is CMP Rn,#imm8."""
    if (h & 0xF800) == 0x2800:
        return (h >> 8) & 7, h & 0xFF
    return None


def movs_imm(h):
    if (h & 0xF800) == 0x2000:
        return (h >> 8) & 7, h & 0xFF
    return None


def lsls_imm(h):
    """(rd, rm, shift) for LSLS Rd,Rm,#imm5."""
    if (h & 0xF800) == 0x0000 and h != 0:
        return h & 7, (h >> 3) & 7, (h >> 6) & 0x1F
    return None


def calls_to(rom, targets, lo=0, hi=None, veneer_scan=8):
    """return-point offsets of calls to any ROM offset in targets: direct BL, or LDR Rx,=f|1 followed by
    BL to a 'bx Rx' veneer or by 'mov lr,pc; bx Rx' / 'bl' within veneer_scan halfwords."""
    hi = hi or len(rom) - 4
    tset = set(targets)
    tlit = {struct.pack("<I", GBA + t + 1) for t in targets}
    out = {}
    import numpy as np
    a = np.frombuffer(rom[:len(rom) // 2 * 2], dtype="<u2").astype(np.int64)
    h1 = a[:-1]
    h2 = a[1:]
    ok = ((h1 & 0xF800) == 0xF000) & ((h2 & 0xF800) == 0xF800)
    off = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
    off = np.where(off & 0x400000, off - 0x800000, off)
    pos = np.arange(len(h1), dtype=np.int64) * 2
    tgt = pos + 4 + off
    idx = np.nonzero(ok & np.isin(tgt, np.array(sorted(tset), dtype=np.int64)) & (pos >= lo) & (pos < hi))[0]
    for i in idx:
        o = int(pos[i])
        out[o + 4] = (int(tgt[i]), "bl", o)
    # long calls
    for lit in tlit:
        p = rom.find(lit)
        while p != -1:
            if p % 4 == 0:
                t = struct.unpack_from("<I", lit)[0] - 1 - GBA
                for u in range(max(0, p - 1020), p, 2):
                    L = ldr_lit(rom, u)
                    if L and L[1] == p:
                        reg = L[0]
                        for k in range(u + 2, u + 2 + 2 * veneer_scan, 2):
                            bt = bl_target(rom, k) if (hw(rom, k) & 0xF800) == 0xF000 else None
                            if bt is not None and 0 <= bt < len(rom) - 2 and hw(rom, bt) == (0x4700 | (reg << 3)):
                                out[k + 4] = (t, "longcall", u)
                                break
                            if hw(rom, k) == (0x4700 | (reg << 3)):
                                out[k + 2] = (t, "bx", u)
                                break
            p = rom.find(lit, p + 1)
    return out


def writes_reg(h, r):
    """conservative: does the 16-bit Thumb instruction h write low register r?"""
    if (h & 0xE000) == 0x2000:
        return ((h >> 8) & 7) == r and (h & 0xF800) != 0x2800
    if h < 0x2000:
        return (h & 7) == r
    if (h & 0xFC00) == 0x4000:
        op = (h >> 6) & 0xF
        return (h & 7) == r and op not in (8, 10, 11)  # tst, cmp, cmn
    if (h & 0xFC00) == 0x4400:
        return ((h & 7) | ((h >> 4) & 8)) == r and ((h >> 8) & 3) != 1
    if (h & 0xF800) == 0x4800:
        return ((h >> 8) & 7) == r
    if (h & 0xF000) in (0x5000, 0x6000, 0x7000, 0x8000):
        load = (h & 0x0800) != 0 if (h & 0xF000) != 0x5000 else (h & 0x0E00) in (0x0600, 0x0800, 0x0A00, 0x0C00, 0x0E00) or (h & 0x0800) != 0
        return load and (h & 7) == r
    if (h & 0xF000) == 0x9000:
        return (h & 0x0800) != 0 and ((h >> 8) & 7) == r
    if (h & 0xF000) == 0xA000:
        return ((h >> 8) & 7) == r
    if (h & 0xFE00) == 0xBC00:
        return bool(h & (1 << r))
    if (h & 0xF000) == 0xC000:
        return (h & 0x0800) != 0 and bool(h & (1 << r))
    return False


def movs_lsls_pair(rom, k, imm, shift, gap=3):
    """MOVS Rx,#imm at k and LSLS Rx,Rx,#shift within gap instructions with Rx untouched between: offset of the LSLS."""
    m = movs_imm(hw(rom, k))
    if not m or m[1] != imm:
        return None
    for j in range(k + 2, k + 2 + 2 * gap, 2):
        l = lsls_imm(hw(rom, j))
        if l and l[0] == m[0] and l[1] == m[0] and l[2] == shift:
            return j
        if writes_reg(hw(rom, j), m[0]) or (hw(rom, j) & 0xF000) in (0xD000, 0xE000, 0xF000):
            return None
    return None
