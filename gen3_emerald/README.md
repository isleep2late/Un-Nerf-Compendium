# Gen 3 — Pokémon Emerald: Hackmons / No-Ban-List + Any-Ability

## 2026-12-16: TMs never run out (emulator check below)

A last in-place step (`../block-sources/gba-gen3/builders/infinite-tms/g3_infinite_tms.py <in.gba> <out.gba> <sites>`) turns the "is this a TM" branch before every RemoveBagItem call of the teach code into an always-taken branch (Emerald, Ruby and Sapphire 1 site, FireRed and LeafGreen 3), and sets the importance byte of the 50 TM items to 1 as HMs have, so they cannot be tossed or given to hold. Selling is decided by the price in Gen 3, so a TM can still be sold. The tool finds the sites by pattern and refuses a ROM where the count differs. Nothing moves. Checked 2026-12-16 on an mGBA core, on every ROM of this folder: one TM10 set to a count of 1 was taught through the game's menus to two party members, both learned Hidden Power and the count stayed 1; the earlier build ends at 0 after the first teach. Nobody has played it through.

## 2026-12-09: the default patch gives Pokemon again

The 2026-12-08 default (output SHA-1 `1502df33f69297678645fd23298573837128a816`) gave no Pokemon at all: no starter from
Birch's bag, no gift, nothing from a scripted `givemon`. Cause: the LEVEL255 experience table (ROM 0xE4C000-0xE4D800) was
written over the catch-every hook code (0xE4C000) and the event-islands code (0xE4D000). `GiveMonToPlayer` calls into the
second and `CreateWildMon` jumps into the first, so both ran table numbers as code. The Mystery Gift man's ticket script and
the Faraway Island Mew call pointed into the same place.

Fix: the two pieces of code now sit below the table, at 0xE4A000 and 0xE4B000 (`builders/exclusives/exclusives.py`,
`builders/events/events.py`, and the matching site in `builders/default/postgame_layer.py`). Nothing else changed: 794 bytes
differ from the 2026-12-08 output. Patch the clean dump again with the current file; do not use the 2026-12-08 one.

| Game | Output SHA-1 | CRC32 |
|---|---|---|
| Emerald | `5cfc4e232e3afb8cf17f0144a3975892e24a4265` | `8F66E4A1` |

Checked on the mGBA core, driven by a test harness: in a new game the first pick from Birch's bag gives the starter
(TORCHIC, level 5) and the Zigzagoon battle opens with "Go! TORCHIC!"; a scripted `givemon` gives twice (party 0, 1, 2); a
wild encounter on Route 101 starts (Zigzagoon, level 2). Not checked: catching, the ticket man, Faraway Island, anything
on hardware. Everything else below is as untested as before.

Rebuilt from the sources and checked again the same night. `q7.py` run fresh from this repository (all five blocks,
LIVE) gives the same blocks IPS as before; laid over the previous default with the two caves at their new addresses and
followed by `apply.py emerald`, it gives exactly `5cfc4e232e3afb8cf17f0144a3975892e24a4265`, the output of the IPS and BPS
here, and none of its records lands on bytes an earlier layer changed. `q7.py` now refuses a block whose bytes overlap
the catch-every cave (`exclusives.py`) or the event-islands cave (`events.py`); with the old addresses it stops with
"extended experience table (0xE4C000, 6148 bytes) overlaps the exclusives/exclusives.py cave". One new game on the clean
dump patched with the IPS here (mGBA core, harness-driven): the first pick from Birch's bag gives TORCHIC (party 1), the
Zigzagoon battle runs to its end, a scripted `givemon` then gives twice in the same game (party 2, then 3), and a random
wild encounter in Route 101's grass (POOCHYENA, level 3) starts, is fought to the end and returns to the field.

## 2026-12-08: one unified default patch (untested)

The default patch is now the only patch for this game: `3_Emerald_Full_Hackmons_v3.ips` (IPS from the clean dump) and its `bps/` form. On top of
everything it already held (take every choice, trade with yourself, catch every Pokemon, the post-game, the event
delivery) it now builds in:

