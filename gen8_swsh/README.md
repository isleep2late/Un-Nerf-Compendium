# Gen 8 — Pokémon Sword / Shield (Switch)

LayeredFS code mods for Sword/Shield, delivered as IPSwitch `.pchtxt` files (no patcher needed —
the emulator/CFW applies them at load). Built and **confirmed working on Eden v0.2.0, game v1.3.1** (the earlier exefs parts;
the parts marked UNTESTED below, the unified default included, were not run).

> You supply your own legally-dumped game. Nothing copyrighted is distributed — only tiny patch text.

Title IDs: **Sword `0100ABF008968000`**, **Shield `01008DB008C2C000`**.

## Game update 1.3.2 (UNTESTED in game)

Everything below was made for game update 1.3.1. The same set now also exists for update **1.3.2**, in separate folders, so 1.3.1 keeps working as before. Use the folder that matches the update you have.

| Game | 1.3.1 build id | 1.3.2 build id |
|---|---|---|
| Sword `0100ABF008968000` | `4628A512B1D93D37EB7984406770F38F9291C09C` | `A3B75BCD3311385AEED67FBEEB79CBB7BF02F471` |
| Shield `01008DB008C2C000` | `DBDDD13845ACD2BD3FEA87F717ED7FA86C34178B` | `A16802625E7826BF83B6F9708E475B912A9AB7DF` |

- `unified-1.3.2/<title id>/`: the whole unified default for 1.3.2. Same sections and same rules as `unified/` (below). It has its own `exefs/subsdk9`, rebuilt for 1.3.2; the 1.3.1 module does not work on 1.3.2. The `romfs/` files are the same as in `unified/`, because none of the patched 1.3.1 RomFS files changed in 1.3.2 (all 82 source files have the same SHA-1). The is2l app uses `switch-recipes/unify-20261218/is2l-<game>-1.3.2-unify-20261218.recipe.zip`.
- `pcevents-1.3.2/<title id>/exefs/`: the PC deliveries for 1.3.2 (`pcevents.pchtxt` and its `subsdk9`).
- `<title id>/<part>/exefs/<name>-1.3.2.pchtxt`: the single parts (FormePersist, NoTowerClause, DynamaxCandyAll, CatchEvery). Each file only patches the build id in its first line, so the 1.3.1 and 1.3.2 files can sit in the same folder. CatchEvery also has `<1.3.2 build id>.ips` for Atmosphere.
- Not ported: the older add-on layers in `addons/sword-1-3-1` and `addons/shield-1-3-1`. The unified default already has those blocks.

How it was ported: every code row was found again in the 1.3.2 `main` by its surrounding instructions. The original 1.3.1 bytes were checked at the new place before patching, and every branch and address in the patch bytes was pointed at its new target. In 1.3.2 the code section is 0xE0 bytes longer, so the free space at its end is smaller (208 bytes in Sword, 64 in Shield). The extra code had to go elsewhere. The LIVE core routine is in an unused 112-byte function (`0x97A440`, the same one Shield 1.3.1 used). The other extra code is in the free space at the end of the code section, or split over the small zero gaps between functions and joined by branches. In Shield, that means `Level255` has 31 pieces. No branch or address in the game points into any of these gaps. The RomFS sources were checked by hash.

What was checked, on a PC only:
- For every row, the original bytes were checked at the new place.
- The rebuilt `subsdk9` comes from the same builder. That builder gives the shipped 1.3.1 modules byte for byte. Its LiveCore, PcEvents and hook rows are the same as the ported ones.
- The 1.3.1 and 1.3.2 patched code were run side by side in Unicorn, with the same inputs, and gave the same results: the level 255 experience curve (2,424 cases), the FACILITY255 routine, `SetCassetteVersion` from CatchEvery (9,000 cases, with the same species flipped), and the LIVE core path with no module loaded, for every hook.

It was not run in Eden or on a Switch. Shield 1.3.2 was ported the same way as Sword.

## Unified default: one patch set per game (`unified/`, UNTESTED in game)

`unified/<title id>/` is the whole default in one LayeredFS set (game 1.3.1). Each feature is still its own part, so it can be switched off.

