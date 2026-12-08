# Let's Go Pikachu / Let's Go Eevee (Switch) - Un-Nerf take-all

Game version **1.0.2**. UNTESTED in game: built and checked on the host only.

| Game | Title ID | Build ID |
|---|---|---|
| Let's Go Pikachu | `010003F003A34000` | `C208DB6A4EF4361F28B8402BE0F7CD9A` |
| Let's Go Eevee | `0100187003A36000` | `5831EC64D6B696FD69E69505821B97B1` |

## Catch every Pokemon

Every Pokemon of both versions can be caught in either game, and the other version's exclusives keep
the other version as origin, so PKHeX calls them legal. Both parts are needed.

1. **RomFS**: `lgpe_catch_every.py` edits your own clean `romfs/bin/field/param/encount/encount_data_p.bin`
   (Pikachu's table) and `encount_data_e.bin` (Eevee's table); both games carry both files. Each table
   gets the other version's wild exclusives on the same zone and table (ground, water, rods, sky) as the other version, in a slot whose
   species is a duplicate there or still found elsewhere (74 slots, same-size in-place edits). Writes
   `.bak` copies, checks the clean SHA-1, and leaves a patched file alone.
   ```
   python3 lgpe_catch_every.py <romfs>/bin/field/param/encount/encount_data_p.bin <romfs>/bin/field/param/encount/encount_data_e.bin
   ```
   Put both files in the LayeredFS `romfs/bin/field/param/encount/` of each game.
2. **ExeFS** `<Game>/<TitleID>/CatchEvery/exefs/` (`catchevery.pchtxt` for emulators, the `.ips` for
   Atmosphere): `CoreParam::SetCassetteVersion` (Pikachu 0x724B80, Eevee 0x724BE0, the setter used by
   the capture and egg routines) now goes through a 224-byte routine at 0xD32D00 (after the LEVEL255
   add-on's growth routine, so they stack) that reads the species and, when the incoming version is
   this game and the species is one only the other game has, passes the other version (42 <-> 43).
   The flip lists are Pikachu: 15 23 37 38 52 69 70 71 109 110 127; Eevee: 12 27 43 44 45 53 56 58 88 89
   123 (dex numbers, from PKHeX: species with no encounter of any kind in the host
   game). Arcanine is not moved: Eevee has its own Arcanine encounter.

Proof (host only): the patched setter run in Unicorn for species 0-1099 and 65535 with three incoming
versions (own, other, GO): only the 11 listed species flip, only from the game's own version; the retail
code never flips. PKHeX: 45 of 45 placed species/level ranges are legal with the other version as origin,
and all 45 are illegal with the host version (negative control). Both patches re-applied to the clean
1.0.2 dump: clean and result SHA-1 in `../SHA1SUMS-unc-default.txt`.
