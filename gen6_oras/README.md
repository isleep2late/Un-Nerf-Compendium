# Omega Ruby / Alpha Sapphire

Scripts that rewrite a decrypted `.3ds`/`.cia` in place (each validates the original bytes before writing):
`oras_nobanlist.py`, `oras_no_restrictions.py`, `oras_evcap.py`, `oras_xerneas_ability.py`, `formepersist.py`,
`resort_itemform_persist.py`, `oras_hyperspace_fury.py` (any Pokemon can use Hyperspace Fury); the Arceus
form-typing code patch is `../gen67_arceus_typefix/code_patch/s2_oras_build.py`. The `apply_*.bat` files are
Windows wrappers. The repo root README describes each feature.

`complete_unnerf.py` (and `complete_unnerf.bat`) is the one-pass complete patch: it bakes every patch in
`azahar-mods/<title id>/all/` into a new copy of a decrypted `.3ds` (the No-Intro dumps work) or `.cia`.

`azahar-mods/` holds the same edits as Azahar `load/mods` IPS/BPS patches (per feature and merged), derived by
running these scripts and diffing the files they change; its README has the layout, the base-file hashes and the
update caveat.

## Game updates (read first)

`complete_unnerf.py` patches the cartridge files only. If the 1.4 update for Omega Ruby/Alpha Sapphire is installed, the game runs the update's code instead of the patched code, and level 255, the EV total, trade with yourself and the other code changes stop working. A Pokemon above level 100 then shows a negative Exp. to next level in its summary and drops back to level 100 after a battle. Remove the update: there is no patch set for the 1.4 update here. The patcher prints this warning too.

## Catch every Pokemon and take every choice (UNTESTED, 2026-12-08)

Part of `all` since 2026-12-08 (local branch, not on compendium main): the other version's wild exclusives are
wild in this one, in the same table and slot position the other version has them, and are caught as the other
version's Pokemon, so PKHeX takes them as legal.

* **Omega Ruby gains** Lotad, Lombre, Sableye, Seviper, Lunatone, Sawk, Clauncher; **Alpha Sapphire gains**
  Seedot, Nuzleaf, Mawile, Zangoose, Solrock, Throh, Skrelp (32 slots in 24 zones each).
* **Encounter tables** (`a/0/1/3`, the last file, an `EN` pack of 260-byte zone tables: 12 grass, 12 long grass,
  3 DexNav, 5 surf, 5 rock smash, 3+3+3 rods, 3 hordes of 5). Same placement rule as X/Y: a duplicated slot in the
  same table, else a slot whose species stays wild elsewhere; Sawk/Throh and Clauncher/Skrelp are on DexNav tables
  only, and take the slot of a species found elsewhere. Same size as the clean file (IPS and BPS).
* **Origin** (`.code`): the five PokeGet setters (OR `0x460034`, `0x46F3B0`, `0x46F4F4`, `0x46F5D8`, `0x46F688`;
  AS `0x46002C`, `0x46F3A8`, `0x46F4EC`, `0x46F5D0`, `0x46F680`) call a 96-byte cave at `0x579F40` (`.text`
  page padding) that calls GetMonsNo (`0x1532D8`) and passes the other version (26/27) to SetCassetteVersion
  (`0x168DEC`) when the species is in the list. A traded-in exclusive hatched from an egg here also gets the
  other version.
* **Files**: `all/exefs/code.*` (Un-Nerf + hooks; the `Pokemon Omega Ruby`/`Pokemon Alpha Sapphire` catalog rows
  were re-hashed), `all/romfs_ext/a/0/1/3.*`, `features/exclusives.code.*`, `features/exclusives.a-0-1-3.*`.
