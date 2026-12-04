"""R8b LEVEL255 / EVTOTAL sites in Emerald-based hacks built with agbcc (pokeemerald, RHH legacy,
expansion-legacy): refsym function addresses + the same code idioms round 6 patched in retail Emerald."""
import struct

import frfam
import scan
import thumb
from caps_hack import site, cmp_retarget, semantic_sites

GBA = 0x08000000


def stride_sites(rom, users, have):
    """MOVS Rx,#202 ; LSLS Rx,Rx,#1 (404-byte curve stride) and MOVS Rx,#200 ; LSLS Rx,Rx,#1 (index 400 =
    MAX_LEVEL) next to each LDR of the experience table."""
    out = []
    found_for = {}
    for u in users:
        n = 0
        for k in range(max(0, u - 0x50), u + 0x50, 2):
            m = thumb.movs_imm(thumb.hw(rom, k))
            if not m or m[1] not in (202, 200):
                continue
            for j in range(k + 2, k + 8, 2):
                l = thumb.lsls_imm(thumb.hw(rom, j))
                if l and l[0] == m[0] and l[1] == m[0] and l[2] == 1:
                    if any(x["off"] == k for x in out + have):
                        n += 1 if m[1] == 202 else 0
                        break
                    if m[1] == 202:
                        out.append(site(k, rom[k:k + 2], struct.pack("<H", (thumb.hw(rom, k) & 0xFF00) | 128), "LEVEL255",
                                        "curve stride 404 -> 1024 bytes (movs)", "semantic:table-stride"))
                        out.append(site(j, rom[j:j + 2], struct.pack("<H", (thumb.hw(rom, j) & ~(0x1F << 6)) | (3 << 6)), "LEVEL255",
                                        "curve stride 404 -> 1024 bytes (lsls)", "semantic:table-stride"))
                        n += 1
                    else:
                        out.append(site(k, rom[k:k + 2], struct.pack("<H", (thumb.hw(rom, k) & 0xFF00) | 255), "LEVEL255",
                                        "table[curve][MAX_LEVEL] 100 -> 255 (movs)", "semantic:table-maxindex"))
                        out.append(site(j, rom[j:j + 2], struct.pack("<H", (thumb.hw(rom, j) & ~(0x1F << 6)) | (2 << 6)), "LEVEL255",
                                        "table[curve][MAX_LEVEL] 100 -> 255 (lsls)", "semantic:table-maxindex"))
                    break
        found_for[u] = n
    return out, found_for


def func_cmp_sites(rom, rs, name, imm, cnt, what, have, new_imm=None):
    s = scan.sym_off(rs, name)
    if not s or not s[1]:
        return [], "%s: no refsym address" % name
    o, sz, conf = s
    hits = []
    for k in range(o, o + sz, 2):
        c = thumb.cmp_imm(thumb.hw(rom, k))
        if c and c[1] == imm and not any(x["off"] == k for x in have):
            hits.append(k)
    if len(hits) != cnt:
        return [], "%s: %d cmp #%d, expected %d" % (name, len(hits), imm, cnt)
    ni = new_imm if new_imm is not None else (255 if imm == 100 else 254)
    return [site(k, rom[k:k + 2], struct.pack("<H", cmp_retarget(thumb.hw(rom, k), ni)), "LEVEL255",
                 what + " (cmp #%d -> #%d)" % (imm, ni), "refsym+idiom:" + name) for k in hits], None


