import json, sys
W = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/"
V = "default all_optin rulings_off togepi_egg bills_grandpa phone_gifts kurt_lure_ball elm_everstone metal_coat nugget_bridge".split()
T = ["en-rby", "rgb-en", "yellow-jp", "formA"]
k = lambda r: json.dumps(r, sort_keys=True)


def gen1(lane):
    comb = json.load(open(W + "w1live/gen1/caps-signatures.json"))
    old = set(k(r) for t in T for r in json.load(open(W + "w1live/gen1/%s/out/rematch-signatures.json" % t)))
    new = [r for t in T for r in json.load(open(W + lane + "/gen1/%s/out/rematch-signatures.json" % t))]
    out, done = [], set()
    for r in comb:
        if k(r) in old:
            g = (r["game"], r["revision"])
            if g not in done:
                done.add(g)
                out += [x for x in new if (x["game"], x["revision"]) == g]
        else:
            out.append(r)
    assert len(out) == len(comb) - len(old) + len(new), (len(out), len(comb))
    return out


def gsc(lane):
    return [r for v in V for r in json.load(open(W + lane + "/gsc/c7variants/%s/out/caps-signatures.json" % v))]


ser = lambda rows: json.dumps(rows, indent=1, ensure_ascii=False)
assert ser(gen1("w1live")) == open(W + "w1live/gen1/caps-signatures.json").read()
assert ser(gsc("w1live")) == open(W + "w1live/gsc/c7variants/caps-signatures.json").read()
for lane in sys.argv[1:]:
    for f, rows in (("gen1/caps-signatures.json", gen1(lane)), ("gsc/c7variants/caps-signatures.json", gsc(lane))):
        open(W + lane + "/" + f, "w").write(ser(rows))
        print(lane, f, len(rows))
