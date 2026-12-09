# Platinum: PC events delivery add-on

**UNTESTED ON HARDWARE (2026-12-07): proven on the libmds emulator core only; no person has played it.**

Each Pokemon Center / Poke Mart deliveryman hands out one random real event Pokemon the save has not received yet. It works through the game's own Mystery Gift: a real queued gift still comes first. With a full party nothing is given, and the gift keeps waiting in the save. Once everything has been received he no longer appears. How it works and how to rebuild it: `block-sources/nds-gen4-5/builders/pcevents4/README.md`.

Apply the BPS to the **Un-Nerf output** named below, not to the clean dump. The BPS checks its input CRC-32 and refuses anything else.

| Patch | Input (Un-Nerf output) SHA-1 | Input CRC-32 | Output SHA-1 | Output CRC-32 | Size |
|---|---|---|---|---|---|
| `Platinum_UnNerf_Full.PCEVENTS.bps` | `1086d5dc4cda7206557ce8abb97deb88fa8b07cf` | `3b347ccf` | `55623b772e08d58572f96e0901edef3469a1ec07` | `c6f97324` | 1040893 bytes |

The input is the output of `../bps/Platinum_UnNerf_Full.bps` (see `../bps/SOURCES.md`). The table holds 21 cards: since 2026-12-08 (rebuilt over the take-all output) only cards distributed in English (`--lang ENG`), one per card ID; the checks below were run on the earlier 51-card build.

Checks run on libmds by scripted key presses (22 of 22 per game): the unpatched Un-Nerf build gives nothing. The patched build has the gift waiting, gives it, and the party grows by one with the species from the table. The card is marked received, the slot is freed, and the in-game save keeps the mark. Reloading offers another card; a full party gets nothing and the gift waits (also across a save); with room again it is given; over six boots more than one card is given, down to one left and none left. PKHeX LegalityAnalysis called each received Pokemon legal. The checks used lane test saves made on the clean games. Not checked: hardware, phones, and saves from a long playthrough.
