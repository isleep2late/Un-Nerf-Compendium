"""UNTESTED DRAFT (lane K2, 2026-12-02). PIECES: battled legendaries that are started from map triggers, signposts
or cutscenes (coord events, bg events, frame scripts) instead of talk objects return after the Champion.

Every trigger script below was read (lane K2 report). Each is tracked by a "done" flag the encounter sets after the
battle (FLAG_DEFEATED_KYOGRE, FLAG_CAUGHT_/FLAG_DEFEATED_HO_OH, the Lati flags, the hack's own flags); the map's
ON_TRANSITION script turns the trigger's VAR_TEMP back on (or the bg/coord script runs the battle) only while that
flag is clear. So the return is one rule in PIECES' FlagGet wrapper: after FLAG_SYS_GAME_CLEAR the done flag reads
clear when it (or the pair's battled flag) is truly set, i.e. only for a legendary the player has battled. Nothing is
written to the save; the game's own map-load script re-arms the trigger, which is "reset at map load after game
clear". Story cutscenes are never re-run: a done flag qualifies only when
  * the encounter script itself sets it (and, for a pair, checks the battled flag);
  * no coord event in the hack uses it as its trigger (expansion 1.9 coord events treat a non-var trigger as a flag);
  * every object that uses it as a hide flag is on the encounter's own map;
  * every script that sets it is on the encounter's own map (Lazarus' story cutscene sets the bg Kyogre/Groudon
    flag on the same map, after catching it there);
  * every script that checks it is on the encounter's own map or only counts it (checkflag F; call_if set to
    "addvar VAR_0x8004, 1; return": the Weather Institute and Slateport harbor dialogue for Kyogre/Groudon).
Each rule is checked against the ROM at build time; a failure refuses the build.

Where the encounter is welded into a story cutscene (Super MarioMon's Sonic on map 2.27: catching it advances the
story var 0x40AA from 7 to 8), the cutscene is left alone and the cutscene's own legend object (local id 1, hide flag
0x321, no script) gets a plain static re-encounter script (talk: cry, the cutscene's own setwildbattle bytes, the
legendary battle special, removeobject when won or caught); its hide flag reads clear after the Champion once the
cutscene's catch flag 0x4B9 is set. One 4-byte template pointer is changed.

Already returning natively (left alone, listed in the report): Lazarus' Raikou/Entei/Suicune signposts (the Hall of
Fame sets their enable flags 0x29A-0x29C again), Seaglass' Jirachi signpost (the Hall of Fame clears 0x26A; it takes
an item each time)."""
import struct

import emlib as E

GBA = 0x08000000
KG_COUNT = "checkflag; call_if set -> addvar VAR_0x8004, 1; return (Weather Institute / harbor dialogue)"


def T(name, mp, kind, script, pairs):
    return {"name": name, "map": mp, "kind": kind, "script": script, "pairs": pairs}


def same(*fl):
    return [(f, f) for f in fl]


LATI = same(0x1C8, 0x1C9)        # FLAG_DEFEATED_ / FLAG_CAUGHT_LATIAS_OR_LATIOS (Southern Island signpost)
HOOH = same(0x92, 0x1DC)         # FLAG_CAUGHT_HO_OH / FLAG_DEFEATED_HO_OH (Sky Pillar top coord cutscene battle)
TABLE = {
    "inclement": [T("Kyogre", (24, 106), "coords", 0x27C74D, same(0x1BE)),
                  T("Groudon", (24, 108), "coords", 0x27C82F, same(0x1BF)),
                  T("Ho-Oh", (27, 75), "coords", 0x2AC163, HOOH),
                  T("Latias/Latios", (27, 10), "bgs", 0x28433B, LATI)],
    "lazarus": [T("Kyogre", (24, 103), "coords", 0x2EE924, same(0x1BE)),
                T("Groudon", (24, 105), "coords", 0x2EE9FA, same(0x1BF)),
                T("Ho-Oh", (26, 75), "coords", 0x31D952, HOOH),
                T("Latias/Latios", (26, 10), "bgs", 0x2F6861, LATI),
                T("Kyogre (signpost after the story cutscene)", (0, 85), "bgs", 0x3A4F1C, same(0x277)),
                T("Groudon (signpost after the story cutscene)", (24, 114), "bgs", 0x3DB562, same(0x278)),
                T("Rayquaza (signpost after the story cutscene)", (7, 24), "bgs", 0x3DD8D0, same(0x280))],
    "seaglass": [T("Kyogre", (24, 103), "coords", 0x2D6EF3, same(0x1BE)),
                 T("Groudon", (24, 105), "coords", 0x2D6FC9, same(0x1BF)),
                 T("Ho-Oh", (26, 75), "coords", 0x30541F, HOOH),
                 T("Latias/Latios", (26, 10), "bgs", 0x2DEC10, LATI)],
    "scorched-silver": [T("Kyogre", (24, 103), "coords", 0x2643DE, same(0x1BE) + [(0x30E, 0x1BE)]),
                        T("Groudon", (24, 105), "coords", 0x26448A, same(0x1BF) + [(0x30F, 0x1BF)]),
                        T("Latias/Latios", (26, 10), "bgs", 0x26BAF2, LATI),
                        # the shrine's other branches are story; 0x4A5 reads clear only while 0x359 (the Celebi
                        # branch's own gate, checked right after it) is set, so only the Celebi branch can run
                        T("Celebi (Ilex shrine)", (0, 37), "bgs", 0x21C746, [(0x4A5, 0x359)]),
                        T("Celebi (shrine)", (24, 11), "bgs", 0x2560C3, [(0x4A5, 0x359)]),
                        T("Dialga", (24, 22), "bgs", 0x2595F7, same(0x4E9)),
                        T("Palkia", (24, 22), "bgs", 0x259637, same(0x4EA)),
                        T("Giratina", (24, 22), "bgs", 0x259677, same(0x4EB)),
                        T("Arceus", (24, 22), "bgs", 0x2596B7, same(0x4EC))],
    "tre-johto": [T("Kyogre", (51, 103), "coords", 0x29E0FD, same(0x1BE)),
                  T("Groudon", (51, 105), "coords", 0x29E1D3, same(0x1BF)),
                  T("Ho-Oh (Sky Pillar cutscene battle)", (53, 75), "coords", 0x2CE6DE, HOOH),
                  T("Latias/Latios", (53, 10), "bgs", 0x2A76BD, LATI)],
    "super-mariomon": [T("Kyogre", (40, 103), "coords", 0x27EE88, same(0x1BE)),
                       T("Groudon", (40, 105), "coords", 0x27EF5E, same(0x1BF)),
                       T("Ho-Oh", (42, 75), "coords", 0x2AD123, HOOH),
                       T("Latias/Latios", (42, 10), "bgs", 0x286A02, LATI)],
}
STATIC = {"super-mariomon": [{"name": "Sonic (story cutscene, map 2.27)", "map": (2, 27), "cutscene": 0x37E86B,
                              "localId": 1, "hide": 0x321, "battled": 0x4B9, "special": 0x140}]}
