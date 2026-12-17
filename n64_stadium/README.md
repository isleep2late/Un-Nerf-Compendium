# N64 - Pokemon Stadium (USA), cup bans removed (UNTESTED BETA)

For Pokemon Stadium (the first one released outside Japan), USA rev 0,
rev 1 and rev 2, big-endian `.z64`. **UNTESTED: none of these ROMs has been booted.** Every patch re-applies to its
stated input and gives the stated output byte for byte; that is the only check. Pokemon Stadium 2 (USA) is **not**
covered.

## What is removed

Main patch (`*_UnNerf`):

- **Mewtwo and Mew are allowed in every cup** (their entry in the species cup-flag table gets all five cup bits).
- **The species clause** (no two of the same Pokemon in a team) is removed: its six branches become no-ops.

Levels patch (`*_UnNerf_Levels`), the main patch plus:

- the cup **level range checks** (both copies) are removed;
- the **level-sum limit** is removed (both the team check and the battle pick check return "fits").

The Levels patch applies to the clean dump too: use one or the other, not both.

## Files

| revision | clean SHA-1 / CRC32 | patch | output SHA-1 / CRC32 |
|---|---|---|---|
| USA (rev 0) | `ed7bef5a306f88c0a6e96b15e71fee2ef32058f3` / `72F66F05` | `Stadium_USA_Rev0_UnNerf.ips` / `bps/...bps` | `aa5fdbe548c218c6853d307a273c1fcb64dbcdfc` / `B3553344` |
| | | `Stadium_USA_Rev0_UnNerf_Levels.ips` / `bps/...bps` | `5c460573a87c111815357713779dca68c374831d` / `8529096D` |
| USA (Rev 1) | `488bb6d112427823d77fcecdd9297fd86875263d` / `4B1BC2AC` | `Stadium_USA_Rev1_UnNerf.ips` / `bps/...bps` | `ca22d4c6dd8e4d5e83d0564aab010836689eb378` / `A8729168` |
| | | `Stadium_USA_Rev1_UnNerf_Levels.ips` / `bps/...bps` | `461bef0de82414e17a20a0afd998dbe2c345c991` / `058D0ACB` |
| USA (Rev 2) | `0d3b1d740c6ee6da6923550bf24ad827262fd8c0` / `235B1842` | `Stadium_USA_Rev2_UnNerf.ips` / `bps/...bps` | `a7236e4f42b3ba908d52e592caf11c8672011fbc` / `DF195F83` |
| | | `Stadium_USA_Rev2_UnNerf_Levels.ips` / `bps/...bps` | `578aad3dd65c8bf72b7b2f1dd7490a2e38f138d3` / `83456BA4` |

All files are 33554432 bytes. A `.n64` (byte-swapped) or `.v64` dump must be converted to `.z64` first.

`build_unc_stadium.py <clean.z64> <outdir> [--levels]` rebuilds the ROM, BPS and IPS from a clean dump. It finds
every site by a unique byte signature (it stops if one is missing or not unique) and rewrites the header CRC.

## Header CRC caveat (rev 2, real hardware)

The patches rewrite the cartridge header CRC so the boot code accepts the changed ROM. Rev 0 and rev 1 headers match
the standard CIC-6103 checksum exactly. The **rev 2** header's CRC2 does not (it differs by a fixed amount from what
the standard algorithm gives); the builder keeps that same difference in the new CRC2. Emulators do not check it; on
a real N64 (flash cart) a rev 2 patched ROM may fail the boot check. Use rev 0 or rev 1 on hardware if it does.
