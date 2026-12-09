import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vb import *
from drive import run_dialog, Rec
game, kind = sys.argv[1:3]
src = open(os.path.join(VD, "g1check.py")).read()
EV = {}
exec(src.split("EV = events()")[0].split("from drive import run_dialog, Rec")[1].replace("def events", "def _ev"), globals())
EV = _ev()
st = os.path.join(VD, "states", f"{game}_{kind}.st")
e = E(game, kind)
e.load(open(st, "rb").read())
rom = Rom(game, kind)
for k in ("EVENT_FOLLOWED_OAK_INTO_LAB", "EVENT_FOLLOWED_OAK_INTO_LAB_2", "EVENT_OAK_ASKED_TO_CHOOSE_MON", "EVENT_GOT_STARTER", "EVENT_BATTLED_RIVAL_IN_OAKS_LAB"):
    set_ev(e, EV[k], 1)
e.w("wStatusFlags4", e.r("wStatusFlags4") | 8)
t = TOGR[game]
set_toggle(e, t["OAK1"], 0); set_toggle(e, t["OAK2"], 1); set_toggle(e, t["RIVAL"], 1)
e.w("wOaksLabCurScript", NOOP[game])
sp = STARTERS[game][0]
write_party(e, rom, [(sp, 6, [MOVEC["TACKLE"]], 0xFF, 0xFF, 0)])
e.warpto(0x00, 10, 12)
e.tick(120); e.settle()
e.press("start", 4, 40)
for _ in range(10):
    if dec(e.screen()[:360]).find("SAVE") >= 0:
        break
    e.tick(10)
scr = e.screen()
rows = [dec(e.row(y)) for y in range(18)]
idx = [i for i, r in enumerate(rows) if "SAVE" in r][0]
first = [i for i, r in enumerate(rows) if "POK" in r and "MON" in r or "ITEM" in r][0]
e.press("down", 4, 10) if False else None
for _ in range((idx - first) // 2 + (0 if "ITEM" in rows[first] else 0)):
    e.press("down", 4, 10)
e.press("a", 4, 60)
for _ in range(400):
    e.tick(2)
    if bytes([0x98, 0x84, 0x92]) in e.row(8) or bytes([0x98, 0x84, 0x92]) in e.row(7):
        e.tick(10); e.press("a", 4, 30); break
for _ in range(600):
    e.tick(2)
    if e.free():
        break
e.tick(200)
for _ in range(6):
    e.press("b", 4, 10)
sram = e.sram_out()
out = {"sramNonzero": sum(1 for b in sram if b)}
f = E(game, kind, sram=sram)
f.tick(300)
for i in range(600):
    if f.r("wCurMap") == 0x00 and f.r("wJoyIgnore") == 0 and f.m[0xFF4A] >= 0x90 and i > 40:
        break
    f.press("start" if i % 6 == 0 else "a", 4, 10)
f.tick(120); f.settle()
out["loaded"] = {"pos": f.pos(), "battledRival": f.getev(EV["EVENT_BATTLED_RIVAL_IN_OAKS_LAB"]), "gotParcel": f.getev(EV["EVENT_GOT_OAKS_PARCEL"]), "party": f.r("wPartyCount")}
f.warpto(0x2A, 3, 7, width=4)
run_dialog(f, [], Rec(f), maxit=2000)
bag = [f.m[f.A("wBagItems") + 2 * i] for i in range(f.r("wNumBagItems"))]
out["parcel"] = {"got": 0x46 in bag, "evGot": f.getev(EV["EVENT_GOT_OAKS_PARCEL"]), "free": f.settle(300)}
f.warpto(0x28, 5, 3, width=5)
f.tick(120); f.settle()
f.pb.button_press("up"); f.tick(3); f.pb.button_release("up"); f.tick(20)
f.press("a", 4, 20)
run_dialog(f, [], Rec(f), maxit=3000)
bag = [f.m[f.A("wBagItems") + 2 * i] for i in range(f.r("wNumBagItems"))]
out["deliver"] = {"parcelGone": 0x46 not in bag, "pokedex": f.getev(EV["EVENT_GOT_POKEDEX"]), "oakGot": f.getev(EV["EVENT_OAK_GOT_PARCEL"]), "free": f.settle(300)}
f.face_and_step("down"); f.face_and_step("down"); out["deliver"]["movesAfter"] = f.pos()
out["pass"] = out["sramNonzero"] > 100 and out["loaded"]["battledRival"] == 1 and out["loaded"]["gotParcel"] == 0 and out["parcel"]["got"] and out["deliver"]["parcelGone"] and out["deliver"]["pokedex"] == 1 and out["deliver"]["free"] and out["deliver"]["movesAfter"][2] > 3
print(json.dumps(out))
