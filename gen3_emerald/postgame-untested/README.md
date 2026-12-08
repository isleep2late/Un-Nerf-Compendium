# Gen 3 - Pokemon Emerald: post-game draft ("4_Emerald_Postgame")
**UNTESTED DRAFT: built, booted on an emulator, never played. Do not use on a save you care about; keep a backup.**

Emulator check (2026-12-08, mGBA core, wave 3 item 12): each build below boots a real save to the overworld. On a
warp after the Champion flag (FLAG_SYS_GAME_CLEAR) is set, three regeneration flags (Rain Dance TM ball, the second
TM ball in the table, the Aqua Hideout Master Ball) are cleared; before the Champion they stay set, and the same warp
on the build without the post-game leaves them set. This was also run with the default add-ons (LEVEL255, EVTOTAL,
FACILITY255, FACILITYHACKMONS, REMATCH, PCEVENTS) stacked under the post-game. The add-ons and the post-game change no
byte in common. Only the regeneration trigger was checked; the Mystery Gift man, Steven, the roamer and Mirage Island
were not run.

The current build is **q4** (`q4/`). It is a fourth IPS on top of the Un-Nerf patch with the choices
(`q4/3c_Emerald_AllChoices.ips`), and it also fits on `../3_Emerald_Full_Hackmons_v3.ips` alone. The files directly in
this folder are kept for old links: `4_Emerald_Postgame_main.ips` is the same file as `q4/4_Emerald_Postgame_main.ips`.
The 2026-12-01 `mirage-postgame` and `newplacement` files were built from older source and are in
`superseded-20261201/`. Do not use them.

## What it does after the Champion (FLAG_SYS_GAME_CLEAR)

- **Regeneration on every warp-load** (door, Fly, warp; not walking across a map edge), the flags in
  `source/q4-src/regen_table.tsv` (144 rows): the TM balls that cannot be won or bought again; item balls and hidden items of HP Up, Protein, Iron, Carbos, Calcium,
  Zinc, PP Up, PP Max, Rare Candy and the Aqua Hideout Master Ball; the 8 gym leader TMs; the NPC TMs (Thief with its
  grunt, Dig, Rest, Snatch with its giver, Bullet Seed, Roar, Giga Drain, Brick Break, Sludge Bomb, Attract, Torment,
  Hidden Power); Steven; the legendaries and statics (Regirock, Regice, Registeel, Kyogre, Groudon, Rayquaza, the
  Southern Island Lati, Mew, Deoxys, Lugia, Ho-Oh, the Voltorbs and Electrodes); 7 Route 119/120 Kecleon.
- **Roaming Latias/Latios** is re-created when it was caught or knocked out.
- **The Mystery Gift man** in every Pokemon Center 2F gives one thing per talk with the game's own scripts: Eon
  Ticket, Aurora Ticket, Old Sea Map, Mystic Ticket, the Surf Pichu egg (once per visit), a saved Wonder Card (once per
  visit), then each talk moves Altering Cave to its next native set. Before the Champion he behaves as before.
- **Steven** in Granite Cave gives TM47 again (if the letter was delivered) and is back on every entry.
- **Mirage Island**: in the `main` variant it is always there, even before the Champion. The `mirage-postgame` variant
  keeps the native rule before the Champion and shows it after.
- Since q4, `main` also has Jirachi Lv 5 and Celebi Lv 10 from the Mystery Gift man (new placement, two new strings;
  Emerald has no native script for them). `no-newplacement` leaves them out.

No new save fields; only temporary flags 0x1D-0x1F are used, in Pokemon Center 2F scripts.

## Files

