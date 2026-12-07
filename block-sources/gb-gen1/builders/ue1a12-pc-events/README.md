# PC_EVENTS builder and proof (Gen 1 International)

- `apply.py <tree> rb|yellow`: adds the delivery man to the 11 Pokemon Centers of a pokered or pokeyellow tree (with the Un-Nerf overlay already on it), writes the event table and the engine file, and adds the INCLUDE.
- `gen_table.py [yellow]`: the event table (UE-1 rows red-blue-yellow-0012 to 0030 and 0035 to 0046, International, `counts_as_confirmed = yes`, `pkhex_legal = yes`, not the 3DS Virtual Console Mew). Bit i of the record is row i of this table.
- `unc_pc_events.asm`: the routine.
- `make_plants.py <dir>`: six broken copies of the routine (no record, no full-party check, no OT, record in unsaved RAM, no fixed DVs, no stat recalculation) that the proof must fail.
- `proof/`: the libmgx harness. `proof_main.py <rom> <sym> <sav> <out> red|blue|yellow` loads an old save, flies to each Center, talks to the delivery man until the party is full, checks every gift against its template, checks the full party waits, saves in game, reloads, keeps going (writing the party count back to 1 when full, standing in for a PC deposit) until every event is given, and checks that nothing is repeated and the last talk gives nothing.
- `legality/`: PKHeX LegalityAnalysis of each gift's party bytes, with ParseSettings from the saved file.
