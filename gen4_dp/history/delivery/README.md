# Diamond / Pearl: PC events delivery add-on

**UNTESTED ON HARDWARE (2026-12-08): proven on the libmds emulator core only; no person has played it.**

The Poke Mart deliveryman hands out one random real event Pokemon the save has not received yet. It works through the game's own Mystery Gift: a real queued gift still comes first. With a full party nothing is given, and the gift keeps waiting in the save. Once everything has been received he no longer appears. How it works and how to rebuild it: `block-sources/nds-gen4-5/builders/pcevents4/README.md`.

Apply the BPS to the **Un-Nerf output** named below (`../bps/Diamond_UnNerf.bps` / `../bps/Pearl_UnNerf.bps` applied to the No-Intro Rev 5 dump), not to the clean dump. The BPS checks its input CRC-32 and refuses anything else.

| Patch | Input (Un-Nerf output) SHA-1 | Input CRC-32 | Output SHA-1 | Output CRC-32 | Size |
|---|---|---|---|---|---|
| `Diamond_UnNerf.PCEVENTS.bps` | `dd5bc37dd0d6e2f51edf9fcad14e5e3e201f02cc` | `598420cb` | `d7fb41a6e395c041e61ca9fd517df671ecda34ae` | `e8a678fe` | 1042646 bytes |
| `Pearl_UnNerf.PCEVENTS.bps` | `d5dfa77796627a1b07525e8e3a8c87d3fdcf1acb` | `76a63c30` | `85b2847cfbf3513d9fa8dc4ca6fe3093064a2fc1` | `af84d529` | 1063125 bytes |

The tables hold 35 cards (rebuilt 2026-12-08 over the take-all output; the checks below were run on the earlier build): the Diamond/Pearl event cards PKHeX knows that were distributed in English (`--lang ENG`), one per card ID. Korean cards are left out: PKHeX calls a Korean event Pokemon on an English save illegal.

Checks run on libmds by scripted key presses (Diamond 22 of 22, Pearl 21 of 22): the unpatched Un-Nerf build gives nothing. The patched build has the gift waiting, gives it, and the party grows by one. The card is marked received, the slot is freed, and the in-game save keeps the mark. Reloading offers another card; a full party gets nothing and the gift waits (also across a save); with room again it is given; over six boots more than one card is given, down to one left and none left. The one Pearl miss is the harness reading the new party member from RAM too early; the saved file holds the table species. PKHeX LegalityAnalysis called each received Pokemon in the saved files legal (Diamond: Jirachi, Pearl: Manaphy; an earlier all-language build gave a legal Japanese Whiscash and a Korean Rayquaza PKHeX rejects, which is why Korean cards are out). The checks used an intro-only Diamond / Pearl save made on the clean games. Not checked: hardware, phones, and saves from a long playthrough.
