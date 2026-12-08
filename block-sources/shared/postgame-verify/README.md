# Post-game verification tools

Test harnesses used for the Gen 1-3 take-all post-game checks (2026-12-08). They are not part of any patch. Paths inside them point at the take-all work folder on the build PC; edit the constants at the top to run elsewhere.

| Tool | Checks | Emulator |
|---|---|---|
| gen1/g1regen.py | every row of the post-game regen tables (items, TMs, Giovanni TM27, Master Ball, legendaries, Snorlax, Power Plant) is cleared on map entry after the Hall of Fame and never before | PyBoy |
| gen1/parcel.py | Oak's Parcel from an in-game save made before the parcel: save, reload, fetch the parcel, deliver it, get the Pokedex, walk away | PyBoy |
| gen1/g1check.py | truck Mew, Route 1 side grass, dock, parcel and delivery | PyBoy |
| gen2/g2verify.py, g2all.sh | every regen row, roamers, Falkner, Jasmine and Route 31 TMs | mGBA (libmgx) |
| gen3/g3regen.py | which event flags come back after the Champion and not before | mGBA (libmgx) |
| gen3/g3eon.py | Ruby/Sapphire Hall of Fame Eon Ticket: given once, not repeated, full key pocket retried at the next Hall of Fame, ticket in the PC counts | mGBA (libmgx) |

Usage: `g1regen.py GAME KIND [ROM] [STATE_OR_SAV]`, `parcel.py GAME KIND`, `g3regen.py GAME ROM OUT.json`, `g3eon.py GAME ROM OUT.json`, `g2verify.py ROM SYM TREE WORK LABEL`.
