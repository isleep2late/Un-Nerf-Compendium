#!/usr/bin/env python3
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/v104-draft/hack-unnerf/tools/ctr")
sys.path.insert(0, HERE)
from ctr import Ncch, blz_decompress
import gen67_defs as D

OUT = os.path.join(WORK, "code-q2")


def align(x, a):
    return (x + a - 1) & ~(a - 1)


def cia_ncch_base(f):
    f.seek(0)
    h = f.read(0x20)
    hs, _t, _v, cert, tik, tmd, meta = struct.unpack_from("<IHHIIII", h, 0)
    if hs != 0x2020:
        raise SystemExit("not a CIA")
    cert_off = align(hs, 64)
    tik_off = align(cert_off + cert, 64)
    tmd_off = align(tik_off + tik, 64)
    return align(tmd_off + tmd, 64)


def from_cia(path):
    with open(path, "rb") as f:
        base = cia_ncch_base(f)
        n = Ncch(f, base)
        if not n.nocrypto:
            raise SystemExit("%s is encrypted" % path)
        code, _raw = n.code()
        return code, dict(tid="%016X" % n.tid, version=n.version, remaster=n.remaster,
                          text=list(n.text), ro=list(n.ro), data=list(n.data), bss=n.bss)


def from_codebin(path, compressed):
    raw = open(path, "rb").read()
    return blz_decompress(raw) if compressed else raw


def main():
    os.makedirs(OUT, exist_ok=True)
    clean_meta = json.load(open(os.path.join(WORK, "code-clean", "meta.json")))
    meta = {}
    for key, t in D.TARGETS.items():
        src = t["source"]
        if src["kind"] == "clean":
            continue
        if src["kind"] == "cia":
            code, m = from_cia(src["path"])
        else:
            code = from_codebin(src["path"], src.get("compressed", False))
            base = clean_meta[t["game"]]
            m = dict(tid=base["tid"], version=None, remaster=base["remaster"], text=base["text"],
                     ro=base["ro"], data=base["data"], bss=base["bss"])
            if len(code) != base["size"]:
                m["size_note"] = "hack code is %d bytes, clean is %d" % (len(code), base["size"])
        sha = hashlib.sha1(code).hexdigest()
        m["size"] = len(code)
        m["sha1"] = sha
        m["source_name"] = os.path.basename(src["path"])
        want = src.get("sha1")
        if want and not sha.startswith(want):
            m["sha1_mismatch"] = "expected %s" % want
        with open(os.path.join(OUT, key + ".code.bin"), "wb") as f:
            f.write(code)
        meta[key] = m
        print(key, m["tid"], m["size"], sha[:12], m.get("sha1_mismatch", ""))
    with open(os.path.join(OUT, "meta.json"), "w") as f:
        json.dump(meta, f, indent=1)


if __name__ == "__main__":
    main()
