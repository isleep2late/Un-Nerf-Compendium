UNTESTED DRAFT (2026-12-02, lane R8c): built and applied to copies only; nobody has played any of it. Nothing went to the Compendium.

# Un-Nerf blocks for the Gen 4-5 hacks on this machine

## The hacks
These are the hack ROMs found in the owner's folders, in the app's profiles and in the recipes. Nothing under a Leaks folder was read.

| key | hack | base game, engine | plain SHA-1 | Un-Nerf SHA-1 |
|---|---|---|---|---|
| frp | Following Renegade Platinum 2.0 | Platinum (USA) rev 0; binary hack of the retail code (same overlay layout, about 1.3 KB of code changed) | 9fe37a85 | 2202d710 (688f7b1c before the Battle Tower clause-7/8 fix; add-ons rebuilt over 2202d710) |
| bb2r | Blaze Black 2 Redux 1.4.1 | Black 2; binary hack (battle overlay 167 moved -0x180 and grown +0x180; ARM9 +0xC) | 3a51c56e | f29ab681 |
| bb2r-evless | Blaze Black 2 Redux EVless 1.4.1 | the same code as bb2r; EV yields set to 0 in its data | 4e7401bc | 61bdf9d8 |
| vw2r | Volt White 2 Redux 1.4.1 | White 2; the same layout changes as bb2r | 5019476e | 5d9898d2 |
| vw2r-evless | Volt White 2 Redux EVless 1.4.1 | the same code as vw2r; EV yields set to 0 | 9cb10002 | 218ef32b |

No Sacred Gold, Storm Silver, Blaze Black/Volt White (BW1), Luminescent or other HGSS/DP hack exists on this machine. Heart & Soul is a GBA (Emerald) hack, so it is not in this lane.

## Layers (each switchable in its source: comment a line out of the list at the top)
1. **Base pieces** (`r8c_base4.py` for FRP, `r8c_base5.py` for Redux): these are the retail Un-Nerf pieces, carried over to the hack.
   - **FRP:**
     - STARTERS: Rowan's briefcase. This is the q4c block, transplanted into FRP's own Route 201 script and hooked by jump stubs.
     - FOSSILS: both fossils for every trainer ID.
     - REGIS: the Regis come back with their ruins.
   - **Redux:**
     - CHOICES: Bianca's starter case. Lenora's Cover/Plume Fossil. The Battle Company three-item gift; Redux gives Leaf, Water and Fire Stones there, and those are kept.
     - RECURRING: battled legendaries and one-time statics come back after the Champion.
   - Outputs: `base/<key>-un+pieces.nds`, `base/<key>-pieces.over-UnNerf.bps` (round-tripped), `base/<key>-pieces-report.json` (every relocated site, with its signature).
2. **Blocks** (`r8c_gen4.py`, `r8c_gen5.py`): LEVEL255, EVTOTAL, REMATCH, FACILITY255 and FACILITYHACKMONS, each as a stackable positional-BPS add-on.
   - Gated twice for each hack:
     - over the hack's Un-Nerf build: `out-r8c/<key>/`;
     - over the base-pieces build: `out-r8c/<key>+pieces/`. This is the default, as in retail.
   - Each folder has: `addons.json`, `caps-signatures.json` (the hack's own addresses), `SHA1SUMS`, a README, the all-blocks ROM and the add-ons.

## How sites are found (never by a retail address)
- **Gen 4 code sites:** the round 6 sites are matched by a masked signature (`tools/sigloc.py`).
  - The signature is built from the reference build's bytes around the site, with BL pairs and literal pointers masked.
  - The window grows until there is exactly one hit.
  - Platinum's reference is the C build, which round 6 addressed, so the hack's addresses differ. Examples: candy-check 0x02096346 becomes 0x0209656E; battle-exp 0x02248DE8 becomes 0x02249008.
  - `sigloc.json` lists the reference address, the hack address and the signature for each site.
  - Lane E2's facility sites were already found by its own patterns.
- **Gen 5:** every round 6 and E2 site is already a masked pattern in its module.
- **Scripts:**
  - REMATCH finds each leader's talk entry by its battle command.
  - FRP's Elite Four and Champion choose their team at run time (`setvar 0x8004 <trainer>; battle 0x8004`). For those, the setvar is matched instead.
  - The base pieces find every hooked script offset by the retail file's own bytes.

## What each hack already decides (only that part is skipped)
- **Redux, Dreamyard Latias/Latios:** Redux removed this battle (no CallWildBattle with species 380/381 in any script), so that one return is left out.
- **Redux, starter give:** Redux gives the starter with a longer add command (270, not 268), so the hack's own step is copied.
- **Redux static levels:**
  - Redux changes the levels of Crustle, Reshiram/Zekrom, Jellicent, Braviary and Mandibuzz.
  - These battles are found by species in their expected file.
- **EVless builds:**
  - Battle EV yields are 0. Vitamins and wings still give EVs: the item data and code are unchanged.
  - So EVTOTAL is kept for these builds.
- **No hack changes the level cap, the 510 rule, the facilities, or the leaders and their types.**
  - So REMATCH reuses the base game's rosters: `rematch/out/platinum.json`, `black2.json` and `white2.json`.

## Hack-specific adjustments to the retail tools (wrappers; the retail tools are imported unchanged)
- **Trainer names:**
  - FRP's trainer-name bank has 1201 entries for 1066 trainers.
  - Redux's name text has 2326 entries for 891 trainers; the entries from 891 on are leftover copies of the dialogue text.
  - In both, new trainer k takes name slot k.
- **FRP counters:** FRP's saved vars are picked from those that no FRP script names and that neither ARM9 nor ov5 holds as a literal.
