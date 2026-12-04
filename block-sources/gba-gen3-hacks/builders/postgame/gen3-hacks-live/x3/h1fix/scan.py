"""Engine-agnostic semantic site scanners (signatures of the code idiom, not of addresses)."""
import gzip
import json
import struct

import thumb
from thumb import hw, cmp_imm, movs_imm, lsls_imm, ldr_lit, GBA

LEVEL_MAX = {100: 255, 99: 254}


def refsym(h):
    if not h.get("refsym"):
        return {}
    return json.load(gzip.open(h["refsym"]))["symbols"]


def sym_off(rs, name):
    s = rs.get(name) or {}
    a = s.get("addr")
    if not a:
        return None
    return (int(a, 16) & ~1) - GBA, s.get("size"), s.get("conf")


def level_after_calls(rom, calls, data_level=56, maxes=(100, 99), back=8, fwd=8):
    """GetMonData/GetBoxMonData(mon, MON_DATA_LEVEL) followed by CMP Rn,#100/#99: the max-level checks."""
    out = []
    for ret, (t, kind, start) in sorted(calls.items()):
        call_at = start if kind == "bl" else start
        ok = False
        for k in range(max(0, call_at - 2 * back), ret, 2):
            h = hw(rom, k)
            if h == (0x2100 | data_level):  # movs r1,#56
                ok = True
        if not ok:
            continue
        for k in range(ret, ret + 2 * fwd, 2):
            h = hw(rom, k)
            if (h & 0xF800) == 0xF000 or (h & 0xFF00) == 0xBD00 or (h & 0xFF87) == 0x4700:
                break
            c = cmp_imm(h)
            if c and c[1] in maxes:
                out.append({"off": k, "imm": c[1], "reg": c[0], "kind": "getmondata-level", "call": ret - 4})
                break
    return out


