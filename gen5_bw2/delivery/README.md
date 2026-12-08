# White 2: PC events delivery add-on

**UNTESTED ON HARDWARE (2026-12-07): proven on the libmds emulator core only; no person has played it.**

The deliveryman in every Pokemon Center (the man in the blue cap) appears when the Mystery Gift album has no undelivered card. He hands over one random English B2W2 event Pokemon card the save has not received yet, through the game's own Mystery Gift receive code. A full party gets nothing and the card keeps waiting. Once every card has been received he no longer appears. A full album (12 cards) also gives nothing; no card of the player's is removed. Builder: `block-sources/nds-gen4-5/builders/pcevents-gen5` (`GAME=w2us`).

Apply the BPS to the **Un-Nerf output** named below (`../bps/White2_UnNerf_Pokestar.bps` applied to the No-Intro dump), not to the clean dump. The BPS checks its input CRC-32 and refuses anything else.

| Patch | Input (Un-Nerf output) SHA-1 | Input CRC-32 | Output SHA-1 | Output CRC-32 | Size |
|---|---|---|---|---|---|
| `White2_UnNerf.PCEVENTS.bps` | `628b02e04ca4979fcf0889d8f66a47f6184df1ba` | `83133907` | `332ef0799b6b8bbd6eb06d56d9505fa853a9a04b` | `765d7056` | 29762 bytes |

The table holds 12 cards (Genesect, Meloetta, Metagross, Mewtwo, Dialga, Palkia, Giratina, Keldeo, Cloyster, Ludicolo, Deoxys, Smeargle), the same table as Black 2.

Checks run on libmds by scripted key presses (17 of 17, plus the release run with an in-game save): the diagnostic hook runs, adds a card, and the deliveryman gives that card's Pokemon into the free slot; the shipping hook gives a table Pokemon; with a full party nothing is given and the card waits; the planted builds (no trampoline, empty table, wrong file name) give nothing. After an in-game save, PKHeX LegalityAnalysis called the received Pokemon (Smeargle) legal and the album marks the card received. The save used was a copy of the owner's B2W2 save. Not checked: hardware, phones, other saves.
