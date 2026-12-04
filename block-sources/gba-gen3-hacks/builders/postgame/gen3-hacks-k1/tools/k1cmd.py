"""UNTESTED DRAFT (lane K1). Script command lengths of an expansion-era tree (Heart & Soul 2.0.6, expansion 1.15.2 for
SoulGold, Elite Redux): opcode order from data/script_cmd_table.inc (script_cmd_table_entry SCR_OP_* or .4byte ScrCmd_*),
lengths from asm/macros/event.inc (lane X2's gen_cmdlen_em.py method, read-only source trees).
    python3 -I k1cmd.py <tree> <out.json>"""
import json
import re
import sys

T = sys.argv[1]
tab = open(T + "/data/script_cmd_table.inc").read()
OPS, FN = {}, {}
n = 0
for line in tab.splitlines():
    m = re.match(r"\s*script_cmd_table_entry\s+(SCR_OP_\w+)\s+(\w+)", line) or re.match(r"\s*\.4byte\s+(ScrCmd_\w+)", line)
    if m:
        if m.group(1).startswith("SCR_OP_"):
            OPS[m.group(1)] = n
            FN[n] = m.group(2)
        else:
            FN[n] = m.group(1)
        n += 1
SZ = {".byte": 1, ".2byte": 2, ".4byte": 4}
out, names, cond = {}, {}, {}
cur = None
for line in open(T + "/asm/macros/event.inc"):
    s = line.split("@")[0].strip()
    m = re.match(r"\.macro\s+(\w+)", s)
    if m:
        cur = {"name": m.group(1), "op": None, "len": 0, "if": 0, "done": False}
        continue
    if cur is None:
        continue
    if s.startswith(".endm"):
        if cur["op"] is not None and cur["op"] not in out:
            out[cur["op"]] = cur["len"]; names[cur["op"]] = cur["name"]; cond[cur["op"]] = cur["if"]
        cur = None
        continue
    if s.startswith(".if") or s.startswith(".else"):
        cur["if"] += 1
        if cur["op"] is not None:
            cur["done"] = True
        continue
    if cur["done"] or not s or s.startswith(".endif"):
        continue
    m = re.match(r"(\.byte|\.2byte|\.4byte)\s+(.*)", s)
    if m:
        v = m.group(2).strip()
        if cur["op"] is None:
            if m.group(1) == ".byte" and re.match(r"0x[0-9a-fA-F]+$", v):
                cur["op"] = int(v, 16)
            elif m.group(1) == ".byte" and v in OPS:
                cur["op"] = OPS[v]
            else:
                cur["done"] = True
                continue
        cur["len"] += SZ[m.group(1)] * (len(v.split(",")) if "," in v else 1)
    elif cur["op"] is not None:
        cur["done"] = True
        cur["if"] += 100
json.dump({"tree": T, "len": {"%02X" % k: v for k, v in sorted(out.items())},
           "name": {"%02X" % k: names[k] for k in sorted(out)}, "fn": {"%02X" % k: FN[k] for k in sorted(FN)},
           "cond": {"%02X" % k: cond[k] for k in sorted(out) if cond[k]}}, open(sys.argv[2], "w"), indent=0)
print(T.split("/")[-1], len(out), "opcodes of", n, "; conditional:", {"%02X" % k: names[k] for k in out if cond[k]})
print("  no macro:", {"%02X" % k: FN[k] for k in FN if k not in out})
