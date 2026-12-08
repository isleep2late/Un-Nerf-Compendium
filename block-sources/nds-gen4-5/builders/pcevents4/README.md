UNTESTED ON HARDWARE (2026-12-07 lane gen4 round 2; Diamond/Pearl 2026-12-08): proven on the libmds core only. Nothing went to the Compendium.

# PC events for Gen 4: the Mystery Gift deliveryman hands out a random event the save has not received

Games (USA dumps only, checked by SHA-1 in `games.py`): Platinum (rev 0), HeartGold, SoulSilver, Diamond and Pearl (Rev 5,
see "Diamond and Pearl" below).

## How it works
- The game shows its own deliveryman (Poke Mart in Platinum and in HG/SS) when `TryGetFirstValidPgtSlot` finds a gift.
  That function is replaced: a real queued Mystery Gift still comes first; when there is none, one row is picked at
  random (the game's LCRNG) from the rows whose card ID is not set in the save's own received-card flags, copied into
  PGT slot 0, tagged with (card ID + 1) in the spare bits of the PGT flag halfword, Wonder Card slot bits set to 3.
- The function the give script calls after a successful give (`FreePgtSlot` / HG `SaveMGDataPtr_SetReceivedByIndex`)
  is replaced: it sets the received flag of the tagged card, then runs the original slot clear.
- Party full: the give is not called, the gift stays in slot 0, the deliveryman keeps waiting; it is in the save.
- After a gift, talking to him again in the same visit hands out the next random gift (he stays visible until the map
  reloads). All received: no gift, he is hidden.
- Code + table go into an ITCM cave (the ITCM autoload block grows, the ITCM arena start literal moves), ARM9 is
  BLZ-compressed again (Platinum ships it uncompressed). On HG/SS the grown ARM9 needs the ARM9 overlay table and
  file 0 moved to the free space at the ROM end (FAT and header updated). Whatever starts between the ARM9 and its new
  end is moved, not only the overlay table: over the HG/SS take-all default the table is already at the ROM end and
  file 0 is what follows the ARM9 (before 2026-12-08 the builder only looked at the table and wrote over file 0).

## Files
- `src/pce4.c` (hook code; addresses come in as -D values from `games.py`).
- `build_pce4.py ROM --out OUT --pkl wc4.pkl [--bps PATCH] [--table-out TSV] [--plant nofree|magic]`
  Table rows: `results-logs/v105/events/events-<game>.tsv` `pkhex_ref` column (`wc4.pkl#N`), PCD records from
  PKHeX.Core `Resources/legality/mgdb/wc4.pkl`; one row per card ID (other-language copies of a card are dropped;
  the save has one flag per card ID); the PK4 inside the PGT is encrypted the way the game stores it.
- `tools/ndsfs.py` (NDS header, BLZ decompress/compress, in-place safety check), `tools/pk4.py` (PK4 crypt).
- `proof/mds.py` (libmds ctypes), `proof/ptsave.py` (save slot, CRC, place the player, received flags),
  `proof/prove_g4.py PT|HG ROM RETAIL SAVE TABLE WORKDIR [SHOTS]`.

## Retail addresses (US)
| | Platinum rev 0 | HeartGold / SoulSilver |
|---|---|---|
| sMysteryGift | 0x021C07A0 | 0x021D2AF4 |
| TryGetFirstValidPgtSlot (hook) | 0x0202DF18 | 0x0202E068 |
| FreePgtSlot (hook) | 0x0202DF78 | 0x0202E0C8 |
| FreePgtSlotInternal | 0x0202DC48 | 0x0202DD7C |
| LCRNG_Next | 0x0201D2E8 | 0x0201FD44 |
| SaveData_SetChecksum (entry) | 0x02025C84 (31) | 0x0202893C (27) |
| valid PGT type below | 14 | 16 |

Found by code shape (MysteryGift_SaveSize literal 0x1328, then the functions in source order of
pokeplatinum `src/mystery_gift.c`; HG/SS by the same byte signatures). HG and SS have the same addresses.

## Diamond and Pearl
Different code: `TryGet` (0x0202AF9C) returns slot+1 (0 = none), slots are marked by a u32 per slot at +0x100
(0xEDB88320), PGTs start at +0x12C, the free function (0x0202B020) takes slot+1 and calls 0x0202AD94, no per-entry
checksum. sMysteryGift 0x021C59D4, LCRandom 0x0201B9EC (US Rev 5, same for both). `src/pce4dp.c` is the D/P variant:
it writes the picked card into slot 0, sets the slot mark, tags the card ID the same way and leaves the Wonder Card
bits at 0 (D/P frees PGTs whose low bits match a deleted Wonder Card slot 1-3). Code and table go in the same ITCM cave
(0x01FF8720), nothing in the ARM9 secure area. `--lang ENG` keeps only cards distributed in English.

`--table-narc PATH` (Diamond and Pearl only; off by default, so every other output is unchanged): the PGTs go into a new
last member of that NARC and only the card IDs stay in ITCM; the hook reads the picked PGT straight into slot 0 with the
game's `ReadFromNarcMemberByIdPair` (0x02006548, found by code shape; the NARC id comes from the game's NARC list). The
unified D/P default uses `fielddata/script/scr_seq_release.narc`, because the LIVE generator leaves too little ITCM for
the 35-card table (cave 0x200 bytes instead of 0x25A0).

## Rebuild commands (run from this folder; BASE = the game's current Un-Nerf default output)
```
python3 build_pce4.py BASE --out OUT.nds --bps Platinum_UnNerf_Full.PCEVENTS.bps --pkl ../../../../PKHaX/PKHeX.Core/Resources/legality/mgdb/wc4.pkl --table-out table.tsv
python3 build_pce4.py BASE --out OUT.nds --bps HeartGold_UnNerf.PCEVENTS.bps --pkl ../../../../PKHaX/PKHeX.Core/Resources/legality/mgdb/wc4.pkl --table-out table.tsv
python3 build_pce4.py BASE --out OUT.nds --bps SoulSilver_UnNerf.PCEVENTS.bps --pkl ../../../../PKHaX/PKHeX.Core/Resources/legality/mgdb/wc4.pkl --table-out table.tsv
python3 build_pce4.py BASE --out OUT.nds --bps Diamond_UnNerf.PCEVENTS.bps --pkl ../../../../PKHaX/PKHeX.Core/Resources/legality/mgdb/wc4.pkl --lang ENG --table-out table.tsv
python3 build_pce4.py BASE --out OUT.nds --bps Pearl_UnNerf.PCEVENTS.bps --pkl ../../../../PKHaX/PKHeX.Core/Resources/legality/mgdb/wc4.pkl --lang ENG --table-out table.tsv
python3 proof/prove_g4.py DP|PT|HG OUT.nds BASE SAVE table.tsv WORKDIR [SHOTS]
```
The builder refuses a base whose hooked functions no longer match the signatures in `games.py`.
