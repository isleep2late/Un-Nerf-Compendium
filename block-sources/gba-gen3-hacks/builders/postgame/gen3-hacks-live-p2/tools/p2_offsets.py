#!/usr/bin/env python3
"""UNTESTED DRAFT (2026-12-02, lane P2-heart-soul-dome-factory). Every save offset, struct layout and constant the
Heart & Soul Dome/Factory LIVE code uses, compiled from the hack's own source at its version (git tag Release-v2.0.6,
the tree the refsym pass was built from). Read-only on the source tree; writes out/p2-offsets.json.
    python3 -I p2_offsets.py OUTDIR"""
import json
import os
import struct
import subprocess
import sys

TREE = "/home/gyarados/AI/Games/is2l/bundle-2026-10-12/scratch/hu-ref/heart-and-soul-2.0.6"

FRONTIER = ["lvlMode", "challengeStatus", "domeUnused", "domeLvlMode", "domeBattleMode", "domeTrainers", "domeMonIds",
            "unused_DC4", "pikeHeldItemsBackup", "pyramidTrainerFlags", "pyramidBag", "pyramidLightRadius",
            "verdanturfTentPrize", "rentalMons", "unused_EFA", "unused_EFB"]
CONSTS = ["TRAINER_FRONTIER_BRAIN", "TRAINER_PLAYER", "FRONTIER_LVL_50", "FRONTIER_LVL_OPEN", "FRONTIER_LVL_TENT",
          "BATTLE_DOME_FUNC_INIT_RESULTS_TREE", "BATTLE_DOME_FUNC_INIT_TRAINERS",
          "BATTLE_FACTORY_FUNC_GENERATE_RENTAL_MONS", "FRONTIER_FACILITY_DOME", "FRONTIER_FACILITY_FACTORY",
          "VAR_FRONTIER_FACILITY", "VAR_FRONTIER_BATTLE_MODE", "DOME_TOURNAMENT_TRAINERS_COUNT", "FRONTIER_PARTY_SIZE",
          "FRONTIER_MONS_HIGH_TIER", "MOVE_FRUSTRATION", "MOVE_RETURN", "NUM_ABILITY_SLOTS",
          "FRONTIER_MODE_LINK_MULTIS", "FRONTIER_MODE_MULTIS"]


def probe():
    src = ['#include "global.h"', '#include "data.h"', '#include "battle_frontier.h"', '#include "constants/battle_dome.h"',
           '#include "constants/battle_factory.h"', '#include "constants/battle_frontier.h"',
           '#include "constants/battle_frontier_mons.h"', '#include "constants/trainers.h"', '#include "constants/moves.h"',
           '#include "constants/vars.h"', '#include "pokemon.h"', "#include <stddef.h>"]
    src += ["const int o_%s = offsetof(struct SaveBlock2, frontier.%s);" % (f, f) for f in FRONTIER if f != "lvlMode"]
    src += ["const int c_%s = %s;" % (c, c) for c in CONSTS]
    src += ["const int s_TrainerMon = sizeof(struct TrainerMon);",
            "const int s_RentalMon = sizeof(struct RentalMon);",
            "const int s_SpeciesInfo = sizeof(struct SpeciesInfo);",
            "const int t_abilities = offsetof(struct SpeciesInfo, abilities);",
            "const int t_abilities_n = sizeof(((struct SpeciesInfo *)0)->abilities) / sizeof(((struct SpeciesInfo *)0)->abilities[0]);",
            "const int t_ability_size = sizeof(((struct SpeciesInfo *)0)->abilities[0]);",
            "const int m_ev = offsetof(struct TrainerMon, ev);", "const int m_iv = offsetof(struct TrainerMon, iv);",
            "const int m_moves = offsetof(struct TrainerMon, moves);", "const int m_species = offsetof(struct TrainerMon, species);",
            "const int m_heldItem = offsetof(struct TrainerMon, heldItem);", "const int m_ability = offsetof(struct TrainerMon, ability);",
            "const int m_lvl = offsetof(struct TrainerMon, lvl);", "const int m_ball = offsetof(struct TrainerMon, ball);",
            "const int m_friendship = offsetof(struct TrainerMon, friendship);", "const int m_tags = offsetof(struct TrainerMon, tags);",
            "const int m_move_size = sizeof(((struct TrainerMon *)0)->moves[0]);",
            "const int r_monId = offsetof(struct RentalMon, monId);",
            "const int d_size = sizeof(struct BattleDomeTrainer);",
            "const int d_monIds_size = sizeof(((struct SaveBlock2 *)0)->frontier.domeMonIds);",
            "const int d_trainers_size = sizeof(((struct SaveBlock2 *)0)->frontier.domeTrainers);",
            "const int x_domeLvlMode_size = sizeof(((struct SaveBlock2 *)0)->frontier.domeLvlMode);",
            "const int x_dc4_size = sizeof(((struct SaveBlock2 *)0)->frontier.unused_DC4);",
            "const int x_rental_n = sizeof(((struct SaveBlock2 *)0)->frontier.rentalMons) / sizeof(struct RentalMon);",
            "struct SaveBlock2 p2_sb2;",
            "const struct BattleDomeTrainer p2_dt = { .trainerId = 0x3FF };",
            "const struct TrainerMon p2_tm = { .nature = 0x1F };"]
    work = os.path.join(os.environ.get("TMPDIR", "/tmp"), "p2-offsets")
    os.makedirs(work, exist_ok=True)
    c, o, b = (os.path.join(work, "off." + e) for e in ("c", "o", "bin"))
    open(c, "w").write("\n".join(src) + "\n")
    p = subprocess.run(["arm-none-eabi-gcc", "-mthumb", "-mthumb-interwork", "-O0", "-mabi=apcs-gnu", "-march=armv4t",
                        "-std=gnu17", "-iquote", "include", "-iquote", "gflib", "-iquote", ".", "-Wno-trigraphs",
                        "-DMODERN=1", "-DTESTING=0", "-DEMERALD", "-w", "-c", c, "-o", o], cwd=TREE, capture_output=True,
                       text=True)
    if p.returncode:
        raise SystemExit("probe compile failed: " + p.stderr[-2000:])
    subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".rodata", o, b], check=True)
    raw = open(b, "rb").read()
    out = {}
    for line in subprocess.run(["arm-none-eabi-nm", "-n", o], capture_output=True, text=True).stdout.splitlines():
        s = line.split()
        if len(s) == 3 and s[1] in "Rr":
            off = int(s[0], 16)
            if s[2] == "p2_dt":
                out["dome_trainerId_mask"] = struct.unpack_from("<H", raw, off)[0]
            elif s[2] == "p2_tm":
                out["tm_nature_mask_byte"] = raw[off + 29]
            else:
                out[s[2]] = struct.unpack_from("<i", raw, off)[0]
    return out


