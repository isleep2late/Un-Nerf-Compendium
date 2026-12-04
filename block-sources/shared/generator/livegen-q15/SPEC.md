# livegen: in-game hackmons team generator (SPEC)

Owner ruling, 2026-12-02 ~16:20 (OWNER-ANSWERS-20261202.md): "the MultiBot logic creates the pokemon on-the-fly and that's how i'd like it to be for all of these games."

So every hackmons team or set is now built inside the game, at battle start, from the game's own random numbers. This covers:

- REMATCH (Gym Leaders, Elite Four, Champions);
- FACILITYHACKMONS (battle facilities);
- the Eternal Battle Reverie (Legends: Arceus);
- the Academy Ace Tournament (Scarlet/Violet).

The baked tables in `../out/` stay as the fallback for when a block is switched to "pool".

The algorithm follows the build-time generator (`../rematch_teams.py`, `../facility_pools.py`), which runs PsyMew's `romhack_team.py` and MultiBot's `teamgen_local.assemble()`. It is cut down to what a small fixed-memory routine can do:

- integer arithmetic only;
- no heap, no recursion;
- every loop bounded by a table count or a small constant;
- deterministic for a seed.

There are three implementations, and all three produce the same bytes for the same seed:

| File | Platform | How equality is proven |
|---|---|---|
| `livegen.c` / `livegen.h` | portable C99 core for GBA, DS, 3DS and Switch | the reference |
| `livegen.asm` | SM83, for the Game Boy games | executed instruction by instruction on the host by `check_sm83.py` (check_livegen.py, 1,000 seeds per Gen 1-2 game) and through the step model `ref_model.py`; never run in a game or emulator |
| `livegen.lua` | Lua 5.3/5.4, for the script-driven Switch games | run against C under stock Lua 5.4 |

All three read the same per-game table blob, `tables/<game>.lgt`, which `gen_tables.py` writes.

## 1. Inputs: the request block (36 bytes, little-endian)

