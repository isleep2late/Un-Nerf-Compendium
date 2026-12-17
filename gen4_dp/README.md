# Diamond / Pearl

## 2026-12-16: TMs never run out (emulator check below)

A last in-place step (`../block-sources/nds-gen4-5/builders/infinite-tms/g4_infinite_tms.py <hgss_unnerf.py> <in.nds> <out.nds>`, with a python that has ndspy) unpacks the ARM9, turns the "not an HM move" branch before the bag removal in the party menu's teach routine into an always-taken branch (one site), and packs it again with the HeartGold/SoulSilver builder's own checks. RAM addresses do not move. TMs can still be tossed and sold. Checked 2026-12-16 on a melonDS core, on every ROM of this folder, each booted from a test save: one TM10 set to a count of 1 was taught through the game's menus to two party members, both learned Hidden Power and the count stayed 1; the earlier build ends at 0 after the first teach. Nobody has played it through.
**UNTESTED BETA (one default, built 2026-12-08; checked on the melonDS core only, see "One default"; not played through
and not run on hardware).**

## One default (2026-12-08)

`Diamond_UnNerf.xdelta` / `Pearl_UnNerf.xdelta` and `bps/*_UnNerf.bps` are the only patches for these games. There are no
add-ons, mixes or variants any more: everything below is in the one patch. The older post-game drafts, caps, AllStarters,
add-ons and PC-event layers are kept unchanged in `history/` (no catalog lists them; they do not apply to this output).

The patch is built in one pass from the clean dump by `../block-sources/nds-gen4-5/builders/unified/dp.py`. Its `STEPS`
list (top of the file) has one line per feature; comment a line out to build without it:

| step | what |
|---|---|
| `UNNERF` | the 16 Un-Nerf sites below (`dp_unnerf.py`) |
| `CATCHEVERY` | the other version's wild Pokemon, caught with the other version as origin (below) |
| `TAKEALL` | every starter from Rowan's briefcase, both fossils, trading with yourself at the Oreburgh trader (below) |
| `POSTGAME` | after the Champion: the 45 single TMs, vitamins and hidden TM/vitamin items come back, gift TMs and story gift items are given again, Cyrus's Master Ball (with a bag-full message), legendaries and statics return (Darkrai, Shaymin, Arceus, Giratina, Regigigas, Azelf, Uxie, Mesprit, Cresselia, Rotom, Dialga/Palkia), four "already caught" checks relaxed. Rebuilt from source over the take-all output (`../block-sources/nds-gen4-5/builders/postgame/dp/build_postgame.py`); it leaves the Lake Verity briefcase, Oreburgh trader and Underground edits alone |
| `LEVEL255` | levels up to 255 (experience follows the growth curves); the summary and battle party screens show levels 128-255 |
| `EVTOTAL` | the 510 EV total is lifted (vitamins and battle EVs; each stat still stops at 255) |
| `FACILITY255` | Battle Tower singles and doubles: both sides at level 255 |
| `FACILITYHACKMONS` | Battle Tower sets generated in the game (LIVE generator), 255 EVs per flagged stat |
| `REMATCH` | after the Champion, leaders, Elite Four and Champion rebattle with LIVE type-themed teams; level ladder 100/100/150/200/250/255 by rematches won |
| `OTHERDRAGON` | after the Champion, with this version's dragon in the party, Spear Pillar holds the other version's (Diamond: PALKIA, Pearl: DIALGA), caught as that version (below) |
| `PCEVENTS` | the Poke Mart deliveryman hands out every English-distributed Diamond/Pearl event card (47 cards, each once; cards that shared a card ID get their own) |
| `GYMTEAMS` | first-fight leaders, Elite Four and Champion use MultiBot type-themed Hackmons teams |

The deliveryman: after the Champion he first gives the Member Card, Oak's Letter and the Azure Flute (one per talk,
until you hold each), then the post-game Manaphy Egg once, then the PC event cards.

## 2026-12-09 update: the other version's dragon, every event card (untested)

Boot smoke test (2026-12-09, libmds headless melonDS core, no save): both outputs in the table above (Diamond and Pearl) boot and reach Professor Rowan's introduction after a few A presses. Nothing past the intro was played.

The outputs above (Diamond `9b557dc9...`, Pearl `8b78eb3f...`; before: `5359795c...`, `92443397...`) add:

