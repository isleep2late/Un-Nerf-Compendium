#!/usr/bin/env python3
"""README.md for each round 7 Gen 1 out folder (lane D1-gen1)."""
import json, os, sys

COMMON = """
## What REMATCH does (all Gen 1 games in this folder)
- Unlock: the Hall of Fame count ([wNumHoFTeams] not 0), i.e. after the first Champion win. Before that nothing changes.
- Gym Leaders: talk to the leader. One extra question, "Want a rematch against my best?" (Yes/No). No gives the leader's own retail text, so it is quiet and never forced. Yes starts the battle at once.
- Elite Four and Champion: the same question comes just before each League battle (before the member's own text). No gives the retail team, Yes gives the generated team. A member already beaten in this League run is not asked; the Champion is asked only in his ready-to-battle script, never after the battle.
- Team: one of the N generated teams for that leader (rematch/out/<game>.json, MultiBot/PsyMew team builder), picked with the game's own Random when the battle starts (a reset gives a new pick). Every member: DVs 15/15/15/15, Stat Exp 65535 in every stat, stats computed by the game's own CalcStats.
- Gen 1 disguises (Hackmons Cove, Gen 1 pure hackmons): a disguised slot shows the sprite species (name, sprite, cry) but has the stats of Mewtwo or Mew (base stats, base exp, catch rate), its custom typing and its moves. The base species sits in the enemy party struct's catch-rate byte (unused in an enemy party), and a hook at the end of LoadEnemyMonData writes the stats, DVs, types and base data. Critical hits of a disguise use the base species' base Speed (hook in CriticalHitTest), as Hackmons Cove does.
- Level ladder (the table at the top of engine/unc_rematch_core.asm, `unc_rm_ladder`): by the leader's count of won rematches 100, 100, 150, 200, 250, 255, then 255 for good. Rounds above 100 happen only when the LEVEL255 block is in the ROM; REMATCH checks LEVEL255's own bytes (its CalcLevelFromExperience jump) at run time, so the two blocks stay independent. N (`UNC_RM_TEAMS`, 8) sits next to it.
- Reward: on every win the leader's TM is given again with the game's own GiveItem (it is added; Gen 1 TMs stack, so the player can hold more than one). If the bag has no room, the gym's own "no room" text is shown and no item is given; the win still counts. Elite Four and Champion give no TM (as in retail). Badges and story flags are untouched.
- Counters: one saved byte per leader (13 bytes) plus two state bytes, in the 56 unused saved bytes between the map script bytes and wObtainedHiddenItemsFlags (no retail or Un-Nerf code reads them; checked by scanning the base ROM for references).
- Trainer AI in a rematch: the move-choice modifiers 1, 2 and 3 (Lorelei's retail set, the strongest the Gen 1 engine has). PsyMew/MultiBot search cannot run in a cartridge (DESIGN.md section 5); only their team building is carried over.
- Link battles: untouched (the hooks check the link state).
- Off switch: comment out the REMATCH line (see Switch below); the build is then byte-for-byte the base Un-Nerf build (checked by SHA-1).

## Level 255 and the Gen 1 formulas (owner's question)
- Critical hits: Gen 1 doubles the attacker's level for a critical hit. Retail does it with an 8-bit shift, so from level 128 the doubled level wraps (2L - 256: a level 200 critical hit would count as level 144, a level 255 one as 254 instead of 510) and a critical hit can do less damage than a normal hit. The LEVEL255 block does the doubling in 16 bits, so critical hits stay twice the level up to 255 (level factor 2*2L/5 + 2 = 206 at 255). Critical-hit chance is not level-based (base Speed / 2, Focus Energy bug unchanged).
- Damage: the level factor 2L/5 + 2 is 104 at 255 (42 at 100); damage keeps the retail 997 cap (+2), and Attack/Defense above 255 are still both divided by 4 before the formula, as in retail.
- Stats: CalcStat multiplies by the level in 24 bits and keeps the retail 999 cap, so many stats of a level 255 Pokemon sit at 999 (Mewtwo at 255: HP and Special 999, Speed 905, Attack 803, Defense 701).
- Psywave: 1.5 x level would pass 255 above level 170; LEVEL255 caps the range at 255.
- Experience: the 3-byte experience stops each growth curve at its own top level: Medium Fast, Fast, Slightly Fast, Slightly Slow 255; Medium Slow 245 (Mew); Slow 237 (Mewtwo). Gained experience is a saturating add. Beating a level 255 opponent gives base exp x 255 / 7 (x 1.5 for trainers).
- Other formulas with the level in them: obedience (traded Pokemon; the Earth Badge covers every level), the Day-Care and Rare Candy (handled by LEVEL255, see round 6), money for winning (base money x the last opponent level: a level 255 team pays 2.55 times a level 100 one). Catch rate, running away and stat experience do not use the level in Gen 1.
- Rematch opponents above level 100: a disguised Mew at 250 has HP 992 and 737 in the other stats (the JSON's precomputed table; the ROM computes the same with CalcStats, checked by mk_rematch_data.py for every disguise row).

## Add-ons (applied over the newest base Un-Nerf build of each game)
- addons/LEVEL255/<game>_LEVEL255.ips and .bps, addons/REMATCH/<game>_REMATCH.ips and .bps.
- EVTOTAL, FACILITY255 and FACILITYHACKMONS do not apply to Gen 1 (Stat Experience has no 510 total; Gen 1 has no battle facility; the Champion rematch plays the battle-tower role). They are listed as not applicable in addons-<game>.json.
- Layering: every block writes only its own bytes (same-size hooks, code in free space) and keeps the base build's global checksum with a few balance bytes inside its own area, so the IPS add-ons touch disjoint bytes and apply in any order. BPS files carry the base build's CRC and apply to the base build only (use them one at a time, or use the IPS files to stack).
- all/: the all-blocks build, from the base Un-Nerf build and from the clean retail dump(s).
- Proof (this folder, applied to copies): each add-on alone gives the block's build SHA-1; LEVEL255 then REMATCH, and REMATCH then LEVEL255, give the all-blocks SHA-1. Gen 1 has only these two blocks, so this one pair (both orders) is every mix. outputs.json and addons-<game>.json hold the SHA-1s.
- The LEVEL255 add-on here equals round 6's LEVEL255 build plus its checksum balance bytes (round 6's signature rows still hold).

## Open (needs a running game or the owner)
- Nothing was run in an emulator or on a device (BUILD GATE only). To measure on a real game: the question box and Yes/No in every gym and League room, the battle start from the Gym Leader text, the TM and full-bag texts in the battle text box (the get-item sound in the battle music bank), disguised stats/types/sprites on send-out, the critical-hit base Speed, the level ladder with and without LEVEL255, the AI modifiers, the counters across save/reload.
"""


def table(out):
    rows = json.load(open(os.path.join(out, "outputs.json")))
    t = ["| Game | base Un-Nerf build SHA-1 | all blocks SHA-1 | bytes LEVEL255 / REMATCH |", "|---|---|---|---|"]
    for r in rows:
        t.append("| %s | %s | %s | %d / %d |" % (r["game"], r["base_build_sha1"], r["all_blocks_sha1"],
                                                r["changed_bytes"]["LEVEL255"], r["changed_bytes"]["REMATCH"]))
    return "\n".join(t)


def main(out, title, switch, build, extra):
    s = ["UNTESTED DRAFT", "", "# %s: UNC REMATCH (round 7) with the LEVEL255 and REMATCH add-ons" % title, "",
         "Built 2026-12-02, lane D1-gen1. BUILD GATE only: every ROM builds, every patch applies to a copy of its input and gives the SHA-1 below. Nothing here went into the Un-Nerf Compendium.", "",
         "## Switch", switch, "", "## Build", build, "", "## Results", table(out), "", extra, COMMON]
    open(os.path.join(out, "README.md"), "w").write("\n".join(s) + "\n")


if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    for f in spec:
        main(**f)