- LEVEL255: levels go past 100 up to 255 (experience table with 256 levels per curve).
- EVTOTAL: the 510 EV total is raised to 1536, so every stat can reach 255 EVs.
- REMATCH (LIVE): after the Champion every Gym Leader, the Elite Four and the Champion offer a rematch with a team
  generated in the game. The level follows the leader's won rematches: 100, 100, 150, 200, 250, 255, then 255.
- FACILITY255 and FACILITYHACKMONS (LIVE): the battle facility runs at level 255 with generated hackmons opponents.
- GYMTEAMS: the first battle with every Gym Leader, Elite Four member and the Champion uses a type-themed hackmons
  team (MultiBot team builder, `block-sources/shared/gymteams/data/<game>/gym.json`), six Pokemon at level 255 with
  item, four moves and IVs 31, written into `gTrainers` by `block-sources/shared/gymteams/apply.py`.

Build: `q7.py` from `block-sources/gba-gen3/builders/postgame/gen3-live-r1-l2` with
`--blocks "LEVEL255 EVTOTAL REMATCH FACILITY255 FACILITYHACKMONS"` over the previous default, then `apply.py <game>`.
Each block is one word in `--blocks`; with none of them and without `apply.py` the result is the previous default
byte for byte. The live-safe and step IPS (`1_Emerald_FrontierUnlock_SoulDew.ips`, `2_Emerald_AnyAbility.ips` and the two xdelta forms) no longer match the default and moved to `history/` with the old
post-game builds, caps and add-ons (not in the catalog).



Brings Gen-3 Emerald in line with the rest of the Compendium: removes every Battle
Frontier entry restriction, un-nerfs Soul Dew inside the Frontier, and — new for Gen 3 —
lets **any Pokémon have any ability**, set in PKHeX.

All three patches are **IPS**, made against a clean **Pokémon Emerald (USA/Europe)** ROM
(base used: md5 `605b89b67018abcea91e693a4dd25be3`). Apply with Lunar IPS, Floating IPS (flips),
or any IPS tool. Saves are compatible across patches 1 and 2 (code-only changes); the current default also changes
data (levels past 100, the EV total, trainer teams), and keeping a save across it is UNTESTED.

The dated sections below are earlier steps of this patch: an output SHA-1 named in one of them is the output of that step, not of the patch published now (that one is in `SHA1SUMS-unc-default.txt`).


## 2026-12-08 update: post-game and Pokemon Center events in the default (untested)

- **After the Champion, the post-game draft is part of the default.** TM balls, vitamins, Rare Candies, the Aqua
  Hideout Master Ball, the gym leader and NPC TMs, Steven, the legendaries and statics and the Kecleon come back on
  every warp; the roaming Lati is re-created (details in `history/gen3_emerald/postgame-untested/README.md`).
- **The Mystery Gift man** first gives the EON TICKET, AURORA TICKET, MYSTIC TICKET and OLD SEA MAP (the earlier
  default), then on every further talk moves Altering Cave to its next native set. The post-game's Jirachi and Celebi
  (new placement) and the Surf Pichu egg are left out: PKHeX reports all three as illegal (checked on this build).
- **A delivery man in every Pokemon Center 1F** gives one random real event Pokemon the save has not had yet (61).

| Game | Output SHA-1 |
|---|---|
| Emerald | `7fbeb1e36fc33abc081fd34cfdd1659ac40ba513` |

Rebuild: `block-sources/gba-gen3/builders/default/build_default.sh <game> <previous default output> <clean dump> <out> <work>`.
It runs two lines, each of which can be commented out to leave that part out: the PC events layer
(`builders/pcevents`) and the post-game layer (`builders/default/postgame_layer.py`, which applies `history/gen3_emerald/postgame-untested/q4/4_Emerald_Postgame_no-newplacement.ips` and joins its
Mystery Gift man to the ticket man). The previous default output is the one named in the update below this one.

