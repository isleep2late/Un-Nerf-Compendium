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
`6fa2df43448330249848d23a0398eb869411fecb`, Ultra Moon `05481090ffcaf2b9885a3131f8bbccdbfaf2602e`; `.code` after `all`: Ultra Sun
`849a0190918b57b7f7486bc6947698db8b0ebdcd`, Ultra Moon `98fd7489263f21b57d8c516810e6b7ffbf09341c`, 1.2 Ultra Sun
`4091938148c5f1efab40271b39697ae599a65160`, 1.2 Ultra Moon `fc830c7e8f759abe3f3fd293cac0ed03848133b0`).

Not covered: Ultra Wormhole, Ultra Beasts and other statics, Island Scan, the Supernova/Penumbra hacks (their own
encounter files).

## Untested post-game draft (2026-12-01)

`postgame-untested/` holds an **UNTESTED DRAFT**, written and built but never played. Azahar mod folders (Un-Nerf plus a post-game code cave): the wormhole and island legendaries, the Tapus and Zygarde recur, gifts repeat. Nothing above in this README changes. Read `postgame-untested/README.md` first and keep a backup of your save.
