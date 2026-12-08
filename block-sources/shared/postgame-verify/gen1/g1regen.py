import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vb
from vb import *
game, kind = sys.argv[1:3]
rom_path = sys.argv[3] if len(sys.argv) > 3 else None
if rom_path:
    ROMS.setdefault(game, {})[kind] = rom_path
    SYMS.setdefault(game, {})[kind] = os.path.splitext(rom_path)[0] + ".sym"
st = sys.argv[4] if len(sys.argv) > 4 else os.path.join(VD, "states", f"{game}_{kind}.st")
if st.endswith(".sav"):
    e0 = E(game, kind, sram=open(st, "rb").read())
    e0.tick(300)
    for i in range(800):
        if i > 40 and e0.r("wJoyIgnore") == 0 and e0.m[0xFF4A] >= 0x90 and e0.r("wIsInBattle") == 0 and e0.r("wPartyCount") > 0:
            break
        e0.press("start" if i % 6 == 0 else "a", 4, 10)
    for _ in range(4):
        e0.press("b", 4, 10)
    e0.settle()
elif os.path.exists(st):
    e0 = E(game, kind)
    e0.load(open(st, "rb").read())
else:
    e0 = E(game, kind)
    e0.newgame(); open(st, "wb").write(e0.state())
fresh = e0.state()
rom = Rom(game, kind)
S = rom.S
def table(name, base, high=0):
    if name not in S:
        return []
    b, a = S[name]
    out = []
    while True:
        r = rom.at(b, a, 3)
        if r[0] == 0xFF:
            return out
        out.append((r[0], base, r[1] + high, (~r[2]) & 0xFF))
        a += 3
def mons():
    if "UnNerfRegenMons" not in S:
        return []
    b, a = S["UnNerfRegenMons"]
    out = []
    while True:
        r = rom.at(b, a, 8)
        if r[0] == 0xFF:
            return out
        out.append((r[0], "wToggleableObjectFlags", r[3], (~r[4]) & 0xFF))
        out.append((r[0], "wEventFlags", r[5] | (r[6] << 8), (~r[7]) & 0xFF))
        a += 8
rows = table("UnNerfRegenToggles", "wToggleableObjectFlags") + table("UnNerfRegenEvents", "wEventFlags") + table("UnNerfRegenEventsHigh", "wEventFlags", 0x100) + table("UnNerfRegenHidden", "wObtainedHiddenItemsFlags") + mons()
def dims(mp):
    b, a = S["MapHeaderPointers"]
    p = rom.at(b, a + 2 * mp, 2); p = p[0] | (p[1] << 8)
    hb = rom.at(*S["MapHeaderBanks"], 256)[mp]
    h = rom.at(hb, p, 3)
    return h[1], h[2]
maps = sorted({r[0] for r in rows})
res = {"rows": len(rows), "maps": len(maps), "hof": {}}
for hof in (0, 1):
    bad = []
    for mp in maps:
        e = E(game, kind); e.load(fresh)
        story_done(e, hof, 145)
        mine = [r for r in rows if r[0] == mp]
        for _, base, off, bits in mine:
            a = e.A(base) + off
            e.m[a] = e.m[a] | bits
        h, w = dims(mp)
        vb.MAPW[mp] = w
        e.warpto(mp, 0, 0)
        e.tick(30)
        ok = e.r("wCurMap") == mp
        for _, base, off, bits in mine:
            v = e.m[e.A(base) + off] & bits
            cleared = v == 0
            if cleared != bool(hof) or not ok:
                bad.append({"map": mp, "base": base, "off": off, "bits": bits, "left": v, "loaded": ok})
    res["hof"][hof] = {"bad": len(bad), "detail": bad[:20]}
res["pass"] = res["hof"][0]["bad"] == 0 and res["hof"][1]["bad"] == 0 and len(rows) > 0
print(json.dumps(res))