- **OTHERDRAGON** (`../block-sources/nds-gen4-5/builders/exclusives-gen4/other_dragon.py`). Spear Pillar's script
  (file 230) picks the dragon's overworld sprite and the battle species with one rule: after the post-game re-arm, if
  this version's dragon is in the party, the other version's appears (Diamond: PALKIA, Pearl: DIALGA). It is caught as
  the other version (origin game Pearl in Diamond, Diamond in Pearl) by the catch-every origin wrapper's static table,
  so PKHeX reads it as that version's Spear Pillar encounter. With every other party it is this version's dragon, as
  before.
- **Every English event card.** The deliveryman now gives every English card in PKHeX's `wc4.pkl` for these games
  (47), not one per card ID; cards that shared a card ID get a free ID (2000 and up) so the save keeps them apart.
- The post-game Manaphy Egg (a new placement) is given again besides the event cards.

Checked: the builder runs clean from the clean dumps and both patches (xdelta and BPS) re-apply to give the SHA-1s
above. Not checked: playing it, the Spear Pillar battle, receiving the new cards.

Levels and EVs: the level cap and the EV-total cap are bypassed in the patch; levels 128-255 show correctly on the summary
screen (checked, Lv.200 and Lv.255).

Checked (2026-12-08, libmds melonDS core and an ARM emulator, both games):
* each patch (xdelta and BPS) re-applies to the clean dump and gives the output below; a second build gives the same bytes;
* the patched ROM loads a save into the overworld and the deliveryman gives event cards (22 of 22 checks for Diamond;
  Pearl 21 of 22: the one fail is the harness reading the party while the Manaphy Egg was being written; the saved
  game holds the Manaphy);
* the self-trade wrapper, the catch-every origin wrapper and the LIVE generator pass their unicorn tests from the
  patched ROMs;
* every gym leader, Elite Four member and the Champion read back with their new team;
* the summary screen shows Lv.200 and Lv.255 (the same save on a build without LEVEL255 shows Lv.72 and Lv.127).
Not checked: the post-game scripts after a real Champion win, a rematch battle, a Battle Tower battle with the
generated sets, the take-all scripts in play, hardware.

## Un-Nerf

The Platinum Un-Nerf set (`../gen4_platinum/`) carried over to Pokemon Diamond and Pokemon Pearl (USA, Rev 5).
It has not been played through. The Battle Tower checks were run on the melonDS core (see Core check below).

Unlike the Platinum files, which are a rebuilt decomp ROM, these are **in-place edits of the retail image**: 16
small sites in the ARM9, overlay 6 (the Battle Tower field code) and overlay 11 (the battle engine), written as
hand-assembled Thumb code at the retail addresses. The addresses and original bytes come from the pret
`pokediamond` decompilation, whose build is byte-identical to both dumps (SHA-1 `a46233d8...` and `99083bf1...`).
No function, table or file moves, the header and the secure area are untouched (so the header CRC stays valid),
and the file stays 64 MiB. Diamond and Pearl share every address except the four overlay 6 sites, which sit
0xC bytes later in Pearl.

## What changes

1. **Ban list removed.** `IsPokemonLegendaryOrMythical` (ARM9 `0x0206A964`) now returns FALSE. It is the
   only reader of the 18-entry list (Mewtwo, Mew, Ho-Oh, Lugia, Celebi, Kyogre, Groudon, Rayquaza, Jirachi,
   Deoxys, Dialga, Palkia, Giratina, Phione, Manaphy, Darkrai, Shaymin, Arceus), so the Battle Tower entry count
   (overlay 6), the Tower party menu and the battle-rule check all accept those Pokemon. Platinum's set empties
   the same list; here the list stays and the overlay 6 message builder that names the banned species you have
   seen names none of them instead (one branch), so no message calls an allowed species banned.
2. **Species Clause and Item Clause off.** Six sites: the Tower party menu's duplicate check (ARM9
   `0x0207174C`, returns "no duplicate"), the Tower's re-check of the registered team (overlay 6, returns "no
   duplicate"), the pairwise species/item test inside the Tower's entry pre-check (overlay 6, returns "all
   distinct", the same edit the Platinum full build makes to its copy), the receptionist's eligibility counter's
   same-species-and-same-item filter (overlay 6, returns "not counted yet", so every allowed non-Egg Pokemon
   counts), and the species-unique and item-unique
   rules of the battle-rule party validator (ARM9 `0x0206BC60`, both skipped, as in Platinum).
