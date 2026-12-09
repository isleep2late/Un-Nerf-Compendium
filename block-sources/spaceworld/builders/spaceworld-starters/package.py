import glob, hashlib, json, os, sys
C = "/home/gyarados/AI/is2l-cloud/results-logs/v106/comp-gb"
S = sys.argv[1] if len(sys.argv) > 1 else "/home/gyarados/AI/is2l-cloud/results-logs/v106/gb/sw2"
sys.path.insert(0, C + "/gen1_rgb_jp/tools")
import patchlib as P
sha1 = lambda b: hashlib.sha1(b).hexdigest()
ROMS = [("jp", "pokegold-spaceworld-debug-correctheader"), ("jp", "pokesilver-spaceworld-debug-correctheader"),
        ("jp", "pokegold-spaceworld-correctheader"), ("jp", "pokesilver-spaceworld-correctheader"),
        ("en", "pokegold-spaceworld-correctheader")]
rows = []
for tree, stem in ROMS:
    base = open("%s/out/%s-off/%s.gb" % (S, tree, stem), "rb").read()
    on = open("%s/out/%s-st/%s.gb" % (S, tree, stem), "rb").read()
    d = glob.glob("%s/addons/*space-world*-%s" % (C, sha1(base)[:8]))
    assert len(d) == 1, (stem, sha1(base))
    d = d[0]
    ips = P.ips_make(base, on)
    assert P.ips_apply(base, ips)[0] == on
    bps = P.bps_make(base, on)
    assert P.bps_apply(base, bps)[0] == on
    l255 = open(d + "/LEVEL255.ips", "rb").read()
    allb = open("%s/out/%s-all/%s.gb" % (S, tree, stem), "rb").read()
    both = bytearray(P.ips_apply(P.ips_apply(base, l255)[0], ips)[0])
    diff = [i for i in range(len(allb)) if both[i] != allb[i]]
    assert all(i in (0x14E, 0x14F) for i in diff), [hex(i) for i in diff[:8]]
    open(d + "/STARTERS.ips", "wb").write(ips)
    rows.append({"addon_folder": os.path.basename(d), "base_sha1": sha1(base), "STARTERS.ips_sha1": sha1(ips),
                 "result_sha1": sha1(on), "LEVEL255_plus_STARTERS_sha1": sha1(allb), "STARTERS.bps_sha1": sha1(bps),
                 "stack_with_LEVEL255": "byte-identical to the all-on build except the 2 global checksum bytes" if diff else "byte-identical"})
json.dump(rows, open(S + "/starters-proof.json", "w"), indent=1)
print(json.dumps(rows, indent=1))
