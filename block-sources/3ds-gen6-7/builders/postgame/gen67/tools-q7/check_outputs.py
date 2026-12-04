#!/usr/bin/env python3
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gen67_defs as D
from build_postgame import ips_apply, ips_records, CLEAN, INPUTS, BASE, QR_PATCH

fails = []


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def need(cond, msg):
    if not cond:
        fails.append(msg)
    return cond


def base_code(key):
    t = D.TARGETS[key]
    if t["source"]["kind"] == "clean":
        return open(os.path.join(CLEAN, t["game"] + ".code.bin"), "rb").read()
    return open(os.path.join(INPUTS, key + ".code.bin"), "rb").read()


def text_end(key):
    t = D.TARGETS[key]
    if t["source"]["kind"] == "clean":
        return json.load(open(os.path.join(CLEAN, "meta.json")))[t["game"]]["text"][1]
    return json.load(open(os.path.join(INPUTS, "meta.json")))[key]["text"][1]


def main(out):
    m = json.load(open(os.path.join(out, "manifest.json")))
    n = 0
    for r in m["built"]:
        k = "%s %s" % (r["key"], r["variant"])
        base = base_code(r["key"])
        need(sha1(base) == r["base_code_sha1"], "%s: base SHA-1 changed" % k)
        ips = open(os.path.join(WORK, r["layeredfs_code_ips"]), "rb").read()
        need(sha1(ips) == r["layeredfs_code_ips_sha1"], "%s: code.ips SHA-1 differs from the manifest" % k)
        for off, data in ips_records(ips):
            need(off + len(data) <= len(base), "%s: IPS record %X runs past the code end" % (k, off))
        full = ips_apply(base, ips)
        need(len(full) == len(base), "%s: code size changed" % k)
        need(sha1(full) == r["result_code_sha1"], "%s: code.ips does not give the recorded result" % k)
        plain = ips_apply(base, open(os.path.join(WORK, r["plain_ips"]), "rb").read())
        need(sha1(plain) == r["plain_result_code_sha1"], "%s: plain IPS does not give the recorded result" % k)
        if r.get("feature_ips"):
            t = D.TARGETS[r["key"]]
            un_ips = open(os.path.join(D.UNNERF_ROOT, t["unnerf"], "exefs", "code.ips"), "rb").read()
            un = ips_apply(base, un_ips)
            need(sha1(un) == r["unnerf_code_sha1"], "%s: Un-Nerf result changed" % k)
            feat = ips_apply(un, open(os.path.join(WORK, r["feature_ips"]), "rb").read())
            need(feat == full, "%s: feature IPS on the Un-Nerf code is not the full result" % k)
        te = text_end(r["key"])
        page_end = (te + 0xFFF) & ~0xFFF
        cave = int(r["cave"], 16)
        need(te + BASE <= cave and cave + r["cave_size"] <= page_end + BASE, "%s: cave outside the text page" % k)
        for h in r["hooks"]:
            at = int(h["at"], 16)
            to = int(h["to"], 16)
            w = struct.unpack_from("<I", full, at - BASE)[0]
            need(w >> 24 == 0xEA, "%s: %s hook is not a branch" % (k, h["function"]))
            dest = at + 8 + ((w & 0xFFFFFF) << 2 if not w & 0x800000 else ((w & 0xFFFFFF) - 0x1000000) << 2)
            need(dest == to and cave <= to < cave + r["cave_size"], "%s: %s hook goes to %X" % (k, h["function"], dest))
        fns = {h["function"] for h in r["hooks"]}
        want_wptr = D.wptr_list(r["gameKey"], r.get("optin", False))
        need(bool(want_wptr) == ("GetEventWorkPtr" in fns), "%s: GetEventWorkPtr hook presence does not match the rules" % k)
        need(len(r.get("work_ptr_rules", [])) == len(want_wptr), "%s: work pointer rule count differs" % k)
        want_cl = D.chk_clear_list(r["gameKey"])
        need(len(r.get("check_clear_rules", [])) == len(want_cl), "%s: clear-on-check rule count differs" % k)
        for f, w in want_cl:
            need(f in {x["id"] for x in r["recur_flags"]}, "%s: clear-on-check flag %d is not a recur flag" % (k, f))
        if r.get("optin"):
            need(r["variant"] == "all-optin", "%s: opt-in rules outside the all-optin variant" % k)
        for q in r.get("qr_checks", []):
            at = int(q["at"], 16) - BASE
            need(full[at:at + 8] == QR_PATCH, "%s: QR check %s not patched" % (k, q["name"]))
            const = struct.pack("<Q", int(q["const"], 16))
            need(full[at + 0x28:at + 0x30] == const, "%s: QR check %s has lost its constant" % (k, q["name"]))
        diff = [i for i in range(te, len(base)) if full[i] != base[i] and not (cave - BASE <= i < cave - BASE + r["cave_size"])]
        if r.get("unnerf"):
            t = D.TARGETS[r["key"]]
            un_ips = open(os.path.join(D.UNNERF_ROOT, t["unnerf"], "exefs", "code.ips"), "rb").read()
            un = ips_apply(base, un_ips)
            diff = [i for i in diff if full[i] != un[i]]
        need(not diff, "%s: %d byte(s) outside .text changed (first %X)" % (k, len(diff), (diff[0] + BASE) if diff else 0))
        for rel in r["romfs_ext_copied"]:
            t = D.TARGETS[r["key"]]
            a = open(os.path.join(WORK, r["layeredfs"], rel), "rb").read()
            b = open(os.path.join(D.UNNERF_ROOT, t["unnerf"], rel), "rb").read()
            need(a == b, "%s: %s is not the Un-Nerf file" % (k, rel))
        n += 1
    for r in m.get("same_code_hacks", []):
        k = "%s %s" % (r["key"], r["variant"])
        ips = open(os.path.join(WORK, r["layeredfs_code_ips"]), "rb").read()
        need(sha1(ips) == r["layeredfs_code_ips_sha1"], "%s: code.ips differs" % k)
        base = open(os.path.join(CLEAN, r["gameKey"] + ".code.bin"), "rb").read()
        need(sha1(ips_apply(base, ips)) == r["result_code_sha1"], "%s: result differs" % k)
        need(not os.path.isdir(os.path.join(WORK, r["layeredfs"], "romfs_ext")), "%s: has romfs_ext" % k)
        n += 1
    need("pending_values" in m and "optin_questions" in m, "manifest lacks pending_values or optin_questions")
    tbl = os.path.join(out, "gen67-reset-table.json")
    if os.path.isfile(tbl):
        d = json.load(open(tbl, encoding="utf-8"))
        need(len(d["games"]) == 8, "reset table: %d games" % len(d["games"]))
        for gb in d["games"]:
            need("pendingValues" in gb, "reset table %s: no pendingValues" % gb["key"])
            ids = [(e["kind"], e.get("id")) for e in gb["resets"] if e.get("kind") in ("flag", "work")]
            need(len(ids) == len(set(ids)), "reset table %s: duplicate flag/work rows" % gb["key"])
    for f in fails:
        print("FAIL", f)
    print("checked %d outputs, %d failure(s), %d refused at build" % (n, len(fails), len(m.get("refused", []))))
    return 1 if fails or m.get("refused") else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(WORK, "out-q7")))
