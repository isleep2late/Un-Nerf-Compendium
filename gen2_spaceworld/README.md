# Gen 2 - Pokemon Gold / Silver, Space World 1997 demo: working Save and Continue
**UNTESTED BETA (build 2, 2026-11-29; no person has played a patched game yet).**

Status: **not yet played by a person**. These patches were built from the pret disassembly (pret/pokegold-spaceworld,
commit 9b2dfc6): the unmodified source reproduces all eight known ROMs byte for byte, the change was made in the source,
and each patch is the difference between a clean ROM and the changed build. The English patches are the same change
ported to the English translation tree (pokegold-spaceworld-en, commit f4abc3d), whose unmodified build reproduces the
two English ROMs byte for byte. What was checked: every patch re-applies to its stated input and gives the stated output
byte for byte; no existing code or data moved (new code sits over unreferenced leftover data at the end of bank 5). An
automated tester then played each of the five output ROMs in an emulator (PyBoy 2.7.0) by key presses: new game, walk
downstairs, save, power off, Continue, save again over the old file, New Game with a save present, and starts with a
missing, empty, random and damaged save file. It also carried save files between the five ROMs. Not played: anything on real hardware, any other emulator, long play
sessions. Keep a backup of your save file, and please report what misbehaves.

The demo as dumped cannot keep a game. It has a complete save routine and a complete Continue routine, but:

- **The start menu has no save entry.** Outside the developers' "Field" debug mode the game picks the one start-menu
  list that leaves out the save entry (レポート).
- **The main menu never offers Continue.** It works out that a save exists, then overwrites the answer with the
  joypad state on the next instruction, so the menu is always "Play Pokemon / Options".
- **The box is never written.** The routine that saves the Pokemon box starts with a bare `ret`.
- **The header as dumped names the wrong cartridge type** (`0x03`, MBC1 + RAM + battery), although the game drives an
  MBC3 with a clock.

What the patch does:

- **Save** (レポート / SAVE) is in the start menu from the first step of a normal game.
- **Continue** (つづきから はじめる / CONTINUE) appears on the main menu when the save file is valid, above New Game and
  Options. It restores the map, position, party, bag, money, event flags, Pokedex, options and the Pokemon box.
- **Continue reads the current map's header again from the ROM.** The save file holds five ROM addresses of the map
  the player stood on (map header, blocks, texts, script, events). The original load routine used them as saved. They
  are different in the English ROM (the translation moved the map data), so a save from one ROM crashed the other.
  Now they are taken from the ROM that is running, together with the map's warps, signs and connections. The people
  and objects on the map are left as saved.
- **The hidden Set Time menu is still there.** Holding Down + B + A while the main menu opens shows
  "Play Pokemon / Options / Set Time" exactly as before, with or without a save. Continue is offered when those
  buttons are not held.
- **The cable club's own save writes the box too.** It called the same disabled box routine as the start menu, which
  would have left an older box in the save file next to a newer party.
- **New Game** still works with or without a save. Saving over an older file asks first, as the original text intends.
- **A missing, empty or damaged save is ignored**: all three of the game's own checksums must match before Continue is
  offered. A fresh cartridge filled with `FF` or `00` shows the normal demo menu.
- **The Pokemon box is saved and loaded** (to the first box slot in save memory, with its own checksum). If only the
  box part of a save is damaged, the game loads with an empty box.
- **The header declares cartridge type `0x10`** (MBC3 + timer + RAM + battery) with 32 KiB of save memory (`0x03`), so
  emulators and flash cartridges keep the save file and run the clock. This is the same header the "correct header"
  variant of the ROM already has.
- **English only:** the save prompts, the save screen, the Continue summary and the Yes / No box are in English. They
  were still Japanese text bytes in the translation, which the English font shows as garbage. The Yes / No box is
  shared, so every Yes / No prompt in the English game now reads YES / NO.

## Files

**Which patch for which ROM. Check the SHA-1 of your ROM before you pick.**

