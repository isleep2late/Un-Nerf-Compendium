#!/usr/bin/env python3
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen67_defs as D

WORK = os.path.dirname(HERE)
OUT = os.path.join(WORK, "out-q7", "gen67-reset-table.json")
MANIFEST = os.path.join(WORK, "out-q7", "manifest.json")

SAVE = {
    "xy": dict(pkhexSave="SAV6XY", eventWorkBlock=dict(index=19, offset="0x14A00", size="0x504"),
               works=dict(count=0x178, offset=0), flags=dict(count=0xD00, offset="0x2F0"),
               mysteryGiftBlock=dict(index=41, offset="0x1BC00", size="0x1A90"),
               source="PKHeX.Core/Saves/Access/SaveBlockAccessor6XY.cs; Saves/Substructures/Gen6/EventWork6.cs"),
    "oras": dict(pkhexSave="SAV6AO", eventWorkBlock=dict(index=19, offset="0x14A00", size="0x504"),
                 works=dict(count=0x178, offset=0), flags=dict(count=0xD00, offset="0x2F0"),
                 mysteryGiftBlock=dict(index=41, offset="0x1CC00", size="0x1A90"),
                 source="PKHeX.Core/Saves/Access/SaveBlockAccessor6AO.cs; Saves/Substructures/Gen6/EventWork6.cs"),
    "sm": dict(pkhexSave="SAV7SM", eventWorkBlock=dict(index=5, offset="0x1C00", size="0xE00"),
               works=dict(count=1000, offset=0), flags=dict(count=4000, offset="0x7D0"),
               mysteryGiftBlock=dict(index=27, offset="0x65C00", size="0x3F50"),
               source="PKHeX.Core/Saves/Access/SaveBlockAccessor7SM.cs; Saves/Substructures/Gen7/EventWork7.cs"),
    "usum": dict(pkhexSave="SAV7USUM", eventWorkBlock=dict(index=5, offset="0x1E00", size="0xE00"),
                 works=dict(count=1000, offset=0), flags=dict(count=4960, offset="0x7D0"),
                 mysteryGiftBlock=dict(index=27, offset="0x66200", size="0x3F50"),
                 source="PKHeX.Core/Saves/Access/SaveBlockAccessor7USUM.cs; Saves/Substructures/Gen7/EventWork7.cs"),
}

CHAMP_NAME = {"xy": "Entered Hall of Fame/Zygarde Chamber Accessible", "oras": "Entered Hall of Fame",
              "sm": "Is Alolan Champion/Can Receive Gift Magearna", "usum": "Is Alolan Champion/Can Receive Gift Magearna"}

