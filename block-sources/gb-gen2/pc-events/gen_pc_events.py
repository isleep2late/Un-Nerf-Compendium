#!/usr/bin/env python3
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EVENTS = os.environ.get("UE1_EVENTS", "/home/gyarados/AI/is2l-cloud/results-logs/v105/events")
SPOT = {"IndigoPlateauPokecenter1F": (9, 10)}
DEFAULT_SPOT = (6, 4)
SLOTS = 18
ALIAS = {"FEINTATTACK": "FAINTATTACK", "VISEGRIP": "VICEGRIP", "PSYCHIC": "PSYCHICM"}


def move_ids(tree):
    ids = {}
    n = 0
    for line in open(os.path.join(tree, "constants/move_constants.asm")):
        m = re.match(r"\s*const (\w+)", line)
        if m:
            if m.group(1) == "NO_MOVE":
                n = 0
            ids[m.group(1).replace("_", "")] = n
            n += 1
            if m.group(1) == "BEAT_UP":
                break
    return ids


def selection(game):
    pk = {r["index"]: r for r in csv.DictReader(open(os.path.join(EVENTS, "pkhex-gen2.tsv")), delimiter="\t")}
    out = []
    for r in csv.DictReader(open(os.path.join(EVENTS, "events-%s.tsv" % game)), delimiter="\t"):
        if r["counts_as_confirmed"] != "yes" or r["pkhex_legal"] != "yes":
            continue
        if "INT" not in r["languages"] or r["regions"].startswith("single"):
            continue
        p = pk[r["pkhex_ref"].split(";")[0].split("#")[1]]
        if p["language"] != "International":
            continue
        if game == "gold-silver" and p["game_version"] == "C" and p["species"] == "Celebi":
            continue
        out.append((r, p))
    return out


def entries(game, tree):
    mids = move_ids(tree)
    rows = []
    for r, p in selection(game):
        moves = []
        for name in p["moves"].split(" / "):
            k = re.sub(r"[^A-Z0-9]", "", name.upper())
            k = ALIAS.get(k, k)
            if k not in mids:
                raise SystemExit("unknown move %r in %s" % (name, r["event_key"]))
            moves.append(mids[k])
        moves += [0] * (4 - len(moves))
        egg = p["egg"] == "True"
        extra = dict(kv.split("=") for kv in p["version_detail"].split("; "))
        cur = int(extra.get("current_level", "0"))
        level = 5 if egg else (cur or int(p["level"]))
        flags = (1 if egg else 0) | (2 if p["shiny"] == "Always" else 0)
        met = 0 if egg else int(p["level"])
        loc = int(extra.get("location", "0"))
        rows.append((r["event_key"], p["index"], int(p["species_id"]), level, flags, met, loc, moves, int(extra.get("egg_cycles", "0"))))
    if len(rows) > SLOTS * 8:
        raise SystemExit("too many events for %d bytes" % SLOTS)
    return rows