- `SpaceWorldGold_Save` and `SpaceWorldSilver_Save` take the commonly circulated dumps. The pret disassembly lists
  these as the **debug builds** (`pokegold-spaceworld-debug.gb`, `pokesilver-spaceworld-debug.gb`): Gold SHA-1
  `b1d7539a87dea81b2cff6146afaad64470d08d84`, Silver SHA-1 `4c576dd4671bb1fe36c5e6d76c8909f98d739667`. They carry a
  debug menu on SELECT at the title screen and are often named `Gold_debug.sgb` and `Silver_debug.sgb`.
- The `NonDebug` patches take the other builds, the ones without the debug menu, which pret lists as
  `pokegold-spaceworld.gb` and `pokesilver-spaceworld.gb`: Gold SHA-1 `6a5df1b84698168b44ca53b0df15128e4bfaad6a`,
  Silver SHA-1 `f338dafd76619be268b4987bd2c94adb15aa9386`.
- The English translation is built on the debug Gold ROM (`b1d7539a...`), so the English patches take that ROM or the
  English ROM built from it.
- Each `_CorrectHeader` patch takes the corrected-header variant of the same build. All SHA-1 values are in the table
  in the next section.

In the rest of this file, "Gold" and "Silver" without another word mean the debug builds.

| File | Input | What |
|---|---|---|
| `SpaceWorldGold_Save.ips` | Gold, header as dumped | save support, Japanese |
| `SpaceWorldGold_Save_CorrectHeader.ips` | Gold, corrected header | the same result from the other header variant |
| `SpaceWorldSilver_Save.ips` | Silver, header as dumped | save support, Japanese |
| `SpaceWorldSilver_Save_CorrectHeader.ips` | Silver, corrected header | the same result |
| `SpaceWorldGold_NonDebug_Save.ips` | Gold without debug menu, header as dumped | save support, Japanese |
| `SpaceWorldGold_NonDebug_Save_CorrectHeader.ips` | Gold without debug menu, corrected header | the same result |
| `SpaceWorldSilver_NonDebug_Save.ips` | Silver without debug menu, header as dumped | save support, Japanese |
| `SpaceWorldSilver_NonDebug_Save_CorrectHeader.ips` | Silver without debug menu, corrected header | the same result |
| `SpaceWorldGold_Save_English.ips` | Gold (Japanese), header as dumped | English translation + save support |
| `SpaceWorldGold_Save_English_CorrectHeader.ips` | Gold (Japanese), corrected header | the same result |
| `SpaceWorldGold_Save_English_FromEnglish.ips` | the English ROM, header as dumped | save support on top of the translation |
| `SpaceWorldGold_Save_English_FromEnglish_CorrectHeader.ips` | the English ROM, corrected header | the same result |
| `bps/<same name>.bps` | as above | the same change as a BPS (checks the input CRC32) |

There is no English Silver: the translation tree only builds Gold.

## Input (exact), how to apply, output

