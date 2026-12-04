import hashlib, json, os, sys
P = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame"
sys.path.insert(0, os.path.join(P, "frlg", "hack-unnerf", "tools"))
import romio
def sha(b): return hashlib.sha1(b).hexdigest()
def rd(p): return open(p, "rb").read()
def ips(rom, p):
    r = bytearray(rom); d = rd(p); assert d[:5] == b"PATCH"; i = 5
    while d[i:i+3] != b"EOF":
        o = int.from_bytes(d[i:i+3], "big"); n = int.from_bytes(d[i+3:i+5], "big"); i += 5
        if n == 0:
            rl = int.from_bytes(d[i:i+2], "big"); r[o:o+rl] = d[i+2:i+3] * rl; i += 3
        else:
            r[o:o+n] = d[i:i+n]; i += n
    return bytes(r)
def hdr(rom):
    c = 0
    for b in rom[0xA0:0xBD]: c = (c - b) & 0xFF
    return ((c - 0x19) & 0xFF) == rom[0xBD]
fails = []; lines = []
def check(name, got, want_path):
    w = rd(want_path)
    ok = got == w and hdr(got)
    lines.append("%s %s -> %s %s" % ("PASS" if ok else "FAIL", name, os.path.basename(want_path), sha(got)))
    if not ok: fails.append(name)
def files(paths):
    for p in paths: lines.append("SHA1 %s %s" % (sha(rd(p)), p))
CL = "/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean"
for g, n, rom in (("fr", "firered", "Pokemon - FireRed Version (USA).gba"), ("lg", "leafgreen", "Pokemon - LeafGreen Version (USA).gba")):
    O = os.path.join(P, "frlg", "out-q4", g)
    clean = rd(os.path.join(CL, rom))
    rec = json.load(open(os.path.join(P, "frlg", "hack-unnerf", "recipes", "gen3_frlg", n + "-r0.json")))
    crec = json.load(open(os.path.join(P, "frlg", "recipes", n + "-r0-choices.json")))
    un = bytearray(rd(O + "/%s-usa-r0+unnerf+choices.gba" % n))
    for f in crec["features"]:
        if f["id"].startswith("F19"):
            for s in f["sites"]:
                o = int(s["rom"], 16); un[o:o+len(s["pre"])//2] = bytes.fromhex(s["pre"])
    un = bytes(un)
    lines.append("%s Un-Nerf (choices sites reverted) %s (recipe %s)" % (g, sha(un), rec["result"]["sha1"]))
    if sha(un) != rec["result"]["sha1"]: fails.append(g + " unnerf")
    st = O + "/%s-usa-r0+unnerf+" % n
    check(g + " clean+choices.ips", ips(clean, st + "choices.ips"), st + "choices.gba")
    check(g + " unnerf+choices.from-unnerf.ips", ips(un, st + "choices.from-unnerf.ips"), st + "choices.gba")
    check(g + " clean+postgame.ips", ips(clean, st + "postgame.ips"), st + "postgame.gba")
    check(g + " choices+postgame.from-unnerf.ips", ips(rd(st + "choices.gba"), st + "postgame.from-unnerf.ips"), st + "postgame.gba")
    check(g + " clean+choices.live.ips", ips(clean, st + "choices.live.ips"), st + "choices.live.gba")
    files([st + x for x in ("choices.ips", "choices.bps", "choices.from-unnerf.ips", "choices.live.ips", "choices.gba",
                            "postgame.ips", "postgame.bps", "postgame.from-unnerf.ips", "postgame.live.ips", "postgame.gba")]
          + [os.path.join(P, "frlg", "recipes", n + "-r0-choices.json"), os.path.join(P, "frlg", "recipes", n + "-r0-postgame.json")])
E = os.path.join(P, "emerald")
clean = rd(os.path.join(E, "base", "emerald-clean.gba"))
b3 = ips(clean, os.path.join(E, "base", "3_Emerald_Full_Hackmons_v3.ips"))
O = os.path.join(E, "out-q4")
check("em clean+IPS3+3c", ips(b3, O + "/3c_Emerald_AllChoices.ips"), O + "/Emerald_UnNerf_AllChoices.gba")
check("em clean+3c+IPS3", ips(ips(clean, O + "/3c_Emerald_AllChoices.ips"), os.path.join(E, "base", "3_Emerald_Full_Hackmons_v3.ips")), O + "/Emerald_UnNerf_AllChoices.gba")
check("em clean+AllChoices union", ips(clean, O + "/Emerald_UnNerf_Full_Hackmons_v3_plus_AllChoices.ips"), O + "/Emerald_UnNerf_AllChoices.gba")
check("em AllChoices+IPS4", ips(rd(O + "/Emerald_UnNerf_AllChoices.gba"), O + "/4_Emerald_Postgame_main.ips"), O + "/Emerald_UnNerf_Postgame_main.gba")
check("em clean+postgame union", ips(clean, O + "/Emerald_UnNerf_Full_Hackmons_v3_plus_Postgame_main.ips"), O + "/Emerald_UnNerf_Postgame_main.gba")
files([O + "/" + x for x in ("3c_Emerald_AllChoices.ips", "Emerald_UnNerf_Full_Hackmons_v3_plus_AllChoices.ips", "Emerald_UnNerf_AllChoices.gba",
                              "4_Emerald_Postgame_main.ips", "Emerald_UnNerf_Full_Hackmons_v3_plus_Postgame_main.ips", "Emerald_UnNerf_Postgame_main.gba")])
R = os.path.join(P, "ruby-sapphire")
for v, rom in (("ruby", "Pokemon - Ruby Version (USA).gba"), ("sapphire", "Pokemon - Sapphire Version (USA).gba")):
    clean = rd(os.path.join("/home/gyarados/AI/is2l-cloud/s8-20a-rs-work/in", rom))
    pipe = rd(os.path.join(R, "base", v + "-en-r0+unnerf.gba"))
    pub = ips(clean, os.path.join(R, "base", v.capitalize() + "_UnNerf.published.ips"))
    O = os.path.join(R, "out-q3") + "/" + v + "-en-r0"
    for tag, base in (("+unnerf+", pipe), ("+unnerf-published+", pub)):
        check(v + tag + " clean+choices.full", ips(clean, O + tag + "choices.full.ips"), O + tag + "choices.gba")
        check(v + tag + " base+choices.ips", ips(base, O + ".choices.ips"), O + tag + "choices.gba")
        check(v + tag + " choices+postgame.ips", ips(rd(O + tag + "choices.gba"), O + ".postgame.ips"), O + tag + "postgame.gba")
        check(v + tag + " clean+postgame.full", ips(clean, O + tag + "postgame.full.ips"), O + tag + "postgame.gba")
    files([O + x for x in (".choices.ips", "+unnerf+choices.full.ips", "+unnerf-published+choices.full.ips", "+unnerf+choices.gba",
                           "+unnerf-published+choices.gba", ".postgame.ips", "+unnerf+postgame.full.ips",
                           "+unnerf-published+postgame.full.ips", "+unnerf+postgame.gba", "+unnerf-published+postgame.gba")]
          + [os.path.join(R, "recipes", v + "-r0-choices.json"), os.path.join(R, "recipes", v + "-r0-postgame.json")])
lines.append("GATE %s" % ("PASS" if not fails else "FAIL " + ", ".join(fails)))
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gate.out"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
