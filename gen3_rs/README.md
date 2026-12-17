# Gen 3 - Pokemon Ruby / Sapphire: Battle Tower unlock, Soul Dew, any ability

## 2026-12-16: TMs never run out (emulator check below)

A last in-place step (`../block-sources/gba-gen3/builders/infinite-tms/g3_infinite_tms.py <in.gba> <out.gba> <sites>`) turns the "is this a TM" branch before every RemoveBagItem call of the teach code into an always-taken branch (Emerald, Ruby and Sapphire 1 site, FireRed and LeafGreen 3), and sets the importance byte of the 50 TM items to 1 as HMs have, so they cannot be tossed or given to hold. Selling is decided by the price in Gen 3, so a TM can still be sold. The tool finds the sites by pattern and refuses a ROM where the count differs. Nothing moves. Checked 2026-12-16 on an mGBA core, on every ROM of this folder: one TM10 set to a count of 1 was taught through the game's menus to two party members, both learned Hidden Power and the count stayed 1; the earlier build ends at 0 after the first teach. Nobody has played it through.
**UNTESTED BETA (built 2026-10-23 with no in-game test; the owner asked for an untested beta first).**

## 2026-12-08: one unified default patch (untested)

The default patch is now the only patch for this game: `Ruby_UnNerf.ips` / `Sapphire_UnNerf.ips` (IPS from the clean dump) and its `bps/` form. On top of
everything it already held (take every choice, trade with yourself, catch every Pokemon, the post-game, the event
delivery) it now builds in:

- LEVEL255: levels go past 100 up to 255 (experience table with 256 levels per curve).
- EVTOTAL: the 510 EV total is raised to 1536, so every stat can reach 255 EVs.
- REMATCH (LIVE): after the Champion every Gym Leader, the Elite Four and the Champion offer a rematch with a team
  generated in the game. The level follows the leader's won rematches: 100, 100, 150, 200, 250, 255, then 255.
- FACILITY255 and FACILITYHACKMONS (LIVE): the battle facility runs at level 255 with generated hackmons opponents.
- GYMTEAMS: the first battle with every Gym Leader, Elite Four member and the Champion uses a type-themed hackmons
  team (MultiBot team builder, `block-sources/shared/gymteams/data/<game>/gym.json`), six Pokemon at level 255 with
  item, four moves and IVs 31, written into `gTrainers` by `block-sources/shared/gymteams/apply.py`.

Build: `q7.py` from `block-sources/gba-gen3/builders/postgame/gen3-live-k4-l2` with
`--blocks "LEVEL255 EVTOTAL REMATCH FACILITY255 FACILITYHACKMONS"` over the previous default, then `apply.py <game>`.
Each block is one word in `--blocks`; with none of them and without `apply.py` the result is the previous default
byte for byte. The old post-game builds, caps and add-ons moved to `history/`
(not in the catalog).

The dated sections below are earlier steps of these patches: an output SHA-1 named in one of them is the output of that step, not of the patch published now (that one is in the table under "Input (exact), how to apply, output" and in `SHA1SUMS-unc-default.txt`).



Status: **untested**. These patches were built from static analysis only (the pokeruby decomp's symbols and a
disassembly of the clean dumps). Nobody has booted the patched games, played a Battle Tower challenge, or checked an
ability in battle yet. Keep a backup of your save before you try them.

Brings Ruby and Sapphire in line with the Emerald set in `gen3_emerald/` (in place, same RAM and save layout as the
clean game):

- **Battle Tower rules removed**: the ban list is empty (Mew, Mewtwo, Lugia, Ho-Oh, Celebi, Kyogre, Groudon,
  Rayquaza, Jirachi, Deoxys may enter), the **Lv 50 limit** is gone in Lv 50 mode, and **Species Clause / Item
  Clause** are gone (two of the same Pokemon, or two holding the same item, are allowed).
- **Soul Dew un-nerf**: the Battle Tower gate on the Soul Dew boost is removed, so Latias/Latios keep +50 % Sp. Atk and
  Sp. Def inside the Tower too (outside the Tower the game already gave it).
