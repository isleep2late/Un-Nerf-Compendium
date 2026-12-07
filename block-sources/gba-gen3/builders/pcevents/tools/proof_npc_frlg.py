import sys
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/frlg/emu")
from pctest_frlg import *

rom, gifts_path, info_path, out_path, clean_rom = sys.argv[1:6]
only = set(sys.argv[6].split(",")) if len(sys.argv) > 6 else None
RAM["gObjectEvents"] = 0x02036E38
RAM["gPlayerAvatar"] = 0x02037078
GIFTS = json.load(open(gifts_path))["gifts"]
INFO = json.load(open(info_path)) if os.path.exists(info_path) else {}
NPCMAPS = {tuple(int(v) for v in m["map"].split(".")): m for m in INFO.get("npc", {}).get("maps", [])}
SAV = os.path.join(W, "emu", "frlg-start.sav")
OBJ = RAM['gObjectEvents']
GFX = 69
res = {"rom": rom, "romSha1": hashlib.sha1(open(rom, "rb").read()).hexdigest(), "checks": {}}
DIRS = {UP: (0, -1), DOWN: (0, 1), LEFT: (-1, 0), RIGHT: (1, 0)}


def check(name, ok, **kw):
    res["checks"][name] = dict(kw, result="PASS" if ok else "FAIL")
    print(name, "PASS" if ok else "FAIL", json.dumps(kw)[:700], flush=True)


def want(name):
    return only is None or name in only


def objs(e):
    out = []
    for i in range(16):
        b = e.rd(OBJ + 0x24 * i, 0x24)
        fl = struct.unpack_from("<I", b, 0)[0]
        if fl & 1:
            x, y = struct.unpack_from("<hh", b, 0x10)
            out.append({"i": i, "gfx": b[5], "localId": b[8], "x": x - 7, "y": y - 7, "invisible": bool(fl >> 13 & 1),
                        "offScreen": bool(fl >> 14 & 1), "sprite": b[4], "facing": b[0x18] & 15})
    return out


def me(e):
    i = e.u8(RAM['gPlayerAvatar'] + 5)
    x, y = struct.unpack("<hh", e.rd(OBJ + 0x24 * i + 0x10, 4))
    return x - 7, y - 7


def npc(e):
    m = [o for o in objs(e) if o["gfx"] == GFX]
    return m[0] if len(m) == 1 else (None if not m else m)


class N(T):
    def step(self, key, n=1):
        for _ in range(n):
            x0 = me(self.e)
            want_ = (x0[0] + DIRS[key][0], x0[1] + DIRS[key][1])
            for f in range(60):
                self.e.run(1, key)
                if me(self.e) == want_:
                    break
            self.e.run(16, 0)
        return me(self.e)

    def face(self, key):
        self.e.run(2, key)
        self.e.run(12, 0)

    def talk(self):
        self.res_before = self.e.u16(RES)
        self.e.wr(RES, struct.pack("<H", 0xBEEF))
        c0, b0 = self.count(), self.bits()
        self.e.run(2, A)
        self.e.run(4, 0)
        s, saw = self.settle()
        return {"settle": s, "scriptRan": saw, "result": self.e.u16(RES), "countBefore": c0,
                "countAfter": self.count(), "bitsBefore": b0, "bitsAfter": self.bits(),
                "new": [i for i in range(80) if (self.bits() >> i) & 1 and not (b0 >> i) & 1]}

    def enter_only(self):
        self.e.wr(RES, struct.pack("<H", 0xBEEF))
        c0, b0 = self.count(), self.bits()
        w = self.walk(UP, PC1F)
        self.e.run(5, 0)
        s, saw = self.settle()
        self.e.run(30, 0)
        return {"walkFrames": w, "settle": s, "scriptRanOnEntry": saw, "result": self.e.u16(RES),
                "countSame": self.count() == c0, "bitsSame": self.bits() == b0, "pos": me(self.e)}

    def to_npc(self):
        n = npc(self.e)
        if not isinstance(n, dict):
            n = dict(zip(("x", "y"), NPCMAPS[PC1F]["tile"]))
        p = me(self.e)
        if p[1] == n["y"]:
            self.step(UP, 1)
        p = me(self.e)
        dx = n["x"] - p[0]
        self.step(RIGHT if dx > 0 else LEFT, abs(dx))
        p = me(self.e)
        self.step(DOWN if n["y"] - 1 > p[1] else UP, abs(n["y"] - 1 - p[1]))
        self.face(DOWN)
        return me(self.e)

    def step0(self, key, n):
        return self.step(key, n) if n > 0 else me(self.e)

    def gift(self):
        return self.talk()


