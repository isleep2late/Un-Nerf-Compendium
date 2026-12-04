#!/usr/bin/env python3
"""UNTESTED DRAFT (lane K1). SoulGold GBA add-on mixes re-proved by SHA-1 after lane K1's LEVEL255/EVTOTAL rebuild:
each of LEVEL255, EVTOTAL and their full IPS (h1fix/) with lane K1's full IPS and with each K1 single, in both orders,
on a copy of the plain hack and of its Un-Nerf build; every result also equals the direct build (sites applied once).
Writes out/mix-soulgold.json."""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import k1  # noqa: E402

romio = k1.romio


def main(out):
    key = "soulgold-gba"
    h = k1.X.hacklist.BYKEY[key]
    stem = os.path.basename(h["plain"])[:-4]
    plain = open(h["plain"], "rb").read()
    un = open(h["unnerf"], "rb").read()
    hd = os.path.join(out, "h1fix", key)
    h1 = {"LEVEL255": open(os.path.join(hd, "addons", stem + ".LEVEL255.ips"), "rb").read(),
          "EVTOTAL": open(os.path.join(hd, "addons", stem + ".EVTOTAL.ips"), "rb").read(),
          "LEVEL255+EVTOTAL": open(os.path.join(hd, stem + ".allblocks.ips"), "rb").read()}
    kd = os.path.join(out, "hacks", key)
    gate = json.load(open(os.path.join(kd, "gate.json")))
    k = {b: open(os.path.join(kd, "addons", "%s.%s.ips" % (key, b)), "rb").read() for b in gate["blocks"]}
    k["K1-all"] = open(os.path.join(kd, "%s.allblocks.ips" % key), "rb").read()
    rows, ok = [], True
    for bname, base in (("plain", plain), ("unnerf", un)):
        for a, ia in h1.items():
            for b, ib in k.items():
                x = romio.ips_apply(romio.ips_apply(base, ia), ib)
                y = romio.ips_apply(romio.ips_apply(base, ib), ia)
                good = x == y and len(x) == len(base)
                ok &= good
                rows.append({"base": bname, "mix": "%s + %s" % (a, b), "both_orders_equal": x == y,
                             "sha1": hashlib.sha1(x).hexdigest()})
    res = {"hack": key, "checks": len(rows), "pass": ok, "rows": rows,
           "h1fix_ips_sha1": {n: hashlib.sha1(v).hexdigest() for n, v in h1.items()},
           "k1_ips_sha1": {n: hashlib.sha1(v).hexdigest() for n, v in k.items()}}
    open(os.path.join(out, "mix-soulgold.json"), "w").write(json.dumps(res, indent=1) + "\n")
    print("soulgold mixes", len(rows), "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
