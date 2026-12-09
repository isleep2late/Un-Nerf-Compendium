# UNTESTED DRAFT (lane Z1-gen6-7-live, is2l v1.0.4 quant10, 2026-12-02).
# Places the livegen 3DS generator + the Z1 runtime (live67.s) in Gens 6-7 code.bin and wires REMATCH and
# FACILITYHACKMONS to it (LIVE: teams/sets generated on the fly at battle start).
#
# Route (b): a NEW REGION mapped by exheader segment growth.
#  * Format rule relied on: the code set of a 3DS title is text | rodata | data, each page aligned, at the
#    addresses the exheader gives; the loader copies data.size bytes of code.bin to data.address and gives the
#    process (data.size + bss_size) rounded up to pages of RW memory there. Growing data.size therefore maps
#    more file-backed memory right after the old .bss without moving any existing address. The old .bss range
#    becomes explicit zero bytes of the data segment (written by the IPS as RLE records), so every address the
#    game uses keeps its meaning and value. The game's own crt0 bss clear becomes redundant and is replaced.
#  * The data segment is RW / execute-never, so the replaced crt0 start (0x100000, 18 words, the entry point)
#    makes the region RX once at process start: svcDuplicateHandle(0xFFFF8001) then
#    svcControlProcessMemory(handle, R, R, size, MEMOP_PROT=6, R|X=5), then runs the 8 original crt0 calls.
#    svc 0x70 is added to the exheader's ARM11 kernel capabilities (SVC mask table 4, bit 16), in the ACI and
#    in the access descriptor's ACI copy.
#  * Two exheaders, because the loaders differ (Luma3DS sizes the code buffer by text+ro+data pages; Azahar/Citra
#    by the decompressed .code plus the .bss pages, and maps .bss from that same buffer):
#      exheader.bin       (Azahar mods folder): data unchanged, bss_size grown to cover the gap + region.
#      luma/exheader.bin  (Luma3DS: luma/titles/<tid>/exheader.bin): data.size grown through the region, bss 0.
#    The same exefs/code.ips serves both (an address A in the data segment is at code offset
#    text_pages*4K + ro_pages*4K + (A - data.address) in both loaders).
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GEN67 = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(GEN67, "caps-c5", "tools"))
import sig  # noqa: E402

LG = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/livegen-q14"
BLOB = os.path.join(LG, "build", "3ds-arm", "livegen.bin")
REMATCH_DIR = os.environ.get("REMATCH_DIR", "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/out")
EXH_DIR = os.path.join(HERE, "exh")
PAGE = 0x1000
BASE = 0x100000
TABLE_GAME = {"X": "x", "Y": "y", "OR": "omegaruby", "AS": "alphasapphire", "S": "sun", "M": "moon",
              "US": "ultrasun", "UM": "ultramoon"}
SETS = {"X": (0xCB, 0xCD), "Y": (0xCB, 0xCD), "OR": (0xB6, 0xB8), "AS": (0xB6, 0xB8),
        "S": (0x115, 0x117), "M": (0x115, 0x117), "US": (0x119, 0x11B), "UM": (0x119, 0x11B)}
PARAMS_LEN = 24 + 16


class Refused(Exception):
    pass


def u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def arm_imm(v):
    for r in range(16):
        x = ((v << (2 * r)) | (v >> (32 - 2 * r))) & 0xFFFFFFFF if r else v
        if x < 256:
            return (r << 8) | x
    return None


def load_ref(k):
    p = os.path.join(GEN67, "code-clean", k + ".code.bin")
    if not os.path.exists(p):
        p = os.path.join(GEN67, "code-q2", k + ".code.bin")
    return open(p, "rb").read()


def enc_b(src, dst, link):
    off = dst - src - 8
    if off & 3 or not -(1 << 25) <= off < (1 << 25):
        raise Refused("branch %X -> %X out of range" % (src, dst))
    return ((0xEB if link else 0xEA) << 24) | ((off >> 2) & 0xFFFFFF)


def enc_blx(src, dst):
    off = dst - src - 8
    if off & 1 or not -(1 << 25) <= off < (1 << 25):
        raise Refused("blx %X -> %X out of range" % (src, dst))
    return 0xFA000000 | (((off >> 1) & 1) << 24) | ((off >> 2) & 0xFFFFFF)


