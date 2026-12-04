"""Lane R1 (UNTESTED DRAFT): SPACEWORLD-LEVEL255 add-ons over the five Space World 1997 [Save] [Un-Nerf] builds. Proves on copies:
the switch-off build = the postgame Un-Nerf output (byte for byte), the IPS and the BPS add-on applied to a copy of that output =
the switch-on build (SHA-1). Writes out/addons/<rom>/{LEVEL255.ips,LEVEL255.bps,addons.json,SHA1SUMS}, out/caps-signatures.json,
out/proof.json. Host only."""
import hashlib, json, os, re, struct, sys
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/v104-draft/isleep2late-Files/tools/unnerf")
import deltalib as D
W = os.path.dirname(os.path.abspath(__file__))
PG = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/spaceworld/postgame"
sha1 = lambda b: hashlib.sha1(b).hexdigest()
ROMS = [
    ("Gold", "Pokemon Gold - Space World 1997 demo (Japan) [Save] [Un-Nerf]", "jp", "pokegold-spaceworld-debug-correctheader", True),
    ("Silver", "Pokemon Silver - Space World 1997 demo (Japan) [Save] [Un-Nerf]", "jp", "pokesilver-spaceworld-debug-correctheader", True),
    ("GoldNonDebug", "Pokemon Gold - Space World 1997 demo (Japan) (non-debug build) [Save] [Un-Nerf]", "jp", "pokegold-spaceworld-correctheader", False),
    ("SilverNonDebug", "Pokemon Silver - Space World 1997 demo (Japan) (non-debug build) [Save] [Un-Nerf]", "jp", "pokesilver-spaceworld-correctheader", False),
    ("GoldEnglish", "Pokemon Gold - Space World 1997 demo (English) [pokegold-spaceworld-en f4abc3d] [Save] [Un-Nerf]", "en", "pokegold-spaceworld-correctheader", True),
]


def ips_make(a, b):
    out, i = bytearray(b"PATCH"), 0
    while i < len(b):
        if a[i] == b[i]:
            i += 1
            continue
        j = i
        while j < len(b) and j - i < 0xFFFF and (a[j] != b[j] or (j + 1 < len(b) and a[j + 1] != b[j + 1])):
            j += 1
        if i == 0x454F46:
            i -= 1
        out += i.to_bytes(3, "big") + (j - i).to_bytes(2, "big") + b[i:j]
        i = j
    return bytes(out + b"EOF")


def ips_apply(src, p):
    t = bytearray(src)
    for off, n, at, val in D.ips_records(p):
        t[off:off + n] = val * n if at is None else p[at:at + n]
    return bytes(t)


def growth_exp(g, n):
    a, b, c, d, e = [(1, 1, 0, 0, 0), (3, 4, 10, 0, 30), (3, 4, 20, 0, 70), (6, 5, -15, 100, 140), (4, 5, 0, 0, 0), (5, 4, 0, 0, 0)][g]
    return a * n ** 3 // b + c * n * n + d * n - e


CAP = [255, 255, 255, 245, 255, 237]
checks, rows, proof = [], [], []


def ok(c, what):
    checks.append({"check": what, "pass": bool(c)})


for g in range(6):
    v = [growth_exp(g, n) for n in range(2, CAP[g] + 1)]
    ok(max(v) < 1 << 24 and all(x < y for x, y in zip(v[30:], v[31:])),
       "growth %d: experience rises to level %d and stays under 2^24 (%d)" % (g, CAP[g], growth_exp(g, CAP[g])))
