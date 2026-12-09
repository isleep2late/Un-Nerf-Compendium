#!/usr/bin/env python3
import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
COMP = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
BPS_TOOL = "/home/gyarados/AI/is2l-cloud/d30-parallel-thor2/hack-unnerf/tools/bps.py"
XDELTA = "/home/gyarados/AI/Games/is2l/proof-fixtures/tools/xdelta3"

spec = importlib.util.spec_from_file_location("choices", os.path.join(HERE, "choices.py"))
choices = importlib.util.module_from_spec(spec)
spec.loader.exec_module(choices)
spec = importlib.util.spec_from_file_location("bpsref", BPS_TOOL)
bpsref = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bpsref)

TARGETS = {
    "ruby": {"base": ("ips", "gen3_rs/Ruby_UnNerf.ips"),
             "out": [("ips", "gen3_rs/Ruby_UnNerf.ips"), ("bps", "gen3_rs/bps/Ruby_UnNerf.bps")]},
    "sapphire": {"base": ("ips", "gen3_rs/Sapphire_UnNerf.ips"),
                 "out": [("ips", "gen3_rs/Sapphire_UnNerf.ips"), ("bps", "gen3_rs/bps/Sapphire_UnNerf.bps")]},
    "fr": {"base": ("ips", "gen3_frlg/1_FireRed_UnNerf.ips"),
           "out": [("ips", "gen3_frlg/1_FireRed_UnNerf.ips"), ("bps", "gen3_frlg/bps/FireRed_UnNerf.bps")]},
    "lg": {"base": ("ips", "gen3_frlg/1_LeafGreen_UnNerf.ips"),
           "out": [("ips", "gen3_frlg/1_LeafGreen_UnNerf.ips"), ("bps", "gen3_frlg/bps/LeafGreen_UnNerf.bps")]},
    "emerald": {"base": ("ips", "gen3_emerald/3_Emerald_Full_Hackmons_v3.ips"),
                "out": [("ips", "gen3_emerald/3_Emerald_Full_Hackmons_v3.ips")]},
}


def ips_apply(rom, patch):
    r = bytearray(rom)
    if patch[:5] != b"PATCH":
        raise SystemExit("not IPS")
    i = 5
    while patch[i:i + 3] != b"EOF":
        o = int.from_bytes(patch[i:i + 3], "big")
        n = int.from_bytes(patch[i + 3:i + 5], "big")
        i += 5
        if n == 0:
            rn = int.from_bytes(patch[i:i + 2], "big")
            r[o:o + rn] = patch[i + 2:i + 3] * rn
            i += 3
        else:
            r[o:o + n] = patch[i:i + n]
            i += n
    if len(patch) != i + 3:
        raise SystemExit("IPS trailer not supported")
    return bytes(r)


def ips_create(src, dst):
    if len(src) != len(dst):
        raise SystemExit("size change")
    out = bytearray(b"PATCH")
    i = 0
    n = len(src)
    while i < n:
        if src[i] == dst[i]:
            i += 1
            continue
        j = i
        while j < n and j - i < 0xFFFF and src[j] != dst[j]:
            j += 1
        o = i
        if o == 0x454F46:
            o -= 1
        out += o.to_bytes(3, "big") + (j - o).to_bytes(2, "big") + dst[o:j]
        i = j
    out += b"EOF"
    return bytes(out)


def varint(v):
    out = bytearray()
    while True:
        x = v & 0x7F
        v >>= 7
        if v == 0:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        v -= 1


def bps_create(src, dst):
    out = bytearray(b"BPS1") + varint(len(src)) + varint(len(dst)) + varint(0)
    n = len(dst)
    i = 0
    while i < n:
        same = i < len(src) and src[i] == dst[i]
        j = i
        while j < n and (j < len(src) and src[j] == dst[j]) == same:
            j += 1
        if same:
            out += varint(((j - i - 1) << 2) | 0)
        else:
            out += varint(((j - i - 1) << 2) | 1) + dst[i:j]
        i = j
    out += zlib.crc32(src).to_bytes(4, "little") + zlib.crc32(dst).to_bytes(4, "little")
    out += zlib.crc32(bytes(out)).to_bytes(4, "little")
    return bytes(out)


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("games", nargs="+")
    ap.add_argument("--work", required=True)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    report = {}
    for g in a.games:
        t = TARGETS[g]
        cfg = choices.GAMES[g]
        clean = open(cfg["clean"], "rb").read()
        kind, path = t["base"]
        base_patch = open(os.path.join(COMP, path), "rb").read()
        unc = ips_apply(clean, base_patch) if kind == "ips" else bpsref.apply(clean, base_patch)[0]
        r = choices.build(g, os.path.join(a.work, "build"))
        for s in r["sites"]:
            o = int(s["rom"], 16)
            post = bytes.fromhex(s["post"])
            if unc[o:o + len(post)] != clean[o:o + len(post)]:
                raise SystemExit("%s: the Un-Nerf already changes 0x%X (%s)" % (g, o, s["what"]))
        final = choices.apply(unc, r["sites"])
        rep = {"clean": sha1(clean), "unnerf": sha1(unc), "result": {"sha1": sha1(final), "crc32": "%08X" % zlib.crc32(final),
                                                                 "size": len(final)}, "sites": len(r["sites"]), "files": {}}
        with open(os.path.join(a.work, "takeall-%s.json" % g), "w") as f:
            json.dump(r, f, indent=1)
        for fmt, rel in t["out"]:
            tmp = os.path.join(a.work, "%s.%s" % (g, fmt))
            if fmt == "ips":
                p = ips_create(clean, final)
                if ips_apply(clean, p) != final:
                    raise SystemExit("ips round trip")
            elif fmt == "bps":
                p = bps_create(clean, final)
                if bpsref.apply(clean, p)[0] != final:
                    raise SystemExit("bps round trip")
            else:
                cp = os.path.join(a.work, "%s.clean" % g)
                fp = os.path.join(a.work, "%s.final" % g)
                open(cp, "wb").write(clean)
                open(fp, "wb").write(final)
                sec = "djw" if fmt == "xdelta-djw" else "none"
                subprocess.run([XDELTA, "-e", "-f", "-9", "-S", sec, "-s", cp, fp, tmp], check=True)
                chk = tmp + ".out"
                subprocess.run([XDELTA, "-d", "-f", "-s", cp, tmp, chk], check=True)
                if open(chk, "rb").read() != final:
                    raise SystemExit("xdelta round trip")
                os.remove(chk)
                os.remove(cp)
                os.remove(fp)
                p = open(tmp, "rb").read()
            open(tmp, "wb").write(p)
            rep["files"][rel] = {"size": len(p), "sha256": hashlib.sha256(p).hexdigest()}
            if a.write:
                shutil.copyfile(tmp, os.path.join(COMP, rel))
        report[g] = rep
        print(g, json.dumps(rep))
    with open(os.path.join(a.work, "report.json"), "w") as f:
        json.dump(report, f, indent=1)


if __name__ == "__main__":
    main()
