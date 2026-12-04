"""UNTESTED DRAFT (lane X2). PIECES for Emerald-based hacks: the base Un-Nerf pieces, read from each hack's own events.

  * Starters and either/or gifts, optional and quiet: after the native choice, the ones not chosen stay (or come back
    on the next map load) and can be taken with A, one yes/no each; nothing is forced; the rival's scripts are not
    touched, so the rival's team is unchanged.
      - starter bag: the object whose script calls special ChooseStarter (index in the hack's own gSpecials table);
        species from the hack's own GetStarterPokemon(i) at run time, level from the hack's CB2_GiveStarter
        (movs r1, #level before its BL ScriptGiveMon); the native pick is VAR_STARTER_MON.
      - ball group: two or more objects in one map, each giving one different Pokemon (givemon / expansion createmon)
        at the same level or one different fossil, where one object's script hides another (setflag of its flag,
        removeobject of its local id) or the objects share a hide flag.
      - menu group: one object whose script gives two or more different Pokemon at the same level behind a multichoice.
    The native give command of every member is wrapped so the member is marked taken only when the game gave it.
  * Battled legendaries return after the Champion: the hide flags of the objects whose script starts a wild battle
    with a legendary (setwildbattle species, or special StartRegiBattle / BattleSetup_StartLegendaryBattle /
    StartGroudonKyogreBattle) read as clear once FLAG_SYS_GAME_CLEAR is set.
Both are done through one FlagGet wrapper (no save data is changed: a hide flag only reads as clear while the rule
holds) and per-object script wrappers at the event's first command."""
import collections
import re
import struct

import emlib as E
import g3text

GBA = 0x08000000
LEGENDS = set("""ARTICUNO ZAPDOS MOLTRES MEWTWO MEW RAIKOU ENTEI SUICUNE LUGIA HOOH CELEBI REGIROCK REGICE REGISTEEL
LATIAS LATIOS KYOGRE GROUDON RAYQUAZA JIRACHI DEOXYS UXIE MESPRIT AZELF DIALGA PALKIA HEATRAN REGIGIGAS GIRATINA
CRESSELIA PHIONE MANAPHY DARKRAI SHAYMIN ARCEUS VICTINI COBALION TERRAKION VIRIZION TORNADUS THUNDURUS RESHIRAM ZEKROM
LANDORUS KYUREM KELDEO MELOETTA GENESECT XERNEAS YVELTAL ZYGARDE DIANCIE HOOPA VOLCANION TYPENULL SILVALLY TAPUKOKO
TAPULELE TAPUBULU TAPUFINI COSMOG SOLGALEO LUNALA NIHILEGO BUZZWOLE PHEROMOSA XURKITREE CELESTEELA KARTANA GUZZLORD
NECROZMA MAGEARNA MARSHADOW POIPOLE NAGANADEL STAKATAKA BLACEPHALON ZERAORA MELTAN MELMETAL ZACIAN ZAMAZENTA
ETERNATUS KUBFU URSHIFU ZARUDE REGIELEKI REGIDRAGO GLASTRIER SPECTRIER CALYREX""".split())
STRV1 = b"\xfd\x02"


def text(s):
    out = b""
    for part in re.split(r"(\{V1\})", s):
        out += STRV1 if part == "{V1}" else g3text.enc(part, term=False)
    return out + b"\xff"


