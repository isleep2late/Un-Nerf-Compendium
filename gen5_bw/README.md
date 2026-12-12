# Black / White
**UNTESTED IN PLAY (unified default, 2026-12-08).** One default patch per game; nothing here is an add-on, mix or variant.

## The unified default (2026-12-08)

`Black_UnNerf.xdelta`, `White_UnNerf.xdelta`, `bps/*_UnNerf.bps` and `bps/*_UnNerf.nocomp.xdelta` take the No-Intro dump to one ROM
built in a single pass by `../block-sources/nds-gen4-5/builders/unified/bw.py`. Its `STEPS` list is one line per feature;
remove a line and rebuild to leave that feature out:

| Step | What |
|---|---|
| NOBANLIST | ban list and Species/Item clauses off (`bw_nobanlist.py`, below) |
| ARCEUS | Arceus form typing (`bw_arceus_typefix.py`, below) |
| EXCLUSIVES | catch every Pokemon (other version's wild entries, caught as that version; met wrapper at arm9 0x0200408C; the other version's legends below are caught as that version too) |
| TAKEALL | take every one-of choice, trade with yourself (Nacrene trader) |
| POSTGAME | post-game rebuilt from source over this ROM: Liberty Pass, Mr. Lock TM95, recurring legendaries, the Zorua/Zoroark gates, roaming Tornadus/Thundurus, Darmanitan statues, gift re-gives (the q5 `gen5_postgame.py --no-choices` in `takeall-gen5/`) |
| OTHERLEGEND | after the Champion, with this version's dragon in the party, Dragonspiral Tower holds the other version's (below) |
| TWLMOVE | moves the two DSi (TWL) binaries to the last 512 KiB of the cartridge and raises the NTR region end (header 0x90) so new data can sit where the DSi area was (see below) |
| LEVEL255 | levels to 255 (EXP curves extended; r8a display fixes for the battle party list and PC box, not yet seen in play) |
| EVTOTAL | the 510 EV total lifted |
| REMATCH | after the first Champion win, Gym Leaders / Elite Four / Champion rebattle with LIVE-generated Hackmons teams, ladder pick min(won,5) at levels 100/100/150/200/250/255 |
| FACILITY255 | Battle Subway singles/doubles at level 255 for both sides |
| FACILITYHACKMONS | Battle Subway sets generated LIVE (MultiBot rules) |
| PCEVENTS | the Pokemon Center deliveryman hands out the 33 English/any-language legal PGF event cards once each, from the Black/White and the Black 2/White 2 lists (`pcevents-gen5/bw.py`) |
| GYMTEAMS | type-themed Hackmons teams for every Gym Leader / Elite Four / Champion first fight (level 255), applied last |

255 / EV bypass: in. Level 200 shown correctly on the party list and the summary screen in libmds (save edited in memory).

| Game | Output SHA-1 | CRC32 | Size |
|---|---|---|---|
| Black | `27270783dd8c7bb5044cd4674eb74334e9cf20bc` | `D76D6E7B` | 268435456 |
| White | `5aa46f83a437a1248a75eb3c903c9125eb447fd3` | `63E8F0EE` | 268435456 |

Inputs: Black `26ad0b9967aa279c4a266ee69f52b9b2332399a5`, White `bc696a0dfb448c7b3a8a206f0f8214411a039208` (No-Intro, NDSi Enhanced).

## 2026-12-11 update: experience shown past level 100 (LEVEL255)

Five more LEVEL255 sites (`caps.py`), all display only: the summary screen's "To Next Lv." (overlay 131) and its experience bar showed 0 and no bar at exactly level 100; the in-battle summary (overlay 198) showed "NEXT LV 0" and no bar at every level from 100 up; the battle party list's next-level value (overlay 198) at level 100. Each `cmp #100` becomes `cmp #255`. Nothing else in the ROM changed (the two overlays are stored uncompressed now). Before: Black `c2a2a083...` (`AD6FB167`), White `1923cf8e...` (`C680AE03`).

