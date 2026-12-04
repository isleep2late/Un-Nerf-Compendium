"""Lane X2: build the Emerald script command length table from pokeemerald asm/macros/event.inc (read-only)."""
import json, re, sys
SRC = "/home/gyarados/AI/pret/pokeemerald/asm/macros/event.inc"
OPS = {}
for _i, _m in enumerate(re.findall(r"script_cmd_table_entry\s+(SCR_OP_\w+)", open(SRC.replace("asm/macros/event.inc", "data/script_cmd_table.inc")).read())):
    OPS[_m] = _i
SZ = {".byte": 1, ".2byte": 2, ".4byte": 4}
out, names, cond = {}, {}, {}
cur = None
for line in open(SRC):
    s = line.strip()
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
    if cur["done"]:
        continue
    m = re.match(r"(\.byte|\.2byte|\.4byte)\s+(.*)", s)
    if m:
        if cur["op"] is None:
            if m.group(1) == ".byte" and re.match(r"0x[0-9a-fA-F]+$", m.group(2).strip()):
                cur["op"] = int(m.group(2), 16)
            elif m.group(1) == ".byte" and m.group(2).strip() in OPS:
                cur["op"] = OPS[m.group(2).strip()]
            else:
                cur = {"name": cur["name"], "op": None, "len": 0, "if": 0, "done": True}  # not a command
                continue
        cur["len"] += SZ[m.group(1)]
    elif cur["op"] is not None and s and not s.startswith("@") and not s.startswith(".endif"):
        cur["done"] = True  # macro expands others: length unknown past here
        cur["if"] += 100
json.dump({"len": {"%02X" % k: v for k, v in sorted(out.items())}, "name": {"%02X" % k: names[k] for k in sorted(out)},
           "cond": {"%02X" % k: cond[k] for k in sorted(out) if cond[k]}}, open(sys.argv[1], "w"), indent=0)
print(len(out), "opcodes;", "conditional:", {"%02X" % k: names[k] for k in out if cond[k]})
