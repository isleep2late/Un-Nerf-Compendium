# Gen 9 — Scarlet / Violet update de-nerf

Restores the base stats that Scarlet/Violet **updates** took away. These are the only
Pokémon in the entire series whose base stats were ever nerfed by a patch, and this
folder puts them back the way they originally shipped.

> Fact check (this is often misremembered as a Sword/Shield thing): **no Sword/Shield
> update ever changed a base stat.** The nerfs below all live in Scarlet/Violet.
> Zacian, Zamazenta, and Cresselia were never nerfed by an update either — their stats
> dropped in the **Gen 8 → Gen 9 transition** (SV launch data), which is why the
> restore for those three is optional.

## What gets restored

### Treasures of Ruin — nerfed by the day-one 1.0.1 update

The v1.0.0 cartridge stats are the originals; only players who never updated ever saw them.

| Pokémon | v1.0.0 (restored) | 1.0.1+ (nerfed) | Change undone |
|---|---|---|---|
| Wo-Chien | 85/90/100/100/135/70 | 85/85/100/95/135/70 | +5 Atk, +5 SpA |
| Chien-Pao | 80/130/80/90/65/135 | 80/120/80/90/65/135 | +10 Atk |
| Ting-Lu | 165/110/130/55/80/45 | 155/110/125/55/80/45 | +10 HP, +5 Def |
| Chi-Yu | 55/80/80/145/120/100 | 55/80/80/135/120/100 | +10 SpA |

### Optional (`--gen8-legends`): Gen 8 → Gen 9 transition nerfs

| Pokémon | Gen 8 (restored) | Gen 9 (nerfed) |
|---|---|---|
| Zacian | Atk 130 | Atk 120 |
| Zacian-Crowned | Atk 170 | Atk 150 |
| Zamazenta | Atk 130 | Atk 120 |
| Zamazenta-Crowned | Atk 130 / Def 145 / SpD 145 | Atk 120 / Def 140 / SpD 140 |
| Cresselia | Def 120 / SpD 130 | Def 110 / SpD 120 |

## Usage

The patcher edits the extracted personal data FlatBuffer
(`romfs:/avalon/data/personal_array.bin`, stored inside `data.trpfs`). Extract it from
your own legally dumped copy with pkNX (or any trpfs-aware tool), patch, and repack as
a LayeredFS mod:

```
python3 sv_denerf_personal.py personal_array.bin
python3 sv_denerf_personal.py personal_array.bin --gen8-legends
```

Safety: a timestamped `.bak` is written first, the file is validated against the SV
schema before any write (including a Pikachu control entry), every target must match
its known pre-patch stats exactly, size never changes, and re-running is a no-op.
`--selftest` exercises the whole parse/patch/verify cycle on synthetic data with no
game files involved.

## Neutralizing Gas (not patchable here — read this)

Protosynthesis and Quark Drive originally ignored Neutralizing Gas; SV **version 3.0.0**
(The Indigo Disk patch, Dec 2023) made Neutralizing Gas suppress them. Orichalcum Pulse
and Hadron Engine had their protective ability flags dropped in the 2.0.x window.
That behavior lives in the game **code** (exefs), not in the data files this folder
patches, and no SV code reverse engineering exists in this project — so there is no
ROM patch for it here. Your options:

- Play on an SV version **below 3.0.0** and the original behavior is simply still there.
- On our Showdown server, the No Nerfs format already restores it: Hadron Engine,
  Orichalcum Pulse, Quark Drive, and Protosynthesis are immune to Neutralizing Gas.

## Files

- `sv_denerf_personal.py` — the patcher (self-validating, in-place, idempotent).

## `sv_catch_every.py` — catch every Pokémon: version exclusives spawn in both games (UNTESTED)

Scarlet and Violet read their wild spawns from one shared table; each spawn entry carries a
version table of two flags (Scarlet, Violet). An exclusive such as Larvitar has only the Scarlet
flag, Bagon only the Violet flag. The script points every one-version entry at a single
both-versions table appended to the end of the file, so every exclusive (Paradox Pokémon
included) spawns in its usual places in **both** games. Nothing else in any entry changes.

Files (inside `data.trpfs`), from Scarlet/Violet 3.0.1:

| romfs path | one-version entries opened |
|---|---|
| `world/data/encount/pokedata/pokedata/pokedata_array.bin` (Paldea) | 46 (23 Scarlet, 23 Violet) |
| `world/data/encount/pokedata/pokedata_su1/pokedata_su1_array.bin` (Kitakami) | 12 |
| `world/data/encount/pokedata/pokedata_su2/pokedata_su2_array.bin` (Blueberry) | 8 |

Usage:

    python3 sv_catch_every.py pokedata_array.bin pokedata_su1_array.bin pokedata_su2_array.bin
    python3 sv_catch_every.py --check pokedata_array.bin

A timestamped `.bak` is written first; a second run reports "already open" and changes nothing.

Install as LayeredFS: put the three edited files under
`<load>/<title id>/CatchEvery/romfs/` at their romfs paths, and a copy of your own
`arc/data.trpfd` edited so those three paths are read loose (pkNX, or `nxtool trpfd-loose`) at
`<load>/<title id>/CatchEvery/romfs/arc/data.trpfd`. Make the trpfd from your own game and
update; it is not shipped.