EXTRA = {
    "xy": [
        dict(kind="roamer", name="Legendary bird (Articuno/Zapdos/Moltres by starter), roams then Sea Spirit's Den",
             target="Encount6 block 31 (0x17E00) + 0x1C, Roamer6: status byte +7 high nibble", notMet=1,
             notMetMeaning="Roamer6State.Roaming (1); Stationary is 2; Captured is 4", category="legendary",
             versions="XY", risk="medium", defaultOn=True, inGamePatch=False,
             source="PKHeX.Core/Saves/Substructures/Gen6/Encount6.cs Roamer6, Roamer6State; WinForms SAV_Roamer6.cs",
             note="Species is set by the game after the League; leave Species as is. Also reset TimesEncountered (+0x24, u32) to 0. The other two birds: write their species (144/145/146) into Species; PKHaX legality accepts all three at Sea Spirit's Den (Encounters6XY.cs). Emulator test needed."),
        dict(kind="work", id=204, name="Route 12 Breeder (Lapras gift)", notMet=1, notMetMeaning="Has Lapras Gift",
             category="gift", versions="XY", risk="low", defaultOn=True, inGamePatch=True,
             source="const_xy_en.txt 0204"),
        dict(kind="flag", id=319, name="Claimed Kanto Starter from Sycamore", notMet=0, category="gift",
             versions="XY", risk="medium", defaultOn=False, inGamePatch=False, source="flags_xy_en.txt 0319",
             note="Pair with work 0059 = 0 (Not Chosen). Test whether Sycamore's choice scene replays."),
        dict(kind="work", id=59, name="Kanto Starter choice", notMet=0, notMetMeaning="Not Chosen", category="gift",
             versions="XY", risk="medium", defaultOn=False, inGamePatch=False, source="const_xy_en.txt 0059"),
        dict(kind="flag", id=185, name="Traded for Bisharp in Snowbelle City", notMet=0, category="trade", versions="XY", risk="low", defaultOn=False, inGamePatch=False, source="flags_xy_en.txt"),
        dict(kind="flag", id=190, name="Traded with Shauna", notMet=0, category="trade", versions="XY", risk="low", defaultOn=False, inGamePatch=False, source="flags_xy_en.txt"),
        dict(kind="flag", id=191, name="Traded for Steelix in Cyllage City", notMet=0, category="trade", versions="XY", risk="low", defaultOn=False, inGamePatch=False, source="flags_xy_en.txt"),
        dict(kind="flag", id=320, name="Traded with Diantha", notMet=0, category="trade", versions="XY", risk="low", defaultOn=False, inGamePatch=False, source="flags_xy_en.txt"),
        dict(kind="flag", id=426, name="Traded for Farfetch'd in Santalune City", notMet=0, category="trade", versions="XY", risk="low", defaultOn=False, inGamePatch=False, source="flags_xy_en.txt"),
        dict(kind="work", id=174, name="Hiker (Kalos Hotels) Magikarp trade", notMet=3, notMetMeaning="Asks to Trade", category="trade", versions="XY", risk="low", defaultOn=False, inGamePatch=False, source="const_xy_en.txt 0174"),
        dict(kind="work", id=177, name="Maid (Kalos Hotels) Eevee trade", notMet=3, notMetMeaning="Asks to Trade", category="trade", versions="XY", risk="low", defaultOn=False, inGamePatch=False, source="const_xy_en.txt 0177"),
    ],
    "oras": [
        dict(kind="work", id=247, name="Regional Starters (Birch)", notMet=0, notMetMeaning="Johto Starter Pending",
             category="gift", versions="ORAS", risk="medium", defaultOn=True, inGamePatch=False,
             source="const_oras_en.txt 0247", note="Clear flags 0310/0349/0311 and works 0074-0076 with it."),
        dict(kind="flag", id=310, name="Received Johto Starter", notMet=0, category="gift", versions="ORAS", risk="medium", defaultOn=True, inGamePatch=False, source="flags_oras_en.txt"),
        dict(kind="flag", id=349, name="Received Sinnoh Starter", notMet=0, category="gift", versions="ORAS", risk="medium", defaultOn=True, inGamePatch=False, source="flags_oras_en.txt"),
        dict(kind="flag", id=311, name="Received Unova Starter", notMet=0, category="gift", versions="ORAS", risk="medium", defaultOn=True, inGamePatch=False, source="flags_oras_en.txt"),
        dict(kind="work", id=74, name="Johto Starter choice", notMet=0, notMetMeaning="Not Chosen", category="gift", versions="ORAS", risk="medium", defaultOn=True, inGamePatch=False, source="const_oras_en.txt"),
        dict(kind="work", id=75, name="Sinnoh Starter choice", notMet=0, notMetMeaning="Not Chosen", category="gift", versions="ORAS", risk="medium", defaultOn=True, inGamePatch=False, source="const_oras_en.txt"),
        dict(kind="work", id=76, name="Unova Starter choice", notMet=0, notMetMeaning="Not Chosen", category="gift", versions="ORAS", risk="medium", defaultOn=True, inGamePatch=False, source="const_oras_en.txt"),
        dict(kind="work", id=217, name="Cosplay Pikachu Status", notMet=1, notMetMeaning="Gift Pending", category="gift", versions="ORAS", risk="medium", defaultOn=True, inGamePatch=False, source="const_oras_en.txt 0217",
             note="Value 1 makes the Contest Hall gift pending again; 0 would need another contest entry."),
        dict(kind="flag", id=298, name="Received Diancite (Diancie Event)", notMet=0, category="event", versions="ORAS", risk="medium", defaultOn=True, inGamePatch=False, source="flags_oras_en.txt 0298",
             note="The scene fires with an event Diancie in the party (deliver it by WC6 card). Diancite is a key-like item: the game adds it; check the bag does not already hold one."),
        dict(kind="flag", id=308, name="Received Prison Bottle (Hoopa Event)", notMet=0, category="event", versions="ORAS", risk="medium", defaultOn=True, inGamePatch=False, source="flags_oras_en.txt 0308",
             note="The scene fires with an event Hoopa in the party (deliver it by WC6 card)."),
        dict(kind="flag", id=3010, name="Received Eon Ticket", notMet=0, category="event", versions="ORAS", risk="medium", defaultOn=True, inGamePatch=True, source="flags_oras_en.txt 3010",
             note="Clear so the Eon Ticket event can run again. The ticket itself comes from WC6 card 2048 (item 726) through Gen67CardWriter, which must also write the Sango magic (see the events section). The game patch reads 3010 as set after the Champion (variant 'all' only)."),
        dict(kind="flag", id=3011, name="Eon Ticket Event Completed", notMet=0, category="event", versions="ORAS", risk="medium", defaultOn=True, inGamePatch=False, source="flags_oras_en.txt 3011"),
        dict(kind="flag", id=166, name="In-Game Trade Slakoth for Makuhita (Rustboro City)", notMet=0, category="trade", versions="ORAS", risk="low", defaultOn=False, inGamePatch=False, source="flags_oras_en.txt"),
        dict(kind="flag", id=167, name="In-Game Trade Spinda for Skitty (Fortree City)", notMet=0, category="trade", versions="ORAS", risk="low", defaultOn=False, inGamePatch=False, source="flags_oras_en.txt"),
        dict(kind="flag", id=168, name="In-Game Trade Bellossom for Corsola (Pacifidlog Town)", notMet=0, category="trade", versions="ORAS", risk="low", defaultOn=False, inGamePatch=False, source="flags_oras_en.txt"),
    ],
    "sm": [
        dict(kind="qr", name="Magearna QR constant", target="QRReaderSaveData block 35 (0x6B800) + 0x168, u64",
             notMet="0xCBE05F18356504AC", notMetMeaning="value written when flag 3100 is set; 0 otherwise",
             category="event", versions="SM", risk="medium", defaultOn=True, inGamePatch=True,
             source="PKHeX.Core/Saves/SAV7SM.cs UpdateQrConstants, MagearnaConst; game check: out-q7/manifest.json qr_checks",
             note="Write after clearing 3487 so the Hau'oli Antique Shop gives Magearna again. Or deliver Magearna by WC7 card. The post-game code patch (build q2 and later) makes the game's own constant check return true, so on a patched game this row is only a fallback. The game's check reads the object at +0x170, which is save block +0x168 (the runtime object has an 8-byte header)."),
        dict(kind="zygardeCells", name="Zygarde cells (95 in SM)", target="EventWork7 cell works from index 198, counters 161/169",
             notMet="cell work values per PKHaX EventWork7.SetZygardeCell", category="legendary", versions="SM", risk="medium", defaultOn=False, inGamePatch=False,
             source="PKHeX.Core/Saves/Substructures/Gen7/EventWork7.cs ZygardeCellCount, SetZygardeCell",
             note="Re-arm collected cells so another Zygarde can be assembled; the cells are 95 map objects. Off by default."),
        dict(kind="flag", id=168, name="Traded for Machop on Route 2", notMet=0, category="trade", versions="SM", risk="low", defaultOn=False, inGamePatch=False, source="flags_sm_en.txt"),
        dict(kind="flag", id=169, name="Traded for Bounsweet on Route 5", notMet=0, category="trade", versions="SM", risk="low", defaultOn=False, inGamePatch=False, source="flags_sm_en.txt"),
        dict(kind="flag", id=170, name="Traded for Poliwhirl in Konikoni City", notMet=0, category="trade", versions="SM", risk="low", defaultOn=False, inGamePatch=False, source="flags_sm_en.txt"),
        dict(kind="flag", id=171, name="Traded for Happiny in Malie City", notMet=0, category="trade", versions="SM", risk="low", defaultOn=False, inGamePatch=False, source="flags_sm_en.txt"),
        dict(kind="flag", id=172, name="Traded for Graveler in Tapu Village", notMet=0, category="trade", versions="SM", risk="low", defaultOn=False, inGamePatch=False, source="flags_sm_en.txt"),
        dict(kind="flag", id=173, name="Traded for Steenee in Seafolk Village", notMet=0, category="trade", versions="SM", risk="low", defaultOn=False, inGamePatch=False, source="flags_sm_en.txt"),
        dict(kind="flag", id=174, name="Traded for Talonflame on Poni Gauntlet", notMet=0, category="trade", versions="SM", risk="low", defaultOn=False, inGamePatch=False, source="flags_sm_en.txt"),
    ],
    "usum": [
        dict(kind="qr", name="Magearna QR constant", target="QRReaderSaveData block 35 (0x6BE00) + 0x168, u64",
             notMet="0xCBE05F18356504AC", notMetMeaning="value written when flag 4060 is set",
             category="event", versions="USUM", risk="high", defaultOn=False, inGamePatch=True,
             source="PKHeX.Core/Saves/SAV7USUM.cs UpdateQrConstants; game check: out-q7/manifest.json qr_checks",
             note="The game's checks read two full u64 values: Magearna at object +0x170 and Partner Cap Pikachu at object +0x178. With the 8-byte object header seen in Sun/Moon (object +0x170 = save +0x168) that is save +0x168 for Magearna and save +0x170 for Cap Pikachu. PKHaX writes Cap Pikachu at +0x16C, over Magearna's high half: do NOT call UpdateQrConstants as it is. The post-game code patch (build q2 and later) makes both game checks return true, so on a patched game this row is not needed."),
        dict(kind="qr", name="Partner Cap Pikachu QR constant", target="QRReaderSaveData block 35 (0x6BE00) + 0x170, u64",
             notMet="0xF44E94EA7D19A8D6", notMetMeaning="value written when flag 4562 is set",
             category="event", versions="USUM", risk="high", defaultOn=False, inGamePatch=True,
             source="PKHeX.Core/Saves/SAV7USUM.cs CapPikachuConst; offset from the game's check (object +0x178), see the Magearna row",
             note="Offset 0x170, not PKHaX's 0x16C; untested. The code patch makes this check return true from the moment flag 4562 (Been to Akala Island) is set, which is before the Champion."),
        dict(kind="zygardeCells", name="Zygarde cells (100 in USUM)", target="EventWork7 cell works from index 198, counters 161/169",
             notMet="cell work values per PKHaX EventWork7.SetZygardeCell", category="legendary", versions="USUM", risk="medium", defaultOn=False, inGamePatch=False,
             source="PKHeX.Core/Saves/Substructures/Gen7/EventWork7.cs", note="Off by default."),
        dict(kind="work", id=769, name="Ditto Five Event", notMet=0, notMetMeaning="Disguised Officer Appeared", category="story-scene", versions="USUM", risk="medium", defaultOn=False, inGamePatch=False, source="const_usum_en.txt 769 (category s)"),
        dict(kind="work", id=756, name="Hypno Event (Hau'oli Police Station)", notMet=0, notMetMeaning="Not Activated", category="story-scene", versions="USUM", risk="medium", defaultOn=False, inGamePatch=False, source="const_usum_en.txt 756 (category s)"),
        dict(kind="flag", id=168, name="Traded for Hawlucha on Route 2", notMet=0, category="trade", versions="USUM", risk="low", defaultOn=False, inGamePatch=False, source="flags_usum_en.txt"),
        dict(kind="flag", id=169, name="Traded for Noibat on Route 5", notMet=0, category="trade", versions="USUM", risk="low", defaultOn=False, inGamePatch=False, source="flags_usum_en.txt"),
        dict(kind="flag", id=170, name="Traded for Barboach on Royal Avenue", notMet=0, category="trade", versions="USUM", risk="low", defaultOn=False, inGamePatch=False, source="flags_usum_en.txt"),
        dict(kind="flag", id=171, name="Traded for Arbok on Route 8", notMet=0, category="trade", versions="USUM", risk="low", defaultOn=False, inGamePatch=False, source="flags_usum_en.txt"),
        dict(kind="flag", id=172, name="Traded for Phantump in Tapu Village", notMet=0, category="trade", versions="USUM", risk="low", defaultOn=False, inGamePatch=False, source="flags_usum_en.txt"),
        dict(kind="flag", id=173, name="Traded for Shellos in Seafolk Village", notMet=0, category="trade", versions="USUM", risk="low", defaultOn=False, inGamePatch=False, source="flags_usum_en.txt"),
        dict(kind="flag", id=174, name="Traded for Tauros on Poni Gauntlet", notMet=0, category="trade", versions="USUM", risk="low", defaultOn=False, inGamePatch=False, source="flags_usum_en.txt"),
    ],
}