Checked (libmds, White, PKHeX-edited saves): a Lv 100 Tepig 1 point short shows "To Next Lv. 1" (was 0) and wins a battle to Lv 101; at Lv 101 the summary shows 34133 to Lv 102 and the in-battle summary shows 34133 (was 0); a won battle at Lv 101 leaves it Lv 101; a Rare Candy at Lv 100 gives Lv 101. Black/White have no level-100 clamp on added experience outside battle (the arm9 one is Black 2/White 2 only, already patched).

## 2026-12-09 update: the other version's legends, more event cards (untested)

Boot smoke test (2026-12-09, libmds headless melonDS core, no save): both outputs in the table above (Black and White) boot and reach Professor Juniper's introduction after a few A presses. Nothing past the intro was played.

The outputs above (Black `c2a2a083...`, White `1923cf8e...`; before: `8db8313a...`, `6bc60ff5...`) add:

- **The other version's dragon** (step OTHERLEGEND, `exclusives-gen5/other_legend5.py`). After the Champion the
  re-armed Dragonspiral Tower battle (script file 426) is the other version's dragon when this version's is in the
  party: Black gets ZEKROM, White RESHIRAM, level 50 as in the other game. Otherwise it is this version's, as before.
- **The other version's roamer** (POSTGAME, `takeall-gen5/gen5_postgame.py`). After the Champion, with this version's
  roamer in the party, the roamer that starts is the other version's: Black gets THUNDURUS, White TORNADUS (level 40).
- **Caught as the other version.** The capture wrapper now calls 54 bytes of Thumb code placed in a free window of the
  arm9 secure-area filler (the builder picks a window with no SDK stub nearby; Black 0x020040EC). After the game writes
  the met data, a caught ZEKROM or THUNDURUS (Black) / RESHIRAM or TORNADUS (White) gets the other version as origin
  game, so PKHeX reads it as that version's static or roaming encounter. Nothing else is changed by it; the unit test
  `exclusives-gen5/tests/unit_static_origin.py` runs it for every game and species.
- **The other version's swarm Pokemon.** Species found only in the other version's swarms are put in one grass slot
  of the same route (a slot whose species stays on that route), level 15-20, caught as the other version: Black gets
  ILLUMISE (met location 16), MINUN (19), POOCHYENA (22), PARAS (24); White gets VOLBEAT, PLUSLE, HOUNDOUR,
  SHROOMISH on the same routes (`SWARMS` in `exclusives5.py`).
- **33 event cards.** The deliveryman now also takes the Black 2/White 2 list. A card that only Black 2/White 2 could
  receive comes with Black 2 or White 2 as origin game (PKHeX reads it as received there and moved over); cards that
  shared a card ID get their own.

Checked: the builder runs clean from the clean dumps; the xdelta, nocomp xdelta and BPS re-apply to give the SHA-1s
above; the origin code passes its unit test; a PKHeX.Core model check (species, met location, level, origin game; the
v105 `pk5check` tool) passes all 8 new Black/White encounters as the other version and fails them as this version.
Not checked: playing it, the Dragonspiral battle, the roamer (in particular that the roamer slot picks the species),
receiving the new cards. Not done: the swarms themselves (the species are placed as normal grass slots).

**DSi mode / DS area.** A DS (NTR) mode read past the NTR region end (header 0x90, 0x0C400000 in retail) returns nothing:
the earlier LEVEL255 / LIVE / PCEVENTS drafts put files there and never booted (black or white screen in libmds). TWLMOVE fixes
that for DS mode. DSi mode is not supported by this ROM (signatures and digests were already invalid, and the DSi binaries moved).

Old post-game drafts, caps and q5 files are in `history/` (not listed by any catalog; do not apply them over this ROM).

## What changes

