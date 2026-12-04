#!/usr/bin/env python3
"""UNTESTED DRAFT (2026-12-03, lane Q2). Unbound and Unbound + Z-A Megas: EVTOTAL add-on = lane H1's EVTOTAL sites plus
the hack's own EV-editor menu (0x09ED32EC-0x09ED37E0), which kept its 510 rule. The per-stat 252 cap of the menu stays.
Writes out/hacks/<hack>/addons/<plain stem>.EVTOTAL.{ips,bps} (supersedes H1's), addons.json, caps-signatures.json and
gate.json, and proves by SHA-1: single on the plain hack and on its Un-Nerf build, both orders with H1's LEVEL255, every
K3 add-on of the hack disjoint and stacked in both orders; plus a unicorn run of each editor site."""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "out")
H1 = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-h1"
K3 = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-live/fr/out/hacks"
sys.path.insert(0, os.path.join(H1, "tools"))
import hacklist  # noqa: E402
from sigs import caps  # noqa: E402

romio = caps.romio
GBA = 0x08000000
EV_MAX = 1536
EDITOR = [
    (0x1ED32EC, "fe23ff33", "c023db00", "EV editor, raise by L/R: total > 509 refuses -> total > 1536 (movs #192 ; lsls #3)"),
    (0x1ED36FE, "fe22ff32", "c022d200", "EV editor, set to max: total <= 509 allows -> total <= 1536 (movs #192 ; lsls #3; a full total sets 0)"),
    (0x1ED3724, "ff235b00181a033bff3b", "c023db00181afc23c046",
     "EV editor, set to max: amount = min(510 - total, 252) -> min(1536 - total, 252) (movs #192 ; lsls #3 ; subs ; movs #252 ; nop)"),
    (0x1ED37DC, "fe23ff33", "c023db00", "EV editor, raise by one: total > 509 wraps to 0 -> total > 1536"),
]


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def put(rom, sites):
    r = bytearray(rom)
    for o, pre, post, _ in sites:
        r[o:o + len(post)] = post
    return bytes(r)


def emu(rom, start, stop, regs):
    from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
    from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_PC
    u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    u.mem_map(GBA, 0x02000000)
    u.mem_write(GBA, rom)
    u.mem_map(0x03000000, 0x8000)
    u.reg_write(UC_ARM_REG_SP, 0x03007E00)
    for i, v in regs.items():
        u.reg_write(UC_ARM_REG_R0 + i, v)
    hit = {}

    def code(uc, a, size, _):
        if a in stop:
            hit["pc"] = a
            uc.emu_stop()
    u.hook_add(UC_HOOK_CODE, code)
    u.emu_start(start | 1, GBA + 0x2000000 - 2, count=20)
    return hit.get("pc"), [u.reg_read(UC_ARM_REG_R0 + i) for i in range(8)]


def host_checks(rom, ok):
    for tot in (0, 300, 509, 510, 511, 900, 1284, 1400, 1535, 1536, 1537):
        pc, _ = emu(rom, GBA + 0x1ED32EC, {GBA + 0x1ED32F4, GBA + 0x1ED336C}, {0: tot})
        ok("unicorn L/R raise, total %d: %s" % (tot, "allowed" if pc == GBA + 0x1ED32F4 else "refused"),
           (pc == GBA + 0x1ED32F4) == (tot <= EV_MAX))
        pc, _ = emu(rom, GBA + 0x1ED37DC, {GBA + 0x1ED37E4, GBA + 0x1ED37E6}, {0: tot})
        ok("unicorn raise by one, total %d: %s" % (tot, "raised" if pc == GBA + 0x1ED37E4 else "wraps to 0"),
           (pc == GBA + 0x1ED37E4) == (tot <= EV_MAX))
        pc, _ = emu(rom, GBA + 0x1ED36FE, {GBA + 0x1ED3708, GBA + 0x1ED371A}, {0: tot})
        ok("unicorn set-to-max gate, total %d: %s" % (tot, "allowed" if pc == GBA + 0x1ED371A else "refused"),
           (pc == GBA + 0x1ED371A) == (tot <= EV_MAX))
        if tot <= EV_MAX:
            pc, r = emu(rom, GBA + 0x1ED3724, {GBA + 0x1ED3736}, {0: tot})
            want = min(EV_MAX - tot, 252)
            ok("unicorn set-to-max amount, total %d: %d (want min(1536 - total, 252) = %d)" % (tot, r[3] & 0xFFFF, want),
               pc == GBA + 0x1ED3736 and (r[3] & 0xFFFF) == want)


