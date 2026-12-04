#!/usr/bin/env python3
"""compare_offline.py: how the on-the-fly teams differ from the build-time generator's teams (../out/<game>.json).
Per game, over the themed leaders: species overlap (share of the offline species that the live generator also
uses), live-only species count, share of members carrying a status/setup move (offline vs live), and the share of
offline moves that are in the live move table. Reads only; writes logs/compare_offline.txt."""
import collections
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_livegen as TL  # noqa: E402

GAMES = ["red", "yellow", "crystal", "emerald", "firered", "platinum", "heartgold", "black2", "x", "ultramoon",
         "letsgopikachu", "sword", "brilliantdiamond", "scarlet"]
SEEDS = 2000


def main():
    lines = []
    for g in GAMES:
        off = json.load(open(os.path.join(TL.UP, "out", g + ".json")))
        gen, dex, cs = TL.cases(g)
        N = TL.Names(g)
        status_ids = {x["id"] for x in N.nm["moves"] if x["cat"] == 2}
        live_moves = {x["id"] for x in N.nm["moves"]}
        sd = TL.CT.snap(TL.CT.DEX[g])
        p_sp, l_sp = set(), set()
        p_stat = p_n = l_stat = l_n = 0
        p_mv_in = p_mv = 0
        for ld in off["leaders"]:
            if ld["theme_types"] == "mixed":
                continue
            for t in ld["teams"]:
                for m in t["party"]:
                    p_sp.add(m["species"]["name"])
                    p_n += 1
                    cats = [sd["moves"][TL.CT.tid(x["name"])]["category"] for x in m["moves"]]
                    p_stat += any(c == "Status" for c in cats)
                    for x in m["moves"]:
                        p_mv += 1
                        p_mv_in += x["id"] in live_moves
        for label, mode, theme, partner, size, flags in cs:
            if not theme:
                continue
            tg = N.gid[theme]
            pg = N.gid[partner] if partner and partner in N.gid else 255
            data = TL.lgrun(g, mode, tg, pg, size, flags, 100, 0x7000, SEEDS)
            for i in range(SEEDS):
                rec = data[i * TL.REC:(i + 1) * TL.REC]
                for j in range(rec[0]):
                    u = TL.unpack(rec[1 + 40 * j:41 + 40 * j])
                    l_sp.add(N.sp[(u["sp"], u["form"])]["name"])
                    l_n += 1
                    l_stat += any(x in status_ids for x in u["moves"])
        lines.append("%-16s species: offline %3d, live %3d, offline species also live %5.1f%%, live-only %3d | "
                     "members with a status/setup move: offline %5.1f%%, live %5.1f%% | offline moves in the live "
                     "move table %5.1f%%" % (g, len(p_sp), len(l_sp), 100.0 * len(p_sp & l_sp) / max(1, len(p_sp)),
                                            len(l_sp - p_sp), 100.0 * p_stat / max(1, p_n),
                                            100.0 * l_stat / max(1, l_n), 100.0 * p_mv_in / max(1, p_mv)))
    open(os.path.join(HERE, "logs", "compare_offline.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