ASM = r"""SECTION "UNC PC Events", ROMX[$4000], BANK[$79]

DEF UNC_PCEV_COUNT EQU {count}
DEF UNC_PCEV_SIZE EQU 9

UNCPCEventScript::
	faceplayer
	opentext
	callasm UNCPCEvent_Give
	ifequal 1, .full
	ifequal 2, .mon
	ifequal 3, .egg
	ifequal 4, .visited
	writetext UNCPCEventNoneText
	waitbutton
	closetext
	end

.visited
	writetext UNCPCEventVisitedText
	waitbutton
	closetext
	end

.full
	writetext UNCPCEventFullText
	waitbutton
	closetext
	end

.mon
	writetext UNCPCEventHelloText
	promptbutton
	writetext UNCPCEventGotMonText
	playsound SFX_CAUGHT_MON
	waitsfx
	promptbutton
	writetext UNCPCEventByeText
	waitbutton
	closetext
	end

.egg
	writetext UNCPCEventHelloText
	promptbutton
	writetext UNCPCEventGotEggText
	playsound SFX_GET_EGG
	waitsfx
	promptbutton
	writetext UNCPCEventByeText
	waitbutton
	closetext
	end

UNCPCEventNewMapScript::
	callasm UNCPCEvent_NewVisit
	endcallback

UNCPCEventResetScript::
	callasm UNCPCEvent_NewVisit
	end

UNCPCEvent_NewVisit:
	xor a
	ld [wUNCPCEventVisitDone], a
	ret

UNCPCEvent_BitPtr:
	ld c, a
	srl a
	srl a
	srl a
	ld e, a
	ld d, 0
	ld hl, wUNCPCEventGiven
	add hl, de
	ld a, c
	and 7
	inc a
	ld b, a
	ld a, $80
.shift
	rlca
	dec b
	jr nz, .shift
	ret

UNCPCEvent_IsGiven:
	call UNCPCEvent_BitPtr
	and [hl]
	ret

UNCPCEvent_Give:
	ld a, [wUNCPCEventVisitDone]
	and a
	jr z, .fresh
	ld a, 4
	ld [wScriptVar], a
	ret

.fresh
	ld c, 0
	ld a, 0
.count
	push af
	push bc
	call UNCPCEvent_IsGiven
	pop bc
	jr nz, .counted
	inc c
.counted
	pop af
	inc a
	cp UNC_PCEV_COUNT
	jr c, .count
	ld a, c
	and a
	jr nz, .some
	ld [wScriptVar], a
	ret

.some
	ld a, [wPartyCount]
	cp PARTY_LENGTH
	jr c, .room
	ld a, 1
	ld [wScriptVar], a
	ret

.room
	ld b, c
	call Random
.mod
	cp b
	jr c, .picked
	sub b
	jr .mod

.picked
	ld c, a
	ld a, 0
.find
	push af
	push bc
	call UNCPCEvent_IsGiven
	pop bc
	jr nz, .skip
	ld a, c
	and a
	jr z, .found
	dec c
.skip
	pop af
	inc a
	jr .find

.found
	pop af
	ld [wUNCPCEventIndex], a
	ld l, a
	ld h, 0
	ld d, h
	ld e, l
	add hl, hl
	add hl, hl
	add hl, hl
	add hl, de
	ld de, UNCPCEventTable
	add hl, de
	ld de, wUNCPCEventEntry
	ld bc, UNC_PCEV_SIZE
	call CopyBytes

	xor a
	ld [wMonType], a
	ld a, [wUNCPCEventEntry]
	ld [wCurPartySpecies], a
	ld a, [wUNCPCEventEntry + 1]
	ld [wCurPartyLevel], a
	ld a, [wUNCPCEventEntry + 2]
	bit 0, a
	jr z, .notegg
	predef GiveEgg
	jr .added

.notegg
	predef TryAddMonToParty

.added
	ld a, [wPartyCount]
	dec a
	ld hl, wPartyMonOTs
	call SkipNames
	ld d, h
	ld e, l
	ld hl, UNCPCEventOT
	ld bc, NAME_LENGTH
	call CopyBytes

	ld a, [wPartyCount]
	dec a
	ld hl, wPartyMon1
	call GetPartyLocation
	push hl

	ld bc, MON_MOVES
	add hl, bc
	ld d, h
	ld e, l
	ld hl, wUNCPCEventEntry + 5
	ld bc, NUM_MOVES
	call CopyBytes

	pop hl
	push hl
	ld bc, MON_OT_ID
	add hl, bc
	call Random
	ld [hli], a
	call Random
	ld [hl], a

	pop hl
	push hl
	ld a, [wUNCPCEventEntry + 2]
	bit 1, a
	jr z, .dvs_done
	ld bc, MON_DVS
	add hl, bc
	ld a, $aa
	ld [hli], a
	ld [hl], a
.dvs_done

	pop hl
	push hl
	ld bc, MON_PP
	add hl, bc
	ld d, h
	ld e, l
	pop hl
	push hl
	ld bc, MON_MOVES
	add hl, bc
	predef FillPP

	pop hl
	push hl
	ld bc, MON_HAPPINESS
	add hl, bc
	ld a, [wUNCPCEventEntry + 2]
	bit 0, a
	jr z, .caught
	ld a, [wUNCPCEventEntry + 3]
	ld [hli], a
	xor a
	ld [hli], a
	ld [hli], a
	ld [hl], a
	pop hl
	ld a, 3
	jr .finish

.caught
	inc hl
	inc hl
{caught}
	pop hl
	push hl
	ld a, [wCurPartySpecies]
	ld [wCurSpecies], a
	call GetBaseData
	pop hl
	push hl
	ld bc, MON_MAXHP
	add hl, bc
	ld d, h
	ld e, l
	pop hl
	push hl
	ld bc, MON_STAT_EXP - 1
	add hl, bc
	ld b, FALSE
	predef CalcMonStats
	pop hl
	ld bc, MON_MAXHP
	add hl, bc
	ld a, [hli]
	ld b, a
	ld a, [hl]
	ld c, a
	ld de, MON_HP - MON_MAXHP - 1
	add hl, de
	ld a, b
	ld [hli], a
	ld [hl], c
	ld a, 2

.finish
	push af
	ld a, 1
	ld [wUNCPCEventVisitDone], a
	ld a, [wUNCPCEventIndex]
	call UNCPCEvent_BitPtr
	or [hl]
	ld [hl], a
	ld a, [wCurPartySpecies]
	ld [wNamedObjectIndex], a
	call GetPokemonName
	ld hl, wStringBuffer1
	ld de, wStringBuffer3
	ld bc, MON_NAME_LENGTH
	call CopyBytes
	pop af
	ld [wScriptVar], a
	ret

UNCPCEventOT:
	db "PCNYa@@@@@@"

UNCPCEventHelloText:
	text "Special delivery!"
	line "A gift from the"
	cont "#MON CENTER"
	cont "in NEW YORK!"
	done

UNCPCEventGotMonText:
	text "<PLAYER> received"
	line "@"
	text_ram wStringBuffer3
	text "!"
	done

UNCPCEventGotEggText:
	text "<PLAYER> received"
	line "an EGG of"
	cont "@"
	text_ram wStringBuffer3
	text "!"
	done

UNCPCEventByeText:
	text "I'll have another"
	line "one next time!"
	done

UNCPCEventFullText:
	text "I have a gift from"
	line "the #MON CENTER"
	cont "in NEW YORK, but"
	cont "your party is"
	cont "full. Come back!"
	done

UNCPCEventVisitedText:
	text "That's all I have"
	line "for this visit."
	cont "Come again!"
	done

UNCPCEventNoneText:
	text "You have every"
	line "gift I carry!"
	cont "Thanks a lot!"
	done

UNCPCEventTable:
{table}
"""

