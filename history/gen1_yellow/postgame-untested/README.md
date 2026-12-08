# Gen 1 - Pokemon Yellow: post-game draft (build 11)
**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

Status: an automated emulator suite passed, but no person has played this build. Build 11 (built together with
Red/Blue) was checked by key-press tests in PyBoy: the existing suite passed 1786 of 1789 checks across Red, Blue and
Yellow, and the new build 11 smoke test passed 93 of 93. The 3 red rows are all in `test_audit`, the byte audit, which
still compares against build 9 with only build 10's allowed hook sites (build 11 adds new sites, Yellow's
hidden-event table growth in bank $3C among them). A fresh pret clone plus `source/pokeyellow-unnerf-full.diff`
rebuilds the ROM byte for byte.

This patch is a **complete Un-Nerf build from the clean dump**, not an add-on. It contains everything in the tested
beta one folder up (`../Yellow_UnNerf.ips`, build 4) plus builds 5 to 11. Apply it to a clean dump instead of the
build 4 patch.

## What it adds after the Champion (Hall of Fame count 1 or more)

Before your first Hall of Fame entry the game plays as the build 4 beta. After it:

- **Battle Professor Oak**, **Route 1 side grass** and the **post-game areas** (sealed lakes, ponds, pockets, Lance's
  side room, the S.S. ANNE) with level 100 encounters.
- **Regenerating items**: one-copy TMs, RARE CANDY and vitamin balls come back on each map entry; gym leaders and the
  other TM givers give their TM again; Giovanni gives TM27 again.
- **Master Ball**: the Silph Co. president gives it again on each visit (full bag: his own no-room line).
- **Legendaries and both Snorlax** come back on each entry to their map: Mewtwo, Articuno, Zapdos, Moltres, Route 12
  and Route 16 Snorlax.
- **Glitch City** through the four squares in front of Bill's two capsules (Bill helped, Hall of Fame, a FLY user in
  the party). Bill's PC is native again.
- **MissingNo.** (`$1F`) in Glitch City, always eligible. In Yellow it knows Pay Day, Water Gun, Bind. After the
  Champion its Pokedex flags are not written and its sprite size is clamped.

No save fields and no text were added.

## Files

| File | What |
|---|---|
| `Yellow_UnNerf.ips` | build 11, IPS (6032 bytes, 249 records) |
| `bps/Yellow_UnNerf.bps` | the same as a BPS (5323 bytes, checks the input CRC32) |
| `source/pokeyellow-unnerf-full.diff` | full diff against pret pokeyellow |
| `source/pokeyellow-build11-vs-build10.diff` | only the build 11 changes |
| `source/tools/` | `build11.sh`, `mkpatch11.py`, `mkglitch.py`, `mkregen.py`, `regen_rows.json` |
| `source/info.json` | sizes and hashes of every output |

## Input (exact), how to apply, output

| Clean input (No-Intro) | Input SHA-1 | Input CRC32 | Output SHA-1 | Output CRC32 |
|---|---|---|---|---|
| `Pokemon - Yellow Version - Special Pikachu Edition (USA, Europe) (CGB+SGB Enhanced).gb` | `cc7d03262ebfaf2f06772c1a480c7d9d5f4a38e1` | `7d527d62` | `648ee2ce57e0e56dbd1c7b1fb40dffd8b52db0f1` | `4629c60c` |

Check your dump's SHA-1 first. The IPS file does not check the input; the BPS file refuses a wrong input. Apply with
any IPS/BPS tool; the result must have the output SHA-1 above.

## Known uncertainties and things not written (from the build report)

- Yellow's MissingNo. picture does not fit the buffers (header size byte $AD), and its front-picture pointer $0006
  reads Un-Nerf code since build 6. So Yellow's MissingNo. picture input already differs from clean before the
  Champion; the clamp covers it after the Champion only.
- MissingNo.'s growth-rate data is invalid; the Day Care, experience gain and box level recompute are not tested.
- After the Champion the old-man/Cinnabar MissingNo. also loses the item duplication and Hall of Fame damage.
- The Hall of Fame canary test has no negative control. The legendary overlap guard can miss one visit after a warp.
- A Snorlax blocks its route again on every visit; the Poke Flute is needed each time.
- Not tested: a real Hall of Fame entry with MissingNo., Yellow's 4th audio bank, catching each legendary twice in
  real play, link play and trades, real hardware, a person playing it.
