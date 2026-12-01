import json, os, sys, glob
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
for p in sorted(glob.glob(os.path.join(src, "msg_*.json"))):
    name = os.path.basename(p)[:-5]
    d = json.load(open(p, encoding="utf-8"))
    ids = [m["id"] for m in d["messages"]]
    guard = "MSGDATA_MSG_" + name.upper() + "_H"
    lines = ["#ifndef MSGENC_" + guard, "#define MSGENC_" + guard, ""]
    for i, x in enumerate(ids):
        lines.append("#define %s %d" % (x, i))
    lines.append("#define %s_ENTRY_COUNT %d" % (name, len(ids)))
    lines += ["", "#endif", ""]
    t = "\n".join(lines)
    o = os.path.join(out, name + ".h")
    if not os.path.exists(o) or open(o).read() != t:
        open(o, "w").write(t)
