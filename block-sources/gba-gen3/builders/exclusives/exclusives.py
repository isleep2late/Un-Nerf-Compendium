#!/usr/bin/env python3
import argparse
import hashlib
import importlib.util
import json
import os
import struct
import subprocess
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
TAKEALL = os.path.join(HERE, "..", "takeall")
spec = importlib.util.spec_from_file_location("build_unc", os.path.join(TAKEALL, "build_unc.py"))
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)
C = B.choices
COMP = B.COMP
GBA = 0x08000000
BASE_REV = "8aa6fdd40"

VERSION = {"sapphire": 1, "ruby": 2, "emerald": 3, "fr": 4, "lg": 5}
FAMILY = {"ruby": "rs", "sapphire": "rs", "emerald": "em", "fr": "frlg", "lg": "frlg"}
HOOK = {"rs": ("CreateWildMon", "30b581b0041c0d1c2404240c"),
        "em": ("CreateWildMon", "f0b583b00004060c0906 0f0e".replace(" ", "")),
        "frlg": ("GenerateWildMon", "70b584b00004040c0906 0e0e".replace(" ", ""))}
CAVE = {"rs": 0x086C3000, "em": 0x08E4A000, "frlg": 0x08C93000}
CAVE_MAX = 0x400
SOURCES = {"ruby": ["sapphire"], "sapphire": ["ruby"], "fr": ["lg"], "lg": ["fr"], "emerald": ["ruby", "sapphire"]}
COUNTS = (("land", 12), ("water", 5), ("rock", 5), ("fish", 10))
RATES = {"land": [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1], "water": [60, 30, 5, 4, 1], "rock": [60, 30, 5, 4, 1],
         "fish": [70, 30, 60, 20, 20, 40, 40, 15, 4, 1]}
ROD = [0, 0, 1, 1, 1, 2, 2, 2, 2, 2]

LEGENDS = {
    "ruby": [("KYOGRE", "sapphire", "CaveOfOrigin_1F", 45, 0), ("LATIAS", "sapphire", "Route120", 40, 1)],
    "sapphire": [("GROUDON", "ruby", "CaveOfOrigin_1F", 45, 0), ("LATIOS", "ruby", "Route120", 40, 1)],
    "emerald": [("LATIAS", "emerald", "Route120", 40, 0), ("LATIOS", "emerald", "Route120", 40, 0)],
    "fr": [], "lg": [],
}


def nm(elf):
    s, r = {}, {}
    for line in subprocess.run(["arm-none-eabi-nm", elf], check=True, capture_output=True, text=True).stdout.splitlines():
        p = line.split()
        if len(p) == 3:
            s.setdefault(p[2], int(p[0], 16))
            r.setdefault(int(p[0], 16), []).append(p[2])
    return s, r


def scan(rom, elf):
    S, R = nm(elf)
    o = lambda a: a - GBA
    u32 = lambda a: struct.unpack_from("<I", rom, o(a))[0]
    nat = S.get("sSpeciesToNationalPokedexNum", S.get("gSpeciesToNationalPokedexNum"))
    natn = lambda sp: struct.unpack_from("<H", rom, o(nat) + 2 * (sp - 1))[0]
    mg = S["gMapGroups"]
    h = S["gWildMonHeaders"]
    maps = []
    while rom[o(h)] != 0xFF:
        grp, num = rom[o(h)], rom[o(h) + 1]
        hdr = u32(u32(mg + 4 * grp) + 4 * num)
        names = [x for x in R.get(hdr, []) if not x.startswith("$")]
        ent = {"key": (grp, num), "name": names[0] if names else "%d.%d" % (grp, num), "mapsec": rom[o(hdr) + 0x14],
               "types": {}}
        for k, (t, c) in enumerate(COUNTS):
            p = u32(h + 4 + 4 * k)
            if p == 0:
                continue
            wp = u32(p + 4)
            slots = []
            for i in range(c):
                a = o(wp) + 4 * i
                sp = struct.unpack_from("<H", rom, a + 2)[0]
                slots.append({"off": a, "min": rom[a], "max": rom[a + 1], "sp": sp, "nat": natn(sp)})
            ent["types"][t] = {"tab": wp, "slots": slots}
        maps.append(ent)
        h += 20
    return maps, S, natn


def species_ids(S, rom, natn):
    rev = {}
    for sp in range(1, 440):
        try:
            n = natn(sp)
        except struct.error:
            break
        if n and n not in rev:
            rev[n] = sp
    return rev


