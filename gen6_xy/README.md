# Gen 6 - Pokemon X / Y: Battle Maison rules, 510 EV cap, Xerneas ability, Arceus typing, forme persistence
**UNTESTED BETA (built 2026-10-23 with no in-game test; the owner asked for an untested beta first).**

Status: **untested**. Everything here was built from static analysis only: the Omega Ruby / Alpha Sapphire set in
`gen6_oras/` and `gen67_arceus_typefix/` was mapped onto the X/Y executable by masked instruction signatures
(branch targets and pointers masked; every mapped function was compared instruction by instruction with its OR/AS
counterpart) and onto the X/Y Battle Maison rule file record by record. Nobody has booted a patched game, entered the
Maison or fought a battle with it yet. Keep a backup of your save before you try it.

This is the OR/AS Un-Nerf set for X and Y. X/Y has no Hyperspace Fury, no Hoopa and no Mega Rayquaza, so the OR/AS
pieces for those have nothing to change here.

## Game updates (read first)

`complete_unnerf.py` patches the cartridge files only. If the 1.5 update for Pokemon X/Y is installed, the game runs the update's code instead of the patched code, and level 255, the EV total, trade with yourself and the other code changes stop working. A Pokemon above level 100 then shows a negative Exp. to next level in its summary and drops back to level 100 after a battle. Either remove the update, or keep it and also install `azahar-mods/<title id>/v1.5/all/` as a code mod (Azahar `load/mods/<title id>/`, or Luma `luma/titles/<title id>/`). The patcher prints this warning too.

## What it changes

| feature | file | what it does |
|---|---|---|
| `nobanlist` | RomFS `a/1/8/9` | The Battle Maison rule archive. X/Y's 38 records of 604 bytes are byte-identical to records 0-37 of OR/AS `a/1/7/0`, so the OR/AS edit is applied to the same bytes: the banned-species bit field (record bytes 10-100: Mewtwo, Mew, Lugia, Ho-Oh, Celebi, Kyogre, Groudon, Rayquaza, Jirachi, Deoxys, Dialga, Palkia, Giratina, Phione, Manaphy, Darkrai, Shaymin, Arceus, Victini, Reshiram, Zekrom, Kyurem, Keldeo, Meloetta, Genesect, Xerneas, Yveltal, Zygarde, Diancie, Hoopa, Volcanion) and the Soul Dew item-ban bit (record byte 294) are cleared in every record, record 24 byte 408 is cleared, and, exactly as the OR/AS patch does at `0x26-0xFF` of its archive, the archive's table header from `0x26` to the end of the `BTAF` tag (`0x26-0xC3` here) is cleared. The OR/AS patch made this way was checked in game on OR/AS (Maison Single accepted Latias, Latias and Mew); on X/Y it is untested. 323 bytes. |
| `evcap` | ExeFS `.code` | The Maison/facility eligibility check (vaddr `0x1D58BC`, instruction-identical to OR/AS `0x1E95A0`) refuses a Pokemon whose EV total is above 510; its literal at `0x1D5A50` goes from 510 to 1530, so maxed-EV Pokemon are eligible. 1.5: `0x1D5D48`. |
| `xerneas` | ExeFS `.code` | The two personal-table `SetTokusei` writes become `blne`, skipped for species 716, so an edited Ability stays on Xerneas: `ChangeFormNo` (`0x39C374`, instruction-identical to OR/AS `0x3B41CC`) at `0x39C4DC`, and `ChangeMonsNoForm` at `0x39C5F8`. Same words as the OR/AS patch. 1.5: `0x39D6D4`, `0x39D7F0`. |
| `arceus` | ExeFS `.code` | Arceus takes its form's type when it holds no Plate (a Plate still wins), and a plate-less form is no longer reset. The Multitype gate in both type getters is NOPed (`0x39BD14`, `0x4A1A58`), both getters branch (`0x39BD40`, `0x4A1A84`) to a 56-byte cave at the end of `.text` (`0x53BEDC`, zero padding inside the mapped text pages) that calls GetHeldItem (`0x4A0C84`), ItemToForm (`0x39BF44`) and GetFormNo (`0x152FA8`), and ItemToForm's `mov r0,#1` at `0x39C060` is NOPed. One correction against the OR/AS cave: OR/AS calls `0x3B3D98`, the literal word just before ItemToForm's first instruction (`0x3B3D9C`, the address the game's own caller uses); in X/Y that word would decode as a conditional write to `r1` (the item), so the X/Y cave calls the real first instruction. 1.5: gates `0x39CF0C` / `0x4A34DC`, hooks `0x39CF38` / `0x4A3508`, cave `0x53ED4C`, persist `0x39D258`. |
| `formepersist` | ExeFS `.code` | The out-of-battle form reverts are disabled, as `formepersist.py --full` does on OR/AS, so a form set with PKHeX/PKHaX survives save and reload: the party Mega revert (`0x43FD80`, the OR/AS `0x46F0C8` block; X/Y has no Primal Kyogre/Groudon calls), the Shaymin-Sky reverts (`0x43EA4C`, `0x43F5E8`, `0x43F728`, `0x43F928`, `0x43FAEC`), the Furfrou trim reverts (`0x43F61C`, `0x43F68C`, `0x43F6FC` with its two trim-timer setters `0x43F708`/`0x43F714`, `0x43F824` with `0x43F830`/`0x43F83C`) and the Keldeo-Resolute revert for a Keldeo without Secret Sword (`0x43F9CC`), each a `bl ChangeFormNo` (or setter) replaced by `mov r0,r0`. The X/Y deposit function ends its Furfrou revert with a tail branch `b ChangeFormNo` after `pop {r4,lr}` (`0x43EA84`); it becomes `bx lr`, which returns exactly where the call would have. Every site is matched to an OR/AS site the OR/AS set patches (same function shape, same offset in the function). 17 words. 1.5: the same functions at their 1.5 addresses (all found uniquely). |

