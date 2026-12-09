# Legends: Arceus (1.1.1, title 01001F5010DFA000, main build id AEE8F150DDA1B5A838806E1A5EA6827AD9F3C51E)

**UNTESTED: built and gate-checked on gyarados (every patch re-applied to a copy of the clean 1.1.1 files); nothing here has been booted in an emulator or on a Switch.**

## The unified default: `unified/01001F5010DFA000/`

- `exefs/is2l-unc.pchtxt` (emulators) and `ips/AEE8F150DDA1B5A838806E1A5EA6827AD9F3C51E.ips` (Atmosphere `exefs_patches`, IPS32): the code blocks.
- `exefs/subsdk9`: the FACILITYHACKMONS LIVE module.
- RomFS: every changed RomFS file is a BPS against the clean 1.1.1 file, inside the recipe `switch-recipes/unify-20261209/is2l-legends-arceus-1.1.1-unify-20261209.recipe.zip` (`is2l-delta/deltas.json` lists target, source SHA-1 and result SHA-1). The 2026-12-08 recipe (`switch-recipes/unify-20261208/`) is kept.
- `MANIFEST.json`: blocks, SHA-1s, and under `trainers` the team written into each trainer file.

Build: first `pla-v106/tools/build-latr.sh` (the trainer/gift-table FlatBuffers tool, needs .NET 10 and the q7fb pkNX build in the work folder), then `block-sources/switch/builders/postgame/switch-gen89/pla-unify/build.sh <new out folder>` (one `BLOCKS+=` line per block; comment a line out to leave a block out), check with `verify.py`.

## Blocks

