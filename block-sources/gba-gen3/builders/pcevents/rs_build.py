#!/usr/bin/env python3
import hashlib
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build

PRET_RS = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/ruby-sapphire/ref/pokeruby/"
SB2 = 0x02024EA4
SB2_LITERAL = 0x080004C0
ALIAS = {"GetMonData2": "GetMonData"}

RS = {
    "region": 0xF00000,
    "regionLen": 0x8000,
    "visitRam": 0x0203FF00,
    "ramEnd": 0x0203A3D5,
    "vars": [0x40F0, 0x40F1, 0x40F2, 0x40F3, 0x40F4, 0x40F5, 0x40F6, 0x40F7],
    "entryLayouts": [61, 71, 271],
    "stayLayouts": [62],
    "fanfare": 370,
    "defines": [],
    "npc": {"gfx": 83, "movementType": 9, "tiles": [(10, 8), (9, 8), (12, 5), (2, 5), (3, 6)]},
}
GAMES = {
    "ruby": dict(RS, elf=PRET_RS + "pokeruby.elf", cleanSha1="f28b6ffc97847e94a6c21a63cacf633ee5c8df1e"),
    "sapphire": dict(RS, elf=PRET_RS + "pokesapphire.elf", cleanSha1="3ccbbd45f8553c36463f13b938e833f652b793e4"),
}

_symbols = build.symbols


def rs_symbols(elf):
    s = dict(_symbols(elf))
    if elf.startswith(PRET_RS):
        for new, old in ALIAS.items():
            s.setdefault(new, s[old])
        s.setdefault("gSaveBlock2Ptr", SB2_LITERAL)
        if s["gSaveBlock2"] != SB2:
            raise build.BuildError("gSaveBlock2 is not at 0x%08X" % SB2)
    return s


build.symbols = rs_symbols


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("game", choices=sorted(GAMES))
    ap.add_argument("--base", required=True)
    ap.add_argument("--gifts", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ips")
    ap.add_argument("--build", required=True)
    ap.add_argument("--info")
    ap.add_argument("--define", action="append", default=[])
    a = ap.parse_args(argv)
    g = GAMES[a.game]
    doc = json.load(open(a.gifts, encoding="utf-8"))
    if doc.get("game") != a.game:
        raise build.BuildError("gift file is for %s, not %s" % (doc.get("game"), a.game))
    gifts = doc["gifts"]
    base = open(a.base, "rb").read()
    if struct.unpack_from("<I", base, SB2_LITERAL - build.GBA)[0] != SB2:
        raise build.BuildError("the gSaveBlock2 literal at 0x%08X is not in the base ROM" % SB2_LITERAL)
    if build.GBA + g["region"] + 0x100000 > 0x09000000 or len(base) < g["region"] + g["regionLen"]:
        raise build.BuildError("base ROM too small for the region")
    out, info = build.patch(base, g, gifts, a.build, a.define)
    open(a.out, "wb").write(out)
    if a.ips:
        open(a.ips, "wb").write(build.ips(base, out))
    info["baseSha1"] = hashlib.sha1(base).hexdigest()
    info["outSha1"] = hashlib.sha1(out).hexdigest()
    info["slots"] = [{"slot": i, "eventKey": x["eventKey"], "species": x["pkm"]["speciesName"],
                      "egg": x["pkm"]["isEgg"], "recipientOT": x["recipientOT"], "recipientID": x["recipientID"]}
                     for i, x in enumerate(gifts)]
    if a.info:
        json.dump(info, open(a.info, "w"), indent=1)
    print(json.dumps({k: v for k, v in info.items() if k != "slots"}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
