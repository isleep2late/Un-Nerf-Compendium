#!/usr/bin/env python3
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "unify-gen6"))
import pce6
import unify6

U = unify6.U
POSTGAME_ROOM = 0x200
NEED = (max(pce6.size_needed(g) for g in ("X", "Y")) + 0xFFF) & ~0xFFF
unify6.LATE_EXTRA = POSTGAME_ROOM + NEED
os.environ["Z1_EXTRA"] = "0x%X" % unify6.LATE_EXTRA
INFO = {}
ROWS = {}
FINISH = unify6.FINISH


def finish(L, key, tree, dest, exh):
    game = unify6.game_of(key)
    if game not in ("X", "Y"):
        return FINISH(L, key, tree, dest, exh)
    post = os.path.dirname(os.path.dirname(tree))
    man = json.load(open(os.path.join(post, "post-manifest.json")))
    rep = [r for r in man["built"] if r["key"] == key][0]
    live = rep.get("live") or {}
    ex = live.get("extra")
    if not ex or ex["size"] < POSTGAME_ROOM + 0x1000:
        raise U.Refused("%s: PCEVENTS needs the LIVE region's reserved space" % key)
    clean = L.ctx.source_code(key)
    ipsp = os.path.join(tree, "exefs", "code.ips")
    cur = L.C.ips_apply(clean, open(ipsp, "rb").read())
    cro, _ = L.P.ROM.read(key, "DllField.cro")
    pce6.check_site(cro)
    pp = U.patch_path(os.path.join(tree, "romfs_ext"), "DllField.cro")
    if pp:
        pce6.check_site(L.apply(cro, pp))
    out, info, rows = pce6.apply(game, clean, cur, ex["address"] + POSTGAME_ROOM, ex["file_offset"] + POSTGAME_ROOM,
                                 ex["size"] - POSTGAME_ROOM, int(live["rng"], 16))
    import livez1
    ips = livez1.ips_make_live(L.C, clean, out, (live["params_file_offset"], livez1.PARAMS_LEN))
    if L.C.ips_apply(clean, ips) != out:
        raise U.Refused("%s: code.ips does not read back" % key)
    open(ipsp, "wb").write(ips)
    info["code_sha1"] = U.sha1(out)
    info["region_size"] = live.get("region_size")
    INFO[key] = info
    ROWS[game] = rows
    print(key, "PCEVENTS", info, flush=True)
    return FINISH(L, key, tree, dest, exh)


unify6.FINISH = finish
MAIN = unify6.main


def main(argv):
    rc = MAIN(argv)
    w = argv[argv.index("--work") + 1]
    mp = os.path.join(w, "unify7-manifest.json")
    m = json.load(open(mp))
    for r in m["built"]:
        if r["key"] in INFO:
            r["pcevents"] = INFO[r["key"]]
            r["post67"]["code_sha1"] = INFO[r["key"]]["code_sha1"]
    json.dump(m, open(mp, "w"), indent=1, default=str)
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
