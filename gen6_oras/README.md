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

## Untested post-game draft (2026-12-01)

`postgame-untested/` holds an **UNTESTED DRAFT**, written and built but never played. Azahar mod folders (Un-Nerf plus a post-game code cave): 65 legendaries, statics and gifts recur after the Champion; two variants for the Eon Ticket. Nothing above in this README changes. Read `postgame-untested/README.md` first and keep a backup of your save.
