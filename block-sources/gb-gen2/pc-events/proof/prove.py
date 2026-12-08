#!/usr/bin/env python3
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pcev import Game, CENTERS

ALL = ["olivine", "mahogany", "ecruteak", "blackthorn", "cinnabar", "cerulean", "route10", "azalea", "violet", "route32", "goldenrod", "vermilion", "pewter", "indigo", "fuchsia", "lavender", "silvercave", "celadon", "cianwood", "viridian", "saffron", "cherrygrove"]
MAPS = {"olivine": (1, 1), "mahogany": (2, 3), "ecruteak": (4, 3), "blackthorn": (5, 6), "cinnabar": (6, 1), "cerulean": (7, 4), "route10": (7, 8), "azalea": (8, 1), "violet": (10, 10), "route32": (10, 13), "vermilion": (12, 5), "pewter": (14, 6), "indigo": (16, 2), "fuchsia": (17, 10), "lavender": (18, 5), "silvercave": (19, 3), "celadon": (21, 17), "cianwood": (22, 6), "viridian": (23, 9), "saffron": (25, 6), "cherrygrove": (26, 5)}
EGG = 0xFD
FAILS = []


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


def table(tree):
    return {int(r["slot"]): r for r in csv.DictReader(open(os.path.join(tree, "engine/unc/pc_events.tsv")), delimiter="\t")}


def event_index(tree, name):
    n = 0
    for line in open(os.path.join(tree, "constants/event_flags.asm")):
        m = re.match(r"\s*const_next (\d+)", line)
        if m:
            n = int(m.group(1))
            continue
        if re.match(r"\s*const_skip", line):
            n += 1
            continue
        m = re.match(r"\s*const (\w+)", line)
        if m:
            if m.group(1) == name:
                return n
            n += 1
    raise SystemExit(name)


def setup(g, crystal, goldenrod):
    for k, v in MAPS.items():
        CENTERS[k] = v
    CENTERS["goldenrod"] = (11, 20) if crystal else (11, 9)


def where(name):
    return (9, 11) if name == "indigo" else (6, 5)


def match(g, mon, row, crystal, tag):
    fl = int(row["flags"])
    egg = fl & 1
    ok = True
    want_moves = [int(x) for x in row["moves"].split(",")]
    tests = [
        (mon["species"] == int(row["species_id"]), "species %d want %s" % (mon["species"], row["species_id"])),
        (mon["list"] == (EGG if egg else int(row["species_id"])), "party list entry %02x" % mon["list"]),
        (mon["level"] == int(row["level"]), "level %d want %s" % (mon["level"], row["level"])),
        (mon["moves"] == want_moves, "moves %s want %s" % (mon["moves"], want_moves)),
        (all((p > 0) == (m > 0) for p, m in zip(mon["pp"], want_moves)), "pp %s" % mon["pp"]),
        (mon["ot"] == "PCNYa", "OT %r" % mon["ot"]),
        (mon["item"] == 0, "item %d" % mon["item"]),
    ]
    if fl & 2:
        tests.append((mon["dvs"] == "aaaa", "shiny DVs %s" % mon["dvs"]))
    if egg:
        tests.append((mon["happiness"] == int(row["egg_cycles"]), "egg cycles %d" % mon["happiness"]))
        tests.append((mon["caught"] == "0000", "egg caught data %s" % mon["caught"]))
    else:
        tests.append((mon["hp"] == mon["maxhp"] and mon["maxhp"] > 0, "hp %d/%d" % (mon["hp"], mon["maxhp"])))
        if crystal:
            c = bytes.fromhex(mon["caught"])
            tests.append(((c[0] & 0x3F) == int(row["met_level"]) and c[1] == int(row["location"]), "caught data %s" % mon["caught"]))
        else:
            tests.append((mon["caught"] == "0000", "caught bytes %s" % mon["caught"]))
    for good, msg in tests:
        if not good:
            ok = False
            print("   mismatch %s: %s" % (tag, msg))
    return ok


