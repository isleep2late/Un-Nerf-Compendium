#!/usr/bin/env python3
"""R8b LEVEL255 + EVTOTAL sites for one Gen 3 hack, found by signature (never fixed retail addresses).

FireRed-based hacks: retail function signatures (frfam) + hook following + semantic scanners.
Emerald-based hacks: refsym function addresses + semantic scanners (see em_rules in this file).
Output: a list of sites {off, pre, post, block, what, via}.
"""
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import frfam  # noqa
import scan  # noqa
import sigs  # noqa
import thumb  # noqa
from sigs import caps  # noqa

GBA = caps.GBA
TABLE_WORDS = 6 * 256 + 1


class HackError(Exception):
    pass


def site(off, pre, post, block, what, via):
    return {"off": off, "pre": bytes(pre), "post": bytes(post), "block": block, "what": what, "via": via}


def pointer_set(rom):
    a = np.frombuffer(rom[:len(rom) // 4 * 4], dtype="<u4")
    return a


def find_cave(roms, need, prefer_below=0x1000000):
    """0xFF run free in every given ROM, 4 KiB aligned, with no ROM word pointing into it."""
    base = roms[0]
    words = [pointer_set(r) for r in roms]
    cands = []
    step = 0x1000
    ff = b"\xff" * need
    for o in range(0x00400000, len(base) - need, step):
        if base[o:o + need] != ff:
            continue
        # leave 0x100 bytes of 0xFF before it, in case the hack's own data ends in 0xFF bytes
        if base[o - 0x100:o] != b"\xff" * 0x100:
            continue
        if any(r[o:o + need] != ff for r in roms[1:]):
            continue
        lo, hi = GBA + o - 0x100, GBA + o + need + 0x100
        if any(int(((w >= lo) & (w < hi)).sum()) for w in words):
            continue
        cands.append(o)
        if o < prefer_below:
            return o
        if len(cands) > 0:
            return o
    return cands[0] if cands else None


def cmp_retarget(hw, imm):
    return (hw & 0xFF00) | imm


def follow_hook(rom, off, pre):
    """retail CMP site replaced by 'ldr rX,[pc,#0]; bx rX; .word target' (possibly after a nop):
    find the same CMP (register and immediate) in the first 0x80 bytes of the hook routine."""
    for k in range(off - 4, off + 4, 2):
        L = thumb.ldr_lit(rom, k)
        if not L:
            continue
        reg, lit = L
        if thumb.hw(rom, k + 2) != (0x4700 | (reg << 3)):
            continue
        tgt = struct.unpack_from("<I", rom, lit)[0]
        if not (GBA <= tgt < GBA + len(rom)):
            continue
        t = (tgt & ~1) - GBA
        want = struct.unpack_from("<H", pre)[0]
        hits = [o for o in range(t, t + 0x80, 2) if thumb.hw(rom, o) == want]
        if len(hits) == 1:
            return hits[0], t
    return None, None


def fr_sites(h, rom, extra_roms):
    """LEVEL255 and EVTOTAL sites in a FireRed-based hack."""
    g, clean, funcs, syms, lv, ev = frfam.retail("fr")
    loc = frfam.locate("fr", rom)
    res = frfam.map_sites("fr", rom, lv.list + ev.list, loc)
    res = frfam.map_sites_window("fr", rom, res)
    res = frfam.map_sites_inplace("fr", rom, res)
    lvids = {id(s) for s in lv.list}
    notes = []
    out = []
    unresolved = []
    tabs = scan.find_exp_tables(rom)
    rtab = syms["gExperienceTables"] - GBA
    rt = [t for t in tabs if t["off"] == rtab]
    big = [t for t in tabs if t["stride"] == 1024 and t["ptrs"]]
    own_table = None
    for x in res:
        s = x["site"]
        blk = "LEVEL255" if id(s) in lvids else "EVTOTAL"
        if s["func"] == "gExperienceTables (extended)":
            continue
        st = x["state"]
        if st == "patch":
            if s["what"].startswith("gExperienceTables pointer"):
                out.append(dict(site(x["hoff"], x["cur"], b"TABLEPTR", blk, s["what"], "retail-signature:" + s["func"]), tableptr=True))
            else:
                out.append(site(x["hoff"], x["cur"], s["post"], blk, s["what"], "retail-signature:" + s["func"] + (" (window)" if x.get("via") else "")))
            continue
        if st == "already":
            notes.append("%s %s: the hack already has the patched bytes at 0x%X" % (blk, s["func"], x["hoff"]))
            continue
        if st == "differs":
            cur = x["cur"]
            if s["what"].startswith("gExperienceTables pointer"):
                v = struct.unpack_from("<I", cur)[0]
                if any(GBA + t["off"] == v for t in big):
                    own_table = v
                    continue
            if "stride 404" in s["what"]:
                # the hack's own stride 1024 (movs #32 ; lsls #5 or the lsls half of it)
                if cur in (b"\x20\x20", b"\x20\x21", b"\x20\x25") or (len(cur) == 2 and (struct.unpack("<H", cur)[0] & 0xF800) == 0x0000 and ((struct.unpack("<H", cur)[0] >> 6) & 31) == 5):
                    continue
                if (struct.unpack("<H", cur)[0] & 0xF8FF) == 0x2020:
                    continue
            if len(cur) == 2:
                c = thumb.cmp_imm(struct.unpack("<H", cur)[0])
                p = thumb.cmp_imm(struct.unpack("<H", s["pre"])[0])
                if c and p and c[0] == p[0] and c[1] in (250, 249) and p[1] in (100, 99):
                    out.append(site(x["hoff"], cur, struct.pack("<H", cmp_retarget(struct.unpack("<H", cur)[0], 255 if c[1] == 250 else 254)),
                                    blk, s["what"].split(" (cmp")[0] + " (the hack's own maximum %d -> %d)" % (c[1], 255 if c[1] == 250 else 254),
                                    "retail-signature:" + s["func"]))
                    continue
            ho, t = follow_hook(rom, x["hoff"], s["pre"])
            if ho is not None:
                out.append(site(ho, s["pre"], s["post"], blk, s["what"] + " (inside the hack's hook routine at 0x%08X)" % (GBA + t),
                                "hook-follow:" + s["func"]))
                continue
            unresolved.append((blk, s["func"], x["hoff"], s["pre"].hex(), cur.hex()))
            continue
        # func-not-found: try hook-follow at the retail offset itself (the hook sits where the function was)
        ho, t = follow_hook(rom, s["off"], s["pre"]) if len(s["post"]) == 2 else (None, None)
        if ho is not None:
            out.append(site(ho, s["pre"], s["post"], blk, s["what"] + " (inside the hack's hook routine at 0x%08X)" % (GBA + t),
                            "hook-follow:" + s["func"]))
            continue
        unresolved.append((blk, s["func"], None, s["pre"].hex(), None))
    return out, unresolved, notes, own_table, rt, big


def semantic_sites(rom, getters, evcount, data_level, maxes, struct_level, have):
    out = []
    calls = thumb.calls_to(rom, getters)
    for x in scan.level_after_calls(rom, calls, data_level=data_level, maxes=maxes):
        hw = thumb.hw(rom, x["off"])
        new = 255 if x["imm"] in (100, 250) else 254
        out.append(site(x["off"], struct.pack("<H", hw), struct.pack("<H", cmp_retarget(hw, new)), "LEVEL255",
                        "maximum-level check after GetMonData(MON_DATA_LEVEL) (cmp #%d -> #%d)" % (x["imm"], new), "semantic:getmondata-level"))
    if struct_level:
        for x in scan.level_struct(rom, maxes=maxes):
            hw = thumb.hw(rom, x["off"])
            new = 255 if x["imm"] in (100, 250) else 254
            out.append(site(x["off"], struct.pack("<H", hw), struct.pack("<H", cmp_retarget(hw, new)), "LEVEL255",
                            "maximum-level check on struct Pokemon .level (cmp #%d -> #%d)" % (x["imm"], new), "semantic:struct-level"))
    seen = {s["off"] for s in have}
    new = []
    for s in out:
        if any(s["off"] < t["off"] + len(t["post"]) and t["off"] < s["off"] + len(s["post"]) for t in have + new):
            continue
        new.append(s)
    return new


def maxidx_sites(rom, table_off, have):
    """table[curve][MAX_LEVEL] in readers of a stride-1024 table (CFRU SetMonExpWithMaxLevelCheck):
    MOVS Rx,#200 ; LSLS Rx,Rx,#1 (index 400) near an LDR of the table -> MOVS Rx,#255 ; LSLS Rx,Rx,#2."""
    out = []
    for p in frfam.all_word_refs(rom, GBA + table_off):
        for u in frfam.ldr_users(rom, p):
            for k in range(max(0, u - 0x30), u + 0x30, 2):
                m = thumb.movs_imm(thumb.hw(rom, k))
                if m and m[1] == 200:
                    l = thumb.lsls_imm(thumb.hw(rom, k + 2))
                    if l and l[0] == m[0] and l[1] == m[0] and l[2] == 1:
                        pre = rom[k:k + 4]
                        post = struct.pack("<HH", (thumb.hw(rom, k) & 0xFF00) | 255, (thumb.hw(rom, k + 2) & ~(0x1F << 6)) | (2 << 6))
                        if not any(k < t["off"] + len(t["post"]) and t["off"] < k + 4 for t in have + out):
                            out.append(site(k, pre, post, "LEVEL255", "table[curve][MAX_LEVEL] index 400 -> 1020 (level 255) near the table load",
                                            "semantic:maxlevel-index"))
    return out