def plan(hd, ids, hk_need):
    """Everything PIECES needs from the hack: groups, legend flags, free flags. hk_need(name) -> address."""
    rom = hd.rom
    E.setup(hd.key)
    E.setup_rom(rom)
    mp = E.maps(hd)
    spn = {v: n for n, v in ids.sp.items()}
    itn = {v: n for n, v in ids.it.items()}
    spc = E.special_ids(hd, ["ChooseStarter", "BattleSetup_StartLegendaryBattle", "StartGroudonKyogreBattle",
                             "StartRegiBattle"])
    legend_specials = {spc[n] for n in ("BattleSetup_StartLegendaryBattle", "StartGroudonKyogreBattle",
                                        "StartRegiBattle") if n in spc}
    # every jump target of every map script: a displaced entry must not hold one past its first byte
    targets = set()
    flag_uses = collections.Counter()
    per_map = collections.defaultdict(list)
    for g, n, kind, e, s in E.every_script(rom, mp):
        targets.add(s)
        cmds = E.disasm(rom, s, limit=400)
        for o, op, b in cmds:
            if not b:
                continue
            if op in E.L.JUMPS:
                p = struct.unpack_from("<I", b, E.L.JUMPS[op])[0]
                targets.add(p - GBA)
            if op in (0x29, 0x2A, 0x2B):
                flag_uses[E.u16(b, 1)] += 1
        if kind == "objects":
            flag_uses[e["flag"]] += 1
        per_map[(g, n)].append((kind, e, s, cmds))
    groups, legends, notes = [], [], []
    for (g, n), evs in per_map.items():
        objs = []
        for kind, e, s, cmds in evs:
            gives, items, hides, removes, multi, starter, legend = [], [], set(), set(), False, None, None
            gates, plain_wild, takes_item = set(), False, False
            for i, (o, op, b) in enumerate(cmds):
                if not b:
                    continue
                gm = E.givemon_of(rom, o, op, b)
                if gm and gm[0] < 0x4000:
                    gives.append({"off": o, "len": len(b), "species": gm[0], "level": gm[1], "kind": gm[2]})
                if op == 0x1A and E.u16(b, 1) == 0x8000 and "FOSSIL" in str(itn.get(E.u16(b, 3), "")) and \
                        i + 2 < len(cmds) and cmds[i + 1][1] == 0x1A and cmds[i + 2][1] == 0x09 and cmds[i + 2][2] and \
                        cmds[i + 2][2][1] == 0:
                    items.append({"off": o, "len": 12, "item": E.u16(b, 3)})
                if op == 0x29:
                    hides.add(E.u16(b, 1))
                if op == 0x21:
                    gates.add(("var", E.u16(b, 1)))
                if op == 0x2B:
                    gates.add(("flag", E.u16(b, 1)))
                if op == 0x53:
                    removes.add(E.u16(b, 1))
                if op in (0x6F, 0x70, 0x71):
                    multi = True
                if op in (0x45, 0x47):
                    takes_item = True   # removeitem / checkitem: a trade or a fossil revival, not a free choice
                if op == 0x25 and E.u16(b, 1) == spc.get("ChooseStarter"):
                    starter = o
                if op == 0x25 and E.u16(b, 1) in legend_specials:
                    legend = legend or "special %d" % E.u16(b, 1)
                if op == 0xB6 and spn.get(E.u16(b, 1), "") in LEGENDS:
                    legend = "setwildbattle %s" % spn[E.u16(b, 1)]
                elif op == 0xB6:
                    plain_wild = True
            if legend and legend.startswith("special") and plain_wild:
                legend = None   # the battle special with a non-legendary species (Kecleon, Sudowoodo-like statics)
            if kind == "objects" and legend and e["flag"] >= 0x20:
                legends.append({"map": [g, n], "localId": e["localId"], "flag": e["flag"], "why": legend})
            if kind == "objects" and starter is not None:
                groups.append({"kind": "starter-bag", "map": [g, n], "objects": [{"e": e, "s": s}], "site": starter})
                continue
            if kind == "objects":
                objs.append({"e": e, "s": s, "gives": gives, "items": items, "hides": hides, "removes": removes,
                             "multi": multi, "takes_item": takes_item, "gates": gates - {("var", 0x800D), ("var", 0x8004), ("var", 0x8005)}})
        # menu groups: one object, several different species at one level (a choice menu or a yes/no per Pokemon)
        for ob in objs:
            byl = collections.defaultdict(dict)
            for gv in ob["gives"]:
                byl[gv["level"]].setdefault(gv["species"], gv)
            for lvl, d in byl.items():
                if len(d) >= 2 and not ob["takes_item"]:
                    groups.append({"kind": "menu", "map": [g, n], "objects": [ob],
                                   "members": [{"species": sp, "level": lvl, "give": [x for x in ob["gives"]
                                                if x["species"] == sp and x["level"] == lvl]} for sp in d]})
        # ball groups and fossil pairs: single-gift objects that hide one another or share a hide flag
        single = [ob for ob in objs if len({(x["species"], x["level"]) for x in ob["gives"]}) == 1 and not ob["items"]]
        fossil = [ob for ob in objs if len({x["item"] for x in ob["items"]}) == 1 and not ob["gives"]]
        for pool, what in ((single, "ball"), (fossil, "fossil")):
            if len(pool) < 2:
                continue
            linked = set()
            for a in pool:
                for b2 in pool:
                    if a is b2:
                        continue
                    if (b2["e"]["flag"] and b2["e"]["flag"] in a["hides"]) or b2["e"]["localId"] in a["removes"] or \
                            (a["e"]["flag"] and a["e"]["flag"] == b2["e"]["flag"]) or \
                            (what == "ball" and a["gates"] & b2["gates"] and len(pool) <= 4):
                        linked |= {id(a), id(b2)}
            mem = [ob for ob in pool if id(ob) in linked]
            key = (lambda ob: (ob["gives"][0]["species"], ob["gives"][0]["level"])) if what == "ball" else \
                (lambda ob: ob["items"][0]["item"])
            if len(mem) >= 2 and len({key(ob) for ob in mem}) == len(mem):
                if what == "ball" and len({ob["gives"][0]["level"] for ob in mem}) != 1:
                    continue
                groups.append({"kind": what, "map": [g, n], "objects": mem})
    # free flags: the reference's longest FLAG_UNUSED_ run with no use in the hack
    un = sorted(v for k, v in hd.c["flags"].items() if k.startswith("FLAG_UNUSED_") and 0x20 <= v < 0x900)
    runs, cur = [], []
    for v in un:
        if cur and v == cur[-1] + 1:
            cur.append(v)
        else:
            if cur:
                runs.append(cur)
            cur = [v]
    runs.append(cur)
    free = [v for r in sorted(runs, key=len, reverse=True) for v in r if not flag_uses[v] and
            not any(m.start() >= 1 and rom[m.start() - 1] in (0x29, 0x2A, 0x2B)
                    for m in re.finditer(re.escape(struct.pack("<H", v)), rom[:0x1000000]))]
    return {"groups": groups, "legends": legends, "targets": targets, "free_flags": free, "spn": spn, "itn": itn,
            "spc": spc, "notes": notes}


def entry_site(rom, s, targets):
    """the event's first commands, at least 5 bytes, none of them a jump target past the first byte."""
    n, o = 0, s
    while n < 5:
        ln = E.L.cmd_len(rom, o)
        if not ln:
            return None
        o += ln
        n += ln
    if any(t in targets for t in range(s + 1, s + n)):
        return None
    return n
