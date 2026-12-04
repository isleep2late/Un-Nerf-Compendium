"""Lane R1 (UNTESTED DRAFT): writes en/engine/unnerf/level255_en.asm, the English tree's LEVEL255 block. The English demo is the
translation of the Japanese Gold debug build and keeps its code at the same addresses (checked here: every site's bytes and 8
bytes around each are the same in the English Un-Nerf build). Each changed run of the Japanese Gold debug build (switch off ->
on, from jp/ source) becomes a fixed section that writes the new bytes when UNC_LEVEL255 is defined and the old bytes when not;
the helper block keeps its labels (from the Japanese .sym). Rare Candy (bank 03, inside the disassembled dumps) is edited in
en/engine/dumps/bank03.asm instead."""
import os, re, sys
W = os.path.dirname(os.path.abspath(__file__))
off = open(os.path.join(W, "out/jp-off/pokegold-spaceworld-debug-correctheader.gb"), "rb").read()
on = open(os.path.join(W, "out/jp-on/pokegold-spaceworld-debug-correctheader.gb"), "rb").read()
en = open("/home/gyarados/AI/is2l-cloud/unc-gbjp/work/spaceworld/postgame/en/pokegold-spaceworld-correctheader.gb", "rb").read()
sym = {}
for l in open(os.path.join(W, "out/jp-on/pokegold-spaceworld-debug-correctheader.map")):
    m = re.match(r"\s+\$([0-9a-f]{4}) = (UnNerf\w+)$", l)
    if m:
        sym[m.group(2)] = int(m.group(1), 16)
runs, i = [], 0
while i < len(off):
    if off[i] != on[i]:
        j = i
        while j < len(off) and (off[j] != on[j] or (j + 1 < len(off) and off[j + 1] != on[j + 1])):
            j += 1
        runs.append((i, j))
        i = j
    else:
        i += 1
skip = {0x14E, 0x3 * 0x4000 + 0x2E7A}
out = ['INCLUDE "constants.asm"', ""]
fails = []
for s, t in runs:
    if s in skip:
        continue
    if en[s - 8:t + 8] != off[s - 8:t + 8]:
        fails.append("0x%X: English bytes differ" % s)
    bank, addr = s // 0x4000, (s if s < 0x4000 else 0x4000 + s % 0x4000)
    kind = "ROM0[$%04X]" % addr if bank == 0 else "ROMX[$%04X], BANK[$%02X]" % (addr, bank)
    out.append('SECTION "UNC Level255 %02X:%04X", %s' % (bank, addr, kind))
    out.append("IF DEF(UNC_LEVEL255)")
    labels = {v: k for k, v in sym.items()} if bank == 0 else {}
    k = s
    while k < t:
        if k in labels:
            out.append("%s::" % labels[k])
        e = min([x for x in labels if x > k] + [t])
        out.append("\tdb " + ", ".join("$%02X" % b for b in on[k:e]))
        k = e
    out.append("ELSE")
    out.append("\tdb " + ", ".join("$%02X" % b for b in off[s:t]))
    out.append("ENDC")
    out.append("")
os.makedirs(os.path.join(W, "en/engine/unnerf"), exist_ok=True)
open(os.path.join(W, "en/engine/unnerf/level255_en.asm"), "w").write("\n".join(out) + "\n")
print("runs", len(runs), "written", sum(1 for l in out if l.startswith("SECTION")), "fails", fails)
sys.exit(1 if fails else 0)