- **Any ability**: any Pokemon can have any of the 77 Gen 3 abilities, stored in PK3 byte `0x1E` exactly like the
  Emerald Un-Nerf (`0` = the normal ability from the PID bit, `2..77` = that ability; `1` and `78..255` are ignored).


## 2026-12-08 update: post-game and Pokemon Center events in the default (untested)

- **After the Champion, the post-game draft is part of the default.** 103 item, TM, HM, Master Ball and legendary
  flags come back on every map load; at each Hall of Fame the game gives the EON TICKET if you do not own one (the
  harbor then sails to Southern Island) and restarts the roaming Lati; Groudon or Kyogre can be fought again in the
  Cave of Origin (details in `history/gen3_rs/postgame-untested/README.md`). Ruby and Sapphire have no other ticket islands.
- **A delivery man in every Pokemon Center 1F** gives one random real event Pokemon the save has not had yet (112).

| Game | Output SHA-1 |
|---|---|
| Ruby | `b34f584dbaaa3e99ac563f7dc27367b9501cf19b` |
| Sapphire | `8964b37f42ab25313ed4d0bbdc08bade0d22c5d3` |

Rebuild: `block-sources/gba-gen3/builders/default/build_default.sh <game> <previous default output> <clean dump> <out> <work>`.
It runs two lines, each of which can be commented out to leave that part out: the PC events layer
(`builders/pcevents`) and the post-game layer (`builders/default/postgame_layer.py`, which applies `history/gen3_rs/postgame-untested/<game>_Postgame_over_UnNerf.ips` and joins its
Mystery Gift man to the ticket man). The previous default output is the one named in the update below this one.

Checked (mGBA core, scripts injected into a save): the delivery man proof passes every check on each game, every
delivered Pokemon passes PKHeX; the Mystery Gift man gives the tickets on the first talk and moves Altering Cave on
the next ones (Emerald, FireRed, LeafGreen); the patches re-apply to the clean dumps. Not checked: playing it, the
regeneration and legendaries on this build, the Ruby/Sapphire Hall of Fame ticket. Previous default output: f809c3f8... / 8e761248....

## Files

| File | For | What |
|---|---|---|
| `Ruby_UnNerf.ips` | Ruby | everything above, IPS |
| `Sapphire_UnNerf.ips` | Sapphire | everything above, IPS |
| `bps/Ruby_UnNerf.bps` | Ruby | the same change as a BPS (checks the input CRC32) |
| `bps/Sapphire_UnNerf.bps` | Sapphire | the same change as a BPS (checks the input CRC32) |

## Input (exact), how to apply, output

| Game | Clean input (No-Intro) | Input SHA-1 | Input CRC32 | Output SHA-1 | Output CRC32 |
|---|---|---|---|---|---|
| Ruby | `Pokemon - Ruby Version (USA).gba` (rev 0) | `f28b6ffc97847e94a6c21a63cacf633ee5c8df1e` | `f0815ee7` | `51f67ebd4d06045e2e0e18adfe3b4acb56531353` | `22b2c673` |
| Sapphire | `Pokemon - Sapphire Version (USA).gba` (rev 0) | `3ccbbd45f8553c36463f13b938e833f652b793e4` | `554dedc4` | `fdb554e64858a668c57d6868322acf9648ec2fa8` | `463690be` |

Only rev 0 is supported. Rev 1 and rev 2 dumps (and European or Japanese ones) have different code addresses; check your
dump's SHA-1 first. The IPS files do not check the input; the BPS files refuse a wrong input.

Apply with Floating IPS (`flips --apply Ruby_UnNerf.ips "Pokemon - Ruby Version (USA).gba" out.gba`), Lunar IPS,
Rom Patcher JS or any IPS/BPS tool; the BPS files work the same way. The result must have the output SHA-1 above. The
ROM size (16 MiB) and the cartridge header are unchanged, so no checksum fix is needed.

