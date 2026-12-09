# Pokemon Odyssey (v4.1) [FireRed] - Union Room level cap, any ability (Un-Nerf)
**UNTESTED BETA (built 2026-10-23 with no in-game test; the owner asked for an untested beta first).**

Status: **untested**. Built from static analysis only: the FireRed [Un-Nerf] patch (the verified `Pokemon - FireRed Version (USA) [Un-Nerf].gba`, hack-unnerf recipe `gen3_frlg/firered-r0`) re-applied to Odyssey at the same addresses after checking that every original byte, and the 32 bytes around each site, are FireRed's. Nobody has booted the patched hack, fought a battle on it or checked an ability in game yet. Keep a backup of your save before you try it.

What it changes (in place: the RAM and save layout stay Odyssey's, so your save keeps working):

- **Union Room level-30 limit lifted** in both checks: inviting or accepting a battle (`HasAtLeastTwoMonsOfLevel30OrLower`) and the party menu (`GetBattleEntryEligibility`). Two non-egg Pokemon are still needed. It matters only with a Wireless Adapter. No Trainer Tower or Union Room text was found in Odyssey (DESIGN-8 3.7); the Union Room code is still FireRed's, so the change only matters if Odyssey can reach it.
- **Any ability**: PK3 byte `0x1E` = **2..252** makes that ability the Pokemon's ability in battle (battle start, switch-in), on the summary screen and for the Soundproof checks of Heal Bell and the Poke Flute; `0` (and `1`, and anything above 252) keeps the normal ability from the PID bit. Same byte and meaning as the Emerald and FireRed Un-Nerf. Odyssey's ability list is repointed (names at `0x090B7E00`): ids 2..252 are accepted; the last named one is 252 (Intense Care). Odyssey's list has many empty `-------` slots in between (78-81, 84, 86-89 and others up to 209); picking one of those gives an ability with no effect.
- **Parity edits, no effect in normal play** (as on FireRed): the Battle Tower code left over from Ruby, which no script reaches, gets its level-50 cap, ban list and Species/Item Clause opened; the Battle Tower gate on the Soul Dew boost is removed (the +50 % Sp. Atk / Sp. Def boost already applies in every battle you can play).

## Files

| File | What |
|---|---|
| `Odyssey_UnNerf.ips` | everything above, IPS (346 bytes, 21 records) |
| `bps/Odyssey_UnNerf.bps` | the same change as a BPS (336 bytes; checks the input CRC32) |

## Input (exact), how to apply, output

| | File | SHA-1 | CRC32 |
|---|---|---|---|
| input | `Pokemon Odyssey (v4.1) [FireRed].gba` (the Odyssey 4.1 ROM as released, `odyssey v4.1.gba`, byte-identical) | `22b15310616c36af5d7fff11198d2abe4759151d` | `b1783af2` |
| output | `Pokemon Odyssey (v4.1) [FireRed] [Un-Nerf UNTESTED].gba` | `d3ddbf3e3da2b29f57959eb5cbeab27398634bd2` | `5ff755cf` |

The patch is made against the plain hack above, not against clean FireRed, and only this exact version is supported: check your file's SHA-1 first. The IPS does not check its input; the BPS refuses a wrong input.

Apply with Floating IPS (`flips --apply Odyssey_UnNerf.ips "Pokemon Odyssey (v4.1) [FireRed].gba" out.gba`), Rom Patcher JS or any IPS/BPS tool; the BPS works the same way. The result must have the output SHA-1 above. The ROM size (32 MiB) and the cartridge header are unchanged, so no checksum fix is needed (header complement `0x68`, valid).

## What each change does (ROM offsets)

| Feature | Offset | Before -> after | Where (pokefirered names) |
|---|---|---|---|
| Union Room | `0x127578` | `32 d9` -> `32 e0` | `GetBattleEntryEligibility`: `cmp r0,#30; bls` -> `b` (party menu) |
| Union Room | `0x11B112` | `08 d8` -> `c0 46` | `HasAtLeastTwoMonsOfLevel30OrLower`: every non-egg Pokemon counts (invite / accept) |
| Tower Lv 50 | `0x1275AC` | `e5 d8` -> `c0 46` | `GetBattleEntryEligibility`, Battle Tower case (unreachable) |
| Tower ban list | `0x4020C4` | `97 00` -> `ff ff` | `gBattleTowerBannedSpecies` ends at its first entry (unreachable) |
| Species Clause | `0x12769E` | `2b d0` -> `c0 46` | `CheckBattleEntriesAndGetMessage` (unreachable) |
| Item Clause | `0x1276C4` | `1a d0` -> `c0 46` | `CheckBattleEntriesAndGetMessage` (unreachable) |
| Soul Dew | `0x03EF6A`, `0x03EFA2` | `11 d1` -> `c0 46` | `CalculateBaseDamage`: attacker and defender `BATTLE_TYPE_BATTLE_TOWER` gate |
| Any ability | `0x3E4874` (176 bytes) | new routines | written over `sUnusedWater`, FireRed graphic data nothing uses: its bytes are FireRed's and no pointer or branch in Odyssey leads into it |
| Any ability | `0x040D3A` | BL | `GetAbilityBySpecies`: an ability number of 2..252 is returned as the ability |
| Any ability | `0x040D94` | BL | `GetMonAbility` reads byte `0x1E` |
| Any ability | `0x1366F8` | BL | summary screen (`BufferMonSkills`) shows the stored ability |
| Any ability | `0x013154`, `0x023FDE` | BL | battle start and switch-in: the battler's ability comes from its party Pokemon's byte `0x1E` |
| Any ability | `0x04131E` | BL | `CopyPlayerPartyMonToBattleData` (the same for that path) |
| Any ability | `0x026E10`, `0x026EAE`, `0x02A80E` | BL | Poke Flute and Heal Bell Soundproof checks use the stored ability |
| Any ability | `0x02CE7A`, `0x02CE7E` | BL + branch | `Cmd_pickup` reads the full ability |

The routines are the shared Gen 3 any-ability module (hack-unnerf `g3_anyability.py`) with FireRed's symbols; only the upper bound differs from FireRed's 77 (four `cmp #252` immediates).

### Setting an ability

Write the ability id into byte `0x1E` of the Pokemon's PK3 data (outside the checksum, so nothing has to be recomputed). The Compendium's PKHaX writes that byte for Gen 3 saves, but it does not know Odyssey's species and ability lists yet (the hack save editor for the binary FireRed hacks comes later), so for now use an editor that lets you set the raw byte. Use an id this hack names (see above).

## Notes

- Byte `0x1E` is unused in Odyssey as far as static reading shows: the box-data get/set routines keep FireRed's code for that field (the `MON_DATA_ENCRYPT_SEPARATOR` case is byte-identical); Odyssey changed them only elsewhere (the checksum check and the IV setters), and the only code that writes that field through `SetMonData` is FireRed's own `CreateShedinja`, which clears it. A hack routine that touches it through a computed pointer cannot be ruled out without the in-game test.
- Abilities above 77 are Odyssey's own: whether one does something depends on the hack's battle code, as it does for the species that have it.
- Link battles and trades with a custom-ability Pokemon need both players on this patched file; an unpatched game uses the normal ability and a link battle can desync. The enemy AI still guesses abilities from the species.
- The Union Room attendant still explains the old Lv 30 rule; the text is unchanged.

## Add-on blocks (in `addons/hack-22b15310616c/`)

**UNTESTED (build gate only; nothing was booted).** Every file is made against the plain hack (SHA-1 `22b15310616c36af5d7fff11198d2abe4759151d`) and they stack with each other. The EVTOTAL file was added here on 2026-12-09 (the index used the FireRed file, which is the same 79 bytes; it applies to a copy of the plain hack: 11 records, size unchanged). Odyssey has no reachable battle facility, so there is no FACILITY255 or FACILITYHACKMONS file (see below).

| File | Block | Bytes | SHA-1 |
|---|---|---|---|
| `Pokemon Odyssey (v4.1) [FireRed].EVTOTAL.ips` | EVTOTAL | 79 | `62472d95a7a2326457df6b2b6a1234e830b2d120` |
| `Pokemon Odyssey (v4.1) [FireRed].LEVEL255.bps` | LEVEL255 | 4178 | `bc24f68afcb2ff9334c43593e9d88a496482af29` |
| `odyssey.CHOICES.ips` | CHOICES | 815 | `ed5d5bafa7ea2e546afd9fa6a3471388b19563f1` |
| `odyssey.PIECES.ips` | PIECES | 168 | `b6233f45e7b984cdc072a1b5987aba969bb6a508` |
| `odyssey.REMATCH-POOL.ips` | REMATCH-POOL | 15445 | `e6c472a338fd3f4c504ba06fcb28df1b0a133de2` |
| `odyssey.REMATCH.ips` | REMATCH | 17220 | `dcb5fc0f4a8e5278675e3178a869eadff5df933a` |

## Not in this beta (skipped, and why)

- **Deoxys formes**: Odyssey keeps FireRed's single Deoxys (Attack); four formes need a port of the FireRed Full build's stat and picture hooks with pictures taken from your own dumps (DESIGN-8 3.7, OQ-82): not in this beta (the owner asked to skip Deoxys formes).
- **Editing the ability in PKHaX for this hack**: needs the legacy hack save codec (DESIGN-8 R8-11), not part of a ROM patch.
- **A separate "live" IPS** (only the two-byte edits, for applying while the game runs): not made for this beta; the IPS above contains those edits plus the any-ability code.
- **Trainer Tower and link-battle rules**: there is nothing to lift (FireRed's Trainer Tower has no ban list, clauses or cap; the Cable Club only refuses fainted Pokemon): `N/A-native`.
- **FACILITY255 and FACILITYHACKMONS add-ons**: not built on purpose. Odyssey has no reachable battle facility: the retail Trainer Tower scripts are still in the ROM, but no warp, connection or fly point leads to them (static map graph). The other add-ons (LEVEL255, EVTOTAL, REMATCH, CHOICES, PIECES) are in `is2l/addons/`; EVTOTAL is the FireRed file, which gives the same bytes on this hack (checked 2026-12-08).
