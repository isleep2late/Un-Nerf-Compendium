import argparse, hashlib, json, os, shutil, sys, zlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import patchlib as P
import freespace

ap = argparse.ArgumentParser()
ap.add_argument("--clean", required=True)
ap.add_argument("--jp-build", required=True)
ap.add_argument("--en-base", required=True)
ap.add_argument("--en-unnerf", required=True)
ap.add_argument("--out", default=os.path.join(HERE, ".."))
a = ap.parse_args()
C, O = a.clean, a.out

def h(d):
    return {"size": len(d), "sha1": hashlib.sha1(d).hexdigest(), "crc32": "%08x" % zlib.crc32(d)}

TR = "Pocket Monsters - %s (English translation) [pocketrgb-en v1.0.1 5ca72647]"
JP = "Pocket Monsters - %s (Japan) (SGB Enhanced)"
CLEAN = {
    "midori_jp": JP % "Midori" + ".gb",
    "ao_jp": JP % "Ao" + ".gb",
    "red_tr": TR % "Red" + ".gbc",
    "green_tr": TR % "Green" + ".gbc",
    "blue_tr": TR % "Blue" + ".gbc",
    "usa_red": "Pokemon - Red Version (USA, Europe) (SGB Enhanced).gb",
    "usa_blue": "Pokemon - Blue Version (USA, Europe) (SGB Enhanced).gb",
}
OUTROM = {
    "midori_jp_unnerf": (os.path.join(a.jp_build, "midori", JP % "Midori" + " [Un-Nerf].gb"), JP % "Midori" + " [Un-Nerf].gb"),
    "ao_jp_unnerf": (os.path.join(a.jp_build, "ao", JP % "Ao" + " [Un-Nerf].gb"), JP % "Ao" + " [Un-Nerf].gb"),
    "red_en_unnerf": (os.path.join(a.en_unnerf, "pocketred.gbc"), TR % "Red" + " [Un-Nerf].gbc"),
    "green_en_unnerf": (os.path.join(a.en_unnerf, "pocketgreen.gbc"), TR % "Green" + " [Un-Nerf].gbc"),
    "blue_en_unnerf": (os.path.join(a.en_unnerf, "pocketblue.gbc"), TR % "Blue" + " [Un-Nerf].gbc"),
}
PATCHES = [
    ("Midori_UnNerf", "midori_jp", "midori_jp_unnerf", True),
    ("Ao_UnNerf", "ao_jp", "ao_jp_unnerf", True),
    ("Midori_UnNerf_English", "midori_jp", "green_en_unnerf", False),
    ("Ao_UnNerf_English", "ao_jp", "blue_en_unnerf", False),
    ("Aka_UnNerf_English_from_translation", "red_tr", "red_en_unnerf", True),
    ("Midori_UnNerf_English_from_translation", "green_tr", "green_en_unnerf", True),
    ("Ao_UnNerf_English_from_translation", "blue_tr", "blue_en_unnerf", True),
    ("Aka_UnNerf_English_from_USA_Red", "usa_red", "red_en_unnerf", False),
    ("Midori_UnNerf_English_from_USA_Blue", "usa_blue", "green_en_unnerf", False),
    ("Ao_UnNerf_English_from_USA_Blue", "usa_blue", "blue_en_unnerf", False),
]
os.makedirs(os.path.join(O, "bps"), exist_ok=True)
os.makedirs(os.path.join(O, "roms"), exist_ok=True)
info = {"inputs": {}, "outputs": {}, "patches": {}}
data = {}
for k, name in CLEAN.items():
    data[k] = open(os.path.join(C, name), "rb").read()
    info["inputs"][k] = dict(h(data[k]), name=name)
for k, (p, name) in OUTROM.items():
    data[k] = open(p, "rb").read()
    shutil.copyfile(p, os.path.join(O, "roms", name))
    info["outputs"][k] = dict(h(data[k]), name=name)
for g in ("red", "green", "blue"):
    assert open(os.path.join(a.en_base, "pocket%s.gbc" % g), "rb").read() == data[g + "_tr"]
for name, src, dst, want_ips in PATCHES:
    x, y = data[src], data[dst]
    e = {"input": src, "output": dst}
    bp = P.bps_make(x, y)
    o1, stats = P.bps_apply(x, bp)
    assert o1 == y, name
    open(os.path.join(O, "bps", name + ".bps"), "wb").write(bp)
    e["bps"] = {"size": len(bp), "sha256": hashlib.sha256(bp).hexdigest(), "source_read": stats[0], "literal": stats[1], "source_copy": stats[2], "target_copy": stats[3]}
    if want_ips:
        ip = P.ips_make(x, y)
        o1, recs = P.ips_apply(x, ip)
        assert o1 == y, name
        open(os.path.join(O, name + ".ips"), "wb").write(ip)
        e["ips"] = {"size": len(ip), "records": recs, "sha256": hashlib.sha256(ip).hexdigest()}
    e["changed_bytes"] = sum(1 for p, q in zip(x, y) if p != q) + abs(len(y) - len(x))
    info["patches"][name] = e
    print(name, e)
addrs = {}
for k in ("midori", "ao"):
    d = os.path.join(a.jp_build, k)
    info["jp_" + k] = json.load(open(os.path.join(d, "info.json")))
    addrs[k] = json.load(open(os.path.join(d, "addresses.json")))
    shutil.copyfile(os.path.join(d, "addrs.inc"), os.path.join(O, "source", k + "_addrs.inc"))
    shutil.copyfile(os.path.join(d, "unnerf.sym"), os.path.join(O, "source", k + "_unnerf_new_code.sym"))
json.dump(addrs, open(os.path.join(O, "tests", "jp_addresses.json"), "w"), indent=1)
info["free_space_evidence"] = freespace.report([os.path.join(C, CLEAN["midori_jp"]), os.path.join(C, CLEAN["ao_jp"])])
json.dump(info, open(os.path.join(O, "info.json"), "w"), indent=1)
for k, v in list(info["inputs"].items()) + list(info["outputs"].items()):
    print(k, v)
