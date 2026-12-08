# HeartGold / SoulSilver: PC events delivery add-on

**UNTESTED ON HARDWARE (2026-12-07): proven on the libmds emulator core only; no person has played it.**

Each Pokemon Center / Poke Mart deliveryman hands out one random real event Pokemon the save has not received yet. It works through the game's own Mystery Gift: a real queued gift still comes first. With a full party nothing is given, and the gift keeps waiting in the save. Once everything has been received he no longer appears. How it works and how to rebuild it: `block-sources/nds-gen4-5/builders/pcevents4/README.md`.

Apply the BPS to the **Un-Nerf output** named below, not to the clean dump. The BPS checks its input CRC-32 and refuses anything else.

| Patch | Input (Un-Nerf output) SHA-1 | Input CRC-32 | Output SHA-1 | Output CRC-32 | Size |
|---|---|---|---|---|---|
| `HeartGold_UnNerf.PCEVENTS.bps` | `93f950590eff7bb492c10853d87998b1d668399e` | `d46a71ed` | `b65db278d737de6d30f3fb48e837250329f9a81e` | `19d7323e` | 1014451 bytes |
| `SoulSilver_UnNerf.PCEVENTS.bps` | `587ecbb100f4e92528d3aa6e3a4b2f4ac7ded8f0` | `37c7a6bf` | `e59cbf70a32c09c32a2a3e35e1a0b83d97bf213f` | `a05cc64c` | 1014443 bytes |

The inputs are the `[Un-Nerf UNTESTED]` outputs of `../hgss_unnerf.py` (see `../README.md`). The tables hold 34 cards.

Checks run on libmds by scripted key presses (22 of 22 per game): the unpatched Un-Nerf build gives nothing. The patched build has the gift waiting, gives it, and the party grows by one with the species from the table. The card is marked received, the slot is freed, and the in-game save keeps the mark. Reloading offers another card; a full party gets nothing and the gift waits (also across a save); with room again it is given; over six boots more than one card is given, down to one left and none left. PKHeX LegalityAnalysis called each received Pokemon legal. The checks used lane test saves made on the clean games. Not checked: hardware, phones, and saves from a long playthrough.