def level_struct(rom, maxes=(99, 100), lo=0, hi=None):
    """CFRU/compiled C idiom: ADDS Ra,#0x54 ; LDRB Rb,[Ra] ; CMP Rb,#99 (struct Pokemon .level)."""
    import numpy as np
    out = []
    hi = hi or len(rom) - 6
    arr = np.frombuffer(rom[:len(rom) // 2 * 2], dtype="<u2")
    cand = np.nonzero((arr & 0xF8FF) == 0x3054)[0] * 2
    for o in cand:
        o = int(o)
        if o < lo or o >= hi:
            continue
        h = hw(rom, o)
        a = (h >> 8) & 7
        h2 = hw(rom, o + 2)
        if (h2 & 0xFFC0) != 0x7800 or ((h2 >> 3) & 7) != a:
            continue
        c = cmp_imm(hw(rom, o + 4))
        if c and c[0] == (h2 & 7) and c[1] in maxes:
            out.append({"off": o + 4, "imm": c[1], "reg": c[0], "kind": "struct-level"})
    return out


def level_party_lit(rom, lits, maxes=(99, 100)):
    """LDR Rx,=gPlayerParty.level ; LDRB Rb,[Ry,Rx] ; CMP Rb,#99 (indexed party level)."""
    out = []
    for lit in lits:
        pat = struct.pack("<I", lit)
        p = rom.find(pat)
        while p != -1:
            if p % 4 == 0:
                for u in range(max(0, p - 1020), p, 2):
                    L = ldr_lit(rom, u)
                    if not L or L[1] != p:
                        continue
                    for k in range(u + 2, u + 10, 2):
                        h = hw(rom, k)
                        if (h & 0xFE00) == 0x5C00:  # ldrb rd,[rn,rm]
                            c = cmp_imm(hw(rom, k + 2))
                            if c and c[0] == (h & 7) and c[1] in maxes:
                                out.append({"off": k + 2, "imm": c[1], "reg": c[0], "kind": "party-level-indexed"})
                            break
            p = rom.find(pat, p + 1)
    return out


def ev_after_calls(rom, calls, window=0x60):
    """After GetMonEVCount returns: MOVS Rx,#255 ; LSLS Rx,Rx,#1 (510) and LDR literals 0x1FD/0x1FE."""
    out = []
    for ret in sorted(calls):
        end = ret + window
        for k in range(ret, end, 2):
            h = hw(rom, k)
            if (h & 0xFF00) == 0xBD00 or (h & 0xFF87) == 0x4700 and k > ret + 8:
                end = k
                break
            j = thumb.movs_lsls_pair(rom, k, 255, 1)
            if j is not None:
                if j == k + 2:
                    out.append({"off": k, "len": 4, "kind": "ev-510-movs", "post": struct.pack("<HH", (h & 0xFF00) | 192, (hw(rom, k + 2) & ~(0x1F << 6)) | (3 << 6))})
                else:
                    out.append({"off": k, "len": 2, "kind": "ev-510-movs", "post": struct.pack("<H", (h & 0xFF00) | 192)})
                    out.append({"off": j, "len": 2, "kind": "ev-510-movs", "post": struct.pack("<H", (hw(rom, j) & ~(0x1F << 6)) | (3 << 6))})
            L = ldr_lit(rom, k)
            if L and L[1] < len(rom) - 4:
                v = struct.unpack_from("<I", rom, L[1])[0]
                if v in (0x1FD, 0x1FE):
                    out.append({"off": L[1], "len": 4, "kind": "ev-%d-literal" % v, "post": struct.pack("<I", 0x5FF if v == 0x1FD else 0x600)})
    # dedupe
    seen = {}
    for x in out:
        seen.setdefault(x["off"], x)
    return sorted(seen.values(), key=lambda x: x["off"])


def find_exp_tables(rom):
    """every copy of the Medium Fast curve (levels 2..100); stride and pointers for each."""
    row = struct.pack("<99I", *[n ** 3 for n in range(2, 101)])
    out = []
    p = rom.find(row)
    while p != -1:
        t = p - 8
        if t % 4 == 0 and struct.unpack_from("<2I", rom, t) == (0, 1):
            stride = None
            for s in (404, 1024):
                if struct.unpack_from("<I", rom, t + s + 8)[0] == 15:  # Erratic level 2
                    stride = s
            ptrs = [o for o in range(0, len(rom) - 3, 4) if False]
            pat = struct.pack("<I", GBA + t)
            q = rom.find(pat)
            while q != -1:
                if q % 4 == 0:
                    ptrs.append(q)
                q = rom.find(pat, q + 1)
            out.append({"off": t, "stride": stride, "ptrs": ptrs})
        p = rom.find(row, p + 1)
    return out


def ev_idioms_all(rom, ev_calls, radius=0x200):
    """every 510/509 idiom of code within `radius` bytes after an EV read (return points in ev_calls):
    MOVS Rx,#255 .. LSLS Rx,Rx,#1 ; MOVS Rx,#254 ; ADDS Rx,#255 ; LDR of 0x1FD / 0x1FE / 0x01FD0000 / 0x01FE0000."""
    import numpy as np
    pts = sorted(ev_calls)
    if not pts:
        return []
    arr = np.array(pts)
    out = {}

    def near(o):
        i = np.searchsorted(arr, o, side="right") - 1
        return i >= 0 and o - arr[i] <= radius

    a = np.frombuffer(rom[:len(rom) // 2 * 2], dtype="<u2")
    cand = np.nonzero(((a & 0xF8FF) == 0x20FF) | ((a & 0xF8FF) == 0x20FE) | ((a & 0xF800) == 0x4800))[0] * 2
    for k in cand:
        k = int(k)
        if not near(k):
            continue
        h = hw(rom, k)
        m = movs_imm(h)
        if m and m[1] == 255:
            j = thumb.movs_lsls_pair(rom, k, 255, 1)
            if j is not None:
                if j == k + 2:
                    out[k] = (4, struct.pack("<HH", (h & 0xFF00) | 192, (hw(rom, j) & ~(0x1F << 6)) | (3 << 6)), "510 (movs #255 ; lsls #1) -> 1536")
                else:
                    out[k] = (2, struct.pack("<H", (h & 0xFF00) | 192), "510 (movs #255 .. lsls #1) -> 1536: movs")
                    out[j] = (2, struct.pack("<H", (hw(rom, j) & ~(0x1F << 6)) | (3 << 6)), "510 (movs #255 .. lsls #1) -> 1536: lsls")
        elif m and m[1] == 254 and hw(rom, k + 2) == (0x3000 | (m[0] << 8) | 0xFF):
            out[k] = (4, struct.pack("<HH", 0x2000 | (m[0] << 8) | 192, (m[0] << 3) | m[0] | (3 << 6)), "509 (movs #254 ; adds #255) -> 1536")
        else:
            L = ldr_lit(rom, k)
            if L and L[1] + 4 <= len(rom):
                v = struct.unpack_from("<I", rom, L[1])[0]
                nv = {0x1FD: 0x5FF, 0x1FE: 0x600, 0x01FD0000: 0x05FF0000, 0x01FE0000: 0x06000000}.get(v)
                if nv:
                    out[L[1]] = (4, struct.pack("<I", nv), "literal 0x%X -> 0x%X" % (v, nv))
    return [{"off": o, "len": n, "post": p, "kind": w} for o, (n, p, w) in sorted(out.items())]


def ev_read_calls(rom, getters, evcount, ev_fields=range(26, 32)):
    """return points of GetMonEVCount calls and of GetMonData/GetBoxMonData calls with an EV field in r1."""
    pts = set(thumb.calls_to(rom, evcount)) if evcount else set()
    calls = thumb.calls_to(rom, getters)
    for ret, (t, kind, start) in calls.items():
        for k in range(max(0, start - 12), start, 2):
            h = hw(rom, k)
            if (h & 0xFF00) in (0x2100, 0x3100) and (h & 0xFF) in ev_fields:
                pts.add(ret)
                break
    return pts


def detect_data_level(rom, getters):
    """the MON_DATA_LEVEL constant of this engine: the r1 value most often loaded before a getter call that is
    followed by CMP Rn,#100 / #99 (retail 56; expansion versions differ)."""
    import collections
    calls = thumb.calls_to(rom, getters)
    c = collections.Counter()
    for ret, (t, kind, start) in calls.items():
        v = None
        for k in range(max(0, start - 16), start, 2):
            h = hw(rom, k)
            if (h & 0xFF00) == 0x2100:
                v = h & 0xFF
        if v is None:
            continue
        for k in range(ret, ret + 16, 2):
            cc = cmp_imm(hw(rom, k))
            if cc and cc[1] in (100, 99):
                c[v] += 1
                break
            if (hw(rom, k) & 0xF800) == 0xF000:
                break
    return c.most_common(1)[0][0] if c else 56


def detect_data_level_tryinc(rom, getters, users):
    """MON_DATA_LEVEL from TryIncrementMonLevel's own read: GetMonData(mon, X) ; ADDS r0,#1 (next level) inside a
    function that loads the experience table."""
    import collections
    calls = thumb.calls_to(rom, getters)
    c = collections.Counter()
    for ret, (t, kind, start) in calls.items():
        if not any(abs(u - ret) < 0x80 for u in users):
            continue
        if hw(rom, ret) != 0x3001:
            continue
        for k in range(max(0, start - 8), start, 2):
            h = hw(rom, k)
            if (h & 0xFF00) == 0x2100:
                c[h & 0xFF] += 1
    return c.most_common(1)[0][0] if c else None
