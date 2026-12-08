import json, os, re, sys
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/results-logs/v104/bless/unc6/cgb/tools")
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a12/work/tools")
import proof1
from proof1 import P, SP, MV, PPV, STAD, TOWNS
import mgx

CM = {}
for l in open(os.environ["CHARMAP"]):
    m = re.match(r'\s*charmap "(.)",\s*\$([0-9a-fA-F]{2})\s*$', l.split(";")[0].rstrip() + "\n" if ";" in l else l)
    if m and int(m.group(2), 16) not in CM:
        CM[int(m.group(2), 16)] = m.group(1)


def text(b):
    out = ""
    for c in b:
        if c == 0x50:
            break
        out += CM.get(c, "?").replace("り", "リ")
    return out


JAPAN_OT = {"マクハリ", "フクオカ", "トウキョー", "オーサカ", "サッポロ", "ナゴヤ", "マリオ", "クッパ", "ルイージ", "ピーチ", "ヨッシー", "ドンキー"}
MEW_OT = ["マリオ", "フクオカ", "マクハリ"]
STAD_ORDER = ["BULBASAUR", "CHARMANDER", "EEVEE", "HITMONCHAN", "HITMONLEE", "KABUTO", "OMANYTE", "PSYDUCK", "SQUIRTLE"]


def expected(i):
    if i < 3:
        return "MEW", MEW_OT[i]
    return STAD_ORDER[i - 3], "スタジアム"


class PJ(P):
    def party(self):
        r = self.r
        n = r.r8(self.g["wPartyCount"])
        out = []
        for i in range(n):
            b = r.rd(self.g["wPartyMons"] + i * 0x2c, 0x2c)
            ot = r.rd(self.g["wPartyMonOT"] + i * 6, 6)
            out.append(dict(sp=SP.get(b[0], "#%d" % b[0]), lvl=b[0x21], ot=text(ot), otid=(b[0x0c] << 8) | b[0x0d],
                            moves=[m for m in b[8:12]], pp=list(b[0x1d:0x21]), dvs="%04x" % ((b[0x1b] << 8) | b[0x1c]), raw=bytes(b).hex(), catch=b[7], hp=(b[1] << 8) | b[2], maxhp=(b[0x22] << 8) | b[0x23], otraw=bytes(ot).hex()))
        return out


def check_template(m):
    errs = []
    if m["sp"] == "MEW":
        want = [1, 0, 0, 0]
        if m["lvl"] != 5: errs.append("level")
        if m["ot"] not in JAPAN_OT: errs.append("OT %s" % m["ot"])
        if m["dvs"] != "a1c5": errs.append("DVs %s" % m["dvs"])
        if m["maxhp"] != 25: errs.append("maxhp %d" % m["maxhp"])
        if m["catch"] != 45: errs.append("catch %d" % m["catch"])
    elif m["sp"] in STAD:
        lv, mv = STAD[m["sp"]]
        want = [MV[x] for x in mv] + [0] * (4 - len(mv))
        if m["lvl"] != lv: errs.append("level %d" % m["lvl"])
        if m["ot"] != "スタジアム": errs.append("OT %s" % m["ot"])
        if m["otid"] != 1999: errs.append("ID %d" % m["otid"])
        if m["catch"] != 168: errs.append("catch %d" % m["catch"])
    else:
        return ["species %s" % m["sp"]]
    if m["moves"] != want: errs.append("moves %s" % m["moves"])
    if m["hp"] != m["maxhp"] or m["maxhp"] == 0: errs.append("hp")
    if m["pp"] != [PPV.get(x, 0) for x in want]: errs.append("pp %s" % m["pp"])
    return errs


def save_game(p):
    r = p.r
    r.keys("S", 4, 60)
    for _ in range(3):
        r.keys("D", 4, 20)
    r.keys("A", 4, 120); r.wait(60)
    r.keys("A", 4, 120); r.wait(400)
    r.keys("B", 4, 60); r.keys("B", 4, 60)
    return r.e.savedata()


