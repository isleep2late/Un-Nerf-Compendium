# UNTESTED DRAFT. Writes the short README per output folder and SHA1SUMS per folder.
import hashlib, os
W = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-q7"
H = "**UNTESTED DRAFT (2026-12-02): written and built, never played. Keep a backup of your save.**\n\n"
TXT = {"all": "All five blocks (LEVEL255, EVTOTAL, REMATCH, FACILITY255, FACILITYHACKMONS) on the newest Un-Nerf build of %s. See ../../../README.md.\n",
       "addons": "One add-on per block for %s. The IPS files stack in any mix and any order on the newest Un-Nerf build (addons.json lists the base SHA-1); each BPS applies to the newest build alone. See ../../../README.md.\n"}
def sums(d):
    ent = []
    for dp, dn, fn in os.walk(d):
        for f in fn:
            if f == "SHA1SUMS": continue
            p = os.path.join(dp, f)
            ent.append((os.path.relpath(p, d), hashlib.sha1(open(p, "rb").read()).hexdigest()))
    open(os.path.join(d, "SHA1SUMS"), "w").write("".join("%s  %s\n" % (h, p) for p, h in sorted(ent)))
for kind in ("all", "addons"):
    for g in sorted(os.listdir(os.path.join(W, "out-q7", kind))):
        d = os.path.join(W, "out-q7", kind, g)
        open(os.path.join(d, "README.md"), "w").write(H + TXT[kind] % g)
        sums(d)
for c in sorted(os.listdir(os.path.join(W, "out-q7", "source"))):
    d = os.path.join(W, "out-q7", "source", c)
    open(os.path.join(d, "README.md"), "w").write(H + "build.sh output with blocks: %s (none = no files, the build equals the newest build).\n" % c)
    sums(d)
open(os.path.join(W, "out-q7", "README.md"), "w").write(H + "Outputs of gen3-q7: all/ (all-blocks builds and recipes), addons/ (one add-on per block), source/ (build.sh combos). See ../README.md.\n")
sums(os.path.join(W, "out-q7"))
