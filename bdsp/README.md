# BDSP Battle Tower — Full No-Restrictions Patch (Species + Item Clause + Legendary Ban)

Pokémon **Brilliant Diamond / Shining Pearl** (Switch, Unity IL2CPP), game version **1.3.0 (v393216)**.

This removes **all three** Battle Tower team-registration restrictions:

- **Species clause** — register more than one of the same Pokémon.
- **Item clause** — register more than one of the same held item.
- **Legendary ban** — register the normally-banned box legendaries / mythicals.

It's a small, surgical **exefs code patch** (8 four-byte edits per game). The Lv.50 cap and every other
check are left untouched. Works on emulator (Ryujinx / Eden / Sudachi / Citron / Yuzu-lineage) and real
hardware (Atmosphère LayeredFS).

---

## What's in here

```
BrilliantDiamond/exefs/
    94CEAE325C205C4B9D6F7235552F28FD.ips   (IPS32, the unified default: see "Unified UNC default" below)
    noclause.pchtxt                        (IPSwitch pchtxt, the 8 clause edits alone, self-IDs via @nsobid)
ShiningPearl/exefs/
    38F59CBDA2EB9C44B72F94C4D25935A2.ips
    noclause.pchtxt
bdsp_tower_clause_repatch.py               (regenerate for any game version; not in this repository)
re_tools/                                  (RE tooling: NSP/NSO extractors, disasm, clean masterdatas; not in this repository)
SaveData_ShiningPearl_converted.bin        (helper: a BD save converted to SP, see "Saves" below; not in this repository)
```

| Game | Title ID | Build ID (1.3.0) |
|---|---|---|
| Brilliant Diamond | `0100000011D90000` | `94CEAE325C205C4B9D6F7235552F28FD` |
| Shining Pearl | `010018E011D92000` | `38F59CBDA2EB9C44B72F94C4D25935A2` |

> Diamond and Pearl are **separate executables** — use the file for the game you're actually running.
> The patch is keyed to the 1.3.0 Build ID; if yours differs, regenerate (see below).

---

## Install

**Emulator (Ryujinx / Eden / etc.)**

Drop the game's folder into the mod directory and enable it:

```
<emulator>/load/<TitleID>/NoTowerClause/exefs/<BuildID>.ips
```

- Ryujinx/Yuzu desktop: right-click game → *Open Mods Directory*.
- Eden (Android): *Add-Ons → Install* → point at the `BrilliantDiamond` or `ShiningPearl` folder (the one that
  contains `exefs`), then toggle it on.
- The `.ips` filename **must equal the Build ID**. Alternatively use `noclause.pchtxt`, which carries
  `@nsobid-<BuildID>` and self-matches.

**Real hardware (Atmosphère)**

```
sd:/atmosphere/contents/<TitleID>/exefs/<BuildID>.ips
```

---

## How it works (RE summary)

The clause/ban logic lives in **`Dpr.UI.UIBattleMatchingTeamSelect`** (the team-select UI the Tower
uses), methods `GetRegulations` / `GetRegulation` (three overloads). Per party member each method:

- reads a regulation flag byte: `[reg+0x2E]` = "no same Pokémon", `[reg+0x2F]` = "no same item";
- if set, calls a duplicate-finder whose `bool` (bit0 = a duplicate exists) is tested by the next
  `tbz/tbnz w0`;
- separately calls `Dpr.PokeRegulation.CheckLegend(species)` (`bool`, true = banned legendary).

Each relevant `bl <check>` is replaced with **`mov w0,#0`** (00 00 80 52) → "no violation / not banned".
8 sites: 3 species + 3 item + 2 legend.

The banned-species list itself is data — `int32[18]` in `global-metadata.dat` (file offset `0x666A32`,
the `<PrivateImplementationDetails>` "4DBCB2BA…" blob): dex 150,151,249–251,382–386,483,484,487,489–493.
You can clear that instead/as well, but this patch handles the ban in code so no romfs edit is needed.

