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
NoTowerClause_BrilliantDiamond/exefs/
    94CEAE325C205C4B9D6F7235552F28FD.ips   (IPS32, 8 records)
    noclause.pchtxt                        (IPSwitch pchtxt, self-IDs via @nsobid)
NoTowerClause_ShiningPearl/exefs/
    38F59CBDA2EB9C44B72F94C4D25935A2.ips
    noclause.pchtxt
bdsp_tower_clause_repatch.py               (regenerate for any game version)
re_tools/                                  (RE tooling: NSP/NSO extractors, disasm, clean masterdatas)
SaveData_ShiningPearl_converted.bin        (helper: a BD save converted to SP, see "Saves" below)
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
- Eden (Android): *Add-Ons → Install* → point at the `NoTowerClause_<Game>` folder (the one that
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
   goes through a 156-byte routine in main's .text padding (0x2CF6E00, after the live generator's rows)
   that reads the species (`CoreParam.GetMonsNo`) and, for the other version's exclusives (a 512-bit
   table, 32 species in Brilliant Diamond, 30 in Shining Pearl, the list PKHeX gates by version), passes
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

Not covered: the version-exclusive static legendaries (Dialga/Palkia, Ramanas Park slates).

## Unified UNC default (UNTESTED in game, 2026-12-08)

One patch set per game holds every UNC feature. Built and checked on the host only.

| Part | Brilliant Diamond / Shining Pearl |
|---|---|
| `exefs/<BuildID>.ips` | Atmosphere: every ExeFS row below in one IPS32 (NoTowerClause and CatchEvery included) |
| `exefs/unc.pchtxt` | emulators: the same rows, one `//` section per feature: NoTowerClause, CatchEvery, LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS, LIVE core, REMATCH, REMATCH LIVE, ROAMERS. It replaces `noclause.pchtxt` and `catchevery.pchtxt` (same bytes) |
| `exefs/subsdk9` | the LIVE generator module (REMATCH and FACILITYHACKMONS teams are generated at battle start) |
| `romfs/Data/StreamingAssets/AssetAssistant/.../*.bps` | BPS over your clean 1.3.0 files: `Dpr/ev_script`, `Dpr/masterdatas`, `Pml/personal_masterdatas`, `DigFossil/dig/digfossilcontroller`; put each result at the same path in the LayeredFS romfs |
| `bdsp_catch_every.py` | still run for `gamesettings` and `ugdata` (different files, no overlap) |

Features: STARTERS, BOTHOPTIONS, GIFTS, LEGENDS, ROAMERS, ARCEUS, LEVEL255, EVTOTAL (1512), FACILITY255 and FACILITYHACKMONS (LIVE) at the Battle Tower, REMATCH (LIVE), GYMTEAMS, plus NoTowerClause and catch every. BDSP has no Restricted Sparring equivalent (the Battle Tower is its only solo facility).

REMATCH picks its row by the leader's won-rematch counter, not by the RNG: round = min(won, 5), levels 100/100/150/200/250/255, then 255. The fallback rows are `block-sources/shared/gymteams/data/<game>/ladder.json` (tier k = team k-1); the LIVE module replaces the party at battle start and keeps the row's level.

GYMTEAMS: the first fight of every Gym Leader, Elite Four member and Cynthia uses the MultiBot type-themed Hackmons team in `gym.json`, level 255.

Builder: `block-sources/switch/builders/postgame/switch-gen89/unify-bdsp-lgpe/bdsp-u` (`build_unify.sh`, one `BLOCKS+=` line per feature; run beside `bdsp-q8`, `caps` and `w5-live-l2`), then `unify/pkg_unify.py` and `unify/reapply.py`. SHA-1s are in `../SHA1SUMS-unc-default.txt`.