3. **Level rules off** in the battle-rule validator, as in the Platinum full build: the total-level cap
   (`0x0206BD20`) and the per-Pokemon maximum level (`0x0206BBB8`) are skipped. The Battle Tower's own level
   handling is not changed (Platinum's set does not change its Tower's either).
4. **Soul Dew un-nerfed.** The two `BATTLE_TYPE_TOWER` tests in the damage calculation (overlay 11
   `0x0224B684` attacker, `0x0224B6B2` defender) are removed, so Latios/Latias holding the Soul Dew get the
   Gen 3-6 x1.5 Sp. Atk and Sp. Def inside the Battle Tower too.
5. **Arceus form typing** (Platinum's four edits, including the Gen 4 `???` form, type 9):
   * the type the Pokemon data reports (summary and party screens and every other reader outside battle) is
     Arceus's stored form, not the held Plate (ARM9 `0x020677E6`, inside `GetBoxMonDataInternal`);
   * the form is rewritten only while a real Plate is held, so a form set in a save editor is no longer reset
     to Normal when the party or box is opened (ARM9 `0x02069F08`, `BoxMon_UpdateArceusForm`);
   * the battle-start Multitype form change also runs only with a Plate held (overlay 11 `0x0224B1F0`);
   * in battle, a Multitype Arceus with no Plate takes its form's type instead of Normal (overlay 11
     `0x0224C792`; the plate-to-type table is now read through the game's own ARM9 function, which holds the
     same 16 entries).

| site | region | function (pokediamond) | Diamond address | Pearl address | bytes |
|---|---|---|---|---|---|
| ban-1 | ARM9 | `IsPokemonLegendaryOrMythical` | `0x0206A964` | `0x0206A964` | 4 |
| ban-2 | overlay 6 | `ov06_022441F4` (banned-species message) | `0x02244276` | `0x02244282` | 2 |
| clause-1 | ARM9 | `sub_0207174C` (party menu, Tower mode) | `0x0207174C` | `0x0207174C` | 4 |
| clause-2 | overlay 6 | `ov06_02243780` (registered-team re-check) | `0x02243780` | `0x0224378C` | 4 |
| clause-3 | ARM9 | `sub_0206BC60` species-unique rule | `0x0206BD36` | `0x0206BD36` | 2 |
| clause-4 | ARM9 | `sub_0206BC60` item-unique rule | `0x0206BD7A` | `0x0206BD7A` | 2 |
| clause-5 | overlay 6 | `ov06_02243184` (entry pre-check, pairwise test) | `0x02243184` | `0x02243190` | 4 |
| clause-6 | overlay 6 | `ov06_02243158` (entry counter, species+item filter) | `0x02243158` | `0x02243164` | 4 |
| level-1 | ARM9 | `sub_0206BC60` total-level rule | `0x0206BD20` | `0x0206BD20` | 2 |
| level-2 | ARM9 | `sub_0206BB84` max-level rule | `0x0206BBB8` | `0x0206BBB8` | 2 |
| souldew-1 | overlay 11 | `ov11_0224B310` (damage calculation) | `0x0224B684` | `0x0224B684` | 2 |
| souldew-2 | overlay 11 | `ov11_0224B310` | `0x0224B6B2` | `0x0224B6B2` | 2 |
| arceus-1 | ARM9 | `GetBoxMonDataInternal` | `0x020677E6` | `0x020677E6` | 20 |
| arceus-2 | ARM9 | `BoxMon_UpdateArceusForm` | `0x02069F08` | `0x02069F08` | 8 |
| arceus-3 | overlay 11 | `ov11_0224AE78` (battle form change) | `0x0224B1F0` | `0x0224B1F0` | 8 |
| arceus-4 | overlay 11 | `ov11_0224C740` (battler type) | `0x0224C792` | `0x0224C792` | 114 |

## Core check (melonDS / libmds, 2026-12-07)

