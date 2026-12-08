#  Sinking Sapphire (v2.1.0) (Alpha Sapphire hack): the OR/AS Un-Nerf set
**UNTESTED BETA (built 2026-12-08 with no in-game test).**

Nobody has booted the patched hack, entered the Battle Maison or fought a battle with it. Keep a backup of your save.

The same changes as `../../../gen6_oras/` (read its README for each feature): the Battle Maison ban list, clauses,
team size and 510 EV cap, forme persistence (full Hoopa), Arceus form-typing, hacked Abilities stay on Xerneas, and any
Pokemon can use Hyperspace Fury.

The hack ships its own `.code`: it differs from the clean Alpha Sapphire (Rev 2) `.code` in 124 bytes (51 runs, all between
file offsets `0x47AA00` and `0x488E90`), and none of them is within 64 bytes of a patched site, so every patched site
holds the clean bytes. Its `DllBattle.cro` and `a/1/7/0` are the clean files. So the patches are the base game's,
applied to the hack: `exefs/code.ips`, `romfs_ext/DllBattle.cro.*` and `romfs_ext/a/1/7/0.*` are the files from
`gen6_oras/azahar-mods/000400000011C500/all/`, unchanged; `exefs/code.bps` is new, made from the hack's `.code`.

## Files

| patch | input size / CRC32 / SHA-1 | result CRC32 / SHA-1 |
|---|---|---|
| `000400000011C500/exefs/code.bps` (and `.ips`) | 5439488 / `69B809FC` / `67f1a4d0f77565c38f7ea00adbabf8a3784945d5` | `AC2F8756` / `1bf39d73d4a94d1354f064ee7ce816834366841a` |
| `000400000011C500/romfs_ext/DllBattle.cro.bps` (and `.ips`) | 1089536 / `065E1414` / `492124d5e311d58bfe6c5bd4668b7fe92db50be2` | `101DE720` / `1c4a69874822d74b009812fc8eb231b1ec0f9a53` |
| `000400000011C500/romfs_ext/a/1/7/0.bps` (and `.ips`) | 33136 / `A1623931` / `ca155dc5122a796bed745f5e838a281a6c711a28` | `0A6B996A` / `412e7fffa8a5ae482f78c144c5d096bf7a9ceb95` |

## Input (exact)

`Pokemon Sinking Sapphire (v2.1.0) [Alpha Sapphire].3ds`, the plain hack image (`.code` stored flat), 1929633792 bytes, SHA-1 `1048f636cc247f831b4aa36bfa3dd2e707cf7bea`.

## How to apply

```
python3 ../../../gen6_oras/complete_unnerf.py "Pokemon Sinking Sapphire (v2.1.0) [Alpha Sapphire].3ds" --mods 000400000011C500 --out "Pokemon Sinking Sapphire (v2.1.0) [Alpha Sapphire] [Un-Nerf UNTESTED].3ds"
```

Run it from this folder. The tool checks every BPS against the image first and writes nothing if one does not match.

| output | SHA-1 |
|---|---|
| `Pokemon Sinking Sapphire (v2.1.0) [Alpha Sapphire] [Un-Nerf UNTESTED].3ds` | `1ac1eb0372aad1c4c2b9af8113785baf9f46d69d` |

That output was built on 2026-12-08 and is byte-identical to the `[Un-Nerf Complete]` build of this hack that was
made on 2026-10-12 and never published.

For Azahar `load/mods`, `000400000011C500/exefs/code.ips` and `romfs_ext/DllBattle.cro.*` apply; the nested `a/1/7/0` patch is
skipped by Azahar (see the gen6_oras README), so use the baked image for the Maison rules. The patches are for the
base game only, not with the v1.4 update installed.

## Not checked

No emulator run and no battle. Whether the hack changes Maison data elsewhere, or relies on a forme revert, was not
checked.