def dec_branch(w, a):
    if (w >> 25) == 0x7D:
        off = ((((w & 0xFFFFFF) ^ 0x800000) - 0x800000) << 2) | (((w >> 24) & 1) << 1)
        return "blx", a + 8 + off
    if (w >> 28) == 0xE and (w >> 25) & 7 == 5:
        off = (((w & 0xFFFFFF) ^ 0x800000) - 0x800000) << 2
        return ("bl" if (w >> 24) & 1 else "b"), a + 8 + off
    return None, None


# ---- reference signatures (masked words: branch targets and pc-relative offsets are wildcards) ----------
REFS = {
    "A": {"rng": [("X", 0x172390)], "rematch": [("X", 0x429810)], "helper": [("X", 0x1DBBA8)],
          "inline1": [("X", 0x1DBCCC)], "inline2": [("X", 0x1D18F8)]},
    "B": {"rng": [("S", 0x3E9F7C)], "rematch": [("S", 0x41EDA0), ("S12", 0x4206B4)],
          "fread": [("S", 0x15EC08), ("S12", 0x15EC54)]},
}
WINDOWS = [(4, 4), (6, 2), (2, 6), (0, 8), (8, 0), (3, 3), (6, 6), (10, 4)]
_refcache = {}


def find_site(code, fam, name, tend):
    for rk, addr in REFS[fam][name]:
        ref = _refcache.setdefault(rk, load_ref(rk))
        for b, a in WINDOWS:
            s = sig.make(ref, addr - BASE, b, a)
            hits = [h for h in sig.find(code, s, 0, tend)]
            if name == "rng" and fam == "B" and hits:
                return min(hits) + BASE, "%s 0x%X window %d/%d (%d identical hits, first taken)" % (rk, addr, b, a, len(hits))
            if len(hits) == 1:
                return hits[0] + BASE, "%s 0x%X window %d/%d" % (rk, addr, b, a)
    raise Refused("%s/%s: no unique signature hit" % (fam, name))


def w_at(code, a):
    return u32(code, a - BASE)