def run(rom, sym, tree, work, crystal, label):
    rows = table(tree)
    setup(None, crystal, None)
    out = {"label": label}
    g = Game(rom, sym, os.path.join(work, "p1"))
    g.new_game()
    check(g.given_bits() == [], "%s: a new game has no gift recorded" % label)
    g.put_party([83])
    got = []
    saved = []
    for i, c in enumerate(ALL):
        x, y = where(c)
        if c == "ecruteak":
            g.wr(g.a("wEcruteakPokecenter1FSceneID"), [1])
        g.warp(c, x, y)
        before = g.r8(g.a("wPartyCount"))
        bits0 = set(g.given_bits())
        seen = g.talk("%s-%s" % (label, c))
        after = g.r8(g.a("wPartyCount"))
        new = sorted(set(g.given_bits()) - bits0)
        ok = after == before + 1 and len(new) == 1
        if ok:
            mon = g.party()[after - 1]
            ok = match(g, mon, rows[new[0]], crystal, c)
            got.append(new[0])
            print("   %s: slot %d %s species %d level %d egg %d" % (c, new[0], rows[new[0]]["event_key"], mon["species"], mon["level"], mon["list"] == EGG))
        check(ok, "%s: %s Pokemon Center gives one event Pokemon matching its template" % (label, c))
        seen2 = g.talk("%s-%s-again" % (label, c))
        check(g.r8(g.a("wPartyCount")) == after and len(g.given_bits()) == len(bits0) + 1 and any("for this visit" in s for s in seen2), "%s: %s second talk in the same visit gives nothing" % (label, c))
        if i == 4:
            g.start_menu_save()
            open(os.path.join(work, "five-gifts.sav"), "wb").write(g.e.savedata())
            saved = g.party()
        if g.r8(g.a("wPartyCount")) >= 6:
            g.wr(g.a("wPartyCount"), [1, 83, 0xFF])
    check(len(got) == len(ALL) and len(set(got)) == len(got), "%s: %d visits gave %d different events, none repeated" % (label, len(ALL), len(set(got))))
    check(sorted(got) == g.given_bits(), "%s: the save record holds exactly the events given" % label)
    check(len(set(got)) > 1 and got != sorted(got), "%s: the order is random, not table order (%s)" % (label, got[:8]))

    g.put_party([83, 83, 83, 83, 83, 83])
    g.warp("violet", 6, 5)
    b0 = g.given_bits()
    seen = g.talk("%s-full" % label)
    check(g.r8(g.a("wPartyCount")) == 6 and g.given_bits() == b0 and any("full" in s for s in seen), "%s: full party - nothing given, nothing recorded, the gift waits" % label)
    g.put_party([83, 83, 83, 83, 83])
    g.warp("azalea", 6, 5)
    g.talk("%s-after-full" % label)
    check(g.r8(g.a("wPartyCount")) == 6 and len(g.given_bits()) == len(b0) + 1, "%s: after making room the waiting gift is given" % label)

    g.put_party([83])
    g.warp("cherrygrove", 6, 5)
    g.start_menu_save()
    bits_saved = g.given_bits()
    p = g.reopen(os.path.join(work, "p4"))
    g = Game(rom, sym, os.path.join(work, "p4"), p)
    g.continue_game()
    check(g.given_bits() == bits_saved and len(bits_saved) == len(ALL) + 1, "%s: save and reload keeps the record (%d events)" % (label, len(bits_saved)))
    g.warp("olivine", 6, 5)
    g.talk("%s-after-reload" % label)
    newb = sorted(set(g.given_bits()) - set(bits_saved))
    check(len(newb) == 1 and newb[0] not in bits_saved, "%s: after reload the next gift is a new one (slot %s)" % (label, newb))

    n = len(rows)
    left = [s for s in range(n) if s not in g.given_bits()][:2]
    full = bytearray(18)
    for s in range(n):
        if s not in left:
            full[s // 8] |= 1 << (s % 8)
    g.wr(g.a("wUNCPCEventGiven"), full)
    gave = []
    for c in ["violet", "azalea", "goldenrod"]:
        g.wr(g.a("wPartyCount"), [1, 83, 0xFF])
        g.warp(c, *where(c))
        b0 = set(g.given_bits())
        seen = g.talk("%s-last-%s" % (label, c))
        gave += sorted(set(g.given_bits()) - b0)
        if c == "goldenrod":
            check(g.r8(g.a("wPartyCount")) == 1 and any("every" in s for s in seen), "%s: when every event is given he says so and gives nothing" % label)
    check(sorted(gave) == sorted(left), "%s: the last two events %s were given exactly once each (%s)" % (label, left, gave))
    g.close()
    return out


def old_save(base_rom, base_sym, rom, sym, work, label):
    setup(None, "crystal" in os.path.basename(rom), None)
    g = Game(base_rom, base_sym, os.path.join(work, "old-a"))
    g.new_game()
    g.put_party([83])
    g.start_menu_save()
    p = g.reopen(os.path.join(work, "old-b"))
    g = Game(rom, sym, os.path.join(work, "old-b"), p)
    g.continue_game()
    m = g.party()
    check(g.r8(g.a("wPartyCount")) == 1 and m[0]["species"] == 83 and g.given_bits() == [], "%s: a save made by the ROM without this block loads, party kept, no gift recorded" % label)
    g.warp("violet", 6, 5)
    g.talk("%s-old" % label)
    check(g.r8(g.a("wPartyCount")) == 2 and len(g.given_bits()) == 1, "%s: the old save then receives a gift" % label)
    g.close()


def aide(rom, sym, tree, work, label):
    setup(None, os.path.basename(tree.rstrip("/")) == "pokecrystal", None)
    g = Game(rom, sym, os.path.join(work, "aide"))
    g.new_game()
    g.put_party([83])
    hide = event_index(tree, "EVENT_ELMS_AIDE_IN_VIOLET_POKEMON_CENTER")
    a = g.a("wEventFlags") + hide // 8
    g.wr(a, [g.r8(a) & ~(1 << (hide % 8)) & 0xFF])
    g.warp("violet", 4, 4)
    seen = g.talk("%s-aide" % label, "AAAAAAAA" + "B" * 30)
    m = g.party()
    ok = len(m) == 2 and m[1]["species"] == 175 and m[1]["list"] == EGG and m[1]["ot"] != "PCNYa"
    check(ok, "%s: Elm's aide in Violet still hands over the Togepi egg (party %s)" % (label, [(x["species"], hex(x["list"]), x["ot"]) for x in m]))
    g.warp("violet", 6, 5)
    g.talk("%s-aide-then-delivery" % label)
    check(g.r8(g.a("wPartyCount")) == 3, "%s: the delivery man works in the same Center after the aide" % label)
    g.close()


def bill(rom, sym, tree, work, label):
    setup(None, os.path.basename(tree.rstrip("/")) == "pokecrystal", None)
    g = Game(rom, sym, os.path.join(work, "bill"))
    g.new_game()
    g.put_party([83])
    g.wr(g.a("wEcruteakPokecenter1FSceneID"), [0])
    g.warp("ecruteak", 4, 6)
    g.wait(200)
    for i in range(40):
        g.keys("B", gap=90)
        if i % 4 == 0:
            g.shot("bill-%d" % i)
    g.wait(300)
    check(g.r8(g.a("wEcruteakPokecenter1FSceneID")) == 1, "%s: the Ecruteak Bill scene still plays to its end (scene %d)" % (label, g.r8(g.a("wEcruteakPokecenter1FSceneID"))))
    x, y = g.r8(g.a("wXCoord")), g.r8(g.a("wYCoord"))
    g.walk(("D" * (5 - y) if y < 5 else "U" * (y - 5)) + "R" * (6 - x))
    seen = g.talk("%s-bill-delivery" % label)
    check(g.r8(g.a("wPartyCount")) == 2, "%s: after Bill, walking to the delivery man gives a gift (xy %d,%d)" % (label, g.r8(g.a("wXCoord")), g.r8(g.a("wYCoord"))))
    g.close()


def every(rom, sym, tree, work, label):
    crystal = os.path.basename(tree.rstrip("/")) == "pokecrystal"
    setup(None, crystal, None)
    rows = table(tree)
    g = Game(rom, sym, os.path.join(work, "all"))
    g.new_game()
    seen_slots = []
    batch = 0
    while len(seen_slots) < len(rows):
        g.put_party([83])
        for k in range(5):
            if len(seen_slots) >= len(rows):
                break
            g.warp("violet" if k % 2 == 0 else "azalea", 6, 5)
            b0 = set(g.given_bits())
            g.n = 0
            g.talk("%s-all" % label)
            new = sorted(set(g.given_bits()) - b0)
            if len(new) != 1:
                check(False, "%s: talk %d gave %s" % (label, len(seen_slots), new))
                g.close()
                return
            mon = g.party()[-1]
            if not match(g, mon, rows[new[0]], crystal, rows[new[0]]["event_key"]):
                FAILS.append(new[0])
            seen_slots.append(new[0])
        g.start_menu_save()
        open(os.path.join(work, "all-%02d.sav" % batch), "wb").write(bytes(g.e.savedata()))
        batch += 1
    check(sorted(seen_slots) == list(range(len(rows))), "%s: all %d events were given once each, every one matching its template (%d mismatches)" % (label, len(rows), len(FAILS)))
    g.close()


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "main":
        rom, sym, tree, work, crystal, label = sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6] == "1", sys.argv[7]
        run(rom, sym, tree, work, crystal, label)
    elif mode == "old":
        old_save(*sys.argv[2:6], sys.argv[6], sys.argv[7])
    elif mode == "aide":
        aide(*sys.argv[2:7])
    elif mode == "every":
        every(*sys.argv[2:7])
    elif mode == "bill":
        bill(*sys.argv[2:7])
    print("RESULT %s: %d FAIL" % (sys.argv[-1], len(FAILS)))
    sys.exit(1 if FAILS else 0)
