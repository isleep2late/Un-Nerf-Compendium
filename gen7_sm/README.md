**UNTESTED BETA (built 2026-10-23 with no in-game test; the owner asked for an untested beta first).**
# Sun / Moon

The Ultra Sun / Ultra Moon Un-Nerf set (`../gen7_usum/`) carried over to Pokemon Sun and Pokemon Moon, for the
1.0 cartridge files and for the files of the 1.2 update. Nothing here has been played; the only boots are the Azahar
smoke tests further down (2026-12-09). Every site was
found by masked ARM signature against the US/UM files the Compendium already ships patches for, its original bytes
were checked, and each patch was only re-applied to its clean input and compared byte for byte with the built ROM
(`results-logs/unnerf-untested/sm/apply.log`).

All edits keep every file the same size. Sun and Moon share `Battle.cro`, `a/1/3/7` and `a/0/3/2`; only the
ExeFS `.code` differs per title, and every `.code` site sits at the same address in both.

## Game updates (read first)

`complete_unnerf.py` patches the cartridge files only. If the 1.2 update for Sun/Moon is installed, the game runs the update's code instead of the patched code, and level 255, the EV total, trade with yourself and the other code changes stop working. A Pokemon above level 100 then shows a negative Exp. to next level in its summary and drops back to level 100 after a battle. Either remove the update, or keep it and also install `azahar-mods/<title id>/v1.2/all/` as a code mod (Azahar `load/mods/<title id>/`, or Luma `luma/titles/<title id>/`). The patcher prints this warning too.

## What changes

Offsets are file offsets inside the named file (`.code`: virtual address minus `0x100000`). "1.0" is the cartridge
(No-Intro dump), "1.2" the files of the 1.2 update title (`0004000E00164800` / `0004000E00175E00`).

| feature | file | 1.0 | 1.2 | what it does |
|---|---|---|---|---|
| `nbl` | `a/1/3/7` | 112 runs, 210 bytes | (the update has no `a/1/3/7`; the 1.0 patch applies) | Battle Tree rules: the 24 rule records use the US/UM 1192-byte format. In the 14 records that carry the clauses (1, 4, 7, 10 and 12-21) the Species Clause (+0x0E) and Item Clause (+0x0F) flags go `01` -> `00` and the banned-species bitfield (+0x7C, 38 species: Mewtwo, Mew, Lugia, Ho-Oh, Celebi, Kyogre to Deoxys, Dialga, Palkia, Giratina, Phione to Victini, Reshiram, Zekrom, Kyurem to Genesect, Xerneas to Volcanion, Cosmog to Lunala, Necrozma, Magearna, Marshadow) is cleared. Unlike US/UM, Sun/Moon also ban legendaries in records 12-14, so those are cleared too. Level and team-size bytes are not touched (as in US/UM). |
| `prankster` | `Battle.cro` | `0x24288` | `0x24288` | `beq` -> `b`: Prankster moves affect Dark types again. |
| `galewings` | `Battle.cro` + `a/0/3/2` | `0xD6208` | `0xD672C` | `beq` -> `nop`: Gale Wings gives priority at any HP. Description: bank 97 line 177 becomes the Gen 6 text. |
| `parentalbond` | `Battle.cro` | `0x24440` | `0x24440` | second hit `0x400` -> `0x800` (0.25x -> 0.5x). |
| `souldew` | `Battle.cro` + `a/0/3/2` | handler `0xF7E00`, entry `0xB79C0` | handler `0xF8400`, entry `0xB7EA0` | The US/UM 184-byte handler (+50 % Sp. Atk and Sp. Def for Latios/Latias, no facility gate) re-assembled into the zero padding between `.text` and `.rodata` (1.0 `0xF7D44`-`0xF8000`, 1.2 `0xF8358`-`0xF9000`); its three calls re-targeted to the Sun/Moon functions (1.0 `0x85A08`, `0x90034`, `0x80F58`; 1.2 `0x85DD8`, `0x90450`, `0x81314`), found as the calls the Sun/Moon Soul Dew handler itself makes at the same positions. The old handler's first instruction becomes a branch to it. Description: bank 35 line 225 becomes the Gen 6 text. |
| `hyperspacefury` | `Battle.cro` | `0xC4250` | `0xC4730` | `bne` -> `b`: any Pokemon can use Hyperspace Fury. |
| `darkvoid` | `Battle.cro` | `0xC05AC` | `0xC0A8C` | `bne` -> `b`: any Pokemon can use Dark Void (Gen 6 rule). |
| `formepersist` | `.code` | 18 words | 18 words | `mov r0,r0` over 14 out-of-battle `bl ChangeFormNo` revert calls (1.0 `ChangeFormNo` = VA `0x31BB4C`, 1.2 `0x31C250`) and the 4 Hoopa extra-reset setter calls, so altered formes survive save/load. These are the Sun/Moon counterparts of the US/UM `formepersist.py --full` set (17 table sites + Hoopa): 14 of the 17 table sites exist in Sun/Moon (the 11 instructions before each are identical to US/UM apart from call targets); US/UM `0x3453B4`, `0x3453E8`, `0x34541C` have no counterpart. Everything `formepersist.py`'s own auto-locator finds in Sun/Moon is included. 1.0: `0x330614 0x330DD8 0x330E0C 0x330E40 0x3310CC 0x3310F8 0x331144 0x33129C 0x3313FC 0x3314CC 0x33156C 0x3315F4 0x3317FC 0x345838` + `0x331150 0x33115C 0x3312A8 0x3312B4`; 1.2: `0x332034 0x332888 0x3328BC 0x3328F0 0x332B7C 0x332BA8 0x332BF4 0x332D4C 0x332EAC 0x332F7C 0x33301C 0x3330A4 0x3332AC 0x347474` + `0x332C00 0x332C0C 0x332D58 0x332D64`. |
| `resort` | `.code` | `0x1D9ABC` | `0x1D9D30` | Poke Pelago keeps item-derived formes: the one `bl ChangeFormNo` that `resort_itemform_persist.py`'s own signature finds (the US/UM Poke Resort site) -> `nop`. |
| `arceus` | `.code` + `Battle.cro` | see right | see right | Arceus and Silvally take their form's type when no Plate/Memory is held (US/UM `s2_arceus_port.py` scheme): form reset `mov r0,#1` -> `mov r0,r4` (1.0 `0x21B4FC`, 1.2 `0x21BC00`); in both type getters (1.0 VA `0x4931F4`/`0x493288`, 1.2 `0x494E7C`/`0x494F10`) the Multitype/RKS gates are removed and the Arceus/Silvally branches jump to two 8-word handlers in the `.text` end padding (1.0 `0x4957A0`, 1.2 `0x4976A0`) that call the game's GetHeldItem, plate and memory tables (byte-identical to US/UM) and GetFormNo. `Battle.cro` Protean species list `ed010503` -> `ffffffff` (1.0 `0xFD568`, 1.2 `0xFE568`). |