* **Checks**: Unicorn with the game's own GetMonsNo/SetCassetteVersion/PK6 encode (14 cases each, 0 bad; 16
  own-version-illegal Pokemon per game come out LEGAL); PKHeX legality of every placed species/level as the other
  version 16/16, negative control 28/28 illegal; images baked with `complete_unnerf.py` from the clean Rev 2
  dumps, `.code` and `a/0/1/3` match. Builder: `block-sources/3ds-gen6-7/builders/exclusives-gen6/`.

**Take every choice** (`all` and `features/choices.a-0-1-3.*`, built with the post-game draft's script designs
`oras_hoenn` and `oras_fossils` from `block-sources/3ds-gen6-7/builders/postgame/gen67/tools-q7/designs6.py` on the
clean zone scripts): the two Hoenn starters you did not pick (Birch's bag, zone 23, new flags 1095-1097) and both
desert fossils, Root and Claw (zone 35: the script no longer hides the other fossil). One `a/0/1/3` patch carries
the choices and the encounter tables. After the Champion the hideout Master Ball comes back once: the start
scripts of zones 097 and 174 clear its flag 1461 once (new flag 1099).

**Link and GTS trades** do not pass through the five setters (checked on X 1.0 and OR by searching every `.cro` for
an import of each setter's function): no trade module (`DllGts.cro`, `DllRandomTrade.cro`, `DllTradeDemo.cro`,
`DllTradelist.cro`) imports any of them. `DllField.cro` imports four; `DllGift.cro` and `DllEshop.cro` import the first
(X `0x431948`, OR `0x45F980`), so a Mystery Gift Pokemon of a listed species whose card leaves the version at 0 also
gets the other version; the fifth (X `0x440140`) is called only from static code reached through a vtable. The
setters also write the current player as OT and today's date as met date, which a traded Pokemon keeps from its own
trainer, so no trade path can use them.

| File | SHA-1 |
|---|---|
| OR `.code` after `all` (`A51716CC`) | `105676dd88cdb5eb922a55ae98864b6d2caa4ada` |
| AS `.code` after `all` (`48D7897F`) | `9963ab0431697e9a03e39f3067b152bcdeda67a8` |
| OR `a/0/1/3` after `all` (`57993EEB`) | `74047979720ab90b955a077b4247a089f23ecb0a` |
| AS `a/0/1/3` after `all` (`16B24DE3`) | `ae5ebaa09668baea2a9d1288478b7012a5e2e406` |
| baked Omega Ruby Rev 2 image | starts `0b34e39d` |
| baked Alpha Sapphire Rev 2 image | starts `60ffbf5b` |

These rows are `all` at that point; later sections changed `all`. The current default (2026-12-09) baked with
`complete_unnerf.py` from the clean Rev 2 dumps: Omega Ruby `57fd9c4e3b597620fb16ed54a3467f3f89eb7057`, Alpha Sapphire
`da56f21f6ceb34da8aecbc49fad15e5a78132a82`; current `.code` after `all`: the table in the event delivery section.

### Trade with yourself (UNTESTED, 2026-12-08)

Part of `all` (new `romfs_ext/DllField.cro.bps/.ips` and story-text `.bps` files; the `a/0/1/3` rows re-hashed). Talk to an
in-game trader who still offers a trade and answer No: instead of the usual goodbye the trader asks "Want to trade with
yourself instead? / Your Pokémon may evolve as if traded." (one English line appended, in every language, to the zone's own text file (21, 551, 540) of `a/0/7/9` and `a/0/8/0..6`).
Yes runs the normal trade (pick a Pokemon from party or box, trade scene) without the species check (eggs are still
refused). The Pokemon that comes back is your own (same data), and the game's own trade-evolution function then runs on
it: the one GTS and Wonder Trade call (OR `0x46E2B0`, AS `0x46E2A8`), so trade evolutions, held-item evolutions (the item is used up), Everstone
and the Karrablast/Shelmet partner rule all behave as in a real trade. The Pokedex is updated by that function. The
trader's offer is not used up, so self-trade can repeat. A trader whose own trade is already done no longer asks.

* **Scripts** (a/0/1/3, zones 256, 296, 303): in each zone's trade procedure the decline branch asks the new question; Yes sets a
  new script global and jumps to the accept path; the check result 2 (wrong Pokemon) becomes 3 (pass) when it is set;
  `CallFieldTradeDemo` gets the trade index with bit `0x100`; the procedure returns 2 (declined) instead of 1 and skips
  the "traded" flag set, so the NPC's own trade is untouched.
* **Code** (`DllField.cro`, `CallFieldTradeDemo`): every use of the index masks it with `0xFF`, so bit `0x100` only
  reaches three hooks into a 176-byte cave in the code segment's page padding: skip registering the trader's Pokemon
  (handler, record and Pokedex), and, after the game fetches your Pokemon (box) or copies it (party), serialize it into
  the received object (the PokemonParam's own load, which recalculates stats) and call the trade-evolution function.
  Without the bit the code is byte-for-byte the game's, so real in-game trades and link trades are unchanged.
* The script edit needs this set's `DllField.cro` patch: kept without it, the trader does a real trade with no species check.
* Proof: `block-sources/3ds-gen6-7/builders/selftrade-gen6/ut_trade6.py` loads the patched CRO in Unicorn with its
  relocations and `|static|` imports and runs the real `CallFieldTradeDemo` from entry, with the real serializer,
  PokemonParam load and PK6 crypto; 36/36 pass (self/trader x box/party, and clean-CRO trader controls).
* Rebuild over another `a/0/1/3` (for example a merged one): `build6.py <repo> <extracted inputs> oras <out>`; it reads
  the current `all/romfs_ext/a/0/1/3` patch, re-applies the zone edits to its result and writes new patches.

### Event delivery in every Pokemon Center: PCEVENTS (UNTESTED, 2026-12-09)

Part of `all` (local branch `local/20261209-unc-oras`). The game's own Mystery Gift delivery girl (the woman who stands in
a Pokemon Center while a Wonder Card gift waits) now has a gift on every visit: when no gift is waiting, one random event
that this save has not received yet is put into the save's Wonder Card album as if it had just been downloaded, and she
hands it over the usual way (party or box for a Pokemon, the bag for an item; her own "no room" lines apply, nothing is
replaced). One gift per talk: her talk script (global script 66, id 10400) asks the game for a waiting gift each time,
so talking to her again gives the next one. When every event has been received she says she has nothing, and she is
gone on the next visit, as in the retail game. The Pokemon Center start script (16 zones) asks the same question to
decide whether she stands there, so she is present from the first Pokemon Center on.

* **Events**: 467 cards per game (442 Pokemon and eggs, 25 item cards, the Eon Ticket
  card included), taken from PKHeX's own event database (`PKHaX/PKHeX.Core/Resources/legality/mgdb/wc6full.pkl` and
  `wc6.pkl`): every Pokemon or item card that PKHeX lets this version receive (`RestrictVersion` unset or holding this
  version; origin game unset, Omega Ruby or Alpha Sapphire). Language copies of one event (same card id, IDs, ball, item,
  moves, species, form, nature, ability type, shiny type, level, egg) are folded into one, English first. The card bytes
  are the database's, with two edits: the "gift used" bit is cleared, and a card that holds no valid received date gets
  the event's first distribution date (`pcevents-gen6/dates-oras.tsv`, from the UE-1 event research) or 2016-01-01,
  because the game copies the card's date into the Pokemon's met date.
