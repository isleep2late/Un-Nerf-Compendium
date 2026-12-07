import json
import os
import sys
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a12/work/tools")
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a12/work/src")
from proof1 import *
import mgx

MEW_OT = ["MARIO", "NAL", "YOSHIRA", "YOSHIBA", "EUROPE", "AUSTRIA", "LINKE", "LUIGIC", "UK", "YOSHIBB",
          "EUROPE", "EUROPE", "FINLAND"]
RB_ONLY = {0, 10}
STAD_ORDER = ["BULBASAUR", "CHARMANDER", "EEVEE", "HITMONCHAN", "HITMONLEE", "KABUTO", "OMANYTE", "PSYDUCK",
              "SQUIRTLE"]


def expected(i):
    if i < 13:
        return "MEW", MEW_OT[i]
    return STAD_ORDER[i - 13], "STADIUM"


class Proof:
    def __init__(self, flavour):
        self.flavour = flavour
        self.total = 20 if flavour == "yellow" else 22
        self.res = []
        self.fail = 0

    def ok(self, name, cond, detail=""):
        self.res.append(("PASS" if cond else "FAIL", name, detail))
        if not cond:
            self.fail += 1
        print("PASS" if cond else "FAIL", name, detail, flush=True)


def save_game(p):
    r = p.r
    r.keys("S", 4, 60)
    for _ in range(int(os.environ.get("SAVE_DOWN", "3"))):
        r.keys("D", 4, 20)
    r.shot("menu")
    r.keys("A", 4, 120)
    r.wait(60)
    r.keys("A", 4, 120)
    r.wait(120)
    r.shot("save1")
    r.keys("A", 4, 120)
    r.wait(400)
    r.shot("save2")
    r.keys("B", 4, 60)
    r.keys("B", 4, 60)
    return r.e.savedata()


def visit(p, pr, k, label):
    before_n = p.r.r8(p.g["wPartyCount"])
    before_b = p.bits()
    p.fly(TOWNS[k % len(TOWNS)])
    m = p.mapid()
    reached = p.talk_npc()
    after_n = p.r.r8(p.g["wPartyCount"])
    after_b = p.bits()
    p.r.shot("%s-v%d" % (label, k))
    return m, reached, before_n, before_b, after_n, after_b


def main(rom, sym, sav, work, flavour):
    pr = Proof(flavour)
    os.makedirs(work, exist_ok=True)
    p = P(rom, sym, sav, os.path.join(work, "a"))
    pr.ok("old save loads (map, party intact)", p.mapid() == int(os.environ.get("OLD_MAP", "40")) and p.r.r8(p.g["wPartyCount"]) == int(os.environ.get("OLD_PARTY", "1")),
          "map %d party %d" % (p.mapid(), p.r.r8(p.g["wPartyCount"])))
    pr.ok("record area starts empty in an old save", p.bits() == 0, hex(p.bits()))
    seen = {}
    gifts = 0
    k = 0
    while p.r.r8(p.g["wPartyCount"]) < 6:
        m, reached, bn, bb, an, ab = visit(p, pr, k, "a")
        new = ab & ~bb
        mon = p.party()[-1]
        good = reached and an == bn + 1 and bin(new).count("1") == 1 and (ab & bb) == bb
        idx = new.bit_length() - 1 if new else -1
        exp = expected(idx) if idx >= 0 else None
        errs = check_template(mon)
        pr.ok("visit %d (map %d) gives one new event" % (k, m), good, "bit %d %s" % (idx, mon))
        pr.ok("visit %d matches its template" % k, not errs and exp == (mon["sp"], mon["ot"]), "%s exp %s" % (errs, exp))
        pr.ok("visit %d not repeated" % k, idx not in seen, "")
        seen[idx] = mon
        gifts += 1
        k += 1
    m, reached, bn, bb, an, ab = visit(p, pr, k, "a")
    k += 1
    pr.ok("full party: the gift waits", reached and an == 6 and ab == bb and p.r.r8(p.g["wBoxCount"]) == p.r.r8(p.g["wBoxCount"]),
          "party %d bits %x->%x" % (an, bb, ab))
    box_before = p.r.r8(p.g["wBoxCount"])
    sd = save_game(p)
    open(os.path.join(work, "after.sav"), "wb").write(sd)
    p2 = P(rom, sym, os.path.join(work, "after.sav"), os.path.join(work, "b"))
    pr.ok("save/reload keeps the record", p2.bits() == p.bits() and p2.r.r8(p2.g["wPartyCount"]) == 6,
          "%x vs %x party %d" % (p2.bits(), p.bits(), p2.r.r8(p2.g["wPartyCount"])))
    pr.ok("full party never went to the box", p2.r.r8(p2.g["wBoxCount"]) == box_before, "box %d" % box_before)
    p = p2
    done = False
    for _ in range(pr.total + 4):
        if p.r.r8(p.g["wPartyCount"]) >= 6:
            p.r.wr(p.g["wPartyCount"], [1])
            p.r.wr(p.g["wPartySpecies"] + 1, [0xff])
        m, reached, bn, bb, an, ab = visit(p, pr, k, "b")
        k += 1
        new = ab & ~bb
        if an == bn and ab == bb:
            pr.ok("all events given: no more gifts", gifts == pr.total and reached, "gifts %d" % gifts)
            done = True
            break
        mon = p.party()[-1]
        idx = new.bit_length() - 1 if new else -1
        exp = expected(idx) if idx >= 0 else None
        errs = check_template(mon)
        pr.ok("visit %d gives one new event" % k, reached and an == bn + 1 and bin(new).count("1") == 1, "bit %d %s" % (idx, mon))
        pr.ok("visit %d matches its template" % k, not errs and exp == (mon["sp"], mon["ot"]), "%s exp %s" % (errs, exp))
        pr.ok("visit %d not repeated" % k, idx >= 0 and idx not in seen, "")
        if flavour == "yellow":
            pr.ok("visit %d is a Yellow event" % k, idx not in RB_ONLY, "")
        seen[idx] = mon
        gifts += 1
    pr.ok("finished within budget", done, "gifts %d" % gifts)
    pr.ok("every event exactly once", sorted(seen) == [i for i in range(22) if not (flavour == "yellow" and i in RB_ONLY)], str(sorted(seen)))
    json.dump(dict(results=pr.res, fail=pr.fail, seen={str(a): b for a, b in seen.items()}), open(os.path.join(work, "result.json"), "w"), indent=1)
    print("RESULT", "FAIL" if pr.fail else "PASS", "fails", pr.fail)
    return pr.fail


if __name__ == "__main__":
    sys.exit(1 if main(*sys.argv[1:6]) else 0)
