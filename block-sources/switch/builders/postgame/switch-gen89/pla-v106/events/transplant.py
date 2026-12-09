import sys, re
orig, new, out, target = sys.argv[1:5]
mapping = dict(a.split("=") for a in sys.argv[5:])
o = open(orig).read().split("\n")
n = open(new).read().split("\n")
def block(lines, name):
    s = next(i for i, l in enumerate(lines) if l == ".function\t" + name)
    e = next((i for i in range(s + 1, len(lines)) if lines[i].startswith(".function\t")), len(lines))
    return s, e
ns, ne = block(n, "main/f0")
nb = n[ns:ne]
while nb and nb[-1] == "":
    nb.pop()
ups = [l for l in nb if l.startswith(".upvalue\t")]
fixed = []
k = 0
for l in nb:
    if l == ".function\tmain/f0":
        l = ".function\t" + target
    elif l.startswith(".upvalue\t"):
        l = ".upvalue\t" + mapping[str(k)]
        k += 1
    fixed.append(l)
os_, oe = block(o, target)
ob = o[os_:oe]
for key in (".linedefined", ".lastlinedefined"):
    ov = next(l for l in ob if l.startswith(key + "\t"))
    fixed = [ov if l.startswith(key + "\t") else l for l in fixed]
tail = o[oe:]
res = o[:os_] + fixed + [""] + tail if (o[oe - 1] == "" if oe > 0 else False) else o[:os_] + fixed + tail
open(out, "w").write("\n".join(res))
print("replaced", target, "old lines", oe - os_, "new lines", len(fixed), "upvalues", k)