| Block | What it does | Where |
|---|---|---|
| B3 | Both other lab starters, legendaries back after the story, Dialga/Palkia/Arceus after a won rematch, Regigigas once per visit | RomFS (scripts, triggers, field archive) |
| LEVEL255 | Maximum level 255 | ExeFS |
| EFFORT (new 2026-12-09) | Effort levels: every Grit item (Dust, Gravel, Pebble, Rock) raises any stat that is below 10 by one level. Retail only lets Dust work below 3, Gravel 3-5, Pebble 6-8 and Rock at 9. The level 10 maximum is retail (PKHeX checks 0-10). Patched: the "can this Grit be used" check, the per-stat apply and the stat-picker mask (13 rows) | ExeFS, source `pla-v106/effort/effort.py` |
| FACILITY255 | Eternal Battle Reverie foes at Lv 255 (needs LEVEL255) | RomFS `poke_event_encount.bin` |
| FACILITYHACKMONS | Reverie foes are MultiBot Hackmons teams (POOL in RomFS, LIVE module in ExeFS) | RomFS + ExeFS |
| TEAMS (new 2026-12-09, needs LEVEL255) | The trainer-team equivalent of GYMTEAMS: every story and character trainer battle (`trdata_trainerNN_*`, 59 files: Volo, the wardens' and clan battles, the rival, the Galaxy members) gets a full six-Pokemon MultiBot Hackmons team at Lv 255. Noble battles are not trainer battles and stay retail. The 242 one-Pokemon `single_*` battles and the Volo/Giratina file stay retail | RomFS `bin/trainer/`, source `pla-v106/teams/teams.py` |
| REMATCH (new 2026-12-09, needs LEVEL255) | The game's own repeatable ladders (`trainer01/02/03_11`-`_20`, the post-game `trainer30`-`38` `_01`-`_05`, 75 files) get six-Pokemon MultiBot Hackmons teams with the ladder 100 / 150 / 200 / 250 / 255 (then 255) by step | RomFS `bin/trainer/` |
| PCEVENTS (new 2026-12-09, needs B3) | Mystery Gift delivery: every time you enter Jubilife Village (from story phase 12600, right after the lab starter pick), one random not-yet-received Legends: Arceus Wonder Card Pokemon (all 11 Pokemon cards in PKHeX's `wa8` event database: cards 138 Happiny, 151 Clefairy, 301 Piplup, 801 Hisuian Growlithe, 1201 Regigigas, 1202 Piplup, 1203 Hisuian Growlithe, and the HOME cards 9018 Rowlet, 9019 Cyndaquil, 9020 Oshawott, 9027 Enamorus) is given with the game's own "You received ...!" jingle and add command, until none remain. Each gift is a new `poke_add.bin` row carrying the card's species, form, gender, level, nature, ability slot, shiny lock, fixed IVs or guaranteed perfect IVs, moves and ball. Party and pastures full: the game's own "Boxes are full" line and nothing is given or marked. Item cards (round 2): the 5 item Wonder Cards in `wa8` (303: 50 of item 92; 802: 20 of item 1713; 1803: 30 of item 1748; 1805: 30 each of items 1712, 1750, 1747; 1806: 5 each of items 1761, 50, 91) are in the same random draw. Items are ADDED with the bag's own `AddItemToLimit` after the bag's own `IsAddItem` check for every item on the card; if any item does not fit, the game's "can't carry" line shows and nothing is given or marked. Clothing cards (1801, 1804, 1810) are not delivered. Received cards (Pokemon bits 0-10, item cards bits 11-15) are a bitmask in the event work `WEVE_SUB014_CLEAR_NPC_TALK` (defined in the game's table, used by no script or trigger) | RomFS: `poke_add.bin`, `ev_sub199_0000.blua` (B3's script plus one branch), `trigger_quest_sub199.bin` (B3's triggers plus 12), source `pla-v106/events/` |
| RESPAWNPLUS (new 2026-12-09, needs B3) | More legendaries back after the story, the same way B3 brings back the lake trio, Heatran and Cresselia: Landorus, Thundurus, Tornadus, Enamorus, Darkrai and Shaymin each get one new spawner (a copy of the retail resting spawner, same spot, Lv. 70) whose condition is `WPHA_STORY >= 107000` and whose new encounter table has no "not caught yet" check, so each keeps appearing after you catch it. Retail spawners and tables are unchanged. Darkrai and Shaymin appear without the retail save-data bonus | RomFS `resident_release.gfpak` (B3's 10 changed files plus 4 more spawner archives and 6 new entries), source `pla-v106/respawn/` |
| RANKFILTER | Optional, off, not in the recipe: every Reverie challenge regardless of rank | RomFS optional BPS |

Teams come from `pla-v106/teams/pool64.json` (the 64 MultiBot Hackmons teams built for the Reverie, Legends: Arceus species and moves only, effort level 10 on every stat). Trainer files are rebuilt with `pla-v106/tools/latr` (pkNX `TrainerData` FlatBuffers schema; every file re-read after writing); they are content-equal to retail except the team, not byte-equal.

## Boot smoke test

Not run (2026-12-09 round 2). Eden is on gyarados, but a Legends: Arceus boot needs a separate scratch Eden user folder with keys, firmware and the 1.1.1 update installed under Xvfb, which does not fit the 10-minute test budget. The block is UNTESTED.

## Open (needs a run on the game)
- PCEVENTS round 2 fix: card 1201 Regigigas now gets its 3 guaranteed perfect IVs (round 1 read the IV code from the wrong slot and gave it random IVs).
- PCEVENTS ability: Wonder Cards that fix the hidden ability (138, 301, 801, 9018-9020) are written with `poke_add` ability value 4 and fixed first-ability cards with 2; retail rows only use 0 (random first/second), so the 2/4 meaning is unchecked.
- PCEVENTS fixed PID: the HOME cards 9018, 9019, 9020 and 9027 have a fixed PID/EC in the card; `poke_add` cannot set it, so PKHeX can flag those four even after an OT/met fix.
- PCEVENTS item cards: the item get/fail lines come from `script/fld_item.dat` loaded by the branch itself; unchecked on the game.
- PCEVENTS legality: `poke_add` has no fields for the card's OT, TID, met location or language, so a delivered Pokemon carries your OT and the met location where it was added. PKHeX matches a WA8 card on those, so it may flag the gift until the app's save-side fix (set OT/TID/met location from the card) runs. The species, level, moves, IVs, nature, ability and ball match the card.
- That the enter-village trigger runs the delivery script and its result triggers from `trigger_quest_sub199.bin`, and that `WEVE_SUB014_CLEAR_NPC_TALK` is saved.
- That six-Pokemon teams load in battles whose retail team is smaller.
- RESPAWNPLUS: that the copied spawners appear in the post-game (same open point as B3's respawns).
- That the Grit menu shows every Grit item as usable for a stat below 10.
