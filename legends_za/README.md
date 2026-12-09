# Pokemon Legends: Z-A (title 0100F43008C44000)

UNTESTED: every block here was built and checked on the host only. None of them has been booted in a game, an emulator or a device (this machine has no Switch emulator; round 2, 2026-12-09, could not boot-test).

Main build id 7222E13ECF6ADB3249B5DD5C57FA40B102245FCE. The 1.0.1 update ships the same main as 1.0.0, so the exefs patches load on both. The romfs patches are BPS deltas made against the 1.0.0 base romfs (inner files of `data.trpfs`, plus a loose-file `data.trpfd`). The is2l applier checks each source SHA-1 and refuses a file that does not match, so a 1.0.1 romfs that changed one of these files is refused rather than broken.

## Layout
- `unified/0100F43008C44000/`: the default, all blocks on.
  - `exefs/is2l-unc.pchtxt` (emulator) and `ips/<build id>.ips` (Atmosphere IPS32): LEVEL255 + EVTOTAL rows.
  - `romfs/**.bps`: BPS deltas against the clean inner files; `romfs/arc/data.trpfd.loose.json` marks the changed files as loose so LayeredFS loads them.
  - `MANIFEST.json`: source/result SHA-1s for every file and the per-block notes.
- `blocks/<BLOCK>/0100F43008C44000/`: each block on its own, same shape. REMATCH and FACILITY255 carry LEVEL255 in their exefs (they need it).
- `recipes/`: is2l recipe zips (`is2l-delta/deltas.json` plus the deltas), one per block and one for the unified default.
- `SHA1SUMS.txt`: every file in this folder.

Builder: `block-sources/switch/builders/postgame/switch-gen89/za-unify/build.sh <out>` (`ZA_BLOCKS="..."` picks a subset). `check.py <out> <clean>` re-decodes the results with flatc and checks every edit.

## Blocks
- LEVEL255, EVTOTAL: exefs, see `block-sources/switch/builders/postgame/switch-gen89/za-q14/README.md`.
- REMATCH (needs LEVEL255): the rematch trainers (`za_inf_*`, 46 teams) are raised: the first rematch set to level 100, the strong set (`za_inf_strong_*`) to level 255.
- FACILITY255 (needs LEVEL255): every battle-facility team (`za_rank_inf*`, `Ev_sys_rest*`, 178 teams) is set to level 255.
- FACILITYHACKMONS: the same 178 facility teams get fixed-seed (per trainer id) Hackmons sets: species drawn from a 60-strong pool of strong Pokemon (legendaries, pseudo-legendaries and other top picks) that the game already has trainer data for, four moves drawn from a 42-move pool of strong moves, all IVs 31, no item, no Mega Evolution. Same trainer, same team every time.
- PCEVENTS (Mystery Gift delivery person): the Pokemon Center lady in each of the 9 Lumiose Pokemon Centers gives one event Pokemon per talk, after the main story (phase 30600), until none remain; then she goes back to her normal lines. Each gift has its own unused event flag, so each one is given once per save. The list is every Pokemon Wonder Card in PKHeX's Z-A database (`wa9`, 28 gifts, Vivillon in each of its patterns), in card order. Each gift is added as a field Pokemon row (species, form, level, nature, IVs, moves, held item, shininess, alpha, size as on the card). Each gift's met location is the card's own (a lovely place 40001, a Pokemon Center 40010, a Pokemon event 40030, Pokemon HOME 30018), given through the gift command's met-location label. The 21 cards whose OT comes from the save (Vivillon patterns, Ralts, Charizard, the HOME starters) then match the card on OT, ID, met location, level, IVs and moves; the 7 cards with a fixed event OT (cards 0101, 0102, 0105, 0603, 1613, 1616, 9034) still get the player as OT. Limit: they are added through the in-game gift path, so the Fateful Encounter flag, card ribbons and the card's ball are not set, and PKHeX can still flag them.

## SHA-1
See `SHA1SUMS.txt`. Unified default IPS: 087edc8b0bfa401ad95bb95a379ce446d025f9eb (clean main ac59cac0cc7e734061aed5c9f020a4be5eae7534).

## Round 2 fixes (2026-12-09)
- The PCEVENTS trigger patch (`romfs/ik_event/bin/trigger/map/trigger_map_t2.bin.bps`) sat under a path the repo's `**/bin/` ignore rule hides, so round 1 committed the folder sets without it. It is now force-added in `unified/` and `blocks/PCEVENTS/`. The recipe zips always had it.
- The first gift used `flag_Ev_temp_temp` as its received flag; a temp flag can be cleared, which would make that gift repeat. It now uses the unused `flag_Ev_m04_4009`. All 28 flags are checked unused by every base trigger file (main, sub, global, map, battle), not only the map triggers.
- Gifts now carry the card's met location instead of Lumiose City.

