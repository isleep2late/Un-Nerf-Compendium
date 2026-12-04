#!/usr/bin/env python3
"""R8b: LEVEL255 / EVTOTAL sites in FireRed-based hacks found by SIGNATURE.

Each retail FireRed function that round 6 (gen3-caps/caps.py) patched becomes a masked byte signature:
BL pairs, literal-pool words and the patch-site bytes themselves are wildcards. The signature is searched in
the hack ROM; the site is then hack_func + (retail_site - retail_func), and the hack's own bytes there decide:
equal to the retail pre-image -> patched; equal to the patched bytes -> the hack already did it; anything
else -> reported (the hack changed that check), never written blind.
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sigs  # noqa
from sigs import caps  # noqa

GBA = caps.GBA
BUILD = os.path.join(os.path.dirname(HERE), "build")
_cache = {}


def retail(game):
    if game in _cache:
        return _cache[game]
    g = caps.GAMES[game]
    clean = caps.rd(g["clean"])
    funcs = caps.disasm(g["elf"], os.path.join(BUILD, game + ".dis"))
    syms = caps.symbols(g["elf"])
    lv, _ = caps.level255_sites(g, clean, funcs, syms, GBA + g["cave"])
    ev, _ = caps.evtotal_sites(g, clean, funcs)
    _cache[game] = (g, clean, funcs, syms, lv, ev)
    return _cache[game]


def func_sig(clean, f, site_offs):
    b, m = sigs.func_mask(clean, f)
    m = bytearray(m)
    a0 = (f["addr"] & ~1) - GBA
    for o, n in site_offs:
        for k in range(o - a0, o - a0 + n):
            if 0 <= k < len(m):
                m[k] = 0
    return b, bytes(m)


def func_of(game, off):
    """retail function (by address) holding ROM offset off."""
    g, clean, funcs, syms, lv, ev = retail(game)
    a = off + GBA
    best = None
    for f in funcs:
        fa = f["addr"] & ~1
        if fa <= a and f["ins"] and a <= f["ins"][-1]["a"] + 2:
            if best is None or fa > (best["addr"] & ~1):
                best = f
    return best


def site_funcs(game):
    g, clean, funcs, syms, lv, ev = retail(game)
    out = {}
    for s in lv.list + ev.list:
        f = func_of(game, s["off"])
        if f is None:
            continue
        s["faddr"] = f["addr"] & ~1
        out.setdefault(s["faddr"], (f, []))[1].append((s["off"], len(s["post"])))
    return out


def locate(game, rom, names=None, taken=None):
    """retail function address -> hack ROM offset of the function, by masked signature (site bytes wildcarded)."""
    g, clean, funcs, syms, lv, ev = retail(game)
    sf = site_funcs(game)
    byname = {fa: f for fa, (f, _) in sf.items()}
    sites = {fa: v for fa, (_, v) in sf.items()}
    taken = set() if taken is None else taken
    out = {}
    for n in (names or sorted(byname)):
        f = byname[n]
        b, m = func_sig(clean, f, sites.get(n, []))
        hits = sigs.find_masked(rom, b, m, limit=8)
        ra = (f["addr"] & ~1) - GBA
        hits = [h for h in hits if h not in taken]
        if not hits:
            out[n] = None
            continue
        h = ra if ra in hits else min(hits, key=lambda x: abs(x - ra))
        taken.add(h)
        out[n] = {"off": h, "retail": ra, "len": len(b), "hits": len(hits)}
    return out


def all_word_refs(rom, value):
    v = struct.pack("<I", value)
    out = []
    p = rom.find(v)
    while p != -1:
        if p % 4 == 0:
            out.append(p)
        p = rom.find(v, p + 1)
    return out


def ldr_users(rom, lit_off, back=1024):
    """Thumb LDR (literal) instructions that load the word at lit_off."""
    users = []
    for o in range(max(0, lit_off - back), lit_off, 2):
        hw = struct.unpack_from("<H", rom, o)[0]
        if (hw & 0xF800) == 0x4800:
            tgt = ((o + 4) & ~3) + (hw & 0xFF) * 4
            if tgt == lit_off:
                users.append(o)
    return users


def map_sites(game, rom, site_list, loc):
    """Map retail sites into the hack via located functions; classify each."""
    res = []
    for s in site_list:
        f = s["func"]
        L = loc.get(s.get("faddr"))
        if L is None:
            res.append({"site": s, "state": "func-not-found"})
            continue
        ho = L["off"] + (s["off"] - L["retail"])
        cur = bytes(rom[ho:ho + len(s["post"])])
        if cur == s["pre"]:
            st = "patch"
        elif cur == s["post"]:
            st = "already"
        else:
            st = "differs"
        res.append({"site": s, "hoff": ho, "cur": cur, "state": st})
    return res


def free_cave(roms, need, lo=0x00800000, hi=None, align=0x1000):
    """first 0xFF run of `need` bytes free in every given ROM and not pointed at by any ROM word."""
    base = roms[0]
    hi = hi or len(base)
    o = lo
    while o + need <= hi:
        ok = all(len(r) >= o + need and r[o:o + need] == b"\xff" * need for r in roms)
        if ok:
            return o
        o += align
    return None


def no_refs_into(rom, lo, hi):
    a, z = GBA + lo, GBA + hi
    for o in range(0, len(rom) - 3, 4):
        w = struct.unpack_from("<I", rom, o)[0]
        if a <= (w & ~1) < z:
            return False
    return True


def window_sig(game, s, before=40, after=40):
    """masked window around one retail site, clipped to its function."""
    g, clean, funcs, syms, lv, ev = retail(game)
    f = func_of(game, s["off"])
    b, m = sigs.func_mask(clean, f)
    a0 = (f["addr"] & ~1) - GBA
    m = bytearray(m)
    for t in lv.list + ev.list:
        for k in range(t["off"] - a0, t["off"] - a0 + len(t["post"])):
            if 0 <= k < len(m):
                m[k] = 0
    lo = max(0, s["off"] - a0 - before)
    hi = min(len(b), s["off"] - a0 + len(s["post"]) + after)
    return b[lo:hi], bytes(m[lo:hi]), s["off"] - a0 - lo


def map_sites_window(game, rom, res, before=40, after=40):
    """second pass for func-not-found sites: a window signature, accepted only when unique."""
    for x in res:
        if x["state"] != "func-not-found":
            continue
        s = x["site"]
        if len(s["post"]) > 8:
            continue
        b, m, d = window_sig(game, s, before, after)
        hits = sigs.find_masked(rom, b, m, limit=3)
        if len(hits) != 1:
            x["window"] = len(hits)
            continue
        ho = hits[0] + d
        cur = bytes(rom[ho:ho + len(s["post"])])
        x.update({"hoff": ho, "cur": cur, "via": "window",
                  "state": "patch" if cur == s["pre"] else ("already" if cur == s["post"] else "differs")})
    return res


def map_sites_inplace(game, rom, res, before=24, after=24, max_diff=4):
    """third pass: the function still sits at its retail address with a few changed bytes (CFRU byte
    replacements, hooks elsewhere): accept the retail offset when the masked window differs in at most
    max_diff bytes and the site itself holds the retail pre-image (or the stride CFRU already wrote)."""
    for x in res:
        if x["state"] != "func-not-found":
            continue
        s = x["site"]
        b, m, d = window_sig(game, s, before, after)
        st = s["off"] - d
        seg = rom[st:st + len(b)]
        diff = sum(1 for k in range(len(b)) if m[k] and seg[k] != b[k])
        if diff > max_diff:
            x["inplaceDiff"] = diff
            continue
        ho = s["off"]
        cur = bytes(rom[ho:ho + len(s["post"])])
        x.update({"hoff": ho, "cur": cur, "via": "in-place(diff %d)" % diff,
                  "state": "patch" if cur == s["pre"] else ("already" if cur == s["post"] else "differs")})
    return res
