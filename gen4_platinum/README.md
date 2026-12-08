# Platinum

* `Platinum_UnNerf_Full.xdelta` — the full un-nerf build as a whole-ROM delta (rev 0, keyed to the owner's dump).
* `README_fullhackmons_allmodes.md`, `README_6pokemon.md`, `README_arceus_formtype.md` — what the build contains and the pret source patches (`*.patch`) it was built from.
* `bps/` — the same target as a BPS keyed to the No-Intro `Pokemon - Platinum Version (USA).nds` (rev 0, CRC32 `9253921D`), plus an xdelta without secondary compression. Expected dump and target hashes: `bps/SOURCES.md`.

## Untested post-game draft (2026-12-01)

`postgame-untested/` holds an **UNTESTED DRAFT**, written and built but never played. Post-game xdelta patches on top of `Platinum_UnNerf_Full.xdelta` or from the clean rev 0 dump: TMs and items come back, legendaries come back, the deliveryman gives the event items and a Manaphy Egg; a variant keeps the National Dex gate. Nothing above in this README changes. Read `postgame-untested/README.md` first and keep a backup of your save.

## PC events delivery add-on (untested on hardware, 2026-12-07)

`delivery/` holds a BPS that adds the Mystery Gift deliveryman, who hands out real event Pokemon the save has not received. Apply it to this folder's Un-Nerf output. The core proof and hashes are in `delivery/README.md`.
