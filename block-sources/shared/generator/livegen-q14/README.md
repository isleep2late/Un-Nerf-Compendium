UNTESTED DRAFT: host-checked only (never run in a game or emulator).

# rematch/livegen-q14

The on-the-fly team generator with the move-value cache (quant14 LIVEGEN-SPEED). It is a copy of `rematch/livegen/`, which is
unchanged. Same algorithm, same tables, same output for every seed; SPEC.md §8 describes the cache.

- `livegen.c` / `livegen.asm`: the cached generator (switch off with `-DLG_VCACHE=0` / `-DLG_NO_VCACHE`).
- `build/`: blobs from `build.sh`; `logs/build_sizes.txt` has their sizes.
- `logs/check_livegen.all.txt`: the full checker (build, legal, equal, fuzz), rerun on this copy.
- Report: `results-logs/v104/quant14/R5-rom-livegen.md`.