The two description lines are rewritten in place: the new text is shorter, so it is written into the line's own
slot and only that line's length changes; no other line, bank or archive offset moves (US/UM's `gametext.py`
repacks the whole archive instead). Decoding all 122 banks before and after shows exactly these two lines changed.

## Files

```
sm_unnerf.py         per-feature patcher for your own extracted files (1.0 or 1.2); standard library only
complete_unnerf.py   bakes azahar-mods/<TID>/v1.0/all into a copy of a decrypted .3ds or .cia (the Compendium's
                     gen7_usum tool with the Sun/Moon title IDs)
Sun_UnNerf.xdelta    clean Sun .3ds  -> the Un-Nerf .3ds (xdelta3)
Moon_UnNerf.xdelta   clean Moon .3ds -> the Un-Nerf .3ds (xdelta3)
azahar-mods/0004000000164800/   Sun        azahar-mods/0004000000175E00/   Moon
  v1.0/all/exefs/code.ips|.bps, romfs_ext/Battle.cro.ips|.bps, romfs_ext/a/1/3/7.ips|.bps, romfs_ext/a/0/3/2.ips|.bps
  v1.0/features/<feature>.<file>.ips|.bps   (file = code, Battle.cro, a-1-3-7, a-0-3-2)
  v1.2/all/...  v1.2/features/...           the same for the 1.2 update's .code, Battle.cro and a/0/3/2
```

Every patch was made by running `sm_unnerf.py` (one mode, or `all`) on the clean file and diffing; the
`features/` patches touch disjoint offsets, including the two `a/0/3/2` ones, so any subset can be stacked.

## Inputs (clean)

