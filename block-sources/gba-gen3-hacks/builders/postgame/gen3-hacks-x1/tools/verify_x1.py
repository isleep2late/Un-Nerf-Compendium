#!/usr/bin/env python3
"""X1 host-side check (no emulation): on each hack's all-blocks ROM, walk every CHOICES / REMATCH step-trigger
script from its patched site with the script disassembler (following goto/call/branches) and require that every
command reached decodes; counts the commands, ends and region commands reached."""
import glob, json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h2lib as L
GBA = L.GBA
out = {}
bad = 0
for hk in "unbound unbound-za radical-red gaia odyssey vega ghost-grey".split():
    d = os.path.join(L.H2, "out", "hacks", hk)
    rom = L.rd(glob.glob(os.path.join(d, "*.gba"))[0])
    sites = json.load(open(os.path.join(d, "sites.json")))["blocks"]
    starts = [int(s["rom"], 16) for s in sites["CHOICES"]["sites"] if s["post"].startswith("05")]
    starts += [int(s["rom"], 16) for s in sites["REMATCH"]["sites"] if "step trigger" in s["what"]]
    reg = [s for s in sites["CHOICES"]["sites"] if "region" in s["what"]][0]
    r0, r1 = int(reg["rom"], 16), int(reg["rom"], 16) + reg["len"]
    n_cmd, ends, errs, inreg = 0, 0, [], set()
    for st in starts:
        for o, op, b in L.disasm_script(rom, st, limit=4000):
            n_cmd += 1
            if b is None:
                errs.append("undecodable 0x%02X at 0x%07X (from 0x%07X)" % (op, GBA + o, GBA + st))
                continue
            if r0 <= o < r1:
                inreg.add(o)
            if op in (0x02, 0x03):
                ends += 1
    out[hk] = {"walk_starts": len(starts), "commands": n_cmd, "ends_reached": ends,
               "region_commands_reached": len(inreg), "errors": errs[:5]}
    bad += len(errs)
    print(hk, out[hk])
json.dump(out, open(os.path.join(L.H2, "out", "verify_x1.json"), "w"), indent=1)
print("errors", bad)
sys.exit(1 if bad else 0)
