import json
import sys

for p in sys.argv[1:]:
    d = json.load(open(p, encoding="utf-8"))
    bad = [x["eventKey"] for x in d["gifts"] if not x["pkm"]["valid"]]
    d["gifts"] = [x for x in d["gifts"] if x["pkm"]["valid"]]
    d["droppedInvalid"] = bad
    json.dump(d, open(p, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(p, len(d["gifts"]), bad)
