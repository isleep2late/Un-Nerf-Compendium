# Black 2 / White 2

* `POKESTAR.md` — the full patch (ban list, clauses, Arceus typing, Pokéstar validator fix, prop back-sprite fix) and how `bw2_nobanlist.py` + `tools/` rebuild it from a clean ROM.
* `Black2_UnNerf_Pokestar.xdelta`, `White2_UnNerf_Pokestar.xdelta` — whole-ROM deltas keyed to the owner's dumps.
* `bps/` — the same targets as BPS keyed to the No-Intro dumps (`Pokemon - Black Version 2 ... .nds` CRC32 `D4427FD1`, `Pokemon - White Version 2 ... .nds` CRC32 `777EB04F`), plus xdeltas without secondary compression. Expected dump and target hashes: `bps/SOURCES.md`.
* `live/` — the ban-list + clause removal alone as **in-place, length-preserving** patches (IPS32 + BPS per game) that can be applied to a running game; the Arceus and Pokéstar parts stay in the whole-ROM files. `live/README.md` has the record spans, base and result hashes.

## Untested post-game draft (2026-12-01)

`postgame-untested/` holds an **UNTESTED DRAFT**, written and built but never played. A post-game patch tool for the Un-Nerf Black 2 and White 2 ROM: recurring legendaries, new-placement Victini, Keldeo, Meloetta and Genesect, the Key System keys. Note the Black 2 base mismatch in its README. Nothing above in this README changes. Read `postgame-untested/README.md` first and keep a backup of your save.

## Catch every Pokemon (2026-12-08, untested)

The default patches (`*_UnNerf_Pokestar.xdelta`, `bps/*_UnNerf_Pokestar.bps` and `.nocomp.xdelta`) now also put every wild entry the other version has and this one lacks on the same route, season and encounter type (grass, dark grass, shaking grass / dust clouds / shadows, surfing, fishing and their ripples), at the other version's levels, in a slot whose own species is duplicated in that group (no species leaves the wild). It is caught as the other version's Pokemon: a wrapper around the field overlay's wild-Pokemon creation sets only the origin game after the game's own creation (PID, IVs, nature, ability and gender are the game's own), and a wrapper around the capture met-data call puts that origin back after the game writes met location, date, level and ball. N's Pokemon and every other capture are unchanged. The marked slots use form bit 0x10, which the slot code keeps; out-of-range forms in unmarked slots are still cleared as before.

| Black 2 gains (caught as White 2) | White 2 gains (caught as Black 2) |
|---|---|
| Pinsir, Elekid, Skitty, Delcatty, Numel, Camerupt, Gorebyss, Petilil, Lilligant, Solosis, Duosion, Reuniclus, Rufflet | Heracross, Magby, Spoink, Grumpig, Huntail, Buneary, Lopunny, Cottonee, Whimsicott, Gothita, Gothorita, Gothitelle, Vullaby |
| also on more maps: Azumarill, Throh, Sawk, both Basculin forms, Minccino (264 entries) | also on more maps: Throh, Sawk, both Basculin forms, Trubbish (263 entries) |

| Game | Output SHA-1 | Output CRC32 | Size |
|---|---|---|---|
| Black 2 | `659d37ca14004cecfb8f819b3c121724970aa610` | `6D0C6EE6` | 288049760 |
| White 2 | `77c3231565bbb13d0890f4f642fd0ee79420ca33` | `F672FFF2` | 287710304 |

Checked: each patch applies to its No-Intro dump and gives the output above; both wrappers and the slot code were run from the patched ROMs in an ARM emulator; a Pokemon built for every placed species, form, map and level (min and max, Poke Ball and Ultra Ball) passes PKHeX legality as a wild Pokemon of the other version. Not checked: playing it. The top-level `.xdelta` files are now keyed to the No-Intro dumps as well (the owner's own dumps were not available). Not done: Hidden Grotto exclusives, swarms, and the Dreamyard Latios / Latias (a scripted encounter, not a wild table). The `live/` patches and the add-on rows keyed to the older default output are unchanged.

The capture wrapper is 58 bytes of Thumb code at arm9 0x0200408C-0x020040C5, in filler of the secure area between the SDK's live `svc; bx lr` stubs (the first build put it at 0x02004700, over one of those stubs; moved 2026-12-08). Boot and catch were then run on melonDS: in each game a wild native Pokemon was caught on the save's own route, and a placed exclusive was caught on a test copy that only points that route at the Route 5 table (zone data, no code change); both were read back and pass PKHeX legality with the right origin game, met location and ball.

Builder: `block-sources/nds-gen4-5/builders/exclusives-gen5/`.

## Take every choice and trade with yourself (2026-12-08, untested)

The default patches now also:
- **Take every one-of choice.** Bianca's starter case at the Aspertia lookout: talk to her again while she is there and take a starter you do not have yet. Lenora's Cover/Plume Fossil: talk to her in her study for the other one. The Battle Company boy's Miracle Seed / Mystic Water / Charcoal: talk again for the ones you have not received. Each extra uses the game's own give step (a full party or bag refuses; no PC-box path). Rivals still use the team of your first pick.
- **Trade with yourself.** After the Route 4 trader's Cottonee/Petilil trade, talk to her again: "Want to trade with yourself?" Yes lets you pick a party Pokemon; the game's trade demo runs, the same Pokemon comes back unchanged, and the game's own (normally unused) trade-evolution step runs, so Kadabra, Machoke, Graveler, Haunter, Boldore, Gurdurr and the held-item evolutions evolve (Everstone stops it; Karrablast/Shelmet need a partner and do not). No gives her usual talk. Her real trade, every other NPC trade and link trades are unchanged.

| Game | Output SHA-1 | Output CRC32 | Size |
|---|---|---|---|
| Black 2 | `1ebef39b04ad770012dd6cbdf3e6a7027dee1ffb` | `90A04C35` | 288070064 |
| White 2 | `375697833616c91a88e2cff6c9862bb06dc5dbe7` | `D123ACDD` | 287730444 |

Checked: each patch applies to its No-Intro dump and gives the output above; both ROMs boot on libmds from a save to the overworld; the changed trade callback was run from the patched ROMs in an ARM emulator (self trade: the party Pokemon is copied, the NPC Pokemon is not made, the evolution step runs with the trade method; NPC trade: unchanged path); the new script blocks were disassembled back. Not checked: playing it, or a PKHeX check of a Pokemon given in play (the gifts use the game's own unchanged give command). Builder: `block-sources/nds-gen4-5/builders/takeall-gen5/`.