| Patch | Input file | Input SHA-1 | Input CRC32 | Output SHA-1 | Output CRC32 | IPS / BPS bytes |
|---|---|---|---|---|---|---|
| `SpaceWorldGold_Save` | Gold with debug menu, as dumped | `b1d7539a87dea81b2cff6146afaad64470d08d84` | `c2ca5626` | `61c1067ef1f378347970078e746817deb7b7f1a7` | `2308fb74` | 237 / 241 |
| `SpaceWorldGold_Save_CorrectHeader` | Gold with debug menu, corrected header | `87fd8dbe5db39619529abcfc99e74cc5ecb8b94e` | `abbbf59f` | `61c1067ef1f378347970078e746817deb7b7f1a7` | `2308fb74` | 230 / 234 |
| `SpaceWorldSilver_Save` | Silver with debug menu, as dumped | `4c576dd4671bb1fe36c5e6d76c8909f98d739667` | `2c5732db` | `7393bda4ab8d2a4ac3c96ae2697dd7bd4428755e` | `9296484f` | 237 / 241 |
| `SpaceWorldSilver_Save_CorrectHeader` | Silver with debug menu, corrected header | `51b78133bdb7b80e595014941bda5c20dac05967` | `6f7616b4` | `7393bda4ab8d2a4ac3c96ae2697dd7bd4428755e` | `9296484f` | 230 / 234 |
| `SpaceWorldGold_NonDebug_Save` | Gold without debug menu, as dumped | `6a5df1b84698168b44ca53b0df15128e4bfaad6a` | `abedd2bf` | `d894fd10d13a245c40125347f289e10abe61f4cd` | `b2b9f59b` | 237 / 241 |
| `SpaceWorldGold_NonDebug_Save_CorrectHeader` | Gold without debug menu, corrected header | `5a0cb44a053c00e7c37f6aa0d0bd8da4e3a3a185` | `6afe9180` | `d894fd10d13a245c40125347f289e10abe61f4cd` | `b2b9f59b` | 230 / 234 |
| `SpaceWorldSilver_NonDebug_Save` | Silver without debug menu, as dumped | `f338dafd76619be268b4987bd2c94adb15aa9386` | `7246170a` | `dca2d55c0edb7dcb5fe20eedd4ebcc30aa0523bf` | `70c8350b` | 237 / 241 |
| `SpaceWorldSilver_NonDebug_Save_CorrectHeader` | Silver without debug menu, corrected header | `1ea711762d7fad318599904758dabba3d9390c41` | `821cbb33` | `dca2d55c0edb7dcb5fe20eedd4ebcc30aa0523bf` | `70c8350b` | 230 / 234 |
| `SpaceWorldGold_Save_English` | Gold with debug menu, as dumped | `b1d7539a87dea81b2cff6146afaad64470d08d84` | `c2ca5626` | `8d959e04bf305f41e58bdc423bee9f44efccdb1e` | `8e8eb848` | 83522 / 82583 |
| `SpaceWorldGold_Save_English_CorrectHeader` | Gold with debug menu, corrected header | `87fd8dbe5db39619529abcfc99e74cc5ecb8b94e` | `abbbf59f` | `8d959e04bf305f41e58bdc423bee9f44efccdb1e` | `8e8eb848` | 83515 / 82576 |
| `SpaceWorldGold_Save_English_FromEnglish` | English ROM built from pokegold-spaceworld-en f4abc3d, as-dumped header | `828e911f4113db1065c79cb3ffd2c34e8bdf913c` | `0f7abcd2` | `8d959e04bf305f41e58bdc423bee9f44efccdb1e` | `8e8eb848` | 519 / 515 |
| `SpaceWorldGold_Save_English_FromEnglish_CorrectHeader` | English ROM built from pokegold-spaceworld-en f4abc3d, corrected header | `dcf3507df557b2b7aff269a926e9ec446f661add` | `1b587fcf` | `8d959e04bf305f41e58bdc423bee9f44efccdb1e` | `8e8eb848` | 512 / 508 |

Check your ROM's SHA-1 first. The IPS files do not check the input; the BPS files refuse a wrong input. Apply with
Floating IPS, Lunar IPS, Rom Patcher JS or any IPS/BPS tool. The result must have the output SHA-1 above. The ROM size
is unchanged (1,048,576 bytes); the header and global checksums are correct in the output. Both header variants of one
game give the same output file.

## Moving a save between ROMs: keep one save per language

**Keep one save for the Japanese ROMs and a separate save for the English ROM. Do not move a save between a Japanese
ROM and the English ROM.**

The save file is 32 KiB in all five output ROMs. The four Japanese ROMs (Gold, Silver, with or without the debug menu)
keep their data at the same places, so a save can move between them. The English ROM does not:

- **A save from any of the five ROMs loads in any other without a crash**, because Continue now reads the map header
  from the running ROM. That part was run (see the test list below).
