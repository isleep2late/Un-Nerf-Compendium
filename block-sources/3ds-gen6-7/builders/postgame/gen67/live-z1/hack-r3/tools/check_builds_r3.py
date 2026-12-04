#!/usr/bin/env python3
# UNTESTED DRAFT (lane R3-rom-g67hacks copy of z1/check_builds.py for hack-r3; lane Z1-gen6-7-live): runs harness_z1 on the code.bin of built trees (source code.bin + the
# tree's exefs/code.ips), with the LIVE info the build recorded, and checks the two exheaders against the layout.
# Usage: check_builds.py <builds dir> <combo> [seeds] [keys]
import json
import os
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
Z1DIR = os.path.join(os.path.dirname(os.path.dirname(HERE)), "z1")
sys.path.insert(0, Z1DIR)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools"))
import harness_z1 as H  # noqa: E402
import livez1 as Z  # noqa: E402
import post67 as P  # noqa: E402


def main():
    bdir, combo = sys.argv[1], sys.argv[2]
    seeds = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    keys = sys.argv[4].split(",") if len(sys.argv) > 4 else None
    mp = os.path.join(bdir, combo, "post-manifest.json")
    if not os.path.exists(mp):   # a hack build (hack-z1/tools/hacks67.py): register the hack keys
        mp = os.path.join(bdir, combo, "hack-manifest.json")
        sys.path.insert(0, HERE)
        import hacks67  # noqa: F401
    man = json.load(open(mp))
    ctx = P.caps67.Ctx()
    tot = bad = 0
    res = []
    for rep in man["built"]:
        key = rep["key"]
        if keys and key not in keys:
            continue
        info = rep.get("live")
        if not info:
            continue
        game = P.GAME_OF.get(key, key)
        fam = P.FAMILY[key]
        tree = os.path.join(bdir, combo, rep["label"], rep["titleId"])
        src = ctx.source_code(key)
        code = P.caps67.ips_apply(src, open(os.path.join(tree, "exefs", "code.ips"), "rb").read())
        ek = key if os.path.exists(os.path.join(Z.EXH_DIR, key + ".exh")) else game
        exh = open(os.path.join(Z.EXH_DIR, ek + ".exh"), "rb").read()
        aza = open(os.path.join(tree, "exheader.bin"), "rb").read()
        luma = open(os.path.join(tree, "luma", "exheader.bin"), "rb").read()
        L = Z.layout(exh, len(src))
        R, size = int(info["region"], 16), int(info["region_size"], 16)
        e_ok = len(code) == Z.foff(L, R + size)
        e_ok = e_ok and Z.u32(luma, 0x38) == R + size - L["daddr"] and Z.u32(luma, 0x34) * 0x1000 == Z.u32(luma, 0x38) and Z.u32(luma, 0x3C) == 0
        e_ok = e_ok and Z.u32(aza, 0x34) == L["dpages"] and Z.u32(aza, 0x38) == L["dsize"]
        e_ok = e_ok and L["daddr"] + L["dpages"] * 0x1000 + ((Z.u32(aza, 0x3C) + 0xFFF) & ~0xFFF) == R + size
        e_ok = e_ok and code[Z.foff(L, L["bss_start"]):Z.foff(L, R)] == bytes(R - L["bss_start"])
        for e in (aza, luma):
            for base in (0x370, 0x770):
                caps = [Z.u32(e, base + 4 * i) for i in range(28)]
                e_ok = e_ok and any(c >> 24 == 0xF4 and c & (1 << 16) for c in caps)
            e_ok = e_ok and e[:0x30] == exh[:0x30] and e[0x40:0x370] == exh[0x40:0x370]
        t = time.time()
        rm = rep.get("rematch") if "rematch" in info else None
        n, b = H.run_rev(game if key in getattr(sys.modules.get("hacks67"), "HACK7", ()) else key, game, fam, code, info, rm, "facility" in info, seeds=seeds)
        n += 1
        b += 0 if e_ok else 1
        tot += n
        bad += b
        res.append(dict(key=key, label=rep["label"], cases=n, failures=b, exheader_ok=e_ok, rematch="rematch" in info,
                        facility="facility" in info, region=info["region"], seconds=round(time.time() - t, 1)))
        print("%-5s %-5s %s cases %4d failures %d exheader %s (%.0fs)" % (key, rep["label"], combo, n, b, e_ok, time.time() - t), flush=True)
    print("TOTAL", combo, "cases", tot, "failures", bad)
    json.dump(dict(combo=combo, total=tot, failures=bad, revisions=res), open(os.path.join(os.path.dirname(HERE), "logs", "check_%s_%s.json" % ("_".join(bdir.rstrip("/").split("/")[-2:]), combo)), "w"), indent=1)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
