#!/usr/bin/env python3
"""UNTESTED DRAFT (2026-12-02, lane P2). Shows from the Heart & Soul ROM itself which EWRAM the Dome/Factory set cache
may use (the release ELF does not match the ROM: CB2_InitBattle and gEnemyParty sit elsewhere, so its map is not used).
  1. every Thumb `ldr rX, [pc, #imm]` that lies inside a function the refsym pass located: its literal, when it is an
     EWRAM address, is a variable the code uses; the highest such literal and the refsym object there (with its size)
     give the end of the EWRAM the game uses;
  2. the cache range must lie above that end, inside EWRAM, and no literal of (1) may point into it;
  3. no aligned word of any byte written by the Un-Nerf build or by any Heart & Soul add-on (K3's blocks, H1's
     LEVEL255/EVTOTAL) may point into it.
    python3 -I p2_ewram.py CACHE_BASE CACHE_SIZE OUTDIR"""
import bisect
import gzip
import json
import os
import struct
import sys

import numpy as np

PG = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame"
REFSYM = "/home/gyarados/AI/is2l-cloud/v104-draft/hack-unnerf/refsym/heart-and-soul-2.0.6.json.gz"
PLAIN = "/mnt/hdd2/Pokemon_ROM_Hacks_Ready/Plain/Pokemon Heart & Soul (v2.0.6) [Emerald].gba"
UNNERF = "/mnt/hdd2/Pokemon_ROM_Hacks_Ready/Untested/Pokemon Heart & Soul (v2.0.6) [Emerald] [Un-Nerf UNTESTED].gba"
ADDONS = [os.path.join(PG, "gen3-hacks-live-l2/x3/out/hacks/heart-and-soul/addons"),
          os.path.join(PG, "gen3-hacks-h1/out/hacks/heart-and-soul/addons")]
EW_LO, EW_HI = 0x02000000, 0x02040000


def ips_records(b):
    o, out = 5, []
    while o + 3 <= len(b) and b[o:o + 3] != b"EOF":
        off = int.from_bytes(b[o:o + 3], "big")
        n = int.from_bytes(b[o + 3:o + 5], "big")
        if n == 0:
            n2 = int.from_bytes(b[o + 5:o + 7], "big")
            out.append((off, bytes([b[o + 7]]) * n2))
            o += 8
        else:
            out.append((off, b[o + 5:o + 5 + n]))
            o += 5 + n
    return out


def main(argv):
    base, size, od = int(argv[0], 16), int(argv[1], 16), argv[2]
    rom = open(PLAIN, "rb").read()
    un = open(UNNERF, "rb").read()
    sy = json.load(gzip.open(REFSYM))["symbols"]
    fns, objs = [], []
    for k, v in sy.items():
        a = v.get("addr")
        if not isinstance(a, str):
            continue
        a = int(a, 16)
        if 0x08000000 <= a < 0x0A000000 and v.get("kind") == "func" and v.get("size"):
            fns.append((a & ~1, 0, v["size"]))
        if EW_LO <= a < EW_HI and v.get("size"):
            objs.append((a, v["size"], k, v.get("conf")))
    fns = sorted((a, a + s) for a, _, s in fns)
    starts = [a for a, _ in fns]
    h = np.frombuffer(rom[:len(rom) // 2 * 2], dtype="<u2")
    pos = np.nonzero((h & 0xF800) == 0x4800)[0] * 2
    tgt = ((pos + 4) & ~3) + (h[pos // 2] & 0xFF).astype(np.int64) * 4
    keep = tgt + 4 <= len(rom)
    pos, tgt = pos[keep], tgt[keep]
    w = np.frombuffer(rom[:len(rom) // 4 * 4], dtype="<u4")
    val = w[tgt // 4]
    m = (val >= EW_LO) & (val < EW_HI)
    lits = []
    for p, v in zip(pos[m].tolist(), val[m].tolist()):
        ga = 0x08000000 + p
        i = bisect.bisect_right(starts, ga) - 1
        if i >= 0 and fns[i][0] <= ga < fns[i][1]:
            lits.append((v, ga))
    used_max = max(v for v, _ in lits)
    at = [o for o in objs if o[0] <= used_max < o[0] + o[1]] or [max((o for o in objs if o[0] <= used_max), key=lambda o: o[0])]
    obj = max(at, key=lambda o: o[0] + o[1])
    end = max(used_max + 4, obj[0] + obj[1], max(o[0] + o[1] for o in objs))
    checks = []

    def ok(what, cond):
        checks.append([what, bool(cond)])

    ok("cache 0x%08X-0x%08X lies inside EWRAM" % (base, base + size), EW_LO <= base and base + size <= EW_HI)
    ok("cache starts above the end of the EWRAM the game uses (0x%08X)" % end, base >= end)
    ok("no code literal points into the cache", not any(base <= v < base + size for v, _ in lits))
    ok("no code literal points within 0x80 bytes below the cache (base+offset accesses)",
       not any(base - 0x80 <= v < base for v, _ in lits))
    written = []
    for d in ADDONS:
        for f in sorted(os.listdir(d)):
            if f.endswith(".ips") and "allblocks" not in f:
                written += [(f, o, b) for o, b in ips_records(open(os.path.join(d, f), "rb").read())]
    diff = np.nonzero(np.frombuffer(rom, np.uint8) != np.frombuffer(un, np.uint8))[0]
    unw = np.frombuffer(un[:len(un) // 4 * 4], dtype="<u4")
    unhit = []
    if len(diff):
        idx = np.unique(diff // 4)
        vv = unw[idx]
        unhit = [hex(0x08000000 + int(i) * 4) for i in idx[(vv >= base) & (vv < base + size)]]
    ok("no word the Un-Nerf build changes points into the cache", not unhit)
    addhit = []
    for f, o, b in written:
        for k in range((-o) % 4, len(b) - 3, 4):
            x = struct.unpack_from("<I", b, k)[0]
            if base <= x < base + size:
                addhit.append((f, hex(o + k)))
    ok("no word written by any Heart & Soul add-on (%d IPS records) points into the cache" % len(written), not addhit)
    rep = {"cache": "0x%08X-0x%08X" % (base, base + size), "code_literals_in_ewram": len(lits),
           "highest_code_literal": "0x%08X (ldr at 0x%08X)" % max(lits),
           "object_there": {"name": obj[2], "addr": "0x%08X" % obj[0], "size": obj[1], "conf": obj[3]},
           "highest_refsym_object_end": "0x%08X" % max(o[0] + o[1] for o in objs),
           "ewram_used_end": "0x%08X" % end, "free": "0x%08X-0x%08X" % (end, EW_HI),
           "release_elf_note": "pokehns-release.elf's .ewram.sbss ends at 0x0203C8E4, but the ELF does not match "
                               "this ROM (other addresses), so only the ROM's own code is used here",
           "unnerf_hits": unhit, "addon_hits": addhit, "checks": checks, "pass": all(c[1] for c in checks)}
    os.makedirs(od, exist_ok=True)
    open(os.path.join(od, "p2-ewram.json"), "w").write(json.dumps(rep, indent=1) + "\n")
    print(json.dumps(rep, indent=1))
    return 0 if rep["pass"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
