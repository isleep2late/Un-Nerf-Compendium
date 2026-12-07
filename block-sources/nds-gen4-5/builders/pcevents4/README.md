UNTESTED ON HARDWARE (2026-12-07, lane gen4 round 2): proven on the libmds core only. Nothing went to the Compendium.

# PC events for Gen 4: the Mystery Gift deliveryman hands out a random event the save has not received

Games (USA dumps only, checked by SHA-1 in `games.py`): Platinum (rev 0), HeartGold, SoulSilver. Diamond/Pearl: not done
(see "Diamond and Pearl" below).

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
  file 0 moved to the free space at the ROM end (FAT and header updated).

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
Different code: `TryGet` returns slot+1 (0 = none), slots are marked by a u32 per slot at +0x100, PGTs start at +0x12C,
no per-entry checksum. sMysteryGift 0x021C59D4, TryGet 0x0202AF9C, Free 0x0202B020 (US rev 5, same for both). Needs
its own variant of `pce4.c`; not written.
