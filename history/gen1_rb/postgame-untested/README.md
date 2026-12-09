# Gen 1 - Pokemon Red / Blue: post-game draft (build 11)
**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

Status: an automated emulator suite passed, but no person has played this build. Build 11 was checked by key-press
tests in PyBoy: the existing suite passed 1786 of 1789 checks and the new build 11 smoke test passed 93 of 93. The 3
red rows are all in `test_audit`, the byte audit, which still compares against build 9 with only build 10's three
allowed hook sites; build 11 adds new sites (hidden-event table growth in bank $11, home hooks and rst gaps, the
Pokedex-flag call sites) and the audit was not rewritten. A fresh pret clone plus `source/pokered-unnerf-full.diff`
rebuilds the ROMs byte for byte.

These patches are a **complete Un-Nerf build from the clean dump**, not an add-on. They contain everything in the
tested beta one folder up (`../Red_UnNerf.ips`, build 4) plus builds 5 to 11. Apply them to a clean dump instead of
the build 4 patch, not on top of it.

## What it adds after the Champion (Hall of Fame count 1 or more)

Before your first Hall of Fame entry the game plays as the build 4 beta (Surf/Fly Pikachu, the truck Mew, New York
moves). After it:

- **Battle Professor Oak** in his lab, after his normal Pokedex talk.
- **Route 1 side grass** and **post-game areas**: the sealed lakes, ponds and fenced pockets, a Route 2 grass strip,
  Lance's side room and the S.S. ANNE (with a sixth cabin) open, using the game's own map blocks. Grass and water there
  have level 100 encounters (top DVs, maximum stat experience, competitive moves).
- **Regenerating items**: the 18 one-copy TMs, every RARE CANDY and vitamin ball come back each time you enter their
  map; gym leaders and the other TM givers give their TM again; Giovanni gives TM27 again.
- **Master Ball** (build 11): the Silph Co. president gives it again on each visit to 11F; a full bag gets his own
  no-room line.
- **Legendaries and both Snorlax** (build 11): Mewtwo, Articuno, Zapdos, Moltres and the Route 12 and Route 16
  Snorlax come back on each entry to their map, caught or not. A row is skipped while the player stands on that
  Pokemon's square.
- **Glitch City** (build 11 trigger): in Bill's house, the four squares in front of the two cell-separator capsules
  offer the teleporter (Bill helped, Hall of Fame, a party Pokemon that knows FLY). YES warps to Route 14's Glitch
  City; NO does nothing. Bill's PC is native again.
- **MissingNo.** (build 11): entry `$1F` is in the Glitch City list and always eligible. After the Champion its
  Pokedex flags are not written (no 6th-item +128), and its sprite size is clamped so the Hall of Fame data is not
  overwritten.

No save fields and no text were added.

## Files

| File | For | What |
|---|---|---|
| `Red_UnNerf.ips` | Red | build 11, IPS (4728 bytes, 145 records) |
| `bps/Red_UnNerf.bps` | Red | the same as a BPS (4299 bytes, checks the input CRC32) |
| `Blue_UnNerf.ips` | Blue | build 11, IPS (4726 bytes, 145 records) |
| `bps/Blue_UnNerf.bps` | Blue | the same as a BPS (4297 bytes) |
| `source/pokered-unnerf-full.diff` | | full diff against pret pokered; builds every byte of the output |
| `source/pokered-build11-vs-build10.diff` | | only the build 11 changes |
| `source/tools/` | | `build11.sh`, `mkpatch11.py`, the Glitch City and regeneration table generators (`mkglitch.py`, `mkregen.py`, `regen_rows.json`) |
| `source/info.json` | | sizes and hashes of every output |

## Input (exact), how to apply, output

| Game | Clean input (No-Intro) | Input SHA-1 | Input CRC32 | Output SHA-1 | Output CRC32 |
|---|---|---|---|---|---|
| Red | `Pokemon - Red Version (USA, Europe) (SGB Enhanced).gb` | `ea9bcae617fdf159b045185467ae58b2e4a48b9a` | `9f7fdd53` | `f736ef2df03e1b5cfe45c25c83a21b25b4e20bf3` | `3b906d21` |
| Blue | `Pokemon - Blue Version (USA, Europe) (SGB Enhanced).gb` | `d7037c83e1ae5b39bde3c30787637ba1d4c48ce2` | `d6da8a1a` | `a14e262e1de398822cdf29470ceb0222e16f663b` | `69282810` |

Check your dump's SHA-1 first. The IPS files do not check the input; the BPS files refuse a wrong input. Apply with
Floating IPS, Lunar IPS, Rom Patcher JS or any IPS/BPS tool. The result must have the output SHA-1 above.

## Known uncertainties and things not written (from the build report)

- MissingNo.'s growth-rate byte is invalid, so its experience comes from garbage coefficients. Not tested: the Day
  Care, experience gain, a box withdraw that recomputes its level.
- All guards are gated on the Champion, not on Glitch City: after the Champion the old-man/Cinnabar MissingNo. also
  loses the item duplication and Hall of Fame damage. Before the Champion everything is native, including those hazards.
- The Hall of Fame canary test has no negative control (it was not shown to fail without the clamp).
- The legendary overlap guard can miss one visit after a warp (it compares the previous map's coordinates).
- A Snorlax blocks its route again on every visit; the Poke Flute is needed each time.
- The capsule prompt reuses the PC-monitor line; there is no native capsule line.
- Not tested: a real Hall of Fame entry with MissingNo., PC/Day Care with MissingNo., catching each legendary twice in
  real play, link play and trades, real hardware, a person playing it.
