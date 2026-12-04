"""Lane R1 negative control (UNTESTED DRAFT, host only): the Z3 Dome/Factory harness rows (with R1's ground-truth offsets, stride 4
and the saved-bytes check) run on lane Q2's gen3-live-q13 Emerald LIVE build (Z3's arm-none-eabi-gcc offsets, stride 2) must FAIL,
and on this folder's build must PASS. Reads gen3-live-q13, writes nothing there."""
import glob, os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "tools"))
sys.path.insert(0, HERE)
import test_live as T
import q7
for name, d in (("lane Q2 gen3-live-q13", os.path.join(q7.PG, "gen3-live-q13")), ("lane R1 gen3-live-r1", HERE)):
    T.B = os.path.join(d, "build")
    rom = open([p for p in glob.glob(os.path.join(d, "out-live", "all", "emerald", "*+q7.gba")) if "published" not in p][0], "rb").read()
    fails, counts = [], []
    n = T.z3_cases(T.Harness("emerald", "FACILITYHACKMONS", rom), 8, fails, counts)
    kinds = sorted({f.split(": ", 1)[1][:60] for f in fails})
    print("%s: %d cases, %d failures%s" % (name, n, len(fails), "".join("\n  " + k for k in kinds[:8])))