* **Received marks**: the game's own "card received" bits (2048 bits by card id in the Mystery Gift save block). Each
  event uses its real card id; an event whose id is already taken by another event in the list (and the Eon Ticket, id
  2048) uses a spare id that no card in the database has, counted down from 2047. A card you already received for real
  is therefore not offered again.
* **Album**: the card goes to the first free slot; with all 24 slots holding collected cards, slot 24 is reused.
* **Code** (`.code`): a 252-byte cave at `0x579800` (`.text` page padding) that counts the album cards
  (OR `0x4E8BE4`, AS `0x4E8BDC`), checks each one's used bit (`0x45F6F8` /
  `0x45F6F0`), draws from GlobalRand (`0x173598`), and stores the card with the game's own
  set-card function (`0x45F72C` / `0x45F724`). The card table (126976 bytes: the
  cards, then one 16-bit mark id per card) is appended to `.code` at `0x6B6000`, after the LIVE region, so
  `exheader.bin.bps` and `luma/exheader.bin.bps` grow by the same 31 pages (Azahar: `.bss`; Luma:
  data segment). The game uses that much more application memory.
* **Hook** (`DllField.cro`): the first call in the Postman "find a waiting gift" function (file offset
  `0x7EAF4`, the `bl` at `0x7EB0C`, reached from the script natives `_PostmanGetParameter`
  and `_PostmanReceivePresent`) goes through an 8-byte stub at `0xF04A0` (code segment page padding, after the
  self-trade cave) to the `.code` cave, which returns the card count the replaced call returned.