The patched Diamond and Pearl ROMs (output SHA-1s below, 16 sites) were run on the libmds melonDS core with a save
made on the clean Diamond ROM by playing only the intro, edited in PKHeX (party set, player put in the Battle Tower
lobby); Pearl loads the same save. Every party was also run on the clean ROM as a control. The player talks to the
Single Battle receptionist, enters the party select, picks all three and confirms.

| check | Diamond | Pearl | clean control (Diamond and Pearl) |
|---|---|---|---|
| Pikachu@Leftovers x2 + Raichu | **pass**: all three entered, battle at Lv 50 | **pass**: same | refused: "You don't have 3 eligible Pokemon ... They also must be holding different items" |
| Latios@Soul Dew x2 + Arceus (whole party) | **pass**: all three entered, battle | **pass**: same | refused, same message |
| Ban list: Mewtwo, Lugia, Kyogre | **pass**: all three entered, battle | **pass**: same | refused, same message |
| Level: Lv 100 party fights at Lv 50 | **pass** | **pass** | |
| Soul Dew in the Tower: Latios Swift, same opponent, no critical hit | **pass**: foe HP bar 17 px left with Soul Dew vs 27 px with Up-Grade | **pass**: 17 vs 27 px | no control (clean bars Latios) |

Earlier run (before clause-6, Diamond and Pearl): Arceus form 10 with no Plate shows Type FIRE on the summary (clean:
NORMAL). The Arceus sites are unchanged and were not re-run.

Not checked: Arceus inside battle, the field party menu form reset, the battle-rule validator sites (clause-3,
clause-4, level-1, level-2: the Tower does not reach them), link rulesets, Battle Tower doubles, hardware.

## Files

| file | what | apply with |
|---|---|---|
| `Diamond_UnNerf.xdelta` | VCDIFF (xdelta3 3.0.11, `-9 -S djw`), clean Diamond -> patched Diamond | `xdelta3 -d -s "<clean Diamond>.nds" Diamond_UnNerf.xdelta out.nds` |
| `Pearl_UnNerf.xdelta` | the same for Pearl | `xdelta3 -d -s "<clean Pearl>.nds" Pearl_UnNerf.xdelta out.nds` |
| `bps/Diamond_UnNerf.bps` | BPS, no metadata, same source and target as the xdelta | `flips --apply bps/Diamond_UnNerf.bps "<clean Diamond>.nds" out.nds` |
| `bps/Pearl_UnNerf.bps` | the same for Pearl | `flips --apply bps/Pearl_UnNerf.bps "<clean Pearl>.nds" out.nds` |
| `dp_unnerf.py` | only the 16 Un-Nerf sites on your own `.nds`, Python 3 standard library only; the patches above carry every step of the one default | `python3 dp_unnerf.py game.nds` |

`dp_unnerf.py` reads the game code (`ADAE` Diamond, `APAE` Pearl) and the revision byte (Rev 5 only), finds
each site through the ROM's own header, FAT and overlay table, checks the original bytes of every site (by
SHA-1) before writing anything, and writes `<input name> [Un-Nerf UNTESTED].nds` next to the input (or
`--out <file>`). It never overwrites its input and refuses a ROM that is already patched. With the clean dump
it gives the Un-Nerf build without the catch-every-Pokemon change (Diamond `597a6f77068312e5634bee82ee3870bc71967a34`, Pearl `861cffe78ed09d0897fc772709d5b4792831c80e`); the builder below turns that into the patch target. To keep some features and drop others, pass a subset:
`--features banlist,clauses,levelcap,souldew,arceus` (all five by default); `--list` prints the sites.

## Input and output

| | file | size | SHA-1 | CRC32 |
|---|---|---|---|---|
| Diamond input | `Pokemon - Diamond Version (USA) (Rev 5).nds` | 67108864 | `a46233d8b79a69ea87aa295a0efad5237d02841e` | `84427823` |
| Diamond output | `Pokemon - Diamond Version (USA) (Rev 5) [Un-Nerf UNTESTED].nds` | 67108864 | `eb9632cd158994cc03c610c9e3efdf3261aad09d` | `1BF3C2A1` |
| Pearl input | `Pokemon - Pearl Version (USA) (Rev 5).nds` | 67108864 | `99083bf15ec7c6b81b4ba241ee10abd9e80999ac` | `E2D87EBF` |
| Pearl output | `Pokemon - Pearl Version (USA) (Rev 5) [Un-Nerf UNTESTED].nds` | 67108864 | `cf264cb8e05f5ba25fa5200a11b90e3f5a016f45` | `20336525` |

