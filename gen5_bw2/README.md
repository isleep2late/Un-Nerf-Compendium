# Black 2 / White 2

* `POKESTAR.md` — the full patch (ban list, clauses, Arceus typing, Pokéstar validator fix, prop back-sprite fix) and how `bw2_nobanlist.py` + `tools/` rebuild it from a clean ROM.
* `Black2_UnNerf_Pokestar.xdelta`, `White2_UnNerf_Pokestar.xdelta` — whole-ROM deltas keyed to the No-Intro dumps (the one default, below).
* `bps/` — the same targets as BPS keyed to the No-Intro dumps (`Pokemon - Black Version 2 ... .nds` CRC32 `D4427FD1`, `Pokemon - White Version 2 ... .nds` CRC32 `777EB04F`), plus xdeltas without secondary compression. Expected dump and target hashes: `bps/SOURCES.md`.
* `history/` — every older form, listed in no catalog: the `live/` NoBanList in-place patches, the `postgame-untested/` drafts (q5, caps/c1), `pcevents/` and `delivery/` PCEVENTS layers, and the old per-block add-ons (`history/addons/`).

## The one default (2026-12-08, untested in play)

There is one patch per game and nothing else to stack. `Black2_UnNerf_Pokestar.xdelta`, `White2_UnNerf_Pokestar.xdelta`, `bps/*_UnNerf_Pokestar.bps` and `bps/*_UnNerf_Pokestar.nocomp.xdelta` all apply to the No-Intro dumps and give:

| Game | Clean SHA-1 | Output SHA-1 | Output CRC32 | Size |
|---|---|---|---|---|
| Black 2 | `e51e6dfb8678a3d19dcd2a10691b96a569ca0abb` | `d51c45e43ac5fbb4e7bdaad8e872e05126175f83` | `37053D15` | 289750308 |
| White 2 | `b5d7490be7b415b8f1e672a53e978a9cc667e56a` | `1db6b909b9662a74a57afa09606738fcb8723e70` | `8F200FFC` | 289410852 |

Built in one pass from the clean dump by `block-sources/nds-gen4-5/builders/unified/bw2.py`. Each line of its `STEPS` list is one feature; remove a line to leave that feature out:

1. `UNNERF_POKESTAR`: ban list and clauses off, Arceus typing, Pokestar validator fix, prop back sprites (`bw2_nobanlist.py`).
2. `CATCH_EVERY`: the other version's wild Pokemon (below).
3. `TAKE_ALL`: take every one-of choice and trade with yourself (below).
4. `POSTGAME`: after the Champion, the recurring legendaries, the new-placement Victini (Liberty Garden, Lv 15), the other version's Key System keys and the City key, the gifts (`postgame/gen5/gen5_postgame.py --no-choices`). The new-placement Keldeo, Meloetta and Genesect are left out because the PC event cards give those species.
5. `OTHERLEGEND`: after the Champion, the other version's Dragonspiral dragon and Dreamyard Lati when this version's is in the party (below).
6. `PCEVENTS`: the deliveryman in every Pokemon Center hands out 33 English/any-language event cards (the Black 2/White 2 list and the Black/White list) through the game's own Mystery Gift code, once each (below).
7. `LEVEL255`: levels to 255, experience follows the curves; the party list, summary, PC box and battle party show 3-digit levels.
8. `EVTOTAL`: the 510 EV total is lifted.
9. `REMATCH`: after the first Champion win, gym leaders, Elite Four and Champion rebattle with generated MultiBot-style Hackmons teams (LIVE, made in the game), team tier = wins so far (levels 100/100/150/200/250/255).
10. `FACILITY255`: Battle Subway, Trial House and PWT singles/doubles at level 255 for both sides.
11. `FACILITYHACKMONS`: Subway/Trial House/PWT sets generated on the fly (LIVE), 255 EVs in each flagged stat.
12. `GYMTEAMS`: first-fight gym leader, Elite Four and Champion teams are type-themed Hackmons teams (`block-sources/shared/gymteams`).

The Day Care experience clamp in overlay 36 is left at its retail value so overlays 36, 166 and 330 stay byte-identical to the previous default. Since 2026-12-09 the capture wrapper at arm9 0x0200408C calls the static-origin code (update below). Black 2 is now built from the No-Intro dump, so its Pokestar validator cave no longer sits in the arm9 secure area (the previous Black 2 default wrote 0x02004620-0x020046FF over an SDK stub at 0x02004666).

## 2026-12-11 update: experience shown past level 100 (LEVEL255)