**Dead ends (so you don't chase them):** `PokeRegulation.CheckBothPoke/CheckBothItem` have zero callers;
`PokeDupeChecker.*` is the anti-clone box flagger; `EvCmd_BTWR_SUB_CHK_ENTRY_POKE` is a `return 1` stub.

**Soul Dew is NOT banned** in the BDSP Tower — the regulation has no banned-item list, and Latias/Latios
aren't in the species list. (Older-gen "nullify" behavior is a separate engine matter, not a ban.)

---

## Regenerate for another version

`bdsp_tower_clause_repatch.py` and `re_tools/` are not in this repository (2026-12-09).

```
pip install capstone
python3 bdsp_tower_clause_repatch.py global-metadata.dat main_decompressed.bin <YOUR_BUILDID>
```

Inputs: your game's `global-metadata.dat` (romfs `Data/Managed/Metadata`, base-resident; any dump works)
and the **decompressed** `main` (LZ4-decompress the NSO0 segments to their mem offsets; text base 0 —
see `re_tools/nso_decompress.py`). It auto-locates the methods and reports the (should be 6) clause
sites. Legend sites are at the two `bl CheckLegend` calls inside `GetRegulations`/`GetRegulation`.

---

## Saves (important gotcha)

BDSP `SaveData.bin` (PKHeX `SAV8BS`):

- Size `0xEF0A4` for 1.3.0; first 4 bytes = revision (`0x34` = 1.3.0).
- A **byte at MyStatus+0x2B (file `0x79BDF`) is the version: `0`=Diamond, `1`=Pearl**.
- A 16-byte **MD5 integrity hash at `0xE9818`** over the whole file (the 16 bytes are zeroed, then the
  entire file is MD5'd, then the result is written back). The game rejects a save whose hash is wrong.

**Loading a Diamond save in Pearl (or vice-versa) = black screen on load.** If you convert a save between
versions, flip the version byte and recompute the MD5 (`SaveData_ShiningPearl_converted.bin` here is a
BD→SP example). Emulator save export/import wraps it as a zip with the single entry
`<TitleID>/SaveData.bin` (DEFLATE).

---

## Credits

Banlist research building on isleep2late / ABZB (ProjectPokemon thread 60041). Clause + legend code
patches reverse-engineered from the 1.3.0 binaries. Single-player / legally-dumped use.

---

## Catch every Pokemon (take-all, UNTESTED in game)

Every Pokemon of both versions can be caught in either game, and each one the other version would have
had keeps that version as its origin, so PKHeX calls it legal.

Two parts, both needed:

1. **ExeFS hook** (in the `.ips` above and in `catchevery.pchtxt`, 2 rows per game). `SetFromCapture`
   (`poketool_poke_memo`) sets the origin with `SetCassetteVersion(PmlUse.CassetVersion)`; the `bl` now
   goes through a routine (156 bytes, 180 since SPEARPILLAR) in main's .text padding (0x2CF6E00, after the live generator's rows)
   that reads the species (`CoreParam.GetMonsNo`) and, for the other version's exclusives (a 512-bit
   table, 32 species in Brilliant Diamond, 30 in Shining Pearl, now 37/35 with the RAMANAS and SPEARPILLAR legendaries below, the list PKHeX gates by version), passes
   the other version (48 <-> 49). Eggs, gifts, trades and every other species are untouched.
2. **RomFS tables**: `bdsp_catch_every.py` edits your own dumped `Dpr/scriptableobjects/gamesettings`
   (same file in both games) and `UnderGround/data/ugdata`. Needs UnityPy (1.7.43 was used).
   - `FieldEncountTable_d` gets Shining Pearl's exclusives and `FieldEncountTable_p` Brilliant
     Diamond's, on the same zone, list and level range as the other version (69 slots). The slot taken
     is a duplicate in that list, or a species the game still has elsewhere; nothing is lost.
   - Grand Underground: every `UgEncount_*` row and every `UgSpecialPokemon` row becomes both-version
     (rates = the higher of the two).
   ```
   python3 bdsp_catch_every.py <romfs>/Data/StreamingAssets/AssetAssistant/Dpr/scriptableobjects/gamesettings <romfs>/Data/StreamingAssets/AssetAssistant/UnderGround/data/ugdata
   ```
   Writes `.bak` copies, refuses files it does not recognise, and leaves an already-patched file alone.
   Put both files in the LayeredFS `romfs/` of each game.

Proof (host only): the patched routine was run in Unicorn for species 0-1024 in both games with the
game's own call site: exactly the 32/30 listed species switch version, every other species and the
retail code keep it. PKHeX legality: 84 of 84 placements (field slots and underground rows) are legal
with the other version as origin, and all 84 are illegal with the host version (negative control).
Re-applied to the clean 1.3.0 dump (decompressed main for the IPS; gamesettings and ugdata for the script): clean and result SHA-1 in `SHA1SUMS-unc-default.txt`.

