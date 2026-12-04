"""Lane K4 negative control (UNTESTED DRAFT, host only): the AIFLAGS harness row run on lane Z3's FireRed/Emerald REMATCH
build (old double-dereference AI_FLAGS_PTR) must FAIL, so the row really tells the two forms apart. Reads gen3-live-z3, writes nothing there."""
import glob, json, os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "tools"))
sys.path.insert(0, HERE)
import test_live as T
import q7
Z3 = os.path.join(q7.PG, "gen3-live-z3")
T.B = os.path.join(Z3, "build")
for g, fam in (("fr", "frlg"), ("lg", "frlg"), ("emerald", "em")):
    rom = open([p for p in glob.glob(os.path.join(Z3, "out-live", "all", g, "*+q7.gba")) if "published" not in p][0], "rb").read()
    data = json.load(open(os.path.join(q7.REMATCH_DIR, q7.JSON_NAME[g] + ".json")))
    fails = []
    n, lay = T.aiflags_cases(T.Harness(g, "REMATCH", rom), g, fam, data, fails)
    print("%s (lane Z3 build): %d calls, %d failures -> %s" % (g, n, len(fails), "harness detects the old form" if fails else "NOT DETECTED"))