| input | SHA-1 |
|---|---|
| `Pokemon Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds` (decrypted No-Intro dump, 4 GiB) | `ee95c40e484c4ad51fee190abe11a5b6b55365e0` |
| `Pokemon Moon (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds` | `deb6831605df5ccad1a6c7fe910d779ea508e5c1` |
| Sun 1.0 `.code` (5713920 bytes, CRC-32 `DE47EF73`) | `271b0c77432c339fdd6086475646a9a00586214e` |
| Moon 1.0 `.code` (5713920, `02948BA5`) | `90b2a20adcf67a0508f7380381e4f32b2d9255d3` |
| 1.0 `Battle.cro` (1273856, `D582C507`) | `233500e8a8a06e785dbc5f9dd80d376d3343eeff` |
| 1.0 `a/1/3/7` (29160, `FCB8926D`) | `6d0192e7a403fab3658592e9f90cf486ce444730` |
| 1.0 `a/0/3/2` (2342124, `7C6240E6`) | `40567be024b3e41cae82c6470d5d9643bd1fed5c` |
| `Pokemon Sun Update v1.2 for Citra - pokemonerdotcom.cia` | `0a4e0d8fdae0a728d795baede6c1ce5ce2dffd12` |
| `Pokemon Moon Update v1.2 for Citra - pokemonerdotcom.cia` | `92576c9d573e729f21b85a844bd9cb3a22e20782` |
| Sun 1.2 `.code` (5722112, `2A28CFAD`) | `b53cddb1ef1c87513d70652c7488e254a21d2a30` |
| Moon 1.2 `.code` (5722112, `8E4AE24C`) | `ff3a56730c2b5e389ae11849a48ee7691d77e8a5` |
| 1.2 `Battle.cro` (1277952, `9EE998A6`) | `b3288d341f92bfd08ca8daececc83a4c9cfa5cd1` |
| 1.2 `a/0/3/2` (2342128, `A04DCEDE`) | `330aa26009c7f09997426f1107ac73839cac4b81` |

## How to apply

* **Whole game, one step:** `python3 complete_unnerf.py "Pokemon Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds"`
  writes `... [Un-Nerf UNTESTED].3ds` next to it (`--out` to choose, `--verify` to only check). The `.code` is
  stored flat in these dumps, so the image keeps its layout. The script also accepts a decrypted `.cia`; that
  route was not tried for Sun/Moon.
* **xdelta3:** `xdelta3 -d -s "<clean Sun .3ds>" Sun_UnNerf.xdelta "<out>.3ds"` (Moon likewise). The source must be
  the 4 GiB dump above.
* **Your own extracted files:** `python3 sm_unnerf.py --mode all --code code.bin --battle Battle.cro --tree a/1/3/7 --text a/0/3/2 --out-dir out`
  (or one mode: `nbl`, `prankster`, `galewings`, `parentalbond`, `souldew`, `hyperspacefury`, `darkvoid`,
  `formepersist`, `resort`, `arceus`; `--verify` checks only). It accepts the 1.0 files and the 1.2 update's files
  (told apart by size) and refuses any file whose bytes at a site are not the expected ones.
* **Azahar `load/mods`:** copy the contents of `azahar-mods/<TID>/v1.0/all/` into `load/mods/<TID>/` for a 1.0
  game, or `v1.2/all/` when the 1.2 update is installed (Azahar applies mods to the update's `.code` and
  `Battle.cro` then). As measured on the US/UM folder, Azahar applies `romfs_ext` patches only at the RomFS root:
  `code` and `Battle.cro` are applied, the nested `a/1/3/7` (Tree rules) and `a/0/3/2` (descriptions) are not; for
  those use `complete_unnerf.py` or `sm_unnerf.py`. Keep either the `.ips` or the `.bps` of a file, not both.

**The 1.2 update and the baked images:** the update ships its own `.code`, `Battle.cro` and `a/0/3/2`, which
replace the patched 1.0 ones. Run the `[Un-Nerf UNTESTED].3ds` without the update, or keep the update and add
`azahar-mods/<TID>/v1.2/all` as Azahar mods (the Tree rules then still come from the baked 1.0 `a/1/3/7`).

## Outputs

| output | SHA-1 |
|---|---|
| `Pokemon Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko) [Un-Nerf UNTESTED].3ds` (with catch every Pokemon) | `0f8175a805d2805205656a9add3faac2378a4f7a` |
| `Pokemon Moon (USA) (En,Ja,Fr,De,Es,It,Zh,Ko) [Un-Nerf UNTESTED].3ds` (with catch every Pokemon) | `c341612e11433b2337327e0125b867cf2fbb57bb` |
| Sun 1.0 `.code` after `all` (CRC-32 `C0BA5B60`) | `5ed97e0d899cb1854cc057c2499e4f3d77e90b70` |
| Moon 1.0 `.code` after `all` (`0CBACBE9`) | `55f400c8da3750f9ef86dff7de863b64a346459f` |
| Sun `a/0/8/2` after `all` (`1EA1A776`) | `aff7c6cb728f16f7fa2bcaf95064ae1d0620bc3a` |
| Moon `a/0/8/3` after `all` (`EE7CD936`) | `0cc4af291de0f3d35b41ce17aee7bcc9f85bd5df` |
| 1.0 `Battle.cro` after `all` (`4CE8DC54`) | `862f1415036ea13b3d7002aca8b4ab65571c8de6` |
| `a/1/3/7` after `all` (`1ACB1294`) | `640fc5ddcf931dfc98bacdc2f427e0ff7b7784f2` |
| 1.0 `a/0/3/2` after `all` (`3D2EEF02`) | `5cbf0354b011f816d6ce6619ddbcc68ccb1fb55d` |
| Sun 1.2 `.code` after `all` (`C0F13536`) | `3ba733518b62f7dfae44ab03674b8abfc9c77de2` |
| Moon 1.2 `.code` after `all` (`108CBE46`) | `5245885ec6ab6f7c4c43e6a6e673f7ad16d6fec7` |
| 1.2 `Battle.cro` after `all` (`D50DC232`) | `a2a204ea23060eeae271a865de7e394691479978` |
| 1.2 `a/0/3/2` after `all` (`6023034E`) | `01d923c6ff51503aa42d5cd65dc093f7e5e2da10` |