def tryinc_sites(rom, rs, have):
    """Emerald TryIncrementMonLevel: CMP Rn,#100 ; BHI -> CMP Rn,#0 ; BEQ (refuse when the next level wraps to 0)."""
    s = scan.sym_off(rs, "TryIncrementMonLevel")
    if not s:
        return [], "TryIncrementMonLevel: no refsym address"
    o, sz, _ = s
    for k in range(o, o + sz, 2):
        c = thumb.cmp_imm(thumb.hw(rom, k))
        b = thumb.hw(rom, k + 2)
        if c and c[1] == 100 and (b & 0xFF00) == 0xD800:
            return [site(k, rom[k:k + 2], struct.pack("<H", cmp_retarget(thumb.hw(rom, k), 0)), "LEVEL255",
                         "Day Care level-up: next level > 100 check -> next level wrapped to 0 (cmp)", "refsym+idiom:TryIncrementMonLevel"),
                    site(k + 2, rom[k + 2:k + 4], struct.pack("<H", (b & 0xF0FF) | 0x0000), "LEVEL255",
                         "Day Care level-up: bhi -> beq (refuse past 255)", "refsym+idiom:TryIncrementMonLevel")], None
    return [], "TryIncrementMonLevel: cmp #100 ; bhi not found"


def ev_near_evreads(rom, getters, have, ev_fields=range(26, 32), data_ev=None):
    """510 compares (MOVS Rx,#255 ; LSLS Rx,Rx,#1 ; ... CMP) within 0x100 bytes after a GetMonData(EV) call."""
    calls = thumb.calls_to(rom, getters)
    evcalls = []
    for ret, (t, kind, start) in calls.items():
        for k in range(max(0, start - 12), start, 2):
            h = thumb.hw(rom, k)
            if (h & 0xFF00) in (0x2100, 0x3100) and (h & 0xFF) in ev_fields:
                evcalls.append(ret)
                break
    out = []
    for ret in sorted(evcalls):
        for k in range(ret - 0x40, ret + 0x180, 2):
            m = thumb.movs_imm(thumb.hw(rom, k))
            if m and m[1] == 255:
                l = thumb.lsls_imm(thumb.hw(rom, k + 2))
                if l and l[0] == m[0] and l[1] == m[0] and l[2] == 1:
                    if any(x["off"] <= k < x["off"] + len(x["post"]) for x in have + out):
                        continue
                    post = struct.pack("<HH", (thumb.hw(rom, k) & 0xFF00) | 192, (thumb.hw(rom, k + 2) & ~(0x1F << 6)) | (3 << 6))
                    out.append(site(k, rom[k:k + 4], post, "EVTOTAL", "EV total cap 510 -> 1536 (movs/lsls) next to the EV reads",
                                    "semantic:ev-510-near-ev-reads"))
    return out


def func_start(rom, o, back=0x400):
    for k in range(o, max(0, o - back), -2):
        if (thumb.hw(rom, k) & 0xFF00) == 0xB500:
            return k
    return None


def tryinc_fallback(rom, users, have):
    """TryIncrementMonLevel without a refsym address: the table reader with MOVS #200 ; LSLS #1 (index 400)
    followed by CMP Rn,#100 ; BHI within 0x60 bytes."""
    found = []
    for u in users:
        st = func_start(rom, u)
        if st is None:
            continue
        has_idx = any(thumb.movs_lsls_pair(rom, k, 200, 1) for k in range(st, u + 0x40, 2))
        if not has_idx:
            continue
        for k in range(st, u + 0x60, 2):
            c = thumb.cmp_imm(thumb.hw(rom, k))
            b = thumb.hw(rom, k + 2)
            if c and c[1] == 100 and (b & 0xFF00) == 0xD800:
                found.append((st, k))
    found = sorted(set(found))
    if len(found) != 1:
        return [], "TryIncrementMonLevel fallback: %d candidates" % len(found)
    st, k = found[0]
    b = thumb.hw(rom, k + 2)
    tryinc_fallback.start = st
    return [site(k, rom[k:k + 2], struct.pack("<H", cmp_retarget(thumb.hw(rom, k), 0)), "LEVEL255",
                 "Day Care level-up: next level > 100 check -> next level wrapped to 0 (cmp)", "table-reader idiom:TryIncrementMonLevel"),
            site(k + 2, rom[k + 2:k + 4], struct.pack("<H", b & 0xF0FF), "LEVEL255",
                 "Day Care level-up: bhi -> beq (refuse past 255)", "table-reader idiom:TryIncrementMonLevel")], None