Saves are compatible both ways with the clean game (code-only change; UNTESTED for the 2026-12-08 default, which also changes data such as levels past 100). A clean game ignores byte `0x1E` and shows the
normal ability.

## What each change does (ROM offsets; Ruby = Sapphire unless both are given)

| Feature | Offset | Before -> after | Where (pokeruby) |
|---|---|---|---|
| Lv 50 limit | `0x12207A` | `05 d9` -> `05 e0` | `IsMonAllowedInBattleTower`: the party menu lets a Pokemon above Lv 50 enter in Lv 50 mode |
| Lv 50 limit | `0x13526E` | `2e d8` -> `c0 46` | `CheckMonBattleTowerBanlist`: the lobby's "three eligible Pokemon" count accepts it too |
| Ban list | R `0x405EC4` / S `0x405F1C` | `97 00` -> `ff ff` | `gBattleTowerBannedSpecies`: the list now ends at its first entry (empty) |
| Species Clause | `0x122168` | `c6 d0` -> `c0 46` | party menu check that refused two of one species |
| Item Clause | `0x12218C` | `b6 d0` -> `c0 46` | party menu check that refused two holding the same item |
| Species Clause | `0x135292` | `1c d1` -> `c0 46` | lobby count no longer skips a second Pokemon of a species |
| Item Clause | `0x1352B8` | `09 d1` -> `c0 46` | lobby count no longer skips a second Pokemon holding the same item |
| Soul Dew | `0x03BD02`, `0x03BD3A` | `11 d1` -> `c0 46` | `CalculateBaseDamage`: attacker and defender `BATTLE_TYPE_BATTLE_TOWER` gate removed |
| Any ability | R `0x073D84` / S `0x073D88` (176 bytes) | new routines | written over `unref_sub_8073D84` / `unused_sub_8073DFC`, palette helpers nothing calls or points to |
| Any ability | `0x03DB16` | BL | `GetAbilityBySpecies`: an ability number of 2..77 is returned as the ability |
| Any ability | `0x03DB70` | BL | `GetMonAbility` reads byte `0x1E` |
| Any ability | `0x09FE0A` | BL | summary screen shows the stored ability |
| Any ability | `0x011460`, `0x022686` | BL | battle start and switch-in: the battler's ability comes from its party Pokemon's byte `0x1E` |
| Any ability | `0x03E0EE` | BL | `CopyPlayerPartyMonToBattleData` (the same for that path) |
| Any ability | `0x028982` | BL | Heal Bell's Soundproof check uses the stored ability |
| Any ability | `0x02AFA0`, `0x02AFA4` | BL + branch | Pickup reads the full ability |

Every one of the 6 calls to `GetAbilityBySpecies` and the 1 call to `GetMonAbility` in the ROM is covered. The
routines are the shared Gen 3 any-ability module of the FireRed/LeafGreen Un-Nerf, re-targeted to the pokeruby
symbols.

### Setting an ability

Use the Compendium's PKHaX (`PKHaX/`): open a Gen 3 Pokemon from a Ruby or Sapphire save, pick any ability in the
Ability box and save. Picking one of the species' own two abilities clears the override; anything else writes byte
`0x1E`.

## Notes

- The Battle Tower attendants still explain the old rules; the text is unchanged.
- Link battles and trades with a custom-ability Pokemon need both players on these patched games; a clean game uses
  the normal ability and a link battle can desync.
- The enemy AI still guesses abilities from the species, as in the clean game.
- The Tower record of your team that other games receive by record mixing keeps only the normal ability.

## Not in this beta (skipped, and why)

- **6-Pokemon Battle Tower singles and Deoxys formes (the "Full" build)**: these need a relinked pokeruby build and,
  for Deoxys, the other formes' pictures taken from other games; not part of this in-place beta.
- **A separate "live" IPS** (only the two-byte Tower and Soul Dew edits, for applying while the game runs): not made
  for this beta; the IPS above contains those edits plus the any-ability code.
- **Rev 1 / rev 2 and non-USA dumps**: not supported.

## Untested post-game draft (2026-12-01)