The form-setting code (Mega Evolution, Furfrou trimming, the Gracidea) is untouched, so forms still change normally.

## Files

```
xy_unnerf.py            patches files you extracted yourself: the decompressed ExeFS .code (1.0 or 1.5) and a/1/8/9
complete_unnerf.py      the gen6_oras one-pass tool, set to X/Y: bakes azahar-mods/<TID>/v1.0/all into a copy of a decrypted .3ds
complete_unnerf.bat     Windows wrapper for complete_unnerf.py
azahar-mods/
  0004000000055D00/     Pokemon X        0004000000055E00/   Pokemon Y   (same shape)
    v1.0/all/exefs/code.ips, code.bps            every .code feature merged (clean 1.0 .code -> patched)
    v1.0/all/romfs_ext/a/1/8/9.ips, 9.bps        Battle Maison rule archive
    v1.0/features/<feature>.code.ips/.bps, nobanlist.a-1-8-9.ips/.bps
    v1.5/all/exefs/code.ips, code.bps            the same .code features for the 1.5 update's .code
    v1.5/features/<feature>.code.ips/.bps
```

The IPS and BPS files were made by running `xy_unnerf.py` on the extracted clean file and diffing the result; the
`all/` patch equals the four `features/` code patches together (no shared offsets). The IPS for `.code` is the same
file for X and Y (the 28 bytes that differ between the X and Y executables are not near any patched site); the BPS
files are per title because they check the whole file's CRC32.

## Inputs (exact)

