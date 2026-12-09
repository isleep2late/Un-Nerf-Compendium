#!/usr/bin/env python3
"""Black / White / Black 2 / White 2 (USA): after the Champion, the re-armed version-locked legend gives the other
version's one when this version's one is in the party.

    python3 other_legend5.py <in.nds> <out.nds> [--report R.json]

Black / White: Dragonspiral Tower (Reshiram / Zekrom). Black 2 / White 2: Dragonspiral Tower (Zekrom / Reshiram) and
the Dreamyard (Latios / Latias). The origin game comes from the static-origin code of exclusives5.py (EXCLUSIVES /
CATCH_EVERY step), which marks a caught Pokemon of these species as caught in the other version.
"""
import argparse, hashlib, json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'postgame', 'gen5'))
import gen5_postgame as G

PAIRS = {
    "bw1": [(426, 643, 644), (426, 644, 643)],
    "bw2": [(426, 644, 643), (426, 643, 644), (304, 381, 380), (304, 380, 381)],
}
FOUND, SLOT = 0x8053, 0x8052


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("out")
    ap.add_argument("--report")
    a = ap.parse_args()
    data = open(a.rom, "rb").read()
    rom = G.Rom(data)
    p = G.Patcher(rom)
    cid = p.cmds["CallWildBattle"][0]
    done = []
    for member, own, other in PAIRS[p.game]:
        m = p.members[member]
        hits = []
        q = m.find(struct.pack("<HH", cid, own))
        while q >= 0:
            hits.append(q)
            q = m.find(struct.pack("<HH", cid, own), q + 1)
        if len(hits) != 1:
            raise SystemExit("member %d: %d battles with species %d" % (member, len(hits), own))
        off = hits[0]
        _, sp, lv, res = struct.unpack_from("<HHHH", m, off)
        sf = p.sf(member)
        if ("site", off) in sf.redirects:
            raise SystemExit("member %d 0x%X already hooked" % (member, off))
        s = p.asm()
        s.if_flag_clear_goto(G.CHAMPION, "own")
        s.PokePartyFindEx(own, 0, SLOT, FOUND)
        s.unless_var_goto(FOUND, G.CMP_EQ, 1, "own")
        s.CallWildBattle(other, lv, res)
        s.VMJump(("orig", off + 8))
        s.label("own")
        s.CallWildBattle(own, lv, res)
        s.VMJump(("orig", off + 8))
        sf.redirects[("site", off)] = s
        done.append({"member": member, "offset": hex(off), "own": own, "other": other, "level": lv})
    p.commit()
    out = bytes(rom.d)
    G.validate(out)
    open(a.out, "wb").write(out)
    rep = {"game": p.game, "input_sha1": hashlib.sha1(data).hexdigest(), "output_sha1": hashlib.sha1(out).hexdigest(),
           "sites": done}
    if a.report:
        json.dump(rep, open(a.report, "w"), indent=1)
    print("OTHERLEGEND", p.game, len(done), "sites", rep["output_sha1"])


if __name__ == "__main__":
    main()