def boot(e):
    for f in range(9000):
        k = 0 if f < 200 else (A if (f // 10) % 2 == 0 else 0)
        e.run(1, k)
        if f > 600 and e.u32(RAM['gMain'] + 4) == CB2_OVERWORLD and e.u8(SCRIPT_STATUS) == 2:
            e.run(60, 0)
            return f
    raise RuntimeError("no overworld")


def fresh(r=None):
    t = N(r or rom, SAV)
    boot(t.e)
    t.script(givemon(129, 5))
    t.outside()
    return t


def fresh_inside():
    t = fresh()
    t.enter_only()
    t.to_npc()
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


def png_region_diff(a, b, box):
    import zlib

    def load(p):
        d = open(p, "rb").read()
        i, idat, w = 8, b"", 0
        while i < len(d):
            n = struct.unpack(">I", d[i:i + 4])[0]
            t = d[i + 4:i + 8]
            if t == b"IHDR":
                w = struct.unpack(">I", d[i + 8:i + 12])[0]
            if t == b"IDAT":
                idat += d[i + 8:i + 8 + n]
            i += 12 + n
        raw = zlib.decompress(idat)
        return raw, w

    ra, w = load(a)
    rb, _ = load(b)
    x0, y0, x1, y1 = box
    diff = 0
    for y in range(max(y0, 0), min(y1, 160)):
        for x in range(max(x0, 0), min(x1, 240)):
            o = y * (1 + 3 * w) + 1 + 3 * x
            if ra[o:o + 3] != rb[o:o + 3]:
                diff += 1
    return diff


if want("P0"):
    t = fresh()
    a = t.enter_only()
    n = npc(t.e)
    check("P0_entry_has_no_auto_message_and_npc_present", not a["scriptRanOnEntry"] and a["result"] == 0xBEEF
          and a["countSame"] and a["bitsSame"] and isinstance(n, dict) and not n["invisible"]
          and [n["x"], n["y"]] == NPCMAPS[PC1F]["tile"], entry=a, npc=n)

if want("P1") or want("P2") or want("P3"):
    t = fresh_inside()
    a = t.gift()
    check("P1_talk_gives_exactly_one_gift", a["result"] == 1 and a["countAfter"] == a["countBefore"] + 1 and len(a["new"]) == 1, **a)
    if len(a["new"]) == 1:
        k = a["new"][0]
        mon = t.slot(t.count() - 1)
        rc, desc = pkhex([mon.hex()])
        d = desc[0] if desc else {}
        diff = expect_fields(k, d)
        check("P2_gift_matches_template_and_pkhex_legal", rc == 0 and d.get("valid") is True and not diff,
              slot=k, eventKey=GIFTS[k]["eventKey"], species=d.get("speciesName"), valid=d.get("valid"), diff=diff,
              pidiv=d.get("pidiv"), encounter=d.get("encounter"))
        b = t.gift()
        check("P3_talking_again_gives_a_different_one", b["result"] == 1 and len(b["new"]) == 1 and b["new"][0] != k,
              first=k, second=b["new"], **{x: b[x] for x in ("result", "countBefore", "countAfter")})

if want("P4"):
    t = fresh()
    t.enter_only()
    b0, c0 = t.bits(), t.count()
    r1 = t.script(warp(PC2F[0], PC2F[1], 1, 6))
    t.settle(200)
    r2 = t.script(warp(PC1F[0], PC1F[1], 7, 5))
    s, saw = t.settle(400)
    t.e.run(30, 0)
    n = npc(t.e)
    check("P4_upstairs_and_back_no_auto_gift_npc_still_there", t.map() == PC1F and t.bits() == b0 and t.count() == c0
          and isinstance(n, dict) and not n["invisible"], warp2F=r1, warp1F=r2, map=t.map(), npc=n)

if want("P5"):
    t = fresh_inside()
    snap = t.e.save()
    picks = []
    for seed in [0x00000001, 0x12345678, 0x9ABCDEF0, 0x0BADF00D, 0x31415926, 0x27182818, 0xDEADBEEF, 0x55555555]:
        t.e.load(snap)
        t.e.wr(RAM['gRngValue'], struct.pack("<I", seed))
        a = t.gift()
        picks.append(a["new"][0] if len(a["new"]) == 1 else None)
    check("P5_choice_varies_with_rng", None not in picks and len(set(picks)) >= 3, picks=picks,
          species=[GIFTS[p]["pkm"]["speciesName"] if p is not None else None for p in picks])

if want("P6"):
    t = fresh()
    gm = b"".join(givemon(129, 5) for _ in range(6 - t.count()))
    t.script(gm)
    t.enter_only()
    t.to_npc()
    before = t.e.rd(RAM['gPlayerParty'], 600)
    a = t.gift()
    after = t.e.rd(RAM['gPlayerParty'], 600)
    ok1 = t.count() == 6 and a["result"] == 2 and before == after and a["bitsAfter"] == a["bitsBefore"]
    drop_last(t)
    b = t.gift()
    ok2 = b["result"] == 1 and b["countAfter"] == 6 and len(b["new"]) == 1
    check("P6_full_party_waits_then_delivers", ok1 and ok2, fullResult=a["result"], partyUnchanged=before == after,
          bitsUnchanged=a["bitsAfter"] == a["bitsBefore"], afterRoom=b["result"], newSlot=b["new"])

if want("P7"):
    t = fresh_inside()
    seen, hexes, log = [], [], []
    for n in range(len(GIFTS) + 1):
        a = t.gift()
        if a["result"] == 1 and len(a["new"]) == 1:
            seen.append(a["new"][0])
            hexes.append(t.slot(t.count() - 1).hex())
            drop_last(t)
        else:
            log.append({"talk": n, "result": a["result"], "new": a["new"], "count": a["countAfter"], "scriptRan": a["scriptRan"]})
    rc, desc = pkhex(hexes)
    bad = []
    for k, d in zip(seen, desc):
        diff = expect_fields(k, d)
        if not d.get("valid") or diff:
            bad.append({"slot": k, "eventKey": GIFTS[k]["eventKey"], "valid": d.get("valid"), "diff": diff})
    check("P7_all_gifts_once_each_then_short_nothing_line",
          sorted(seen) == list(range(len(GIFTS))) and len(log) == 1 and log[0]["talk"] == len(GIFTS)
          and log[0]["result"] == 0 and log[0]["scriptRan"],
          delivered=len(seen), distinct=len(set(seen)), lastTalk=log)
    check("P8_every_delivered_gift_pkhex_legal_and_matches_template", rc == 0 and not bad and len(desc) == len(hexes) == len(GIFTS),
          checked=len(desc), bad=bad[:10])
    shot(t.e, out_path + ".none.png")
    t.e.run(2, A)
    for f in range(40):
        t.e.run(1, 0)
    shot(t.e, out_path + ".none-text.png")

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

if want("P9b"):
    t = fresh(clean_rom)
    t.walk(UP, PC1F)
    t.settle(300)
    t.e.run(30, 0)
    st = t.e.save()
    t.e.close()
    t = N(rom, SAV)
    t.e.load(st)
    t.e.run(60, 0)
    before = objs(t.e)
    t.step(UP, 2)
    t.step(DOWN, 2)
    after = objs(t.e)
    junk = [o for o in after if o["gfx"] not in [x["gfx"] for x in before] and o["gfx"] != GFX]
    t.leave()
    t.enter_only()
    n = npc(t.e)
    check("P9b_state_made_inside_center_on_clean_rom_then_patched", not junk and isinstance(n, dict),
          objsBefore=[(o["gfx"], o["x"], o["y"]) for o in before], objsAfter=[(o["gfx"], o["x"], o["y"]) for o in after],
          npcAfterReentry=n)

if want("P10"):
    t = fresh()
    t.enter_only()
    shot(t.e, out_path + ".npc.png")
    snap = t.e.save()
    c = fresh(clean_rom)
    c.enter_only()
    shot(c.e, out_path + ".clean.png")
    n = npc(t.e)
    p = me(t.e)
    sx, sy = 112 + 16 * (n["x"] - p[0]), 72 + 16 * (n["y"] - p[1]) - 8
    d = png_region_diff(out_path + ".npc.png", out_path + ".clean.png", (sx, sy, sx + 16, sy + 32))
    dother = png_region_diff(out_path + ".npc.png", out_path + ".clean.png", (0, 0, 40, 40))
    t.to_npc()
    t.e.wr(RES, struct.pack("<H", 0))
    t.e.run(2, A)
    t.e.run(90, 0)
    shot(t.e, out_path + ".message.png")
    check("P10_npc_visible_in_screenshot", d > 40 and dother == 0 and not n["invisible"] and not n["offScreen"],
          npc=n, player=p, box=[sx, sy], changedPixelsAtNpc=d, changedPixelsElsewhere=dother,
          shots=[out_path + ".npc.png", out_path + ".clean.png", out_path + ".message.png"])

if want("P11"):
    t = fresh()
    snap = t.e.save()
    rows = {}
    for (g, m), info in sorted(NPCMAPS.items()):
        t.e.load(snap)
        x, y = info["tile"]
        done = None
        for key, (dx, dy) in ((UP, (0, -1)), (LEFT, (-1, 0)), (RIGHT, (1, 0)), (DOWN, (0, 1))):
            t.e.load(snap)
            t.e.wr(sb1(t.e) + VARS_OFS + (0x4076 - 0x4000) * 2, struct.pack("<H", 7))
            t.script(warp(g, m, x + dx, y + dy))
            t.settle(3000)
            t.script(warp(g, m, x + dx, y + dy))
            t.settle(3000)
            for f in range(300):
                t.e.run(1, 0)
                if f > 30 and t.free():
                    break
            if me(t.e) != (x + dx, y + dy) or t.map() != (g, m):
                continue
            n = npc(t.e)
            face = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}[key]
            t.face(face)
            a = t.gift()
            done = {"from": [x + dx, y + dy], "npc": n, "result": a["result"], "new": a["new"]}
            break
        rows["%d.%d" % (g, m)] = done
    ok = all(r and isinstance(r["npc"], dict) and not r["npc"]["invisible"] and [r["npc"]["x"], r["npc"]["y"]] == NPCMAPS[tuple(int(v) for v in k.split("."))]["tile"]
             and r["result"] == 1 and len(r["new"]) == 1 for k, r in rows.items())
    check("P11_every_center_has_visible_npc_that_gives", ok and len(rows) == len(NPCMAPS), maps=len(rows),
          bad={k: r for k, r in rows.items() if not (r and r["result"] == 1)})

if want("P12"):
    t = fresh()
    t.enter_only()
    p0 = me(t.e)
    t.step(UP, p0[1] - 4)
    t.step0(RIGHT if p0[0] < 7 else LEFT, abs(7 - me(t.e)[0]))
    at_counter = me(t.e)
    t.face(UP)
    t.e.wr(RES, struct.pack("<H", 0xBEEF))
    t.e.run(2, A)
    t.e.run(4, 0)
    s1, saw1 = t.settle(2400)
    t.step(RIGHT, 4)
    t.step(UP, 2)
    at_pc = me(t.e)
    t.face(UP)
    t.e.run(2, A)
    ran_pc = False
    for f in range(120):
        t.e.run(1, 0)
        if t.e.u8(SCRIPT_STATUS) != 2:
            ran_pc = True
    for f in range(600):
        t.e.run(1, B if (f // 8) % 2 == 0 else 0)
        if f > 60 and t.free():
            break
    t.step(DOWN, 3)
    t.step(LEFT, 9)
    t.step(DOWN, 1)
    w2f = t.walk(LEFT, PC2F, 300)
    t.e.run(120, 0)
    up = t.map() == PC2F
    t.script(warp(PC1F[0], PC1F[1], 7, 7))
    t.settle(300)
    t.e.run(30, 0)
    out = t.walk(DOWN, OUTSIDE, 300)
    check("P12_counter_pc_stairs_door_still_work", at_counter == (7, 4) and saw1 and at_pc == (11, 2) and ran_pc and up and out >= 0,
          entry=p0, counter=at_counter, nurseScriptRan=saw1, pc=at_pc, pcScriptRan=ran_pc, reached2F=up, outThroughDoor=out)

json.dump(res, open(out_path, "w"), indent=1)
fails = [k for k, v in res["checks"].items() if v["result"] != "PASS"]
print("SUMMARY", "ALL PASS" if not fails else "FAIL " + ",".join(fails))
