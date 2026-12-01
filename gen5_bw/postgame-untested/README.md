# Gen 5 - Pokemon Black / White: post-game draft (patch tool)
**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

The patch tool ran to the end on copies of both games and every output ROM re-opened and re-parsed. Nothing was
booted or played.

**No difference patch is shipped.** The draft produced only whole rebuilt ROMs (no xdelta or BPS was made). Instead
this folder holds the patch tool, `gen5_postgame.py` (Python 3 standard library only), which you run on the Un-Nerf ROM
you made from your own dump with the tools one folder up.

## What it does after the Champion (flag 0x0960)

- **Liberty Pass**: the Castelia harbor and Liberty Garden checks pass with the pass or after the Champion, so Victini
  can be reached without the event item. A real pass still works before the Champion.
- **Mr. Lock** gives TM95 after the Champion without the Lock Capsule (the game's own give script refuses when the bag
  is full).
- **Recurring legendaries**: on every zone entry, the hidden and caught flags of the zone's static legendary are cleared
  (the reset the game's Hall of Fame script does for uncaught ones, without the "not caught" test): Virizion,
  Terrakion, Cobalion, Volcarona, Kyurem, Reshiram/Zekrom at Dragonspiral, Landorus; Victini's state goes back to 2.

## Files

| File | What |
|---|---|
| `gen5_postgame.py` | the patch tool: `python3 gen5_postgame.py IN.nds --out OUT.nds [--report report.json] [--dry-run]` |
| `source/gen5_postgame_dump.py` | read-only checker: patches in memory and prints every new or redirected script |
| `source/build.sh` | how the drafts were built (Un-Nerf first, then the patch tool) |
| `source/b-report.json`, `source/w-report.json` | what the tool changed on each game |

The tool edits only the field-script archive (a/0/5/7), its file-table entry and the header size/CRC fields. It
checks the bytes at every hook site first and refuses a ROM that does not match.

## Input (exact), how to apply, output

1. Make the Un-Nerf ROM from your clean dump with the tools one folder up (`bw_nobanlist.py`, then
   `bw_arceus_typefix.py`), as in `source/build.sh`.
2. Run `python3 gen5_postgame.py "<Un-Nerf ROM>" --out "<new name>.nds"`.

| | file | SHA-1 | CRC32 |
|---|---|---|---|
| Black input | `Pokemon - Black Version (USA, Europe) (NDSi Enhanced).nds` | `26ad0b9967aa279c4a266ee69f52b9b2332399a5` | `4F6E5580` |
| Black Un-Nerf (tool input) | output one folder up | `cac3a0da78f78b0fe659ea54d39b014b36605f0d` | `AF99B86D` |
| Black output | Un-Nerf + post-game | `eece04118f11ed4c497b9df3957d99d1708c4432` | `c0efa611` |
| White input | `Pokemon - White Version (USA, Europe) (NDSi Enhanced).nds` | `bc696a0dfb448c7b3a8a206f0f8214411a039208` | `B552501C` |
| White Un-Nerf (tool input) | output one folder up | `f85c9a359f6b46db48e7d4ea42723cac0be3081f` | `BAF0F6A7` |
| White output | Un-Nerf + post-game | `41313411b62ac6aff1a4814befc63aec178c58ee` | `d586e8db` |

Both Un-Nerf bases matched the published targets in the draft build.

## Known uncertainties and things not written (from the build report)

- On-entry zone scripts are assumed to run before actors spawn (inferred from the game's own scripts, not the engine).
- The new archive sits after the DSi region (the gap below it was too small). Fine for emulators; real DSi/3DS
  hardware in DS mode may not read past the DS area.
- Black/White command numbers come from the Black 2 table; only basic commands and ItemCheckAmount are written.
- Caught flags are reset, so NPC lines that read them may change. Landorus stays hidden unless both genies are in the
  party (the game's own check). Reshiram/Zekrom appear at Dragonspiral after the Champion even if caught at N's Castle.
  Victini's probable "caught" flag 0x317 is left as it is.
- Not written: the Zorua/Zoroark gates (needs a decode of Black/White commands above 0x220), roaming
  Tornadus/Thundurus (save roamer slots, needs ARM work), the Darmanitan statues (also drive a reward talk), Musharna
  (already daily), Keldeo/Meloetta/Genesect (no Black/White data; they are in Black 2/White 2).