| File | Applies to | What |
|---|---|---|
| `q4/4_Emerald_Postgame_main.ips` | clean + patch 3 + `q4/3c_Emerald_AllChoices.ips` (or clean + patch 3) | post-game `main`: Mirage Island always, Jirachi and Celebi from the Mystery Gift man |
| `q4/4_Emerald_Postgame_mirage-postgame.ips` | the same | Mirage Island only after the Champion, Jirachi and Celebi |
| `q4/4_Emerald_Postgame_no-newplacement.ips` | the same | Mirage Island always, no Jirachi or Celebi |
| `q4/Emerald_UnNerf_Full_Hackmons_v3_plus_Postgame_<variant>.ips` | clean dump | patch 3, the choices and the post-game in one step |
| `4_Emerald_Postgame_main.ips`, `Emerald_UnNerf_Full_Hackmons_v3_plus_Postgame_main.ips` | as listed in the catalog | kept for old links (the union one has no choices) |
| `source/q4-src/` | | the q4 builder (`build.py --variants main,mirage-postgame,no-newplacement`), `postgame.c`, `scripts.s`, `hooks.s`, `link.ld`, `gen_tables.py`, and the q4 `regen_table.tsv` |
| `source/src/`, `source/regen_table.tsv`, `source/build.stdout.log` | | the 2026-12-01 source, kept for history |
| `superseded-20261201/` | | the old variant files, not for use |

The q4 builder also runs the shared choices tool (`gen3-choices/choices.py`), which is not in this repository;
`PG_NO_CHOICES=1` builds without it. Rebuilding `main` on 2026-12-08 gave the published files byte for byte.

## Input (exact), how to apply, output

Clean input: `Pokemon - Emerald Version (USA, Europe).gba`, SHA-1 `f3ae088181bf583e55daf962a92bb46f4f1d07b7`, CRC32
`1f1c08fb`. Apply `../3_Emerald_Full_Hackmons_v3.ips`, then `q4/3c_Emerald_AllChoices.ips`, then one
`q4/4_Emerald_Postgame_*.ips`; or apply one `q4/Emerald_UnNerf_Full_Hackmons_v3_plus_Postgame_*.ips` to the clean dump.
Both ways give the same ROM:

| Variant | Output SHA-1 (with the choices) | CRC32 | Output SHA-1 (patch 3 alone + IPS 4) |
|---|---|---|---|
| main | `949da699cc5bfbe2e06a27f4a6087d649da4c9b7` | `84afd33e` | `9b13c636c3bda5bb0f6a2987984b8159936f2f02` |
| mirage-postgame | `399ed45e6320382e786d596b63c250ec6611f286` | `44a8bf44` | `bf3634418ede77d0e5c01fd8d35c24296bf160f9` |
| no-newplacement | `ea80c7b9adc25550a30a8fd7455008762549bd33` | `c1325fd8` | `f599dce13eff66ea4741701bf202df1d982ca81a` |

IPS files do not check the input; check your dump's SHA-1 first. The LEVEL255 add-on is a BPS, so apply it before the
post-game IPS.

## Known uncertainties and things not written (from the build report)

- Regeneration fires on every warp-load after the Champion, not only on re-entering that place.
- Clearing the Kyogre/Groudon defeated flags should restart the weather-event cycle; clearing it while a weather event
  is active is untested.
- Check that the Southern Island Lati and the roamer stay consistent.
- Steven's "thank you for delivering that" line reads oddly after the Champion.
- The Thief grunt reappears in the Oceanic Museum and the Snatch giver on the S.S. Tidal.
- Gym leaders re-give the TM only when no rematch is pending.
- The Pichu egg and Altering Cave branches call in-ROM scripts; check the egg's Surf move and the full-party text.
- Since q4 the table (`source/q4-src/regen_table.tsv`) leaves out TM balls that can be won or bought again (Ice Beam,
  Psychic and the like) and Sudowoodo (one-time by default, owner answer 10). The 2026-12-01 table still lists them. The Fortree and Route 120 bridge Kecleon are left out (story blockers).
- The main variant opens Mirage Island always, even before the Champion.
- Not written: TM12 Taunt (Trick House puzzle state), TM27 from Cozmo (weekly in Pacifidlog anyway), TM24 (Game
  Corner), TM43 (bought), Wonder Card content, e-Reader and Enigma Berry (no data in the ROM).