* **Proof** (`block-sources/3ds-gen6-7/builders/pcevents-gen6/ut6.py`, Unicorn, both games, 9 cases each, 0 bad): the
  patched `DllField.cro` is loaded with its relocations and `|static|` imports, and the real "find a waiting gift"
  function runs on an empty save block until the list is used up, with the game's own count, used-bit, set-card, memcpy
  and mark-used code: all 467 cards are delivered exactly once, each equal to its table entry, each mark set; a
  waiting gift is left alone; an exhausted list changes nothing; a full album stays at 24. `complete_unnerf.py --verify`
  applies every patch of both sets to the clean Rev 2 dumps.
* **PKHeX check** (2026-12-09, `pcevents-gen6/wccheck/`: `dump.py <dir>` writes the card tables, then
  `dotnet run -- <dir>/OR.bin 27 270,271,302,336,337,539,692` and `<dir>/AS.bin 26 273,274,303,335,338,538,690`): every
  Pokemon card is turned into a PK6 by PKHeX's own `WC6.ConvertToPKM` for this version, and a second time stamped with
  the other version when the species is one the catch-every setters restamp (event Sableye in Omega Ruby, Mawile in
  Alpha Sapphire and the other listed species, card origin unset). Omega Ruby 442 legal, Alpha Sapphire 433 legal; the
  only flags (10 per game) are the five card-142 eggs, where PKHeX's own converter gives an unhatched egg a met date
  with met location 0. The card bytes of those eggs are unchanged retail bytes and the game fills the egg the retail way;
  a hatched egg gets a real met location and date.
* **Boot smoke test** (2026-12-09, Azahar 2125, `all` baked into a copy of the Omega Ruby Rev 2 dump with
  `complete_unnerf.py`): the grown exheader is accepted, the patched `.code` starts, the language-select module
  (`DllLangSelect.cro`) loads at 4.7 s, and the game ran 135 s with no crash or exception in the log. No save was used,
  so the field, the Pokemon Center and the delivery girl were not reached: in-game pick-up is still UNTESTED.
* **Rebuild**: `python3 pcevents-gen6/extract6.py OR <Omega Ruby .3ds> <inputs>` (and `AS`), then
  `python3 pcevents-gen6/build6.py --inputs <inputs>`: it reads the current `all` patches, removes an earlier PCEVENTS
  layer if there is one, and writes `exefs/code.ips`, `exheader.bin.bps`, `luma/exheader.bin.bps` and
  `romfs_ext/DllField.cro.ips` again (run it after any rebuild of the unified default). `manifest.json` lists every card.

