# Platinum

## 2026-12-16: TMs never run out (emulator check below)

A last in-place step (`../block-sources/nds-gen4-5/builders/infinite-tms/g4_infinite_tms.py <hgss_unnerf.py> <in.nds> <out.nds>`, with a python that has ndspy) unpacks the ARM9, turns the "not an HM move" branch before the bag removal in the party menu's teach routine into an always-taken branch (one site), and packs it again with the HeartGold/SoulSilver builder's own checks. RAM addresses do not move. TMs can still be tossed and sold. Checked 2026-12-16 on a melonDS core, on every ROM of this folder, each booted from a test save: one TM01 set to a count of 1 was taught through the game's menus to two party members, both learned Focus Punch and the count stayed 1; the earlier build ends at 0 after the first teach. Nobody has played it through.

One patch, one ROM (UNTESTED DRAFT, 2026-12-08: built from the builders in one pass, checked on an emulator core and in an ARM emulator; nobody has played it through. 2026-12-09: the Route 201 briefcase was played on the libmds DS core from a test save and gave the other two starters; everything else is still untested).

* `Platinum_UnNerf_Full.xdelta` - the whole ROM as a delta from the US `Platinum.nds` dump SHA-1 `c5072bf51a5ecc51ade99d3506c023f5bac3eeb3`; it also decodes from the No-Intro rev 0 dump (`ce81046eda7d232513069519cb2085349896dec7`) to the same ROM. Rev 1 is not supported.
* `bps/Platinum_UnNerf_Full.bps` (from `c5072bf5`), `bps/Platinum_UnNerf_Full.rev0.bps` (from the No-Intro rev 0 dump), `bps/Platinum_UnNerf_Full.nocomp.xdelta` (no secondary compression, decodes from either).

Output: `Platinum_UnNerf_Full.nds`, 134217728 bytes, SHA-1 `aae801935a3968ba57a5e880657961bd9cc29c0e`, CRC32 `A2E14A04` (was `1086d5dc4cda7206557ce8abb97deb88fa8b07cf`).

## What is in it (one line each in `STEPS` of `../block-sources/nds-gen4-5/builders/unified/pt.py`; delete a line to leave that feature out)

1. `UNNERF` - the full Un-Nerf (ban list, clauses, Soul Dew, Arceus form typing, 6-Pokemon Tower singles, AbilityLock, forme persistence; the pret source patches beside this file). The compiled build `15f1441d...` is kept as `unified/pt/Platinum_UnNerf_Full.15f1441d.xdelta`.
2. `CATCHEVERY` - Diamond- and Pearl-only wild Pokemon are wild in Platinum (details below).
3. `TAKEALL` - all three starters from the Route 201 briefcase; both fossils in the Underground.
4. `SELFTRADE` - trade with yourself at the Oreburgh City trader (trade evolutions run).
5. `POSTGAME` - after the Champion: TMs and items come back, legendaries and statics come back (Uxie, Azelf, Giratina, Regigigas, the Regis, Heatran, Dialga/Palkia, Mesprit, Cresselia, the birds, Rotom), the deliveryman gives the Member Card, Oak's Letter, Secret Key, Azure Flute and a Manaphy Egg, so Darkrai, Shaymin and Arceus open after the Champion. No National Dex gate. Rebuilt from the post-game script source over this ROM; the Route 201 and Oreburgh scripts keep the take-all changes.
6. `LEVEL255` - levels up to 255; experience follows each curve. The summary and battle party screens show levels 128-255 correctly.
7. `EVTOTAL` - the 510 EV total becomes 1530 (255 in every stat).
8. `FACILITY255` - Battle Frontier singles/doubles at level 255 for both sides (multi keeps the retail rule).
9. `FACILITYHACKMONS` - Frontier opponents get hackmons sets generated in the game (LIVE).
10. `REMATCH` - after the Champion, gym leaders, Elite Four and Champion can be rebattled with generated teams (LIVE); team level by rematches won: 100, 100, 150, 200, 250, 255.
11. `PCEVENTS` - the Poke Mart deliveryman hands out real English event Pokemon the save has not received (21 cards); after the Champion, when none is left, he gives the post-game items above.
12. `GYMTEAMS` - first-fight type-themed hackmons teams for the 8 leaders, the Elite Four and the Champion, level 255.

255 / EV bypass: in (steps 6 and 7).

Rebuild: `python3 unified/pt.py <c5072bf5 or rev 0 dump> <out.nds> --work <dir> --pret <pret pokeplatinum 79f40c44 checkout> --pkl <PKHeX mgdb/wc4.pkl> --events <events folder> --xdelta3 <xdelta3>` with a python that has ndspy 4.2.0, plus arm-none-eabi tools and gcc; the REMATCH/FACILITYHACKMONS data folder `rematch/` (generator tables) must sit in `builders/`. Same input, same output.