def locate(key, game, fam, code, tend):
    """Find and verify every site for one revision; returns a dict of addresses and how each was found."""
    S = {}
    how = {}
    for name in REFS[fam]:
        S[name], how[name] = find_site(code, fam, name, tend)
    # --- verification by content, not only by signature
    rng = S["rng"]
    if fam == "A":
        if w_at(code, rng) != 0xE92D4070:
            raise Refused("rng prologue")
        # GlobalRand(max): lazily seeds the global MT, then tail-calls MT_Next(global, max) (cmp r1,#0 first)
        tail = [a for a in range(rng, rng + 0x80, 4) if dec_branch(w_at(code, a), a)[0] == "b"]
        mt = dec_branch(w_at(code, tail[0]), tail[0])[1] if tail else None
        if mt is None or w_at(code, mt) != 0xE3510000:
            raise Refused("rng tail is not MT_Next(this,max)")
        S["mt_next"] = mt
    else:
        if (w_at(code, rng) & 0xFFFFF000) != 0xE92D4000 or (w_at(code, rng + 4) & 0xFFFFF000) != 0xE59F4000:
            raise Refused("rng7 prologue")
        b = [a for a in range(rng, rng + 0x40, 4) if dec_branch(w_at(code, a), a)[0] == "b"]
        nxt = dec_branch(w_at(code, b[0]), b[0])[1]
        if not any(w_at(code, nxt + 4 * j) == 0xE59009C0 for j in range(6)):
            raise Refused("rng7 tail is not SFMT Next64")
        S["sfmt_next64"] = nxt
    rm = S["rematch"]
    kind, builder = dec_branch(w_at(code, rm), rm)
    if kind != "bl":
        raise Refused("rematch site is not bl")
    S["builder"] = builder
    if fam == "A":
        # bl builder(r0, r1 = trdata, r2 = trpoke buffer, r3); trainer id in r7 (= the clamped id, "mov r7, r6")
        if w_at(code, rm - 4 * 3) != 0xE1A01008 or w_at(code, rm - 4 * 4) != 0xE1A0200A:
            raise Refused("rematch6 argument setup")
        if not any(w_at(code, a) == 0xE1A07006 for a in range(rm - 0x400, rm, 4)):
            raise Refused("rematch6: trainer id register r7 not found")
        S["tidslot"], S["cntoff"] = 7 * 4, (3 if game in ("X", "Y") else 7)
    else:
        if w_at(code, rm - 4 * 3) != 0xE1A02007:
            raise Refused("rematch7 argument setup (mov r2, r7)")
        if not any((w_at(code, a) & 0xFFFFF000) == 0xE3550000 for a in range(rm - 0x80, rm, 4)):
            raise Refused("rematch7: trainer id register r5 not found")
        S["tidslot"], S["cntoff"] = 5 * 4, 0
    if fam == "A":
        h = S["helper"]
        if w_at(code, h) != 0xE92D4030:
            raise Refused("facility helper prologue")
        S["fentry"] = h
        reads = set()
        for n in ("inline1", "inline2"):
            a = S[n]
            k2, t = dec_branch(w_at(code, a), a)
            if k2 != "bl":
                raise Refused("facility inline site is not bl")
            reads.add(t)
            arch = None
            for j in range(1, 20):
                w = w_at(code, a - 4 * j)
                if (w & 0xFFFFF000) == 0xE3A02000:
                    arch = w & 0xFF
                    break
            if arch not in SETS[game]:
                raise Refused("facility inline site %X opens archive %s, not a sets archive" % (a, arch))
            S.setdefault("inline_arch", set()).add(arch)
        if len(reads) != 1 or len(S["inline_arch"]) != 1:
            raise Refused("facility inline sites disagree")
        S["inline_read"] = reads.pop()
        S["inline_arch"] = S["inline_arch"].pop()
    else:
        f = S["fread"]
        if w_at(code, f) != 0xE92D43F0 or not any(w_at(code, f + 4 * j) == 0xE59D5030 for j in range(4, 12)):
            raise Refused("facility read prologue")
        S["fentry"] = f
    # crt0: bl bss_clear, 7 calls, b exit; bss clear = 7 instructions + 2 literals
    calls = []
    for j in range(9):
        k2, t = dec_branch(w_at(code, BASE + 4 * j), BASE + 4 * j)
        calls.append((k2, t))
    if calls[0] != ("bl", BASE + 0x24) or calls[8][0] != "b" or any(c[0] not in ("bl", "blx") for c in calls[1:8]):
        raise Refused("crt0 shape")
    if [w_at(code, BASE + 0x24 + 4 * j) for j in (2, 3, 4, 5, 6)] != [0xE3A02000, 0xE1500001, 0x34802004, 0x3AFFFFFC, 0xE12FFF1E]:
        raise Refused("crt0 bss clear shape")
    S["crt0"] = calls[1:]
    S["bss_lits"] = (w_at(code, BASE + 0x40), w_at(code, BASE + 0x44))
    return S, how


def layout(exh, code_len):
    text_pages, ro_pages = u32(exh, 0x14), u32(exh, 0x24)
    daddr, dpages, dsize, bss = u32(exh, 0x30), u32(exh, 0x34), u32(exh, 0x38), u32(exh, 0x3C)
    map_end = daddr + ((dsize + bss + PAGE - 1) & ~(PAGE - 1))
    R = map_end + PAGE
    while arm_imm(R) is None:
        R += PAGE
    data_off = (text_pages + ro_pages) * PAGE
    if code_len != data_off + dpages * PAGE:
        raise Refused("code.bin size %X != text+ro+data pages %X" % (code_len, data_off + dpages * PAGE))
    return dict(text_pages=text_pages, ro_pages=ro_pages, daddr=daddr, dpages=dpages, dsize=dsize, bss=bss,
                map_end=map_end, R=R, cache=R - PAGE, data_off=data_off, bss_start=daddr + dsize, bss_end=daddr + dsize + bss)


def foff(L, addr):
    return L["data_off"] + (addr - L["daddr"])


def add_svc70(exh):
    e = bytearray(exh)
    for base in (0x370, 0x770):
        caps = [u32(e, base + 4 * i) for i in range(28)]
        done = False
        for i, c in enumerate(caps):
            if c >> 24 == 0xF4:
                struct.pack_into("<I", e, base + 4 * i, c | (1 << 16))
                done = True
                break
        if not done:
            free = [i for i, c in enumerate(caps) if c == 0xFFFFFFFF]
            if not free:
                raise Refused("no free kernel capability slot")
            struct.pack_into("<I", e, base + 4 * free[0], 0xF4010000)
    return bytes(e)


