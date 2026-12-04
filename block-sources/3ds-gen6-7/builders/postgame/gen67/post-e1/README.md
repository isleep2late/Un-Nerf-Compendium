**UNTESTED DRAFT (2026-12-02, lanes D5-gen6-7 and E1-gen7-rematch): written and built by script, never played or emulated. Keep a save backup.**

# Gens 6-7 Un-Nerf post-game blocks: REMATCH, FACILITY255, FACILITYHACKMONS (plus LEVEL255 / EVTOTAL from round 6)

Games: X, Y, Omega Ruby, Alpha Sapphire, Sun, Moon, Ultra Sun, Ultra Moon, at 1.0 and at the update the gen67 line covers (X/Y 1.5, OR/AS 1.4, S/M/US/UM 1.2). Base: the newest gen67 build `../out-q7/azahar-mods/all` (not changed). Round 6 caps recipe `../caps-c5/tools/caps67.py` is used as a library (not changed). The ten hacks are not built (same reason as round 6: the blocks need RomFS files the hacks replace).

## Source: one line per block

`tools/post67.py`, near the top:

```
ENABLED = [
    "LEVEL255",
    "EVTOTAL",
    "REMATCH",
    "FACILITY255",
    "FACILITYHACKMONS",
]
```

All on by default. Comment a line out and run `python3 tools/post67.py --out <new folder>` to build without it. The REMATCH table sits right under it: `REMATCH_LADDER = [100, 100, 150, 200, 250, 255]`, `REMATCH_AFTER = 255`, `REMATCH_LADDER_NO_LEVEL255 = 100`, `REMATCH_TEAMS = 8`, the AI value and the held items.

## Blocks

- **LEVEL255**: round 6 as is, plus this lane's two code rows: the Pokemon-creation level clamp (100 -> 255, compare and value). Without it a trainer or facility Pokemon above 100 would be made at 100. Retail data never asks for more than 100, so nothing else changes.
- **EVTOTAL**: round 6 as is.
- **REMATCH** (X, Y, OR, AS; Gen 7 below):
  - Teams: `../../rematch/out/<game>.json`, 8 teams of 6 per leader. Each team is appended to the trainer data (`a/0/3/8` + `a/0/4/0` in X/Y, `a/0/3/6` + `a/0/3/8` in OR/AS) once per distinct ladder level, as copies of the leader's own trainer entry. The copies keep the leader's class (music, intro, sprite) and battle type (Tate & Liza stay double). They get 6 Pokemon with moves and items, four Full Restores and AI value 7, the value the Champions use. Gen 6 trainer data has no EV or nature fields: the members get IVs 31 and the natural ability slot. The trainer names are appended in every language.
  - Gym Leaders: the leader's talk function gets a block at its start. It does nothing until the Champion flag is set (X/Y 2640, OR/AS 2720). After that, the first talk shows the leader's usual line and arms the rematch (work 16667 = that leader's number). Talking to them again right away starts the rematch. Talking to anyone else first disarms it, so a battle never starts on a single talk.
  - Elite Four and Champion: walk through the League as usual. Once the Champion flag is set, their battle call uses the rematch tables. In OR/AS this covers both the first-time and the retail-rematch calls.
  - Team pick: `Random(8)` at battle time.
  - Level: from the leader's counter (works 16654-16666, one per leader, in the JSON's order), which counts won rematches: 100, 100, 150, 200, 250, 255, then 255. Without LEVEL255 every round is 100.
  - Reward: on a win, the leader's TM is given again through the zone script's own give-item function. This is the same function and arguments as the retail gift, found in that zone: it checks for room and shows the game's own message. Gens 6-7 TMs are reusable and the TM pocket keeps one of each, so the game's own message reports that the TM is already owned. The Elite Four and Champion give no TM.
  - Clemont's talk function comes from his NPC's script case 3, because his battle is started by a floor trigger.
