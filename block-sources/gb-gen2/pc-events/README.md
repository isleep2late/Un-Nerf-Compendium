# UNC_PCEVENTS: a delivery man in every Pokemon Center (Gold, Silver, Crystal, Crystal 1.1)

Untested on hardware. Proven on the libmgx core only (see "Proofs").

## What the player sees

Every Pokemon Center 1F (22 maps in each game, Indigo Plateau included) has a delivery man (the scientist sprite Elm's aide uses) standing at tile 6,4 (Indigo Plateau 9,10). Talk to him once per visit and he hands over one real event Pokemon, picked at random from the events this save has not received yet:

- "Special delivery! A gift from the POKeMON CENTER in NEW YORK!", then the game's own receive jingle (SFX_CAUGHT_MON, or SFX_GET_EGG for an egg).
- Talk again in the same visit: "That's all I have for this visit. Come again!" Leaving and coming back (any warp into the Center) is a new visit.
- Party full: "...your party is full. Come back!" Nothing is given or recorded; the same choice is made fresh on the next talk.
- Every event received: "You have every gift I carry!"

Nothing existing is moved or removed. Elm's aide still gives the Togepi egg in Violet, the Ecruteak Bill scene still plays, the Goldenrod GS Ball and Indigo rival coord events are untouched (the man stands off every scripted path).

## The events

Built from the UE-1 tables (`events-crystal.tsv`, `events-gold-silver.tsv`, `pkhex-gen2.tsv`) with the section 5 defaults: confirmed rows only, PKHeX-legal rows only, international language, no single-region rows, no Japanese copies. That is every Pokemon Center New York distribution PKHeX knows: 17 Pokemon (Mew, Celebi, the dogs, the birds, the Kanto and Johto final starters, Mewtwo, Lugia, Ho-Oh) and 117 eggs. Crystal 134, Gold/Silver 133: the Celebi is left out of Gold/Silver because PKHeX only accepts it with Crystal met data (EncounterGift2.IsMatchLocation, "Cannot reset the Met data").

Each gift is written the way PKHeX's EncounterGift2 template describes: species, the template's moves with full PP, OT "PCNYa", a random 16-bit ID (the template allows any), level = PKHeX CurrentLevel (40, 50 for the birds, 70 Mewtwo, 5 Mew/Celebi), shiny DVs ($AAAA) where the template is always shiny, random DVs otherwise, no held item. Crystal non-eggs carry met level 5, met location 127 (LANDMARK_EVENT), time of day 0, as PKHeX requires. Eggs carry no met data and 10 egg cycles. Gold/Silver have no met data.

`engine/unc/pc_events.tsv` in each built tree lists slot -> event key -> PKHeX template.

## Save record

18 bytes `wUNCPCEventGiven` (one bit per event slot), carved from the unused pad between the REMATCH bytes and wEventFlags in the saved player data (Crystal: the last 18 of its 100 bytes; Gold/Silver: 18 of the remaining 115). Old saves have zeros there, so an old save starts with nothing received. PKHeX does not read those bytes. Gold/Silver also keep the per-visit flag and a 9-byte scratch copy in that pad (11 bytes); Crystal keeps them in a new WRAMX bank 1 section.

## Build

`gen_pc_events.py <tree> crystal|gold-silver` writes `engine/unc/pc_events.asm` (bank $79, empty in every config), `pc_events.tsv`, adds `DEF UNC_PCEVENTS EQU 1` to includes.asm, the include to main.asm, the WRAM labels, and in every Pokecenter1F map the object, a farsjump stub and a MAPCALLBACK_NEWMAP reset (Indigo Plateau: a farscall in its existing NEWMAP callback). All under `IF DEF(UNC_PCEVENTS)`; with the line commented out the trees build as before. `overlay/` holds the resulting files (full copies) to lay over a tree built from `../crystal` and `../gold-silver`. With `DEF UNC_PCEVENTS` commented out the build is byte-identical to the shipped Un-Nerf L ROMs (sha1 a368aa96 Crystal, 8b5b2302 Crystal 1.1, 3dce1ce0 Gold, 112f6060 Silver).

## Proofs

`proof/`: `pcev.py` (libmgx driver), `prove.py` (main / aide / bill / old / every), `run_all.sh`, `final.sh`, `planted.py` (four planted faults that must make checks FAIL), `legality/` (PKHeX 26.12.02 LegalityAnalysis over the saves, with ParseSettings.InitFromSaveFileData so GB-era events are allowed as on a cartridge save).