Checked (mGBA core, scripts injected into a save): the delivery man proof passes every check on each game, every
delivered Pokemon passes PKHeX; the Mystery Gift man gives the tickets on the first talk and moves Altering Cave on
the next ones (Emerald, FireRed, LeafGreen); the patches re-apply to the clean dumps. Not checked: playing it, the
regeneration and legendaries on this build, the Ruby/Sapphire Hall of Fame ticket. Previous default output: d2566ac2....

## Patches (this folder; 1 and 2 moved to `history/gen3_emerald/`)

| File | What it does |
|---|---|
| `1_Emerald_FrontierUnlock_SoulDew.ips` | Removes ALL Battle Frontier entry restrictions + un-nerfs Soul Dew |
| `2_Emerald_AnyAbility.ips` | Any-ability engine (use with the patched PKHeX) |
| `3_Emerald_Full_Hackmons_v3.ips` | The unified default: patch 1 + patch 2 + the flash save-reliability fix, the dated sections of this README and the 2026-12-08 blocks. **This is the full build.** |

Patch 3 is self-contained; patches 1 and 2 are the individual components if you only want one (older builds, now in `history/gen3_emerald/`; they do not match the current default).

## Battle Frontier restrictions removed (patch 1 & 3)

Gen 3 enforces frontier entry in two places — both are neutralized:
- **Banned-species list** (`gFrontierBannedSpecies` @ ROM `0x08611C9A`) → terminated (empty). Mew, Mewtwo, the legendary trio, Lati@s, etc. all allowed.
- **`AppendIfValid`** (the registration validator, the one that actually rejects your team) — three checks NOP'd: **level cap** (`bhi` @ `0x081A3F5E`), **species clause** (`bne` @ `0x081A3F82`), **item clause** (`bne` @ `0x081A3FA8`).
- Party-menu selection UI (`IsMonAllowedInBattleFrontier` @ `0x081B85AC` forced to allow; clause messages in `CheckBattleEntriesAndGetMessage` NOP'd @ `0x081B8724`/`0x081B873C`).
- **Soul Dew** in `CalculateBaseDamage`: the `!(gBattleTypeFlags & BATTLE_TYPE_FRONTIER)` gate is NOP'd (`bne` @ `0x080697A0` attacker, `0x080697D6` defender) so Latias/Latios keep the +50% Sp.Atk/Sp.Def boost inside the Frontier.

Works across all modes (Singles / Doubles / Multi / Link) and all facilities — these are the shared validators.

## Any ability (patch 2 & 3) — how it works

Gen 3 does **not** store "which ability" — it stores a single **ability-slot bit** (slot 0 / slot 1) and looks the ability up in the species table. There is no per-mon ability ID, which is why the community believed abilities were "locked."

This patch adds one: the per-Pokémon **override byte** lives in the unused PK3 **Sanity word, byte `0x1E`** (low byte; outside the checksum, so nothing has to be recomputed). `0` = normal slot ability; `2..77` = force that exact ability ID.

The engine reads it through small injected routines (free space @ `0x0837F260`) hooked into **every** site that establishes a battler's ability, plus the out-of-battle getter:
- `GetBoxMonData` `MON_DATA_ABILITY_NUM` @ `0x0806AA2A` (out-of-battle / summary)
- `GetAbilityBySpecies` @ `0x0806B694` (returns the override when ≥2)
- battle **intro** @ `0x0804C99A`
- battle **switch-in data update** @ `0x0803AD68`  ← the one that runs every send-in
- player battle-load @ `0x0806BC62`

### Setting an ability (patched PKHeX: `PKHaX/` at the repository root)

Use **`PKHeX.exe`** from `PKHaX/PKHaX_win-x64_net10.zip` (patched build). Open a Gen-3 mon → the **Ability dropdown now lists all 78 abilities** for Gen 3. Pick one and save. (Picking one of the species' two normal slot abilities clears the override; picking anything else writes the override byte.) It also shows correctly on the hover tooltip and summary. Requires the free **.NET 10 Desktop Runtime** (same as official PKHeX): https://dotnet.microsoft.com/download/dotnet/10.0

Reserved: ability IDs 0 (None) and 1 (Stench) act as the slot markers and can't be force-assigned; everything else (2–77) works.

## PKHeX source (`PKHaX/`)
Modified files from PKHeX master (net10): `PK3.cs`, `G3PKM.cs`, `EditPK3.cs`, `PKMEditor.cs`. The exact edits are marked `PKHaX` in those files.

## BPS keyed to the No-Intro dump

`bps/Emerald_UnNerf_Full.bps` gives the same ROM as `3_Emerald_Full_Hackmons_v3.ips` (since 2026-12-09 SHA-1 `3914e4ef...`, CRC32 `ED414F41`), keyed to `Pokemon - Emerald Version (USA, Europe).gba` (CRC32 `1F1C08FB`). The two xdelta forms were made for the 2026-12-08 build (`7fbeb1e3...`), moved to `history/gen3_emerald/` and do not give the current default. The earlier rebuilt decomp image with the Deoxys forms is kept in `bps/deoxys-forms-before-20261208/`; it has none of the 2026-12-08 features. Hashes: `bps/SOURCES.md`.

## Untested post-game draft (2026-12-01)

`history/gen3_emerald/postgame-untested/` holds an **UNTESTED DRAFT**, written and built but never played. A fourth IPS on top of `3_Emerald_Full_Hackmons_v3.ips` (and the choices patch in `history/gen3_emerald/postgame-untested/q4/`): TMs, vitamins, gifts and legendaries come back, the Mystery Gift man hands out the event tickets, Steven gives TM47 again, Mirage Island (three variants, all rebuilt on q4 on 2026-12-08). It boots on the mGBA core and its regeneration fires after the Champion; nothing else in it was run. Nothing above in this README changes. Read `history/gen3_emerald/postgame-untested/README.md` first and keep a backup of your save.

## Take-all choices and trading with yourself (2026-12-08, untested)

`3_Emerald_Full_Hackmons_v3.ips` now also carries: all three Hoenn starters from Birch's bag, all three Johto starters in Birch's lab, both Mirage Tower fossils (the tower falls after the second; the Desert Underpass still gives one more), both of Rydel's bikes, and both DEEPSEA items. Output SHA-1 of this step (superseded; the current one is in `SHA1SUMS-unc-default.txt`) `836d5e74d096d117754b2508ccf8166dffa16e11`, CRC32 `CE77E42F`.

`bps/Emerald_UnNerf_Full.bps` gives the same ROM as `3_Emerald_Full_Hackmons_v3.ips`, so it has these features too (see `bps/SOURCES.md`); the xdelta forms in `history/gen3_emerald/` are of an earlier build.

Every one-of-N choice can be taken in full: the gift is added, never swapped (a full party sends a Pokemon to the PC box; a full box or a full bag pocket refuses and the offer stays).

Trading with yourself: at the Cable Club trade counter, if no other game answers (press B while it waits), the receptionist asks whether to trade with yourself. Pick a Pokemon; the same Pokemon comes back through the in-game trade scene, so a trade evolution (Kadabra, Machoke, Graveler, Haunter, and the held-item ones such as Onix with METAL COAT or Clamperl with a DEEPSEA item) happens. Its friendship becomes 70, as after any trade. A Pokemon holding MAIL is refused. A real link partner still works as before.

Builder: `block-sources/gba-gen3/builders/takeall/` (`build_unc.py`, `choices.py`, `src/`).

## Catch every Pokemon (2026-12-08, untested)

`3_Emerald_Full_Hackmons_v3.ips` now also puts each Pokemon that Ruby or Sapphire has wild and Emerald lacks on the same maps, at the Ruby or Sapphire levels, in one wild slot whose species is still found elsewhere on that map. It is caught as a Ruby or Sapphire Pokemon (met game set by a 12-byte hook at the start of `CreateWildMon`; met location, PID, IVs and nature are the game's own), so PKHeX reads it as a legal wild Pokemon of that game.

| Species | Caught as | Where |
|---|---|---|
| SURSKIT | Ruby | Routes 102, 111, 114, 117, 120 (walking or surfing) |
| MEDITITE | Ruby | Mt. Pyre exterior, Victory Road B1F |
| MEDICHAM | Ruby | Victory Road B1F and B2F |
| ROSELIA | Ruby | Route 117 |
| ZANGOOSE | Ruby | Route 114 |
| LUNATONE | Sapphire | Meteor Falls |
| DUSCLOPS | Ruby | Sky Pillar 1F, 3F, 5F |
| LATIAS and LATIOS | Emerald | Route 120, level 40, rare (both, whichever roamer was chosen) |

Output SHA-1 `43d074dd0bfa1fb179afd432312e94107992010e`, CRC32 `BCD88D19`. Checked: the patch applies to the clean dump and gives that output; the hook was run on the patched ROM code in an ARM emulator for every added species and the Pokemon it made passed PKHeX legality. Not checked: playing it. With a CUTE CHARM lead, Emerald's wild code can give these Pokemon a Cute Charm PID, which PKHeX may not accept for a Ruby or Sapphire Pokemon (only the plain path was checked); lead with another ability for these.

Builder: `block-sources/gba-gen3/builders/exclusives/`.

## Event islands and Mirage Island (2026-12-08, untested)

`3_Emerald_Full_Hackmons_v3.ips` now also opens every event island:

- **The Mystery Gift man hands out the tickets.** After the Hall of Fame he stands upstairs in every Pokemon Center while a ticket is still to give. Talk to him and he gives the EON TICKET (Southern Island: LATIOS or LATIAS), AURORA TICKET (Birth Island: DEOXYS), MYSTIC TICKET (Navel Rock: LUGIA and HO-OH) and OLD SEA MAP (Faraway Island: MEW), each once. They are added to the bag, nothing is taken away; if the bag is full he stops, and the tickets not yet given stay for the next talk. Show them to the sailor at Lilycove City's harbor, as with the real distributions. With a Wonder Card saved he still delivers it once all four are given.
- **Mirage Island is there every day** (`IsMirageIslandPresent` returns true), no matching PID needed.

The island Pokemon are made by the game's own event code (`CreateEnemyEventMon`), so DEOXYS, MEW, LUGIA, HO-OH, LATIOS and LATIAS carry the fateful-encounter flag exactly as on the real events.

Output SHA-1 `d2566ac2e584679b65995a7ba1e55107c94f07f7`, CRC32 `5C384486`. Checked: the patch applies to the clean dump and gives that output; the event-Pokemon code of the patched ROM was run in an ARM emulator (8 RNG seeds each) and PKHeX legality was run on the results: LATIOS, LATIAS, DEOXYS, LUGIA, HO-OH and MEW all legal (144 of 144: 6 Pokemon, 8 seeds, caught by a 7-letter, a 5-letter and a 3-letter OT). The Old Sea Map was only given out in Japan, so the Faraway Island MEW is made a Japanese Pokemon: after the game creates it, its language is set to Japanese and its name to the Japanese ミュウ, and when it is caught its OT name keeps only the first 5 letters (a Japanese OT name has at most 5), so PKHeX reads it as a legal Japanese Old Sea Map MEW. No other Pokemon is changed. In this English game it shows as a traded Japanese Pokemon does: its name in the Japanese font (ミュウ), its OT name (at most 5 letters) in the Japanese font on the summary; it still counts as yours (no boosted EXP, it obeys), but the Name Rater will not rename it. A nickname given when it is caught should be 5 letters or fewer: PKHeX flags a longer one ("Nickname too long") and the game shows only the first 5. The CUTE CHARM lead case noted above was also run (273 Ruby/Sapphire-origin wild Pokemon, Cute Charm path taken about 82 % of the time): all legal in PKHeX. Not checked: playing it.

Builder: `block-sources/gba-gen3/builders/events/` (`events.py`, `src/em.s`), layered on the patch above.
