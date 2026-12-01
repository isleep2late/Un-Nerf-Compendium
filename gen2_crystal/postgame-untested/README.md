# Gen 2 - Pokemon Crystal (1.0 and 1.1): post-game draft
**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

Built from the pret pokecrystal disassembly (the build 4 Un-Nerf tree plus the post-game edits); the build passed
with no warnings. Nothing has been play-tested or run in an emulator.

These patches go **from the clean dump** to Un-Nerf build 4 plus the post-game. Apply them to a clean dump instead of
the patch one folder up, not on top of it.

## What it does after the Champion (EVENT_BEAT_ELITE_FOUR)

- **Items and gifts come back on each map entry** (80 table rows, `source/regen_rows_pokecrystal.tsv`): every
  single-copy TM ball (TM04, 13, 20, 22, 26, 28, 34, 35, 39, 40, 43, 44, 46, 47); every HP Up, Protein, Iron, Carbos,
  Calcium, Rare Candy and PP Up ball and hidden item; the leader TMs and other TM givers; Elm's Master Ball.
- **Statics**: Lugia and Ho-Oh, the Vermilion Snorlax and the Red Gyarados come back.
- **Roaming beasts**: Raikou and Entei are re-created (Lv 40, their start route, new DVs) when caught or defeated,
  once the beasts were released.
- **Falkner** gives TM31 only, without the Elm scene or the assistant's call. **The Route 31 man** gives TM50 once
  per visit without asking for the mail. **Jasmine** gives TM09 Psych Up once per visit. **The Red Gyarados** is a
  plain Lv 30 shiny rematch (no second Red Scale, no Lance).
- **GS Ball repeats**: the Goldenrod Pokemon Center offers the GS Ball to a Champion (nothing is written to the save);
  after the Celebi battle in Ilex Forest the offer comes back, so the whole native chain repeats.
- **Tin Tower 1F Suicune**: after it was fought, it stands on 1F on every entry; talking to it starts a Lv 40 battle.

No save field is added. Per-visit gifts use a temporary flag the game clears on every new map.

## Files

| File | Game | What |
|---|---|---|
| `Crystal_UnNerf_Postgame.ips` | Crystal 1.0 | IPS from the clean dump (68307 bytes) |
| `bps/Crystal_UnNerf_Postgame.bps` | Crystal 1.0 | the same as a BPS (59477 bytes) |
| `Crystal11_UnNerf_Postgame.ips` | Crystal 1.1 | IPS from the clean dump (68306 bytes) |
| `bps/Crystal11_UnNerf_Postgame.bps` | Crystal 1.1 | the same as a BPS (59476 bytes) |
| `source/pokecrystal-postgame.diff` | | full diff against pret (includes the build 4 Un-Nerf changes) |
| `source/src/`, `source/tools/`, `source/build.sh` | | the new engine code, the edit script (`apply_postgame.py`), the table generator, `mkpatch.py` |
| `source/regen_rows_pokecrystal.tsv`, `source/info.json` | | the generated table rows; output sizes and hashes |

## Input (exact), how to apply, output

| Game | Clean input (No-Intro) | Input SHA-1 | Input CRC32 | Output SHA-1 | Output CRC32 |
|---|---|---|---|---|---|
| Crystal 1.0 | `Pokemon - Crystal Version (USA, Europe).gbc` | `f4cd194bdee0d04ca4eac29e09b8e4e9d818c133` | `ee6f5188` | `ceb15261bafe3c340b2488c9b01ef281eac4c452` | `b6366eda` |
| Crystal 1.1 | `Pokemon - Crystal Version (USA, Europe) (Rev 1).gbc` | `f2f52230b536214ef7c9924f483392993e226cfb` | `3358e30a` | `81d09f4b469f8348620c771008715f279923e1bd` | `e81d6f5c` |

Check your dump's SHA-1 first. IPS files do not check the input; BPS files refuse a wrong input. The result must have
the output SHA-1 above.

## Known uncertainties and things not written (from the build report)

- Patch hygiene is not met: the map-script edits shift bytes inside their banks, so about 56k bytes change. The game
  should work, but the patch is much larger than the change.
- Tin Tower Suicune: untested whether the talk/cry/battle works on the still sprite, or whether it blocks a path (it
  sits at 9,9).
- Clearing the Ho-Oh/Lugia fought flags may have side effects (for example Eusine is missing from Tin Tower 1F if the
  player left the roof without a fight).
- The GS Ball repeat: check that Kurt, the one-day wait and the Azalea scene all replay.
- Jasmine needs two talks on a visit where TM23 also came back. The bag-full path for a TM may never happen.
- Snorlax and the Red Gyarados count as statics here; the Gen 1 reading treats non-legendary statics as not
  recurring, so the owner may want them removed.
- Not written: Sudowoodo (the battle swaps a shared sprite), the Rocket Base Electrodes and traps (story scene), a
  second Red Scale (key item, needs a ruling), Mew (no Gen 2 data), Mystery Gift items, buyable or prize TMs, HMs.
