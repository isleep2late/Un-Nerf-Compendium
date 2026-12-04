"""UNTESTED DRAFT (2026-12-02, lane K3-gen3-hacks-live). Shared by the three families' builders (fr/, em/, x3/):
the LIVE sub-switch, the generator blob + the hack's table as one '.lg' section, its free region, and the theme ids."""
import hashlib
import json
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = os.path.dirname(HERE)
GBA = 0x08000000
LG_BLOB = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/livegen-q14/build/gba-thumb/livegen.bin"
TABLES = os.path.join(LIVE, "tables")
LIVE_BLOCKS = ("REMATCH", "FACILITYHACKMONS")
MARKER_LIVE = {"REMATCH": b"IS2L-K3-RMLIVE\0\0", "FACILITYHACKMONS": b"IS2L-K3-FHLIVE\0\0"}
LG_ALIGN = 0x100
LG_GUARD = 0x100


def modes_from_env():
    """REMATCH_MODE / FACILITYHACKMONS_MODE (build.sh): LIVE (default) or POOL."""
    return {"REMATCH": os.environ.get("K3_REMATCH_MODE", "LIVE"),
            "FACILITYHACKMONS": os.environ.get("K3_FH_MODE", "LIVE")}


def table_path(hack):
    return os.path.join(TABLES, hack + ".lgt")


def lg_size(hack):
    a = os.path.getsize(LG_BLOB)
    return ((a + 3) & ~3) + os.path.getsize(table_path(hack))


def lg_asm(hack):
    return ["\t.section .lg,\"a\"", "\t.align 2", "\t.global lg_code", "lg_code:", "\t.incbin \"%s\"" % LG_BLOB,
            "\t.align 2", "\t.global lg_table", "lg_table:", "\t.incbin \"%s\"" % table_path(hack)]


def lg_check(hack, data):
    """the .lg bytes are the blob and the table byte for byte"""
    blob = open(LG_BLOB, "rb").read()
    tab = open(table_path(hack), "rb").read()
    pad = ((len(blob) + 3) & ~3) - len(blob)
    return data == blob + b"\0" * pad + tab or data == blob + b"\xff" * pad + tab


def theme_id(hack, type_name):
    """the hack's own type id for a theme type name (from its table), or 0xFF (mixed) when it has none"""
    n = json.load(open(os.path.join(TABLES, hack + ".names.json")))
    for nm, t in zip(n["types"], n["typeid"]):
        if nm.lower() == (type_name or "").lower():
            return t
    return 0xFF


def ptr_set(rom):
    w = np.frombuffer(rom[:len(rom) // 4 * 4], dtype="<u4")
    return w[(w >= GBA) & (w < GBA + len(rom))]


STRAY = {}


def find_region(roms, need, avoid, label="", max_stray=None):
    """0x100-aligned run of `need` bytes (+0x100 guard each side) that is 0xFF in every ROM given (plain hack, its
    Un-Nerf build), outside every `avoid` range (other blocks' regions and sites, other lanes' caves and LEVEL255/EVTOTAL
    bytes). Among those, the one with the fewest aligned ROM words pointing into it (these 32 MiB hacks hold tens of
    thousands of stray 0x09xxxxxx data words; no free run of this size in Heart & Soul or SoulGold is free of them),
    highest first on a tie. The count is recorded in STRAY and reported."""
    base = roms[0]
    words = np.sort(np.concatenate([ptr_set(r) for r in roms]))
    o = (len(base) - need - LG_GUARD) & ~(LG_ALIGN - 1)
    ff = b"\xff" * (need + 2 * LG_GUARD)
    best = None
    while o > 0x400000:
        lo, hi = o - LG_GUARD, o + need + LG_GUARD
        if not any(a < hi and lo < b for a, b in avoid) and all(r[lo:hi] == ff for r in roms):
            st = int(np.searchsorted(words, GBA + hi) - np.searchsorted(words, GBA + lo))
            if best is None or st < best[1]:
                best = (o, st)
                if st == 0:
                    break
        o -= LG_ALIGN
    if best is None:
        raise RuntimeError("%s: no free region of 0x%X bytes for the live generator" % (label, need))
    STRAY[(label, best[0])] = best[1]
    return best[0]


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def ips_ranges(path):
    sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-r8b/tools")
    from sigs import caps
    return [(o, o + len(b)) for o, b, _ in caps.romio.ips_decode(open(path, "rb").read())]