NATIVE = {"lazarus": ["Raikou/Suicune/Entei signposts (map 9.29): the Hall of Fame (16.11) sets their enable flags "
                      "0x29A-0x29C again, so a caught one returns after every Champion win"],
          "seaglass": ["Jirachi signpost (map 0.6): the Hall of Fame (16.11) clears 0x26A; it takes item 0xC3 each time"],
          "tre-johto": ["Lugia (map 53.87): the story cutscene does not battle it; the battle is the talk object "
                        "(hide flag 0x320), already returned by X2's object rule",
                        "Ho-Oh: TRE's map-load script never clears the Sky Pillar object's hide flag 0x321 (shared "
                        "with story objects on map 1.27, so it is not read clear); the coord battle returns, the "
                        "object sprite may stay hidden"],
          "super-mariomon": ["map 13.14 species 0x430 (special 0xF5, no caught outcome): a story boss battle, not a "
                             "catchable legendary; left alone"]}


class LegendError(Exception):
    pass


def _uses(rom, mp):
    sets, chks, objs, coords, scripts = {}, {}, {}, {}, {}
    for g, n, kind, e, s in E.every_script(rom, mp):
        cmds = E.disasm(rom, s, limit=600)
        scripts[(g, n, kind, s)] = cmds
        for i, (o, op, b) in enumerate(cmds):
            if not b:
                continue
            if op == 0x29:
                sets.setdefault(E.u16(b, 1), set()).add((g, n, s))
            if op == 0x2B:
                chks.setdefault(E.u16(b, 1), set()).add((g, n, s, o))
        if kind == "objects" and e["flag"]:
            objs.setdefault(e["flag"], set()).add((g, n))
    for g, n, h in mp:
        try:
            ev = E.map_events(rom, h)
        except struct.error:
            continue
        for c in ev["coords"]:
            coords.setdefault(c["var"], set()).add((g, n))
    return sets, chks, objs, coords, scripts


def _counting(rom, o):
    """checkflag at o followed by call_if set -> addvar VAR_0x8004, 1; return"""
    n = E.L.cmd_len(rom, o)
    p = o + n
    if rom[p] != 0x07 or rom[p + 1] != 1:
        return False
    t = struct.unpack_from("<I", rom, p + 2)[0] - GBA
    return 0 <= t < len(rom) and rom[t:t + 6] == bytes([0x17, 0x04, 0x80, 0x01, 0x00, 0x03])


