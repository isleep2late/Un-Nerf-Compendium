#!/usr/bin/env python3
"""HeartGold / SoulSilver (USA): the one UNC default, built in one pass from the clean dump.

    python3 hgss.py <clean HeartGold or SoulSilver dump> --out <ROM> --work <scratch dir>

STEPS below, one feature per line; comment a line out to leave that feature out.
"""
import argparse, hashlib, os, re, shutil, struct, subprocess, sys

STEPS = [
    "UNNERF",
    "EXCLUSIVES",
    "TAKEALL",
    "POSTGAME",
    "LEVEL255",
    "EVTOTAL",
    "REMATCH",
    "FACILITY255",
    "FACILITYHACKMONS",
    "LIVE",
    "PCEVENTS",
    "GYMTEAMS",
]

UNNERF_FEATURES = ["banlist", "clauses", "souldew", "arceus", "formes"]
POSTGAME_GIFTS = dict(PG_CELEBI_GIFT=0, PG_JIRACHI_GIFT=0, PG_ARCEUS_GIFT=1)
PCEVENTS_LANG = "ENG"

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDERS = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(os.path.dirname(BUILDERS)))
UNNERF = os.path.join(REPO, "gen4_hgss", "hgss_unnerf.py")
PG = os.path.join(BUILDERS, "postgame", "hgss-postgame")
PCE = os.path.join(BUILDERS, "pcevents4", "build_pce4.py")
WC4 = os.path.join(REPO, "PKHaX", "PKHeX.Core", "Resources", "legality", "mgdb", "wc4.pkl")
LIVE = os.path.join(BUILDERS, "postgame", "w3-live45", "gen4", "live_gen4.py")
GYM = os.path.join(REPO, "block-sources", "shared", "gymteams", "apply.py")
GAMES = {b"IPKE": "heartgold", b"IPGE": "soulsilver"}
BLOCKS = ["LEVEL255", "EVTOTAL", "REMATCH", "FACILITY255", "FACILITYHACKMONS"]


def sha1(p):
    return hashlib.sha1(open(p, "rb").read()).hexdigest()


def run(cmd, **kw):
    print("+", " ".join(os.path.basename(c) if os.sep in c else c for c in cmd[:6]), flush=True)
    subprocess.check_call(cmd, **kw)


def merge(idx, pristine, cur, pg, pad):
    if cur == pristine:
        return pg
    p = len(pristine)
    if pad != len(cur) - p or pg[p:p + pad] != bytes(pad):
        raise SystemExit("member %d: earlier steps changed it and the post-game build has no room for their tail" % idx)
    out = bytearray(pg)
    for k in range(p):
        if cur[k] != pristine[k]:
            if pg[k] != pristine[k]:
                raise SystemExit("member %d: earlier steps and the post-game both change byte %d" % (idx, k))
            out[k] = cur[k]
    out[p:p + pad] = cur[p:]
    return bytes(out)


def put_file(d, fid, data):
    fat = struct.unpack_from("<I", d, 0x48)[0]
    n = struct.unpack_from("<I", d, 0x4C)[0] // 8
    spans = [struct.unpack_from("<2I", d, fat + 8 * i) for i in range(n)]
    st, en = spans[fid]
    nxt = min([s for s, e in spans if s >= en and e > s] + [len(d)])
    if st + len(data) > nxt:
        live = sorted((s, e) for i, (s, e) in enumerate(spans) if e > s and i != fid)
        st = None
        for (s0, e0), (s1, e1) in zip(live, live[1:]):
            g = (e0 + 0x1FF) & ~0x1FF
            if g + len(data) <= s1 and not set(d[g:g + len(data)]) - {0xFF, 0x00}:
                st = g
                break
        if st is None:
            raise SystemExit("no room for file %d" % fid)
        d[spans[fid][0]:en] = b"\xff" * (en - spans[fid][0])
    else:
        d[st:en] = b"\xff" * (en - st)
    d[st:st + len(data)] = data
    struct.pack_into("<2I", d, fat + 8 * fid, st, st + len(data))
    if st + len(data) > struct.unpack_from("<I", d, 0x80)[0]:
        struct.pack_into("<I", d, 0x80, st + len(data))
        struct.pack_into("<H", d, 0x15E, crc16(d[:0x15E]))
    return d


def crc16(b):
    c = 0xFFFF
    for x in b:
        c ^= x
        for _ in range(8):
            c = (c >> 1) ^ 0xA001 if c & 1 else c >> 1
    return c