**Legality (PKHeX.Core, checked 2026-12-08):** PKHeX holds the Scarlet/Violet wild slots as one
shared `SV` list, so a Pokémon caught this way keeps the game it was caught in as its origin and is
legal: Larvitar caught in Violet, Bagon in Scarlet, Great Tusk in Violet and Iron Treads in Scarlet
all pass on every matching slot (82, 82, 1, 1 slots). Negative control: the same Larvitar marked as
from Sword fails. No code patch is needed for this game.

Not proven in game: there are no Switch emulator save states, so no live spawn has been seen.
Scarlet 3.0.1 hashes: Paldea table clean `2dfa08c23aaf3304c3083ad4f15c71a2104bcf4d`, patched
`880bb69274380eb41d22c7891d7f814158defa32`.

## Unified default (`unified/<title id>/`, unify-20261209, UNTESTED)

One patch set per game, built by `block-sources/switch/builders/postgame/switch-gen89/sv-unify/build.sh` (one `BLOCKS+=` line per feature) and proven by `sv-unify/verify.py`:
`exefs/is2l-unc.pchtxt` (sections Level255, EvTotal, LiveCore, LiveHook), `exefs/subsdk9` (LIVE generator), `ips/<build id>.ips` (IPS32),
RomFS BPS files against the clean files inside `data.trpfs` plus `romfs/arc/data.trpfd.loose.json` (trpfd-loose rule), and the recipe
`switch-recipes/unify-20261209/is2l-<game>-3.0.1-unify-20261209.recipe.zip`.
Contents: this folder's de-nerf with `--gen8-legends`, catch every, b3-20261202 take every choice, LEVEL255, EVTOTAL, FACILITY255,
FACILITYHACKMONS LIVE, REMATCH LIVE with the pick min(won,5) (100/100/150/200/250/255, then 255), and MultiBot Hackmons first-fight
teams (Lv 255) for the 8 Gym Leaders, the 4 Elite Four, Geeta and Kieran (`brother_02_01`). Nemona's Champion battle and the four
Blueberry Elite Four are already redirected by the FACILITYHACKMONS / REMATCH hook, so no first-fight team is written for them.
PCEVENTS (new in unify-20261209): the nurse at every Pokémon Center (and the self-service healing machines) offers, after her
normal talk, one random not-yet-received legal Scarlet/Violet event Pokémon per talk (81 WC9 cards per version from PKHeX.Core's
event database, every one checked legal by PKHeX), put into the first free Box slot, until none remain. It never replaces a
Pokémon and does nothing when the Boxes are full. Sources, tests and the open device questions:
`block-sources/switch/builders/postgame/switch-gen89/sv-pcevents/README.md`. UNTESTED on a game or device. It changes the
`subsdk9` module (card table and handler added, one instruction of the LiveCore section changes) and adds a Lua hook in front of
the battle hook in `main_dynamic.blua`.
What the B3 part does in Scarlet/Violet (from `switch-recipes/b3-20261202`; sources `sv-work/src/{starters,ruins,legends}_hook.lua` in the
switch-gen89 work tree): Mom in Cabo Poco offers each starter you have not caught yet once the pick scene is over; after the game is
cleared each Treasures of Ruin shrine whose legend you caught runs its unseal and battle again; and Ogerpon (Dreaded Den examine spot),
Bloodmoon Ursaluna (Mossui community center examine spot) and Terapagos (Zero Lab examine spot) can be battled again after their
stories. All UNTESTED on a game.

Legality of those re-battles (PKHeX.Core `Encounters9.cs`, checked 2026-12-09): the starters (met Cabo Poco, 80), the four Treasures
of Ruin (their own shrines) and Ogerpon (Dreaded Den, 146) are fought at their retail places, so a second copy matches the same
encounter. Bloodmoon Ursaluna (retail met location 166, Timeless Woods) and Terapagos (198, Area Zero Underdepths) are fought at the
host spot instead, because those areas have no examine spot. If the game writes the place where you stand as the met location,
PKHeX will flag those two re-battle copies (met location mismatch); the first, story copy is not affected. Not measured: no Switch
emulator run exists for Scarlet/Violet. Loyal Three (Okidogi, Munkidori, Fezandipiti) re-battles were looked at and not added: their
retail places (Paradise Barrens 162, Wistful Fields 156, Oni Mountain 144) have no examine spot, and bringing them back by clearing
`FEVT_S1_SUB_01x_CAPTURED` could block Mochi Mayhem, which needs them caught.

Boot test: none. This machine has an Eden build (Switch) but no Scarlet/Violet boot set up (keys, firmware, game and update install,
shader cache), which does not fit in a 10-minute smoke test. Everything in this folder is UNTESTED on a game or device.

PCEVENTS cards that use the player as OT keep the card's language and species name (the table is built with English); each card's
language was checked legal by PKHeX, but in a game set to another language they show the English name.

The two `romfs/script/lua/bin/release/.../*.blua.bps` files are part of the set (the earlier unify-20261208 commit missed them
because of the `**/bin/` ignore rule; they are force-added now). Per-file SHA-1: `SHA1SUMS.txt` in this folder.