1. **Ban list removed** (regulation NARC `a/1/0/5`, 29 records of 188 bytes). The 18 records that carry the
   legendary ban bits (records 10-22 and 24-28, the Battle Subway's among them) get their species bitfield
   `0x1C`-`0x77` zeroed. Banned before: Mewtwo, Mew, Lugia, Ho-Oh, Celebi, Kyogre,
   Groudon, Rayquaza, Jirachi, Deoxys, Dialga, Palkia, Giratina, Phione, Manaphy, Darkrai, Shaymin, Arceus,
   Victini, Reshiram, Zekrom, Kyurem, Keldeo, Meloetta, Genesect, plus Chatot in records 15-19.
2. **Species Clause and Item Clause off** in the same 18 records (bytes `0x08` and `0x09` set to `01`, the value
   records 0-9 already have). 185 bytes change in total.
   Left alone on purpose, as in Black 2 / White 2: the party size (`0x02`/`0x03`), the Lv 50 byte (`0x04`, a
   scaling rule), every other byte of each record, and the 11 records without ban bits (0-9 and 23).
3. **Arceus form typing.** The personal table `a/0/1/6` has 669 rows (row 668 is a 1300-byte table, not a
   Pokemon), and Arceus (row 493) has FormStatsIndex 0 and 17 forms, so every form reads the Normal row. 16 rows
   are appended at 669-684 (Fighting ... Dark; Gen 5 has no Fairy), each a copy of Arceus's row with both types
   set to the form's type, and Arceus's FormStatsIndex is set to 669. The level-up learnset `a/0/1/8` and the
   evolution table `a/0/1/9` (668 rows each) grow to 685 rows: row 668 is an empty learnset / zero evolution
   row and rows 669-684 copy Arceus's own rows, because the game reads both through the same form index and
   levelling up a plate-holding Arceus without those rows stops the game (measured on Black 2, see
   `../gen45_nds_arceus_typefix/README.md`).
   The game's form-to-row function (decompressed ARM9 `0x0201AFD4`, the same instructions as Black 2's
   `0x02020480` apart from the 60/76-byte row size and the call targets) returns `FormStatsIndex + form - 1`
   whenever FormStatsIndex is not 0 and `0 < form < form count`, with no species exception, so Arceus forms
   take these rows the way Rotom, Giratina, Shaymin and the other form species already do.
   The three rebuilt tables are written into the free 0xFF space after the NTR data (`0x0C3B8E00` on Black,
   `0x0C3B9400` on White, below the DSi region at `0x0C400000`); their three FAT entries, the header's
   used-ROM-size word (`0x80`) and the header CRC (`0x15E`) are updated. Every other byte of the image,
   including the DSi (TWL) region, stays where it was, and the file stays 256 MiB.

## Files

| file | what | apply with |
|---|---|---|
| `Black_UnNerf.xdelta` | VCDIFF (xdelta3 3.0.11, `-9 -S djw -B 268435456`), clean Black -> patched Black | `xdelta3 -d -s "<clean Black>.nds" Black_UnNerf.xdelta out.nds` |
| `White_UnNerf.xdelta` | the same for White | `xdelta3 -d -s "<clean White>.nds" White_UnNerf.xdelta out.nds` |
| `bps/Black_UnNerf.bps` | BPS, no metadata, same source and target as the xdelta | `flips --apply bps/Black_UnNerf.bps "<clean Black>.nds" out.nds` |
| `bps/White_UnNerf.bps` | the same for White | `flips --apply bps/White_UnNerf.bps "<clean White>.nds" out.nds` |
| `bw_nobanlist.py` | changes 1 and 2 on your own `.nds`, in place, Python 3 standard library only | `python3 bw_nobanlist.py game.nds --out step1.nds` |
| `bw_arceus_typefix.py` | change 3 on your own `.nds`, Python 3 standard library only | `python3 bw_arceus_typefix.py step1.nds --out final.nds` |

The patches copy the three moved tables out of your own dump (source copies), so they carry only the changed
bytes and the new FAT and row values (the unified default patches are about 1 MB each, with all the steps above). The two scripts give
changes 1 to 3 only, the same ROM in either order (Black `cac3a0da...`, White `f85c9a35...`), not the patch target. Both refuse a ROM that is not clean Black (`IRBO`) or White (`IRAO`)
or that does not have the expected layout (29 regulation records with 18 banning ones; an unpatched Arceus row;
tables that rebuild byte for byte; free space after the NTR data), so running them twice stops at the second
run. `bw_nobanlist.py` takes `--narc`, `--records` and `--banning`
(defaults `a/1/0/5`, 29, 18), `bw_arceus_typefix.py` takes `--personal`, `--learnset` and `--evolution`
(defaults `a/0/1/6`, `a/0/1/8`, `a/0/1/9`); the personal row count and row size are read from the file.

## Input and output

