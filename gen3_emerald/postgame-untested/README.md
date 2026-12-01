# Gen 3 - Pokemon Emerald: post-game draft ("4_Emerald_Postgame")
**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

The code builds and every byte-level check of the build script passed (pre-image bytes at each hook, no overlap with
IPS 1 to 3, the cave is free space, all round trips). Nothing was run in an emulator or played.

This is a fourth in-place IPS that **stacks on `../3_Emerald_Full_Hackmons_v3.ips`** (the Un-Nerf patch one folder
up, which works on the clean dump). It does not overlap IPS 1 to 3. A "union" IPS that does both in one step from the
clean dump is also given. It does not go with `Emerald_UnNerf_Full.xdelta` (the decomp-rebuilt line was not touched).

## What it does after the Champion (FLAG_SYS_GAME_CLEAR)

- **Regeneration on every warp-load** (door, Fly, warp; not walking across a map edge), about 115 flags
  (`source/regen_table.tsv`): all 14 TM balls; item balls and hidden items of HP Up, Protein, Iron, Carbos, Calcium,
  Zinc, PP Up, PP Max, Rare Candy and the Aqua Hideout Master Ball; the 8 gym leader TMs; the NPC TMs (Thief with its
  grunt, Dig, Rest, Snatch with its giver, Bullet Seed, Roar, Giga Drain, Brick Break, Sludge Bomb, Attract, Torment,
  Hidden Power); Steven; the legendaries and statics (Regirock, Regice, Registeel, Kyogre, Groudon, Rayquaza, the
  Southern Island Lati, Mew, Deoxys, Lugia, Ho-Oh, the Voltorbs and Electrodes, Sudowoodo); 7 Route 119/120 Kecleon.
- **Roaming Latias/Latios** is re-created when it was caught or knocked out.
- **The Mystery Gift man** in every Pokemon Center 2F gives one thing per talk with the game's own scripts: Eon
  Ticket, Aurora Ticket, Old Sea Map, Mystic Ticket, the Surf Pichu egg (once per visit), a saved Wonder Card (once per
  visit), then each talk moves Altering Cave to its next native set. Before the Champion he behaves as before.
- **Steven** in Granite Cave gives TM47 again (if the letter was delivered) and is back on every entry.
- **Mirage Island**: in the `main` variant it is always there, even before the Champion. The `mirage-postgame` variant
  keeps the native rule before the Champion and shows it after.
- The `newplacement` variant is `main` plus Jirachi Lv 5 and Celebi Lv 10 from the Mystery Gift man (new placement,
  two new strings; Emerald has no native script for them).

No new save fields; only temporary flags 0x1D-0x1F are used, in Pokemon Center 2F scripts.

## Files

| File | Applies to | What |
|---|---|---|
| `4_Emerald_Postgame_main.ips` | clean + `3_Emerald_Full_Hackmons_v3.ips` | the post-game, `main` variant (1131 bytes) |
| `4_Emerald_Postgame_mirage-postgame.ips` | the same | Mirage Island only after the Champion (1135 bytes) |
| `4_Emerald_Postgame_newplacement.ips` | the same | main plus Jirachi and Celebi (1353 bytes) |
| `Emerald_UnNerf_Full_Hackmons_v3_plus_Postgame_<variant>.ips` | clean dump | IPS 3 and IPS 4 in one step |
| `source/src/` | | `postgame.c` (code cave), `scripts.s`, `hooks.s`, `link.ld`, `gen_tables.py`, `build.py` |
| `source/build.sh`, `source/regen_table.tsv`, `source/build.stdout.log` | | build wrapper, the flag table, the build log with all hashes |

## Input (exact), how to apply, output

Clean input: `Pokemon - Emerald Version (USA, Europe).gba`, SHA-1 `f3ae088181bf583e55daf962a92bb46f4f1d07b7`, CRC32
`1f1c08fb`. Apply `../3_Emerald_Full_Hackmons_v3.ips` first, then one `4_Emerald_Postgame_*.ips`; or apply one union
IPS to the clean dump. Both ways give the same ROM:

| Variant | Output SHA-1 | Output CRC32 |
|---|---|---|
| main | `cbdccfa6a3e95ee32d86df758021dcfa3ed0a169` | `557bb1ae` |
| mirage-postgame | `3e7a2ccd3b961c7b38e5a67f791575b27142b53e` | `53f15d13` |
| newplacement | `405724d108f59c217a2a6b4cde31da02a6b32399` | `39118b42` |

IPS files do not check the input; check your dump's SHA-1 first.

## Known uncertainties and things not written (from the build report)

- Regeneration fires on every warp-load after the Champion, not only on re-entering that place.
- Clearing the Kyogre/Groudon defeated flags should restart the weather-event cycle; clearing it while a weather event
  is active is untested.
- Check that the Southern Island Lati and the roamer stay consistent.
- Steven's "thank you for delivering that" line reads oddly after the Champion.
- The Thief grunt reappears in the Oceanic Museum and the Snatch giver on the S.S. Tidal.
- Gym leaders re-give the TM only when no rematch is pending.
- The Pichu egg and Altering Cave branches call in-ROM scripts; check the egg's Surf move and the full-party text.
- Left in on purpose although they can also be won or bought: TM balls and NPC TMs that are also prizes (Ice Beam,
  Psychic, Toxic, Earthquake...). The Fortree and Route 120 bridge Kecleon are left out (story blockers).
- The main variant opens Mirage Island always, even before the Champion.
- Not written: TM12 Taunt (Trick House puzzle state), TM27 from Cozmo (weekly in Pacifidlog anyway), TM24 (Game
  Corner), TM43 (bought), Wonder Card content, e-Reader and Enigma Berry (no data in the ROM).
