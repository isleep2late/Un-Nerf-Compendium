# Platinum

* `Platinum_UnNerf_Full.xdelta` — the full un-nerf build as a whole-ROM delta, made from the US `Platinum.nds` dump SHA-1 `c5072bf51a5ecc51ade99d3506c023f5bac3eeb3`; it also decodes from the No-Intro rev 0 dump (`ce81046eda7d232513069519cb2085349896dec7`, the same game with header padding filled) and gives the same ROM. Rev 1 is not supported.
* `README_fullhackmons_allmodes.md`, `README_6pokemon.md`, `README_arceus_formtype.md` — what the build contains and the pret source patches (`*.patch`) it was built from.
* `bps/` — the same target as a BPS keyed to the `c5072bf5...` dump (`Platinum_UnNerf_Full.bps`), a BPS keyed to the No-Intro rev 0 dump (`Platinum_UnNerf_Full.rev0.bps`), plus an xdelta without secondary compression that decodes from either. Expected dump and target hashes: `bps/SOURCES.md`.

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