def plan(hd):
    """-> {"pairs": [(flag, battled)], "statics": [...], "info": [...]}; raises LegendError when a rule fails."""
    rom = hd.rom
    key = hd.key
    mp = E.maps(hd)
    hdr = {(g, n): h for g, n, h in mp}
    sets, chks, objs, coords, scripts = _uses(rom, mp)
    pairs, info = [], []
    for t in TABLE.get(key, []):
        g, n = t["map"]
        ev = E.map_events(rom, hdr[(g, n)])
        if not any(e.get("script") == t["script"] for e in ev[t["kind"]]):
            raise LegendError("%s %s: no %s event with script 0x%X on map %d.%d" % (key, t["name"], t["kind"], t["script"], g, n))
        cmds = E.disasm(rom, t["script"], limit=600)
        own_sets = {E.u16(b, 1) for o, op, b in cmds if b and op == 0x29}
        own_chks = {E.u16(b, 1) for o, op, b in cmds if b and op == 0x2B}
        if not any(b and (op in (0xB6, 0x25)) for o, op, b in cmds):
            raise LegendError("%s %s: no battle in the trigger script" % (key, t["name"]))
        rows = []
        for f, r in t["pairs"]:
            if f not in own_sets:
                raise LegendError("%s %s: the trigger script does not set 0x%X" % (key, t["name"], f))
            if r != f and r not in own_chks:
                raise LegendError("%s %s: the trigger script does not check 0x%X" % (key, t["name"], r))
            if f in coords:
                raise LegendError("%s %s: 0x%X is a coord trigger on %s" % (key, t["name"], f, sorted(coords[f])))
            bad = {m for m in objs.get(f, ()) if m != (g, n)}
            if bad:
                raise LegendError("%s %s: 0x%X hides objects on other maps %s" % (key, t["name"], f, sorted(bad)))
            bad = {(a, b2) for a, b2, s in sets.get(f, ()) if (a, b2) != (g, n) and
                   not any(x["map"] == (a, b2) and x["script"] == s for x in TABLE[key])}
            if bad:
                raise LegendError("%s %s: 0x%X is set on other maps %s" % (key, t["name"], f, sorted(bad)))
            counted = set()
            for a, b2, s, o in chks.get(f, ()):
                if (a, b2) == (g, n) or any(x["map"] == (a, b2) for x in TABLE[key] if (f, r) in x["pairs"]):
                    continue
                if not _counting(rom, o):
                    raise LegendError("%s %s: 0x%X is checked at 0x%X (map %d.%d) by a script that does more than count"
                                      % (key, t["name"], f, o, a, b2))
                counted.add("%d.%d" % (a, b2))
            if (f, r) not in pairs:
                pairs.append((f, r))
            rows.append({"flag": "0x%X" % f, "battled": "0x%X" % r,
                         "counted_on_maps": sorted(counted)})
        info.append({"legendary": t["name"], "map": [g, n], "event": t["kind"], "script": "0x%06X" % t["script"],
                     "flags": rows})
    statics = []
    for st in STATIC.get(key, []):
        g, n = st["map"]
        ev = E.map_events(rom, hdr[(g, n)])
        obj = [o for o in ev["objects"] if o["localId"] == st["localId"]]
        if len(obj) != 1 or obj[0]["flag"] != st["hide"] or obj[0]["script"] is not None:
            raise LegendError("%s %s: object %d is not the scriptless hidden legend object" % (key, st["name"], st["localId"]))
        cmds = sorted((o, op, b) for o, op, b in E.disasm(rom, st["cutscene"], limit=600) if b)
        offs = [o for o, _, _ in cmds]

        def first(op, pred=lambda b: True):
            for i, (o, op2, b) in enumerate(cmds):
                if op2 == op and pred(b):
                    return o, offs[i + 1] - o if i + 1 < len(offs) else len(b)
            raise LegendError("%s %s: cutscene has no command 0x%02X" % (key, st["name"], op))
        cry = first(0xA1)
        wild = first(0xB6)
        # the hack's setwildbattle form may run past the legacy 6 bytes (expansion pads it): take every byte up to
        # the next command that is not a 0x00 pad
        nxt = min(o for o, op, b in cmds if o > wild[0] and op != 0x00)
        wild = (wild[0], nxt - wild[0])
        spc = first(0x25, lambda b: E.u16(b, 1) == st["special"])
        outc = first(0x26, lambda b: E.u16(b, 1) == 0x800D)
        if st["battled"] not in {E.u16(b, 1) for o, op, b in cmds if op == 0x29} or \
                st["hide"] not in {E.u16(b, 1) for o, op, b in cmds if op == 0x29}:
            raise LegendError("%s %s: the cutscene does not set 0x%X and 0x%X" % (key, st["name"], st["battled"], st["hide"]))
        bad = {m for m in objs.get(st["hide"], ()) if m != (g, n)} - {m for x in TABLE[key] for m in [x["map"]]}
        if bad:
            raise LegendError("%s %s: hide flag 0x%X used on %s" % (key, st["name"], st["hide"], sorted(bad)))
        statics.append({"name": st["name"], "template_off": obj[0]["off"] + 16, "hide": st["hide"],
                        "battled": st["battled"],
                        "cry": rom[cry[0]:cry[0] + 5], "wild": rom[wild[0]:wild[0] + wild[1]],
                        "special": rom[spc[0]:spc[0] + 3], "outcome": rom[outc[0]:outc[0] + 5],
                        "at": [obj[0]["x"], obj[0]["y"]], "map": [g, n]})
        if (st["hide"], st["battled"]) not in pairs:
            pairs.append((st["hide"], st["battled"]))
    return {"pairs": pairs, "statics": statics, "info": info, "native": NATIVE.get(key, [])}