def allspecies(maps):
    out = set()
    for e in maps:
        for t in e["types"].values():
            out |= {s["nat"] for s in t["slots"]}
    return out


def plan(game, maps, others, rev, consts):
    have = allspecies(maps)
    byname = {e["name"]: e for e in maps}
    want = {}
    for src in SOURCES[game]:
        for e in others[src]:
            for t, v in e["types"].items():
                for i, s in enumerate(v["slots"]):
                    if s["nat"] not in have:
                        want.setdefault(s["nat"], {}).setdefault(src, []).append((e["name"], t, i, s))
    choice = {n: max(SOURCES[game], key=lambda src: len({x[0] for x in by.get(src, [])})) for n, by in want.items()}
    groups = {}
    for n, src in choice.items():
        for name, t, i, s in want[n][src]:
            groups.setdefault((name, t), {}).setdefault(n, []).append((i, s, src))
    cur = {}
    secs = {}
    for e in maps:
        for t, v in e["types"].items():
            cur.setdefault(v["tab"], [s["nat"] for s in v["slots"]])
            secs.setdefault(v["tab"], set()).add(e["mapsec"])
    edits = {}
    placed, pending = [], []
    done_tabs = {}

    def elsewhere(n, tab, sec):
        for k, v in cur.items():
            if k != tab and n in v and (sec is None or sec in secs[k]):
                return True
        return False

    def free(tab, t, j, rodset, tier, sec):
        v = cur[tab["tab"]]
        if tab["slots"][j]["off"] in edits or v[j] not in have:
            return False
        if rodset is not None and ROD[j] not in rodset:
            return False
        if tier == 1:
            return v.count(v[j]) > 1
        return elsewhere(v[j], tab["tab"], sec if tier == 2 else None)

    def place(name, t, n, srcs, tier):
        tgt = byname[name]
        tab = tgt["types"][t]
        rodset = {ROD[i] for i, _, _ in srcs} if t == "fish" else None
        cands = [j for j in range(len(tab["slots"])) if free(tab, t, j, rodset, tier, tgt["mapsec"])]
        if not cands:
            return None
        same = [j for j in cands if j in {i for i, _, _ in srcs}]
        j = same[0] if same else min(cands, key=lambda j: (RATES[t][j], -j))
        src_slot = next((s for i, s, _ in srcs if i == j), None)
        if src_slot is None:
            src_slot = next(s for i, s, _ in srcs if t != "fish" or ROD[i] == ROD[j])
        old = tab["slots"][j]
        edits[old["off"]] = bytes([src_slot["min"], src_slot["max"]]) + struct.pack("<H", src_slot["sp"])
        cur[tab["tab"]][j] = n
        rec = {"species": n, "internal": src_slot["sp"], "origin": srcs[0][2], "map": name, "mapsec": tgt["mapsec"],
               "type": t, "slot": j, "rod": ROD[j] if t == "fish" else None, "min": src_slot["min"],
               "max": src_slot["max"], "replaced": old["nat"], "rate": RATES[t][j], "tier": tier}
        placed.append(rec)
        done_tabs.setdefault(tab["tab"], {})[n] = rec
        return rec

    for (name, t), need in sorted(groups.items()):
        tgt = byname.get(name)
        if tgt is None or t not in tgt["types"]:
            for n in need:
                pending.append((name, t, n, None))
            continue
        tab = tgt["types"][t]["tab"]
        for n, srcs in sorted(need.items()):
            if n in done_tabs.get(tab, {}):
                if done_tabs[tab][n]["map"] != name:
                    placed.append(dict(done_tabs[tab][n], map=name, mapsec=tgt["mapsec"], shared=True))
                continue
            if place(name, t, n, srcs, 1) is None and place(name, t, n, srcs, 2) is None:
                pending.append((name, t, n, srcs))
    skipped = []
    got = {p["species"] for p in placed}
    for name, t, n, srcs in pending:
        if srcs is not None and n not in got and place(name, t, n, srcs, 3) is not None:
            got.add(n)
            continue
        skipped.append({"species": n, "map": name, "type": t,
                        "why": "no such map/type" if srcs is None else "every slot holds a species found nowhere else on this map"
                        + ("" if n in got else "; species not placed anywhere")})
    for sname, src, mapname, lvl, roam in LEGENDS[game]:
        tgt = byname[mapname]
        tab = tgt["types"]["land"]
        sp = consts["SPECIES_" + sname]
        n = next(k for k, v in rev.items() if v == sp)
        v = cur[tab["tab"]]
        cands = [j for j in range(12) if v.count(v[j]) > 1 and tab["slots"][j]["off"] not in edits]
        j = min(cands, key=lambda j: (RATES["land"][j], -j))
        old = tab["slots"][j]
        edits[old["off"]] = bytes([lvl, lvl]) + struct.pack("<H", sp)
        v[j] = n
        placed.append({"species": n, "internal": sp, "origin": src, "map": mapname, "mapsec": tgt["mapsec"],
                       "type": "land", "slot": j, "rod": None, "min": lvl, "max": lvl, "replaced": old["nat"],
                       "rate": RATES["land"][j], "roamer_ivs": bool(roam), "tier": 1})
    lost = sorted(have - {x for v in cur.values() for x in v})
    if lost:
        raise SystemExit("%s: species lost from the wild: %s" % (game, lost))
    return placed, skipped, edits