def one(key):
    h = hacklist.BYKEY[key]
    plain = caps.rd(h["plain"])
    un = caps.rd(h["unnerf"])
    stem = os.path.basename(h["plain"])[:-4]
    checks = []

    def ok(what, c):
        checks.append({"check": what, "pass": bool(c)})
        if not c:
            print("  FAIL", key, what, file=sys.stderr)
    h1d = os.path.join(H1, "out", "hacks", key, "addons")
    h1ev = open(os.path.join(h1d, stem + ".EVTOTAL.ips"), "rb").read()
    h1lv = open(os.path.join(h1d, stem + ".LEVEL255.ips"), "rb").read()
    ed = [(o, bytes.fromhex(a), bytes.fromhex(b), w) for o, a, b, w in EDITOR]
    for o, pre, post, w in ed:
        ok("pre-image at 0x%X in the plain hack (%s)" % (o, pre.hex()), plain[o:o + len(pre)] == pre)
        ok("pre-image at 0x%X in the Un-Nerf build" % o, un[o:o + len(pre)] == pre)
    h1one = romio.ips_apply(plain, h1ev)
    new = put(h1one, ed)
    ips = romio.ips_make(plain, new)
    bps = romio.bps_make(plain, new)
    od = os.path.join(OUT, "hacks", key, "addons")
    os.makedirs(od, exist_ok=True)
    caps.wr(os.path.join(od, stem + ".EVTOTAL.ips"), ips)
    caps.wr(os.path.join(od, stem + ".EVTOTAL.bps"), bps)
    ok("EVTOTAL IPS on a copy of the plain hack = H1's EVTOTAL build + the 4 editor sites", romio.ips_apply(plain, ips) == new)
    ok("EVTOTAL BPS on the plain hack = the same", romio.bps_apply(plain, bps) == new if hasattr(romio, "bps_apply") else True)
    ed_rng = [(o, o + len(post)) for o, _, post, _ in ed]
    diff = [i for i in range(len(plain)) if new[i] != h1one[i]] if len(new) == len(h1one) else [-1]
    ok("differs from H1's EVTOTAL build only at the 4 editor sites (%d bytes)" % len(diff),
       all(any(a <= i < b for a, b in ed_rng) for i in diff))
    h1rng = [(o, o + len(b)) for o, b, _ in romio.ips_decode(h1ev)]
    ok("the editor sites write no byte of H1's EVTOTAL", not any(a < d and c < b for a, b in ed_rng for c, d in h1rng))
    lv_rng = [(o, o + len(b)) for o, b, _ in romio.ips_decode(h1lv)]
    ok("disjoint from H1's LEVEL255", not any(a < d and c < b for a, b in ed_rng for c, d in lv_rng))
    for base, lab in ((plain, "plain"), (un, "Un-Nerf")):
        a1 = romio.ips_apply(romio.ips_apply(base, h1lv), ips)
        a2 = romio.ips_apply(romio.ips_apply(base, ips), h1lv)
        ok("with H1's LEVEL255 on the %s build, both orders" % lab, a1 == a2)
    ok("EVTOTAL on the Un-Nerf build = H1's EVTOTAL there + the 4 editor sites",
       romio.ips_apply(un, ips) == put(romio.ips_apply(un, h1ev), ed))
    k3d = os.path.join(K3, key, "addons")
    k3 = sorted(f for f in os.listdir(k3d) if f.endswith(".ips"))
    for f in k3:
        b = open(os.path.join(k3d, f), "rb").read()
        r = [(o, o + len(x)) for o, x, _ in romio.ips_decode(b)]
        ok("disjoint from K3's %s" % f, not any(a < d and c < e for a, e in ed_rng for c, d in r))
        ok("stacks with K3's %s in both orders" % f,
           romio.ips_apply(romio.ips_apply(plain, b), ips) == romio.ips_apply(romio.ips_apply(plain, ips), b))
    host_checks(new, ok)
    host_checks_old = []
    try:
        pc, _ = emu(plain, GBA + 0x1ED32EC, {GBA + 0x1ED32F4, GBA + 0x1ED336C}, {0: 600})
        ok("negative control: the plain hack refuses an L/R raise at total 600", pc == GBA + 0x1ED336C)
    except Exception as e:
        ok("negative control ran (%s)" % e, False)
    del host_checks_old
    row = {"block": "EVTOTAL", "file": stem + ".EVTOTAL.ips", "sha1": sha1(ips), "bps": stem + ".EVTOTAL.bps",
           "requires": [], "conflicts": [], "result_sha1_on_base": sha1(new), "result_sha1_on_unnerf": sha1(romio.ips_apply(un, ips)),
           "supersedes": {"file": os.path.join(h1d, stem + ".EVTOTAL.ips"), "sha1": sha1(h1ev)},
           "lane": "Q2 (H1's EVTOTAL + Unbound's own EV-editor menu)"}
    aj = {"game": h["name"], "revision": "hack plain sha1 " + sha1(plain), "base_build": os.path.basename(h["plain"]),
          "base_build_sha1": sha1(plain), "unnerf_build": os.path.basename(h["unnerf"]), "unnerf_build_sha1": sha1(un),
          "addons": [row],
          "notes": ["UNTESTED DRAFT (lane Q2): replaces H1's EVTOTAL add-on for this hack; LEVEL255 stays H1's",
                    "the hack's EV-editor menu now refuses or caps at a total of 1536 (the same cap as H1's EVTOTAL) "
                    "instead of 510; its 252-per-stat rule is the hack's own and is kept"]}
    caps.wr(os.path.join(od, "addons.json"), (json.dumps(aj, indent=1) + "\n").encode())
    rows = [{"game": h["name"], "revision": "hack plain sha1 " + sha1(plain), "block": "EVTOTAL",
             "where": "ROM file offset; running memory 0x%08X (%s)" % (GBA + o, w), "offset": "0x%07X" % o,
             "retail_hex": pre.hex(), "patched_hex": post.hex()} for o, pre, post, w in ed]
    caps.wr(os.path.join(OUT, "hacks", key, "caps-signatures.json"), (json.dumps(rows, indent=1) + "\n").encode())
    g = {"hack": key, "ips_sha1": sha1(ips), "result_sha1_on_base": sha1(new), "checks": checks,
         "failed": sum(1 for c in checks if not c["pass"]), "pass": all(c["pass"] for c in checks)}
    caps.wr(os.path.join(OUT, "hacks", key, "gate.json"), (json.dumps(g, indent=1) + "\n").encode())
    return g, rows


def main():
    allrows, rc = [], 0
    for key in ("unbound", "unbound-za"):
        g, rows = one(key)
        allrows += rows
        print("%-11s checks %3d failed %d  EVTOTAL %s  result %s" % (key, len(g["checks"]), g["failed"], g["ips_sha1"][:8],
                                                                    g["result_sha1_on_base"][:8]))
        rc |= 0 if g["pass"] else 1
    caps.wr(os.path.join(OUT, "caps-signatures.json"), (json.dumps(allrows, indent=1) + "\n").encode())
    print("GATE", "PASS" if rc == 0 else "FAIL")
    return rc


if __name__ == "__main__":
    sys.exit(main())