- `exefs/is2l-unc.pchtxt`: one IPSwitch file. It has one `@enabled` section per feature: `Forme`, `NoClause`, `DynaCandy`, `CatchEvery`, `Level255`, `EvTotal`, `Fac255`, `LiveCore`, `FacHackmon`, `RematchHk`, `RematchIds`, `PcEvents`. To turn a feature off, change its `@enabled` to `@disabled`. `Fac255` needs `Level255`. `FacHackmon`, both `Rematch` sections and `PcEvents` need `LiveCore` and `exefs/subsdk9`.
- `exefs/subsdk9`: the is2l LIVE module. It builds the Hackmons teams and sets in the game at battle start, and the Mystery Gift Pokémon at the PC. Put it next to the pchtxt.
- `ips/<build id>.ips`: the same code rows as one IPS32, for Atmosphere (`atmosphere/exefs_patches/<name>/`). Use either the pchtxt or the IPS, not both.
- `romfs/...`: `.bps` = apply it to your own clean file at that path. Files without `.bps` are new trainer files, used as they are. The is2l app does this for you from `switch-recipes/unify-20261209/is2l-<game>-1.3.1-unify-20261209.recipe.zip`.
- `MANIFEST.json`: for every file, its blocks, kind and SHA-1/SHA-256, with the clean and patched `main` SHA-1.

What is in it:
- The parts above: FormePersist, NoTowerClause, DynamaxCandyAll, Catch every (code and `data_table.gfpak`) and the Diglett reward extra.
- The b3-20261202 take-every-choice package. That is Mum's other starters, Honey's other Kanto starter, a second Kubfu, the other steed, the Calyrex and Zacian/Zamazenta re-battles, the Regi re-arm and Eternatus at the Tower Summit (10 romfs files).
- RETURNS. After the Champion, the Regis, Regigigas, Spiritomb and the Galarian birds come back. `init_z_d0811` is the RETURNS build of b3's file: it holds both, and only the call cell 0x150 differs.
- LEVEL255 and EVTOTAL (the 510 limit lifted).
- FACILITY255: Battle Tower and Restricted Sparring at level 255, for both sides.
- FACILITYHACKMONS in its LIVE form, for the Battle Tower and Restricted Sparring.
- REMATCH, LIVE. For Champion Cup rematches, the team is `min(won, 5)` for each leader, at levels 100/100/150/200/250/255. After that it stays at 255. Trainer ids are `437 + 40 * leader + round`, in the LIVE module's leader order. The level comes from `block-sources/shared/gymteams/data/<game>/ladder.json`, and the LIVE module rebuilds the team, type-themed, at battle start. The TM prize and the per-leader counters (capped at 6) are the same as before.
- PCEVENTS: Mystery Gift deliveries at the Pokémon Center PC, and RECURGIFTS: Type: Null and Cosmog again. Both are described below.
- GYMTEAMS. First-fight teams are MultiBot type-themed Hackmons teams from `gymteams/data/<game>/gym.json`. There are 6 Pokemon at level 255 on each first-fight trainer: the gym battles (Milo 32, Nessa 36, Kabu 37, Bea 77 or Allister 78, Opal 108, Gordie 135 or Melony 136, Piers 107, Raihan 144) and the first Champion Cup (Marnie 268, Bede 269, Hop 252-257, Leon 249-251).

Not folded in: the `_2` Champion Cup, dream-match and Opal quiz trainer ids keep their retail teams, and the Dynamax unlock stays a separate script.

Built by `block-sources/switch/builders/postgame/switch-gen89/swsh-unify/build.sh` (one `BLOCKS+=` line per feature; comment one out to leave it out) and proven by `verify.py` there. `swsh_dynamax_unlock.py` stays a separate, optional script.

## Available

### 1. Battle-only forme PERSISTENCE  (`FormePersist`)
Makes **Crowned Zacian**, **Crowned Zamazenta**, and **Eternamax Eternatus** (set via PKHeX)
**persist through save + reload, with no held item required**, and display correctly on the team menu.
The Gen-8 analogue of the Gen-6/7 Mega/Primal persistence patches.

**How it works:** the game's `IsBattleOnlyForme()` detector is forced to return 0, so none of the three
"reset battle forme to base" code paths ever fire on the stored forme.

### 2. Battle Tower clause removal  (`NoTowerClause`)  ✅ confirmed working
Removes the Battle Tower **Species Clause** (no two of the same Pokémon) **and Item Clause**
(no two of the same held item). SwSh's Tower has **no banned-species list** — these two duplicate
checks are the entirety of the restriction — so this lifts it completely. Every other legality check
(eggs, etc.) is left intact.

**How it works:** the per-frame team-legality routine builds a duplicate-species flag and a
duplicate-item flag for each party slot by looping `species_get`/`item_get` and comparing against the
rest of the team. The patch forces both duplicate flags to always store 0 (and short-circuits the
compare chains), so no slot is ever marked a duplicate.

