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

## Untested post-game draft (2026-12-01)

`postgame-untested/` holds an **UNTESTED DRAFT**, written and built but never played. Azahar mod folders (Un-Nerf plus a post-game code cave): 65 legendaries, statics and gifts recur after the Champion; two variants for the Eon Ticket. Nothing above in this README changes. Read `postgame-untested/README.md` first and keep a backup of your save.
