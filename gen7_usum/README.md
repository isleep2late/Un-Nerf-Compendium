# Ultra Sun / Ultra Moon

`unnerf.py` (modes `nbl`, `prankster`, `galewings`, `parentalbond`, `souldew`, `hyperspacefury`, `darkvoid`, `all`;
`gametext.py` is its text helper) rewrites a decrypted `.cia` in place, as do `formepersist.py` and `resort_itemform_persist.py`; the
Arceus/Silvally form-typing code patch is `../gen67_arceus_typefix/code_patch/` (`s2_arceus_final.py` for Ultra
Moon, `s2_arceus_port.py` for Ultra Sun). The numbered `.bat` files are Windows wrappers. The repo root README
describes each feature.

`complete_unnerf.py` (and `complete_unnerf.bat`) is the one-pass complete patch: it bakes every patch in
`azahar-mods/<title id>/all/` into a new copy of a decrypted `.3ds` (the No-Intro dumps work) or `.cia`.

`azahar-mods/` holds the same edits as Azahar `load/mods` IPS/BPS patches (per feature and merged), derived by
running these scripts and diffing the files they change; its README has the layout, the base-file hashes and the
update caveat.

## Game updates (read first)

`complete_unnerf.py` patches the cartridge files only. If the 1.2 update for Ultra Sun/Ultra Moon is installed, the game runs the update's code instead of the patched code, and level 255, the EV total, trade with yourself and the other code changes stop working. A Pokemon above level 100 then shows a negative Exp. to next level in its summary and drops back to level 100 after a battle. Either remove the update, or keep it and run `complete_unnerf.bat` (or `complete_unnerf.py`) on the decrypted 1.2 update `.cia` as well. For an update it writes a folder next to the file, `<update name> [Un-Nerf mods <title id>]`, holding `exheader.bin`, `exefs/code.ips` and the patched RomFS files under `romfs/`. Copy what is inside it to Azahar's `load/mods/<title id>/` (or Luma's `luma/titles/<title id>/`), with the base game patched by the same tool. Do not copy `azahar-mods/<title id>/update-1.2/` there by hand: Azahar and Luma read only a full `exheader.bin`, never `exheader.bin.bps`, and without the exheader the 1.2 code's extra memory (BSS 0x301BC to 0x47000 bytes) is not reserved, so the summary shows no Exp. to next level above level 100. Azahar also skips `romfs_ext/` patches in sub-folders, which is why the tool writes full files under `romfs/` instead. The patcher prints this warning too.

## Catch every Pokemon (UNTESTED, 2026-12-08)

Part of `azahar-mods/<title id>/all/` (and so of `complete_unnerf.py`) since 2026-12-08: the other game's version
exclusives are wild where the other game has them and are caught as the other game's Pokemon. Nobody has booted it.

| game | new wild (caught as) | slots |
|---|---|---|
| Ultra Sun | Alolan Sandshrew, Manectric, Baltoy, Petilil, Basculin (Blue-Striped), Vullaby, Mandibuzz, Dragalge, Oranguru, Drampa (Ultra Moon) | 203 in 22 packs |
| Ultra Moon | Alolan Vulpix, Houndoom, Cottonee, Basculin (Red-Striped), Golett, Rufflet, Braviary, Clawitzer, Passimian, Turtonator (Ultra Sun) | 203 in 21 packs |

* Encounter tables `a/0/8/2` (Ultra Sun) / `a/0/8/3` (Ultra Moon): the Sun/Moon rule (`../gen7_sm/README.md`):
  same table, same row, a slot whose species is in the row twice, else an empty slot with half its counterpart's
  rate (60 tables). Exclusives are species and form (Basculin's stripes). Where both a day and a night table
  exist and the night row has no room (5 zones, Passimian/Oranguru), it is wild by day only. One table (Ultra Sun
  pack 262) takes the level overlap 10-12 (was 9-12).
* `.code` (1.0 and the 1.2 update): the wild finaliser exits (1.0 VA `0x4BAD30`/`0x4BAD48` Ultra Sun,
  `0x4BAD38`/`0x4BAD50` Ultra Moon; 1.2 `0x4BCA20`/`0x4BCA38`) go to a 232-byte cave in the `.text` page padding
  (1.0 VA `0x5B9E00`, 1.2 `0x5BBE00`; clear of the post-game cave) that reads species and form (GetMonsNo,
  GetFormNo) and sets the other game's id (Ultra Sun 32, Ultra Moon 33) for the listed species/forms; the five
  PokeGetUtil origin setters (1.0 Ultra Sun `0x4456BC`, `0x446248`, `0x4462C8`, `0x4463AC`, `0x446460`, Ultra Moon
  4 bytes later; 1.2 `0x4471D8`... / `0x4471DC`...) keep it.
* New files: `features/exclusives.code.ips|.bps`, `features/exclusives.a-0-8-2.bps` (or `a-0-8-3`),
  `all/romfs_ext/a/0/8/2.bps` (or `3`); `all/exefs/code.*` now carries the hooks. `update-1.2/` is the wave 3
  v1.2 Un-Nerf port (`../hacks/gen7_usum/*/update-1.2`) with the hooks and the encounter patch, for a game with
  the 1.2 update installed; `features/update-1.2/` has the hooks alone for the 1.2 `.code`. BPS only for the
  483 MB archive.
* Builder: `block-sources/3ds-gen6-7/builders/exclusives-gen7/` (`pkg7.py` with `cfg-usum.json`).

Proof (static; play-testing waived): the cave in Unicorn with stubs, 272 cases per `.code`, 0 bad; the real
game functions (species, form, origin getters/setters, PK7 decode/encode) on PKHeX-made Pokemon: 52 cases, 0
bad, Basculin's own stripe untouched and the other stripe switched. PKHeX legality of every placed
species/form/level range as the other game's Pokemon (Poke, Great, Ultra Ball): Ultra Sun 21/21, Ultra Moon 20/20;
negative control with the own game as origin: 35/35 and 34/34 illegal. Both clean dumps baked with
`complete_unnerf.py`; `.code` and archive in the images match the built files (Ultra Sun image SHA-1
`6fa2df43448330249848d23a0398eb869411fecb`, Ultra Moon `05481090ffcaf2b9885a3131f8bbccdbfaf2602e`; `.code` after `all` at that point, before trade with yourself (current hashes in the take-all table below): Ultra Sun
`849a0190918b57b7f7486bc6947698db8b0ebdcd`, Ultra Moon `98fd7489263f21b57d8c516810e6b7ffbf09341c`, 1.2 Ultra Sun
`4091938148c5f1efab40271b39697ae599a65160`, 1.2 Ultra Moon `fc830c7e8f759abe3f3fd293cac0ed03848133b0`).

Not covered: Ultra Beasts and other statics, Island Scan, the Supernova/Penumbra hacks (their own
encounter files). The Ultra Wormhole legendaries: see below (2026-12-09).

## Take every choice (UNTESTED, 2026-12-08)

Part of `all` since 2026-12-08 (local branch): Hala offers the two starters you did not pick. Talk to him again
after you have your own starter (the party needs room); each talk gives the next one. This is the post-game draft's
`hala` / `hala_zone` design (`block-sources/3ds-gen6-7/builders/postgame/gen67/tools-q7/designs7.py`), applied to the
clean global scripts (`a/0/9/2`) and to the zone archive on top of the catch-every encounter tables
(builder: `block-sources/3ds-gen6-7/builders/takeall-gen7/choices7.py`). Every retail instruction is kept in order.

Both archives grow (a/0/9/2 by about 2 KB, the zone archive by a few hundred bytes), so the patches are BPS only and
`complete_unnerf.py` now rebuilds the RomFS when a file changes size (moving the data and recomputing every hash
level; with no edits the rebuilt RomFS is byte-identical to the dump's). Files: `all/romfs_ext/a/0/9/2.bps`, the
zone archive's `all` patch (encounters plus Hala), `features/choices.a-0-9-2.bps`, `features/choices.<zone>.bps`
(Hala zone script alone). The Master Ball, Type: Null and the second Cosmog: see "Repeat gifts" below (2026-12-09).

Fossils (2026-12-08, same `a/0/9/2` patches): the fossil seller (global script 623, text 531: "Only one per customer") lists all ten fossils in both versions (Ultra Sun alone: Skull, Cover, Helix, Claw, Jaw; Ultra Moon alone: Plume, Armor, Dome, Root, Sail). Retail adds five rows after a `RomGetVersion() == 32` test and five after `== 33`; both tests become `CONST.P.pri 1` (one word each). Each fossil is still one per save (its own flag). An 11-row list has not been seen on screen. Builder: `block-sources/3ds-gen6-7/builders/takeall-gen7/fossil7.py`.

Trade with yourself (2026-12-08, UNTESTED, `all` and `update-1.2` code and `a/0/9/2` patches plus new
`romfs_ext/a/0/4/0..9.bps` in both): talk again to an in-game trader you have already traded with and say yes to
"Want to trade with yourself?" (line 62 added to text file 14 in every language GARC). You pick one of your own
Pokemon, the trade scene runs, the same Pokemon comes back and a trade evolution runs. Same design as Sun/Moon (see
`../gen7_sm/README.md`): the trader script (global script 14) re-enters the trade with bit 0x80 on the trade index;
caves after `PokeTradeIsLoaded` and in state 0 of `PokeTradeEvent::Update` load the chosen box or party Pokemon as the
received one (caves at 0x5B9F00 for 1.0 and 0x5BBF00 for 1.2; the box base is the US/UM save offset 0x4184).
Builder: `block-sources/3ds-gen6-7/builders/selftrade-gen7/`. Unicorn (`ut_trade7.py`) on all four code files: 16/16.

Checked: each patch re-applied to the clean files; images baked with `complete_unnerf.py` from the clean dumps, with
`a/0/9/2` and the zone archive equal to the built files, every other RomFS file the dump's or the Un-Nerf's.

| File | SHA-1 |
|---|---|
| Ultra Sun 1.0 `a/0/9/2` after `all` (`12AB9E9B`) | `3a06c54261331d5266915094c7ad541a4e163912` |
| Ultra Sun 1.0 zone archive after `all` (`75947911`) | `1ac3e19747be0060fa4defd1d5e378e278349baa` |
| Ultra Sun 1.2 `a/0/9/2` after `all` (`AAF3433C`) | `2defb120dab2d326bcab05ad5630be5268204845` |
| Ultra Moon 1.0 `a/0/9/2` after `all` (`12AB9E9B`) | `3a06c54261331d5266915094c7ad541a4e163912` |
| Ultra Moon 1.0 zone archive after `all` (`684178B7`) | `c3f658b2e9271b4ea5299c08867b7597ec04b872` |
| Ultra Moon 1.2 `a/0/9/2` after `all` (`AAF3433C`) | `2defb120dab2d326bcab05ad5630be5268204845` |
| Ultra Sun 1.0 `.code` after `all` (`FF35ED3B`) | `7ba13b2605b3ea2027883017553678aa558bcc07` |
| Ultra Moon 1.0 `.code` after `all` (`474A2FF2`) | `8721262162b1093e175e234babf1193c7f3ed15e` |
| Ultra Sun 1.2 `.code` after `update-1.2` (`894FF0F3`) | `5a7b85b94cc9516707849bd94a555c97b8679e04` |
| Ultra Moon 1.2 `.code` after `update-1.2` (`F14B6DFD`) | `d27c842968f28aefd5c2889b4b5fdd5d9599a521` |
| baked `Ultra Sun` image | `897a0ec918ae6ecd1fed99f5c8cc3a290b5ce3c3` |
| baked `Ultra Moon` image | `a3f8d9639ae81c3491d2e685adb73d1855366079` |

These rows are `all` at that point; the event delivery below changed `all` again. The current default (2026-12-09)
baked with `complete_unnerf.py` from the clean dumps: Ultra Sun `76fc29017c739a5ce8825970270c5f110dae109a`, Ultra Moon
`58f472b52aee08823aa2cb35bf65b1b6abc1e494` (1.0 `.code` CRC-32 `F7E1CE73` / `BDA0BDA7`, `a/0/9/2` `62850F63`).

## Event delivery (PCEVENTS, UNTESTED, 2026-12-09)

Part of `all` and `update-1.2` since 2026-12-09 (code and exheader patches only). The deliveryman in every Pokemon
Center hands out the legal Mystery Gift event Pokemon of the game: each talk gives one random event that this save
has not had yet, until none remain (102 per game). Nobody has booted it.

* How: the game's own delivery flow is kept. The script asks the save how many undelivered Pokemon Wonder Cards it
  holds (`PostmanGetGiftCount`); when that query finds none, a cave copies one Wonder Card from a table in the code
  image into the save's card album (first empty slot, or the first already-delivered slot when all 48 are used) and
  marks the event as given. The deliveryman then delivers it the normal way (the game builds the Pokemon from the
  card, it goes to the party or the PC, the card shows in the album as received).
* Given events are remembered in the save's Mystery Gift received flags, bits 1792 to 1893 (one per table row).
  No retail card uses those numbers. Real Wonder Cards still work and are delivered first.
* The list is every Pokemon card of PKHeX's Gen 7 event database that an Ultra Sun (or Ultra Moon) save can receive
  and that PKHeX's legality check accepts for an English save on an American console: 282 cards per game, one per
  event after dropping the other-language copies (the English card where there is one). Version-locked cards go to
  their own version only (for example Palkia, Entei, Lunala in Ultra Sun; Dialga, Raikou, Solgaleo in Ultra Moon).
  The list with titles is `block-sources/3ds-gen6-7/builders/pcevents-gen7/cards-usum.json`.
* Random pick: the system tick, then the next free row.
* The table is 7 pages after the LIVE region (address `0x6E6000`); both exheaders grow by 7 pages (Azahar: bss,
  Luma: data). Items, Battle Points and Poke Bean cards are not in the table.
* Builder: `block-sources/3ds-gen6-7/builders/pcevents-gen7/` (`pcevents7.py` applies it on top of the unified
  default, `pcevents7.s` is the cave, `select7.py` and `wc7legal/` make the list, `ut_pce7.py` is the check).

Checked: `ut_pce7.py` runs the patched counter of all four code files in Unicorn: 102 of 102 events delivered once
each, none before the delivery query, the album stays at 48 cards, flags 1792 to 1893 set and nothing else.
Not checked: a boot, the deliveryman's talk on screen, the legality of a Pokemon the game itself builds from a card.

| code | counter | delivery query | cave | table | `.code` SHA-1 after the patch |
|---|---|---|---|---|---|
| Ultra Sun 1.0 | `0x4519AC` | `0x38107C` | `0x5B9B90` | `0x6E6000` | `ecec3c69a9977a914ce5fca487c15fa99da9fdaf` |
| Ultra Moon 1.0 | `0x4519B0` | `0x38107C` | `0x5B9BA0` | `0x6E6000` | `b01b8886aae80fb2c214c77ef305aaa58ded33e8` |
| Ultra Sun 1.2 | `0x4534F8` | `0x3820DC` | `0x5BB9C0` | `0x6E6000` | `43607b9b665f309903e51279f8bfd1762603b228` |
| Ultra Moon 1.2 | `0x4534FC` | `0x3820DC` | `0x5BB9C0` | `0x6E6000` | `8172ec762cdeafc9f6024fe23c6dc8019c8c5d81` |


## Repeat gifts: Type: Null, two Cosmogs, Master Ball again (UNTESTED, 2026-12-09)

Part of `all` and `update-1.2` since 2026-12-09 (`.code` and the `a/0/9/2` and zone archive patches). Nobody has booted it.

* **Type: Null is a recurring gift**: when Gladion's gift check (`FlagGet(654)`, global script 610) finds the gift
  already given, the script first runs the game's own Type: Null gift call again (party or box room needed as
  usual), then continues with the retail talk. Every talk gives one more.
* **Two Cosmogs**: after the retail Cosmog gift (global script 628) succeeds, the script sets flag 1771, runs the same
  gift call a second time and clears the flag. The second Cosmog is stored as the other game's Pokemon (origin Ultra
  Moon, met at Lake of the Moone (location 144) in Ultra Sun; origin Ultra Sun, Lake of the Sunne (142) in Ultra
  Moon), so PKHeX sees it as caught by the other game. Cosmoem's version evolution (`LevelUpVersion`, level 53) now
  checks the parity of the Pokemon's own origin instead of the cartridge, so the first Cosmog becomes this game's
  legendary and the second the other one: Solgaleo and Lunala in one save.
* **Master Ball again**: the first time Hala gives you one of the other starters (take every choice, zone script and
  the global copies 67, 68, 111, 125, 752), one Master Ball is added to the bag (flag 1770, once per save). It is
  added quietly (no message), and not at all when the bag cannot take it.
* `.code`: the catch-every origin setters (the gift setter after the Pokemon is built and the five keep sites) go
  through a cave that, for Cosmog with flag 1771 set, sets the other version and met location
  (`CoreParam` met-location setter found by signature); everything else falls through to the old call.
* Builder: `block-sources/3ds-gen6-7/builders/takeall-gen7/more7/` (`more7.py --romfs <clean romfs dir> --work <dir>`
  applies on top of the current default and refuses to run twice; `cosmog7.s` is the cave; `ut_more7.py` the check).

Checked (static): `ut_more7.py` runs the cave and the patched evolution check in Unicorn on all four `.code` files:
52 cases each, 0 bad (Cosmog with and without the flag, other species, each origin; evolution for versions 30-33
against arguments 30-33). PKHeX (Cosmog static encounter): origin Ultra Moon is accepted only at location 144 and
origin Ultra Sun only at 142, which is what the cave writes. Every patch round-trips on the clean files.
Not checked: a boot, Gladion's and the altar's scenes run twice.

| code | gift setter | cave | met-location setter | evolution check | `.code` SHA-1 after the patch |
|---|---|---|---|---|---|
| Ultra Sun 1.0 | `0x397830` | `0x5B9CC0` | `0x32185C` | `0x4AC830` | `b9578f46ece2588c7cd718beb7d2a53e08c114d1` |
| Ultra Moon 1.0 | `0x397830` | `0x5B9CD0` | `0x32185C` | `0x4AC838` | `3cf503ed4315061c6ef0dd14c5902607c4ca6b54` |
| Ultra Sun 1.2 | `0x398B7C` | `0x5BBAF0` | `0x321F80` | `0x4AE3E0` | `2cfa0442c610e683a0354637824a1249c91d0880` |
| Ultra Moon 1.2 | `0x398B7C` | `0x5BBAF0` | `0x321F80` | `0x4AE3E0` | `76fa4ee3113c5db3441e57708c5dedb6b2576576` |

`a/0/9/2` after the patch: 1.0 `df29924d938686c378c71e30dbc896891fcb9b5f`, 1.2 `fc85e04dee06bbed89aaa3e5466ced8e780d5de9`;
zone archive: Ultra Sun `4b6c8066931464662d63966e9122d567474b3394`, Ultra Moon `5468054ab5a1bb43d17a9502054576f681c3b3eb`.


## Catch every Pokemon: Ultra Wormhole legendaries of both games (UNTESTED, 2026-12-09)

Part of `all` and `update-1.2` since 2026-12-09 (`.code` only). Nobody has booted it.

* The Ultra Warp Ride picks its legendary from a table in `.code`: four groups (one per wormhole kind) of nine rows
  (caught flag, species, two species that must be registered first, a distance condition). Each game's table only has
  its own version's legendaries. The patch moves the table to the LIVE pages (`0x6ECA00`, 4 groups of 10 rows) and adds
  the other game's rows (same flags, same conditions, same group), and the picker loop now reads up to 10 rows.
* Ultra Sun gains Entei, Lugia, Latias, Kyogre, Palkia, Regigigas, Thundurus, Zekrom, Yveltal; Ultra Moon gains Raikou,
  Ho-Oh, Latios, Groudon, Dialga, Heatran, Tornadus, Reshiram, Xerneas. Every row keeps its retail flag (the other
  game's flag numbers are free in this game).
* Caught as the other game's Pokemon: the nine species are added to the catch-every origin list (moved to `0x6ECC00`;
  the cave's list address is now a literal), so the wild finaliser marks them with the other game's id. The static
  encounter table (`a/1/5/9`) already holds every wormhole legendary in both games (entries 165-221), so no RomFS change.
* Builder: `block-sources/3ds-gen6-7/builders/wormhole-gen7/` (`wormhole7.py --repo <repo> --work <dir>`, applies on top
  of the current default and refuses to run twice; `pick7.s` the new group selection; `ut_wh7.py` the check).

Checked (static): `ut_wh7.py` runs the real picker function in Unicorn on all four `.code` files: for every wormhole
kind each row is drawn exactly once, the candidate count is right, a caught row drops out (79 cases each, 0 bad), and
the moved origin list is read through the new literal. PKHeX lists each added species as a static encounter of the
other game at Ultra Space Wilds (location 222).
Not checked: a boot, the Ultra Warp Ride, that the Ultra Space Wilds encounter takes the added species (it is
expected to, since the static table is shared). Static battles do not pass the wild finaliser; the origin fix below covers them.

| code | picker | old table | list reference | `.code` SHA-1 after the patch |
|---|---|---|---|---|
| Ultra Sun 1.0 | `0x2DCEFC` | `0x5FC2E8` | `0x5B9EAC` | `1f80fcb6be7a4ea4fd65c200b8249de7a013f8d8` |
| Ultra Moon 1.0 | `0x2DCEFC` | `0x5FC2E8` | `0x5B9EAC` | `ff62468b474ad4929dc8ff0f00256a65ecc8ea15` |
| Ultra Sun 1.2 | `0x2DD150` | `0x5FE2E8` | `0x5BBEAC` | `c4a624d0567561990237c00e2df4b676d1951c3f` |
| Ultra Moon 1.2 | `0x2DD150` | `0x5FE2E8` | `0x5BBEAC` | `7379d59361e6807a9bedcdcf45a8d9caf16032e2` |

Ultra Beast worlds (same builder folder, `ub7.py` after `wormhole7.py`; `ub7.s` the cave, `ut_ub7.py` the check): the
Ultra Warp Ride's world list (`321, 330, 326, 329, 331` in Ultra Sun, `321, 328, 326, 327, 331` in Ultra Moon) only
differs in two slots, and all world zones (327 to 330) have the same data in both games. When the ride picks slot 1 or 3,
an odd roll now sends you to the other game's world instead (cave on the zone store, Ultra Sun 1.0 `0x2DD48C`, 1.2
`0x2DD6E0`): Ultra Sun can reach Ultra Desert (Pheromosa) and Ultra Crater (Celesteela), Ultra Moon Ultra Jungle
(Buzzwole) and Ultra Forest (Kartana). Those two Ultra Beasts are added to the catch-every origin list, so they are
caught as the other game's. Unicorn: 43 cases per `.code`, 0 bad. `.code` SHA-1 after both layers: Ultra Sun 1.0
`ca05bc4214c6b2a7f5143671590ac867d2eaa098`, Ultra Moon 1.0 `053e6c79230874fc3c0d02dda4146e627486b3eb`, Ultra Sun 1.2
`8a6392839c107e48ca3fedc5a6202af007984a01`, Ultra Moon 1.2 `12145ca1b7a51e3132667337671b3378db577f77`. Not booted.

Origin fix for static catches (2026-12-09, round 2, `wormhole-gen7/origin7.py` + `origin7.s`, applied after `ub7.py`): a code
check showed that the catch-every finaliser hook only sits in the wild-table encounter makers (grass/SOS/slot paths); static
encounters such as the Ultra Space Wilds legendaries and the Ultra Beast world statics never pass it, so before this fix those
catches kept this game's id (illegal in PKHeX for the added species). Now the five capture-time origin setters first go
through a 68-byte cave: when the game sets its own id, the met location (read with the game's own getter, field `0xDA`) is
212-222 (Ultra Crater, Ultra Desert, Ultra Forest, Ultra Jungle, Ultra Space Wilds and the odd ids between them) and the
species/form is on the catch-every list, the other game's id is set instead; everything else passes through unchanged to the
Cosmog and catch-every hooks. Unicorn (cave plus the real list check): 108 cases per `.code`, 0 bad. Not booted.

| code | cave | met-location getter | `.code` SHA-1 after the patch | `exefs/code.ips` SHA-1 |
|---|---|---|---|---|
| Ultra Sun 1.0 | `0x5B9DA4` | `0x4AD0B4` | `5d6646c02c96bd4c4d429914d1b15a451906d58f` | `b0cdc332bf85ba0e1765b2e61891dcd75f028e2e` |
| Ultra Moon 1.0 | `0x5B9DB4` | `0x4AD0BC` | `45f43e2b0c11108b89ddd57a8341edb53bec4aa4` | `3177cfd2d98fd01512d9ccaa3ff18cb5d628802a` |
| Ultra Sun 1.2 | `0x5BBC2C` | `0x4AEC64` | `b46b88b470b340313c56fdf272114f6b9554c240` | `21359dca79742b3849ea07c9e7ca2190e91de073` |
| Ultra Moon 1.2 | `0x5BBC2C` | `0x4AEC64` | `5ac52711205f3d17d17d6133c1a63f74967a8085` | `c6bce0afb1776a0c5bba95bc18c5528cb34cf8d0` |

Still not covered (version-exclusive, no patch yet): Blacephalon (Ultra Sun) / Stakataka (Ultra Moon) at Poni Grove,
Ultra Moon's Route 15 Sandygast static, and the Totem-size forms.

## Boot fix: CRO mapping address (2026-12-09, round 2)

Boot smoke test (Azahar 2125 AppImage, clean Ultra Sun USA dump baked with `complete_unnerf.py --mods
azahar-mods/00040000001B5000/all`, fresh Azahar profile): before this fix the unified default did NOT boot. About 3.5
seconds in, `ldr:ro` failed to map the first CRO ("Trying to map to already allocated memory", LoadCRO error
`E0A01BF5`) and the game hung. The cause: the game maps each CRO at heap offset + the end of its own BSS (`0x6D4000` in
1.0, `0x6D6000` in 1.2; three literals in `.code`), but the unified exheaders grow the process to `0x6ED000` (the LIVE
pages), so the first CRO (`0x6DD000`) landed inside the grown region. This dates from the 2026-12-08 unify (the process
already ended at `0x6E6000` then), so every earlier default image had the same hang.

Fix (`block-sources/3ds-gen6-7/builders/romap-gen7/romap7.py`, run LAST, after every layer that grows `.code`; it can
be re-run and always writes the current end): the three literals now hold the grown end (`0x6ED000`), so CROs map above
the LIVE pages. After the fix the same boot gets as far as the clean dump does (CRO "LangSelect" loaded at `0x6F6000`,
the log then matches the clean control run to the first save access; a 60 second run, no crash). Ultra Moon 1.0 was booted the same way with the same result (LangSelect at `0x6F6000`).
The 1.2 sets get the same edit (sites found by the builder in each `.code`) but were not booted. Nothing past the
first screens was played.

| code | literal sites | `exefs/code.ips` SHA-1 | `.code` SHA-1 after the patch |
|---|---|---|---|
| Ultra Sun 1.0 | `0x17308C`, `0x173A5C`, `0x54585C` | `dfbb62b9128293169ff2e82d341b82ae5c3618fa` | `605ce2f77567a0a5199797cf4702a9c6414c6dc5` |
| Ultra Moon 1.0 | `0x17308C`, `0x173A5C`, `0x545864` | `d3f10393386dafd99714cdffa1ae78455c4f2da8` | `5e3b837e83975060bc73b75f02325bd7094d5cf5` |
| Ultra Sun 1.2 | `0x1731B0`, `0x173B80`, `0x54754C` | `636d72bd4f2b28869060f05f508c88f2e4b72407` | `976d8d1a00edffb0a825f0e17115bfddec0ae346` |
| Ultra Moon 1.2 | `0x1731B0`, `0x173B80`, `0x54754C` | `600a64b331e0b16221b29843ba867ac8eec67b5e` | `3ce8e7683c00c6b6f9f95d450f46910e730c099d` |

## Untested post-game draft (2026-12-01)

`postgame-untested/` holds an **UNTESTED DRAFT**, written and built but never played. Azahar mod folders (Un-Nerf plus a post-game code cave): the wormhole and island legendaries, the Tapus and Zygarde recur, gifts repeat. Nothing above in this README changes. Read `postgame-untested/README.md` first and keep a backup of your save.

## Unified default (2026-12-08, UNTESTED in play)

The default folders (`all/`, and `update-1.2/` for Ultra Sun/Ultra Moon 1.2; `v1.0/all` and `v1.2/all` for Sun/Moon) now hold one patch per file with everything folded in: Un-Nerf, catch every Pokemon, Hala's other two starters, both fossil sets, trade with yourself, the post-game (variant `all`; Sun/Moon and Ultra Sun/Ultra Moon have no opt-in rules, so `all-optin` is the same set), LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS (LIVE), REMATCH (LIVE; the rematch tier is min(won rematches, 5): levels 100, 100, 150, 200, 250, 255, then 255) and type-themed hackmons first-fight teams (level 255) for the captains, kahunas, Elite Four and Champion.

Since 2026-12-09 the default also holds, layered in this order over the unified files: PCEVENTS (`pcevents-gen7/pcevents7.py`), the repeat gifts (`takeall-gen7/more7/more7.py`), the Ultra Wormhole legendaries of both games (`wormhole-gen7/wormhole7.py`), the other game's Ultra Beast worlds (`wormhole-gen7/ub7.py`) and the static-catch origin fix (`wormhole-gen7/origin7.py`) and, last, the CRO mapping boot fix (`romap-gen7/romap7.py`); see their sections above. All UNTESTED in play.

- `exefs/code.ips` is longer than the retail `.code` (the LIVE generator region); it needs `exheader.bin.bps` (Azahar; `luma/exheader.bin.bps` for Luma). The old `code.bps` is gone.
- Builder: `block-sources/3ds-gen6-7/builders/unify-gen7/unify7.py` (switches `--postgame`, `--blocks`, `--rematch-mode`, `--facility-mode`, `--rematch-pick`, `--rematch-source`, `--gymteams`, `--gym-level`); checks in `check7.py`, image bake check in `bake7.py`.
- `complete_unnerf.py` now applies `exheader.bin.bps` and a `.code` patch that grows the file (.3ds only).
- The `features/` single patches and the post-game and add-on folders are unchanged.
