**UNTESTED BETA (rebuilt 2026-12-09 round 2 with the event deliveryman). Boot smoke test 2026-12-09 on libmds: a save continues into the overworld and, with a retail Black 2 save, the Nimbasa Center deliveryman handed over an event Pokemon (Palkia) into the free party slot. Nobody has played it.**
# Blaze Black 2 Redux 1.4.1: the one Un-Nerf patch

Apply to the plain hack (`Pokemon Black 2 Redux Complete (v1.4.1)`, SHA-1 `3a51c56e46280edc9bac1c30d0d1ab899b760076`). Result: SHA-1 `b41a37038844fa9f7cf0e9c1ffe9c28894940897`, CRC-32 `14fe67b3`, 291270840 bytes (the 2026-12-08 build without the deliveryman was `c181536e2989156821a0c90fb11c0dfab14511d7`; its patch is `history/BB2Redux1.4.1_UnNerf.20261208-before-pcevents.xdelta`).

| file | format | apply |
|---|---|---|
| `BB2Redux1.4.1_UnNerf.xdelta` | VCDIFF (xdelta3 3.0.11, `-9 -S djw`) | `xdelta3 -d -B 291270840 -s <plain hack>.nds BB2Redux1.4.1_UnNerf.xdelta out.nds` |
| `bps/BB2Redux1.4.1_UnNerf.bps` | BPS | `flips --apply bps/BB2Redux1.4.1_UnNerf.bps <plain hack>.nds out.nds` |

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
| PCEVENTS | the Mystery Gift deliveryman hands out real English Black 2 / White 2 event Pokemon the save has not received, one random card per talk until none is left (12 cards, the same table and code as the Black 2 / White 2 default: `builders/pcevents-gen5/build.sh`, GAME=b2us); a real queued Wonder Card still comes first |

Level 255: yes (display fixed). 510 EV total: lifted. The EVless build keeps EVless battle yields; vitamins and wings still give EVs.
Gym teams: written by the shared Gen 5 writer, which finds every trainer with the leader's name and class (all starter and
rematch-slot variants); the REMATCH trainers the block appends are kept as the REMATCH step built them.
The UNNERF step reads the existing Redux Un-Nerf build (the same file the earlier add-ons used); its own source is not in this repository.
PCEVENTS on this hack (2026-12-09, first build; see Round 2 below for the fix and the boot result): the builder checks the game code and that `FindMysteryCard` in overlay 33 has the retail bytes before it places the hook (both match in this hack), so the retail code went in unchanged. Checked: both patches re-apply to the plain hack and give the result SHA-1. NOT checked: the rebuilt ROM was not booted, and no event was handed out in this hack (the same code is proven on the retail default only).
Not run: no take-all, self-trade or catch-every exists for this hack. No in-game test of REMATCH, the facilities or the gym fights.

Every earlier add-on, mix and +pieces build is in `history/` (no catalog lists it).

## Round 2 fix (2026-12-09)

The first 2026-12-09 deliveryman build (`24f1140c21423fd1f07573aed1329864d419be73`) wrote the new files at the ROM size in the header, but Redux keeps 24 files and the overlay table after that size, so they were overwritten and a save loaded to a black screen. `builders/pcevents-gen5/patch.py` now places the new data after every region the ROM uses (header size, FAT files, FNT/FAT, overlay tables, ARM9/ARM7, banner); for retail Black 2 / White 2 the result is unchanged. Only overlay 33 differs from the 2026-12-08 build, plus the new `is2l/pcevents.bin` file.
