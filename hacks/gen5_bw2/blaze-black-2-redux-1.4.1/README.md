**UNTESTED BETA (built 2026-12-08). Booted on libmds only; nobody has played it.**
# Blaze Black 2 Redux 1.4.1: the one Un-Nerf patch

Apply to the plain hack (`Pokemon Black 2 Redux Complete (v1.4.1)`, SHA-1 `3a51c56e46280edc9bac1c30d0d1ab899b760076`). Result: SHA-1 `c181536e2989156821a0c90fb11c0dfab14511d7`, CRC-32 `8e933a7c`, 291241248 bytes.

| file | format | apply |
|---|---|---|
| `BB2Redux1.4.1_UnNerf.xdelta` | VCDIFF (xdelta3 3.0.11, `-9 -S djw`) | `xdelta3 -d -B 291241248 -s <plain hack>.nds BB2Redux1.4.1_UnNerf.xdelta out.nds` |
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

Level 255: yes (display fixed). 510 EV total: lifted. The EVless build keeps EVless battle yields; vitamins and wings still give EVs.
Gym teams: written by the shared Gen 5 writer, which finds every trainer with the leader's name and class (all starter and
rematch-slot variants); the REMATCH trainers the block appends are kept as the REMATCH step built them.
The UNNERF step reads the existing Redux Un-Nerf build (the same file the earlier add-ons used); its own source is not in this repository.
Not run: no take-all, self-trade or catch-every exists for this hack. No in-game test of REMATCH, the facilities or the gym fights.

Every earlier add-on, mix and +pieces build is in `history/` (no catalog lists it).
