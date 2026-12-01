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

## Untested post-game draft (2026-12-01)

`postgame-untested/` holds an **UNTESTED DRAFT**, written and built but never played. Azahar mod folders (Un-Nerf plus a post-game code cave): the wormhole and island legendaries, the Tapus and Zygarde recur, gifts repeat. Nothing above in this README changes. Read `postgame-untested/README.md` first and keep a backup of your save.