- **Pokedex data does not carry between a Japanese ROM and the English ROM.** The translation made Pokemon nicknames
  longer (`MON_NAME_LENGTH` is 11 instead of 6), so the space kept for party nicknames is 66 bytes instead of 36 and
  the Pokedex flags and the Unown dex right after it sit 30 bytes later (the rest of the saved data is at the same
  places in both). The Japanese ROMs keep the caught flags at `0xD81A` and the seen flags at
  `0xD83A`; the English ROM keeps them at `0xD838` and `0xD858`. Run with a new game's one starter: a Japanese save
  (starter #155 caught and seen) on the English ROM reads as #171 owned and nothing seen; an English save (starter
  #152) on a Japanese ROM reads as nothing caught and #136 seen. One more thing to know: the English ROM's own Pokedex screen and Continue
  summary still read the Japanese places (a fault of the translation, see below), so on those two screens a Japanese
  save looks right while the rest of the English game reads the other places.
- **Party nicknames are read at the same places in all five ROMs, but in the wrong alphabet after a move.** The
  English ROM keeps room for 11-byte nicknames, yet its code still steps 6 bytes per nickname, like the Japanese
  ROMs. Run with a party of two (the second member written into memory, not caught): the English party screen read
  the second nickname from the Japanese place. Where the English game stores a second nickname in real play was not
  run. English species names of six or more letters are stored without an end mark by the English ROM itself and
  show as `?` on its party screen; that is a fault of the translation, not of the save patch.
- The player and rival names are stored as text bytes, so they show in the wrong alphabet after a move between
  Japanese and English.
- The people and objects of the saved map keep their saved state until the map is entered again (seen: the doll in
  the player's room is present in a Japanese save and absent in an English one).

**A fault of the English translation that is also in the English [Save] ROM** (it is in the translation before this
patch; the patch did not add it and does not fix it): the English ROM's Pokedex screen still reads the old Japanese
addresses (`0xD81A`, `0xD83A`), while the rest of the English game writes the new ones. Run on the English [Save] ROM
with its own save, new game, starter #152: the Continue summary says POKeDEX 1, but the Pokedex screen lists #136 as
seen and shows 0 caught. So the Pokedex screen of the English ROM is wrong even with a save that never left it.

Saves made with build 1 of these patches load too. The unpatched demo cannot use these saves: it never offers
Continue.

## What changed in save memory and RAM

| Where | Before | Now |
|---|---|---|
| Save bank 3, `0xBFFC` (file offset `0x7FFC`) | never written | checksum of the saved box |
| Save bank 2, `0xA000`-`0xA547` (file offset `0x4000`) | never written (the box save routine was disabled) | copy of the current box |
| `wSaveFileFlags` (`0xCE60`) | filled with the first saved options byte when the main menu opens | set to exactly 1 (valid save) or 2 (no save) when the main menu opens, and to 1 after each save |

Nothing else in the save file or in RAM was added or moved. The three original checksums at `0xBFFD`-`0xBFFF` are used
as they were.

## What each change does (ROM offsets)

Gold and Silver share every offset. The new code starts at `0x14F4A` in the debug builds and the English ROM and at
`0x14F26` in the builds without the debug menu; the start-menu byte is at `0x11EA5` in the Japanese ROMs and `0x11EAD`
in the English ROM. The area the new code uses is not empty (`00` or `FF`): it holds leftover bytes of the dump that
the disassembly labels as overdump (`Bank 05 Overdump`, from `5:4F4A` to the end of the bank) and that no code in the
disassembly refers to. That it is unused rests on that labelling and on the runs below.

| Change | Offset | Size | Where (pokegold-spaceworld) |
|---|---|---|---|
| Header | `0x147` | 1 byte | cartridge type `0x03` becomes `0x10` (only in the as-dumped inputs) |
| Header | `0x14D`-`0x14F` | 3 bytes | header checksum and global checksum |
| Continue | `0x53E0` | 15 bytes | `MainMenu`: the save check calls the new routine, which answers 1 (Continue menu) or 2 (Play menu); the rest is filled with `nop` |
| Continue | `0x53FB` | 2 bytes | `MainMenu`: after the Down + B + A check, `ld a, 2` becomes `ld a, b` / `nop`, so the menu is the one the new routine chose unless Set Time was asked for |
| Save entry | `0x11EA5` | 1 byte | `GetStartMenuState`: `ld b, 4` becomes `ld b, 3`, the full list with the save entry |
| Save flags | `0x14412` | 5 bytes | `SaveMenu`: after a save the flags are set to "saved" and nothing else |
| Box save | `0x14423` | 2 bytes | `SaveMenu`: the call to the disabled box routine goes to the new one |
| Box load | `0x14633` | 2 bytes | `TryLoadSaveFile`: the party load goes through the new routine, which also loads the box |
| Link save | `0x29B46` | 2 bytes | `CableClubCheckInPrompt`: the far call to the disabled box routine goes to the new one |
| New code | `0x14F4A` (146 bytes) | new | bank 5, over unreferenced leftover data after the last routine: the save validity check, the box save, the box load followed by the map header reload (`CopyMapPartial`, then `CopyAndReadHeaders` in the map's bank) |

English ROM only:

| Change | Offset | Size | Where |
|---|---|---|---|
| Yes / No | `0x1E22` | 7 bytes | `YesNoMenuHeader`: `YES` / `NO`, same length as the Japanese strings |
| Continue summary | `0x5532` | 39 bytes | `PlayerInfoText`: PLAYER, BADGES, POKeDEX, TIME, padded to the same length |
| Save prompts | `0x143E4`, `0x143FF`, `0x1440A`, `0x1442B` | 2 bytes each | `SaveMenu`: the four text pointers go to the English strings |
| Save screen | `0x14547` | 2 bytes | the save screen's menu data pointer goes to the English labels |
| New text | `0x14FDC` (193 bytes) | new | bank 5, straight after the new code: four prompts and the save screen labels |

## What was tested, and what was not

Tested by an automated player (PyBoy 2.7.0, key presses only unless stated), on each of the five output ROMs, 56 checks
each, all passed (build 2, 2026-11-29):

- No save file: the main menu has no Continue; a new game reaches the player's room.
- Walked downstairs, saved from the start menu; the save file holds the same bytes as the game's memory at that moment
  and all four checksums match.
- Power off and on (a new emulator instance reading the written save file): Continue is offered; after loading, the
  map, position, party, name, money, bag and the full saved areas match; the player can walk; the save entry is still
  in the start menu.
- Second save: the "overwrite?" prompt appears, the new position is written, and it loads after another power cycle.
- A box filled by writing test bytes into memory (not by depositing through a PC) is saved and loaded.
- New Game with a save present starts fresh and leaves the saved areas of the save file unchanged until the player
  saves (file offsets `0x0600`-`0x0E4A`, `0x2000`-`0x23D8`, `0x4000`-`0x4547`, `0x7FFC`-`0x7FFF`). The rest of the
  file is not left alone: about 490 bytes of save bank 0 change (485 on Japanese Gold, 493 on the English ROM; 360 of
  them from offset `0x0000` to `0x0167`, the others just below `0x2000`), because the game uses that memory as scratch
  space. The unpatched ROM changes the same number of bytes in the same places, so this is not from the patch, and
  the old save still loads.
- Save files of all `FF`, all `00`, random bytes, and a good save with one byte changed in the game data or in the
  party data: no Continue, New Game works, saving over it works, Continue appears afterwards.
- A good save with the box area destroyed: Continue works and the box is empty.
- The unpatched ROM (corrected-header variant) given the same good save file still shows no Continue and no save
  entry (this is the original fault).
- Debug builds and the English ROM: a game started from the debug menu's Field entry saves and continues too (4 checks
  each on 3 ROMs).
- Set Time: Down + B + A held while the main menu opens gives the Set Time menu with no save and with a valid save;
  nothing held gives Continue with a valid save (4 checks on each of the 5 ROMs).
- Saves carried between ROMs, 11 pairs, 10 checks each, all passed: each of the four Japanese ROMs to the English ROM,
  the English ROM to each of the four Japanese ROMs, Japanese Gold with and without the debug menu in both
  directions, Japanese Gold to Japanese Silver. The save is made in the player's room at tile 6,5 (the spot where
  build 1 crashed). After Continue on the other ROM: the map header in memory equals that ROM's own, map, position
  and party match, the game still runs after 600 idle frames, pressing A at the doll's tile works (the English ROM
  shows the doll's text for a Japanese save), the stairs lead to the same map and tile as with that ROM's own save,
  saving again works and that save loads after another power cycle. These checks show that the save loads and the
  game runs. They do not look at the Pokedex or at nicknames, which do not carry between Japanese and English (see
  "Moving a save between ROMs").
- A second, independent check saved in the town outside the house and loaded each ROM's save on each of the other
  four: 20 loads, none crashed, all offered Continue, ran 600 frames, went in through the house door and saved again.
  In 10 of the 20, one step of an 18-step walk ended on a different tile than with that ROM's own save; why was not
  looked into.
- Pokedex after a move between Japanese Gold and the English ROM, both directions, and each ROM with its own save
  (4 loads, flags read from memory, Continue summary and Pokedex screen looked at): the results are the ones given
  under "Moving a save between ROMs".
- The five save files an independent check made with build 1 in the player's room (four of them crashed the build 1
  English ROM): all five load on the build 2 English ROM, position correct, running after 600 frames, player walks.