The two images and the two 1.0 `.code` rows were recomputed on 2026-12-09 from the current default. The other rows
are `all` at that point (before the later sections): the current 1.0 set writes `Battle.cro` `8F65224A`, `a/0/3/2`
`FC34E5AB`, Sun `a/0/8/2` `848D7256` (CRC-32); `a/1/3/7` is unchanged; the 1.2 rows were not re-checked.

## Static checks (the only checks run)

* Every handler a patch touches (Prankster, Parental Bond, Gale Wings, Soul Dew, Hyperspace Fury, Dark Void, both
  type getters, the forme-revert call sites) has the same instruction stream as its US/UM counterpart apart from
  call targets, and each call target maps to one Sun/Moon function only.
* No `Battle.cro` relocation or import patch points into the Soul Dew cave or anywhere between `.text` and
  `.rodata`, so the loader does not overwrite the handler.
* The plate and memory tables the Arceus handlers read are byte-identical to US/UM's.
* The four images pass a full hash-tree check (ExeFS, every RomFS level, every file compared with the patched
  file it should hold).

## Skipped, and what is not covered

* **No feature of the US/UM set is skipped.** Everything above is static: no boot, no battle, no Tree
  registration has been run on it.
* **No 1.2 image.** The baked `.3ds` files are 1.0; for 1.2 only the patch files exist (the update is a separate
  title, not a ROM).
* `Battle.cro`'s header hash table is not updated (the US/UM patches leave it too).
* Each Tree record ends in a 16-bit value at +0x4A4 that differs per record; it is not a CRC-16 of the record
  (six common variants compared) and is left as is, as the US/UM patch leaves its own.
* Three US/UM forme-revert sites have no Sun/Moon counterpart (see `formepersist`), so there is nothing to patch
  there.

## Catch every Pokemon (UNTESTED, 2026-12-08)

Part of `all` since 2026-12-08: the version exclusives of the other game are wild in this one, where the other
game has them, and they are caught as the other game's Pokemon (PKHeX-legal origin, met location and level).
Nobody has booted it. Before this, `.code` after `all` was `2f90f102...` (Sun 1.0), `cdc1ef2d...` (Moon 1.0),
`245757df...` (Sun 1.2), `5a91c42a...` (Moon 1.2); those are now the `.code` the catch-every hooks are laid on.

| game | new wild species (caught as) | slots changed |
|---|---|---|
| Sun | Alolan Sandshrew, Petilil, Vullaby, Mandibuzz, Oranguru, Drampa (Moon) | 100 slots in 13 encounter packs |
| Moon | Alolan Vulpix, Cottonee, Rufflet, Braviary, Passimian, Turtonator (Sun) | 102 slots in 13 encounter packs |

* **Encounter tables** (`a/0/8/2` Sun, `a/0/8/3` Moon; per zone two tables, day and night, of 10 rates and 8 rows of
  10 slots plus 6 extra SOS slots): every slot where the other game has an exclusive goes into the same row of the
  same table, on a slot whose own species is already in that row twice, so no native species leaves a row. Where a
  row has no duplicate (the two-slot bird tables), the exclusive takes an empty slot and half of its counterpart's
  rate (70/30 becomes 70/15/15 or 35/30/35). Where the two games' level ranges differ (Mount Lanakila, Haina
  Desert, Blush Mountain), the table takes the overlap (Moon 26-29 becomes 27-29, both 42-45/45-48 become 45), so
  every level is legal for both origins. Each changed pack is re-compressed (LZ11) into its own slot of the
  archive, so the file keeps its size and layout.
