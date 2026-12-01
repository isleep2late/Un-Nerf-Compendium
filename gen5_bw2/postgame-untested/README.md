# Gen 5 - Pokemon Black 2 / White 2: post-game draft (patch tool)
**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

The patch tool ran to the end on copies of both games and every output ROM re-opened and re-parsed. Black 2 and White 2
get identical script archives. Nothing was booted or played.

**No difference patch is shipped.** The draft produced only whole rebuilt ROMs. Instead this folder holds the patch
tool, `gen5_postgame.py` (Python 3 standard library only), which you run on the Un-Nerf ROM you made from your own dump
with the tools one folder up. It is the same tool as in `../../gen5_bw/postgame-untested/`.

## What it does after the Champion (flag 0x0960)

- **Recurring legendaries** on every zone entry, matching the game's own post-Hall-of-Fame respawn but regardless of
  capture: Cobalion, Virizion, Terrakion, Volcarona, Regirock, Regice, Registeel, Regigigas, the Nature Preserve
  Haxorus, the Seaside Cave Crustle, Reshiram/Zekrom at Dragonspiral (state 2), Kyurem at Giant Chasm; Uxie, Mesprit,
  Azelf, Cresselia and Heatran (their "presence" or item prompt plays again); Latias/Latios (Dreamyard chain reset).
- **New placements**: Victini Lv 15 (Liberty Garden basement), Keldeo Lv 10 (Pledge Grove rock), Meloetta Lv 10
  (Castelia man), Genesect Lv 10 (P2 Lab memo): once per visit when the species is not in the party; with it in the
  party the game's own reaction scene plays.
- **Key System**: entering the Hall of Fame return zone after the Champion runs the game's own key unlock once:
  Black 2 gets Easy + Iceberg, White 2 gets Challenge + Iron, both get the City key (unlocked, not enabled).

## Files

| File | What |
|---|---|
| `gen5_postgame.py` | the patch tool: `python3 gen5_postgame.py IN.nds --out OUT.nds [--report report.json] [--dry-run]` |
| `source/gen5_postgame_dump.py` | read-only checker: patches in memory and prints every new or redirected script |
| `source/build.sh` | how the drafts were built (Un-Nerf first, then the patch tool) |
| `source/b2-report.json`, `source/w2-report.json` | what the tool changed on each game |

The tool edits only the field-script archive (a/0/5/6), its file-table entry and the header size fields, and checks
the bytes at every hook site first.

## Input (exact), how to apply, output

1. Make the Un-Nerf ROM from your clean dump with the tools one folder up (`tools/bw2_pokestar_build.py`), as in
   `source/build.sh`.
2. Run `python3 gen5_postgame.py "<Un-Nerf ROM>" --out "<new name>.nds"`.

| | file | SHA-1 | CRC32 |
|---|---|---|---|
| Black 2 input | `Pokemon - Black Version 2 (USA, Europe) (NDSi Enhanced).nds` (No-Intro) | `e51e6dfb8678a3d19dcd2a10691b96a569ca0abb` | `D4427FD1` |
| Black 2 Un-Nerf published target | one folder up | `ed5b3acc4cd78339d904a0ad8d6d313faa7e6ba7` | `C8601B65` |
| Black 2 Un-Nerf the draft actually used | rebuilt with the current tools | `34d3ffc2606a62f2dae50c991cf3db402cf059cf` | |
| Black 2 output | Un-Nerf + post-game | `5e2f61606d67fc7d7603892c84d431e6b8d36ca2` | `1150a5c6` |
| White 2 input | `Pokemon - White Version 2 (USA, Europe) (NDSi Enhanced).nds` (No-Intro) | `b5d7490be7b415b8f1e672a53e978a9cc667e56a` | `777EB04F` |
| White 2 Un-Nerf (tool input) | one folder up | `628b02e04ca4979fcf0889d8f66a47f6184df1ba` | `83133907` |
| White 2 output | Un-Nerf + post-game | `76037a82efdb94c64aa72ac3117d581c15171eb4` | `2fdd3355` |

**Black 2 mismatch:** in the draft build, the current Black 2 Un-Nerf tools no longer reproduced the published target
from the No-Intro dump (`34d3ffc2...` instead of `ed5b3acc...`). This is not caused by the post-game tool, but the
Black 2 output above was made from the non-matching base. White 2 matched.

## Known uncertainties and things not written (from the build report)

- On-entry zone scripts are assumed to run before actors spawn.
- Map-local flag 0x5F, local var 0x4018 and saved flag 0x0448 are unused in every script and event, but ARM code was
  not checked.
- The Key System runs three or four unlock calls in a row from a map script; that sequence is untested. The plan's
  "Black 2: Easy and Iron" was wrong per the decomp, so Easy + Iceberg / Challenge + Iron were used. The City key is
  only unlocked; the player may need to enable it in the Key System menu.
- Placement levels are the plan's numbers.
- Caught flags are reset, so NPC lines that read them may change; the Seaside Cave Crustle may block the path again.
- Not written: Entree Forest, Dream Radar, the therian formes, Memory Link (out of scope); the Giant Chasm story Kyurem
  (plot battle).
