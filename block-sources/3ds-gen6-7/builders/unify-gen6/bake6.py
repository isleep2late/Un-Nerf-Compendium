#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "unify-gen7"))
import unify6
import unify7 as U


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--keys", default="X,Y,OR,AS")
    ap.add_argument("--report", required=True)
    a = ap.parse_args(argv)
    L = U.Lib(os.path.join(a.work, "gen67"))
    from ctr import Image
    rep = {}
    fails = 0
    for key in a.keys.split(","):
        g = U.game_of(key)
        mods = os.path.join(a.out, U.default_dir(key))
        tool = os.path.join(U.REPO, "gen6_xy" if g in ("X", "Y") else "gen6_oras", "complete_unnerf.py")
        dump = L.P.CLEAN + L.P.ROMS[g]
        img = os.path.join(a.scratch, key + ".3ds")
        if os.path.exists(img):
            os.remove(img)
        r = subprocess.run([sys.executable, tool, dump, "--mods", mods, "--out", img], capture_output=True, text=True)
        out = dict(rc=r.returncode, log=[x for x in r.stdout.splitlines() if x.startswith(("[plan]", "[exheader]", "[done]", "[abort]"))],
                   err=r.stderr[-400:])
        if r.returncode:
            rep[key] = out
            fails += 1
            print(key, "bake failed", out, flush=True)
            continue
        clean = L.ctx.source_code(key)
        want_code = L.apply(clean, U.patch_path(os.path.join(mods, "exefs"), "code"))
        im = Image(img)
        n = im.ncch
        bad = []
        ep = os.path.join(mods, "exheader.bin.bps")
        sx = open(os.path.join(a.work, "gen67", "live-z1-l2", "z1", "exh", key + ".exh"), "rb").read()
        exh = L.apply(sx, ep) if os.path.exists(ep) else None
        got_exh = bytes(n.exh)
        if exh is not None and got_exh[:0xD] + got_exh[0xE:] != exh[:0xD] + exh[0xE:]:
            bad.append("exheader")
        if hashlib.sha256(got_exh[:0x400]).digest() != n.h[0x160:0x180]:
            bad.append("exheader hash")
        code = n.code()[0]
        if code != want_code:
            bad.append("code")
        patched = {f for f in U.romfs_files(mods)}
        src = Image(dump)
        sf = src.romfs.files()
        of = im.romfs.files()
        if set(sf) != set(of):
            bad.append("romfs file list")
        changed = 0
        for path in sorted(of):
            got = im.romfs.read(of[path])
            orig = src.romfs.read(sf[path])
            if path in patched:
                want = L.apply(orig, U.patch_path(os.path.join(mods, "romfs_ext"), path))
                changed += 1
            else:
                want = orig
            if got != want:
                bad.append(path)
        h = hashlib.sha1()
        with open(img, "rb") as f:
            for blk in iter(lambda: f.read(1 << 24), b""):
                h.update(blk)
        out.update(files=len(of), patched=changed, bad=bad, code_sha1=U.sha1(code), image_sha1=h.hexdigest())
        im.f.close()
        src.f.close()
        os.remove(img)
        rep[key] = out
        fails += bool(bad)
        print(key, "files", len(of), "patched", changed, "bad", bad, "code", U.sha1(code), "image", h.hexdigest(), flush=True)
    json.dump(rep, open(a.report, "w"), indent=1)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