| Off | Size | Field |
|---|---|---|
| 0 | u8 | mode: 0 = team (themed or mixed), 1 = facility single sets |
| 1 | u8 | theme: the game's own type id; `$FF` = mixed |
| 2 | u8 | partner type (game id, `$FF` none). Gen 1 only: the disguise sprite tier and the disguise's second type (Lorelei Water, Bruno Rock, Agatha Poison, Lance Flying) |
| 3 | u8 | team size, 1-6 (facility: the trainer's own slot count) |
| 4 | u8 | flags: bit0 = Gen 1 disguises allowed; bit1 = item clause (no duplicate items, facilities) |
| 5 | u8 | level for the Gen 1 disguise stats (0 = 100) |
| 6 | u8 | count of excluded species (0-6) |
| 7 | u8 | count of excluded items (0-6) |
| 8 | u32 | seed. It is used only when no rng callback is given. A seed of 0 becomes `$6C8E9CF5` |
| 12 | u16[6] | excluded species (game ids): species already in the opponent's party, for facilities that build one member at a time |
| 24 | u16[6] | excluded items (game ids) |

The generation and the game come from the table blob, not from the request.

**Role plan.** The role plan is fixed: MultiBot's PHYS, PHYS, SPEC, SPEC, WALL, GLUE, taken in that order for a team of size n.

**Seed.** If the rng callback is given, it is called exactly once, and its 32-bit result is the seed. Otherwise the seed comes from the request.

## 2. Random numbers

All three implementations use the same random-number rules:

- **Generator:** xorshift32 (`x ^= x << 13; x ^= x >> 17; x ^= x << 5`).
- **Warm-up:** 8 outputs are thrown away first, so that seeds close to each other diverge.
- **`rand_below(n)`:** `((next32() >> 16) * n) >> 16`, with n ≤ 65535.
- **Draw order inside one member:**
  1. the member key (`next32() >> 16`);
  2. the status-slot pick;
  3. the item pick;
  4. the ability pick.
- **Draws between members:** species picks, disguise sprites and custom types. Their order is the code order in §4.
- **Move jitter:** this draws nothing from the generator. It is a stateless hash of (member key, move index): `h = key ^ i; h ^= h<<7; h ^= h>>9; h ^= h<<8` (all 16-bit). Then `j = ((lo ^ hi) * 41) >> 8`, which gives 0..40. The factor is `(236 + j) / 256`, which is ±8 % as in PsyMew's `uniform(0.92, 1.08)`.

## 3. Per-game tables (`gen_tables.py` → `tables/<game>.lgt`, `.h`, `.names.json`)

The tables come from the same data the build-time generator reads:

- `rematch_teams.load_context`: the Showdown snapshot `data/showdown-<dex>.json`, with its availability rules;
- `idtables.py`: the game's own ids, from the decomps and PKHeX;
- `facility_pools.la_context`: Legends: Arceus, from PKHeX `personal_la` and the move shop.

Every id is in the game's own numbering. The C array (`.h`) is the same blob as `const unsigned char lg_table_<game>[]`.

**Header (40 bytes):**

| Off | Field |
|---|---|
| 0 | `"LGT1"` |
| 4 | gen |
| 5 | flags: 1 items, 2 abilities, 4 free ability pick (Gen 4+), 8 natures (Gen 3+), 16 tera (Gen 9), 32 Let's Go AVs, 64 Legends: Arceus, 128 Gen 1 disguises |
| 6 | number of types |
| 7 | IV value: 15 (DV) or 31 |
| 8 | u16 EV value: 65535 stat exp, 255, 252, 200 (AV) or 10 (effort level) |
| 10 | u16 species count |
| 12 | u16 move count |
| 14 | u16 damaging-move count |
| 16-30 | u16 offsets of: species, moves, chart, super-effective masks, type ids, items, abilities, extra |

**Species, 28 bytes each.** Only fully evolved species are listed, sorted by rating (best first).

| Off | Field |
|---|---|
| 0 | u16 game id (Legends: Arceus: national) |
| 2, 3 | type indexes (`$FF` = single type) |
| 4-9 | base hp, atk, def, spa, spd, spe |
| 10 | u16 rating = round(10 × PsyMew `_species_score`) = `bst - 0.6·min(atk,spa) + 0.3·spe + (max(atk,spa) - 90)` |
| 12 | role (0 PHYS, 1 SPEC, 2 WALL, 3 GLUE), with bit 7 set when max(atk,spa) ≥ 70 (PsyMew `MIN_OFFENSE`) |
| 13 | form (Legends: Arceus) |
| 14-19 | natural ability for a physical set and for a special set: u16 id + u8 slot each (`rematch_teams.natural_ability`) |
| 20 | u16[3] the species' own abilities minus PsyMew's `BAD_ABILITIES` (Gen 3 only) |
| 26 | u16 national number |

Gen 3 leaves out species whose abilities are all bad. This is PsyMew's Gen 3 hackmons rule, and it drops Shedinja.

**Roles from base stats:**

- **WALL:** `hp+def+spd > 3·(max(atk,spa)+10)`.
- **GLUE:** otherwise, when `hp+def+spd ≥ 3·(max(atk,spa)-10)`.
- **PHYS / SPEC:** otherwise, PHYS if atk ≥ spa, else SPEC.

**Moves, 6 bytes each:** u16 game id, type index, category (0 physical, 1 special, 2 status), and a rating or class byte.

Damaging moves come first. They are the moves that pass PsyMew's `_move_ok`, which means:

- not in `BAD_MOVES`;
- no charge or recharge;
- no self-KO heal;
- power ≤ 180.

The table keeps the best 6 per (type, category), ranked by rating `mr = round(power × min(acc,100)/100 × 0.85 [WEAKENING] × 0.6 [HP_SCALED] × 1.1 [priority > 0] × 0.7 [priority < 0])`, capped at 255. In Gens 1-3 the category follows the type.

Status moves follow, in PsyMew's `STATUS_FILL` order. Their last byte is a class:

| Class | Kind | Moves |
|---|---|---|
| 1 | physical setup | Swords Dance, Dragon Dance, Bulk Up, Shell Smash, Sharpen, Meditate |
| 2 | special setup | Nasty Plot, Calm Mind, Quiver Dance, Growth, and Gen 1 Amnesia |
| 3 | recovery | Recover, Soft-Boiled, Roost, Slack Off, Moonlight, Morning Sun, Synthesis, Milk Drink, Rest |
| 4 | status | Thunder Wave, Toxic, Will-O-Wisp, Sleep Powder, Spore, Hypnosis, Leech Seed |
| 5 | other | everything else in the list |

**Chart and masks.**

- Chart: `n × n` bytes, `chart[atk·n + def]` = Showdown damageTaken code (0 ×1, 1 ×2, 2 ×½, 3 ×0).
- Super-effective masks: one u32 per attacking type.
- Type ids: `n` bytes mapping each type index to the game's type id.

**Items (Gen 2+, not Let's Go or Legends: Arceus).**

- Layout: u8 head count, u8 tail count, u8 Assault Vest index, pad. Then u16 ids of PsyMew's `GENERAL_ITEMS` that exist in the game: first the head (`GENERAL_ITEMS[:3]`), then the tail.
- Then u16[2] per type, from PsyMew's `TYPE_ITEMS`.

**Abilities (Gen 4+):** u8 physical count, u8 special count, then u16 ids. These are the first 3 entries of PsyMew's `PHYSICAL_ABILITIES` and `SPECIAL_ABILITIES` that exist in the game.

**Extra (Gen 1):** u16 Mewtwo index, u16 Mew index, u8 n, then u16[n] indexes of the rival's retail species, used as Champion disguise sprites.

**Table sizes, in bytes:**

| Game(s) | Size |
|---|---|
| Red / Blue | 3,077 |
| Yellow | 3,075 |
| Gold / Silver / Crystal | 4,990 |
| Ruby / Sapphire / Emerald / FireRed / LeafGreen | 7,160 |
| Diamond / Pearl / Platinum / HeartGold / SoulSilver | 9,044 |
| Black / White / Black 2 / White 2 | 11,474 |
| X / Y / Omega Ruby / Alpha Sapphire | 12,626 |
| Sun / Moon / Ultra Sun / Ultra Moon | 14,214 |
| Let's Go Pikachu / Eevee | 4,134 |
| Sword / Shield | 12,372 |
| Brilliant Diamond / Shining Pearl | 9,200 |
| Scarlet / Violet | 13,280 |
| Legends: Arceus | 5,174 |

`logs/gen_tables.log` has the counts for each game.

## 4. Algorithm

**Pool helpers.** A pool is either "species with type t", "species without type t" or "all". Each pool can drop Mewtwo and Mew.

- `setup_pool` counts the pool and sets *strong* when 12 or more of its species have the strong bit (PsyMew: keep only strong attackers when there are enough).
- The *window* is the first W pool members in rating order, after the strong filter. This replaces PsyMew's top-60 cut plus ±15 % re-sort plus top-30 cut.
- An *eligible* species is in the window, not used in this team, and not excluded by the request. Where a filter applies, it also has the wanted role, and its primary type appears fewer than 2 times.
- `pick` = `rand_below(count)`, which gives the k-th eligible species.

**Themed team** (theme type t, size n):

1. Pool = fully evolved species with type t. Window: 30 (PsyMew `CANDIDATES`).
2. For slot i < n, take role `plan[i]`. If no species of that role is eligible, take the first of PHYS, SPEC, WALL, GLUE that has one; if none has one, stop. Pick among the eligible species of that role. This is MultiBot `assemble()`: role lists shuffled, first unused species.
3. From Gen 2 on, a member is marked `dual_type` when the theme pool has fewer than 6 species and the member has two types.
4. If the team is still short:
   - **Gen 1 with disguises:** for each missing slot j, the base is Mewtwo for even j and Mew for odd j. The sprite is a random unused fully evolved species, taken from the first non-empty tier: the theme type, then the partner type (without the theme), then any (never Mewtwo or Mew). The battle types are the theme plus one other type: the partner if the sprite has it, else the sprite's non-theme type, else the partner. Moves use those types as STAB. Stats come from §5.
   - **Gens 2-9 (off-type fill):** pool = fully evolved species without the theme type. Window: need + 4. STAB types are [theme, own types], so the best theme-type move comes first. The member is marked `off_type`.

**Mixed team** (Champions, the Academy Ace Tournament, per-trainer facilities, the Reverie):

1. Number of real picks:
   - Gen 1 with disguises: `1 + rand_below(2)`, and Mewtwo/Mew are left out of the pool;
   - otherwise: n.
2. Window: 40. Each pick prefers species whose primary type has appeared fewer than 2 times (PsyMew `pick_team`). If no species qualifies, the cap is dropped.
3. **Gen 1 Champion:** the rest are disguises.
   - Sprite: a random unused rival species, or any rival species once all are used.
   - Primary type: random among types no member has as its primary yet.
   - Secondary type: random, different from the primary.
   - Base: Mewtwo, then Mew, alternating.

**Facility single sets** (mode 1). The window is the 300 best-rated species. The size is the trainer's own slot count. Every pick is uniform among eligible species, so the result is species-unique, and request exclusions also count.

**One member** (stats species S, STAB types, battle types):

1. key = `next32() >> 16`.
2. **Status or setup slot by role:**

   | Role | Class tried first | Then |
   |---|---|---|
   | PHYS | 1 (physical setup) | none |
   | SPEC | 2 (special setup) | none |
   | WALL | 3 (recovery) | 4 (status) |
   | GLUE | 4 (status) | 3 (recovery) |

   The pick is `rand_below(min(2, count))` within the class. When a slot is found, 3 attacks are chosen; otherwise 4.
3. **Value of a damaging move:** `v = (mr × stat) >> 1`, where stat is atk for physical moves and spa for special ones. If the move is STAB, `v += v >> 1`. Then `v = (v × (236 + jitter)) >> 8`.
4. **STAB:** for each STAB type, take the highest-v move of that type.
5. **Coverage** (PsyMew's coverage loop, plus the member's weaknesses). For each move not chosen whose type is not used yet:
   - `g = se[type] & ~covered`;
   - `score = v × (4 + popcount(g) + popcount(g & weak))`, where *weak* = the types the member's battle types are weak to (more ×2 than ×½, no immunity).

   Take the best, until the attacks are complete.
6. **Fill** by v if still short. Append the status move. If the table ran short, fill from the status list in order. Moves are never duplicated. Ties keep the first in table order.
7. **Physical or special.** Each chosen attack gets a weight `mr × stat × (3 if STAB else 2)`. Let wp be the best physical weight and ws the best special weight. The member is physical if wp > ws, or if wp = ws and atk ≥ spa.
8. **Item** (PsyMew `choose_item`):
   - Options, in order: the head items, then up to 2 type items for each STAB type that has a chosen attack, then the tail items.
   - An option is dropped when it is a duplicate, when it is Assault Vest on a set with a status move, when it is already held by 2 team members (1 under the item clause), or when the request excludes it.
   - The pick is `rand_below(min(4, count))`.
9. **Ability:**
   - Gen 4+: a free pick, `rand_below(count)` over the first 3 of the physical or special list.
   - Gen 3: a random own (non-bad) ability.
   - Natural ability and slot: the precomputed best for physical or special (Gens 3+).
10. **Nature** (PsyMew `choose_spread`). fast = spe ≥ 70. mixed = `min(wp,ws)·5 ≥ max(wp,ws)·3`.

    | Kind | Fast | Slow |
    |---|---|---|
    | physical | Jolly 13 | Adamant 3 |
    | special | Timid 10 | Modest 15 |
    | mixed, physical | Hasty 11 | Lonely 1 |
    | mixed, special | Naive 14 | Mild 16 |

11. **Tera** (Gen 9; the `facility_pools.tera_for` rule, in integers).
    - A PHYS or SPEC member with fewer than 4 weaknesses gets the type of its best-weight attack.
    - Otherwise, each type t gets a score `2·(weaknesses t resists) + (types t resists) − 3·(types t is weak to) + 1 if t is that attack's type`. The member takes the type of one of its own attacks whose score is within 2 of the best; else the best-scoring type.
12. IV and EV come from the table header.

## 5. Gen 1 disguise stats (computed in-game)

`stat = min(999, ((base + 15)·2 + 63)·level / 100 + (level + 10 for HP, else 5))`. This is pokered `CalcStat` with DV 15 and Stat Exp 65535. The base is Mewtwo's or Mew's base stats.

The stats are written for the request level: HP, Atk, Def, Spe, Spc. The ROM lane passes the battle level, which comes from the REMATCH ladder.

The division by 100 is a 12-step shift-subtract, with no divide instruction, on every target.

## 6. Output: one member = 40 bytes (`livegen.h` LG_M_*)

| Off | Field |
|---|---|
| 0 | u16 species shown (a disguise's sprite species) |
| 2 | u16 species whose stats it has (Mewtwo/Mew for disguises) |
| 4, 5 | type ids (type2 = type1 when single) |
| 6 | u16[4] moves |
| 14 | u16 item (0 none) |
| 16 | u16 hackmons ability |
| 18 | u16 natural ability |
| 20 | u8 natural ability slot (0/1/2, `$FF` none) |
| 21 | nature (`$FF` none) |
| 22 | role |
| 23 | flags: 1 disguise, 2 off_type, 4 dual_type |
| 24 | tera type id (`$FF`) |
| 25 | IV |
| 26 | u16 EV |
| 28 | u16[5] Gen 1 disguise stats |
| 38 | form |
| 39 | 0 |

The function returns the number of members.

## 7. Routes per platform

| Games | Route |
|---|---|
| Red, Blue, Yellow, Gold, Silver, Crystal | `livegen.asm` + blob in one ROMX bank; `farcall LG_Generate` from the REMATCH/facility hook |
| Ruby, Sapphire, Emerald, FireRed, LeafGreen (GBA) | Thumb blob (`build/gba-thumb/livegen.bin`) + blob in free ROM; called from the C hooks the lanes add |
| Diamond, Pearl, Platinum, HeartGold, SoulSilver, Black, White, Black 2, White 2 (DS) | Thumb blob (`build/ds-thumb`) in an overlay or ARM9 free space |
| X, Y, Omega Ruby, Alpha Sapphire, Sun, Moon, Ultra Sun, Ultra Moon (3DS) | ARM blob (`build/3ds-arm`) in a code.bin cave |
| Let's Go Pikachu/Eevee (Switch) | native AArch64 blob from a code hook |
| Sword/Shield (AMX scripting) | **native AArch64 blob** called from a code hook at trainer-party load. AMX is not used: it has no practical place to hold the tables, and a hook already exists for the facility and rematch blocks |
| Brilliant Diamond/Shining Pearl (ev_script) | **native AArch64 blob** from a code hook (Unity IL2CPP). ev_script has no arithmetic beyond small integer work registers |
| Scarlet/Violet (Lua) | **`livegen.lua`** with the table blob loaded as a string, same seed stream (proven equal to C). The AArch64 blob is the alternative if the lane already has a native hook |
| Legends: Arceus (Lua) | **`livegen.lua`**, as for Scarlet/Violet |

## 8. Move-value cache (quant14, LIVEGEN-SPEED)

The cache changes no output; it only stops the same numbers from being computed again.

- **C (`livegen.c`).** At the start of each member, `v` (§4 step 3) is computed once for every damaging move into `u16 vc[200]` (the largest `v` is 52,578). Each coverage round computes the gain `4 + popcount(g) + popcount(g & weak)` once per type (`u8 gain[32]`). A table with more than 200 damaging moves uses the old per-move computation. `-DLG_VCACHE=0` builds the old code. Stack: `build_member` 184 B → 616 B on Thumb.
- **SM83 (`livegen.asm`).** The same two caches plus each damaging move's type (`wLGVal` 192 B, `wLGMvTy` 96 B, `wLGGainT` 24 B, 2 bytes of state; WRAM 458 → 772 B, code 4,376 → 4,574 B). Used when the table has at most 96 damaging moves and 24 types (Gen 1 53/15, Gen 2 78/17); otherwise the old path runs. `-DLG_NO_VCACHE` assembles the old path.
- **Lua (`livegen.lua`)** is unchanged.

## 9. Species-pool membership cache (quant15, Game Boy assembly only)
- `SetupPool` already tests every species against the pool once (`InPool`). It now also stores the answer in `wLGPc[i]`
  ($FF in the pool, 0 not) and sets `wLGPcV` when the table has at most 144 species (Gen 1: 81, Gen 2: 138).
- `InPool` reads `wLGPc[i]` while `wLGPcV` is set; otherwise it runs the old test (theme/not-theme type check, Mewtwo/Mew).
- `wLGPcV` is cleared at the start of every `LG_Generate`, in `Sel` (the only writer of the pool kind, type and no-Mew flag)
  and at the start of `SetupPool`. The disguise tiers call `Sel` without `SetupPool`, so they use the old test.
- Output is unchanged for every input: the cache only stores the old test's result for the same pool.
- WRAM: +145 B (`wLGPc` 144, `wLGPcV` 1), 772 -> 917 B. Code: 4,574 -> 4,633 B. `-DLG_NO_PCACHE` assembles the old `InPool`.
- `livegen.c` has no such cache (its `in_pool` is cheap on ARM); the blobs are unchanged.
