import sys, os, re, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vb import *
from drive import run_dialog, Rec
game, kind = (sys.argv + ["red", "old"])[1:3] if len(sys.argv) < 3 else sys.argv[1:3]
tree = os.path.dirname(ROMS[game][kind])
def events():
    d = {}; n = 0
    for l in open(os.path.join(tree, "constants/event_constants.asm")):
        l = l.split(";")[0].strip()
        m = re.match(r"const_next\s+\$?([0-9A-Fa-f]+)", l)
        if m: n = int(m.group(1), 16 if "$" in l else 10); continue
        m = re.match(r"const_skip(?:\s+(\d+))?", l)
        if m: n += int(m.group(1) or 1); continue
        m = re.match(r"const\s+(\w+)", l)
        if m: d[m.group(1)] = n; n += 1
    return d
EV = events()
out = {}
st = os.path.join(VD, "states", f"{game}_{kind}.st")
e0 = E(game, kind)
if os.path.exists(st):
    e0.load(open(st, "rb").read())
else:
    e0.newgame(); open(st, "wb").write(e0.state())
fresh = e0.state()
rom = Rom(game, kind)
def new():
    e = E(game, kind); e.load(fresh); return e
def face(e, d):
    e.pb.button_press(d); e.tick(3); e.pb.button_release(d); e.tick(20)
e = new()
story_done(e, 0, 145)
set_ev(e, EV["EVENT_SS_ANNE_LEFT"], 1)
write_party(e, rom, [(MONC["MEWTWO"], 100, [MOVEC["STRENGTH"]], 0xFF, 0xFF, 0)])
e.warpto(0x5E, 20, 1)
e.w("wStatusFlags1", e.r("wStatusFlags1") | 1)
face(e, "up")
e.press("a", 4, 20)
opp = []
battle = False
for i in range(900):
    e.tick(2)
    opp.append(e.r("wCurOpponent"))
    if e.r("wIsInBattle"):
        battle = True
        e.tick(200)
        break
    if i % 8 == 0:
        e.press("a", 3, 4)
out["truck"] = {"battle": battle, "curOpponent": max(opp), "enemy": e.r("wEnemyMonSpecies2"), "mewId": MONC["MEW"], "pending": e.getev(EV["EVENT_UNNERF_TRUCK_MEW_PENDING"]), "pos": e.pos(), "facing": e.r("wSpritePlayerStateData1FacingDirection")}
for hof in (0, 1):
    e = new(); story_done(e, hof, 145)
    e.warpto(0x0C, 10, 30)
    a = e.A("wOverworldMap")
    out[f"route1_hof{hof}"] = bytes(e.m[a + i] for i in range(16 * 30)).hex()
out["route1_sidegrass_differs_after_hof"] = out["route1_hof0"] != out["route1_hof1"]
for case, hof, ticket in (("left", 0, False), ("champion_ticket", 1, True)):
    e = new(); story_done(e, hof, 145)
    set_ev(e, EV["EVENT_SS_ANNE_LEFT"], 1)
    if ticket:
        write_bag(e, [(0x3F, 1)])
    e.warpto(0x05, 18, 28)
    trace = [e.pos()]
    for _ in range(6):
        e.face_and_step("down"); e.tick(60); run_dialog(e, [], Rec(e), maxit=300); trace.append(e.pos())
    out["dock_" + case] = {"trace": trace, "reached": any(p[0] == 0x5E for p in trace)}
e = new()
for k in ("EVENT_FOLLOWED_OAK_INTO_LAB", "EVENT_FOLLOWED_OAK_INTO_LAB_2", "EVENT_OAK_ASKED_TO_CHOOSE_MON", "EVENT_GOT_STARTER", "EVENT_BATTLED_RIVAL_IN_OAKS_LAB"):
    set_ev(e, EV[k], 1)
write_party(e, rom, [(MONC["MEWTWO"], 10, [MOVEC["TACKLE"]], 0xFF, 0xFF, 0)])
e.warpto(0x2A, 3, 7, width=4)
ev1 = run_dialog(e, [], Rec(e), maxit=2000)
bag = [e.m[e.A("wBagItems") + 2 * i] for i in range(e.r("wNumBagItems"))]
out["parcel"] = {"got": 0x46 in bag, "free": e.settle(300), "pos": e.pos(), "evGot": e.getev(EV["EVENT_GOT_OAKS_PARCEL"])}
t = TOGR[game]
set_toggle(e, t["OAK1"], 0); set_toggle(e, t["OAK2"], 1); set_toggle(e, t["RIVAL"], 1)
e.w("wOaksLabCurScript", NOOP[game])
e.warpto(0x28, 5, 3, width=5)
e.tick(120); e.settle()
face(e, "up"); e.press("a", 4, 20)
ev2 = run_dialog(e, [], Rec(e), maxit=3000)
bag = [e.m[e.A("wBagItems") + 2 * i] for i in range(e.r("wNumBagItems"))]
out["deliver"] = {"parcelGone": 0x46 not in bag, "pokedex": e.getev(EV["EVENT_GOT_POKEDEX"]), "oakGot": e.getev(EV["EVENT_OAK_GOT_PARCEL"]), "free": e.settle(300), "pos": e.pos()}
face(e, "down"); e.face_and_step("down"); out["deliver"]["movesAfter"] = e.pos()
print(json.dumps(out))