EXCLUDED = {
    "xy": [
        dict(name="Xerneas (X) / Yveltal (Y), Team Flare Secret HQ", reason="Story battle in a room that cannot be re-entered (object flag 0948, flag 0301, read from zone 341). Second sources: USUM Ultra Wormhole, WC6 cards."),
        dict(name="Lucario gift at Tower of Mastery (pre-Champion story scene)", reason="Flag 0949 is in the game patch list, but Korrina's scene is story; the save reset does not touch it."),
        dict(name="Lost Hotel and Pokemon Village trash cans", reason="Already daily (flags 3152-3161)."),
    ],
    "oras": [
        dict(name="Rayquaza, Sky Pillar (Delta Episode)", reason="Story, must be caught; captured flag unknown. Second sources: USUM wormhole, WC6 card."),
        dict(name="Story Latios (OR) / Latias (AS), Eon Flute", reason="Story scene (const 0167/0168)."),
        dict(name="Ho-Oh/Lugia, Reshiram/Zekrom, Dialga/Palkia, Tornadus/Thundurus of the other version", reason="Version-locked."),
        dict(name="Invisible Kecleon blocking Fortree Gym (0697)", reason="Puts the gym blocker back; excluded."),
        dict(name="Invisible Kecleon on the Route 120 bridge (0702)", reason="Gates a story scene (const 0163); excluded."),
        dict(name="Primal and Delta story battles, Zinnia scenes", reason="Story."),
        dict(name="Cosplay Pikachu (work 0217) in the default code patch", reason="Owner answer 17 (2026-12-02): opt-in only. Built only in the off-by-default 'all-optin' variant."),
    ],
    "sm": [
        dict(name="Solgaleo (S) / Lunala (M) at the Altar", reason="Story (0790/0791 category s). Second source: postgame Cosmog, flag 1216."),
        dict(name="Ultra Beasts (Looker quest)", reason="Already ordinary repeat encounters after the quest."),
        dict(name="Solgaleo/Lunala Interaction work 418", reason="Story progression; not reset."),
    ],
    "usum": [
        dict(name="Ultra Necrozma", reason="Uncatchable story battle."),
        dict(name="Electrode x3, Team Rocket's Castle (1730-1732)", reason="The castle map exists only during Episode RR (flag 0211)."),
        dict(name="Ultra Space Wilds Ultra Beasts", reason="Already repeat."),
    ],
}


