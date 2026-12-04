"""H2: per-hack build profile: callable functions (retail address checked in the hack), hook sites checked by
bytes, free saved vars, free caves (0xFF in the plain hack, its Un-Nerf build and both R8b all-blocks ROMs, no
ROM word pointing in), the R8b LEVEL255 detector site. Output build/profiles.json."""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(__file__))
import h2lib as L
import frfam

R8B = os.path.join(L.PG, "gen3-hacks-r8b", "out", "hacks")
FUNCS = ["CreateMonWithNature", "SetMonData", "GetMonData2", "CalculateMonStats", "SetMonMoveSlot", "ZeroEnemyPartyMons",
         "Random", "VarGet", "VarSet", "FlagGet", "FlagClear", "BattleAI_SetupAIData", "GetPartyMaxLevel",
         "BuildEnemyParty", "ClearTempFieldEventData"]
RAM = {"gEnemyParty": 0x0202402C, "gSpecialVar_0x8004": 0x020370C0, "gTrainerBattleOpponent_A": 0x020386AE,
       "gBattleResources": 0x02023FF4, "gBattleTypeFlags": 0x02022B4C, "sTrainerTowerState": 0x0203F458}
# mid-function hook sites in CB2_InitBattleInternal (retail bytes, literal words masked)
SITES = {"POSTPARTY": (0x0800FF98, "1048114940180178"), "POSTPARTY2": (0x0800FFA0, "02221143017000000"[:16]),
         "POSTPARTY3": (0x0800FFBC, "0021"  "0a48" "0170" "01b0")}


def entry_ok(rom, clean, name):
    clean_, funcs, syms = L.retail()
    a = (funcs[name]["addr"] & ~1) - L.GBA
    if rom[a:a + 12] == clean[a:a + 12]:
        return a, "retail entry bytes"
    r = L.redirect(rom, a)
    if r:
        return a, "entry redirect -> 0x%08X (callable)" % r
    off, how = L.resolve_fn(rom, name)
    return off, how


def free_vars(rom, maps, n=8):
    used = set()
    for g, nn, k, e, s in L.every_script(rom, maps):
        for o, op, b in L.disasm_script(rom, s, limit=1500):
            if b:
                for i in range(1, len(b) - 1):
                    v = struct.unpack_from("<H", b, i)[0]
                    if 0x4000 <= v <= 0x40FF:
                        used.add(v)
    out = []
    for v in range(0x40FF, 0x4020, -1):
        if v in used:
            continue
        if rom.count(struct.pack("<I", v)) or rom.count(struct.pack("<HH", v, 0)):
            continue
        out.append(v)
        if len(out) == n:
            break
    return sorted(out), len(used)


def main():
    clean = L.rd(L.FR["clean"])
    prof = {}
    for h in L.hacks_fr():
        rom = L.rd(h["plain"])
        un = L.rd(h["unnerf"])
        d = os.path.join(R8B, h["key"])
        sites = json.load(open(os.path.join(d, "sites.json")))
        allb = [f for f in os.listdir(d) if f.endswith(".gba")][0]
        allrom = L.rd(os.path.join(d, allb))
        unall = None
        # R8b all-blocks over the Un-Nerf build = Un-Nerf build + the plain all-blocks IPS (disjoint bytes)
        maps = L.all_maps(rom, L.map_groups(rom))
        p = {"key": h["key"], "plain": h["plain"], "plainSha1": h["plainSha1"], "unnerf": h["unnerf"],
             "r8b_allblocks": os.path.join(d, allb), "funcs": {}, "ram": {k: "0x%08X" % v for k, v in RAM.items()}}
        for f in FUNCS:
            off, how = entry_ok(rom, clean, f)
            p["funcs"][f] = {"addr": "0x%08X" % (off + L.GBA) if off is not None else None, "how": how}
        for k, (a, pre) in SITES.items():
            o = a - L.GBA
            p.setdefault("sites", {})[k] = {"addr": "0x%08X" % a, "bytes": rom[o:o + 8].hex(),
                                             "retail": clean[o:o + 8].hex(), "same": rom[o:o + 8] == clean[o:o + 8]}
        l1 = sites["blocks"]["LEVEL255"]
        l1 = l1[0] if isinstance(l1, list) else l1["sites"][0]
        p["l255_detect"] = {"rom": l1["rom"], "post": l1["post"], "pre": l1["pre"], "what": l1["what"]}
        fv, nused = free_vars(rom, maps)
        p["free_vars"] = ["0x%04X" % v for v in fv]
        p["vars_used_by_scripts"] = nused
        roms = [rom, un, allrom]
        import numpy as np, re
        words = np.unique(np.concatenate([np.frombuffer(r, dtype="<u4") & 0xFFFFFFFE for r in (rom, un, allrom)]))
        gaps = []
        for m in re.finditer(rb"\xff{4096,}", rom):
            a0, a1 = m.start(), m.end()
            if not all(r[a0:a1] == rom[a0:a1] for r in roms[1:]):
                continue
            i, j = np.searchsorted(words, L.GBA + a0), np.searchsorted(words, L.GBA + a1)
            cuts = [a0] + sorted({int(w) - L.GBA for w in words[i:j]}) + [a1]
            for x, y in zip(cuts, cuts[1:]):
                lo_, hi_ = ((x + 0x100) + 0xFF) & ~0xFF, y - 0x100
                if hi_ - lo_ >= 0x800:
                    gaps.append([lo_, hi_])
        gaps.sort(key=lambda g: g[0])
        caves = {}
        for blk, need in (("REMATCH_TEAMS", 0x3800), ("REMATCH", 0x1800), ("FACILITYHACKMONS", 0x3000), ("FACILITY255", 0x800), ("PIECES", 0x800), ("CHOICES", 0x800)):
            for g in gaps:
                if g[0] >= 0x800000 and g[1] - g[0] >= need:
                    caves[blk] = "0x%07X" % g[0]
                    g[0] += need
                    break
        p["caves"] = caves
        prof[h["key"]] = p
        print(h["key"], "caves", p["caves"], "vars", p["free_vars"][:6], "sites", {k: v["same"] for k, v in p["sites"].items()},
              {f: v["how"][:12] for f, v in p["funcs"].items() if not v["how"].startswith("retail")})
    json.dump(prof, open(os.path.join(L.H2, "build", "profiles.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
