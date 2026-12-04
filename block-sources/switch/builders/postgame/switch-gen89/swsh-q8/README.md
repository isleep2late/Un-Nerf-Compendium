UNTESTED DRAFT (2026-12-02, round 8, lane S2-swsh-rest): Sword / Shield 1.3.1 UNC blocks. Build gate only: every file is built, applied to a copy of its clean source and compared by SHA-1; new code run in unicorn (ExeFS) or the lane's stub AMX interpreter. Nothing has been run on a game or a device.

# Sword / Shield, round 8: Restricted Sparring, the Battle Tower's own team, legendaries back (ROM side)

Work folder only. Nothing committed, pushed or sent to the Un-Nerf Compendium. The round 7 folder `../q7blocks` is not touched (its tools and sources are imported read-only). Base: `../package/b3-20261202`.

## Build

`build_q8.sh <new folder>`: one `BLOCKS+=(X)` line per block, all on by default; comment a line out to leave that block out.

| Block | Source | What it does |
|---|---|---|
| LEVEL255, EVTOTAL | `../caps/recipes` (round 6, unchanged) | levels to 255; EV total past 510 |
| REMATCH | `../q7blocks/src/swsh_blocks.py` (round 7, unchanged) | Champion Cup rematches, level ladder, TM again |
| FACILITY255 (needs LEVEL255) | round 7 tower opponent row + `src/swsh_q8_blocks.py` | Battle Tower opponents 255 (round 7); **new:** Restricted Sparring opponents 255; **new:** the player's own team in the Battle Tower and in Restricted Sparring set to 255 |
| FACILITYHACKMONS | round 7 tower table + `src/swsh_q8_blocks.py` | Battle Tower sets from the hackmons pool (round 7); **new:** Restricted Sparring sets from the hackmons pool |
| RETURNS (new) | `src/swsh_returns.py` | after the Champion: Regirock, Regice, Registeel, Regieleki + Regidrago, Regigigas, Spiritomb and the Galarian birds come back |

The editable tables are at the top of each `src/*.py` file (facility level, flatten mode, pool offset; the RETURNS table, one line per legendary).

## Restricted Sparring (Isle of Armor, Master Dojo)

The Master Dojo's one-type facility: you pick a type, bring your own Pokemon of that type, and fight dojo students. Retail sets every Pokemon on both sides to level 50.
- Opponents: native `SetupKumitePokemon` -> 0xF8F3D0 (Sword) builds each opponent from `bin/appli/kumite/bin/fb_pokemon.bin` (150 sets, drawn from a shuffled pool) and writes the level as a constant (`mov w8,#0x32` at 0xF8F59C). FACILITY255 makes it 255.
- Your team: 0xF8D568 flattens your party with `bin/appli/kumite/bin/regulation/kumite_<type>.bin` (regulation level byte 0x22EB = 50, mode 0x22EC = 4 "every Pokemon set to the level"; CRC-16/ARC over 0..0x22FB at 0x22FC). FACILITY255 calls a small routine first that sets the in-memory level to 255 (mode 4), then the retail flatten; the files are not changed.
- FACILITYHACKMONS: each of the 150 sets is rewritten in place with a hackmons pool set that shares a type with the retail species (so the per-type draw still finds sets): species, form 0, item, nature (10 sets store no nature and keep Hardy), 4 moves, IVs 31. EVs keep the retail two 252 stats (each set has only two EV fields). The file has no ability field.

## Battle Tower, your own team

Native `CallRegisterBattleTowerPokeParty` -> 0xDD8320 -> ... -> the team-registration object, which loads `regulation_preset_core_2.bin` (singles) or `_5.bin` (doubles): level 50, mode 3 (higher levels scaled down), and flattens your party at 0x9015D4. FACILITY255 sends that call through the same routine: level 255, mode 4, so every Pokemon you bring is 255, like the opponents. Link battles use other call sites and are unchanged; the preset files are unchanged.

## RETURNS

Each line is a check added before the zone's own init runs (the retail spawn logic then sees the cleared flag). Nothing is shown or given; the Pokemon is there again to battle, once per visit. Needs `FSYS_GAME_CLEAR`.

| Script | Clears | When |
|---|---|---|
| `init_z_d0801/0802/0803` | FE_CAPTURE_REGIROCK / REGIICE / REGISTEEL | that Regi caught and Regigigas caught |
| `init_z_d0811` (built on the b3 file) | FE_CAPTURE_REDEN + REDRA, pattern and door works | both caught and Regigigas caught (choose again) |
| `init_z_wr03onload` | FE_CAPTURE_REGIGIGASU, FE_CAPTURE_MIKARUGE, EF_R2_FURIIZAA_GET | each one caught |
| `init_z_wr0101` | EF_R2_SANDAA_GET (Galarian Zapdos) | caught |
| `init_z_wr0201` | EF_R2_FAIYAA_GET (Galarian Moltres) | caught |

The Regi caves wait for Regigigas, so Regigigas' own condition (the Regis caught) is never taken away under it. These are the same flags the is2l Switch unlock table clears save-side.

## Outputs

`out-20261202-q8b/` (final; `out-20261202-q8/` is the first run without RETURNS, kept): `all-blocks-recipe/<game>/`, `layers/addons/<game>/<BLOCK>/` + `COMBINED-*` + `addons.json`, `layers/proofs.json`, `layers/source/`, `caps-signatures.json`, test logs, `SHA1SUMS`.

## Open (needs a running game)

See the lane report `results-logs/v104/quant8/S2-swsh-rest.md`.
