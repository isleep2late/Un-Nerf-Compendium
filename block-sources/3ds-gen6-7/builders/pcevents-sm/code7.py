import os
import struct
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = 0x100000
PAGE = 0x1000
NATIVE = b"PostmanGetGiftCount\0"
ENTRY_WORD = 0xE92D47F0
HEAD = [(0x08, 0xE20090FF), (0x10, 0xE590001C), (0x18, 0xE3A05000), (0x1C, 0xE1A04005), (0x20, 0xE5900024),
        (0x24, 0xE5900004), (0x28, 0xE040A001), (0x2C, 0xE1A0000A), (0x34, 0xE1A06000), (0x38, 0xE1A0000A),
        (0x40, 0xE1A07000), (0x44, 0xE1A0000A), (0x4C, 0xE1A08000), (0x50, 0xE1A0000A)]
CALLS = dict(GetInstance=0x0C, GetPokeGiftNum=0x30, GetItemGiftNum=0x3C, GetBPGiftNum=0x48, GetMameGiftNum=0x54)
LIT_LOAD = 0x14
SIGS = {
    "PushBackGiftData": [0xE92D4FF0, 0xE1A04000, 0xE24DD014, 0xE1A05001, 0xE5D1025A, 0xE2106001, 0xE2810C02, 0x0A000000,
                         0xE1D030B8, 0xE3A02000, 0xE1A01002, 0xE3A0C020],
    "DeleteGiftData": [0xE92D4070, 0xE3A0C000, 0xE1A05000, 0xE1A0600C, 0xE1A0000C, 0xE3500030, 0x30804280, 0x23A03000,
                       0x30853184, 0x32833F41, 0xE2800001, 0xE1D330B2, 0xE3530000, 0x12866001, 0xE3500030, 0x3A000000,
                       0xE1510006, 0x2A000000, 0xE3510030, 0xE3A00001, 0x2A000000, 0xE0814281, 0xE0853184, 0xE2933F41,
                       0x0A000000, 0xE5D30052, 0xE2000002, 0xE1A000A0, 0xE3520000, 0x0A000000],
    "GetGiftDataNum": [0xE1A02000, 0xE3A00000, 0xE1A01000, 0xE3510030, 0x3081C281, 0x23A03000, 0x3082318C, 0x32833F41,
                       0xE2811001, 0xE1D330B2, 0xE3530000, 0x12800001],
}
SVC_TICK = 0x28


class Refused(Exception):
    pass


def w32(d, a):
    return struct.unpack_from("<I", d, a - BASE)[0]


def mask(w):
    return w & 0xFF000000 if (w >> 25) & 7 == 5 else w


def bl_target(d, a):
    x = w32(d, a)
    if (x >> 24) != 0xEB:
        raise Refused("no call at %X" % a)
    o = x & 0xFFFFFF
    if o & 0x800000:
        o -= 1 << 24
    return a + 8 + 4 * o


def branch(at, to):
    return 0xEA000000 | (((to - at - 8) >> 2) & 0xFFFFFF)


def by_signature(d, sig, limit):
    n = limit // 4
    W = struct.unpack_from("<%dI" % n, d, 0)
    hits = []
    i = -1
    first = struct.pack("<I", sig[0])
    pos = d.find(first, 0, limit)
    while pos >= 0:
        if pos % 4 == 0:
            i = pos // 4
            if i + len(sig) <= n and all(mask(W[i + j]) == sig[j] for j in range(1, len(sig))):
                hits.append(BASE + pos)
        pos = d.find(first, pos + 1, limit)
    if len(hits) != 1:
        raise Refused("signature matched %d places" % len(hits))
    return hits[0]


def locate(clean, text_size):
    s = clean.find(NATIVE)
    if s < 0 or clean.find(NATIVE, s + 1) >= 0:
        raise Refused("delivery count native name not found once")
    ref = struct.pack("<I", BASE + s)
    i = clean.find(ref)
    if i < 0 or clean.find(ref, i + 1) >= 0:
        raise Refused("delivery count native table row not found once")
    entry = struct.unpack_from("<I", clean, i + 4)[0]
    if w32(clean, entry) != ENTRY_WORD:
        raise Refused("delivery count native does not start with the expected push")
    for off, word in HEAD:
        if w32(clean, entry + off) != word:
            raise Refused("delivery count native differs at +%X" % off)
    ld = w32(clean, entry + LIT_LOAD)
    if ld & 0xFFFFF000 != 0xE59F1000:
        raise Refused("save offset load not found")
    sym = dict(entry=entry, SAVE_BIAS=w32(clean, entry + LIT_LOAD + 8 + (ld & 0xFFF)), RESUME=entry + 4)
    for name, off in CALLS.items():
        sym[name] = bl_target(clean, entry + off)
    for name, sig in SIGS.items():
        sym[name] = by_signature(clean, sig, text_size)
    return sym