| | file | size | SHA-1 | CRC32 |
|---|---|---|---|---|
| Black input | `Pokemon - Black Version (USA, Europe) (NDSi Enhanced).nds` | 268435456 | `26ad0b9967aa279c4a266ee69f52b9b2332399a5` | `4F6E5580` |
| Black output | `Pokemon - Black Version (USA, Europe) (NDSi Enhanced) [Un-Nerf UNTESTED].nds` | 268435456 | `27270783dd8c7bb5044cd4674eb74334e9cf20bc` | `D76D6E7B` |
| White input | `Pokemon - White Version (USA, Europe) (NDSi Enhanced).nds` | 268435456 | `bc696a0dfb448c7b3a8a206f0f8214411a039208` | `B552501C` |
| White output | `Pokemon - White Version (USA, Europe) (NDSi Enhanced) [Un-Nerf UNTESTED].nds` | 268435456 | `5aa46f83a437a1248a75eb3c903c9125eb447fd3` | `63E8F0EE` |

The BPS files refuse any other source CRC32. Black and White patches are not interchangeable.

A changed DSi-enhanced ROM no longer matches its DSi signatures, which matters only to a console starting it in
DSi mode with signature checks on; emulators and DS-mode loaders do not check them.

## Catch every Pokemon (2026-12-08, untested)

The patches (`*_UnNerf.xdelta`, `bps/*_UnNerf.bps`) now also put every wild entry the other version has and this one lacks on the same route, season and encounter type (grass, dark grass, shaking grass / dust clouds / shadows, surfing, fishing and their ripples), at the other version's levels, in a slot whose own species is duplicated in that group (no species leaves the wild). It is caught as the other version's Pokemon: a wrapper around wild-Pokemon creation in overlay 21 sets only the origin game after the game's own creation, and a wrapper around the capture met-data call (overlays 92 and 227) puts that origin back after the game writes met location, date, level and ball. The two scripts above (`bw_nobanlist.py`, `bw_arceus_typefix.py`) do not include this; the output hashes above are the patch files' targets (before: Black `cac3a0da78f78b0fe659ea54d39b014b36605f0d`, White `f85c9a359f6b46db48e7d4ea42723cac0be3081f`).

| Black gains (caught as White) | White gains (caught as Black) |
|---|---|
| Metapod, Butterfree, Misdreavus, Mismagius, Gorebyss, Petilil, Lilligant, Solosis, Duosion, Reuniclus, Rufflet, Braviary | Kakuna, Beedrill, Murkrow, Honchkrow, Huntail, Cottonee, Whimsicott, Gothita, Gothorita, Gothitelle, Vullaby, Mandibuzz |
| also on more maps: Throh, Sawk, both Basculin forms (143 entries) | also on more maps: Throh, Sawk, both Basculin forms (143 entries) |

Checked: each patch applies to its clean dump and gives the output above; both wrappers and the slot code were run from the patched ROMs in an ARM emulator; a Pokemon built for every placed species, form, map and level passes PKHeX legality as a wild Pokemon of the other version. Not checked: playing it. Not done here: the roamer, Reshiram / Zekrom and the swarm-only species are in the 2026-12-09 update above. Add-on rows keyed to the older output are unchanged.

The capture wrapper is 58 bytes of Thumb code at arm9 0x0200408C-0x020040C5, in filler of the secure area between the SDK's live `svc; bx lr` stubs (the first build put it at 0x02004700, over one of those stubs; moved 2026-12-08). Boot and catch were then run on melonDS: in each game a wild native Pokemon was caught on the save's own route, and a placed exclusive was caught on a test copy that only points that route at the Route 5 table (zone data, no code change); both were read back and pass PKHeX legality with the right origin game, met location and ball.

Builder: `../block-sources/nds-gen4-5/builders/exclusives-gen5/`.

## Not in this set

* **Gen 5 formes** (Giratina-Origin kept without the Griseous Orb, Shaymin-Sky kept, Arceus forme kept without a
  Plate): a later step that covers all four Gen 5 games. The code that reverts the formes has not been located
  in Black / White yet, so those formes still revert as in the retail game.
* **Pokestar Studios props and the PWT:** they do not exist in Black / White.
* **Soul Dew, any ability, 6-Pokemon Subway:** not part of the Black 2 / White 2 set this one follows; the party
  sizes stay as in Black 2 / White 2.