## Catch every Pokemon (`CatchEvery` + `catch_every/`, take-all, UNTESTED in game)

Both parts are needed.

- **RomFS** `catch_every/data_table.gfpak.bps`: apply to your own clean 1.3.1
  `romfs/bin/archive/field/resident/data_table.gfpak` (the same file in both games; SHA-1 5efd7dcf...,
  result 472f99c7...) and put the result at that path in a LayeredFS `romfs/` folder for each game. In
  the four wild tables (`encount_k`/`encount_t` hidden, `encount_symbol_k`/`encount_symbol_t` overworld),
  each game gets the other version's wild-only species on the same zone and weather, in a slot whose
  species is a duplicate there or still found elsewhere (459 slots); the slot keeps its own level range,
  which lies inside the other version's range for that zone and weather.
- **ExeFS** `<title>/CatchEvery/exefs/` (`catchevery.pchtxt`, or the `<build id>.ips` for Atmosphere):
  `CoreParam::SetCassetteVersion` (0x778A70, the setter behind every "set from capture / egg / ..."
  routine) first reads the species and, when the incoming version is this game and the species is one
  only the other game has (Sword gives Shield origin to 15 species, Shield gives Sword origin to 17;
  a table of 900 u32 form masks at 0x24DA170 in the rodata page padding, indexed by species and
  tested with the form from `GetFormNo` 0x7783C0), passes the other version. The code sits in the
  wrapper's own padding and sixteen 8-byte padding gaps of the neighbouring wrappers (0x778A88 to
  0x7793C8), chained by branches, because the .text page padding is full once the LEVEL255, FACILITY255
  and FACILITYHACKMONS add-ons are in; none of their rows overlap.
- Forms: Meowstic is placed (female in Sword, male in Shield, levels 36-40 and 40-45 only, the ranges
  PKHeX knows) and flips by form. Galarian Darmanitan and the Alcremie forms of the other version are
  in the mask too, but have no wild slot in either game (raid or gift only), so nothing places them.
- Left out: Throh and Sawk. Each game has the other one as an in-game trade; skipping a Pokemon that
  already carries a trade OT or met location was not proven (the order in which the trade path sets
  OT, met data and version was not traced), so they are neither placed nor flipped. Species the Max
  Lair already gives both games are not moved either.

Proof (host only): the patched setter run in Unicorn from a real call site for species 0-899, forms 0-9 and three
incoming versions: only the listed species flip, only when the incoming version is the game's own; the
retail code never flips. PKHeX: 56 of 56 placed species/form/level ranges are legal with the other version as
origin, and all 56 are illegal with the host version (negative control).

## Isle of Armor Diglett reward: the other Alola starters (`take_choices/`, part of the default, UNTESTED in game)

`take_choices/rigel1_sub_event_011.amx.bps`: apply to your own clean 1.3.1
`romfs/bin/script/amx/rigel1_sub_event_011.amx` (the same file in Sword and Shield) and put the result at
that path in the LayeredFS `romfs/` folder, next to `catch_every/`'s data_table.gfpak.