CAUGHT_CRYSTAL = """	ld a, [wUNCPCEventEntry + 3]
	ld [hli], a
	ld a, [wUNCPCEventEntry + 4]
	ld [hl], a
"""
CAUGHT_GOLD = """	xor a
	ld [hli], a
	ld [hl], a
"""


def write_asm(game, tree):
    rows = entries(game, tree)
    crystal = os.path.basename(tree.rstrip("/")) == "pokecrystal"
    t = []
    for key, idx, sp, lv, fl, met, loc, mv, cyc in rows:
        third = cyc if fl & 1 else met
        t.append("\tdb %d, %d, %d, %d, %d, %d, %d, %d, %d" % (sp, lv, fl, third, loc, mv[0], mv[1], mv[2], mv[3]))
    body = ASM.format(count=len(rows), caught=CAUGHT_CRYSTAL if crystal else CAUGHT_GOLD, table="\n".join(t))
    os.makedirs(os.path.join(tree, "engine/unc"), exist_ok=True)
    open(os.path.join(tree, "engine/unc/pc_events.asm"), "w").write(body)
    with open(os.path.join(tree, "engine/unc/pc_events.tsv"), "w") as f:
        f.write("slot\tevent_key\tpkhex_ref\tspecies_id\tlevel\tflags\tmet_level\tlocation\tmoves\tegg_cycles\n")
        for i, (key, idx, sp, lv, fl, met, loc, mv, cyc) in enumerate(rows):
            f.write("%d\t%s\tevent2.pkl#%s\t%d\t%d\t%d\t%d\t%d\t%s\t%d\n" % (i, key, idx, sp, lv, fl, met, loc, ",".join(map(str, mv)), cyc))
    return rows


def sub_once(path, old, new):
    s = open(path).read()
    if new in s:
        return
    if s.count(old) != 1:
        raise SystemExit("%s: anchor found %d times: %r" % (path, s.count(old), old))
    open(path, "w").write(s.replace(old, new))