- **REMATCH for Sun, Moon, Ultra Sun, Ultra Moon** (`tools/rematch7.py`, lane E1; its table is at the top of that file):
  - Roster: `../../rematch/out/<game>.json` (7 trial captains, 4 kahunas, 4 Elite Four, Champion: Kukui in S/M, Hau in US/UM). Each leader is matched to the game's own trainer ids by name and trainer-class name: Captain, Island Kahuna, Elite Four; the Champion is that person's six-Pokemon battles. Hala, Olivia and Acerola each hold two roster roles. The Elite Four role keeps the League battle. The other role (kahuna or captain) gets the person's own class battles plus their title-defense battle. The id lists are in `post-manifest.json` (`rematch.leaders`).
  - Teams: 8 teams x 5 ladder levels per leader are appended as new trainers after the retail ones (S/M after 485, US/UM after 653). Each copies the leader's own entry (class, battle type) and gets 6 members (species, form, item, 4 moves, nature, natural ability slot, IVs 31, EVs 252 in every stat), four Full Restores and AI 0x187 (the League's value). The names are appended in all 10 languages.
  - Hook: every script holding the trainer-battle core gets the hook. That is the proc around native `fd1cf919` that every battle wrapper calls, in the global scripts `a/0/9/2` and the zone packs (`a/0/8/2`, Moon/Ultra Moon `a/0/8/3`). Nothing changes until the game-clear flag is set ("Is Alolan Champion": S/M 3100, US/UM 4060, from the PKHeX event constants). After that, talking to a roster leader starts their usual battle with the rematch team: `Random(8)` at battle time, at the level from the leader's counter (works 17300-17315, one per leader in the JSON's order). This covers the post-game captain/kahuna battles, the League (walk it as usual) and title defenses. Calls of the same native with a non-zero first argument are other battle kinds and are left alone.
  - Win: the hook waits for the battle's end with the core's own wait function. On a win, the counter goes up: 100, 100, 150, 200, 250, 255, then 255 (all 100 without LEVEL255). A "can lose" battle does not count, because the script resumes after a loss as well.
  - Reward: the captain's or kahuna's Z-Crystal, through the game's own give-item function (ItemAddCheck: obtain message, or the game's own no-room message). It is reached by `GlobalCall` to a new talk-script case (next id after global 16's last case) that passes the item from work 17317. Z-Crystals are one-of key items, so the re-give shows the game's own message and adds nothing new. The Elite Four and Champion give nothing.
- **FACILITY255** (needs LEVEL255): Battle Maison (Gen 6) and Battle Tree (Gen 7). The facility team builder's level argument (stored-team branch and normal builder) goes from 50 to 255. The player's level-down to 50 is re-targeted to 255, so it never fires. These are code.bin rows, listed in `caps-signatures.json`. The third Gen 7 builder call site (a different call tree, probably Battle Royal) is left at retail.
- **FACILITYHACKMONS**: the facility's two set tables (Normal and Super) are replaced with the 300-set pool from `../../rematch/out/<game>.facility.json` (entry i = pool[i mod 300]). Each facility trainer's set list keeps its length, now filled with a seeded shuffle of the pool. The game's own random pick from that list draws from the pool. The tables hold species, 4 moves, item, nature and EV flags (by role: Atk+Spe, SpA+Spe, HP+Def+SpD, HP+Spe), as the facility format allows. Ability and IVs stay the facility's own rule. Retail bans stay as the Un-Nerf build has them.

## Folders

- `out-post/builds/LERFH/<revision>/<title id>/`: the all-blocks build (Azahar mods layout, a complete folder: q7 + all five blocks).
- `out-post/builds/<combo>/`: source builds used by the proofs: `base` (= q7, byte-identical), `L`, `E`, `R`, `H`, `LF`, `LR`, `LE`, `EH`, `RH`, `LERFH`.
- `out-post/addons/<game>/<revision>/<ADDON>/<title id>/`: one add-on per block, as patch files on top of the base build: `exefs/code.ips` and CRO `.ips` (disjoint records, any order), RomFS `.bps` (each such file belongs to one block only; Gen 7 GARC patches copy unchanged entries from the base file, so the zone/global/text patches stay small). All eight games now ship all six add-ons: LEVEL255, EVTOTAL, REMATCH (levels all 100), REMATCH+LEVEL255 (the combined add-on: REMATCH with the level ladder, requires LEVEL255, replaces REMATCH), FACILITY255 (requires LEVEL255), FACILITYHACKMONS. A LayeredFS folder takes one patch per file, so an app stacks add-ons by applying them in turn to the base build's files.
- `out-post/addons/<game>/<revision>/addons.json`: {game, revision, base_build_sha1, addons: [{block, folder, files, sha1, requires, conflicts}], proofs}. Index: `out-post/addons/index.json`.
- `caps-signatures.json`: round 6 rows plus the new rows (same row shape).
- `tools/`: post67.py (recipe), rematch7.py (Gen 7 REMATCH, lane E1), scan7.py/ids7.py/show7.py (read-only analysis, outputs in `scan/`), addons67.py (add-ons and proofs), finish67.py (signatures, base == q7 check). `build-post.sh` runs it all; log `build-post.log`.

## Gate

The build-gate result is in `build-post.log`: every build exit code, the add-on proofs and the signature/base checks. Each add-on, the mixed pairs and the full set are applied (both orders) to the base build's files from the clean RomFS and code. The resulting SHA-1s must equal the source build's.

## Open (needs a running game unless marked)

- Everything: first runs of every block.
- REMATCH: whether the game accepts trainer ids past the retail count (X/Y 785, OR/AS 950); the trainer name shown for X/Y ids past 613 (the name file has 614 lines; this lane pads it); works 16654-16667 unused by game code (scripts checked statically); the talk-function hook returning cleanly; the post-battle field restore through the retail result function; levels above 100 in battle.
- FACILITY255: which Maison/Tree modes (incl. Multi) go through the two patched builder calls; the level-down rule seen on the player's team.
- FACILITYHACKMONS: the facility's own rules on duplicate species/items with the pool; EV split from the flags.
- REMATCH Gen 7: whether the game accepts trainer ids past the retail count (S/M 485, US/UM 653); works 17300-17317 unused by game code (global scripts checked by the build, zone scripts by the lane's scan of Ultra Sun); the new give case (S/M/US/UM global 16, id 5305) being reached by `GlobalCall` (its range ends at 5304 and the next script starts at 5310); the core's wait returning at once when the caller waits again; which talks reach the roster ids after the game clear (post-game captain battles, League, title defense); levels above 100 in battle.