def build_hook(game, rom, S, placed, bdir):
    fam = FAMILY[game]
    cfg = C.GAMES[game]
    fn, disp = HOOK[fam]
    a = S[fn] - GBA
    if a & 3:
        raise SystemExit("%s not word aligned" % fn)
    if rom[a:a + 12].hex() != disp:
        raise SystemExit("%s: prologue %s, expected %s" % (fn, rom[a:a + 12].hex(), disp))
    os.makedirs(bdir, exist_ok=True)
    open(os.path.join(bdir, "displaced.bin"), "wb").write(rom[a:a + 12])
    tab = {}
    for p in placed:
        ver = VERSION[p["origin"]]
        if ver == VERSION[game]:
            ver = 0
        e = (ver, 1 if p.get("roamer_ivs") else 0)
        if p["internal"] in tab and tab[p["internal"]] != e:
            raise SystemExit("species %d has two origins" % p["species"])
        if e != (0, 0):
            tab[p["internal"]] = e
    blob = b"".join(struct.pack("<HBB", sp, v, f) for sp, (v, f) in sorted(tab.items()))
    open(os.path.join(bdir, "table.bin"), "wb").write(blob)
    consts = mon_data(cfg, fam)
    defs = {"EX_ENEMY_PARTY": S["gEnemyParty"], "EX_MET_GAME": consts["MON_DATA_MET_GAME"],
            "EX_IVS": consts["MON_DATA_IVS"], "EX_SET_MON_DATA": S["SetMonData"] | 1,
            "EX_GET_MON_DATA": S.get("GetMonData", S.get("GetMonData3")) | 1, "EX_CALC_STATS": S["CalculateMonStats"] | 1,
            "EX_RESUME": (S[fn] + 12) | 1}
    obj, elf, binf, lds = (os.path.join(bdir, x) for x in ("hook.o", "hook.elf", "hook.bin", "hook.ld"))
    cmd = ["arm-none-eabi-as", "-mcpu=arm7tdmi", "-I", bdir, "-o", obj, os.path.join(HERE, "src", "hook.s")]
    for k, v in defs.items():
        cmd += ["--defsym", "%s=0x%X" % (k, v)]
    subprocess.run(cmd, check=True)
    with open(lds, "w") as f:
        f.write("SECTIONS\n{\n  . = 0x%08X;\n  .cave : { *(.text.cave) }\n"
                "  /DISCARD/ : { *(.comment) *(.ARM.attributes) *(.text) *(.data) *(.bss) }\n}\n" % CAVE[fam])
    subprocess.run(["arm-none-eabi-ld", "-T", lds, "-o", elf, obj], check=True)
    subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".cave", elf, binf], check=True)
    cave = open(binf, "rb").read()
    if len(cave) > CAVE_MAX:
        raise SystemExit("hook is %d bytes" % len(cave))
    hs, _ = nm(elf)
    entry = b"\x00\x4b\x18\x47" + struct.pack("<I", hs["Ex_Wrap"] | 1)
    return [(CAVE[fam] - GBA, cave, "exclusives hook code and species/origin table"),
            (a, entry, "%s entry: ldr r3,[pc]; bx r3 -> Ex_Wrap (sets the caught game for the other version's species)" % fn)], \
        {k: hex(v) for k, v in defs.items()}, {"%d" % k: v for k, v in tab.items()}


