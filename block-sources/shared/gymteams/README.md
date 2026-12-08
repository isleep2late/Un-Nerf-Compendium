# gymteams: build-time Hackmons teams for Gym Leaders, Elite Four and Champion (UNC defaults)

Owner: "the gym leaders all auto-generating hackmons-based teams based on typing based on MultiBot's algorithm".

Teams are generated once, at build time, from a fixed seed. Nothing is rolled in the game. UNTESTED in play: the writers were checked by parsing the trainer data back, and one game per family was booted to the title screen (see the REPORT of the lane).

## Generator

`gymteams.py` is a thin wrapper over `../generator/rematch_teams.py` (the REMATCH generator: PsyMew's species ranking and set builder with MultiBot `teamgen_local` role plan 2 PHYS / 2 SPEC / WALL / GLUE, type-themed pools, fully evolved, any move or item that exists in the game's dex, Gen 1 short types filled with Mewtwo/Mew). It needs the generator's working copy with `psymew_copy/`, `multibot_copy/` and `data/showdown-*.json`, which are not committed (see `../../LEFT-OUT.tsv`); `--generator` points at it, default `/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch`.

```
python3 gymteams.py --all                       # every UNC game plus aka, midori, ao, pikachujp
python3 gymteams.py --game crystal --seed is2l-gymteams-v1 --out data
```

Each team has its own RNG, seeded `"<seed>|<roster game>|<leader key>|<i>"`: i = 0 is the first-fight team, i = 1..6 are the REMATCH ladder tiers. The same seed gives the same bytes. The Japanese games reuse their English roster game (aka = red, midori and ao = blue, pikachujp = yellow), so they get the same teams.

## Data (`data/<game>/`)

| File | Schema | Content |
|---|---|---|
| `gym.json` | `is2l-unc-gym-teams/1` | one team of six per leader (`leaders[].team`), every Gym Leader, Elite Four member and Champion of the roster (Gen 7: trial captains, kahunas, Elite Four, Champion) |
| `ladder.json` | `is2l-unc-rematch-teams/1` | six teams per leader; `teams[k-1]` is REMATCH tier k at level 100, 100, 150, 200, 250, 255; tier 7 and later reuse `teams[5]` at 255 |
| `README.md` | | the teams as tables |

Members carry species, moves, item, ability, nature, IVs/EVs (or DVs/Stat Exp) as in `../generator/DESIGN.md` section 2.

## Writers (first-fight teams into a built default)

`apply.py <game> <built default ROM> <out ROM> [--level N]` runs the game's writer on `data/<game>/gym.json`, writes the ROM and parses the trainer data back (exit 1 when any leader does not read back as written). Writers find their tables by structure, not by fixed offsets.

| Writer | Games | Trainer data | What is written | Limits |
|---|---|---|---|---|
| `writers/gen1.py` | red, blue, yellow, aka, midori, ao, pikachujp | `TrainerDataPointers` and party lists in bank $0E | each leader class's party list is copied to the free tail of bank $0E with the leader's party replaced by `$FF, level, species x6, 0`; Giovanni replaces party 3 (gym), the Champion (RIVAL3) all three | species and level only: Gen 1 trainer parties have no moves, items or DVs, so members use their level-up moves; Red/Blue `LoneMoves`/`TeamMoves` and Yellow's special-move table still put their retail move into the listed slot; Mewtwo/Mew fill slots are written as the real Mewtwo/Mew (the disguise needs the REMATCH hook code). The Japanese originals (Midori, Ao, Pikachu) have no free space left in bank $0E: the writer stops |
| `writers/gen2.py` | gold, silver, crystal | `TrainerGroups` in bank $0E | the leader's class group is copied to the free tail of bank $0E with its first party replaced by a type-3 party (level, species, item, 4 moves) | level 1-254 (a level byte of 255 is the party terminator); DVs come from the class table; no Stat Exp |
| `writers/gen3.py` | ruby, sapphire, emerald, firered, leafgreen | `gTrainers` (40-byte entries) | flags 3 (item + custom moves), size 6, party of 16-byte members written at the top of the ROM's trailing 0xFF space, pointer repointed; FRLG Champion: all three starter variants | IV 255 (= 31 in every stat); no EVs, nature or ability in Gen 3 trainer data (ability and nature come from the personality the game derives) |
| `writers/gen5.py` | black, white, black2, white2 | trdata/trpoke NARCs (`a/0/9/2`,`a/0/9/3` BW; `a/0/9/1`,`a/0/9/2` B2W2) | every trainer id with the leader's name and class (first fight and the Elite Four's post-game entries): flags 3, six 18-byte members, ROM file table updated with the builders' `gen5_postgame.Rom` (`--builders`, default `unc-gbjp/work/postgame/gen5/bcaps`) | IV 255; ability is a slot (`ability_natural.slot`), not the hackmons ability; no EVs or nature in the format |

Switch writers are builder blocks, not `apply.py` writers: `GYMTEAMS` in `switch/builders/postgame/switch-gen89/unify-bdsp-lgpe/bdsp-u` (BDSP `TrainerTable` rows LEADER1-8_01, BIGFOUR1-4_01, CHAMPION_01) and `lgpe-u` (Let's Go `trainer_poke_<id>.bin` and party count of trainer ids 5, 9, 15, 18, 35-38, 41-46). Both write species, level (255 with LEVEL255, else 100), nature, ability (BDSP), moves, item, IVs and EVs/AVs as listed, and are read back by each builder's `tools/verify_u.py`.

Not written (data only): Gen 4 (no Gen 4 ROM in the default set yet; the trdata/trpoke layout is the Gen 5 one with 16-byte members), Gens 6-9 (GARC or Switch trainer tables; the 3DS and Switch lanes' builders own those formats).

## REMATCH ladder

`ladder.json` has the REMATCH schema, so each family's REMATCH builder reads it in place of `rematch/out/<game>.json`:

- Gen 1 `mk_rematch_data.py <ladder.json> <out.inc>`; Gen 2 `gen_tables.py` (its `OUT` folder must hold `<game>.json`: copy `ladder.json` there); Gen 3 `q7.py` (`REMATCH_TEAMS = 6`); Gen 5 `blocks_gen5.py` and Gen 6-7 `post67.py`/`rematch7.py` (`N_TEAMS`/`REMATCH_TEAMS = 6`).
- With no code change the builders still draw `Random(6)` among the six tier teams. To make the tier pick the team, the builders' pick becomes `team = min(won rematches, 5)` instead of `rand() % N`.