Not tested:

- The cable club save (no link partner in the tests): the changed call was checked as bytes only.
- A save made on a map other than the player's room, the floor below it and the town outside, carried to another ROM.
- Party nicknames after a move between a Japanese ROM and the English ROM: the misreading of members 2 to 6 is read
  from the source, not run. A party of more than one Pokemon was never saved in any test.
- The Pokedex with more than the one starter in it.
- Real cartridges, flash cartridges, Super Game Boy, any emulator other than PyBoy.
- The clock: play time and time of day after a real pause between sessions.
- Long play: battles, catching Pokemon, depositing in a PC, then saving and continuing.
- The last 75 bytes of the box area (nicknames of box Pokemon 23 to 30) were left out of the byte comparison: in this
  prototype the game's stack runs through that memory, with or without the patch.
- Patching with Floating IPS or another ready-made tool (the patches were applied with two separate Python appliers).
- The inputs of the four `NonDebug` patches are the ROMs the disassembly builds, which match the published SHA-1 of
  those dumps; no separately obtained dump of them was at hand.

## Notes

- The as-dumped header variants (cartridge type `0x03`) did not run reliably in PyBoy 2.7.0: in the run of
  2026-11-29 04:30 the three tried (Japanese Gold debug, Japanese Gold without debug menu, English) stopped at about
  frame 76 of the boot, while the corrected-header variant of the same ROM ran. An hour earlier the same files had
  booted. PyBoy's MBC1 keeps only 5 bits of the ROM bank number in the register this game writes all 6 bits to; that
  was read in PyBoy's source and is the likely cause, not a proven one. The patched ROMs carry type `0x10` and ran in
  every test.