Five more LEVEL255 sites (`caps.py`), all display only: the summary screen's "To Next Lv." (overlay 207) and its experience bar showed 0 and no bar at exactly level 100; the in-battle summary (overlay 287) showed "NEXT LV 0" and no bar at every level from 100 up; the battle party list's next-level value (overlay 287) at level 100. Each `cmp #100` becomes `cmp #255`. Nothing else in the ROM changed (overlay 207 is stored uncompressed now, so the ROM is 34816 bytes larger). Before: Black 2 `98603e10...` (`0BE1754D`, 289715492), White 2 `dfa5326d...` (`56BE74EE`, 289376036).

Checked (libmds, White 2, PKHeX-edited save): a Lv 101 Arceus shows 38624 to Lv 102 and a Lv 100 Giratina 1 point short shows "To Next Lv. 1" (was 0).

## 2026-12-09 update: the other version's legends, more event cards (untested)

Boot smoke test (2026-12-09, libmds headless melonDS core, no save): both outputs in the table above (Black 2 and White 2) boot and reach Professor Juniper's introduction after a few A presses. Nothing past the intro was played.

The outputs above (Black 2 `98603e10...`, White 2 `dfa5326d...`; first 12-09 build `979837a6...` / `6281c558...` without the Hidden Grotto entry; before: `6030e079...`, `c7638539...`) add:

- **The other version's legends** (step OTHERLEGEND, `block-sources/nds-gen4-5/builders/exclusives-gen5/other_legend5.py`).
  After the Champion, the re-armed battles give the other version's Pokemon when this version's is in the party:
  Dragonspiral Tower (script file 426, level 70): Black 2 gets RESHIRAM, White 2 ZEKROM; the Dreamyard (script file 304,
  level 68): Black 2 gets LATIAS, White 2 LATIOS. With any other party it is this version's, as before.
- **Caught as the other version.** The capture wrapper now calls 64 bytes of Thumb code placed in a free window of the
  arm9 secure-area filler (the builder picks a window with no SDK stub nearby). After the game writes the met data, a
  caught RESHIRAM, LATIAS or BUTTERFREE (Black 2) / ZEKROM, LATIOS or BEEDRILL (White 2) gets the other version as origin game, so PKHeX reads
  it as that version's static encounter. The unit test `exclusives-gen5/tests/unit_static_origin.py` runs the code for
  every game and species.
- **The other version's Hidden Grotto Pokemon.** The only grotto-only version exclusives are BEEDRILL (Black 2) and
  BUTTERFREE (White 2), both in grotto 14 (the `a/2/7/3` file holds both versions' tables). One of the four group
  entries of that rarity (the last one, its species stays in the other three) now gives the other version's species
  at the other version's levels (55-60), and the static-origin code stamps it as the other version: Black 2 gets
  BUTTERFREE caught as White 2, White 2 gets BEEDRILL caught as Black 2. The grotto's own hidden ability and shiny
  lock are the game's (PKHeX's grotto slot at location 143 wants both); neither species has any other wild
  encounter in Black 2/White 2, so stamping by species cannot touch a native capture (`place_grotto` in
  `exclusives5.py`).
- **The other version's swarm Pokemon.** Species found only in the other version's swarms are put in one grass slot
  of the same route (a slot whose species stays on that route), level 40-45, caught as the other version: Black 2 gets
  ILLUMISE (location 16), MINUN (19), MR. MIME (125), LEDIAN (127); White 2 gets VOLBEAT, PLUSLE, SUDOWOODO, ARIADOS on
  the same routes (`SWARMS` in `exclusives5.py`).
- **33 event cards.** The deliveryman now also takes the Black/White list (Victini, Darkrai, Zoroark, Reshiram, Zekrom,
  Mewtwo, Keldeo, Pikachu, ...). A card that only Black or White could receive comes with Black or White as origin game
  (PKHeX reads it as received there and moved over); cards that shared a card ID get their own. The English Mewtwo
  card (Black/White only) is back this way.

Checked: the builder runs clean from the No-Intro dumps; the xdelta, nocomp xdelta and BPS re-apply to give the SHA-1s
above; the origin code passes its unit test; a PKHeX.Core model check (species, met location, level, origin game; the
v105 `pk5check` tool) passes all 8 new Black 2/White 2 encounters as the other version and fails them as this version.
Not checked: playing it, the two battles, the grotto, receiving the new cards. The grotto entry was checked only
against PKHeX's encounter table (location 143, levels 55-60, both versions) and the unit test (12 and 15 added).

## Catch every Pokemon (2026-12-08, untested; step CATCH_EVERY, the output table is that step alone)