* **Origin hook** (`.code`): the wild finaliser (1.0 VA `0x49EA4C`, 1.2 `0x4A0814`; it sets item, EVs and moves
  of every wild Pokemon, SOS allies included) leaves through two exits (1.0 `0x49EB9C`, `0x49EBB4`; 1.2 `0x4A0964`,
  `0x4A097C`); both branch to a 192-byte cave in the `.text` page padding (1.0 VA `0x595E00`, 1.2 `0x597E00`, clear
  of the Arceus handlers and of the post-game cave) that calls the game's GetMonsNo and, for the six species of
  the other game, SetCassetteVersion with the other game's id (Sun 30, Moon 31).
* **Capture keeps it**: PokeTool::PokeGetUtil::UpdatePokeAtPokeGet sets the origin to the own game on every Pokemon
  received (capture included) through five setters (1.0 `0x43177C`, `0x432308`, `0x432388`, `0x43246C`,
  `0x432520`; 1.2 `0x43322C`, `0x433DB8`, `0x433E38`, `0x433F1C`, `0x433FD0`). Their `bl SetCassetteVersion`
  goes to a wrapper that leaves the origin alone only when it already is the other game and the species is one
  of the six; everything else is set as before.
* Files: `features/exclusives.code.ips|.bps` (hooks alone, on a clean `.code`), `features/exclusives.a-0-8-2.bps`
  (Sun) / `exclusives.a-0-8-3.bps` (Moon), and the same in `all/` (code merged with the Un-Nerf code,
  `all/romfs_ext/a/0/8/2.bps` or `a/0/8/3.bps`). The encounter archive is 348 MB, beyond IPS offsets, so it is BPS
  only; the 1.2 update has no encounter archive, so `v1.2/all` carries the same base-game file patch.
* Builder: `block-sources/3ds-gen6-7/builders/exclusives-gen7/` (`pkg_sm.py` reads the clean files from its
  parent folder, `merge7.py` the encounter rule, `exclusives7.s` the cave).

Proof (all static; owner waived play-testing):

* The patched `.code` (all four) run in Unicorn: the cave with stubbed callees, 170 cases each, 0 bad; then the
  real game functions (GetMonsNo, SetCassetteVersion, GetCassetteVersion, the PK7 decode/encode) on PKHeX-made
  Pokemon in the game's own memory layout: an exclusive made with the own game as origin (PKHeX: illegal) comes out
  of the wild hook with the other game's origin and a valid checksum, PKHeX legal, and keeps it through the capture
  setter; native species keep the own origin. 32 cases, 0 bad.
* PKHeX.Core legality of every placed species and level range, as the other game's Pokemon, at every location
  PKHeX knows it there, at every level of the range, Poke, Great and Ultra Ball: Sun 11/11, Moon 12/12 legal.
  Negative control, the same Pokemon with the own game as origin: 12/12 and 13/13 illegal.
* `complete_unnerf.py` baked both clean dumps; the image's `.code` and encounter archive match the built files.