RECUR_GAPS = {
    "xy": [
    ],
    "oras": [
        dict(name="Story Latios (OR) / Latias (AS)", reason="story gift scene (const 0167/0168); the Eon Ticket Latias/Latios recurs instead."),
    ],
    "sm": [
        dict(name="Necrozma, Ten Carat Hill", reason="measurement: a tall-grass encounter made by game code, no script flag (pendingValues row)."),
        dict(name="Solgaleo (S) / Lunala (M) at the Altar", reason="story; the post-game Cosmog (flag 1216) recurs as the second source."),
        dict(name="Ultra Beasts from Looker's post-game missions (Nihilego, Buzzwole/Pheromosa, Xurkitree, Celesteela/Kartana, Guzzlord)", reason="read from scripts 250 and 372-374: the missions only move work 0419 and set no per-species flag; after each mission the species stays catchable in the wild, so a defeated one can still be caught."),
        dict(name="Zygarde forms (cells and cores)", reason="not a battle: assembled at the Zygarde Cube, nothing to bring back."),
    ],
    "usum": [
        dict(name="Ultra Necrozma", reason="uncatchable story battle."),
        dict(name="Ultra Beasts", reason="already repeat: the Ultra Space battles (zones 277-288, static encounters 222-228) can be entered again."),
        dict(name="Solgaleo (US) / Lunala (UM) story battle", reason="story; the Mahalo Trail Solgaleo/Lunala (flag 1627) recurs as the second source."),
    ],
}


