#!/usr/bin/env python3
import argparse
import hashlib
import importlib.util
import json
import os
import struct
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("build_unc", os.path.join(HERE, "..", "takeall", "build_unc.py"))
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)
C = B.choices
COMP = B.COMP
GBA = 0x08000000

TEXTS = {
    "em": {"PgCh_Text_EvIntro": r"You're a HALL OF FAME trainer!\pThese were sent to the POKéMON\nCENTER for you.$",
           "PgCh_Text_EvHarbor": r"Show them to the sailor at\nLILYCOVE CITY's harbor.$"},
    "frlg": {"PgCh_Text_EvIntro": r"You're a HALL OF FAME trainer!\pThese were sent to the POKéMON\nCENTER for you.$",
             "PgCh_Text_EvHarbor": r"Show them to the SEAGALLOP\nsailor at VERMILION CITY's harbor.$"},
}
CAVE = {"em": 0x08E4D000, "frlg": 0x08C94000}
MAN = {"em": (5, b"\x26\x0d\x80"), "frlg": (14, b"\x25")}
GAMES = {"emerald": "em", "fr": "frlg", "lg": "frlg"}


def build(game, unc, clean, bdir):
    fam = GAMES[game]
    cfg = dict(C.GAMES[game])
    cfg["src"] = os.path.join(HERE, "src", "em.s" if fam == "em" else "frlg.s")
    cfg["texts"] = TEXTS[fam]
    cfg["cave"] = CAVE[fam]
    S = C.nm(cfg["elf"])
    os.makedirs(bdir, exist_ok=True)
    man = S["CableClub_EventScript_MysteryGiftMan"] - GBA
    show = S["CableClub_EventScript_HideOrShowMysteryGiftMan"] - GBA
    n, head = MAN[fam]
    C.expect(clean, man, head, "MysteryGiftMan")
    C.expect(clean, show, b"\x26\x0d\x80", "HideOrShowMysteryGiftMan")
    open(os.path.join(bdir, "man.bin"), "wb").write(clean[man:man + n])
    open(os.path.join(bdir, "show.bin"), "wb").write(clean[show:show + 5])
    D = {"PGE_MAN_RESUME": man + n + GBA, "PGE_SHOW_RESUME": show + 5 + GBA}
    if fam == "em":
        lab = S["FarawayIsland_Interior_EventScript_Mew"] - GBA
        pat = b"\x16\x04\x80\x97\x00\x16\x05\x80\x1e\x00\x16\x06\x80\x00\x00\x25"
        k = clean.find(pat, lab, lab + 0x100)
        if k < 0 or clean.find(pat, k + 1, lab + 0x100) >= 0:
            raise SystemExit("Faraway Island seteventmon MEW not found once")
        mew = k + 10
        open(os.path.join(bdir, "mew.bin"), "wb").write(clean[mew:mew + 8])
        give = S["GiveMonToPlayer"] - GBA
        C.expect(clean, give + 6, bytes.fromhex("22680721fff745fc22680832301c3121fff73ffc2268" "0a32301c0121fff739fc"),
                 "GiveMonToPlayer SetMonData OT_NAME/OT_GENDER/OT_ID")
    if fam == "frlg":
        C.expect(clean, man + 3, b"\x21\x0d\x80\x02\x00\x06\x01", "MysteryGiftMan compare/goto_if_eq")
        C.expect(clean, man + 14, b"\x25", "MysteryGiftMan QuestLog_CutRecording")
        open(os.path.join(bdir, "cut.bin"), "wb").write(clean[man + 14:man + 17])
    cave, syms = C.assemble(cfg, D, bdir)
    P = C.Sites(unc)
    P.put(show, C.goto(syms["PgCh_EvShow"]), "Pokemon Center 2F: HideOrShowMysteryGiftMan -> PgCh_EvShow (after the "
          "Hall of Fame, the Mystery Gift man stands at the counter while an island ticket is still to give)")
    P.put(man, C.goto(syms["PgCh_EvMan"]) + b"\x00" * (n - 5), "Pokemon Center 2F: MysteryGiftMan -> PgCh_EvMan "
          "(after the Hall of Fame, every island ticket not yet given; a full bag refuses and the ticket stays)")
    if fam == "em":
        f = S["IsMirageIslandPresent"] - GBA
        P.put(f, b"\x01\x20\x70\x47", "IsMirageIslandPresent -> return TRUE (Mirage Island is there every day)")
        P.put(mew, b"\x04" + struct.pack("<I", syms["PgCh_MewJp"]) + b"\x00\x00\x00", "Faraway Island: seteventmon "
              "MEW -> call PgCh_MewJp (the game's CreateEnemyEventMon, then language Japanese and nickname MEW in "
              "Japanese)")
        P.put(give + 6, bytes.fromhex("301c024b00f001f8") + b"\x0a\xe0\x18\x47\x00\x00"
              + struct.pack("<I", syms["PgCh_GiveOt"] | 1) + b"\xc0\x46" * 7,
              "GiveMonToPlayer: OT name/gender/ID through PgCh_GiveOt (a Japanese-language Pokemon gets the OT name "
              "cut to 5 characters with Japanese padding)")
    co = CAVE[fam] - GBA
    if unc[co:co + C.CAVE_MAX] != b"\xff" * C.CAVE_MAX or clean[co:co + C.CAVE_MAX] != b"\xff" * C.CAVE_MAX:
        raise SystemExit("%s: events cave not free" % game)
    P.put(co, cave, "events cave (builders/events/src)", pre=b"\xff" * len(cave))
    for s in P.list:
        o = int(s["rom"], 16)
        k = len(bytes.fromhex(s["post"]))
        if unc[o:o + k] != clean[o:o + k]:
            raise SystemExit("%s: the default patch already changes 0x%X" % (game, o))
    return P.list, {k: "0x%08X" % v for k, v in syms.items()}, {k: "0x%X" % v for k, v in D.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("games", nargs="+")
    ap.add_argument("--work", required=True)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    report = {}
    for g in a.games:
        t = B.TARGETS[g]
        clean = open(C.GAMES[g]["clean"], "rb").read()
        if B.sha1(clean) != C.GAMES[g]["cleanSha1"]:
            raise SystemExit("%s clean sha1" % g)
        unc = B.ips_apply(clean, open(os.path.join(COMP, t["base"][1]), "rb").read())
        sites, syms, defs = build(g, unc, clean, os.path.join(a.work, g))
        final = C.apply(unc, sites)
        rep = {"clean": B.sha1(clean), "unnerf": B.sha1(unc),
               "result": {"sha1": B.sha1(final), "crc32": "%08X" % zlib.crc32(final), "size": len(final)},
               "sites": sites, "symbols": syms, "defs": defs, "files": {}}
        for fmt, rel in t["out"]:
            if fmt == "ips":
                p = B.ips_create(clean, final)
                if B.ips_apply(clean, p) != final:
                    raise SystemExit("ips round trip")
            else:
                p = B.bps_create(clean, final)
                if B.bpsref.apply(clean, p)[0] != final:
                    raise SystemExit("bps round trip")
            open(os.path.join(a.work, "%s.%s" % (g, fmt)), "wb").write(p)
            rep["files"][rel] = {"size": len(p), "sha256": hashlib.sha256(p).hexdigest()}
            if a.write:
                open(os.path.join(COMP, rel), "wb").write(p)
        report[g] = rep
        print(g, rep["result"], len(sites), "sites")
    with open(os.path.join(a.work, "report.json"), "w") as f:
        json.dump(report, f, indent=1)


if __name__ == "__main__":
    main()