def hook(tree):
    crystal = os.path.basename(tree.rstrip("/")) == "pokecrystal"
    inc = os.path.join(tree, "includes.asm")
    s = open(inc).read()
    if "UNC_PCEVENTS" not in s:
        s = s.replace("DEF UNC_REMATCH EQU 1\n", "DEF UNC_REMATCH EQU 1\nDEF UNC_PCEVENTS EQU 1\n", 1)
        if "UNC_PCEVENTS" not in s:
            raise SystemExit("includes.asm anchor")
        open(inc, "w").write(s)
    sub_once(os.path.join(tree, "main.asm"), 'IF DEF(UNC_REMATCH)\nINCLUDE "engine/unc/rematch.asm"\nENDC\n',
             'IF DEF(UNC_REMATCH)\nINCLUDE "engine/unc/rematch.asm"\nENDC\nIF DEF(UNC_PCEVENTS)\nINCLUDE "engine/unc/pc_events.asm"\nENDC\n')
    w = os.path.join(tree, "ram/wram.asm")
    old = "wUNCRematchBuffer:: ds PARTY_LENGTH * 7 + 1\n"
    s = open(w).read()
    if "wUNCPCEventGiven" not in s:
        i = s.index(old) + len(old)
        j = s.index("\n", i)
        pad = s[i:j]
        m = re.match(r"\tds (\d+) - 32 - 4 - 3 - \(PARTY_LENGTH \* 7 \+ 1\)$", pad)
        if not m:
            raise SystemExit("wram pad line: %r" % pad)
        s = s[:i] + "wUNCPCEventGiven:: ds %d\n" % SLOTS + pad + " - %d" % SLOTS + s[j:]
        open(w, "w").write(s)
    maps = sorted(f for f in os.listdir(os.path.join(tree, "maps")) if f.endswith("Pokecenter1F.asm"))
    for f in maps:
        name = f[:-4]
        p = os.path.join(tree, "maps", f)
        s = open(p).read()
        if "UNCPCEventStub" in s:
            continue
        x, y = SPOT.get(name, DEFAULT_SPOT)
        objs = [m for m in re.finditer(r"^\tobject_event .*\n", s, re.M)]
        last = objs[-1]
        line = "IF DEF(UNC_PCEVENTS)\n\tobject_event %2d, %2d, SPRITE_SCIENTIST, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, PAL_NPC_BLUE, OBJECTTYPE_SCRIPT, 0, %sUNCPCEventStub, -1\nENDC\n" % (x, y, name)
        s = s[:last.end()] + line + s[last.end():]
        ms = re.search(r"^%s_MapScripts:\n" % name, s, re.M)
        stub = "IF DEF(UNC_PCEVENTS)\n%sUNCPCEventStub:\n\tfarsjump UNCPCEventScript\n" % name
        cb = re.search(r"^\tcallback MAPCALLBACK_NEWMAP, (\w+)\n", s, re.M)
        if cb:
            lab = re.search(r"^%s:\n" % cb.group(1), s, re.M)
            s = s[:lab.end()] + "IF DEF(UNC_PCEVENTS)\n\tfarscall UNCPCEventResetScript\nENDC\n" + s[lab.end():]
        else:
            dc = re.search(r"^\tdef_callbacks\n", s, re.M)
            s = s[:dc.end()] + "IF DEF(UNC_PCEVENTS)\n\tcallback MAPCALLBACK_NEWMAP, %sUNCPCEventNewMap\nENDC\n" % name + s[dc.end():]
            stub += "\n%sUNCPCEventNewMap:\n\tfarsjump UNCPCEventNewMapScript\n" % name
        stub += "ENDC\n\n"
        ms = re.search(r"^%s_MapScripts:\n" % name, s, re.M)
        s = s[:ms.start()] + stub + s[ms.start():]
        open(p, "w").write(s)
    return maps


def wram_extra(tree):
    w = os.path.join(tree, "ram/wram.asm")
    s = open(w).read()
    if "wUNCPCEventEntry" in s:
        return
    if os.path.basename(tree.rstrip("/")) == "pokecrystal":
        s += '\nIF DEF(UNC_PCEVENTS)\nSECTION "UNC PC Events WRAM", WRAMX, BANK[1]\nwUNCPCEventIndex:: db\nwUNCPCEventVisitDone:: db\nwUNCPCEventEntry:: ds 9\nENDC\n'
    else:
        a = "wUNCPCEventGiven:: ds %d\n" % SLOTS
        i = s.index(a) + len(a)
        j = s.index("\n", i)
        s = s[:i] + "wUNCPCEventIndex:: db\nwUNCPCEventVisitDone:: db\nwUNCPCEventEntry:: ds 9\n" + s[i:j] + " - 11" + s[j:]
    open(w, "w").write(s)


if __name__ == "__main__":
    tree, game = sys.argv[1], sys.argv[2]
    rows = write_asm(game, tree)
    maps = hook(tree)
    wram_extra(tree)
    print("events", len(rows), "maps", len(maps))