def assemble(cave, sym, source="events7.s"):
    t = tempfile.mkdtemp()
    subprocess.check_call(["arm-none-eabi-as", "-mcpu=mpcore", "-o", t + "/c.o", os.path.join(HERE, source)])
    subprocess.check_call(["arm-none-eabi-ld", "-Ttext=0x%x" % cave, "-e", "0x%x" % cave, "-o", t + "/c.elf", t + "/c.o"] +
                          ["--defsym=%s=0x%x" % (k, v) for k, v in sym.items() if k != "entry"])
    subprocess.check_call(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".text", t + "/c.elf", t + "/c.bin"])
    return open(t + "/c.bin", "rb").read()


def svc_allowed(exh, n):
    for i in range(28):
        c = struct.unpack_from("<I", exh, 0x370 + 4 * i)[0]
        if c >> 27 == 0x1E and (c >> 24) & 7 == n // 24 and c >> (n % 24) & 1:
            return True
    return False


def free_cave(code, clean, exh, size):
    text_size = struct.unpack_from("<I", exh, 0x18)[0]
    pages = struct.unpack_from("<I", exh, 0x14)[0]
    end = pages * PAGE
    o = (text_size + 0xF) & ~0xF
    while o + size + 0x20 <= end:
        if not any(code[o - 0x10:o + size + 0x10]) and not any(clean[o - 0x10:o + size + 0x10]):
            return o + BASE
        o += 0x10
    raise Refused("no room for the delivery cave")


def place(code, clean, exh, table, cards_off, extra):
    if not svc_allowed(exh, SVC_TICK):
        raise Refused("svcGetSystemTick is not in the title's system call list")
    text_size = struct.unpack_from("<I", exh, 0x18)[0]
    sym = locate(clean, text_size)
    if w32(code, sym["entry"]) != ENTRY_WORD:
        raise Refused("delivery count native is already hooked")
    if len(table) > extra["size"]:
        raise Refused("card table of %d bytes does not fit the %d reserved" % (len(table), extra["size"]))
    fo = extra["file_offset"]
    if any(code[fo:fo + extra["size"]]):
        raise Refused("reserved region is not empty")
    sym["TABLE"] = extra["address"]
    sym["CARDS_OFF"] = cards_off
    probe = assemble(BASE, sym)
    cave = free_cave(code, clean, exh, len(probe))
    blob = assemble(cave, sym)
    out = bytearray(code)
    out[cave - BASE:cave - BASE + len(blob)] = blob
    struct.pack_into("<I", out, sym["entry"] - BASE, branch(sym["entry"], cave))
    out[fo:fo + len(table)] = table
    info = dict(cave="0x%X" % cave, cave_bytes=len(blob), hook="0x%X" % sym["entry"], table="0x%X" % extra["address"],
                table_bytes=len(table), symbols={k: "0x%X" % v for k, v in sym.items()})
    return bytes(out), info


COSMOG = 789
SECOND_FLAG = 503
PLACE = {30: 142, 31: 144}
FLAG_READ = [0xE5900024, None, 0xE5900004, 0xE2800A01, 0xE2800E59]
SET_PLACE_BACK = 0x44
SET_PLACE_HEAD = [0xE92D47F0, 0xE24DD018, 0xE1A07000, 0xE1A08001]
EVOLVE = [None, 0xE1D410B2, 0xE5900000, 0xE5D00064, 0xE1500001]
MOV_R0_R6 = 0xE1A00006
NOP = 0xE1A00000


def call(at, to):
    return 0xEB000000 | (((to - at - 8) >> 2) & 0xFFFFFF)


def flag_reader(clean, limit):
    n = limit // 4
    W = struct.unpack_from("<%dI" % n, clean, 0)
    found = {}
    for i in range(1, n - 6):
        if W[i] != FLAG_READ[0] or W[i + 2] != FLAG_READ[2] or W[i + 3] != FLAG_READ[3] or W[i + 4] != FLAG_READ[4]:
            continue
        if W[i + 1] & 0xFFFFF000 != 0xE59F1000 or W[i - 1] >> 24 != 0xEB or W[i + 5] >> 24 != 0xEB:
            continue
        a = BASE + 4 * i
        k = (bl_target(clean, a - 4), bl_target(clean, a + 20))
        found[k] = found.get(k, 0) + 1
    order = sorted(found.items(), key=lambda kv: -kv[1])
    if not order or order[0][1] < 3 or (len(order) > 1 and order[1][1] * 3 > order[0][1]) or len({k[0] for k in found}) != 1:
        raise Refused("event flag read not recognised: %s" % order)
    return order[0][0]


