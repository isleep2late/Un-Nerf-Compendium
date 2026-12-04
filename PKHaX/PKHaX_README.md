# PKHaX — save editor add-ons (Gen 1 sprite/typing, Gen 3 any-ability, ROM hack saves)

PKHeX, rebuilt as **PKHaX**, with these hackmons features for this compendium's projects:

- **Gen 1 (RBY):** give any Pokémon any **sprite** (desynced from its real species) and any
  **typing** (mono/dual) — the PikaSav feature, now native to PKHeX and round-trip safe.
- **Gen 3 (RSE/FRLG):** **any ability on any Pokémon** (pairs with the Emerald un-nerf ROM patch).
- **Gen 3 Deoxys forms:** select any of the four forms (Normal/Attack/Defense/Speed) with the
  correct per-form base stats and sprite (stored in PK3 `0x1F`; pairs with the Emerald engine patch).
- **Gen 1/2 "No Move":** the glitch move ID `0x00` as a selectable entry in the move dropdowns
  for Gen 1 and Gen 2 saves — distinct from `(None)`. In Gen 1 it is Fissure's animation, 102
  power, glitch type, 81/256 accuracy (Yellow); in Gen 2 it is a Rapid Spin animation, glitch
  type, ~20% accuracy Toxic-effect move (power 5 in Gold/Silver, 9 in Crystal). It writes the raw `0x00` move byte with your chosen PP kept intact
  (slots holding it are not compacted away like empty slots), so the save loads on real hardware
  with the corrupted move selectable from the FIGHT menu.
  **It must be in move slot 1 to be usable in-game:** the Gen 1 FIGHT menu treats a `0x00` move
  byte as the end of the move list, so a No Move in slots 2-4 is unreachable (and hides every
  move after it). With it in slot 1 all four menu rows display as `-` and only the first row
  (No Move itself) is selectable; moves in slots 2-4 are hidden while it is equipped. If the
  move hits without KOing the target, the game may freeze (its garbage effect byte jumps into
  Echo RAM) — save first.
- **Gen 1 save corrupter (Any% 2-swap):** `Tools > Corrupt Gen 1 save (Any% 2-swap)...` writes a
  timestamped backup, then patches the file exactly as it is on disk (byte-identical to the standalone
  `corrupt-save-gen1.py`): party count 255, valid checksum — the starting point of the Any% 2-swap route.
  The Trainer ID is never touched; unsaved editor changes are not included (export first). Desktop,
  Android and iOS. See below.
