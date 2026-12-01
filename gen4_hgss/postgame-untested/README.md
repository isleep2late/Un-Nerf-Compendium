# Gen 4 - Pokemon HeartGold / SoulSilver: post-game draft (source only)
**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

Written as script changes in a copy of pret pokeheartgold (104 script files), assembled and swapped into the script
archive of the Un-Nerf ROM made by `../hgss_unnerf.py`. Each replaced member was checked first: its pristine source
assembles byte for byte to the retail member. The build passed with no errors or warnings. Nothing was played.

**No patch file is shipped here.** The draft line produced only whole rebuilt ROMs (and those come out trimmed to
126649544 bytes, because ndspy does not pad), no difference patch. Full ROMs cannot go in the Compendium, so this
folder holds the source diff and the build scripts that produce the ROM from your own dump.

## What it does after the Champion (FLAG_GAME_CLEAR 0x964)

From each map's on-entry script:
- **54 item balls come back**: the 21 single-copy TM balls and every Rare Candy, PP Up, PP Max, HP Up, Protein, Iron,
  Calcium, Zinc and Carbos ball.
- **20 TM givers give again** (Pryce gets a new re-give branch). Falkner gives TM51 once per visit.
- **Elm gives a Master Ball** again, once per visit.
- **Legendaries and statics come back** on every entry, mirroring the game's own Hall of Fame respawn but regardless
  of capture: Mewtwo, Articuno, Moltres, Zapdos, Ho-Oh, Lugia, Sudowoodo, the Red Gyarados, Snorlax, Suicune, Rayquaza,
  Groudon/Kyogre, the Pewter Latios/Latias; Raikou, Entei and the roaming Lati are re-created.
- **Event triggers**: the Spiky-eared Pichu scene with any Pichu/Pikachu/Raichu lead, the Celebi time-travel scene with
  any Celebi lead, all 15 Arceus checks with any Arceus.
- **The deliveryman** gives, one per talk: Enigma Stone (opens Steven's house), Celebi Lv 30, Jirachi Lv 5, a Manaphy
  Egg, Arceus Lv 80 (Arceus can be switched off in `source/src/postgame.inc`). These four Pokemon are **new
  placements** and not fateful encounters.

## Files (all in `source/`)

| File | What |
|---|---|
| `pokeheartgold-scr_seq-postgame.diff` | git diff of the 104 changed script files against pret pokeheartgold 1bb969ba7 |
| `src/postgame.inc` | the post-game macros and flags (copied to `asm/macros/postgame.inc` in the tree) |
| `tools/apply_postgame.py` | re-applies every edit to a pristine pret tree (safe to rerun); `tools/data/` holds its tables |
| `tools/gen_msg_headers.py`, `tools/asm_script.sh` | the light script toolchain |
| `tools/build_rom.py` | swaps the assembled scripts into the archive with ndspy 4.2.0 |
| `build.sh` | the full build; `changed_scripts.txt`, `apply_report.txt` |
| `SHA1SUMS-of-built-roms.txt` | the SHA-1 of the ROMs this build produced |

To build: run `../hgss_unnerf.py` on your clean dump, apply the diff (or run `apply_postgame.py`) to pret
pokeheartgold 1bb969ba7, then run `build.sh` with its paths pointed at your files. It needs arm-none-eabi binutils,
the pret script tools and ndspy 4.2.0.

## Input (exact), output

| | file | SHA-1 | CRC32 |
|---|---|---|---|
| HeartGold input | `Pokemon - HeartGold Version (USA).nds` | `4fcded0e2713dc03929845de631d0932ea2b5a37` | `C180A0E9` |
| HeartGold Un-Nerf (base) | output of `../hgss_unnerf.py` | `93f950590eff7bb492c10853d87998b1d668399e` | `D46A71ED` |
| HeartGold built | Un-Nerf + post-game (126649544 bytes) | `efb8d579ad8f75e70c75b6e2c5cc68501dc31e83` | `193a6650` |
| SoulSilver input | `Pokemon - SoulSilver Version (USA).nds` | `f8dc38ea20c17541a43b58c5e6d18c1732c7e582` | `D8EA6090` |
| SoulSilver Un-Nerf (base) | output of `../hgss_unnerf.py` | `587ecbb100f4e92528d3aa6e3a4b2f4ac7ded8f0` | `37C7A6BF` |
| SoulSilver built | Un-Nerf + post-game (126649544 bytes) | `74352ebe399ce8fbc008ae8ebec7ff5916982978` | `63e2c0e6` |

## Known uncertainties and things not written (from the build report)

- New placements: Celebi, Jirachi, Arceus, Manaphy; the levels are the builder's picks. Arceus was supposed to come by
  transfer from Platinum (ruling R8), so it is behind a switch.
- The Manaphy Egg met location (gift offset 9, guessed "Traveling Man") is not verified.
- The roamer status meaning (1 caught, 2 defeated) was read from assembly, not verified.
- The five gift flags and the once-per-visit flag are not used by name anywhere; a numeric use in un-decompiled
  assembly is still possible.
- 12 item balls belong to maps that share a common script (89 maps), so they come back more often than "re-enter its
  own map". Those script files are also rewritten with LF line endings (cosmetic).
- Side effects of the native respawns: Lance reappears after each Red Gyarados battle; the Groudon/Kyogre capture
  replays the hiker walk-in; Sudowoodo blocks Route 36 again.
- Whitney, Jasmine and the Radio Tower woman give without a bag-space check (retail behaviour).
- Not written: Power Plant TM57 (story scene; its ball does come back), Clair's TM24, the Rocket HQ Electrodes, the
  Sinjoh trio choice and Spiky Pichu gift repeats, hidden items, TM42, the Pokewalker courses, an xdelta or BPS patch.
