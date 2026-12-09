**UNTESTED BETA (rebuilt 2026-12-09 round 2 with the event deliveryman). Boot smoke test 2026-12-09 on libmds: a save continues into the overworld. Nobody has played it.**
# Volt White 2 Redux EVless 1.4.1: the one Un-Nerf patch

Apply to the plain hack (`Pokemon Volt White 2 Redux Complete EVless (v1.4.1)`, SHA-1 `9cb100024fc19c0e932eac4a4b67b7beccdabb46`). Result: SHA-1 `459d8b8aab0227e892905ac6913afc3342e69b3d`, CRC-32 `4fb84f0c`, 290930872 bytes (the 2026-12-08 build without the deliveryman was `51445a121b376c8841dcea3b7ddc20e23704e9ad`; its patch is `history/VW2ReduxEVless1.4.1_UnNerf.20261208-before-pcevents.xdelta`).

| file | format | apply |
|---|---|---|
| `VW2ReduxEVless1.4.1_UnNerf.xdelta` | VCDIFF (xdelta3 3.0.11, `-9 -S djw`) | `xdelta3 -d -B 290930872 -s <plain hack>.nds VW2ReduxEVless1.4.1_UnNerf.xdelta out.nds` |
| `bps/VW2ReduxEVless1.4.1_UnNerf.bps` | BPS | `flips --apply bps/VW2ReduxEVless1.4.1_UnNerf.bps <plain hack>.nds out.nds` |

The patch is built in one pass by `block-sources/nds-gen4-5/builders/unified/hacks.py` (STEPS list at the top; comment a
line out to drop that feature and rebuild):

| step | what it does |
|---|---|
| UNNERF | the hack's Un-Nerf set (ban list, clauses, rule caps, Soul Dew, Arceus typing, ...) |
| PIECES | the retail Un-Nerf pieces carried to the hack (`builders/postgame/r8c-hacks45`) |
| LEVEL255 | levels to 255, experience follows each curve; level display 128-255 fixed (summary, battle party, number widths) |
| EVTOTAL | the 510 EV total is lifted (each stat still stops at 255) |
| REMATCH | LIVE: after the first Champion win, leaders/E4/Champion offer a rematch with a team generated in the game from the hack's own data; team by won rematches (ladder pick: levels 100/100/150/200/250/255) |
| FACILITY255 | facility opponents at level 255 |
| FACILITYHACKMONS | LIVE: facility sets generated in the game (hackmons) |
| POSTCREATE | REMATCH post-create step (EVs, nature, natural ability slot on the rematch members) |
| GYMTEAMS | first-fight MultiBot type-themed Hackmons teams (Lv 255) for the gym leaders, Elite Four and Champion (`block-sources/shared/gymteams`) |
| PCEVENTS | the Mystery Gift deliveryman hands out real English Black 2 / White 2 event Pokemon the save has not received, one random card per talk until none is left (12 cards, the same table and code as the Black 2 / White 2 default: `builders/pcevents-gen5/build.sh`, GAME=w2us); a real queued Wonder Card still comes first |

Level 255: yes (display fixed). 510 EV total: lifted. The EVless build keeps EVless battle yields; vitamins and wings still give EVs.
Gym teams: written by the shared Gen 5 writer, which finds every trainer with the leader's name and class (all starter and
rematch-slot variants); the REMATCH trainers the block appends are kept as the REMATCH step built them.
The UNNERF step reads the existing Redux Un-Nerf build (the same file the earlier add-ons used); its own source is not in this repository.
PCEVENTS on this hack (2026-12-09, first build; see Round 2 below for the fix and the boot result): the builder checks the game code and that `FindMysteryCard` in overlay 33 has the retail bytes before it places the hook (both match in this hack), so the retail code went in unchanged. Checked: both patches re-apply to the plain hack and give the result SHA-1. NOT checked: the rebuilt ROM was not booted, and no event was handed out in this hack (the same code is proven on the retail default only).
Not run: no take-all, self-trade or catch-every exists for this hack. No in-game test of REMATCH, the facilities or the gym fights.

Every earlier add-on, mix and +pieces build is in `history/` (no catalog lists it).

## Round 2 fix (2026-12-09)

The first 2026-12-09 deliveryman build (`c67e20ddb67a3a9e672b50c1ec0572ec7847f265`) wrote the new files at the ROM size in the header, but Redux keeps 24 files and the overlay table after that size, so they were overwritten and a save loaded to a black screen. `builders/pcevents-gen5/patch.py` now places the new data after every region the ROM uses (header size, FAT files, FNT/FAT, overlay tables, ARM9/ARM7, banner); for retail Black 2 / White 2 the result is unchanged. Only overlay 33 differs from the 2026-12-08 build, plus the new `is2l/pcevents.bin` file.