def main(rom, sym, sav, work, flavour):
    total = 10 if flavour == "pikachu" else 12
    skip = {0, 1} if flavour == "pikachu" else set()
    res = []
    fail = [0]
    def ok(name, cond, detail=""):
        res.append(("PASS" if cond else "FAIL", name, detail))
        fail[0] += 0 if cond else 1
        print("PASS" if cond else "FAIL", name, detail, flush=True)
    os.makedirs(work, exist_ok=True)
    p = PJ(rom, sym, sav, os.path.join(work, "a"))
    ok("old save loads", p.mapid() == 38 and p.r.r8(p.g["wPartyCount"]) == 0, "map %d" % p.mapid())
    ok("record empty in an old save", p.bits() == 0, hex(p.bits()))
    seen = {}
    k = 0
    def visit():
        nonlocal k
        bn = p.r.r8(p.g["wPartyCount"]); bb = p.bits()
        p.fly(TOWNS[k % len(TOWNS)])
        m = p.mapid()
        reached = p.talk_npc()
        p.r.shot("v%d" % k)
        k += 1
        return m, reached, bn, bb, p.r.r8(p.g["wPartyCount"]), p.bits()
    def gift(m, reached, bn, bb, an, ab):
        new = ab & ~bb
        mon = p.party()[-1]
        idx = new.bit_length() - 1 if new else -1
        exp = expected(idx) if idx >= 0 else None
        errs = check_template(mon)
        ok("visit %d (map %d) gives one new event" % (k, m), reached and an == bn + 1 and bin(new).count("1") == 1, "bit %d %s" % (idx, {x: mon[x] for x in ("sp", "ot", "otid", "dvs", "lvl")}))
        ok("visit %d matches template" % k, not errs and exp == (mon["sp"], mon["ot"]), "%s exp %s" % (errs, exp))
        ok("visit %d not repeated, valid for this game" % k, idx >= 0 and idx not in seen and idx not in skip)
        seen[idx] = mon
    while p.r.r8(p.g["wPartyCount"]) < 6:
        gift(*visit())
    m, reached, bn, bb, an, ab = visit()
    ok("full party: the gift waits", reached and an == 6 and ab == bb, "bits %x->%x" % (bb, ab))
    box = p.r.r8(p.g["wBoxCount"])
    sd = save_game(p)
    open(os.path.join(work, "after.sav"), "wb").write(sd)
    p = PJ(rom, sym, os.path.join(work, "after.sav"), os.path.join(work, "b"))
    ok("save/reload keeps the record", p.bits() == ab and p.r.r8(p.g["wPartyCount"]) == 6, "%x" % p.bits())
    ok("box untouched", p.r.r8(p.g["wBoxCount"]) == box)
    done = False
    for _ in range(total + 4):
        if p.r.r8(p.g["wPartyCount"]) >= 6:
            p.r.wr(p.g["wPartyCount"], [1]); p.r.wr(p.g["wPartySpecies"] + 1, [0xff])
        m, reached, bn, bb, an, ab = visit()
        if an == bn and ab == bb:
            ok("all given: nothing more", len(seen) == total and reached, "gifts %d" % len(seen))
            done = True
            break
        gift(m, reached, bn, bb, an, ab)
    ok("finished", done)
    ok("every event once", sorted(seen) == [i for i in range(12) if i not in skip], str(sorted(seen)))
    json.dump(dict(results=res, fail=fail[0], seen={str(a): b for a, b in seen.items()}), open(os.path.join(work, "result.json"), "w"), indent=1, ensure_ascii=False)
    print("RESULT", "FAIL" if fail[0] else "PASS", "fails", fail[0])
    return fail[0]


if __name__ == "__main__":
    sys.exit(1 if main(*sys.argv[1:6]) else 0)