def lvlmode_bit(v):
    """frontier.lvlMode is a 2-bit field: find its byte and bit position by compiling a write to it"""
    work = os.path.join(os.environ.get("TMPDIR", "/tmp"), "p2-offsets")
    c, o, b = (os.path.join(work, "lv." + e) for e in ("c", "o", "bin"))
    open(c, "w").write('#include "global.h"\nstruct SaveBlock2 p2_lv = { .frontier.lvlMode = 3 };\n')
    subprocess.run(["arm-none-eabi-gcc", "-mthumb", "-O0", "-mabi=apcs-gnu", "-march=armv4t", "-std=gnu17", "-iquote",
                    "include", "-iquote", "gflib", "-iquote", ".", "-DMODERN=1", "-DTESTING=0", "-w", "-c", c, "-o", o],
                   cwd=TREE, check=True)
    subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".data", o, b], check=True)
    raw = open(b, "rb").read()
    nz = [(i, x) for i, x in enumerate(raw) if x]
    if len(nz) != 1:
        raise SystemExit("lvlMode probe: %r" % nz)
    i, x = nz[0]
    sh = (x & -x).bit_length() - 1
    return {"lvlMode_byte": i, "lvlMode_shift": sh, "lvlMode_mask": x >> sh}


def users(field):
    p = subprocess.run(["grep", "-rlw", field, "src", "include", "data"], cwd=TREE, capture_output=True, text=True)
    return sorted(p.stdout.split())


def main(argv):
    od = argv[0] if argv else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out")
    v = probe()
    v.update(lvlmode_bit(v))
    git = subprocess.run(["git", "-C", TREE, "describe", "--tags", "--exact-match"], capture_output=True, text=True)
    pads = {}
    for after, nxt, name in (("pikeHeldItemsBackup", None, "pad before pikeHeldItemsBackup"),
                             ("pyramidBag", None, "pad before pyramidBag"),
                             ("verdanturfTentPrize", None, "pad before verdanturfTentPrize")):
        pads[name] = v["o_" + after] - 1
    v["pads"] = pads
    v["pad_checks"] = {
        "pikeHint byte (0xE10) then pad then pikeHeldItemsBackup (u16)": v["o_pikeHeldItemsBackup"] - 2,
        "pyramidTrainerFlags then pad then pyramidBag": [v["o_pyramidTrainerFlags"], v["o_pyramidBag"]],
        "pyramidLightRadius then pad then verdanturfTentPrize": [v["o_pyramidLightRadius"], v["o_verdanturfTentPrize"]]}
    ok = (v["o_pyramidBag"] == v["o_pyramidTrainerFlags"] + 2 and v["o_verdanturfTentPrize"] == v["o_pyramidLightRadius"] + 2
          and v["o_pikeHeldItemsBackup"] % 2 == 0 and v["o_unused_EFB"] == v["o_unused_EFA"] + 1 and v["x_dc4_size"] == 2
          and v["d_size"] * v["c_DOME_TOURNAMENT_TRAINERS_COUNT"] == v["d_trainers_size"] and v["o_domeMonIds"] == v["o_domeTrainers"] + v["d_trainers_size"] and v["dome_trainerId_mask"] == 0x3FF and v["r_monId"] == 0 and v["x_domeLvlMode_size"] == 1
          and v["d_monIds_size"] == 2 * 3 * v["c_DOME_TOURNAMENT_TRAINERS_COUNT"])
    v["layout_ok"] = ok
    v["spare_field_users"] = {f: users(f) for f in ("unused_DC4", "unused_EFA", "unused_EFB", "domeUnused")}
    v["frontier_brain_otid"] = int(subprocess.run(["grep", "-m1", "define FRONTIER_BRAIN_OTID", "src/frontier_util.c"], cwd=TREE, capture_output=True, text=True).stdout.split()[2])
    v["tree"] = TREE
    v["git_tag"] = git.stdout.strip() or None
    os.makedirs(od, exist_ok=True)
    open(os.path.join(od, "p2-offsets.json"), "w").write(json.dumps(v, indent=1, sort_keys=True) + "\n")
    print(json.dumps(v, indent=1, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
