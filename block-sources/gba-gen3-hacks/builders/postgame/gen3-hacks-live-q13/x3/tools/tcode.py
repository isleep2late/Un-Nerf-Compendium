"""UNTESTED DRAFT. Lane X3: small Thumb code readers used to locate functions in a hack by call graph and literals
(no reference build of these hacks' code layout is used when the refsym pass had no strong match)."""
import struct

GBA = 0x08000000


def hw(rom, o):
    return struct.unpack_from("<H", rom, o)[0]


def bl_at(rom, o):
    h1, h2 = hw(rom, o), hw(rom, o + 2)
    if (h1 & 0xF800) == 0xF000 and (h2 & 0xF800) == 0xF800:
        off = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
        if off & 0x400000:
            off -= 0x800000
        return GBA + o + 4 + off
    return None


def func_start(rom, o, back=0x1000):
    """nearest push {..., lr} at or before o"""
    k = o & ~1
    while k > o - back:
        h = hw(rom, k)
        if (h & 0xFF00) == 0xB500:
            return k
        k -= 2
    return None


def func_end(rom, s, lim=0x1400):
    """first pop {..., pc} / bx lr after the start whose following halfword starts another push or is past the pool"""
    k = s + 2
    last = None
    while k < s + lim:
        h = hw(rom, k)
        if (h & 0xFF00) == 0xBD00 or h == 0x4770:
            last = k
        if (h & 0xFF00) == 0xB500 and last is not None and k > last:
            return k
        k += 2
    return s + lim


def bls(rom, lo, hi):
    out = []
    k = lo
    while k < hi - 2:
        t = bl_at(rom, k)
        if t is not None:
            out.append((k, t))
            k += 4
        else:
            k += 2
    return out


def callers(rom, target, lo=0, hi=None, step=2):
    """offsets of BL instructions to target (Thumb bit ignored)"""
    hi = hi or min(len(rom), 0x1000000)
    target &= ~1
    out = []
    for k in range(lo, hi - 4, step):
        h1 = struct.unpack_from("<H", rom, k)[0]
        if (h1 & 0xF800) != 0xF000:
            continue
        t = bl_at(rom, k)
        if t is not None and (t & ~1) == target:
            out.append(k)
    return out


def literals(rom, lo, hi):
    """aligned 32-bit words in [lo, hi)"""
    return {struct.unpack_from("<I", rom, k)[0]: k for k in range((lo + 3) & ~3, hi - 3, 4)}


def word_refs(rom, value, hi=None):
    w = struct.pack("<I", value)
    out = []
    p = rom.find(w, 0, hi)
    while p >= 0:
        if p % 4 == 0:
            out.append(p)
        p = rom.find(w, p + 1, hi)
    return out


def ldr_refs(rom, lit_off, back=0x400):
    """Thumb LDR Rd,[PC,#imm] instructions loading the literal at lit_off"""
    out = []
    for k in range(max(0, lit_off - back), lit_off, 2):
        h = hw(rom, k)
        if (h & 0xF800) == 0x4800 and ((k + 4) & ~3) + 4 * (h & 0xFF) == lit_off:
            out.append(k)
    return out


def funcs_loading(rom, value, hi=None):
    """start offsets of functions with an LDR of a literal equal to value"""
    out = set()
    for lit in word_refs(rom, value, hi):
        for k in ldr_refs(rom, lit):
            s = func_start(rom, k)
            if s is not None:
                out.add(s)
    return sorted(out)
