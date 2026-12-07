import sys
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/frlg/emu")
from pctest_frlg import *

rom, gifts_path, out_path, clean_rom = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
only = set(sys.argv[5].split(",")) if len(sys.argv) > 5 else None
GIFTS = json.load(open(gifts_path))["gifts"]
SAV = os.path.join(W, "emu", "frlg-start.sav")
STATE = None
res = {"rom": rom, "romSha1": hashlib.sha1(open(rom, "rb").read()).hexdigest(), "checks": {}}


def boot(e):
    for f in range(9000):
        k = 0 if f < 200 else (A if (f // 10) % 2 == 0 else 0)
        e.run(1, k)
        if f > 600 and e.u32(RAM['gMain'] + 4) == CB2_OVERWORLD and e.u8(SCRIPT_STATUS) == 2:
            e.run(60, 0)
            return f
    raise RuntimeError("no overworld")


def check(name, ok, **kw):
    res["checks"][name] = dict(kw, result="PASS" if ok else "FAIL")
    print(name, "PASS" if ok else "FAIL", json.dumps(kw)[:600], flush=True)


def want(name):
    return only is None or name in only


def fresh():
    t = T(rom, SAV, STATE)
    boot(t.e)
    t.script(givemon(129, 5))
    t.outside()
    return t


def drop_last(t):
    n = t.count()
    t.e.wr(RAM['gPlayerParty'] + 100 * (n - 1), bytes(100))
    t.e.wr(RAM['gPlayerPartyCount'], bytes([n - 1]))


def expect_fields(i, got_desc):
    exp = GIFTS[i]["pkm"]
    keys = ["species", "isEgg", "pid", "language", "version", "metLocation", "metLevel", "ball", "fatefulEncounter",
            "heldItem", "moves", "ivs", "ribbons", "shiny"]
    if not GIFTS[i]["recipientOT"]:
        keys += ["ot", "otGender"]
    if not GIFTS[i]["recipientID"]:
        keys += ["tid", "sid"]
    return {k: (exp[k], got_desc.get(k)) for k in keys if exp[k] != got_desc.get(k)}


if want("P1") or want("P2") or want("P3"):
    t = fresh()
    a = t.enter()
    check("P1_entry_gives_one_gift", a["result"] == 1 and a["countAfter"] == a["countBefore"] + 1 and len(a["new"]) == 1, **a)
    if len(a["new"]) == 1:
        k = a["new"][0]
        mon = t.slot(t.count() - 1)
        rc, desc = pkhex([mon.hex()])
        d = desc[0] if desc else {}
        diff = expect_fields(k, d)
        pl = t.player()
        own = {}
        if GIFTS[k]["recipientOT"] or GIFTS[k]["recipientID"]:
            own = {"playerTid": struct.unpack("<HH", pl[2]), "monTidSid": (d.get("tid"), d.get("sid"))}
        check("P2_gift_matches_template_and_pkhex_legal", rc == 0 and d.get("valid") is True and not diff,
              slot=k, eventKey=GIFTS[k]["eventKey"], species=d.get("speciesName"), ot=d.get("ot"), tid=d.get("tid"),
              moves=d.get("moveNames"), ribbons=d.get("ribbons"), pidiv=d.get("pidiv"), encounter=d.get("encounter"),
              valid=d.get("valid"), diff=diff, **own)
        t.leave()
        b = t.enter()
        check("P3_next_entry_gives_a_different_one", b["result"] == 1 and len(b["new"]) == 1 and b["new"][0] != k,
              first=k, second=b["new"], **{x: b[x] for x in ("result", "countBefore", "countAfter")})

if want("P4"):
    t = fresh()
    a = t.enter()
    b0, c0 = t.bits(), t.count()
    r1 = t.script(warp(PC2F[0], PC2F[1], 1, 6))
    t.settle(200)
    r2 = t.script(warp(PC1F[0], PC1F[1], 7, 5))
    s, saw = t.settle(400)
    check("P4_upstairs_and_back_is_same_visit", a["result"] == 1 and t.map() == PC1F and t.bits() == b0 and t.count() == c0,
          warp2F=r1, warp1F=r2, map=t.map(), bitsSame=t.bits() == b0)

if want("P5"):
    t = fresh()
    snap = t.e.save()
    picks = []
    for seed in [0x00000001, 0x12345678, 0x9ABCDEF0, 0x0BADF00D, 0x31415926, 0x27182818, 0xDEADBEEF, 0x55555555]:
        t.e.load(snap)
        t.e.wr(RAM['gRngValue'], struct.pack("<I", seed))
        a = t.enter()
        picks.append(a["new"][0] if len(a["new"]) == 1 else None)
    check("P5_choice_varies_with_rng", None not in picks and len(set(picks)) >= 3, picks=picks,
          species=[GIFTS[p]["pkm"]["speciesName"] if p is not None else None for p in picks])

if want("P6"):
    t = fresh()
    gm = b"".join(givemon(129, 5) for _ in range(6 - t.count()))
    t.script(gm)
    before = t.e.rd(RAM['gPlayerParty'], 600)
    a = t.enter()
    after = t.e.rd(RAM['gPlayerParty'], 600)
    ok1 = t.count() == 6 and a["result"] == 2 and before == after and a["bitsAfter"] == a["bitsBefore"]
    t.leave()
    drop_last(t)
    b = t.enter()
    ok2 = b["result"] == 1 and b["countAfter"] == 6 and len(b["new"]) == 1
    check("P6_full_party_waits_then_delivers", ok1 and ok2, fullResult=a["result"], partyUnchanged=before == after,
          bitsUnchanged=a["bitsAfter"] == a["bitsBefore"], afterRoom=b["result"], newSlot=b["new"])

if want("P7"):
    t = fresh()
    seen, hexes, log = [], [], []
    for n in range(len(GIFTS) + 1):
        a = t.enter()
        if a["result"] == 1 and len(a["new"]) == 1:
            seen.append(a["new"][0])
            hexes.append(t.slot(t.count() - 1).hex())
            drop_last(t)
        else:
            log.append({"entry": n, "result": a["result"], "new": a["new"], "count": a["countAfter"]})
        t.leave()
    rc, desc = pkhex(hexes)
    bad = []
    for k, d in zip(seen, desc):
        diff = expect_fields(k, d)
        if not d.get("valid") or diff:
            bad.append({"slot": k, "eventKey": GIFTS[k]["eventKey"], "valid": d.get("valid"), "diff": diff,
                        "report": [x for x in d.get("report", []) if "Invalid" in x or "Fishy" in x][:4]})
    check("P7_all_gifts_once_each_no_repeat_then_nothing",
          sorted(seen) == list(range(len(GIFTS))) and len(log) == 1 and log[0]["entry"] == len(GIFTS) and log[0]["result"] == 0xBEEF,
          delivered=len(seen), distinct=len(set(seen)), order=seen, lastEntry=log)
    check("P8_every_delivered_gift_pkhex_legal_and_matches_template", rc == 0 and not bad and len(desc) == len(hexes) == len(GIFTS),
          checked=len(desc), bad=bad[:10])
    json.dump({"order": seen, "pk3": hexes}, open(out_path + ".delivered.json", "w"))

if want("P9"):
    outs = {}
    for name, r in (("patched", rom), ("clean", clean_rom)):
        tmp = os.path.join(W, "emu", "boot.sav")
        shutil.copy(SAV, tmp)
        e = Emu(r, tmp)
        got = None
        for f in range(6000):
            k = 0 if f < 200 else (A if (f // 10) % 2 == 0 else 0)
            e.run(1, k)
            if f > 600 and e.u32(RAM['gMain'] + 4) == CB2_OVERWORLD and e.u8(SCRIPT_STATUS) == 2:
                got = f
                break
        e.run(120, 0)
        p = sb1(e)
        vs = [e.u16(p + VARS_OFS + (v - 0x4000) * 2) for v in VARS] if 0x02000000 <= p < 0x02040000 else None
        outs[name] = {"overworldFrame": got, "pos": pos(e) if vs is not None else None, "vars": vs,
                      "party": e.u8(RAM['gPlayerPartyCount'])}
        e.close()
    check("P9_old_save_loads", outs["patched"]["overworldFrame"] is not None and outs["patched"]["pos"] == outs["clean"]["pos"]
          and outs["patched"]["vars"] == [0] * 5 and outs["patched"]["party"] == outs["clean"]["party"], **outs)

if want("P10"):
    t = fresh()
    t.e.wr(RES, struct.pack("<H", 0))
    t.walk(UP, PC1F)
    t.e.run(130, 0)
    shot(t.e, out_path + ".message.png")
    check("P10_screenshot_written", os.path.exists(out_path + ".message.png"), path=out_path + ".message.png")

json.dump(res, open(out_path, "w"), indent=1)
fails = [k for k, v in res["checks"].items() if v["result"] != "PASS"]
print("SUMMARY", "ALL PASS" if not fails else "FAIL " + ",".join(fails))