Not covered: hidden or island-scan species, Ultra Beasts and other statics (the other game's UB pair), and the
Ultra Space or other non-table encounters. A traded egg of one of the six species from the other game would keep
that game as its origin when hatched (the wrapper cannot tell it from a capture).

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
(Hala zone script alone). The Master Ball, Type: Null and the second Cosmog: see "Event delivery, repeat gifts" below (2026-12-09).

Fossils (2026-12-08, same `a/0/9/2` patches): the fossil seller (global script 492, text 396: "Only one per customer") lists Skull, Cover, Plume and Armor Fossil in both versions. Retail adds two rows after a `RomGetVersion() == 30` test and two after `== 31`; both tests become `CONST.P.pri 1` (one word each, nothing else changes). Each fossil is still one per save (its own flag). Builder: `block-sources/3ds-gen6-7/builders/takeall-gen7/fossil7.py`.

Trade with yourself (2026-12-08, UNTESTED, same `all` code and `a/0/9/2` patches plus new `all/romfs_ext/a/0/4/0..9.bps`):
talk again to an in-game trader you have already traded with. After the usual thank-you line it asks "Want to trade
with yourself?" (one English line added as line 62 of text file 12 in every language GARC `a/0/4/0..9`). Yes runs the
normal trade (pick a Pokemon, trade scene), skipping the species, gender, nature and move checks; the Pokemon that comes
back is your own, and a trade evolution runs as in a real trade.

How: the traders are global script 14 (`a/0/9/2`). Its "already traded" branch now asks the question and re-enters the
trade with bit 0x80 set on the trade index. In `.code`, `PokeTradeIsLoaded` (native, found by its name hash) strips the
bit and marks the tray word (+0x100); state 0 of `App::Event::PokeTradeEvent::Update` sees the mark, clears it and
loads the chosen box or party Pokemon into the event's received-Pokemon object instead of the trader's. The commit
(type 4) and its `CanEvolveByTrade(received, partner)` call are unchanged. Two code caves after the code end
(0x595ED0 for 1.0, 0x597ED0 for 1.2), found by pattern, not by fixed address.
Builder: `block-sources/3ds-gen6-7/builders/selftrade-gen7/` (`build_sm.py`, `selftrade7.py`, `selftrade7.s`).
Proof: `ut_trade7.py` runs the real hook and the real event update in Unicorn on all four code files (Sun, Moon,
1.0 and 1.2): own party slot and own box slot come back as the same Pokemon and reach the commit, the trader's
trades still give the trader's Pokemon, and trade indexes without the bit are unchanged (16/16 pass). The code
patch and the `a/0/4` and `a/0/9/2` patches belong together: the script alone would pass an index the trader table
does not have.

Checked: each patch re-applied to the clean files; images baked with `complete_unnerf.py` from the clean dumps, with
`a/0/9/2` and the zone archive equal to the built files, every other RomFS file the dump's or the Un-Nerf's.

| File | SHA-1 |
|---|---|
| Sun 1.0 `a/0/9/2` after `all` (`33F40CF1`) | `37197921fd6fa6fc31fa96f7fad9b35e00562139` |
| Sun 1.0 zone archive after `all` (`C4FE5516`) | `e9d388f0bd9c29349b2c62fcf900e2957ccce51c` |
| Sun 1.2 `a/0/9/2` after `all` (`33F40CF1`) | `37197921fd6fa6fc31fa96f7fad9b35e00562139` |
| Moon 1.0 `a/0/9/2` after `all` (`33F40CF1`) | `37197921fd6fa6fc31fa96f7fad9b35e00562139` |
| Moon 1.0 zone archive after `all` (`5FABE070`) | `3dc721120ec05ade732edc417e8b029e68eb6a43` |
| Moon 1.2 `a/0/9/2` after `all` (`33F40CF1`) | `37197921fd6fa6fc31fa96f7fad9b35e00562139` |
| Sun 1.2 `.code` after `all` (`4683E163`) | `92bc75490a060f17c5f9fd8e5b4c8ea17dcd37c5` |
| Moon 1.2 `.code` after `all` (`96FE6A13`) | `9946ce55600af30128d7df8f53199e515c1594ec` |
| baked `Sun` image | `f94be7f986709deb416c67e4ea1c46d984ad2230` |
| baked `Moon` image | `b0ebbf35dbbbbda9b159ad9024934dd4e15fff95` |

These rows are `all` at that point; the event delivery below changed `all` again (current images and 1.0 `.code`:
Outputs above; current 1.0 `a/0/9/2` CRC-32: Sun `F56C9AAD`, Moon `DD5CE0EB`).

## Untested post-game draft (2026-12-01)

`postgame-untested/` holds an **UNTESTED DRAFT**, written and built but never played. Azahar mod folders (Un-Nerf plus a post-game code cave, version 1.0): the Tapus become battleable again and the gift Pokemon repeat. Nothing above in this README changes. Read `postgame-untested/README.md` first and keep a backup of your save.

## Unified default (2026-12-08, UNTESTED in play)

The default folders (`all/`, and `update-1.2/` for Ultra Sun/Ultra Moon 1.2; `v1.0/all` and `v1.2/all` for Sun/Moon) now hold one patch per file with everything folded in: Un-Nerf, catch every Pokemon, Hala's other two starters, both fossil sets, trade with yourself, the post-game (variant `all`; Sun/Moon and Ultra Sun/Ultra Moon have no opt-in rules, so `all-optin` is the same set), LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS (LIVE), REMATCH (LIVE; the rematch tier is min(won rematches, 5): levels 100, 100, 150, 200, 250, 255, then 255) and type-themed hackmons first-fight teams (level 255) for the captains, kahunas, Elite Four and Champion.

- `exefs/code.ips` is longer than the retail `.code` (the LIVE generator region); it needs `exheader.bin.bps` (Azahar; `luma/exheader.bin.bps` for Luma). The old `code.bps` is gone.
- Builder: `block-sources/3ds-gen6-7/builders/unify-gen7/unify7.py` (switches `--postgame`, `--blocks`, `--rematch-mode`, `--facility-mode`, `--rematch-pick`, `--rematch-source`, `--gymteams`, `--gym-level`); checks in `check7.py`, image bake check in `bake7.py`.
- `complete_unnerf.py` now applies `exheader.bin.bps` and a `.code` patch that grows the file (.3ds only).
- The `features/` single patches and the post-game and add-on folders are unchanged.

## Event delivery, repeat gifts (2026-12-09, UNTESTED in play)

Part of `v1.0/all` and `v1.2/all` (both games) since 2026-12-09 (local branch `local/20261209-unc-sm`). Only an Azahar boot smoke test was run (see below); nothing was played.

* **Event delivery person (PCEVENTS)**: the Pokemon Center delivery person now has one legal event Pokemon waiting
  for you whenever you have nothing else to collect: each time the game asks how many gifts are waiting (kind 4,
  all kinds) and the answer is 0, one random event you have not received yet is put in the gift list as a Wonder
  Card and marked received; talk to the delivery person to take it. When every event has been received, nothing more
  comes. The table is 276 Wonder Cards (12 eggs), from PKHeX.Core's `wc7full.pkl`/`wc7.pkl` (`PKHaX/.../mgdb`):
  every Pokemon card (no items) usable in this game (version flags Sun or Moon, origin 0/30/31, English or fixed
  language), duplicates removed. Each card keeps its own card id as its received bit when it can (165 do); the rest
  get a free bit that no real card uses. A full card list of 48 drops the oldest collected card to make room. The
  delivery person's own talk script counts quietly (`0x200` on its three count calls) so talking does not draw a
  second card mid-talk.
  * `.code`: the `PostmanGetGiftCount` native (found by its name, its table row and its first words) branches to a
    cave after the `.text` end; `PushBackGiftData`, `DeleteGiftData` and `GetGiftDataNum` are found by signature;
    random pick from `svcGetSystemTick`. The card table (0x11ECC bytes) sits in the LIVE extra region of the
    grown `.code` (`exheader.bin.bps` is required, as before).
  * Script: global script 39 (`a/0/9/2`).
* **Type: Null is a recurring gift**: Gladion's gift check (`FlagGet(499)`, global script 478) always takes the
  give path, so you can get one every time you ask (party or box room needed as usual).
* **Two Cosmogs**: after the retail Cosmog gift (global script 497) the script sets flag 503 (retail's own "Cosmog given" flag, which retail sets a few lines later anyway, so the man at the lake still leaves as before) and gives a second Cosmog. That second one
  is stored as the other game's Pokemon (origin Moon in Sun / Sun in Moon, met at that game's altar), so PKHeX sees
  it as caught by the other game; and Cosmoem's version evolution checks the Pokemon's own origin, not the
  cartridge: the first Cosmog becomes this game's legendary, the second the other one (Solgaleo and Lunala in one
  save). Cave `origin7.s`, chained on the catch-every origin wrapper (it also handles the Ultra Beasts below).
