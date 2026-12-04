import hashlib
import json
import os
import sys

W = os.path.dirname(os.path.abspath(__file__))
P = os.path.dirname(W)
sys.path.insert(0, os.path.join(P, "frlg", "hack-unnerf", "tools"))
sys.path.insert(0, W)
import romio
import caps

O = os.path.join(W, "out-c1")
GAMES = ["fr", "lg", "ruby", "sapphire", "emerald"]
COMBOS = ["both", "level255", "evtotal", "neither"]
NEWEST_FULL = {
    ("fr", "unnerf"): os.path.join(P, "frlg", "out-q4", "fr", "firered-usa-r0+unnerf+choices.ips"),
    ("lg", "unnerf"): os.path.join(P, "frlg", "out-q4", "lg", "leafgreen-usa-r0+unnerf+choices.ips"),
    ("ruby", "unnerf"): os.path.join(P, "ruby-sapphire", "out-q3", "ruby-en-r0+unnerf+choices.full.ips"),
    ("ruby", "unnerf-published"): os.path.join(P, "ruby-sapphire", "out-q3", "ruby-en-r0+unnerf-published+choices.full.ips"),
    ("sapphire", "unnerf"): os.path.join(P, "ruby-sapphire", "out-q3", "sapphire-en-r0+unnerf+choices.full.ips"),
    ("sapphire", "unnerf-published"): os.path.join(P, "ruby-sapphire", "out-q3", "sapphire-en-r0+unnerf-published+choices.full.ips"),
    ("emerald", "unnerf"): os.path.join(P, "emerald", "out-q4", "Emerald_UnNerf_Full_Hackmons_v3_plus_AllChoices.ips"),
}


def sha(b):
    return hashlib.sha1(b).hexdigest()


def rd(p):
    with open(p, "rb") as f:
        return f.read()


lines = []
fails = []


def ok(name, cond, extra=""):
    lines.append("%s %s %s" % ("PASS" if cond else "FAIL", name, extra))
    if not cond:
        fails.append(name)


sums = []
sigs = []
for g in GAMES:
    clean = rd(caps.GAMES[g]["clean"])
    reps = {}
    for c in COMBOS:
        rp = os.path.join(O, c, g, "caps-report.json")
        if not os.path.exists(rp):
            ok("%s %s report" % (g, c), False)
            continue
        reps[c] = json.load(open(rp))
    for c, r in reps.items():
        d = os.path.join(O, c, g)
        for bk, e in r["outputs"].items():
            base = rd(e["base"])
            tag = "%s %s %s" % (g, c, bk)
            if c == "neither":
                ok(tag + " no blocks = newest build", e["resultSha1"] == e["baseSha1"] == sha(base), e["baseSha1"])
                ok(tag + " newest full patch on clean copy", romio.ips_apply(clean, rd(NEWEST_FULL[(g, bk)])) == base,
                   os.path.basename(NEWEST_FULL[(g, bk)]))
                continue
            stem = os.path.basename(e["base"])[:-4] + "+caps"
            rom = rd(os.path.join(d, stem + ".gba"))
            ok(tag + " ROM sha1", sha(rom) == e["resultSha1"], e["resultSha1"])
            ok(tag + " full.ips on clean copy", romio.ips_apply(clean, rd(os.path.join(d, stem + ".full.ips"))) == rom)
            ok(tag + " from-newest.ips on newest build", romio.ips_apply(base, rd(os.path.join(d, stem + ".from-newest.ips"))) == rom)
            ok(tag + " header", caps.hdr_ok(rom))
            ok(tag + " size kept", len(rom) == len(clean))
            ok(tag + " post-game IPS stacks (no overlap)", e.get("postgameOverlap") == [] and e.get("postgameStackedHeader") is True,
               e.get("postgameIps", ""))
            for f in sorted(os.listdir(d)):
                if f.endswith((".gba", ".ips", ".json")):
                    sums.append("%s  %s/%s/%s" % (sha(rd(os.path.join(d, f))), c, g, f))
        if c != "neither" and r.get("recipe"):
            rr = r["recipe"]
            rb = os.path.join(d, "recipe-build")
            stem = caps.GAMES[g]["recipeStem"]
            rrom = rd(os.path.join(rb, stem + ".gba"))
            ok("%s %s recipe g3_inplace" % (g, c), rr["g3_inplace_rc"] == 0 and rr["matches"] and all(rr["checks"].values()))
            ok("%s %s recipe ips on clean copy" % (g, c), romio.ips_apply(clean, rd(os.path.join(rb, stem + ".ips"))) == rrom)
            ok("%s %s recipe ROM = caps ROM" % (g, c), sha(rrom) == r["outputs"]["unnerf"]["resultSha1"])
            for f in sorted(os.listdir(rb)):
                if f.endswith((".gba", ".ips", ".bps")):
                    sums.append("%s  %s/%s/recipe-build/%s" % (sha(rd(os.path.join(rb, f))), c, g, f))
    if all(k in reps for k in ("both", "level255", "evtotal")):
        for bk, e in reps["both"]["outputs"].items():
            base = rd(e["base"])
            stem = os.path.basename(e["base"])[:-4] + "+caps"
            lv = rd(os.path.join(O, "level255", g, stem + ".from-newest.ips"))
            ev = rd(os.path.join(O, "evtotal", g, stem + ".from-newest.ips"))
            both = rd(os.path.join(O, "both", g, stem + ".gba"))
            ok("%s %s level255 then evtotal = both" % (g, bk), romio.ips_apply(romio.ips_apply(base, lv), ev) == both)
            ok("%s %s evtotal then level255 = both" % (g, bk), romio.ips_apply(romio.ips_apply(base, ev), lv) == both)
        sigs += reps["both"]["signatures"]
seen = set()
uniq = []
for s in sigs:
    k = json.dumps(s, sort_keys=True)
    if k not in seen:
        seen.add(k)
        uniq.append(s)
with open(os.path.join(W, "caps-signatures.json"), "w") as f:
    json.dump(uniq, f, indent=1)
    f.write("\n")
lines.append("signatures %d rows -> caps-signatures.json %s" % (len(uniq), sha(rd(os.path.join(W, "caps-signatures.json")))))
lines.append("GATE %s" % ("PASS" if not fails else "FAIL " + ", ".join(fails)))
with open(os.path.join(O, "SHA1SUMS"), "w") as f:
    f.write("\n".join(sorted(set(sums), key=lambda x: x[42:])) + "\n")
with open(os.path.join(W, "gate.out"), "w") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))
sys.exit(1 if fails else 0)