ok(growth_exp(3, 246) >= 1 << 24 and growth_exp(5, 238) >= 1 << 24, "Medium Slow 246 and Slow 238 would pass 2^24: the caps are the last levels that fit")
for key, game, tree, stem, has_map in ROMS:
    base = open(os.path.join(W, "out", tree + "-off", stem + ".gb"), "rb").read()
    on = open(os.path.join(W, "out", tree + "-on", stem + ".gb"), "rb").read()
    pg = open(os.path.join(PG, tree, stem + ".gb"), "rb").read()
    ok(base == pg, "%s: switch-off build = the postgame Un-Nerf output byte for byte (%s)" % (key, sha1(pg)[:8]))
    ips, bps = ips_make(base, on), D.bps_encode(base, on)
    d = os.path.join(W, "out", "addons", key)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "LEVEL255.ips"), "wb").write(ips)
    open(os.path.join(d, "LEVEL255.bps"), "wb").write(bps)
    r1, r2 = ips_apply(bytes(base), ips), D.bps_apply(bps, bytes(base))
    ok(r1 == on and r2 == on, "%s: LEVEL255 IPS and BPS on a copy of the Un-Nerf build = the switch-on build (%s)" % (key, sha1(on)[:8]))
    ok(len(on) == len(base) and on[0x134:0x14D] == base[0x134:0x14D], "%s: size and header kept" % key)
    nbytes = sum(1 for i in range(len(base)) if base[i] != on[i])
    aj = {"game": game, "revision": "Space World 1997 demo", "rom": key, "base_build": "spaceworld/postgame (%s/%s.gb, Un-Nerf [Save])" % (tree, stem),
          "base_build_sha1": sha1(base), "allblocks_sha1": sha1(on),
          "apply": "Apply LEVEL255.ips (or LEVEL255.bps) to the base build. It is the only add-on block of this game; the header global checksum is part of it.",
          "not_applicable": ["EVTOTAL: Generation 2 uses Stat Experience; there is no 510 total",
                             "REMATCH, FACILITY255, FACILITYHACKMONS: the demo has no Elite Four, Champion or battle facility"],
          "addons": [{"block": "LEVEL255", "file": "LEVEL255.ips", "sha1": sha1(ips), "bps": "LEVEL255.bps", "bps_sha1": sha1(bps),
                      "bytes_changed": nbytes, "requires": [], "conflicts": [],
                      "note": "levels up to 255 (Medium Slow 245, Slow 237: the last levels whose experience fits three bytes); UNC switch DEF UNC_LEVEL255 in constants/battle_constants.asm"}],
          "trailers": [],
          "proofs": [{"blocks": ["LEVEL255"], "source_build_sha1": sha1(on), "applied_sha1": sha1(r1), "applied_bps_sha1": sha1(r2), "match": r1 == r2 == on}],
          "status": "UNTESTED DRAFT, built only, never played"}
    open(os.path.join(d, "addons.json"), "w").write(json.dumps(aj, indent=1) + "\n")
    with open(os.path.join(d, "SHA1SUMS"), "w") as f:
        for fn in ("LEVEL255.ips", "LEVEL255.bps", "addons.json"):
            f.write("%s  %s\n" % (sha1(open(os.path.join(d, fn), "rb").read()), fn))
    syms = {}
    mp = os.path.join(W, "out", "jp-on" if tree == "jp" else "jp-on", ("pokegold-spaceworld-debug-correctheader" if tree == "en" else stem) + ".map")
    for l in open(mp):
        m = re.match(r"\s+\$([0-9a-f]{4}) = (UnNerf\w+|CalcLevel|CalcExpAtLevel|RareCandyEffect|CalcAndPlaceExpBar)$", l)
        if m:
            syms.setdefault(m.group(2), int(m.group(1), 16))
    runs, i = [], 0
    while i < len(base):
        if base[i] != on[i] and i not in (0x14E, 0x14F):
            j = i
            while j < len(base) and base[j] != on[j]:
                j += 1
            runs.append((i, j))
            i = j
        else:
            i += 1
    for s, t in runs[:5]:
        bank, addr = s // 0x4000, (s if s < 0x4000 else 0x4000 + s % 0x4000)
        t = min(t, s + 12)
        rows.append({"game": game, "revision": "Space World 1997 demo", "block": "LEVEL255",
                     "where": "ROM %02X:%04X; running memory bank %02X address $%04X" % (bank, addr, bank, addr),
                     "offset": "0x%06X" % s, "retail_hex": base[s:t].hex(), "patched_hex": on[s:t].hex()})
    proof.append({"rom": key, "base": sha1(base), "on": sha1(on), "ips": sha1(ips), "bps": sha1(bps), "bytes_changed": nbytes, "runs": len(runs)})
    print("%-15s base %s on %s ips %5d B bps %5d B changed %d" % (key, sha1(base)[:8], sha1(on)[:8], len(ips), len(bps), nbytes))
open(os.path.join(W, "out", "caps-signatures.json"), "w").write(json.dumps(rows, indent=1) + "\n")
fails = [c for c in checks if not c["pass"]]
json.dump({"status": "UNTESTED DRAFT", "checks": checks, "roms": proof}, open(os.path.join(W, "out", "proof.json"), "w"), indent=1)
for c in checks:
    print(("PASS " if c["pass"] else "FAIL ") + c["check"])
print("PACKAGE %s: %d checks, %d failed" % ("PASS" if not fails else "FAIL", len(checks), len(fails)))
sys.exit(1 if fails else 0)