* **Master Ball again**: the take-every-choice Master Ball gift call runs twice (the game's own item gift; it adds
  and refuses on a full bag like retail).
* Files: `features/choices.a-0-9-2.bps` (now also holds the delivery count, Type: Null, Master Ball and Cosmog
  script edits), `all/romfs_ext/a/0/9/2.bps`, `all/exefs/code.ips` (rebuilt for all four sets).
* **The other game's Ultra Beast pair** (added 2026-12-09, round 2): Sun gets Pheromosa and Celesteela, Moon gets
  Buzzwole and Kartana, after the Looker quest. Both games carry every UB object in their zone data and the same static
  table (`a/1/5/5` indexes 52-97); the game picks per version through two flag tables in global script 22 (`a/0/9/2`).
  When the quest's UBs of one area are all caught, retail clears that area's post-quest flags for this game only; the
  patch makes the same call a second time with the other game's version, so the other game's post-quest UBs of that
  area appear too (Sun: 1 Pheromosa spot and 9 Celesteela spots; Moon: 1 Buzzwole spot and 2 Kartana spots). They come
  from the shared static table (level, 3 perfect IVs, never shiny), at the other game's own places. On capture,
  `origin7.s` stores them as the other game's Pokemon (origin Moon in Sun / Sun in Moon), so PKHeX sees them as caught
  by the other game. A save that finished that quest area before the patch does not get them (the call runs on the
  last catch of an area).
* **Azahar boot fix** (round 2): the unified `.code` grows the code set (bss end 0x6C9000), but the game maps its CRO
  modules at a fixed base plus the heap offset (base 0x6A3000 in 1.0, 0x6A5000 in 1.2, three literals in
  `nn::ro`), so the first CRO landed on the grown region: Azahar logged "Trying to map to already allocated memory"
  and LoadCRO failed. This was already the case for the unified default on main (2026-12-08). The base literals now
  point to 0x700000 (`code7.ro_base`, checked against both grown exheaders).