The default patches (`*_UnNerf_Pokestar.xdelta`, `bps/*_UnNerf_Pokestar.bps` and `.nocomp.xdelta`) now also put every wild entry the other version has and this one lacks on the same route, season and encounter type (grass, dark grass, shaking grass / dust clouds / shadows, surfing, fishing and their ripples), at the other version's levels, in a slot whose own species is duplicated in that group (no species leaves the wild). It is caught as the other version's Pokemon: a wrapper around the field overlay's wild-Pokemon creation sets only the origin game after the game's own creation (PID, IVs, nature, ability and gender are the game's own), and a wrapper around the capture met-data call puts that origin back after the game writes met location, date, level and ball. N's Pokemon and every other capture are unchanged. The marked slots use form bit 0x10, which the slot code keeps; out-of-range forms in unmarked slots are still cleared as before.

| Black 2 gains (caught as White 2) | White 2 gains (caught as Black 2) |
|---|---|
| Pinsir, Elekid, Skitty, Delcatty, Numel, Camerupt, Gorebyss, Petilil, Lilligant, Solosis, Duosion, Reuniclus, Rufflet | Heracross, Magby, Spoink, Grumpig, Huntail, Buneary, Lopunny, Cottonee, Whimsicott, Gothita, Gothorita, Gothitelle, Vullaby |
| also on more maps: Azumarill, Throh, Sawk, both Basculin forms, Minccino (264 entries) | also on more maps: Throh, Sawk, both Basculin forms, Trubbish (263 entries) |

| Game | Output SHA-1 | Output CRC32 | Size |
|---|---|---|---|
| Black 2 | `659d37ca14004cecfb8f819b3c121724970aa610` | `6D0C6EE6` | 288049760 |
| White 2 | `77c3231565bbb13d0890f4f642fd0ee79420ca33` | `F672FFF2` | 287710304 |

Checked: each patch applies to its No-Intro dump and gives the output above; both wrappers and the slot code were run from the patched ROMs in an ARM emulator; a Pokemon built for every placed species, form, map and level (min and max, Poke Ball and Ultra Ball) passes PKHeX legality as a wild Pokemon of the other version. Not checked: playing it. The top-level `.xdelta` files are now keyed to the No-Intro dumps as well (the owner's own dumps were not available). Hidden Grotto exclusives, the Dreamyard Latios / Latias and the swarm-only species are in the 2026-12-09 update above. The `live/` patches and the add-on rows keyed to the older default output are unchanged.

The capture wrapper is 58 bytes of Thumb code at arm9 0x0200408C-0x020040C5, in filler of the secure area between the SDK's live `svc; bx lr` stubs (the first build put it at 0x02004700, over one of those stubs; moved 2026-12-08). Boot and catch were then run on melonDS: in each game a wild native Pokemon was caught on the save's own route, and a placed exclusive was caught on a test copy that only points that route at the Route 5 table (zone data, no code change); both were read back and pass PKHeX legality with the right origin game, met location and ball.

Builder: `block-sources/nds-gen4-5/builders/exclusives-gen5/`.

## Take every choice and trade with yourself (2026-12-08, untested; step TAKE_ALL, the output table is that step alone)

The default patches now also:
- **Take every one-of choice.** Bianca's starter case at the Aspertia lookout: talk to her again while she is there and take a starter you do not have yet. Lenora's Cover/Plume Fossil: talk to her in her study for the other one. The Battle Company boy's Miracle Seed / Mystic Water / Charcoal: talk again for the ones you have not received. Each extra uses the game's own give step (a full party or bag refuses; no PC-box path). Rivals still use the team of your first pick.
- **Trade with yourself.** After the Route 4 trader's Cottonee/Petilil trade, talk to her again: "Want to trade with yourself?" Yes lets you pick a party Pokemon; the game's trade demo runs, the same Pokemon comes back unchanged, and the game's own (normally unused) trade-evolution step runs, so Kadabra, Machoke, Graveler, Haunter, Boldore, Gurdurr and the held-item evolutions evolve (Everstone stops it; Karrablast/Shelmet need a partner and do not). No gives her usual talk. Her real trade, every other NPC trade and link trades are unchanged.

| Game | Output SHA-1 | Output CRC32 | Size |
|---|---|---|---|
| Black 2 | `1ebef39b04ad770012dd6cbdf3e6a7027dee1ffb` | `90A04C35` | 288070064 |
| White 2 | `375697833616c91a88e2cff6c9862bb06dc5dbe7` | `D123ACDD` | 287730444 |

Checked: each patch applies to its No-Intro dump and gives the output above; both ROMs boot on libmds from a save to the overworld; the changed trade callback was run from the patched ROMs in an ARM emulator (self trade: the party Pokemon is copied, the NPC Pokemon is not made, the evolution step runs with the trade method; NPC trade: unchanged path); the new script blocks were disassembled back. Not checked: playing it, or a PKHeX check of a Pokemon given in play (the gifts use the game's own unchanged give command). Builder: `block-sources/nds-gen4-5/builders/takeall-gen5/`.