The BPS files refuse any other source CRC32. Diamond and Pearl patches are not interchangeable, and earlier
revisions of either game are not supported. The xdelta files are made with `xdelta3 -e -9 -S djw -B 67108864`.

## Take every choice and trade with yourself (2026-12-08, untested)

* Starters: after you pick yours at Lake Verity, Professor Rowan's briefcase stays; open it again to take each of the other two (the game's own starter screen, then its own give). It disappears once all three are taken.
* Fossils: the Underground digs give the Armor Fossil and the Skull Fossil to every trainer ID.
* Trading with yourself: after the Oreburgh City trade (Abra for Machop) is done, the trader offers to trade again; you pick a party Pokemon and get it back through the game's own trade scene, and a Pokemon that evolves by trading evolves, the same way as a link trade. Eggs are refused.

Checked: each patch applies to its clean dump and gives the output above (which includes the catch-every-Pokemon change below; that step alone gave `7a3ba199...` / `a9c8ee0d...`); the trade wrapper was run from each patched ROM in an ARM emulator; both ROMs boot on libmds to Professor Rowan's introduction. Not checked: playing through the scripts, a PKHeX check of a Pokemon they give, a console.

Builder: `../block-sources/nds-gen4-5/builders/takeall-gen4/` (`takeall4.py`, run on the catch-every-Pokemon output).

## Catch every Pokemon (2026-12-08, untested)

The patches (`*_UnNerf.xdelta`, `bps/*_UnNerf.bps`) now also put every wild Pokemon the other version has and this one lacks into this version's own encounter tables, on the same map, encounter type (grass, morning/day/night, swarm, Poke Radar, GBA-slot, surfing, fishing) and slot, at the other version's levels. A Pokemon of the other version's species is caught as a Pokemon of the other version (origin game Pearl in Diamond, Diamond in Pearl), so it is legal; every other Pokemon keeps this version as its origin. No species of this version leaves the wild.

| Diamond gains (caught as Pearl) | Pearl gains (caught as Diamond) |
|---|---|
| Slowpoke, Sudowoodo, Misdreavus, Houndoom, Stantler, Cascoon, Dustox, Spheal, Sealeo, Bagon, Glameow, Purugly (34 slots) | Seel, Dewgong, Mr. Mime, Murkrow, Larvitar, Mightyena, Silcoon, Aron, Kecleon, Stunky, Skuntank (37 slots) |
| not added: Pinsir (in PKHeX's Pearl tables only at Route 229 grass slot 6, where Diamond has its only Scyther slot; PKHeX checks the slot number, so it cannot move) | not added: Scyther (same slot, the other way round) |

Silcoon and Cascoon stay in honey trees in both versions.

Checked: each patch applies to its clean dump and gives the output above; the origin wrappers were run from the patched ROMs in an ARM emulator for every species and every origin value; a Pokemon built for every placed slot passes PKHeX legality as a wild Pokemon of the other version (71 of 71) and fails as one of this version (71 of 71); both ROMs boot on libmds to Professor Rowan's introduction. Not checked: playing, catching one on a console.

Builder: `../block-sources/nds-gen4-5/builders/exclusives-gen4/` (`exclusives4.py`, run on the `dp_unnerf.py` output).

## Not in this set

* **6-Pokemon Tower:** Platinum's 1-6 party widens Battle Tower arrays and cannot be an in-place edit; it is a
  later step. The Tower keeps its retail team sizes, and the battle-rule team-size check is unchanged.
* **Forme persistence** (Giratina-Origin, Shaymin-Sky, Rotom appliance formes): not applicable, those formes do
  not exist in Diamond / Pearl.
* **AbilityLock:** the Platinum build carries it, but its source is not in the Compendium and where it sits in the
  Platinum build has not been established, so there is nothing to carry over yet.
* **"ArceusDoubles":** named in the root README for Platinum, but no source and no located change exists for it,
  so it is not mapped.
* **Other battle-rule restrictions:** the Platinum full build also drops the evolution, height and weight rules of
  its rule validator; those are not part of the Diamond / Pearl feature list and stay as they are.
