#!/usr/bin/env python3
import hashlib
import json
import os
import sys

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(WORK, "hack-unnerf", "tools"))
import romio

NEW = ("F9", "F10", "F11", "F12", "F13", "F14")
for g, rec, stem in (("fr", "firered-r0", "firered-usa-r0+unnerf+postgame"),
                     ("lg", "leafgreen-r0", "leafgreen-usa-r0+unnerf+postgame")):
    r = json.load(open(os.path.join(WORK, "recipes", rec + "-postgame.json")))
    new = open(os.path.join(WORK, "out", g, stem + ".gba"), "rb").read()
    parent = bytearray(new)
    for f in r["features"]:
        if f["id"].split("-")[0] in NEW:
            for s in f["sites"]:
                o = int(s["rom"], 16)
                pre = bytes.fromhex(s["pre"])
                parent[o:o + len(pre)] = pre
    ps = hashlib.sha1(parent).hexdigest()
    if ps != r["postgame"]["parentResultSha1"]:
        raise SystemExit("%s: reverting the postgame sites gives %s, not the Un-Nerf result %s" % (g, ps, r["postgame"]["parentResultSha1"]))
    ips = romio.ips_make(bytes(parent), new)
    if romio.ips_apply(bytes(parent), ips) != new:
        raise SystemExit("%s: delta IPS round trip failed" % g)
    p = os.path.join(WORK, "out", g, stem + ".from-unnerf.ips")
    open(p, "wb").write(ips)
    print("%s: parent %s, delta IPS %s (%d bytes)" % (g, ps[:12], hashlib.sha1(ips).hexdigest()[:12], len(ips)))