def postgame(src, dst, work, pret):
    import ndspy.rom, ndspy.narc
    tree = os.path.join(work, "pokeheartgold")
    if not os.path.isdir(tree):
        shutil.copytree(pret, tree, symlinks=True)
    build = os.path.join(work, "pgbuild")
    shutil.rmtree(build, ignore_errors=True)
    env = dict(os.environ, PRET_HGSS=pret, PG_TREE=tree, PG_BUILD=build)
    gen = os.path.join(build, "gen")
    quiet = dict(stdout=subprocess.DEVNULL)
    run([sys.executable, os.path.join(PG, "tools", "gen_msg_headers.py"), os.path.join(tree, "files", "msgdata", "msg"),
         os.path.join(gen, "msgdata", "msg")])
    run([sys.executable, os.path.join(PG, "tools", "apply_postgame.py")], env=env, **quiet)
    names = [l.strip() for l in open(os.path.join(build, "changed_scripts.txt")) if l.strip()]
    sd = "files/fielddata/script/scr_seq"
    asm = os.path.join(PG, "tools", "asm_script.sh")
    run(["bash", asm, pret, gen, os.path.join(build, "scr_pristine")] + [os.path.join(pret, sd, n) for n in names])
    rom = ndspy.rom.NintendoDSRom(open(src, "rb").read())
    fid = rom.filenames.idOf("a/0/1/2")
    narc = ndspy.narc.NARC(rom.files[fid])
    if len(narc.files) != 965:
        raise SystemExit("a/0/1/2 has %d members, expected 965" % len(narc.files))
    members = {}
    for n in names:
        idx = int(re.match(r"scr_seq_(\d{4})", n).group(1))
        members[idx] = (n, open(os.path.join(build, "scr_pristine", n[:-2] + ".bin"), "rb").read())
    elm = members[843][1]
    defs = dict(POSTGAME_GIFTS, PG_ELM_PAD=len(narc.files[843]) - len(elm))
    inc = os.path.join(tree, "asm", "macros", "postgame.inc")
    t = open(inc).read()
    open(inc, "w").write("".join("#define %s %d\n" % kv for kv in sorted(defs.items())) + t)
    run(["bash", asm, tree, gen, os.path.join(build, "scr")] + [os.path.join(tree, sd, n) for n in names])
    for idx, (n, old) in sorted(members.items()):
        new = open(os.path.join(build, "scr", n[:-2] + ".bin"), "rb").read()
        cur = narc.files[idx]
        if cur != old and idx != 843:
            raise SystemExit("member %d is not the pristine %s" % (idx, n))
        narc.files[idx] = merge(idx, old, cur, new, defs["PG_ELM_PAD"] if idx == 843 else 0)
    blob = put_file(bytearray(open(src, "rb").read()), fid, narc.save())
    if ndspy.narc.NARC(ndspy.rom.NintendoDSRom(bytes(blob)).files[fid]).files != narc.files:
        raise SystemExit("read-back of a/0/1/2 failed")
    open(dst, "wb").write(blob)
    print("POSTGAME: %d script members replaced, Elm pad %d" % (len(names), defs["PG_ELM_PAD"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("rom")
    ap.add_argument("--out", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--pret", default=os.path.expanduser("~/AI/pret/pokeheartgold"))
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)
    code = open(a.rom, "rb").read()[0xC:0x10]
    if code not in GAMES:
        raise SystemExit("not a USA HeartGold/SoulSilver dump")
    game = GAMES[code]
    cur = a.rom
    n = [0]

    def nxt(tag):
        n[0] += 1
        return os.path.join(a.work, "%s.%02d.%s.nds" % (game, n[0], tag))

    feats = [f for f in UNNERF_FEATURES if "UNNERF" in STEPS]
    feats += [f.lower() for f in ("EXCLUSIVES", "TAKEALL") if f in STEPS]
    if feats:
        o = nxt("unnerf")
        run([sys.executable, UNNERF, cur, "--out", o, "--features", ",".join(feats)])
        cur = o
    if "POSTGAME" in STEPS:
        o = nxt("postgame")
        postgame(cur, o, a.work, a.pret)
        cur = o
    blocks = [b for b in BLOCKS if b in STEPS]
    if blocks:
        o = nxt("blocks")
        run([sys.executable, LIVE, cur, "--out", o, "--blocks", ",".join(blocks),
             "--source", "LIVE" if "LIVE" in STEPS else "POOL"], cwd=os.path.dirname(LIVE))
        cur = o
    if "PCEVENTS" in STEPS:
        o = nxt("pcevents")
        run([sys.executable, PCE, cur, "--out", o, "--pkl", WC4, "--lang", PCEVENTS_LANG, "--all-rows",
             "--table-out", os.path.join(a.work, game + ".pcevents.tsv")], cwd=os.path.dirname(PCE))
        cur = o
    if "GYMTEAMS" in STEPS:
        o = nxt("gymteams")
        run([sys.executable, GYM, game, cur, o])
        cur = o
    shutil.copyfile(cur, a.out)
    print(game, ",".join(STEPS), sha1(a.out))


if __name__ == "__main__":
    main()
