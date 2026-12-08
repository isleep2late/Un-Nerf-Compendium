# Gen 3 UNC take-all choices and trading with yourself (UNTESTED, 2026-12-08)

`choices.py` and `src/` start from `postgame/gen3-choices` and add the Cable Club self-trade (all five games), the Mirage Tower fossils (Emerald), the Celadon EEVEE x5 (FireRed/LeafGreen) and the PC-box path for Birch's bag (Ruby/Sapphire). Comment out a block in `src/<family>.s` and its site in `choices.py` to drop it.

`python3 -I build_unc.py ruby sapphire fr lg emerald --work <scratch> [--write]` applies the current default Un-Nerf patch to the clean dump, checks that no site is already changed, applies the sites, and writes the IPS/BPS (round-tripped) back to the compendium with `--write`. Clean dumps are read from the paths in `choices.py`; nothing else is read or written.

One-of-N choices found and handled:

| Game | Choice | Now |
|---|---|---|
| R/S/E | Birch's bag starters (Treecko/Torchic/Mudkip) | all three |
| E | Johto starters in Birch's lab | all three |
| R/S | Route 111 Root/Claw fossil | both |
| E | Mirage Tower Root/Claw fossil | both, tower falls after the second |
| R/S/E | Rydel's Mach/Acro bike | both kept |
| R/S/E | Capt. Stern's DEEPSEA TOOTH / SCALE for the SCANNER | both |
| FR/LG | Oak's lab starters | all three (rival keeps his) |
| FR/LG | Mt. Moon Dome/Helix fossil | both, both revived at Cinnabar |
| FR/LG | Fighting Dojo Hitmonlee/Hitmonchan | both |
| FR/LG | Celadon EEVEE (one gift, five evolutions) | 5 times |
| all | Cable Club trade with no partner | trade with yourself, trade evolutions happen |