- In the English ROM the Pokedex screen reads the old Japanese addresses (a fault of the translation, not of this
  patch); see "Moving a save between ROMs".
- In the English ROM the "save file is corrupted" message is still Japanese. The main menu no longer lets a corrupted
  save reach it.
- A save made with the unpatched demo's debug Field mode has no box checksum: it loads with an empty box.
- The demo's other unfinished parts are untouched (for example the start menu's reset entry and box switching).

## Untested post-game draft (2026-12-01)

`postgame-untested/` holds an **UNTESTED DRAFT**, written and built but never played. Un-Nerf on top of Save and Continue: Route 23 open, its gate door locked, trade-evolution data fixed, the debug box up to 251 species, the shiny sparkle. Nothing above in this README changes. Read `postgame-untested/README.md` first and keep a backup of your save.

## Optional add-on blocks: LEVEL255 and STARTERS (2026-12-09; STARTERS checked in an emulator)

Both add-ons apply to the Un-Nerf output of `postgame-untested/` (the base build) and sit in
`addons/<game>-<base SHA-1 first 8>/` at the top of the Compendium, one folder per ROM. LEVEL255 was not booted.

- **LEVEL255** (`LEVEL255.ips`): levels up to 255 (Medium Slow 245, Slow 237, the last levels whose experience fits).
  Source: `block-sources/spaceworld/builders/spaceworld-level255-r1/`.