| title | file | size | CRC32 | SHA-1 |
|---|---|---|---|---|
| X | `Pokemon X (USA) (En,Ja,Fr,De,Es,It,Ko).3ds` (No-Intro, decrypted, `.code` stored compressed) | 2147483648 | | `20b7278f10a32ab440b4dff1d382a1401590aceb` |
| Y | `Pokemon Y (USA) (En,Ja,Fr,De,Es,It,Ko).3ds` (same) | 2147483648 | | `d41e08f879c741c1866eb33447c6a8d4e9b1a1f5` |
| X 1.0 | ExeFS `.code`, decompressed | 5156864 | `3778C475` | `cee48dc75e0711de439954f34158fa42281234e2` |
| Y 1.0 | ExeFS `.code`, decompressed | 5156864 | `46BDAD57` | `4a0c0b79fdfa68d383cf55eca1969b6a7e0316bf` |
| X and Y | RomFS `a/1/8/9` | 23776 | `51C67A3F` | `8126e28efa78ad0e76d6fd6d9627cf63be2f6c36` |
| X 1.5 | update `0004000E00055D00`, ExeFS `.code`, decompressed (from `Pokemon X Update v1.5 (All) for Citra.cia`, SHA-1 `48c4fb433ce51fcb661ecbbb01a5fd8ea09c2270`) | 5169152 | `BA7B14F7` | `e0343026b064bb30f43e6c401c308d56d5b9cf31` |
| Y 1.5 | update `0004000E00055E00`, ExeFS `.code`, decompressed (from `Pokémon Y Update v1.5 (All) for Citra.cia`, SHA-1 `0721bbf65b6efc1615fa6ae065de3b55433a30ab`) | 5169152 | `3E056C1E` | `df2fa3527a73cd0b5d61816385c4c3fb6fa52e39` |

The 1.5 update does not ship `a/1/8/9`; the game keeps using the base file.

## How to apply

**A whole decrypted cartridge dump (recommended):**

```
python3 complete_unnerf.py "Pokemon X (USA) (En,Ja,Fr,De,Es,It,Ko).3ds"
```

It writes `Pokemon X (USA) (En,Ja,Fr,De,Es,It,Ko) [Un-Nerf UNTESTED].3ds` next to the input (or `--out <file>`),
checks every patch against the input first (BPS CRC32s, RomFS hash tree) and writes nothing if anything is off. The
No-Intro dumps store `.code` compressed, so the tool stores the patched `.code` uncompressed and moves the RomFS and
the later partitions up by `0x231000` bytes inside the same 2 GiB image, then rebuilds the ExeFS, ExeFS/exheader/RomFS
superblock hashes and the RomFS hash tree. Use the base game without the 1.5 update installed, or install the 1.5
code patch below as well.

| output | SHA-1 |
|---|---|
| `Pokemon X (USA) (En,Ja,Fr,De,Es,It,Ko) [Un-Nerf UNTESTED].3ds` | `093296c58fb9397d0c478d11b0e614801831a4ee` |
| `Pokemon Y (USA) (En,Ja,Fr,De,Es,It,Ko) [Un-Nerf UNTESTED].3ds` | `8bed5c8893509e10b54a109a9d7642c574ab173f` |