def daycare_fallback(rom, users, have):
    """ApplyDaycareExperience without a refsym address: the caller of TryIncrementMonLevel with the
    level-up loop bound CMP Rn,#99 within 0x40 bytes of the call."""
    st = getattr(tryinc_fallback, "start", None)
    if st is None:
        for u in users:
            s0 = func_start(rom, u)
            if s0 is None:
                continue
            if any(thumb.movs_lsls_pair(rom, k, 200, 1) for k in range(s0, u + 0x40, 2)) and \
                    any(thumb.cmp_imm(thumb.hw(rom, k)) and thumb.cmp_imm(thumb.hw(rom, k))[1] == 100 and (thumb.hw(rom, k + 2) & 0xFF00) == 0xD800
                        for k in range(s0, u + 0x60, 2)):
                st = s0
    if st is None:
        return [], "ApplyDaycareExperience fallback: TryIncrementMonLevel unknown"
    calls = thumb.calls_to(rom, [st])
    hits = set()
    for ret, (t, kind, start) in calls.items():
        for k in range(start - 0x40, ret + 0x40, 2):
            c = thumb.cmp_imm(thumb.hw(rom, k))
            if c and c[1] == 99:
                hits.add(k)
    hits = sorted(hits)
    if len(hits) != 1:
        return [], "ApplyDaycareExperience fallback: %d cmp #99 near the TryIncrementMonLevel calls" % len(hits)
    k = hits[0]
    return [site(k, rom[k:k + 2], struct.pack("<H", cmp_retarget(thumb.hw(rom, k), 254)), "LEVEL255",
                 "Day Care: level-up loop count (cmp #99 -> #254)", "caller idiom:ApplyDaycareExperience")], None


def levelcap_tryinc(rom, users, have):
    """hacks whose TryIncrementMonLevel compares the next level with a level-cap function instead of 100
    (Super MarioMon): STRB next,[sp] -> STRH, LDRB r1,[sp] -> LDRH (so level 255 + 1 = 256 is refused), and
    the cap function's uncapped 'MOVS r0,#100' -> #255. Returns (sites, capfunc offset) or ([], None)."""
    for u in users:
        st = func_start(rom, u)
        if st is None:
            continue
        for k in range(u, u + 0x60, 2):
            if thumb.hw(rom, k) == 0x4281 and (thumb.hw(rom, k + 2) & 0xFF00) == 0xD800:  # cmp r1,r0 ; bhi
                # the BL just before: the cap function
                cap = None
                for j in range(k - 12, k, 2):
                    t = thumb.bl_target(rom, j) if (thumb.hw(rom, j) & 0xF800) == 0xF000 else None
                    if t is not None:
                        cap = t
                ldrb = [j for j in range(k - 6, k, 2) if thumb.hw(rom, j) == 0x7809]  # ldrb r1,[r1,#0]
                strb = [j for j in range(st, u, 2) if thumb.hw(rom, j) == 0x7008 and thumb.hw(rom, j - 2) == 0x4669 and thumb.hw(rom, j - 4) == 0x3001]
                if cap is None or len(ldrb) != 1 or len(strb) != 1:
                    continue
                m100 = [j for j in range(cap, cap + 0xC0, 2) if thumb.hw(rom, j) == 0x2064]
                if len(m100) != 1:
                    continue
                return [site(strb[0], rom[strb[0]:strb[0] + 2], struct.pack("<H", 0x8008), "LEVEL255",
                             "Day Care level-up: store the next level as 16 bits (strb -> strh), so 255 + 1 = 256 is refused", "cap-idiom:TryIncrementMonLevel"),
                        site(ldrb[0], rom[ldrb[0]:ldrb[0] + 2], struct.pack("<H", 0x8809), "LEVEL255",
                             "Day Care level-up: read the next level as 16 bits (ldrb -> ldrh)", "cap-idiom:TryIncrementMonLevel"),
                        site(m100[0], rom[m100[0]:m100[0] + 2], struct.pack("<H", 0x20FF), "LEVEL255",
                             "the hack's level-cap function: the uncapped maximum 100 -> 255 (its badge caps stay)", "cap-idiom:level-cap-function")], cap
    return [], None
