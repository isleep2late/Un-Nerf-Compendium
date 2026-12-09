#!/usr/bin/env python3
import argparse, hashlib, json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDERS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(BUILDERS, "postgame", "gen67", "tools-q7"))
sys.path.insert(0, os.path.join(BUILDERS, "pcevents-gen7"))
import pcevents7 as PCE
import bps

BASE = 0x100000
PAGE = 0x1000


class Refused(Exception):
    pass


def proc_end(exh):
    daddr, dpages, dsize, bss = struct.unpack_from("<4I", exh, 0x30)
    return daddr + dpages * PAGE + ((bss + PAGE - 1) & ~(PAGE - 1)), daddr + dsize + bss


def sites(clean, end):
    W = struct.unpack_from("<%dI" % (len(clean) // 4), clean)
    out = []
    for i, w in enumerate(W):
        if w != end:
            continue
        a = BASE + 4 * i
        users = []
        for j in range(max(0, i - 1024), i):
            x = W[j]
            if x & 0x0F7F0000 == 0x051F0000 and (x >> 23) & 1 and BASE + 4 * j + 8 + (x & 0xFFF) == a:
                users.append(j)
        if not users:
            continue
        if not any((struct.unpack_from("<I", clean, 4 * j + o)[0] & 0x0FE00FFF) == 0x02600302 for j in users for o in range(0, 20, 4)):
            continue
        out.append(4 * i)
    return out


def edit(k, clean, cur, exh, aza, luma):
    raw0 = proc_end(exh)[1]
    end0 = (raw0 + PAGE - 1) & ~(PAGE - 1)
    end_a = proc_end(aza)[0]
    end_l = proc_end(luma)[0]
    new_end = max(end_a, end_l, (BASE + len(cur) + PAGE - 1) & ~(PAGE - 1))
    s = sites(clean, end0)
    if len(s) != 3:
        raise Refused("%s: %d CRO mapping sites for 0x%X" % (k, len(s), end0))
    out = bytearray(cur)
    for o in s:
        v = struct.unpack_from("<I", cur, o)[0]
        if v != end0 and v % PAGE:
            raise Refused("%s: site 0x%X holds 0x%X" % (k, BASE + o, v))
        struct.pack_into("<I", out, o, new_end)
    return bytes(out), dict(clean_end="0x%X" % end0, new_end="0x%X" % new_end, sites=["0x%X" % (BASE + o) for o in s])


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--inputs", default=PCE.INPUTS)
    ap.add_argument("--work", required=True)
    ap.add_argument("--keys", default=",".join(PCE.KEYS))
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    os.makedirs(a.work, exist_ok=True)
    rep = []
    for k in a.keys.split(","):
        tree = PCE.tree_of(a.repo, k)
        clean = PCE.clean_code(a.inputs, k)
        exh = PCE.clean_exh(a.inputs, k)
        aza = bps.apply(exh, open(os.path.join(tree, "exheader.bin.bps"), "rb").read())
        luma = bps.apply(exh, open(os.path.join(tree, "luma", "exheader.bin.bps"), "rb").read())
        p = os.path.join(tree, "exefs", "code.ips")
        cur = PCE.ips_apply_grow(clean, open(p, "rb").read())
        new, info = edit(k, clean, cur, exh, aza, luma)
        ips = PCE.ips_make_grow(clean, new)
        if PCE.ips_apply_grow(clean, ips) != new:
            raise Refused("%s: IPS round trip" % k)
        info.update(key=k, code_sha1=hashlib.sha1(new).hexdigest(), ips_sha1=hashlib.sha1(ips).hexdigest())
        if not a.dry:
            open(p, "wb").write(ips)
        rep.append(info)
        print(k, info["clean_end"], info["new_end"], info["sites"], info["code_sha1"], info["ips_sha1"], flush=True)
    json.dump(rep, open(os.path.join(a.work, "romap7.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