def evolve_site(clean, limit):
    n = limit // 4
    W = struct.unpack_from("<%dI" % n, clean, 0)
    hits = []
    for i in range(n - 6):
        if W[i] & 0xFFFFF000 == 0xE59F0000 and all(W[i + j] == EVOLVE[j] for j in range(1, 5)) and W[i + 5] >> 24 == 0x0A:
            hits.append(BASE + 4 * i)
    if len(hits) != 1:
        raise Refused("version evolution check found %d times" % len(hits))
    return hits[0]


OTHER_UB = {30: (794, 798), 31: (795, 797)}


def origin(code, clean, exh, g):
    text_size = struct.unpack_from("<I", exh, 0x18)[0]
    manager, check = flag_reader(clean, text_size)
    site = g["keep"][1] - SET_PLACE_BACK
    set_place = bl_target(clean, site)
    if [w32(clean, set_place + 4 * j) for j in range(4)] != SET_PLACE_HEAD:
        raise Refused("met place setter not recognised")
    nexts = {bl_target(code, a) for a in g["keep"]}
    if len(nexts) != 1:
        raise Refused("the five origin setters do not share one target")
    for a in g["keep"]:
        if bl_target(clean, a) != g["setv"]:
            raise Refused("origin setter %X is not the retail call" % a)
    evo = evolve_site(clean, text_size)
    if code[evo - BASE:evo - BASE + 16] != clean[evo - BASE:evo - BASE + 16]:
        raise Refused("version evolution check is already patched")
    sym = dict(MONS=g["mons"], SETV=g["setv"], CHAIN=nexts.pop(), GAME_MANAGER=manager, CHECK_FLAG=check, SET_PLACE=set_place,
               COSMOG=COSMOG, SECOND_FLAG=SECOND_FLAG, OTHER=g["other"], OTHER_PLACE=PLACE[g["other"]], UB_A=OTHER_UB[g["other"]][0], UB_B=OTHER_UB[g["other"]][1])
    probe = assemble(BASE, sym, "origin7.s")
    cave = free_cave(code, clean, exh, len(probe))
    blob = assemble(cave, sym, "origin7.s")
    out = bytearray(code)
    out[cave - BASE:cave - BASE + len(blob)] = blob
    for a in g["keep"]:
        struct.pack_into("<I", out, a - BASE, call(a, cave))
    struct.pack_into("<4I", out, evo - BASE, MOV_R0_R6, call(evo + 4, g["getv"]), EVOLVE[1], NOP)
    info = dict(cave="0x%X" % cave, cave_bytes=len(blob), origin_calls=["0x%X" % a for a in g["keep"]], evolution_check="0x%X" % evo,
                symbols={k: ("0x%X" % v) for k, v in sym.items()})
    return bytes(out), info


RO_HEAP = 0x8000000
RO_BASE = 0x700000


def image_end(exh):
    data, pages = struct.unpack_from("<II", exh, 0x30)[:2]
    size = struct.unpack_from("<I", exh, 0x38)[0]
    bss = struct.unpack_from("<I", exh, 0x3C)[0]
    return (data + max(pages * 0x1000, size) + bss + 0xFFF) & ~0xFFF


def ro_base(code, clean, exheaders):
    hits = []
    for a in range(0, len(clean) - 4, 4):
        w = w32(clean, BASE + a)
        if (w & 0x0FF00FFF) != 0x02600302:
            continue
        rn = (w >> 16) & 0xF
        for b in range(a - 4, a - 20, -4):
            v = w32(clean, BASE + b)
            if (v & 0x0F7F0000) == 0x051F0000 and ((v >> 12) & 0xF) == rn:
                off = v & 0xFFF
                hits.append(b + 8 + (off if v & (1 << 23) else -off))
                break
    old = {w32(clean, BASE + t) for t in hits}
    if len(hits) != 3 or len(old) != 1:
        raise Refused("ro mapping base literals not recognised: %s" % [hex(BASE + t) for t in hits])
    old = old.pop()
    if old & 0xFFF or not 0x600000 < old < 0x700000:
        raise Refused("ro mapping base %X out of range" % old)
    end = max(image_end(e) for e in exheaders)
    if end > RO_BASE:
        raise Refused("grown image ends at %X, past the new ro base" % end)
    out = bytearray(code)
    for t in hits:
        if w32(code, BASE + t) != old:
            raise Refused("ro mapping base literal %X already patched" % (BASE + t))
        struct.pack_into("<I", out, t, RO_BASE)
    return bytes(out), dict(old="0x%X" % old, new="0x%X" % RO_BASE, grown_end="0x%X" % end, literals=["0x%X" % (BASE + t) for t in hits])