WORK_CATEGORY = {867: "gift", 790: "static", 247: "gift", 204: "gift", 217: "gift"}


def code_versions(key):
    if not os.path.isfile(MANIFEST):
        return []
    m = json.load(open(MANIFEST))
    out = []
    for r in m.get("built", []):
        if r["gameKey"] != key:
            continue
        out.append(dict(label=r["label"], variant=r["variant"], baseCodeSha1=r["base_code_sha1"],
                        unnerfCodeSha1=r.get("unnerf_code_sha1"), resultCodeSha1=r["result_code_sha1"],
                        plainResultCodeSha1=r["plain_result_code_sha1"],
                        hooks={h["function"]: h["at"] for h in r["hooks"]},
                        qrChecks={q["name"]: q["at"] for q in r.get("qr_checks", [])}))
    for r in m.get("same_code_hacks", []):
        if r["gameKey"] == key:
            out.append(dict(label=r["label"], variant=r["variant"], baseCodeSha1=r["base_code_sha1"],
                            resultCodeSha1=r["result_code_sha1"], sameCodeAs=r["sameCodeAs"]))
    return out


def game_block(key):
    g = D.GAMES[key]
    fam = g["family"]
    entries = []
    patch_flags = {f[0] for f in D.flag_list(key)}
    patch_works = {w[0] for w in D.work_list(key)} | {w[0] for w in D.wptr_list(key)}
    optin_works = {w[0] for w in D.wptr_list(key, True)} - patch_works
    for w in D.wptr_list(key, True):
        optin_works |= set(w[5])
    chk_works = {}
    for f, ws in D.chk_clear_list(key):
        for c in ws:
            chk_works[c] = f
    optin_works -= set(chk_works)
    for fid, name, cat, ver, risk in D.flag_list(key):
        entries.append(dict(kind="flag", id=fid, name=name, notMet=0, category=cat, versions=ver, risk=risk,
                            defaultOn=risk != "high", inGamePatch=True,
                            source="%s %04d" % (D.SRC_FLAGS[fam].split("/")[-1], fid)))
    for wid, name, batt, v1, v2, *_ in D.work_list(key) + D.wptr_list(key):
        cat = WORK_CATEGORY.get(wid, "legendary")
        entries.append(dict(kind="work", id=wid, gameWorkId="0x%X" % (0x4000 + wid), name=name, notMet=batt,
                            notMetMeaning="value the patch writes back", resetWhenValueIs=sorted({v1, v2}), category=cat,
                            versions=D.GAMES[key]["family"].upper(), risk="medium" if wid == 247 else "low",
                            defaultOn=True, inGamePatch=True,
                            source="%s %d" % (D.SRC_CONST[fam].split("/")[-1], wid)))
    for e in EXTRA.get(fam, []):
        if e.get("kind") in ("flag", "work") and not D.applies(e["versions"], key):
            continue
        if e.get("kind") == "flag" and e["id"] in patch_flags:
            continue
        if e.get("kind") == "work" and e["id"] in patch_works:
            continue
        r = dict(e)
        if r.get("kind") == "work" and r.get("id") in chk_works:
            r["inGamePatch"] = True
            r["defaultOn"] = True
            r["inGamePatchHow"] = "cleared to 0 when the game checks flag %04d after the Champion (owner answer 18)" % chk_works[r["id"]]
        if r.get("kind") == "work" and r.get("id") in optin_works:
            r["inGamePatchOptIn"] = "all-optin"
        entries.append(r)
    pending = []
    for p in D.pending_list(key):
        pending.append(dict(p, inGamePatch=False, defaultOn=False,
                            codePath="gen67_defs.py PENDING: fill id (flags) or to/when (works), move the row to FLAGS or WORKS, rebuild"))
    return dict(
        key=key, game=g["name"], titleId=g["tid"], codeVersion="1.0 (cartridge, NCCH version 2)",
        champion=dict(kind="flag", id=g["champ"], name=CHAMP_NAME[fam], gateRule="apply a reset only when this flag is set",
                      source="%s %04d" % (D.SRC_FLAGS[fam].split("/")[-1], g["champ"])),
        save=SAVE[fam],
        runtime=dict(flagBaseInEventWork="0x%X" % g["flagbase"], savedFlagLimit="0x%X" % g["limit"],
                     setEventFlag="0x%X" % g["set"], checkEventFlag="0x%X" % g["check"],
                     setEventWork=("0x%X" % g["work"]) if g["work"] else None,
                     note="Addresses in the clean 1.0 code.bin (load base 0x100000); runtime struct = 4-byte header + the save block."),
        codeVersions=code_versions(key),
        resets=entries,
        excluded=EXCLUDED.get(fam, []),
        pendingValues=pending,
        optinQuestions=D.OPTIN_QUESTIONS.get(fam, []),
        optinAnswers=D.OPTIN_ANSWERS.get(fam, []),
        legendaryRecurGaps=RECUR_GAPS.get(fam, []),
        scriptFindings=D.SCRIPT_FINDINGS.get(fam, []),
        scriptPatchFlags=D.SCRIPT_FLAGS.get(fam, {}),
    )