* **Boot smoke test** (Azahar, 2026-12-09, Sun 1.0 `.3ds` baked from the clean dump with `complete_unnerf.py` and
  `v1.0/all`): before the fix the first CRO failed to map (main's files fail the same way); after it `LangSelect` loads
  at 0x709000 and the log goes on like the clean game's (save data creation). That is all that was checked: no
  title screen screenshot, no play. Moon 1.0 (`0004000000175E00/v1.0/all`) gives the same result (`LangSelect` at 0x709000). The 1.2 sets were not booted.
* Builder: `block-sources/3ds-gen6-7/builders/pcevents-sm/` (`build_sm.py --defaults <unify defaults> --work <dir>`;
  `cards7.py` table, `code7.py` hooks, `events7.s`, `origin7.s`, `scripts7.py`).
* Proof (static only): `ut_events7.py` runs the real hooked native in Unicorn: every card delivered once, all
  different, 0 bad. `ut_origin7.py` runs the Cosmog origin wrapper and the patched evolution check: second Cosmog
  gets the other origin and met place, the other game's two UBs get the other origin, this game's UBs, the first Cosmog and other species are unchanged, evolution follows the Pokemon's own
  origin. Each patch round-trips on the clean files.

The unified rebuild (2026-12-09; SHA-1 below are after round 2) grows the LIVE extra region to 0x13000 bytes for the card table, so the `exheader.bin.bps` files changed too; use them with the new `code.ips`. The `a/0/9/2` SHA-1 in the take-every-choice table above is the file before this block. Patch files now (Sun `0004000000164800`, Moon `0004000000175E00`; v1.0 on the clean 1.0 `.code`, v1.2 on the 1.2 update `.code`; `a/0/9/2` on the base-game RomFS file):

| File | SHA-1 |
|---|---|
| `azahar-mods/0004000000164800/v1.0/all/exefs/code.ips` | `a6d8f4c958522d13c47435f6dbe2df9bdfd11a6d` |
| `azahar-mods/0004000000164800/v1.2/all/exefs/code.ips` | `10693dec130922a41c6622c3edd7627ced1e456e` |
| `azahar-mods/0004000000175E00/v1.0/all/exefs/code.ips` | `97f5d1a1c2d9d30e5caaffe006f38b7c5854ded9` |
| `azahar-mods/0004000000175E00/v1.2/all/exefs/code.ips` | `44618d013f8b7c9432691cad328325f3b57f72ec` |
| `azahar-mods/0004000000164800/v1.0/all/exheader.bin.bps` | `166731faa97c5d7688a2052b996213bffa0a328c` |
| `azahar-mods/0004000000164800/v1.2/all/exheader.bin.bps` | `c39e4f3a3903513179a8a7b91a5ad0b7f84d4e2a` |
| `azahar-mods/0004000000175E00/v1.0/all/exheader.bin.bps` | `f0c867adccd7c2da79f15d02c8ebcd907a182820` |
| `azahar-mods/0004000000175E00/v1.2/all/exheader.bin.bps` | `745fdb60809c15c8c5cf79d177f06017016233ec` |
| `azahar-mods/0004000000164800/v1.0/all/luma/exheader.bin.bps` | `23326329a5d3706da138c54e250d3559d3847934` |
| `azahar-mods/0004000000164800/v1.2/all/luma/exheader.bin.bps` | `f0cdd71abbd06e7af1d2bede18cf1b6a2f8e618f` |
| `azahar-mods/0004000000175E00/v1.0/all/luma/exheader.bin.bps` | `15753cdc949012fa9aa0cec4b1b50b40a56fa120` |
| `azahar-mods/0004000000175E00/v1.2/all/luma/exheader.bin.bps` | `8030c1a54dfca07b4730f358216f9d9ae83a6f35` |
| `azahar-mods/0004000000164800/v1.0/all/romfs_ext/a/0/9/2.bps` | `d2ee39ad8e074571b01393008818c06c772ae3aa` |
| `azahar-mods/0004000000164800/v1.2/all/romfs_ext/a/0/9/2.bps` | `d2ee39ad8e074571b01393008818c06c772ae3aa` |
| `azahar-mods/0004000000175E00/v1.0/all/romfs_ext/a/0/9/2.bps` | `6476be5ce0a0df071649773264dfc434ee130909` |
| `azahar-mods/0004000000175E00/v1.2/all/romfs_ext/a/0/9/2.bps` | `6476be5ce0a0df071649773264dfc434ee130909` |
| `azahar-mods/0004000000164800/v1.0/features/choices.a-0-9-2.bps` | `e9e445328d569f7dac8fecb9ef76e08597eb4a1e` |
| `azahar-mods/0004000000164800/v1.2/features/choices.a-0-9-2.bps` | `e9e445328d569f7dac8fecb9ef76e08597eb4a1e` |
| `azahar-mods/0004000000175E00/v1.0/features/choices.a-0-9-2.bps` | `67d796b98c53f525ccb84c58497acef3eb93fd7f` |
| `azahar-mods/0004000000175E00/v1.2/features/choices.a-0-9-2.bps` | `67d796b98c53f525ccb84c58497acef3eb93fd7f` |