- **ROM hack saves (beta):** add a hack's ROM, or its patch plus your own clean game, under
  `File > ROM hacks...`; PKHaX reads the hack's tables from your file and opens its saves with the hack's
  names. Saves of a few exact hack ROMs can be written. PKHaX downloads no ROM or patch, and no ROM is copied. What was
  measured, what is read-only and what is NOT VERIFIED is in the main README, [ROM hack saves (beta)](../README.md#rom-hack-saves-beta).
- **Enigma Berry editor (Gen 3):** `Enigma Berry (e-Reader berry record)...` in the Gen 3 Misc editor.
  The form has not been seen on a screen yet: NOT VERIFIED. See the main README, [Enigma Berry editor (Gen 3)](../README.md#enigma-berry-editor-gen-3).

Built on **upstream PKHeX release `26.12.02` @ `2a98ea6c4` (2026-12-02)** (the tag's commit as fetched from
github.com/kwsch/PKHeX on 2026-12-04). The older PKHaX edits are tagged with a `// PKHaX` comment, so `grep -r "// PKHaX"` lists
those. The edits made to `PKHeX.Core` for the ROM hack library carry no tag: they are listed in
`PKHAX_HOOKS.txt`. The new folders (`PKHaX.Hacks`, `PKHaX.Patching`, `../PKHaX-Linux`) are PKHaX's own code
and carry no tag either.

## What's in this folder
- `PKHaX_win-x64_net10.zip` — ready-to-run Windows build (`PKHaX.exe` and `PKHeX.exe`, the same file).
  Unzip and run **`PKHaX.exe`**. The name ending in `HaX` turns on illegal-edit mode (title bar shows
  "PKHaX"). Requires the **.NET 10 Desktop Runtime** (https://dotnet.microsoft.com/download/dotnet/10.0).
  Not run on Windows yet: NOT VERIFIED. It does not work under Wine 9.0 (any menu stops it).
- `PKHEX_PIKASAV_CHANGES.md` — full documentation of every code change and why.
- Full modified PKHeX source tree. Build with `build_pkhax.sh` or `build_pkhax.bat` (see "Building").
- `PKHaX.Hacks/` — the ROM hack library: reads a hack's tables and save format from the ROM, opens hack
  saves, and holds the write gate (`Saves/WriteGate.cs`) and the list of hack saves that may be written
  (`Saves/EngineAcceptance.cs`). `PKHaX.Hacks.Tests/` — its tests.
- `PKHaX.Patching/` — the IPS, UPS, BPS and xdelta readers used when you add a hack as a patch.
- `PKHAX_SOURCE.txt` — the export manifest: the isleep2late Files commit, the PKHeX version and a sha256
  for every exported file.
- `PKHAX_HOOKS.txt` — the places where `PKHeX.Core` was changed for the ROM hack library (one row each:
  file, symbol, a text the symbol must still contain). `PKHaX.Hacks.Tests/HookAnchorTests.cs` checks them.
- `RELEASE-ASSETS.txt` — one row per file on the rolling PKHaX release: name, sha256 (or `-` when there is no
  proven build yet) and how it is made.

## Where the code comes from
`PKHeX.Core`, `PKHaX.Hacks`, `PKHaX.Hacks.Tests`, `PKHaX.Patching`, `PKHAX_HOOKS.txt` and `../PKHaX-Linux` are
exported from isleep2late Files, and the export writes `PKHAX_SOURCE.txt`. Do not edit them here: `tools/compendium/check-pkhax.sh` in isleep2late Files (not in this repo) compares them
byte for byte with `PKHAX_SOURCE.txt` and fails on any change. Change them in isleep2late Files and export
again.

## Building
All versions need the **.NET 10 SDK**.

**Windows (`PKHaX.exe`).** From this folder (`PKHaX/`). On Linux: `bash build_pkhax.sh` (it installs a .NET 10 SDK to `~/.dotnet` if
none is found). On macOS: UNTESTED (no recorded run). On Windows: `build_pkhax.bat` (UNTESTED: no recorded run). Both refuse to
build unless `PKHAX_SOURCE.txt` names an isleep2late Files commit, and both stamp the build with it
(`-p:SourceRevisionId=is2l.<commit>`). The output is
`PKHeX.WinForms/bin/Release/net10.0-windows/win-x64/publish/PKHaX.exe` (and `PKHeX.exe`). It needs the .NET 10
Desktop Runtime. Neither script makes the zip: zip `PKHaX.exe` and `PKHeX.exe` by hand. On every push to
`main`, `.github/workflows/update-release.yml` uploads the zip committed in this folder (and the `PKHaX.exe`
inside it) to the PKHaX release.

**Linux (`PKHaX-linux-x64.tar.gz`).** From the repo root:

```
dotnet publish PKHaX-Linux/PKHaX.Linux.csproj -c Release -r linux-x64 --self-contained true -p:PublishSingleFile=true -p:IncludeNativeLibrariesForSelfExtract=true -o <publish folder>
bash PKHaX-Linux/packaging/package.sh <publish folder> PKHaX-linux-x64.tar.gz
```

This was not run from the Compendium: UNTESTED. It passes no `SourceRevisionId`, so the result is fine for
your own use but is not a release build. The release tarball is made with `./build.sh pkhax-linux` in
isleep2late Files (stamped, then checked). It is attached to the release by hand.

**Android (`PKHaX.apk`).** From this folder: `bash ../PKHaX-Mobile/build-android-local.sh` (needs `~/.dotnet`, `~/Android/Sdk`
and Java) gives a debug-signed APK for your own phone. The release APK must also be built with
`-p:SourceRevisionId=is2l.<commit>` and signed with the existing release key, so phones upgrade in place; it
is attached to the release by hand.

**iOS (`PKHaX-unsigned.ipa`).** Only on macOS: `.github/workflows/build-mobile.yml` builds it on a hosted
macOS runner and uploads it as a workflow artifact, not to the release. No iOS build from this source has
been made yet: NOT VERIFIED.

**Tests.** From this folder: `dotnet test PKHaX.Hacks.Tests/PKHaX.Hacks.Tests.csproj -c Release` (657 of 657
passed on this library code, in an earlier export of it), plus the Core tests in `Tests/`.

## Using it
1. Unzip, run `PKHaX.exe`, open your save (`File > Open`, or drag it in).
2. **Gen 1:** click a Pokémon. On the main tab (under Catch Rate) you'll see **Sprite**, **Type 1**,
   **Type 2** drop-downs. Set the sprite to any species/glitch index and the two types freely
   (equal = mono, different = dual). Hovering a box slot shows the data species, the sprite, and the
   exact typing. Set, then save.
3. **Gen 3:** the Ability drop-down lists every ability; pick any one and save.
4. **A ROM hack's save:** add the hack under `File > ROM hacks...` first, then open the save. The steps and
   what can be written are in the main README, [ROM hack saves (beta)](../README.md#rom-hack-saves-beta).

## Quick facts
- Gen-1 idea & data layout credit: **PikaSav**. Gen-1 type bytes use Gen-1's own values (not modern
  type indices).
- Known limit: the Gen-1 sprite desync is stored in the save's list header, so it persists in-save
  but not across single `.pk1` export/import (same as PikaSav).

## Gen 1 save corrupter (Any% 2-swap)
`Tools > Corrupt Gen 1 save (Any% 2-swap)...` (enabled when a Red/Blue/Yellow save that lives as a plain
raw 32 KiB file on disk is loaded — not one opened out of an emulator save state). It does exactly what the
standalone `corrupt-save-gen1.py` does, byte for byte, **to the file as it is on disk**, on both the
international and the Japanese layout:

| | International | Japanese |
|---|---|---|
| Party count byte (`SAV1Offsets.Party`) → `0xFF`, and the species-list terminator right after it → `0xFF` | `0x2F2C` / `0x2F2D` | `0x2ED5` / `0x2ED6` |
| Checksum byte (`SAV1Offsets.ChecksumOfs`) = bitwise NOT of the byte sum over `[OT, ChecksumOfs)` | `0x3523` (sum over `0x2598..0x3522`) | `0x3594` (sum over `0x2598..0x3593`) |
| Trainer ID (`SAV1Offsets.TID16`) — **never modified** | `0x2605` | `0x25FB` |

- **What gets corrupted is the file exactly as it is on disk** (desktop) / **exactly as it was opened or last
  saved back** (mobile). The bytes are read from the file, the three bytes above are patched, nothing else is
  touched — byte-identical to running `corrupt-save-gen1.py` on the same file (measured with `cmp` on a real
  Blue and a real Yellow save: identical output, identical backups).
- **Unsaved editor changes are NOT included.** The editor's in-memory save is never serialised by the
  corrupter. If the editor has unsaved edits the confirmation prompt says so in plain words; cancel, export
  the save first (`File > Export SAV...` on desktop, "Save changes to file" on mobile), then corrupt.
  Why: `SaveFile.Write()` re-packs the party and box lists and rewrites the checksum, and its output is not
  byte-identical to the file even for an unedited save (measured: 6 bytes on a real Blue save, 112 on a real
  Yellow save, and two consecutive `Write()` calls on that Yellow save differ by 10,922 bytes). Corrupting a
  re-serialised save would therefore not be "the file with three bytes changed"; corrupting the disk bytes is.
- **Backup first, always.** Before anything is written, the file on disk is copied to
  `<file>.bak-YYYYmmdd-HHMMSS` (desktop; never overwrites an existing backup). If the copy fails, nothing is
  corrupted. On mobile the bytes exactly as opened are written to the app's `backups/` folder and offered
  through the share sheet.
- **Sanity check:** the Trainer ID in the file on disk must equal the Trainer ID of the loaded save; if the
  file has been replaced since it was opened, the corrupter refuses and changes nothing.
- **The corrupted file is the Any% 2-swap starting point.** In game: CONTINUE, then START > POKEMON,
  never move the cursor past index 54, swap slot 7 with 21, then 20 with 22, mash B.
- **TID high byte `$40` is needed for the route — the corrupter does not set it.** Set the Trainer ID
  on the Trainer Info tab, export the save, and only then corrupt; the corrupter leaves whatever is on disk.
- **PKHaX cannot reopen the corrupted file** (`SaveUtil` rejects a party count above 20/30 as "not a
  save"), so after corrupting, the editor keeps the pre-corruption save loaded; the backup is the file
  to reopen for further editing.
- Yellow needs no special handling: the Gen 1 layout is identical across Red, Blue and Yellow at every
  offset touched (verified on a real Yellow save — stored checksum `0x39` matched the computed one, and a
  full run took party 1 → 255 with a valid checksum). The only gate is the 32 KiB size.
- Implementation: `PKHeX.Core/Saves/Util/Gen1SaveCorrupter.cs` — `ApplyInPlace(raw, offsets)` is the
  whole corruption; `CorruptFileOnDisk(path, offsets, expectedTID16)` is what the desktop menu item calls
  (read, check, backup, patch, write; returns the backup path); mobile calls `ApplyInPlace` on its private
  copy of the opened bytes. `IsApplied` / `IsChecksumValid` for checks; the checksum routine is
  `SAV1.GetRBYChecksum`, shared with `SAV1` itself. There is deliberately no "corrupt the `SaveFile`
  object" API. Tests: `Tests/PKHeX.Core.Tests/Saves/Gen1SaveCorrupterTests.cs` (the expected bytes are
  computed in the test from the constants above, independently of the corrupter; includes a regression test
  showing `Write()` re-serialisation differs from the disk bytes while `ApplyInPlace` changes exactly three, and
  one for the mobile contract: a copy taken before `SaveUtil.GetSaveFile` stays equal to the opened bytes after
  OT/money/party edits and a `Write()`, which all land in the aliased array).

## Shiny helpers and Space World additions (UNTESTED, 2026-12-01)
**UNTESTED: none of this has been tried on a real save.** It compiles and the existing tests pass; that is all.
The menu entry and the window titles say "(untested)", and the first use shows one plain sentence saying so.
Ported from the is2l v1.0.4 helpers.

- `Tools > Shiny helpers (untested)...` (desktop only). Before the window opens, the save file on disk is copied to
  `<file>.bak-YYYYmmdd-HHMMSS`; if that copy fails the window stays closed. Changes are made on a copy of the save
  and only reach the editor when you press Save; File > Export SAV writes them to disk as usual. Tabs appear only
  for the games they apply to:
  - **Shiny start (Cute Charm), Gen 4:** picks a Trainer/Secret ID pair for a Cute Charm group and adds a legal
    Cute Charm lead. It is added, never replaced: party slot 1 with the others moved down, else the first free PC
    slot; when both are full it refuses and changes nothing.
  - **Shiny Charm** (B2W2, XY, ORAS, SM, USUM) and **Charm Power** (B2W2 Entralink levels, Pass Orbs): items are
    only added; a full pouch is refused with a message.
  - **Shiny egg next** (SM/USUM, writes only the daycare seed) with a read-only "Check my egg".
  - **Wormhole shiny** (USUM): sets one flag.
  - **Make shiny** for a party or box Pokemon: a new PID first, then a rebuild from its encounter; refuses a
    shiny-locked one unless "Allow not legal" is ticked.
- **Space World '97 editor:** a held-item picker, a "Judge as" legality guide (Native / Debug / Hacked / Blocked),
  a "Demo cleared" marker, SHINY in the stats line, and a `Box, bag, Pokedex... (untested)` window (box add and
  edit, bag and key-item add that never replaces and refuses when full, money, badges, Pokedex register and fill).
  When any of these is used, Save first writes a timestamped `<file>.bak-YYYYmmdd-HHMMSS` and saves nothing if it cannot.
  The box is not shown for English-patch files (their box layout is not known). The Pokedex follows the party block,
  so it is read at the language's own offset.
- Open questions: the "Demo cleared" bytes (`UNRF` at 0x3FF0) are a placeholder until the Un-Nerf ROM patch picks
  its own; the box checksum at 0x7FFC is assumed to use the demo's checksum; the Gen 7 egg seed draw order and the
  wormhole flag were never checked on a console.
- Code: `PKHeX.Core/PKHaX/Shiny/`, `PKHeX.Core/SpaceWorld/SW97Save.Extras.cs`, `SW97Legality.cs`, `SW97Items.cs`,
  `PKHeX.WinForms/Subforms/SAV_ShinyHelpers.cs`, `SAV_SpaceWorldMore.cs`, `PKHaXUntested.cs`. Mobile and Linux build
  against the same PKHeX.Core but have no screens for these yet.

## Un-Nerf rules and flags (UNTESTED, 2026-12-03)
**UNTESTED: none of this has been tried on a real save, a phone or a Linux desktop.** All three versions (Windows,
Linux, Android) compile; that is all.

A save made in an Un-Nerf patched game can hold things a retail game cannot: levels above 100, more than 510 EVs in
total, and the flags and counters the Un-Nerf blocks write. PKHaX keeps the retail limits for a save until you allow
more for that save. Nothing about this is written into the save: the choice for each save is kept in PKHaX's own data
in `unnerf-save-rules.json`, next to `PKHaX.exe` on Windows, in `~/.local/share/pkhax/` on Linux and in the app's own
data on Android. A save is recognised by its game, generation, Trainer ID, Secret ID and trainer name, so two files of
the same trainer in the same game share one choice.

**Where it is.** Windows: `Tools > Un-Nerf rules and flags...` (enabled once a save is open). Linux: the
**Un-Nerf rules and flags** button in the top bar, which shows or hides the panel (enabled for a normal game save).
Android: the **Un-Nerf rules and flags** button on the main page, shown when a save is open.
Which saves get the rules: Windows, every save that opens in the main editor (save states included); Android, normal
game saves and saves read out of an emulator save state; Linux, normal game saves only. A ROM hack's own save format
and Space World '97 saves have none.

**The question, asked once per save.** When a save is opened, PKHaX looks at it. If nothing in it needs a patched
game, the retail limits apply and nothing is asked. If it finds a Pokémon with experience past level 100, a Pokémon
with an EV total above 510 (Gen 3 and later), or an Un-Nerf flag or counter that is set, it asks:
"This save looks like it comes from an Un-Nerf patched game, but a hacked retail save can look the same. Turn on ...
for this save? The answer is remembered for this save." with what it found underneath. Until you answer, the retail
limits stay.
- Windows: a Yes/No message box right after the save opens.
- Android: a pop-up "Un-Nerf patched save?" with **Yes, turn on** and **No, keep retail**, after the save opens (also
  after you answer which ROM hack a save belongs to).
- Linux: no pop-up; the question and the **Yes, turn on** / **No, keep retail** buttons sit in the question area under
  the file name, until you answer.

**Yes, turn on** turns on exactly the switches for what was found (level 255, the lifted EV total, the Un-Nerf events)
and stores that for this save. **No, keep retail** stores "keep the retail limits" for this save. Either way the save is
not asked about again. **Back to automatic** forgets the stored answer, so the question comes back (in the window
straight away, and on the next open).

**The window.** It shows the save's game and generation, the rules now in force, why (what was found, or "Set by
hand"), the same question with the same two buttons while it is unanswered, and three switches:
- **Level 255:** the level can go past 100. In Gen 3 and later the top is 255; in Gens 1-2 it stops where the game's
  three-byte experience runs out, which depends on the growth rate. Above 100 the experience follows the patched
  game's table. For the Gen 3 hacks Heart & Soul, Lazarus, Seaglass, SoulGold GBA and Elite Redux, a different
  experience table is used when the hack is recognised by name (see "Which hack" below).
- **EV total lifted** (Gen 3 and later; greyed out for Gens 1-2, which have no EV total): each stat can go to 255 in
  Gens 3-5 or 252 in Gens 6-9, and the total to six times that.
- **Un-Nerf events:** whether the save is treated as having the Un-Nerf events. It changes no editor limit; the flag
  list below can be read and set whether it is on or off.
Changing any switch stores your own setting for this save in place of the question's answer. With all three off the
editor behaves exactly as for a retail game. On Android **Back to automatic** is enabled only when something is stored;
on Windows and Linux it is enabled whenever a save is open.

**The Un-Nerf flag group.** Below the switches: the flags and counters the Un-Nerf blocks write that this save's game
keeps, grouped, each with its value (`SET`/`CLEAR`, a number, or `-` when it cannot be read in this save) and a detail
line (its number, "unverified" when it comes from the patch sources and was never read back from a real game, the
block and lane, and a note). A flag has **Set / clear** (on Windows a double-click also toggles it); a counter has a
number and **Set value** (Windows) or **Set** (Linux, Android), kept between 0 and the counter's largest value. A write
changes the save in PKHaX only: save the file to keep it (`File > Export SAV...` on Windows, **Save changes to file** on
Android, **Save Changes Back** on Linux). On Linux a write is refused when the file cannot be written back.

**Which hack.** Some rows exist only in one hack's build (Radical Red, Unbound, Heart & Soul and others), and five Gen 3
hacks use their own experience table. PKHaX picks them from a text made of:
- Windows: the ROM hack added under `File > ROM hacks...` that this save was opened with (its key and name), then the
  save's folder name and file name;
- Linux: the same: the hack it was opened with, then the folder name and file name;
- Android: the hack it was opened with, then the file's name as the picker shows it (no folder).
A hack-only row is shown when that text contains the hack's short key (for example `radical-red`, `unbound`,
`heart-and-soul`). So for a save of a hack you have not added, put the hack's key in the save's file or folder name, or
add the hack first. A save that matches no hack shows the rows every version has.

**What the editor does with the rules.** The level box accepts 1 up to the top above (100 with Level 255 off). In
`PKHaX.exe` (illegal-edit mode) and on Android with **Illegal edits (HaX)** on (the default) the level box still takes up to 255. The EV
boxes and total follow the switch: on Windows the EV total turns invalid past the current limit and its tooltip gives
what remains; Android shows "EVs — max N each, T total" over the EV boxes; Linux shows a line under the fields with the
level range, the EV limits and the current total, and refuses a level or a single EV outside them. The legality check reports a level
above 100 or an EV total above 510 as "allowed by Un-Nerf" (a warning, not an error) while that switch is on.

- Open questions: nothing above was seen on a screen; the reading of the flag rows, the levels 101-255 and the EV limits
  have not been checked against a save from a patched game in any of the three versions.
- Code: `PKHeX.Core/PKM/Util/UnNerfRules.cs`, `PKHaX.Hacks/UnNerf/` (`UnNerfSaveRules.cs`, `UnNerfFlagAccess.cs`,
  `UnNerfSaveFlags.cs`, `save-flags.json`), `PKHeX.WinForms/Misc/UnNerfSession.cs`, `MainWindow/Main.UnNerf.cs`,
  `Subforms/SAV_UnNerf.cs`; `../PKHaX-Linux/Session/LinuxUnNerf.cs`, `Views/UnNerfView.cs`, `Views/MainWindow.cs`;
  `../PKHaX-Mobile/src/Services/UnNerfSession.cs`, `Views/UnNerfPage.cs`, `Views/MainPage.xaml.cs`.

## Re-basing onto a newer upstream PKHeX
**The re-base is now done in isleep2late Files, then exported here.** `PKHeX.Core` and the ROM hack folders
come from there, so a re-base done in this tree makes `check-pkhax.sh` fail, and `export-pkhax.sh` (both in `tools/compendium/` of isleep2late Files) refuses any
PKHeX version other than the one its map names (26.12.02 today). The method and the traps below still apply
to that copy.

This tree carries `upstream` → `https://github.com/kwsch/PKHeX`, but it shares no git history with
upstream, so `git merge upstream/master` does not work. The working method is a recorded-base
diff-apply: take the base commit recorded in the "Built on" line above, then

```
git fetch upstream
git diff --binary <recorded-base>..upstream/master | git apply --3way --directory=PKHaX
bash build_pkhax.sh            # rebuild; produces PKHaX.exe
```

**`--binary` is not optional.** A plain `git diff` describes a binary file only as
`Bin 3410 -> 3472 bytes` with no blob data, so `git apply` refuses it with *"cannot apply binary
patch ... without full index line"* and changes NOTHING. `git apply` does return 1, but the failure
is silent in EFFECT: the tree is untouched, so the `// PKHaX` tag count still matches, the tests
still pass, and the sync looks complete when nothing happened. The 2026-08-29 sync
(`74b88906e` -> `e15d2467b`) was **entirely** two `.pkl` resources, so without `--binary` it would
have applied nothing at all. Always confirm the sync moved something:

```
git status --porcelain          # must list the files the upstream diff claimed
```

A second trap worth knowing: changing a `.pkl` resource under an incremental build can leave the
test assembly stale, which produced one non-reproducing `SimulatorGetEncounters` failure here.
If a test fails right after a resource sync, delete `Tests/PKHeX.Core.Tests/{bin,obj}` and re-run
before believing it.

Afterwards verify every `// PKHaX` tag survived (`git grep -c "// PKHaX" -- '*.cs'` before and
after should match), run the Core tests and `PKHaX.Hacks.Tests` (its `HookAnchorTests` fail if a hook in
`PKHAX_HOOKS.txt` was lost), and update the "Built on" line above to the new upstream
commit — future syncs diff from whatever is recorded there.
