#!/usr/bin/env python3
STEPS = [
    "UNNERF",
    "CATCHEVERY",
    "TAKEALL",
    "POSTGAME",
    "OTHERDRAGON",
    "LEVEL255",
    "EVTOTAL",
    "FACILITY255",
    "FACILITYHACKMONS",
    "REMATCH",
    "PCEVENTS",
    "GYMTEAMS",
]

import argparse, hashlib, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDERS = os.path.dirname(HERE)
BS = os.path.dirname(os.path.dirname(BUILDERS))
REPO = os.path.dirname(BS)
BLOCKS = ["LEVEL255", "EVTOTAL", "FACILITY255", "FACILITYHACKMONS", "REMATCH"]
GAMES = {
    "a46233d8b79a69ea87aa295a0efad5237d02841e": "diamond",
    "99083bf15ec7c6b81b4ba241ee10abd9e80999ac": "pearl",
}


def sha1(p):
    return hashlib.sha1(open(p, "rb").read()).hexdigest()


def run(cmd, cwd=None):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, cwd=cwd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clean")
    ap.add_argument("out")
    ap.add_argument("--work", required=True)
    ap.add_argument("--pkl", default=os.path.join(REPO, "PKHaX", "PKHeX.Core", "Resources", "legality", "mgdb", "wc4.pkl"))
    ap.add_argument("--events")
    ap.add_argument("--python", default=sys.executable)
    a = ap.parse_args()
    game = GAMES.get(sha1(a.clean))
    if game is None:
        raise SystemExit("not a clean Diamond or Pearl (USA, Rev 5) dump")
    if any(s in STEPS for s in BLOCKS) and not os.path.isdir(os.path.join(BUILDERS, "rematch", "livegen")):
        raise SystemExit("builders/rematch (the livegen tables and object) is missing; link unc-gbjp/work/rematch there")
    os.makedirs(a.work, exist_ok=True)
    py = a.python
    cur = os.path.join(a.work, "00-clean.nds")
    shutil.copyfile(a.clean, cur)
    n = [0]

    def nxt(tag):
        n[0] += 1
        return os.path.join(a.work, "%02d-%s.nds" % (n[0], tag))

    for step in STEPS:
        if step in BLOCKS:
            if step != [s for s in STEPS if s in BLOCKS][-1]:
                continue
            out = nxt("blocks")
            run([py, os.path.join(BUILDERS, "postgame", "w3-live45", "gen4", "live_gen4.py"), cur, "--out", out,
                 "--blocks", ",".join(b for b in BLOCKS if b in STEPS), "--source", "LIVE"])
        elif step == "UNNERF":
            out = nxt("unnerf")
            run([py, os.path.join(REPO, "gen4_dp", "dp_unnerf.py"), cur, "--out", out])
        elif step == "CATCHEVERY":
            out = nxt("catchevery")
            run([py, os.path.join(BUILDERS, "exclusives-gen4", "exclusives4.py"), cur, "--out", out, "--report", out + ".json"])
        elif step == "TAKEALL":
            out = nxt("takeall")
            run([py, os.path.join(BUILDERS, "takeall-gen4", "takeall4.py"), cur, out, out + ".json"])
        elif step == "POSTGAME":
            out = nxt("postgame")
            cmd = [py, os.path.join(BUILDERS, "postgame", "dp", "build_postgame.py"), "--rom", cur, "--out", out,
                   "--report", out + ".json"]
            run(cmd)
            run([py, os.path.join(BUILDERS, "postgame", "dp", "verify.py"), out, out + ".json"])
        elif step == "OTHERDRAGON":
            out = nxt("otherdragon")
            run([py, os.path.join(BUILDERS, "exclusives-gen4", "other_dragon.py"), cur, out])
        elif step == "PCEVENTS":
            out = nxt("pcevents")
            cmd = [py, "build_pce4.py", os.path.abspath(cur), "--out", os.path.abspath(out), "--pkl", os.path.abspath(a.pkl),
                   "--lang", "ENG", "--all-rows", "--table-narc", "fielddata/script/scr_seq_release.narc", "--table-out", os.path.abspath(out) + ".tsv"]
            if a.events:
                cmd += ["--events", os.path.abspath(a.events)]
            run(cmd, cwd=os.path.join(BUILDERS, "pcevents4"))
        elif step == "GYMTEAMS":
            out = nxt("gymteams")
            run([py, os.path.join(BS, "shared", "gymteams", "apply.py"), game, cur, out])
        else:
            raise SystemExit("unknown step " + step)
        cur = out
    shutil.copyfile(cur, a.out)
    print(game, sha1(a.out))


if __name__ == "__main__":
    main()
