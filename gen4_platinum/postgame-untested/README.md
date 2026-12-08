# Gen 4 - Pokemon Platinum (rev 0): post-game draft
**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

Written as field-script changes only (133 script files), assembled with pret pokeplatinum's own script path and
injected into the script archive of the existing Un-Nerf Full ROM. The 989 untouched scripts reassemble
byte-identical to retail, all 133 changed ones assemble, and the xdelta round trip passed. Nothing was played.

**Base:** it stacks on `../Platinum_UnNerf_Full.xdelta` (one folder up; its output is SHA-1
`15f1441de1a3bcffaf35a63e2f4e98a0a13b7416`, checked by the build). The `.from-UnNerfFull.xdelta` files take that
output; the `.from-clean-rev0.xdelta` files take the clean dump and do both in one step.

## What it does after the Champion (FLAG_GAME_COMPLETED 0x964)

From each map's on-entry script:
- **TMs and items come back (82 maps)**: 31 TM balls and 20 TM gifts (the 8 leaders and 12 NPCs re-give through their
  own path), 52 Rare Candy/HP Up/Protein/Iron/Calcium/Zinc/Carbos/PP Up/PP Max balls. Cyrus gives the Master Ball again
  (his battle and speech replay). Seven maps with no script file are cleared from the neighbour you must pass.
- **Legendaries and statics come back**: Uxie, Azelf, Turnback Giratina, Regigigas (the Regis are needed only the
  first time), Heatran, Dialga and Palkia (alternating when you hold both orbs), Regirock/Regice/Registeel, Mesprit and
  Cresselia, the roaming birds (through Oak's own path), Rotom, Darkrai, Shaymin and Arceus.
- **The deliveryman** gives, one per talk, the Member Card, Oak's Letter, Secret Key and Azure Flute (with his own
  lines; a full pocket gets his own "too many" text), sets the event values, and finally a Manaphy Egg (Ranger egg
  location, once, using unused flag 0x6D).
- **National Dex gate**: the default build lets the events open after the Champion alone. The `_NatDexGate` build keeps
  the original National Dex checks.

No new save fields except the Manaphy flag.

## Files

| File | Applies to | What |
|---|---|---|
| `Platinum_UnNerf_Postgame.from-UnNerfFull.xdelta` | Un-Nerf Full output `15f1441d...` | post-game, events open after the Champion (132471 bytes) |
| `Platinum_UnNerf_Postgame.from-clean-rev0.xdelta` | clean rev 0 | Un-Nerf Full + post-game (883674 bytes) |
| `Platinum_UnNerf_Postgame_NatDexGate.from-UnNerfFull.xdelta` | Un-Nerf Full output | post-game, National Dex gate kept |
| `Platinum_UnNerf_Postgame_NatDexGate.from-clean-rev0.xdelta` | clean rev 0 | Un-Nerf Full + post-game, gate kept |
| `source/platinum_postgame_events.patch` | | git diff of the 133 script files against pret pokeplatinum 79f40c44 |
| `source/tools/`, `source/build.sh`, `source/queue-job.sh` | | `apply_postgame.py` (makes every edit from a pristine tree), `deliveryman_postgame.inc`, the script assembler, NARC tools, ROM injector |
| `source/pt_regen_table.tsv`, `source/apply-report.txt` | | the regeneration table named in the build report (the staged `apply_postgame.py` does not read it by that name), every edit per map |

## Input (exact), how to apply, output

| | name | SHA-1 | CRC32 |
|---|---|---|---|
| clean input | `Pokemon - Platinum Version (USA).nds` (rev 0) | `ce81046eda7d232513069519cb2085349896dec7` | `9253921D` |
| Un-Nerf Full (base for `.from-UnNerfFull`) | output of `../Platinum_UnNerf_Full.xdelta` | `15f1441de1a3bcffaf35a63e2f4e98a0a13b7416` | `C2BC6CA2` |
| output, default | Un-Nerf + post-game | `3c0c7a5f01de4623f63be57e39e47560a6025121` | `68cd29bb` |
| output, NatDexGate | Un-Nerf + post-game, gate kept | `4a48dd368b8f490523a0994c23a37004072d449c` | `d05bd1e1` |

```
xdelta3 -d -s "Pokemon - Platinum Version (USA).nds" Platinum_UnNerf_Postgame.from-clean-rev0.xdelta out.nds
```

Rev 1 is not supported.

## q4c source (HK-10)

`q4c/source/` is the source of the files in `q4c/` (Un-Nerf Full q4c with all three starters, post-game q4). It
holds the Route 201 fix: `tools/all_starters.py` writes the all-starters on-entry check with the saved variable
`VAR_MAP_LOCAL_0x00`, repairs a tree that still has the old `VAR_0x8004` lines, and refuses any variable from 0x8000
up in the Route 201 on-entry chain (that variable froze the game one step onto Route 201).

Rebuild: check out pret pokeplatinum `79f40c44`, then `python3 -I q4c/source/tools/apply_postgame.py <tree>
source/pt_regen_table.tsv <report>`, `python3 -I q4c/source/tools/all_starters.py <tree>`, `python3 -I
q4c/source/tools/legends_q4.py <tree>`; the tree diff is then `q4c/source/platinum_postgame_events.patch`. Build with
`q4c/source/build-q4.sh` (`Q=<tag> BASE=<Un-Nerf Full q4c ROM> BASE_SHA=59745357b52e47a0dc52deb22ed7e4bff3450510
VARIANT=relaxed|natdex`). This gives `092e2aff0d7ba034ec65e4f96061a1afb8e686d7` (default) and
`f082a8f2b1cc2c86a7eaf652c0b8a5568c01f605` (NatDexGate), the outputs of the `q4c/` patches. `source/` above is the
older q1 post-game source and has no starters script.

## Known uncertainties and things not written (from the build report)

- The on-entry script probably also runs on Continue, which would bring a ball back after a reload; untested.
- The neighbour-clear for the seven script-less maps depends on load order (most important for Routes 223 and 220).
- Galactic HQ 4F may not be reachable after the story; then the Master Ball repeat is dead code.
- The Darkrai repeat assumes the Canalave ferry to Newmoon after the first event; the battle ends with the "voice
  from somewhere" text.
- Re-arming roamers after a capture reuses the slot; the path is the Hall of Fame one, unverified for "captured".
- The Dialga/Palkia alternation logic is untested. Oak's Letter may be given again (harmless).
- Flag 0x6D: confirm no code uses it. The 12 NPC TM givers were not each read for side effects.
- Not written: the pret Un-Nerf C patches no longer apply to pret HEAD (files renamed), and no full pret ROM rebuild
  was done (toolchain absent); this build patches the existing Un-Nerf ROM instead. Gift Pokemon, Distortion World
  Giratina, Spiritomb/Drifloon (already repeat), HMs, Pal Park-only Mew/Celebi/Jirachi/Deoxys.