Post-game drafts check (2026-12-09): the `POSTGAME` step uses the same files as the old draft (`history/postgame-untested/q4c/source/tools` and `source/pt_regen_table.tsv` are byte-identical to `../block-sources/nds-gen4-5/builders/postgame-pt/`). In the built ROM `2bfb49df...`, all 189 script files the step changes are present: 181 are byte-identical to the step's own output and the 8 gym scripts keep the post-game bytes with the `REMATCH` script added after them (all but 2 offset bytes of each kept); none went back to the pre-post-game script. The National Dex gate variant is not part of the default (it is still in `history/`). Not played.

Old add-ons, post-game drafts, Un-Nerf C subsets and the PC events layer are in `history/`; they do not apply to this ROM.

Below: history of the earlier steps.

## Take every choice and trade with yourself (2026-12-08, untested)

* Starters: after you pick yours, the briefcase on Route 201 stays; open it again to take each of the other two (the game's own starter screen, then its own give). It disappears once all three are taken.
* Fossils: the Underground digs give the Armor Fossil and the Skull Fossil to every trainer ID (the dig table used to give one or the other by trainer ID).
* Trading with yourself: after Kazza's Abra-for-Machop trade in the Oreburgh City house, he offers to trade again; you pick a party Pokemon and get it back through the game's own trade scene, and a Pokemon that evolves by trading (with its held item where needed) evolves, the same way as a link trade. Eggs are refused.

Output: `Platinum_UnNerf_Full.nds`, 134217728 bytes, SHA-1 `1086d5dc4cda7206557ce8abb97deb88fa8b07cf`, CRC32 `3B347CCF` (was `455f83a139e5ffe1338dac8346747640d5c5be47`). It includes the catch-every-Pokemon change below.

Checked: every patch applies to its dump and gives that output; the trade wrapper was run from the patched ROM in an ARM emulator (other trades untouched, self-trade copy, trade evolution started and finished); the ROM boots on libmds to Professor Rowan's introduction and loads a save into the overworld. Not checked: playing through the starter, fossil and trade scripts, a PKHeX check of a Pokemon they give, a console.

Builder: `../block-sources/nds-gen4-5/builders/takeall-gen4/` (`takeall4.py`, run on the catch-every-Pokemon output).

## Catch every Pokemon (2026-12-08, untested)

`Platinum_UnNerf_Full.xdelta` and both files in `bps/` now also put Pokemon that are wild in Diamond or Pearl but not in Platinum into Platinum's own encounter tables, on the same map, encounter type and slot, at Diamond's or Pearl's levels. Such a Pokemon is caught as a Diamond or Pearl Pokemon, so it is legal; every other Pokemon keeps Platinum as its origin. No Platinum species leaves the wild.

Platinum gains (31 slots): Seel, Lanturn, Murkrow, Houndoom, Mightyena, Sharpedo, Clamperl, Glameow, Purugly, Stunky, Skuntank. Not added, because no Diamond or Pearl slot of theirs lines up with a Platinum slot that can take them legally: Skiploom, Misdreavus, Elekid, Magby, Trapinch, Vibrava, Spheal; Porygon (Trophy Garden) is not handled.

Output of this step alone: SHA-1 `455f83a139e5ffe1338dac8346747640d5c5be47`, CRC32 `40A57372` (was `15f1441de1a3bcffaf35a63e2f4e98a0a13b7416`).

Checked: all three patches apply to the clean rev 0 dump and give that output; the origin wrappers were run from the patched ROM in an ARM emulator for every species and origin value; a Pokemon built for every placed slot passes PKHeX legality as a Diamond or Pearl wild Pokemon (31 of 31) and fails as a Platinum one (31 of 31); the ROM boots on libmds to Professor Rowan's introduction. Not checked: playing, catching one on a console.

Builder: `../block-sources/nds-gen4-5/builders/exclusives-gen4/` (`exclusives4.py`, run on the earlier output). The `postgame-untested/` and `unnerf-c-untested/` files that stack on the Un-Nerf build were made for the earlier output `15f1441d...`; they take that build, not this one. `delivery/` was rebuilt over `1086d5dc...`.

## Untested post-game draft (2026-12-01)

`postgame-untested/` holds an **UNTESTED DRAFT**, written and built but never played. Post-game xdelta patches on top of `Platinum_UnNerf_Full.xdelta` or from the clean rev 0 dump: TMs and items come back, legendaries come back, the deliveryman gives the event items and a Manaphy Egg; a variant keeps the National Dex gate. Nothing above in this README changes. Read `postgame-untested/README.md` first and keep a backup of your save.

## PC events delivery add-on (untested on hardware, 2026-12-07)

`delivery/` holds a BPS that adds the Mystery Gift deliveryman, who hands out real event Pokemon the save has not received. Apply it to this folder's Un-Nerf output. The core proof and hashes are in `delivery/README.md`.