`history/gen3_rs/postgame-untested/` holds an **UNTESTED DRAFT**, written and built but never played. Post-game for Ruby and Sapphire rev 0. It fits on the patches above (`Ruby_Postgame_over_UnNerf.ips`, `Sapphire_Postgame_over_UnNerf.ips`), on their all-choices builds in `history/gen3_rs/postgame-untested/q3/`, and on the in-place pipeline builds. It boots on the mGBA core and its regeneration fires after the Champion (2026-12-08); nothing else in it was run. It has: regeneration, the Eon Ticket at the Hall of Fame, the roaming Lati, Steven, the Cave of Origin legendary, Mirage Island. Nothing above in this README changes. Read `history/gen3_rs/postgame-untested/README.md` first and keep a backup of your save.

## Take-all choices and trading with yourself (2026-12-08, untested)

The default patches above now also carry: all three starters from Birch's bag on Route 101 (after the first, the bag stays and offers the other two), both Route 111 fossils, both of Rydel's bikes, and both the DEEPSEA TOOTH and DEEPSEA SCALE from Capt. Stern.

Every one-of-N choice can be taken in full: the gift is added, never swapped (a full party sends a Pokemon to the PC box; a full box or a full bag pocket refuses and the offer stays).

Trading with yourself: at the Cable Club trade counter, if no other game answers (press B while it waits), the receptionist asks whether to trade with yourself. Pick a Pokemon; the same Pokemon comes back through the in-game trade scene, so a trade evolution (Kadabra, Machoke, Graveler, Haunter, and the held-item ones such as Onix with METAL COAT or Clamperl with a DEEPSEA item) happens. Its friendship becomes 70, as after any trade. A Pokemon holding MAIL is refused. A real link partner still works as before.

Builder: `block-sources/gba-gen3/builders/takeall/` (`build_unc.py`, `choices.py`, `src/`).

## Catch every Pokemon (2026-12-08, untested)

The default patches above now also put each version exclusive on the maps where the other version has it, at the other version's levels, in one wild slot whose species is still found elsewhere on that map (no species leaves the wild). A Pokemon caught there is marked as caught in the other version (Ruby gets Sapphire Pokemon, Sapphire gets Ruby Pokemon); its met location is the map it was caught on and its PID, IVs and nature come from the game's own wild generation, so PKHeX reads it as a legal wild Pokemon of that game.

| Ruby gains (caught as Sapphire) | Sapphire gains (caught as Ruby) | Where |
|---|---|---|
| LOTAD | SEEDOT | Route 102 (level 3), Route 114 (level 16) |
| LOMBRE | NUZLEAF | Route 114 (level 16) |
| SEVIPER | ZANGOOSE | Route 114 (level 16) |
| SABLEYE | MAWILE | Granite Cave B1F and B2F, Cave of Origin, Victory Road B2F, Sky Pillar |
| LUNATONE | SOLROCK | Meteor Falls (walking and surfing) |
| BANETTE | DUSCLOPS | Sky Pillar 1F, 3F, 5F |
| LATIAS | LATIOS | Route 120, level 40, rare (the roamer's IV bug is copied, as PKHeX requires) |
| KYOGRE | GROUDON | Cave of Origin 1F, level 45, rare |

| Game | Output SHA-1 | Output CRC32 |
|---|---|---|
| Ruby | `f809c3f8cd3667ac8dbaa54785f424f2ff2e6da3` | `0DE28CF0` |
| Sapphire | `8e7612489a5aa36e2acc69885aa27c01702118f0` | `4BE24990` |

A 12-byte hook at the start of `CreateWildMon` runs the game's own code, then for these species only sets the met game (and, for the roamer, keeps the roamer's 8 IV bits). Checked: each patch applies to its clean dump and gives the output above; the hook was run on the patched ROM code in an ARM emulator for every added species and the Pokemon it made passed PKHeX legality. Not checked: playing it.

Builder: `block-sources/gba-gen3/builders/exclusives/` (`exclusives.py`, `src/hook.s`, `tests/unit_hook.py`).