- **STARTERS** (`STARTERS.ips`): you get all three Johto starters (HAPPA, HONOGUMA and CRUISE, #152, #155 and #158).
  The demo's normal new game (PLAY POKeMON) never visits the lab: Oak's short intro gives one random starter at level
  8. With STARTERS that intro gives all three at level 8 (the first holds the BERRY, as the one starter did). The
  first build of this add-on (round 1, earlier the same night) only changed the lab script, which the demo start does
  not reach, so it did nothing in a normal game; it was rebuilt. The lab script change is kept for the full-game
  start: taking a starter there also gives the other two at level 5 with no held item. Your rival is unchanged.
  Japanese builds: the lab routine sits over unreferenced overdump bytes at the start of bank $35; English build: at
  the end of bank $34. The intro routine is rewritten in place at the same size (`engine/movie/oak_speech.asm` of
  both overlay trees). Source: `block-sources/spaceworld/builders/spaceworld-starters/` and the `UNC_STARTERS` switch
  in `constants/battle_constants.asm` of both overlay trees (comment it out and the build is the base build byte for
  byte).
  Checked in the libmgx emulator on the all-on builds of Gold English, Gold Japanese (non-debug) and Silver Japanese
  (debug): new game, after the intro the party is #152, #155, #158 in the player's room. Not checked: the lab path,
  the add-on applied alone (same code), Silver non-debug and Gold debug.

The two can be stacked in either order; the result equals the build with both switches on except for the two header
global-checksum bytes, which the Game Boy does not check.

| Base build (input) SHA-1 | Add-on folder | STARTERS.ips SHA-1 | Result SHA-1 |
|---|---|---|---|
| `cfe4935e6d99cb334ce1faddc578be8dd0108d8d` Gold (debug) | `...-japan-save-un-nerf-...-cfe4935e` | `b6a4c7e3bb7c0796409bc5723928aaf18891a469` | `c7c81e79b4aa07faf3fb23154c4edeebeb3e860d` |
| `4b3fb1876f80626720507be90ee73e780773544e` Silver (debug) | `...-japan-save-un-nerf-...-4b3fb187` | `54ac1d476158335e2452a5e665ef355089824107` | `4615ed9d51eea5b532aa28ff1910037528344bef` |
| `d8d07adea5d2f9e1fa8c9352b667a0dd3f7fbc94` Gold (non-debug) | `...-non-debug-build-...-d8d07ade` | `f41aff9662ecd001ff4d36f5cadd3bc260ef8433` | `78523aff6d6a3ad0febefef3e42406b839a88ebd` |
| `ea6b024ebb55b1dba9911de23e71edc548d0b965` Silver (non-debug) | `...-non-debug-build-...-ea6b024e` | `795d14c314d80f9b20a403a223210a0a55e53121` | `9fae27bb2352dcccb423ae2be03317750d5f7115` |
| `7078204ef34f581deeaff319d33ddcd6e477225d` Gold English | `...-english-...-7078204e` | `eef19924ffb23e64c902e5ab2e97e2b674242e82` | `4b775f59d75d7eb5917703048c14a7c300926eaa` |

Not feasible in this demo, so not offered: EVTOTAL (Gen 2 uses Stat Experience, no 510 total); REMATCH, FACILITY255 and
FACILITYHACKMONS (no Elite Four, Champion or battle facility); PCEVENTS (the demo has no event distributions to hand
out). Trading with yourself was not written for the demo: the Old City Pokemon Center 2F receptionists exist, but
the demo's evolution code needs a link mode set and its own party menu and screen restore, and none of it could be
checked in an emulator in the time; left out rather than shipped blind.
