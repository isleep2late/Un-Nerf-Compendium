#!/usr/bin/env python3
"""UNTESTED DRAFT (lane K3). Writes tables/<hack>.lgt and .names.json for the 16 Gen 3 hacks from each hack ROM's own
data (gen_tables.build_from_rom over romdata.*_rom). Read-only on the ROMs. usage: make_tables.py [hack...]"""
import json, os, sys, hashlib, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-r8b/tools")
import romdata, gen_tables as G  # noqa: E402
FR = ["unbound", "unbound-za", "radical-red", "gaia", "odyssey", "vega", "ghost-grey"]
EM = ["inclement", "lazarus", "seaglass", "scorched-silver", "tre-johto", "super-mariomon"]
X3 = ["heart-and-soul", "soulgold-gba", "elite-redux"]
OUT = os.path.join(os.path.dirname(HERE), "tables")
hacks = sys.argv[1:] or FR + EM + X3
rc = 0
summary = {}
for k in hacks:
    try:
        r = romdata.fr_rom(k, __import__("hacklist").BYKEY[k]["plain"]) if k in FR else \
            romdata.em_rom(k) if k in EM else romdata.x3_rom(k)
        blob, names = G.write_rom(k, r, OUT)
        summary[k] = {"bytes": len(blob), "sha1": hashlib.sha1(blob).hexdigest(), "counts": names["counts"],
                      "types": names["types"], "source": names["source"]}
        print("%-16s %6d B  sha1 %s  %s" % (k, len(blob), summary[k]["sha1"][:8], names["counts"]), flush=True)
    except Exception as e:
        traceback.print_exc()
        print("%s FAILED: %s" % (k, e))
        rc = 1
if not sys.argv[1:]:
    json.dump(summary, open(os.path.join(OUT, "tables-summary.json"), "w"), indent=1)
sys.exit(rc)
