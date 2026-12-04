#!/usr/bin/env python3
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import caps67 as C

VARIANTS = {"both": ["LEVEL255", "EVTOTAL"], "level": ["LEVEL255"], "ev": ["EVTOTAL"], "neither": []}


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def files_under(d):
    out = {}
    for root, _, fs in os.walk(d):
        for f in fs:
            p = os.path.join(root, f)
            out[os.path.relpath(p, d)] = open(p, "rb").read()
    return out


def main(out_root, sigs_path):
    sigs = json.load(open(sigs_path))
    man = json.load(open(os.path.join(C.Q7, "manifest.json")))
    recs = [r for r in man["built"] if r["variant"] == C.Q7_VARIANT and r["key"] in C.FAMILY]
    ctx = C.Ctx()
    fails = 0
    checked = 0
    for vname, blocks in VARIANTS.items():
        for r in recs:
            key, label, tid = r["key"], r["label"], r["titleId"]
            game = C.NAMES[C.GAME_OF.get(key, key)]
            q7 = files_under(os.path.join(C.WORK, r["layeredfs"]))
            mine = files_under(os.path.join(out_root, vname, label, tid))
            errs = []
            if vname == "neither":
                if q7 != mine:
                    errs.append("neither differs from q7")
            source = ctx.source_code(key)
            code = C.ips_apply(source, mine["exefs/code.ips"])
            q7code = C.ips_apply(source, q7["exefs/code.ips"])
            rows = [s for s in sigs if s["game"] == game and s["revision"] == label]
            for s in rows:
                if s["where"] == "exefs/code.bin":
                    o = int(s["offset"], 16)
                    want = s["patched_hex"] if s["block"] in blocks else s["retail_hex"]
                    if code[o:o + 4].hex() != want:
                        errs.append("code %s %s: %s, want %s" % (s["block"], s["offset"], code[o:o + 4].hex(), want))
            allowed = {int(s["offset"], 16) for s in rows if s["where"] == "exefs/code.bin" and s["block"] in blocks}
            if len(code) != len(q7code):
                errs.append("code size changed")
            else:
                for c in range(0, len(code), 4096):
                    if code[c:c + 4096] == q7code[c:c + 4096]:
                        continue
                    bad = [i for i in range(c, min(c + 4096, len(code))) if code[i] != q7code[i] and (i & ~3) not in allowed]
                    if bad:
                        errs.append("code byte %X changed outside the signature rows" % bad[0])
                        break
            for rel, data in mine.items():
                if not rel.startswith("romfs_ext/"):
                    continue
                name = rel[len("romfs_ext/"):]
                base_name = name[:-4]
                if rel in q7 and q7[rel] == data:
                    continue
                srcp, _ = ctx.romfs_file(key, base_name)
                src = open(srcp, "rb").read()
                res = C.apply_patch_file(src, os.path.join(out_root, vname, label, tid, rel))
                if base_name == C.GROWTH[C.GAME_OF.get(key, key)]:
                    g = C.garc_parse(res)
                    for curve, f in enumerate(g["files"]):
                        t = struct.unpack("<256I", f)
                        if any(t[n] != C.growth_formula(curve, n) for n in range(2, 256)):
                            errs.append("growth curve %d wrong" % curve)
                    continue
                for s in rows:
                    if s["where"] == "romfs/" + base_name:
                        o = int(s["offset"], 16)
                        want = s["patched_hex"] if s["block"] in blocks else s["retail_hex"]
                        if res[o:o + 4].hex() != want:
                            errs.append("%s %s %s: %s, want %s" % (base_name, s["block"], s["offset"], res[o:o + 4].hex(), want))
            for s in rows:
                w = s["where"]
                if w.startswith("romfs/") and s["block"] in blocks:
                    nm = w[len("romfs/"):]
                    if not any(k in mine for k in ("romfs_ext/" + nm + ".ips", "romfs_ext/" + nm + ".bps")):
                        errs.append("missing patch for " + nm)
            extra = set(mine) - set(q7)
            for e in extra:
                nm = e[len("romfs_ext/"):-4] if e.startswith("romfs_ext/") else e
                if not any(s["where"] == "romfs/" + nm and s["block"] in blocks for s in rows):
                    errs.append("unexpected file " + e)
            checked += 1
            if errs:
                fails += 1
                print("FAIL %-7s %-5s %-5s %s" % (vname, key, label, "; ".join(errs[:4])))
            else:
                print("ok   %-7s %-5s %-5s files %d" % (vname, key, label, len(mine)))
    print("checked %d outputs, %d failures" % (checked, fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