Ramanas Park (RAMANAS block, 2026-12-09, UNTESTED in game): the hall's version doors now alternate on every entry, so each game reaches both its own rooms and the other version's (Brilliant Diamond also gets Articuno, Zapdos, Moltres and Lugia; Shining Pearl also gets Raikou, Entei, Suicune and Ho-Oh). Those 8 species were added to the catch-every table (BD 36 species, SP 34), so they carry the other version as origin; PKHeX's static encounters for them are at the same Ramanas locations (506/507) in both versions. `catchevery_hook.py` (below) holds the table; the unified `.ips`/`unc.pchtxt` are rebuilt from `catchevery.pchtxt`. Flag 3960 holds the door toggle.

Spear Pillar (SPEARPILLAR block, 2026-12-09, UNTESTED in game): once your own version's box legendary is caught, each Hall of Fame flips flag 3961, and the post-game Spear Pillar battle alternates between the other version's legendary and your own (Palkia in Brilliant Diamond, Dialga in Shining Pearl, at level 47 like retail). The overworld model stays your version's. The catch hook now also rewrites the met location for that one species to the other version's Spear Pillar (BD Palkia -> 217, SP Dialga -> 216, PKHeX's static encounter locations) besides flipping the origin. It needs the LEGENDS block (also in the unified default, and the builder now refuses SPEARPILLAR without it): retail never re-arms Spear Pillar once your own legendary is caught, and LEGENDS is what brings the battle back after each Hall of Fame; SPEARPILLAR only picks which species it is. Proof (host, Unicorn, 0-1024 species on the unified mains): BD 37/37 and SP 35/35 species flip, the location write happens only for Palkia/Dialga respectively, 0 errors. `block-sources/.../bdsp-u/tools/catchevery_hook.py <repo>` rebuilds the 180-byte routine (table + location rewrite) into `catchevery.pchtxt` (idempotent).

## Unified UNC default (UNTESTED in game, 2026-12-08)

Boot test (round 2, 2026-12-09): not possible on the build PC. It has no Switch emulator (only Azahar, melonDS and mGBA), so every BDSP block here is host-checked only (builder clean, 0 overlapping ExeFS bytes, every IPS/pchtxt/BPS re-applied to copies of the clean 1.3.0 dump with 0 errors).

One patch set per game holds every UNC feature. Built and checked on the host only.

| Part | Brilliant Diamond / Shining Pearl |
|---|---|
| `exefs/<BuildID>.ips` | Atmosphere: every ExeFS row below in one IPS32 (NoTowerClause and CatchEvery included) |
| `exefs/unc.pchtxt` | emulators: the same rows, one `//` section per feature: NoTowerClause, CatchEvery, LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS, LIVE core, REMATCH, REMATCH LIVE, ROAMERS, PCEVENTS. It replaces `noclause.pchtxt` and `catchevery.pchtxt` (same bytes) |
| `exefs/subsdk9` | the LIVE generator module (REMATCH and FACILITYHACKMONS teams are generated at battle start) |
| `romfs/Data/StreamingAssets/AssetAssistant/.../*.bps` | BPS over your clean 1.3.0 files: `Dpr/ev_script`, `Dpr/masterdatas`, `Pml/personal_masterdatas`, `DigFossil/dig/digfossilcontroller`; put each result at the same path in the LayeredFS romfs |
| `bdsp_catch_every.py` | still run for `gamesettings` and `ugdata` (different files, no overlap) |

Features: STARTERS, BOTHOPTIONS, GIFTS, RAMANAS, SPEARPILLAR, LINKEDGIFTS, LEGENDS, ROAMERS, ARCEUS, LEVEL255, EVTOTAL (1512), FACILITY255 and FACILITYHACKMONS (LIVE) at the Battle Tower, REMATCH (LIVE), GYMTEAMS, PCEVENTS, plus NoTowerClause and catch every. BDSP has no Restricted Sparring equivalent (the Battle Tower is its only solo facility).

REMATCH picks its row by the leader's won-rematch counter, not by the RNG: round = min(won, 5), levels 100/100/150/200/250/255, then 255. The fallback rows are `block-sources/shared/gymteams/data/<game>/ladder.json` (tier k = team k-1); the LIVE module replaces the party at battle start and keeps the row's level.

GYMTEAMS: the first fight of every Gym Leader, Elite Four member and Cynthia uses the MultiBot type-themed Hackmons team in `gym.json`, level 255.

Builder: `block-sources/switch/builders/postgame/switch-gen89/unify-bdsp-lgpe/bdsp-u` (`build_unify.sh`, one `BLOCKS+=` line per feature; run beside `bdsp-q8`, `caps` and `w5-live-l2`), then `unify/pkg_unify.py` and `unify/reapply.py`. SHA-1s are in `../SHA1SUMS-unc-default.txt` and, for this folder, `SHA1SUMS-unc.txt` (each line: patch SHA-1, file, clean SHA-1, result SHA-1).

## PCEVENTS: Mystery Gift delivery person (UNTESTED in game, 2026-12-09)

Part of the unified default above (ExeFS `// PCEVENTS` section plus the `Dpr/ev_script` and `Dpr/masterdatas` BPS). Built and re-applied to the clean 1.3.0 dump on the host only; not booted.

A new person stands in every Pokemon Center (17 centers, a free tile beside the nurse). Each talk hands over one random Wonder Card you have not received yet, until none remain, then the usual "no gifts" line. The cards are every BDSP distribution in PKHeX's database (`PKHaX/PKHeX.Core/Resources/legality/mgdb/wb8.pkl`, 18 cards), embedded byte-for-byte; the game's own Mystery Gift code turns each into its Pokemon, items, clothing or Grand Underground items, so OT, ID, ball, ribbons, met location and the official distribution date are the card's own and PKHeX sees a legal event.

| Card | Gift | Card | Gift |
|---|---|---|---|
| 9015 / 9016 / 9017 | Turtwig / Chimchar / Piplup Lv5 | 1201 | Arceus Lv100 |
| 9026 | Manaphy Lv50 | 1202 | Piplup Lv50 |
| 138 | Happiny Lv5 | 1701 | Manaphy Egg |
| 151 | Clefairy Lv15 | 1702 | clothing |
| 203 | Piplup Lv15 | 1703-1707 | item cards |
| 201 / 202 | Grand Underground items | | |

- Party full: the Pokemon goes to the first free box slot; no room anywhere: refused, nothing is marked.
- Items are ADDED with the game's own add-item script, one line per item; if the bag cannot take every item the person refuses and the card stays unclaimed.
- Grand Underground items are ADDED too; if the Underground bag cannot take one of them (`UgItemWork.IsAddItem`), the person refuses and the card stays unclaimed (round 2, 2026-12-09).
- A card counts as received if it was claimed here (flags 3930-3947) or (cards below 2048) through the real Mystery Gift menu, so nothing is given twice.
- How: the `_AK_LISNER_TRA` script command (unused in retail) now branches to a small routine placed over `Pml.DebugViewTable..cctor` (a debug-only static constructor no retail code reaches) that holds the code, the card table and the 18 cards. Script label `ev_is2l_pcev` in `common_scr`.

Builder: `PCEVENTS` in `bdsp-u/build_unify.sh` (`tools/pcevents.py`, `src/pcevents_bdsp.c`, needs clang/LLVM 18 for aarch64), then `unify/pkg_unify.py` and `unify/reapply.py`. `unify/purepy/deltalib.py` is a numpy-free copy of the BPS writer used when numpy is not installed (point `UNNERF_TOOLS` at it); it writes different but equivalent BPS bytes (same results).

## LINKEDGIFTS: no other-game save needed (UNTESTED in game, 2026-12-09)

Part of the unified default. Every gift BDSP gates on another game's save data or on a distribution now counts as enabled: the Floaroma Mew (Let's Go save) and Jirachi (Sword/Shield save), the Azure Flute / Arceus at Spear Pillar and Hall of Origin (Legends: Arceus save), and the Darkrai (Member Card, Newmoon Island) and Shaymin (Oak's Letter, Route 224 / Flower Paradise) events. Each `_SAVE_RENDOU_ENABLE` (7 sites) and `_IS_HAIHU_EVENT_ENABLE` (5 sites) result is set to 1 right after the check; every other retail condition (game clear, National Dex, holding the Member Card / Oak's Letter, already caught) still applies. The Member Card and Oak's Letter themselves come from the PCEVENTS person (cards 1707 and 1706). The Pokemon are the game's own static encounters and gifts, so they match PKHeX's BDSP encounter data.