def mon_data(cfg, fam):
    if fam != "em":
        return C.consts(cfg, ["constants/pokemon.h"], ["MON_DATA_MET_GAME", "MON_DATA_IVS"])
    names = []
    on = False
    for line in open(os.path.join(cfg["root"], "include", "pokemon.h")):
        t = line.strip()
        if t.startswith("MON_DATA_PERSONALITY"):
            on = True
        if on:
            if not t.startswith("MON_DATA_"):
                break
            names.append(t.rstrip(",").split()[0])
    return {"MON_DATA_MET_GAME": names.index("MON_DATA_MET_GAME"), "MON_DATA_IVS": names.index("MON_DATA_IVS")}


def git_blob(rev, rel):
    return subprocess.run(["git", "-C", COMP, "show", "%s:%s" % (rev, rel)], check=True, capture_output=True).stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("games", nargs="+")
    ap.add_argument("--work", required=True)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)
    cleans = {g: open(C.GAMES[g]["clean"], "rb").read() for g in VERSION}
    for g, b in cleans.items():
        if B.sha1(b) != C.GAMES[g]["cleanSha1"]:
            raise SystemExit("%s clean dump sha1" % g)
    scans = {g: scan(cleans[g], C.GAMES[g]["elf"]) for g in VERSION}
    report = {}
    for g in a.games:
        t = B.TARGETS[g]
        clean = cleans[g]
        unc = B.ips_apply(clean, git_blob(BASE_REV, t["base"][1]))
        maps, S, natn = scan(unc, C.GAMES[g]["elf"])
        rev = species_ids(S, unc, natn)
        names = ["SPECIES_KYOGRE", "SPECIES_GROUDON", "SPECIES_LATIAS", "SPECIES_LATIOS"]
        consts = C.consts(C.GAMES[g], ["constants/species.h"], names)
        placed, skipped, edits = plan(g, maps, {s: scans[s][0] for s in SOURCES[g]}, rev, consts)
        sites, defs, table = build_hook(g, unc, S, placed, os.path.join(a.work, g))
        final = bytearray(unc)
        for o, data in sorted(edits.items()):
            if unc[o:o + 4] != clean[o:o + 4]:
                raise SystemExit("%s: Un-Nerf already changes wild slot 0x%X" % (g, o))
            final[o:o + 4] = data
        for o, data, what in sites:
            if unc[o:o + len(data)] != clean[o:o + len(data)]:
                raise SystemExit("%s: Un-Nerf already changes 0x%X (%s)" % (g, o, what))
            if o == CAVE[FAMILY[g]] - GBA and set(unc[o:o + CAVE_MAX]) != {0xFF}:
                raise SystemExit("%s: cave not free" % g)
            final[o:o + len(data)] = data
        final = bytes(final)
        rep = {"clean": B.sha1(clean), "base_rev": BASE_REV, "unnerf": B.sha1(unc),
               "result": {"sha1": B.sha1(final), "crc32": "%08X" % zlib.crc32(final), "size": len(final)},
               "placed": placed, "skipped": skipped, "defs": defs, "table": table, "files": {}}
        for fmt, rel in t["out"]:
            if fmt == "ips":
                p = B.ips_create(clean, final)
                if B.ips_apply(clean, p) != final:
                    raise SystemExit("ips round trip")
            else:
                p = B.bps_create(clean, final)
                if B.bpsref.apply(clean, p)[0] != final:
                    raise SystemExit("bps round trip")
            tmp = os.path.join(a.work, "%s.%s" % (g, fmt))
            open(tmp, "wb").write(p)
            rep["files"][rel] = {"size": len(p), "sha256": hashlib.sha256(p).hexdigest()}
            if a.write:
                open(os.path.join(COMP, rel), "wb").write(p)
        with open(os.path.join(a.work, "legal-%s.txt" % g), "w") as f:
            for e in placed:
                for lv in sorted({e["min"], e["max"]}):
                    for ball in (4, 2):
                        f.write("%d %d %d %d %d %d %s 0 %d %s\n" % (VERSION[e["origin"]], e["species"], e["mapsec"], lv,
                                                                     lv, lv, "land", ball,
                                                                     "roam" if e.get("roamer_ivs") else "x"))
        report[g] = rep
        print(g, rep["result"], "placed", len(placed), "skipped", len(skipped))
    with open(os.path.join(a.work, "report.json"), "w") as f:
        json.dump(report, f, indent=1)


if __name__ == "__main__":
    main()