def exheaders(exh, L, size_rx):
    end = L["R"] + size_rx
    luma = bytearray(add_svc70(exh))
    struct.pack_into("<III", luma, 0x34, (end - L["daddr"]) // PAGE, end - L["daddr"], 0)
    aza = bytearray(add_svc70(exh))
    struct.pack_into("<I", aza, 0x3C, end - (L["daddr"] + L["dpages"] * PAGE))
    return bytes(aza), bytes(luma)


def runtime(fam):
    b = open(os.path.join(HERE, "live%s.bin" % ("6" if fam == "A" else "7")), "rb").read()
    syms = {}
    for ln in open(os.path.join(HERE, "live%s.sym" % ("6" if fam == "A" else "7"))):
        p = ln.split()
        if len(p) == 3:
            syms[p[2]] = int(p[0], 16)
    return bytearray(b), syms


def themes_for(game, rep_rm):
    js = json.load(open(os.path.join(REMATCH_DIR, TABLE_GAME[game] + ".json")))
    th = {}
    for L_ in js["leaders"]:
        t = L_.get("theme_types")
        th[L_["key"]] = t[0]["id"] if isinstance(t, list) and t and isinstance(t[0], dict) else 0xFF
    leaders = rep_rm["leaders"]
    base = rep_rm["first_new_trainer"]
    per = rep_rm["trainers_added"] // len(leaders)
    for i, l in enumerate(leaders):
        if l["base"] != base + i * per:
            raise Refused("REMATCH leader %s base %d is not contiguous" % (l["key"], l["base"]))
    if len(leaders) > 16:
        raise Refused("more than 16 leaders")
    return [th[l["key"]] for l in leaders], base, per


def build(key, game, fam, code, exh, tend, rematch=None, facility=False):
    """code = the current code.bin (POOL build). rematch = rep["rematch"] when REMATCH is LIVE.
    Returns (new_code, exheader_azahar, exheader_luma, rows, info, params_range)."""
    S, how = locate(key, game, fam, code, tend)
    L = layout(exh, len(code))
    blob = open(BLOB, "rb").read()
    table = open(os.path.join(LG, "tables", TABLE_GAME[game] + ".lgt"), "rb").read()
    rt, syms = runtime(fam)
    R = L["R"]
    off_rt = (len(blob) + 15) & ~15
    off_tab = (off_rt + len(rt) + 15) & ~15
    off_par = (off_tab + len(table) + 15) & ~15
    off_x = (off_par + PARAMS_LEN + 15) & ~15
    extra = int(os.environ.get("Z1_EXTRA", "0"), 0)
    size_rx = (off_x + extra + PAGE - 1) & ~(PAGE - 1)
    if arm_imm(size_rx) is None:
        raise Refused("region size not encodable")
    A = lambda s: R + off_rt + syms[s]  # noqa: E731
    lits = syms["lits"]
    sets = SETS[game]
    vals = [R + off_tab, R, S["rng"], 0xFFFFFFFF if fam == "A" else 0, L["cache"], R + off_par,
            sets[0], sets[1], S["fentry"] + 4,
            S.get("inline_arch", 0), S.get("inline_read", 0)]
    struct.pack_into("<11I", rt, lits, *vals)
    struct.pack_into("<I", rt, syms["fac_displaced"], w_at(code, S["fentry"]))
    region = bytearray(size_rx)
    region[0:len(blob)] = blob
    region[off_rt:off_rt + len(rt)] = rt
    region[off_tab:off_tab + len(table)] = table
    info = dict(route="(b) new region after .bss, mapped by exheader data-segment growth; RX by svcControlProcessMemory at crt0",
                region="0x%X" % R, region_size="0x%X" % size_rx, cache="0x%X" % L["cache"],
                map_end_before="0x%X" % L["map_end"], blob="0x%X" % R, runtime="0x%X" % (R + off_rt), table="0x%X" % (R + off_tab),
                params="0x%X" % (R + off_par), rng="0x%X" % S["rng"], rng_kind="GlobalRand(0xFFFFFFFF): MT19937" if fam == "A" else "Rand64(): SFMT-19937 low word",
                sites_found_by=how, extra_app_memory_bytes=R + size_rx - L["map_end"])
    rows = []
    if rematch is not None:
        themes, rbase, per = themes_for(game, rematch)
        par = struct.pack("<6I", S["tidslot"], S["cntoff"], rbase, per * len(themes), per, S["builder"]) + \
            bytes(themes + [0xFF] * (16 - len(themes)))
        region[off_par:off_par + PARAMS_LEN] = par
        info["rematch"] = dict(site="0x%X" % S["rematch"], builder="0x%X" % S["builder"], tid_register="r%d" % (S["tidslot"] // 4),
                               count_byte=S["cntoff"] or None, base=rbase, per=per, leaders=len(themes), themes=themes)
    new_len = foff(L, R + size_rx)
    new = bytearray(code) + bytes(new_len - len(code))
    # explicit zeros: the old .bss + gap (the code.ips writes them as RLE, see ips_make_live)
    o = foff(L, R)
    new[o:o + size_rx] = region
    patches = []
    # crt0 (18 words at the entry point)
    words = [0xE59F103C, 0xEF000027, 0xE1A00001, 0xE3A01000 | arm_imm(R), 0xE1A02001, 0xE3A03000 | arm_imm(size_rx),
             0xE3A04006, 0xE3A05005, 0xEF000070]
    for j, (k2, t) in enumerate(S["crt0"]):
        a = BASE + 0x24 + 4 * j
        words.append(enc_blx(a, t) if k2 == "blx" else enc_b(a, t, k2 == "bl"))
    words.append(0xFFFF8001)
    for j, w in enumerate(words):
        patches.append((BASE + 4 * j, w, "crt0: make the LIVE region RX (svcDuplicateHandle + svcControlProcessMemory), then the original crt0 calls", "LIVE"))
    if rematch is not None:
        patches.append((S["rematch"], enc_b(S["rematch"], A("rematch_hook"), True), "REMATCH LIVE: bl rematch_hook (was bl party builder 0x%X)" % S["builder"], "REMATCH"))
    if facility:
        patches.append((S["fentry"], enc_b(S["fentry"], A("fac_entry"), False), "FACILITYHACKMONS LIVE: set read entry -> fac_entry", "FACILITYHACKMONS"))
        if fam == "A":
            for n in ("inline1", "inline2"):
                patches.append((S[n], enc_b(S[n], A("fac_inline"), True), "FACILITYHACKMONS LIVE: inline set read -> fac_inline", "FACILITYHACKMONS"))
        info["facility"] = dict(entry="0x%X" % S["fentry"], displaced="%08X" % w_at(code, S["fentry"]), sets_archives=[hex(x) for x in sets],
                                inline=[("0x%X" % S[n]) for n in ("inline1", "inline2")] if fam == "A" else [],
                                inline_arch=hex(S["inline_arch"]) if fam == "A" else None)
    for a, w, label, blk in patches:
        o = a - BASE
        rows.append(dict(offset=o, address=a, retail=bytes(code[o:o + 4]), patched=struct.pack("<I", w), what=label, block=blk))
        new[o:o + 4] = struct.pack("<I", w)
    aza, luma = exheaders(exh, L, size_rx)
    info["exheader"] = dict(azahar_bss="0x%X" % u32(aza, 0x3C), luma_data_size="0x%X" % u32(luma, 0x38), svc70=True)
    info["S"] = {k: (hex(v) if isinstance(v, int) else v) for k, v in S.items() if k != "crt0"}
    params_range = (foff(L, R + off_par), PARAMS_LEN)
    info["explicit_from"] = len(code)
    info["params_file_offset"] = foff(L, R + off_par)
    if extra:
        info["extra"] = dict(address=R + off_x, size=size_rx - off_x, file_offset=foff(L, R + off_x))
    return bytes(new), aza, luma, rows, info, params_range


# ---- growing IPS -------------------------------------------------------------------------------------------
def ips_make_live(caps67, src, dst, params_range=None):
    """IPS from src to a longer dst. The common prefix is diffed as usual. The tail is written in full (zero runs
    as RLE records), so loaders that do not zero the buffer still get the old .bss as zeros, except the REMATCH
    params block, which is written only when it is not all zero (only the REMATCH add-on carries it)."""
    n = len(src)
    head = caps67.ips_make(src, dst[:n]) if dst[:n] != src else b"PATCHEOF"
    out = bytearray(head[:-3])
    po, pl = params_range if params_range else (len(dst), 0)

    def emit(a, b):
        i = a
        while i < b:
            if dst[i] == 0:
                j = i
                while j < b and dst[j] == 0 and j - i < 0xFFFF:
                    j += 1
                if j - i >= 8 or j == b:
                    if i == 0x454F46:
                        raise Refused("IPS EOF offset")
                    out.extend(i.to_bytes(3, "big") + b"\0\0" + (j - i).to_bytes(2, "big") + b"\0")
                    i = j
                    continue
            j = i
            while j < b and j - i < 0xFFFF:
                if dst[j] == 0:
                    k = j
                    while k < b and dst[k] == 0 and k - j < 8:
                        k += 1
                    if k - j >= 8:
                        break
                    j = k
                    continue
                j += 1
            if i == 0x454F46:
                raise Refused("IPS EOF offset")
            out.extend(i.to_bytes(3, "big") + (j - i).to_bytes(2, "big") + dst[i:j])
            i = j
    if len(dst) > n:
        if len(dst) > 0xFFFFFF:
            raise Refused("beyond IPS range")
        emit(n, min(po, len(dst)))
        if pl and any(dst[po:po + pl]):
            emit(po, po + pl)
        emit(min(po + pl, len(dst)), len(dst))
    out += b"EOF"
    ips = bytes(out)
    if caps67.ips_apply(src, ips) != dst:
        raise Refused("IPS round trip failed")
    return ips


# ---- Gen 6 trainer-id clamp (REMATCH, POOL and LIVE) ---------------------------------------------------------
# Gen 6 trainer loaders do "if id == 0 or id >= N: id = 1" with N a literal: X/Y 614 (0x266), OR/AS 950 (0x3B6),
# at 8 load sites over 5 (OR/AS) or 6 (X/Y) literal words per revision (X 1.0: 0x4280FC ... 0x42984C). REMATCH ids are appended
# after the retail ids (X/Y 785+, OR/AS 950+), so without this every Gen 6 rematch loads trainer 1.
CLAMP6 = {"X": 0x266, "Y": 0x266, "OR": 0x3B6, "AS": 0x3B6}


def clamp6_rows(game, code, tend, new_bound):
    val = CLAMP6[game]
    sites = []
    for o in range(0, tend, 4):
        w = u32(code, o)
        if (w & 0x0F7F0000) == 0x051F0000 and (w >> 20) & 1 and (w >> 22) & 1 == 0:
            a = o + 8 + ((w & 0xFFF) if (w >> 23) & 1 else -(w & 0xFFF))
            if u32(code, a) != val:
                continue
            rt = (w >> 12) & 15
            nxt = [u32(code, o + 4 * k) for k in (1, 2, 3)]
            if any((x & 0x0FFFFFF0) == (0x01500000 | rt << 16) for x in nxt) and any((x >> 24) == 0x8A for x in nxt):
                sites.append((o, a))
    lits = sorted(set(a for _, a in sites))
    if len(sites) != 8 or not 5 <= len(lits) <= 8:
        raise Refused("Gen 6 trainer clamp: %d loads / %d literals (expected 8 / 5-8)" % (len(sites), len(lits)))
    for o in range(0, tend, 4):  # the literal words must have no other reader
        w = u32(code, o)
        if (w & 0x0F7F0000) == 0x051F0000 and (w >> 20) & 1:
            a = o + 8 + ((w & 0xFFF) if (w >> 23) & 1 else -(w & 0xFFF))
            if a in lits and o not in [x for x, _ in sites]:
                raise Refused("Gen 6 clamp literal %X has another reader" % (a + BASE))
    return [dict(label="trainer-id clamp literal %d -> %d (REMATCH ids; loads at %s)" % (
        val, new_bound, ",".join("0x%X" % (o + BASE) for o, a2 in sites if a2 == a)), offset=a,
        retail=struct.pack("<I", val), patched=struct.pack("<I", new_bound)) for a in lits]