| File (`all`) | Omega Ruby `000400000011C400` | Alpha Sapphire `000400000011C500` |
|---|---|---|
| `exefs/code.ips` | `d190312ad88a68eddebf046e33df15351434d8ae` | `9e3e033c216715038979fe73d2e2cfe419eeb912` |
| `exheader.bin.bps` | `12f133ef81194183684ccfe41b9c7277ce434d03` | `54ea4e8e65c0940e6eab7900e3dbb1124fcd0a49` |
| `luma/exheader.bin.bps` | `a94fbb19af722302ad310b308f38f46f67855b01` | `65ee2393b93f187b855f47e48f1f79640f4673d7` |
| `romfs_ext/DllField.cro.ips` | `5fe965f93c9bb2a34aec591b03df8124e3658772` | `2f920d74931c40487271b5b552be7ee7a242249b` |
| `.code` after `all` | `32c81db19b5e10a49b8d7a0388dd57ecbcf5eb4a` | `52a533ddc72fe27a0f4bb8b97e3945ebbfcb7049` |
| `DllField.cro` after `all` | `9376e8bd12ebf701d0c906fc53a8af4e2af063de` | `ecd6157a293152f284140ccd180a7c102a1b69f3` |
| exheader after `all` (Azahar) | `cde30cfcff57b164f91caa4ebc97e851ff69ac25` | `18d955669c721afe9f1a7204d8b3e0365fd7ae4b` |
| exheader after `all` (Luma) | `e53fffdcacf5dc7d7af68e23d8725552ddaf2d06` | `bcff7c02e2f815b5d23e5a210c22e616e2e5da2d` |
| clean `.code` (Rev 2 dump) | `f0a007360be0e6ea096bb0518cef52c93cf4e165` | `8819d013d63a184d01954eed2f30eea68b9582c5` |
| clean `DllField.cro` | `5331305e3f1247c5533a09d1ad0295f2c16deac5` | `97f6a558bd2ff91d17251503656499c6d352a3bc` |
| clean exheader | `6ee1831e651ce29ffd82f38bc786aac88d69461e` | `d922df51811c7aafd4792518e9e1df51ed101369` |

## Untested post-game draft (2026-12-01)

`postgame-untested/` holds an **UNTESTED DRAFT**, written and built but never played. Azahar mod folders (Un-Nerf plus a post-game code cave): 65 legendaries, statics and gifts recur after the Champion; two variants for the Eon Ticket. Nothing above in this README changes. Read `postgame-untested/README.md` first and keep a backup of your save.

## Unified default (2026-12-08, UNTESTED in play)

The default folders (`all`) now hold one patch per file with everything folded in: Un-Nerf, catch every Pokemon, take every choice (all Hoenn starters, both desert fossils), Master Ball again, trade with yourself, the post-game (variant `all-optin`: `all` plus the opt-in rules, Cosplay Pikachu included), LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS (LIVE), REMATCH (LIVE; the rematch tier is min(won rematches, 5): levels 100, 100, 150, 200, 250, 255, then 255) and type-themed hackmons first-fight teams (level 255) for the Gym Leaders, Elite Four and Champion. Since 2026-12-09 the default also holds PCEVENTS (the event delivery above), layered over the unified files by `pcevents-gen6/build6.py`; the `.code` SHA-1 values in the tables above the PCEVENTS section are from before that layer.

- `exefs/code.ips` is longer than the retail `.code` (the LIVE generator region); it needs `exheader.bin.bps` (Azahar; `luma/exheader.bin.bps` for Luma). The old `.bps`/`.ips` pairs are gone: one patch per file.
- Builder: `block-sources/3ds-gen6-7/builders/unify-gen6/unify6.py` (the unify-gen7 switches: `--postgame`, `--blocks`, `--rematch-mode`, `--facility-mode`, `--rematch-pick`, `--rematch-source`, `--gymteams`, `--gym-level`); checks in `check6.py`, image bake check in `bake6.py`.
- `complete_unnerf.py` now applies `exheader.bin.bps` and a `.code` patch that grows the file (.3ds only).
- The `features/` single patches and the post-game and add-on folders are unchanged.
