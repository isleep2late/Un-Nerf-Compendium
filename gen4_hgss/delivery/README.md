# HeartGold / SoulSilver: PC events delivery add-on

**UNTESTED ON HARDWARE (2026-12-07): proven on the libmds emulator core only; no person has played it.**

Each Pokemon Center / Poke Mart deliveryman hands out one random real event Pokemon the save has not received yet. It works through the game's own Mystery Gift: a real queued gift still comes first. With a full party nothing is given, and the gift keeps waiting in the save. Once everything has been received he no longer appears. How it works and how to rebuild it: `block-sources/nds-gen4-5/builders/pcevents4/README.md`.

Apply the BPS to the **Un-Nerf output** named below, not to the clean dump. The BPS checks its input CRC-32 and refuses anything else.

| Patch | Input (Un-Nerf output) SHA-1 | Input CRC-32 | Output SHA-1 | Output CRC-32 | Size |
|---|---|---|---|---|---|
| `HeartGold_UnNerf.PCEVENTS.bps` | `bed05fd1647163451378c2695d9607afc4878c56` | `04eac39e` | `07ab20c613e623c0f13c5ed9d8dabd6245500937` | `c3c13ef9` | 1010304 bytes |
| `SoulSilver_UnNerf.PCEVENTS.bps` | `76f8e0e899f71d45d1e420ef07a4006649546e75` | `932c2a9e` | `b4178e12b88ab423942951e679dadef76c8241ba` | `246e24fc` | 1010312 bytes |

The inputs are the `[Un-Nerf UNTESTED]` outputs of `../hgss_unnerf.py` (see `../README.md`). The tables hold 17 cards: since 2026-12-08 (rebuilt over the take-all output) only cards distributed in English (`--lang ENG`), one per card ID; the ARM9 grows over file 0, which moves to the ROM end. The checks below were run on the earlier 34-card build over `93f95059...` / `587ecbb1...`; the new build was only booted on libmds.

Checks run on libmds by scripted key presses (22 of 22 per game): the unpatched Un-Nerf build gives nothing. The patched build has the gift waiting, gives it, and the party grows by one with the species from the table. The card is marked received, the slot is freed, and the in-game save keeps the mark. Reloading offers another card; a full party gets nothing and the gift waits (also across a save); with room again it is given; over six boots more than one card is given, down to one left and none left. PKHeX LegalityAnalysis called each received Pokemon legal. The checks used lane test saves made on the clean games. Not checked: hardware, phones, and saves from a long playthrough.
