# Form A take-all: REMATCH LIVE + GYMTEAMS for the Japanese-text Aka / Midori / Ao

- `build_takeall.py <switch file> <aka|midori|ao> <in.gb> <out.gb> <workdir>` (env `UNC_GYMTEAMS=1`): wraps
  `../w1live-q15b/gen1/c7tools/formA_rematch.py`; adds the GYMTEAMS table (`shared/gymteams/data/<game>/gym.json`
  through `shared/gymteams/writers/gen1_asm.py`) at $22:6800 (`unc_gymteams.asm`), reached from the ReadTrainer hook
  (`unc_rematch_core.asm` here has the `jp z, UncGymTeamParty` branch). From the 2026-12-08 Midori/Ao lane
  (results-logs/v105/unc-midori-ao), copied here so the Compendium holds it. Midori from its level ROM gives
  5c4eee8d, the Midori default before the delivery man, byte for byte.
- `build_aka.sh <outdir> [<clean Aka>]`: the whole Aka form A chain (see `gen1_rgb_jp/README.md`). Outputs
  base 4231855f, level c831ad9c, take-all b5a4e3e0, delivery man 1921d7e9, default 735d0392.