**Azahar `load/mods` (code features only):** copy the contents of `azahar-mods/<TID>/v1.0/all/` (or `v1.5/all/` if
the 1.5 update is installed; Azahar applies mods to the update's `.code` when one is installed) into
`<Azahar user dir>/load/mods/<TID>/`. Keep either the `.ips` or the `.bps` of a file. Azahar applies `romfs_ext`
patches only at the RomFS root and skips nested paths such as `a/1/8/9` without a log line (measured on the OR/AS
folder), so through `load/mods` you get the `.code` features but **not** the Maison rules; use `complete_unnerf.py`
or `xy_unnerf.py` for those. A 1.0 code patch on the 1.5 `.code` (or the reverse) is refused (BPS) or corrupts it
(IPS).

**Files you extracted yourself** (for a `.cia`, a LayeredFS setup, or a selection of features):

```
python3 xy_unnerf.py code code.bin --out code.unnerf.bin [--features evcap,xerneas,arceus,formepersist]
python3 xy_unnerf.py maison 9 --out 9.unnerf
```

`code.bin` must be the decompressed `.code`. The tool picks the 1.0 or 1.5 table by checking every site's original
bytes and refuses a file where any site holds something else. Patched results:

| result | CRC32 | SHA-1 |
|---|---|---|
| X 1.0 `.code`, all features | `A511FD14` | `e13d6c47d6a62df26bd172aa1c9eb63b35e93bce` |
| Y 1.0 `.code`, all features | `D4D49436` | `fadd7cb928b8146955182316b0f23b937b43acdc` |
| X 1.5 `.code`, all features | `9B14F745` | `e54949ab7794614bd296fdec40f9ff55fb16c829` |
| Y 1.5 `.code`, all features | `1F6A8FAC` | `8181e081eac3dc3121ad7bdd795ae2e4ea662b18` |
| `a/1/8/9` | `ACF2AA78` | `bf08110d3e5bdf367a31d9dda7e63ccd660c5d55` |

Any IPS/BPS tool (Floating IPS, Rom Patcher JS) applies the `azahar-mods` files to the extracted files with the same
results. Exception since 2026-12-08: `all/exefs/code` also carries catch every Pokemon (hashes in that section below);
the `.code` rows above are the four Un-Nerf features alone.

## Skipped, and why

- **Battle Spot EV cap.** The OR/AS EV-cap patch also raises the Battle Spot validator's 510 (OR `0x4474C0`). That
  validator (six byte-sized EV checks then the total, OR `0x4472A8`) has no counterpart in X/Y's `.code` or in any of
  its 133 `.cro` modules by instruction pattern; the other 510 literals in X/Y's `.code` are EV-gain clamps
  (vitamins, battle EVs), which the OR/AS set leaves alone too. Only the Maison eligibility cap is lifted. The OR/AS
  notes call the Battle Spot one harmless for single-player play.
- **Hyperspace Fury, Hoopa forme persistence, Primal reverts, Mega Rayquaza.** None of these exist in X/Y.
- **Protean on Arceus** is not solved (it is not solved in OR/AS either).
- **Full-file `romfs/` overrides** for Azahar are not shipped (they would be game files); use `complete_unnerf.py`.
- **A `.cia` whose `.code` is compressed** is refused by `complete_unnerf.py` (as in OR/AS); extract and use
  `xy_unnerf.py`, or use the `.3ds`.
- Nothing was tested in game; the only emulator run is the Azahar boot smoke test further down (2026-12-09).

## Catch every Pokemon and take every choice (UNTESTED, 2026-12-08)

Part of `all` since 2026-12-08 (local branch, not on compendium main): the other version's wild exclusives are
wild in this one, in the same table and slot position the other version has them, and are caught as the other
version's Pokemon, so PKHeX takes them as legal.

* **X gains** Metapod, Shellder, Heracross, Larvitar, Pupitar, Electrike, Gorebyss, Liepard, Throh, Spritzee,
  Skrelp, Dragalge (32 slots in 15 zones). **Y gains** Kakuna, Staryu, Pinsir, Houndour, Mightyena, Aron, Lairon,
  Huntail, Sawk, Swirlix, Clauncher, Clawitzer (32 slots in 15 zones). Cloyster (X) and Starmie (Y) are only on one
  Super Rod table with no free slot; they come from the added Shellder/Staryu.
* **Encounter tables** (`a/0/1/2`, the zone packs' fourth file: 5 x 12 grass/flower/rough slots, 5 surf, 5 rock
  smash, 3+3+3 rods, 3 hordes of 5). Each exclusive takes a slot in the same table whose species is listed twice
  there (preferring the slot the other version uses), at the other version's level. Where a table has no
  duplicate, it takes the slot of a species that stays wild elsewhere in the game (own exclusives are kept where
  possible; Clawitzer and Clauncher each lose one rod slot but stay wild). The repacked archive is the clean
  file's size (the rebuilt GARC is padded), so `complete_unnerf.py` can write it in place.
* **Origin** (`.code`): the five PokeGet setters that write the game's own version (`mov r0,#24/#25; mov r1,r0;
  bl SetCassetteVersion`, 1.0 `0x431FFC`, `0x440064`, `0x4401A8`, `0x44028C`, `0x44033C`; 1.5 `0x433A30`,
  `0x441AB4`, `0x441BF8`, `0x441CDC`, `0x441D8C`) call a 108-byte cave in the `.text` page padding (1.0
  `0x53BF40`, 1.5 `0x53EF40`, after the Arceus cave) that calls GetMonsNo (`0x152FD8` / 1.5 `0x1532B4`) and passes
  the other version to SetCassetteVersion (`0x168560` / `0x168784`) when the species is in the list. These are the
  same five setters as Sun/Moon's UpdatePokeAtPokeGet (same function shape). A traded-in exclusive hatched from an
  egg here also gets the other version (the setter cannot tell capture from hatch).
* **Files**: `v1.0|v1.5/all/exefs/code.*` (Un-Nerf + hooks), `v1.0|v1.5/all/romfs_ext/a/0/1/2.*`,
  `features/exclusives.code.*` (hooks alone on a clean `.code`), `features/exclusives.a-0-1-2.*`. The 1.5 update
  ships its own `a/0/1/2`; the 1.5 set is built on that file. The post-game draft's `a/0/1/2` is a different
  patch of the same file: Azahar takes one, so the two cannot be used together.
* **Checks**: the hooks run in Unicorn with the game's own GetMonsNo/SetCassetteVersion and PK6 encode on
  PKHeX-made Pokemon in the game's memory layout (14 cases per game and version, 0 bad); a Pokemon made with its
  own version at a placed species/level/location (PKHeX: illegal) leaves the hook with the other version and is
  LEGAL (18 rows per game, 0 bad); natives untouched. PKHeX legality of every placed species/level as the other
  version: 18/18 per game, negative control (own version) 24/24 illegal. Images baked with `complete_unnerf.py`
  from the clean dumps; `.code` and `a/0/1/2` in them match the built files. Builder:
  `block-sources/3ds-gen6-7/builders/exclusives-gen6/`.

**Take every choice** (`all` and `features/choices.a-0-1-2.*`, built with the Gen 6 post-game draft's script
designs `xy_tierno`, `xy_kanto`, `xy_fossil`, `xy_birds` from `block-sources/3ds-gen6-7/builders/postgame/gen67/tools-q7/designs6.py`,
applied to the clean zone scripts): the two Kalos starters you did not pick (a new press spot in zone 8, one per
press once story work 16500 is 2), the two Kanto starters you did not pick (talk to the giver again, zone 85), the
other of the Jaw and Sail fossils (talk to the Glittering Cave scientist again, zone 304; before the Champion each
fossil once, after it they alternate), and the other two legendary birds (Sea Spirit's Den, zone 351, after the
first is caught). After the Champion, Sycamore (zone 85, talk 8) gives one more Master Ball the first
time you talk to him (new flag 1095; full bag: the game's own "no room" path). New flags 1080-1093, 1095. Each script keeps every retail instruction in order (checked per zone). The
choice zones and the encounter zones go in one `a/0/1/2` patch (19 zone packs; changed packs recompressed with an
optimal LZ11 parse, so the archive keeps the clean file's size). Lucario is a single gift
(no choice).

**Link and GTS trades** do not pass through the five setters (checked on X 1.0 and OR by searching every `.cro` for
an import of each setter's function): no trade module (`DllGts.cro`, `DllRandomTrade.cro`, `DllTradeDemo.cro`,
`DllTradelist.cro`) imports any of them. `DllField.cro` imports four; `DllGift.cro` and `DllEshop.cro` import the first
(X `0x431948`, OR `0x45F980`), so a Mystery Gift Pokemon of a listed species whose card leaves the version at 0 also
gets the other version; the fifth (X `0x440140`) is called only from static code reached through a vtable. The
setters also write the current player as OT and today's date as met date, which a traded Pokemon keeps from its own
trainer, so no trade path can use them.

| File | SHA-1 |
|---|---|
| X 1.0 `.code` after `all` (`AA7673C9`) | `1a52ad4db0b91c409bc05d5e38453615239fd32d` |
| Y 1.0 `.code` after `all` (`36280566`) | `40bc144de5fca40ab4f86924dec105609147d866` |
| X 1.5 `.code` after `all` (`8707E556`) | `603a67862ae76ecebaf974b9a7a3a29f370ba6c0` |
| Y 1.5 `.code` after `all` (`EEE28232`) | `7b223e0abb4a03e7b236edef18a0a69ceb46cb22` |
| X `a/0/1/2` after `all` (`6EAC5317`) | `08db1eccf95f2ad26840c79b7a5a6c0bd403cac2` |
| Y `a/0/1/2` after `all` (`B66DFA2C`) | `fb7007e9a0ef20e05d7f993b1476ab5656800e41` |
| X 1.5 update `a/0/1/2` after `all` (`85B32799`) | `7f624c9ac4e5c9a3e00ac606c7f984f1b0ade2dc` |
| Y 1.5 update `a/0/1/2` after `all` (`5838B05E`) | `d736cba838a90df92c5d44f2d2d1996668544303` |
| `Pokemon X (USA) (En,Ja,Fr,De,Es,It,Ko) [Un-Nerf UNTESTED].3ds` | starts `775249eb` |
| `Pokemon Y (USA) (En,Ja,Fr,De,Es,It,Ko) [Un-Nerf UNTESTED].3ds` | starts `c4ee5986` |

These rows are `all` at that point; later sections changed `all` (2026-12-09: the current `.code` after `all` is in the
last table of this file, the current images in the table under "A whole decrypted cartridge dump").

### Trade with yourself (UNTESTED, 2026-12-08)

Part of `all` (new `romfs_ext/DllField.cro.bps/.ips` and story-text `.bps` files; the `a/0/1/2` rows re-hashed). Talk to an
in-game trader who still offers a trade and answer No: instead of the usual goodbye the trader asks "Want to trade with
yourself instead? / Your Pokémon may evolve as if traded." (one English line appended, in every language, to file 129 (six zones share it) or the zone's own text file of `a/0/8/0..7`).
Yes runs the normal trade (pick a Pokemon from party or box, trade scene) without the species check (eggs are still
refused). The Pokemon that comes back is your own (same data), and the game's own trade-evolution function then runs on
it: the one GTS and Wonder Trade call (X/Y 1.0 `0x43F2A0`, 1.5 `0x440CF0`), so trade evolutions, held-item evolutions (the item is used up), Everstone
and the Karrablast/Shelmet partner rule all behave as in a real trade. The Pokedex is updated by that function. The
trader's offer is not used up, so self-trade can repeat. A trader whose own trade is already done no longer asks.

* **Scripts** (a/0/1/2, zones 0, 18, 26, 42, 52, 60, 125, 159, 162, 195, 229): in each zone's trade procedure the decline branch asks the new question; Yes sets a
  new script global and jumps to the accept path; the check result 2 (wrong Pokemon) becomes 3 (pass) when it is set;
  `CallFieldTradeDemo` gets the trade index with bit `0x100`; the procedure returns 2 (declined) instead of 1 and skips
  the "traded" flag set, so the NPC's own trade is untouched.
* **Code** (`DllField.cro`, `CallFieldTradeDemo`): every use of the index masks it with `0xFF`, so bit `0x100` only
  reaches three hooks into a 176-byte cave in the code segment's page padding: skip registering the trader's Pokemon
  (handler, record and Pokedex), and, after the game fetches your Pokemon (box) or copies it (party), serialize it into
  the received object (the PokemonParam's own load, which recalculates stats) and call the trade-evolution function.
  Without the bit the code is byte-for-byte the game's, so real in-game trades and link trades are unchanged.
* The script edit needs this set's `DllField.cro` patch: kept without it, the trader does a real trade with no species check.
* Proof: `block-sources/3ds-gen6-7/builders/selftrade-gen6/ut_trade6.py` loads the patched CRO in Unicorn with its
  relocations and `|static|` imports and runs the real `CallFieldTradeDemo` from entry, with the real serializer,
  PokemonParam load and PK6 crypto; 36/36 pass (self/trader x box/party, and clean-CRO trader controls).
* Rebuild over another `a/0/1/2` (for example a merged one): `build6.py <repo> <extracted inputs> xy <out>`; it reads
  the current `all/romfs_ext/a/0/1/2` patch, re-applies the zone edits to its result and writes new patches.

## Untested post-game draft (2026-12-01)

`postgame-untested/` holds an **UNTESTED DRAFT**, written and built but never played. Azahar mod folders (Un-Nerf plus a post-game code cave, version 1.0): Zygarde, Mewtwo and Snorlax come back after the Champion. Nothing above in this README changes. Read `postgame-untested/README.md` first and keep a backup of your save.

## Unified default (2026-12-08, UNTESTED in play)

The default folders (`v1.0/all` and `v1.5/all`) now hold one patch per file with everything folded in: Un-Nerf, catch every Pokemon, take every choice (all Kalos and Kanto starters, both fossils, the three birds), Master Ball again, trade with yourself, the post-game (variant `all`), LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS (LIVE), REMATCH (LIVE; the rematch tier is min(won rematches, 5): levels 100, 100, 150, 200, 250, 255, then 255) and type-themed hackmons first-fight teams (level 255) for the Gym Leaders, Elite Four and Champion.

- `exefs/code.ips` is longer than the retail `.code` (the LIVE generator region); it needs `exheader.bin.bps` (Azahar; `luma/exheader.bin.bps` for Luma). The old `.bps`/`.ips` pairs are gone: one patch per file.
- Builder: `block-sources/3ds-gen6-7/builders/unify-gen6/unify6.py` (the unify-gen7 switches: `--postgame`, `--blocks`, `--rematch-mode`, `--facility-mode`, `--rematch-pick`, `--rematch-source`, `--gymteams`, `--gym-level`); checks in `check6.py`, image bake check in `bake6.py`.
- `complete_unnerf.py` now applies `exheader.bin.bps` and a `.code` patch that grows the file (.3ds only).
- The `features/` single patches and the post-game and add-on folders are unchanged.
- X/Y 1.0: the .text page padding is full (Un-Nerf + catch every Pokemon at 0x53BF40), so the post-game cave sits in 0x200 bytes reserved at the end of the LIVE region (0x675660), which crt0 makes executable before any game code runs.

## Event delivery person (PCEVENTS, 2026-12-09, UNTESTED in play)

Part of the default (`v1.0/all` and `v1.5/all`). The Mystery Gift delivery girl now stands in every Pokemon Center
all the time. Each time you talk to her she hands over one event Pokemon you have not received yet, picked at random,
until none are left; after that she is gone again, as in the retail game when no gift is waiting. Nothing is replaced:
it is the game's own gift hand-over, so the game's own rules for a full party and a full PC apply (its own
"cannot receive" answer; the gift then stays waiting).

* **List**: 392 Wonder Cards (103 species) from PKHeX's event database (`PKHaX/PKHeX.Core/Resources/legality/mgdb/wc6.pkl`
  and `wc6full.pkl`): every Pokemon card X or Y can receive (the card's version restriction; no OR/AS-only card, move
  or item). The database marks no language restriction on any Gen 6 card. A Pokemon that was handed out with one card
  per language is in the list once (the English or language-free card when there is one); Japanese-only and
  Korean-only events are in the list with their own trainer names. Item cards are left out. The lists are
  `block-sources/3ds-gen6-7/builders/pcevents-xy/events-x.tsv` and `events-y.tsv` (four X-only and three Y-only cards differ).
* **How** (`.code` only, no RomFS file changes): the script command the Pokemon Centers and the delivery girl use to
  ask "is a gift waiting?" (`_PostmanGetParameter`, mode 0, in `DllField.cro`) counts the save's Wonder Cards with
  the static function at 1.0 `0x4AF0A8` / 1.5 `0x4B0BD8`. Its first instruction branches to a 312-byte routine in the
  LIVE region (`0x675860`). Only when the caller is that script command (the two instructions before the call are
  checked) and no card in the album is waiting, it picks a random card of the table (`0x6759A0`) whose received bit
  is clear, copies it into the first free album slot (slot 24 when the album is full of delivered cards), and sets
  the received bit. The rest is the game's own code: the Pokemon Center shows the delivery girl, she hands the gift
  over and marks the card delivered. The Mystery Gift menu itself never triggers it.
* **Received bits**: the save's own 2048 Wonder Card bits. A card whose ID has one list entry uses its own ID's bit, so an
  event you already received for real is not given again. Card IDs with several different Pokemon (230 entries, for
  example the ten Pokemon Center birthday Pokemon) use bits no known card uses (2047 downwards), one per entry.
* **Size**: the LIVE region grows from `0x6000` to `0x20000` bytes, so `exheader.bin.bps` and `luma/exheader.bin.bps`
  changed with `exefs/code.ips`; the three must be used together. The 28 (1.5: 27) RomFS patches are byte-identical
  to the 2026-12-08 unified default.
* **Builder**: `block-sources/3ds-gen6-7/builders/pcevents-xy/` (`cards6.py` list and table, `pcevents6.s` routine,
  `pce6.py` placement, `unify6_pce.py` = `unify-gen6/unify6.py` with the block added: same switches, run it instead
  of `unify6.py`; `ut_pce6.py` test).
* **Checks**: the rebuilt default equals the 2026-12-08 one except the hook word, the region and its size. `ut_pce6.py`
  runs the patched function in Unicorn on each of the four built `.code` files: 392 talks give 392 different cards,
  each byte-identical to its list entry with its bits set; a waiting card is never replaced; another caller changes
  nothing; nothing is given after the list runs out (0 bad on X 1.0, Y 1.0, X 1.5, Y 1.5). `bake6.py` baked the 1.0
  default into copies of the clean X and Y dumps: 653 RomFS files, 28 patched, 0 bad, `.code` equal to the rows below.
* **PKHeX legality (2026-12-09)**: `legal6/` (`dump.py` writes the 784 table entries, X 392 + Y 392; `Program.cs` builds
  each with PKHeX.Core `WC6.ConvertToPKM` on a blank English X or Y save and runs `LegalityAnalysis`; result in
  `legal6/result-pkhex.tsv`): 764 legal; the other 20 are the ten Japanese Mega Stone egg cards (card 142) in X and
  Y, which PKHeX's own conversion gives a met date on an unhatched egg with met location 0
  (`DateCalendarInvalidMet`); with that egg's met date left empty, as for an unhatched egg, all 20 are legal. In
  game the egg gets its met data when it hatches.
* **Boot smoke test (2026-12-09, Azahar, X 1.0)**: the 1.0 default baked into a copy of the clean X dump with
  `complete_unnerf.py` boots in Azahar with the grown exheader and LIVE region: the game runs, loads `DllLangSelect`
  and creates its save, no crash or abort in 120 seconds. The delivery girl herself was not reached (that needs a
  save at a Pokemon Center), so the hand-over is still UNTESTED in play.
* **Known limits**: about 392 talks to get everything. Deleting a delivered card from the album does not bring it
  back (the bit stays). A Wonder Card received for real while the album is full of delivered cards works as in retail.

| set | file | SHA-1 |
|---|---|---|
| X 1.0 | `exefs/code.ips` | `861c788c7cabd519eb9e429fe2575ccef22d3da7` |
| X 1.0 | `exheader.bin.bps` | `29884d474ea9e150015301172aad5c1e27485e4a` |
| X 1.0 | `luma/exheader.bin.bps` | `85439aceb5faf5762037bf333216a26b770a09aa` |
| X 1.5 | `exefs/code.ips` | `bf2fae102c54d52f5ec089a90d6bbb4d5b602b73` |
| X 1.5 | `exheader.bin.bps` | `271bb759c5fd920235d5141c0ba26b404931372e` |
| X 1.5 | `luma/exheader.bin.bps` | `555eb206b2880578b07989933651874aea1e2f99` |
| Y 1.0 | `exefs/code.ips` | `7a3bdf2ec2794d6be0fd4fc36a1a253ef3d33369` |
| Y 1.0 | `exheader.bin.bps` | `5f2402c2ad5823b7c7a123f0d636ae9d6b7f65bb` |
| Y 1.0 | `luma/exheader.bin.bps` | `f09822050ae69435aef53878e4bb776de682029b` |
| Y 1.5 | `exefs/code.ips` | `9b130340f50f0c4e11bc9e5ec943f85279282a98` |
| Y 1.5 | `exheader.bin.bps` | `b47b325bc70dd7c4155c9a34aa0ac31967b6643c` |
| Y 1.5 | `luma/exheader.bin.bps` | `7e04f701e2beb3dc13e75a889364b67b042c8683` |

| `.code` after `all` | SHA-1 |
|---|---|
| X 1.0 | `2e8f97240f1dd995b53801b12f33e305772ac073` |
| Y 1.0 | `81555709c7b782506f46a487b7e4dc4c02f83dd2` |
| X 1.5 | `9ee938ac901910ee6bd58e3545af135ed1c3f7f4` |
| Y 1.5 | `a74ec24943cd18499864957f2bfffb24fb285b16` |
