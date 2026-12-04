UNTESTED DRAFT: host-checked only (never run in a game or emulator).

# rematch/livegen-q15

livegen-q14 (the move-value cache) plus a species-pool membership cache in the Game Boy assembly (quant15 L1). It is a copy of
`rematch/livegen-q14/`, which is unchanged. Same algorithm, same tables, same output for every seed; SPEC.md §9 describes the cache.

- `livegen.asm`: the pool cache (switch off with `-DLG_NO_PCACHE`; `-DLG_NO_VCACHE` still switches off the move-value cache).
- `livegen.c`, `livegen.lua`, `ref_model.py`: unchanged from q14; the GBA, DS, 3DS and Switch blobs in `build/` are byte-identical to q14's.
- `build/`: blobs from `build.sh`; `logs/build_sizes.txt` has their sizes (SM83: 4,633 B ROMX, 917 B WRAM).
- `logs/q15/check_build_equal.txt`: `check_livegen.py --parts build,equal` on this copy (failures=0).
- `logs/q15/asm_nopcache_equal.txt`: the asm with and without the pool cache against `lgrun` (240 cases each, 0 mismatches).
- Report: `results-logs/v104/quant15/L1-livegen-gb.md`.