The Diglett man's reward gives one of Rowlet, Litten or Popplio, picked by your Galar starter. Optional
and quiet: once that reward is given (reward stage 9 or more), talking to him again runs his normal talk
first, then asks with his own line "I'd like to give this Pokemon to you!" and, on Yes, gives one of the
two you did not get (the game's own gift entries, through the same give routine as the b3 offers, with the
game's "Boxes are full" line when party and Boxes are full). One per talk, until you have all three. "No"
gives nothing and he asks again next time. Taken markers: `FE_R1_GYMLEADERS_FIRST_BEET`, `_HOP`, `_KABU`
(Rowlet, Litten, Popplio), flags no script and no code reads.

Compatible with the b3 package: b3 does not replace this file, and none of the b3 files
(`init_z_d0811`, `rigel01_main_event_0080`, `rigel1_sub_event_006`, `rigel1_sub_event_023`, `z_d0102`,
`z_d0602`, `z_d0701`, `z_t0101_i0101`, `event_encount_data.bin`, `placement.gfpak`) is touched; its markers
are not ones b3 uses. Built with b3's own tools (`block-sources/switch/builders/postgame/switch-gen89/swsh-mod/tools/p_diglett.py`).

Proof (host only): b3's verify (decomp disassembler: only the one talk-case CALL cell changed, data
section unchanged, every native resolves) and `tools/test_choices.py` (b3's stub interpreter): no offer
before the reward; for each Galar starter three talks give exactly the two missing Alola starters, one per
talk, then nothing; No gives nothing; full Boxes give nothing and set no marker.

## Mystery Gift deliveries at the Pokémon Center PC (`pcevents/`, part of the default, UNTESTED in game)

The Rotomi PC in every Pokémon Center first asks the game's own "Get a Mystery Gift" yes/no. On Yes it gives one event Pokémon you
have not received yet, picked at random, then asks again until you say No or nothing is left. After that the normal Rotomi menu opens.

- 81 events per game. They are the real Sword/Shield distributions (wc8 cards), built ahead of time with PKHeX from its own event
  database. The list is in `block-sources/switch/builders/postgame/switch-gen89/swsh-pcevents/data/events_<game>.tsv`. The Dialga card
  is Shield only and the Palkia card is Sword only, as the real cards were.
- Plus 7 Pokémon that neither game has in the wild, in raids or as a gift (only HOME brought them in): Kanto Farfetch'd, Kanto
  Corsola, Treecko, Torchic, Mudkip, Kanto Zigzagoon and West Sea Shellos. Each comes as a level 1 Pokémon hatched in your game
  (Poké Ball, Nursery egg, your name and ID, random PID), which is how the game itself makes them when you breed one.
  Shellos evolves into West Sea Gastrodon. 88 deliveries per game in all.
- Gifts that only Pokémon HOME could deliver (the 9000 series) are left out: they need a HOME tracker and would not be legal without one.
- A gift goes to the party, or to the first free Box slot when the party is full. When party and Boxes are full it gives nothing, marks
  nothing and shows the game's "Boxes are full" line.
- Cards that take the player as the trainer get your name, ID and gender. The others keep the card's own trainer and get you as the
  handler. Encryption constant and PID follow each card's rule (random, never shiny, star, square or fixed).
- What you already received is kept in 10 save work values no script reads (`WK_EV_MEETFACE_*`), so a gift never comes twice.
- Known limits: the Pokédex is not registered by the delivery, and
  every gift carries the English language tag.

Parts: `pcevents/<title id>/exefs/subsdk9` (the LIVE module with the event builder and the 81 templates),
`pcevents/<title id>/exefs/pcevents.pchtxt` (sections `LiveCore` and `PcEvents`; this `LiveCore` replaces the older one because the
module grew) and `pcevents/pokemoncenter.amx.bps` (apply to your clean `romfs/bin/script/amx/pokemoncenter.amx`, the same file in
both games). In the unified pchtxt, `PcEvents` needs `LiveCore` and `exefs/subsdk9`.

Proof (host only, nothing was booted): the module's builder and encryption were compiled for the PC and compared with PKHeX for all 88
deliveries of each game, byte for byte (`test/host_test.c`); PKHeX judges every gift legal for 3 different trainers and 4 random seeds
each (`gen/Program.cs`); the script change runs in b3's stub interpreter for yes, no, party full, Boxes full and nothing left
(`test/test_amx.py`). Built by `swsh-pcevents/build.sh`.

## Type: Null and Cosmog again (`recur_gifts/`, part of the default, UNTESTED in game)

- `recur_gifts/sub_event_040.amx.bps`: the League staff member in the Battle Tower who gives Type: Null. After the first one, every
  talk runs the normal talk and then offers another Type: Null with the same line as the first time. Yes gives one more, as often as you like.
- `recur_gifts/rigel2_sub_event_017.amx.bps`: the old lady in Freezington who gives Cosmog (Fwoofy). After the first one, every talk
  runs her normal talk and then asks again. Yes gives one more Cosmog, so you can raise one for each box Legendary and more.

Both use the game's own gift entries and the same give routine as the b3 offers: party first, then a Box, and the game's "Boxes are
full" line with nothing given when both are full. No flag or work value is written. Apply each `.bps` to your clean 1.3.1 file of the
same name in `romfs/bin/script/amx/` (the same files in Sword and Shield). Proof (host only): `swsh-recurgifts/test_recur.py` in
b3's stub interpreter: no offer before the first gift, Yes gives one, No gives nothing, full Boxes give nothing. Built by
`swsh-recurgifts/build.sh`.

## Boot test

Not done for any of the UNTESTED parts above: this PC has no Switch emulator build (only 3DS, DS and GB/GBA emulators), so a
boot smoke test was not possible here. The earlier exefs parts were confirmed on Eden v0.2.0 by the owner.

## Install (Eden / Yuzu LayeredFS)

1. Open your load folder: `%APPDATA%\eden\load\` (Eden: right-click game → *Open Mod Data Location*).
2. Copy the title-id folder(s) here so you end up with, e.g. (Sword):
   - `...\eden\load\0100ABF008968000\FormePersist\exefs\formepersist.pchtxt`
   - `...\eden\load\0100ABF008968000\NoTowerClause\exefs\noclause.pchtxt`
   - (and the `01008DB008C2C000` set for Shield)
3. Right-click the game → *Properties* → *Add-Ons* → tick the mod(s) → OK.
4. Make sure **Enable GDB Stub is OFF** (Configure → Debug) or the game hangs on "Launching".
5. Boot.

## Patch contents (v1.3.1)

### FormePersist — Sword (`@nsobid-4628A512…`) / Shield (`@nsobid-DBDDD138…`)

| offset (Sword / Shield) | bytes | meaning |
|---|---|---|
| `013AE910` / `013AE940` | `00008052` | `IsBattleOnlyForme`: `mov w0,#0` |
| `013AE914` / `013AE944` | `C0035FD6` | `ret` |
| `013AEC68` / `013AEC98` | `1F2003D5` | reset-call NOP (redundant safety) |

### NoTowerClause — Sword (`@nsobid-4628A512…`) / Shield (`@nsobid-DBDDD138…`)

| offset (Sword) | offset (Shield) | bytes | meaning |
|---|---|---|---|
| `014F9654` | `014F96C4` | `08008052` | species-dup `cset w8,eq` → `mov w8,#0` |
| `014F965C` | `014F96CC` | `19000014` | species-dup `b.eq` → unconditional `b` (skip remaining species compares) |
| `014F96DC` | `014F974C` | `09008052` | item-dup `cset w9,eq` → `mov w9,#0` |
| `014F96E4` | `014F9754` | `1B000014` | item-dup `b.eq` → unconditional `b` (skip remaining item compares) |

Both clause functions are the same code; Shield's copy is shifted +0x70 in that region. The two
short branch targets differ between versions and are baked into the `19000014` / `1B000014` words
above (each is a `b` to that game's item-block-start / loop-tail respectively).

## Format notes (the two things that make Eden `.pchtxt` mods silently do nothing)

- **`@enabled` is mandatory.** Without it Eden logs "Applying IPSwitch patch" but writes **zero bytes**.
- **`@flag offset_shift 0x100`** is the correct convention for Eden (module offsets from a text-base-0
  dump need +0x100). With `0x0` the patch lands 256 bytes early.

Offsets are version-specific (v1.3.1 build ids above). For 1.3.2, see "Game update 1.3.2" at the top.

## `swsh_dynamax_unlock.py` — let Zacian / Zamazenta / Eternatus Dynamax

The "this species can't Dynamax" restriction in Sword/Shield is **not code** — it's a
per-species flag in the personal table (`CanNotDynamax`, byte `0x5A` bit 2 of each `0xB0`
entry). So it's fixed as **RomFS data**, the same edit pkNX makes, and shipped as a LayeredFS
RomFS mod rather than a `.pchtxt`.

This script does it from the command line (no pkNX needed) and, unlike a naive edit, also
clears the flag on the **alternate-form** entries (Crowned Zacian/Zamazenta are separate
appended entries, reached via `FormStatsIndex`/`FormCount`).

### Use

1. Dump your RomFS (Eden: right-click game → **Dump RomFS**) and grab
   `bin/pml/personal/personal_data_total.perbin`. Use your own **v1.3.1** dump so DLC
   entries aren't disturbed.
2. Run:
   ```
   python swsh_dynamax_unlock.py personal_data_total.perbin              # Zacian + Zamazenta
   python swsh_dynamax_unlock.py personal_data_total.perbin --eternatus  # + Eternatus
   python swsh_dynamax_unlock.py personal_data_total.perbin --all        # everything
   ```
3. Put the output at
   `load/<TitleID>/DynamaxUnlock/romfs/bin/pml/personal/personal_data_total.perbin`
   (Sword `0100ABF008968000`, Shield `01008DB008C2C000`), and enable the **DynamaxUnlock**
   add-on in Eden.

`--verify` reports what it would change without writing. Field offsets/flag verified against
pkNX `PersonalInfo8SWSH` and PKHeX.

> Why RomFS and not a code patch: the in-battle Dynamax check reads this personal flag; there's
> no single species-special-case in `main` to NOP (the only dog-range special-case in code is the
> Dynamax-Candy *item* gate, handled separately by `DynamaxCandyAll`).