def main():
    global OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    OUT = ap.parse_args().out
    doc = dict(
        schema="is2l-gen67-reset-table/1",
        status="DRAFT, untested. Written 2026-12-01 under the draft-first rule (build q2 adds the other code versions, the hacks, the QR check patch and the gift works; build q3 adds the X/Y Lapras work hook, the off-by-default all-optin variant and the pendingValues rows; build q4 adds owner answer 18: all three X/Y Kanto starters, all three Birch starters of every region in the default folder, both OR/AS fossils, and legendaryRecurGaps for owner answer 5; build q5 adds the pre-Champion optional choices as event-script patches, see out-q5/script-manifest.json); every row needs an emulator test before it ships. Build q6 (2026-12-02) reads the pending rows from the event scripts: USUM flag 0590 (Drifloon) joins the patch list, the X/Y fossil and Kanto birds and the Alola starters become event-script patches, and the rows with nothing to clear say so.",
        owner_rules=[
            "Resets apply only after the game's own Champion flag is set.",
            "Every one-time legendary and static comes back (recurring, not offer-until-caught).",
            "All event content is a yes after the Champion, and recurring.",
            "Any button that gives an item ADDS it; if the pocket is full, refuse with a message and change nothing.",
        ],
        semantics=dict(
            flag="notMet is the bit value to write (0 = clear).",
            work="notMet is the u16 value to write; resetWhenValueIs lists the values that mean done.",
            defaultOn="false rows are offered but unticked (trades, story scenes, risky rows).",
            inGamePatchOptIn="set when only the off-by-default 'all-optin' code variant makes this row recur",
            pendingValues="rows that are not in the patch: kind flag/work = the number can only be read from a real save; kind story = the number was read from the scripts and the row is a story scene with nothing to clear; kind decision = owner question. Each carries the sentence that says why",
            scriptFindings="what builds q6 and q7 read from the event scripts for each row that used to be pending, and what was done with it",
            scriptPatchFlags="new save flags the q6 and q7 event-script patches use to remember optional extras; a save reset should clear them together with the rows they belong to",
            inGamePatch="true when the LayeredFS code patch in unc-gbjp/work/postgame/gen67 already makes this row recur by itself after the Champion; the save reset is then a fallback for unpatched games and for pre-Champion captures on an unpatched game.",
            versions="XY/ORAS/SM/USUM = both versions; X, Y, OR, AS, S, M, US, UM = that version only.",
        ),
        events=dict(
            route="Mystery Gift album through isleep2late-Files Gen67CardWriter (deliveryman hands the gift over).",
            championGate="Add the per-game Champion flag check to Gen67CardWriter before placing a card.",
            recurring="Gen67CardWriter sets the card's received bit itself (SetReceived in Place) and refuses a received single-take card. For recurring events clear that bit first (SetMysteryGiftReceivedFlag(id, false)); ids >= 2048 have no bit (the Eon Ticket 2048 can always be placed).",
            distinctCards=dict(gen6=286, gen7=214, records=dict(gen6=838, gen7=937),
                               source="PKHeX.Core/Resources/legality/mgdb wc6.pkl, wc6full.pkl, wc7.pkl, wc7full.pkl"),
            eonTicket=dict(games=["OR", "AS"], card=dict(cardId=2048, itemId=726),
                           sango=dict(block=55, blockOffset="0x2B600", receivedMagicOffset="0x63B8", sendMagicOffset="0x63DE", magic="0x225D73C2"),
                           flags=[3010, 3011],
                           source="PKHeX.Core/Saves/Substructures/Gen6/SangoInfoBlock.cs, MysteryBlock6.cs SetMysteryGift, MysteryGifts/WC6.cs EonTicketConst"),
            inGameScenes=[
                dict(game="ORAS", what="Diancite scene", needs="event Diancie in party", reset="flag 0298"),
                dict(game="ORAS", what="Prison Bottle scene", needs="event Hoopa in party", reset="flag 0308"),
                dict(game="SM", what="Magearna at the Hau'oli Antique Shop", needs="flag 3100 + QR constant (the q2/q3 code patch makes the constant check pass)", reset="flag 3487 + QR row"),
                dict(game="USUM", what="Magearna / Partner Cap Pikachu", needs="flags 4060/4562 + QR constants (the q2/q3 code patch makes both constant checks pass)", reset="flags 4447/4563 + QR rows (Cap Pikachu at +0x170, not PKHaX's +0x16C)"),
            ],
            cardOnly=["Volcanion", "Diancie", "Hoopa", "Marshadow", "Zeraora", "Mew", "Celebi", "Jirachi", "Darkrai", "Shaymin", "Arceus", "Manaphy", "Victini", "Keldeo", "Meloetta", "Genesect"],
            directItems=dict(items=["Marshadium Z (no WC7 card holds it)", "Diancite in Gen 7", "Latiosite in Gen 7"],
                             rule="Add to the count, check pocket room and the cap, refuse with a message without changing anything when full. Do not copy EventUnlocker8b's SetItemQuantity."),
        ),
        games=[game_block(k) for k in D.GAMES],
    )
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
        f.write("\n")
    with open(OUT, encoding="utf-8") as f:
        back = json.load(f)
    print("wrote %s: %d games, %d rows" % (OUT, len(back["games"]), sum(len(g["resets"]) for g in back["games"])))


if __name__ == "__main__":
    main()
