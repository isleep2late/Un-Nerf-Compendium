**UNTESTED BETA (rebuilt 2026-12-09 with the event deliveryman). Booted on libmds only (an existing save loads into the overworld); nobody has played it.**
# Following Renegade Platinum v2.0: the one Un-Nerf patch

Apply to the plain hack (`Pokemon Following Renegade Platinum (v2.0)`, SHA-1 `9fe37a855782265c8567d5d19aebe6a8ebae9bd6`). Result: SHA-1 `5531863e868ede0ba627c5b97b42f07f2f551168`, CRC-32 `d615307b`, 134217728 bytes (the 2026-12-08 build without the deliveryman was `38851921fdc98474b037efff3c88ae0451ecba7c`; its patch is `history/FRP_UnNerf.20261208-before-pcevents.xdelta`).

| file | format | apply |
|---|---|---|
| `FRP_UnNerf.xdelta` | VCDIFF (xdelta3 3.0.11, `-9 -S djw`) | `xdelta3 -d -B 134217728 -s <plain hack>.nds FRP_UnNerf.xdelta out.nds` |
| `bps/FRP_UnNerf.bps` | BPS | `flips --apply bps/FRP_UnNerf.bps <plain hack>.nds out.nds` |

The patch is built in one pass by `block-sources/nds-gen4-5/builders/unified/hacks.py` (STEPS list at the top; comment a
line out to drop that feature and rebuild):

| step | what it does |
|---|---|
| UNNERF | the hack's Un-Nerf set (ban list, clauses, rule caps, Soul Dew, Arceus typing, ...) |
| PIECES | the retail Un-Nerf pieces carried to the hack (`builders/postgame/r8c-hacks45`) |
| LEVEL255 | levels to 255, experience follows each curve; level display 128-255 fixed (summary, battle party, number widths) |
| EVTOTAL | the 510 EV total is lifted (each stat still stops at 255) |
| REMATCH | LIVE: after the first Champion win, leaders/E4/Champion offer a rematch with a team generated in the game from the hack's own data; team by won rematches (ladder pick: levels 100/100/150/200/250/255) |
| FACILITY255 | facility opponents at level 255 |
| FACILITYHACKMONS | LIVE: facility sets generated in the game (hackmons) |
| POSTCREATE | REMATCH post-create step (EVs, nature, natural ability slot on the rematch members) |
| GYMTEAMS / GYMTEAMS_ALTS | first-fight MultiBot type-themed Hackmons teams (Lv 255) for the gym leaders, Elite Four and Champion (`block-sources/shared/gymteams`) |
| PCEVENTS | the Poke Mart deliveryman hands out real English event Pokemon the save has not received, one random card per talk until none is left (21 cards, the same table and code as the Platinum default: `builders/pcevents4/build_pce4.py --lang ENG`); a full party makes him wait; a real queued Mystery Gift still comes first |

Level 255: yes (display fixed, 35 sites). 510 EV total: lifted.
Gym teams: written at the retail Platinum trainer ids (FRP keeps them); FRP picks each Elite Four member's and the
Champion's team at run time from four trainers (`setvar 0x8004`), so the step GYMTEAMS_ALTS copies the written team to
the three FRP alternates (981-995).
The UNNERF step is `frp_unnerf.py` (this folder; its details follow below).
PCEVENTS on this hack (2026-12-09): the builder's five function signatures (Mystery Gift get/free hooks, FreePgtSlotInternal, LCRNG, save checksum) match the hack's ARM9, so the Platinum code was placed unchanged; the ARM9 is BLZ-compressed as in the Platinum default. Checked: both patches re-apply to the plain hack and give the result SHA-1; the ROM boots on libmds and a Platinum save loads into the overworld. NOT checked: an event actually handed out in this hack (the Platinum proof save was not at hand; the same code is proven on the Platinum default only).
Not run: no take-all, self-trade or catch-every exists for this hack. No in-game test of REMATCH, the facilities or the gym fights.

Every earlier add-on, mix and +pieces build is in `history/` (no catalog lists it).

## The UNNERF step (frp_unnerf.py), as written before the unification

The patch files it names are now `history/FRP_UnNerf.xdelta` and `history/bps/FRP_UnNerf.bps` (Un-Nerf only, superseded).
### Following Renegade Platinum v2.0

**melonDS check (libmds, 2026-12-08), Battle Tower singles, plain hack as the control:**

| check | patched | plain hack |
|---|---|---|
| Mewtwo + Lugia + Kyogre (Lv 60) | all three entered, save prompt | "You don't have 3 eligible Pokemon", banned species named |
| Pikachu@Leftovers x2 + Raichu picked from a 4-Pokemon party | all three entered, save prompt | not run |
| Arceus form 10, no Plate, summary | FIRE | NORMAL (listed BANNED) |
| Pikachu@Leftovers x3 as the whole party (with clause-7/8) | entered, battle starts at Lv 50 | "You must have 3 different Pokemon ... holding different items" |
| Pikachu@Leftovers x2 + Raichu as the whole party (with clause-7/8) | entered, battle starts | same refusal |
| Mewtwo + Lugia + Kyogre, re-run with clause-7/8 | entered, battle starts | same refusal, banned species named |

The reception counter (`BattleTower_CheckIfPartyIsEligible`, pokeplatinum `src/battle_tower.c`) needed 3 different
species/item pairs before the menu opened. Platinum checks this twice: `CheckIfItemIsAlreadyUsed` skips a repeated
pair (clause-7, like clause-6 in the D/P set) and `CheckThatMonsAreAllUnique` rejects any subset with a repeated
species or item (clause-8; D/P has no second check). Both are called only from this counter. Not checked:
level rules, Soul Dew, formes, AbilityLock, the Hall, Castle and Arcade, link rules, hardware.

The is2l add-ons for this hack (`is2l/addons/following-renegade-platinum-2-0-hack-frp-rev-0-688f7b1c*`, and the
`frp-pieces` set built on top) were built over the previous output `688f7b1c...` and have not been rebuilt over this one.

The Platinum Un-Nerf set (`gen4_platinum/`) carried over to Pokemon Following Renegade Platinum v2.0. Nothing here
has been booted or played: each patch was only re-applied to the plain hack and compared byte for byte with the
built ROM.

Following Renegade Platinum is a binary hack of US Platinum (rev 0) that leaves every function the Platinum Un-Nerf
touches exactly as it is in the clean dump (checked site by site before anything was written). The Compendium's
Platinum files are a rebuilt decomp ROM (every overlay moved by 0x3C0 bytes), so they cannot be applied to the hack.
These patches are **in-place edits at the retail addresses** instead: each function that the Compendium's full
build (the `Platinum_UnNerf_Full.xdelta` output, SHA-1 `15f1441d...`) changes was compared with its clean rev 0
version, using the pret `pokeplatinum` symbols (its build is byte-identical to the clean dump), and the same change
was written as hand-assembled Thumb code at the retail address. 34 sites in the ARM9 and in overlays 5 (field
scripts), 16 (battle), 88 (trade) and 94 (GTS) change 407 bytes. No function, table or file moves, the header and
the secure area are untouched (so the header CRC stays valid), and the file stays 128 MiB.

## What changes

1. **Ban list removed.** `Pokemon_IsOnBattleFrontierBanlist` (ARM9 `0x02078804`) returns FALSE, so the Battle Tower,
   Hall, Castle and Arcade entry checks, the party menu and the battle-rule check accept Mewtwo, Mew, Lugia, Ho-Oh,
   Celebi, Kyogre, Groudon, Rayquaza, Jirachi, Deoxys, Dialga, Palkia, Giratina, Phione, Manaphy, Darkrai, Shaymin
   and Arceus. The 18-entry list itself stays; the reception message that names the banned species you have seen
   names none of them instead (one branch). The full build empties the list instead; an empty entry makes the
   Pokedex check behind that message raise the game's assertion, which resets the game while a link session is
   open, so the list is kept here. In single player both give the same message.
2. **Species Clause and Item Clause off.** The Battle Tower party menu's duplicate species/item check, the Battle
   Hall's "must use the same kind of Pokemon" rule and the Battle Castle's species clause (all three return "no
   problem", as in the full build), the Tower's re-check of the registered team, the reception counter that needs 3 different species/item pairs in the party (Tower, and species only for the Castle and Arcade), and the species-unique and item-unique rules of the
   battle-rule party validator.
3. **Level rules off** in the battle-rule validator: the total-level cap and the per-Pokemon maximum level, as in the
   full build. The Frontier's own level scaling is not changed.
4. **Other battle-rule restrictions off** (feature `rules`): the full build's validator keeps only the Egg check, so
   the evolution, height, weight and special-species rules of rule sets are skipped too. Leave it out with
   `--features` if you want link cups to keep those rules.
5. **Soul Dew un-nerfed.** The two `BATTLE_TYPE_FRONTIER` tests in the damage calculation (overlay 16 `0x0225A5F0`
   attacker, `0x0225A61E` defender, the sites the Compendium README names) are removed, so Latios/Latias holding the
   Soul Dew get x1.5 Sp. Atk and Sp. Def inside the Battle Frontier too.
6. **Arceus form typing** (Platinum's four edits):
   * the type the Pokemon data reports outside battle is a Multitype Arceus's stored form, not the held Plate;
   * the form is rewritten only while a real Plate is held, so a form set in a save editor survives opening the
     party or a box;
   * the battle-start Multitype form change runs only with a Plate held;
   * in battle, a Multitype Arceus with no Plate takes its form's type instead of Normal (the plate-to-type table is
     read through the game's own ARM9 function, which holds the same 16 entries as the battle copy it replaces).

   Following Renegade Platinum turns type 9 into Fairy, and form id equals type id, so an Arceus in form 9 is a
   Fairy-type Arceus here. The hack's own type handling is kept as it is.
7. **Forme persistence** (Giratina-Origin, Shaymin-Sky, Rotom appliance formes), as in the full build:
   * Giratina-Origin no longer reverts in battle without the Griseous Orb (it still reverts when it is a Transform
     copy), and taking the Orb away no longer turns it back to Altered (giving the Orb still makes it Origin);
   * the two field script commands that take the Griseous Orb and reset Giratina, Rotom and Shaymin (one Pokemon,
     or the whole party) only clear their result variable;
   * Shaymin-Sky no longer reverts at night or when the game is loaded, and keeps its form when deposited in the PC,
     traded, or deposited at the GTS.
8. **AbilityLock.** The Compendium has no source for it; in the full build it is a helper that tests whether a
   Pokemon's Ability is one of its current form's natural Abilities, called by the four form setters (Giratina by
   held item, Giratina-Origin, Shaymin, Rotom): the Ability is recomputed after a form change only if it was a
   natural one, so an Ability set in a save editor is kept. Here the same test and two small form-setting wrappers
   (148 bytes) sit in the body of the Tower party-menu duplicate check that the clauses feature switches off, so
   `abilitylock` needs `clauses`; each setter calls the wrapper instead of setting the form and recomputing the
   Ability itself.

| site | feature | region | function (pokeplatinum) | address | bytes |
|---|---|---|---|---|---|
| ban-1 | banlist | ARM9 | `Pokemon_IsOnBattleFrontierBanlist` | `0x02078804` | 4 |
| ban-2 | banlist | ARM9 | `BattleFrontier_MakeSeenBanlistSpeciesMsg` | `0x0204AF50` | 2 |
| clause-1 | clauses | ARM9 | `CheckDuplicateValues` (Tower party menu) | `0x020808CC` | 4 |
| clause-2 | clauses | ARM9 | `CheckUniqueValues` (Hall party menu) | `0x02080968` | 4 |
| clause-3 | clauses | ARM9 | `CheckEqualityInArray` (Castle party menu) | `0x020809DC` | 4 |
| clause-4 | clauses | ARM9 | `BattleTower_CheckDuplicateSpeciesAndHeldItems` | `0x0204A410` | 4 |
| clause-5 | clauses | ARM9 | `BattleRegulation_ValidatePartySelection` species rule | `0x0207A478` | 2 |
| clause-6 | clauses | ARM9 | `BattleRegulation_ValidatePartySelection` item rule | `0x0207A4BC` | 2 |
| clause-7 | clauses | ARM9 | `CheckIfItemIsAlreadyUsed` (`BattleTower_CheckIfPartyIsEligible`) | `0x02049D38` | 4 |
| clause-8 | clauses | ARM9 | `CheckThatMonsAreAllUnique` (`CheckForValidPartySubset`) | `0x02049D64` | 4 |
| level-1 | levelcap | ARM9 | `BattleRegulation_ValidatePartySelection` total level | `0x0207A460` | 2 |
| level-2 | levelcap | ARM9 | `BattleRegulation_ValidatePokemon` max level | `0x0207A2EE` | 2 |
| rules-1 | rules | ARM9 | `BattleRegulation_ValidatePokemon` other rules | `0x0207A31C` | 4 |
| souldew-1 | souldew | overlay 16 | `BattleSystem_CalcMoveDamage` | `0x0225A5F0` | 2 |
| souldew-2 | souldew | overlay 16 | `BattleSystem_CalcMoveDamage` | `0x0225A61E` | 2 |
| arceus-1 | arceus | ARM9 | `BoxPokemon_GetDataInternal` | `0x02074AF2` | 20 |
| arceus-2 | arceus | ARM9 | `BoxPokemon_SetArceusForm` | `0x0207796C` | 8 |
| arceus-3 | arceus | overlay 16 | `BattleSystem_TriggerFormChange` | `0x02259F6A` | 8 |
| arceus-4 | arceus | overlay 16 | `Battler_MonType` | `0x0225B786` | 116 |
| forme-1 | formes | overlay 16 | `BattleSystem_TriggerFormChange` (Giratina) | `0x02259FDE` | 2 |
| forme-2 | formes | overlay 5 | `ScrCmd_TryRevertPokemonForm` | `0x021F6DC2` | 2 |
| forme-3 | formes | overlay 5 | `ScrCmd_TryRevertPartyPokemonForms` | `0x021F6C9A` | 2 |
| forme-4 | formes | ARM9 | `BoxPokemon_SetGiratinaForm` | `0x02077A3C` | 2 |
| forme-5 | formes | ARM9 | `Party_SetShayminLandForm` | `0x02077BC0` | 2 |
| forme-6 | formes | ARM9 | `PCBoxes_TryStoreBoxMonInBox` | `0x020798B4` | 4 |
| forme-7 | formes | ARM9 | `PCBoxes_TryStoreBoxMonAt` | `0x02079928` | 4 |
| forme-8 | formes | overlay 88 | `ov88_0223B914` (trade) | `0x0223B9A8` | 4 |
| forme-9 | formes | overlay 94 | `ov94_022425A8` (GTS deposit, party) | `0x022425C4` | 4 |
| forme-10 | formes | overlay 94 | `ov94_022425A8` (GTS deposit, box) | `0x022425E4` | 4 |
| ability-0 | abilitylock | ARM9 | routine in the body of `CheckDuplicateValues` | `0x020808D0` | 148 |
| ability-1 | abilitylock | ARM9 | `BoxPokemon_SetGiratinaForm` | `0x02077A4C` | 10 |
| ability-2 | abilitylock | ARM9 | `Pokemon_SetGiratinaOriginForm` | `0x02077A82` | 10 |
| ability-3 | abilitylock | ARM9 | `BoxPokemon_SetShayminForm` | `0x02077B02` | 10 |
| ability-4 | abilitylock | ARM9 | `Pokemon_SetRotomForm` | `0x02077D02` | 10 |

## Files

| file | what | apply with |
|---|---|---|
| `FRP_UnNerf.xdelta` | VCDIFF (xdelta3 3.0.11, `-9 -S djw`), plain hack -> patched hack | `xdelta3 -d -s "<plain hack>.nds" FRP_UnNerf.xdelta out.nds` |
| `bps/FRP_UnNerf.bps` | BPS, no metadata, same source and target as the xdelta | `flips --apply bps/FRP_UnNerf.bps "<plain hack>.nds" out.nds` |
| `frp_unnerf.py` | all 34 sites on your own `.nds`, Python 3 standard library only | `python3 frp_unnerf.py "<plain hack>.nds"` |

`frp_unnerf.py` checks the game code (`CPUE`) and the SHA-1 of the input, finds each site through the ROM's own
header, overlay table and FAT, checks the original bytes of every site (by SHA-1) before writing anything, and writes
`<input name> [Un-Nerf UNTESTED].nds` next to the input (or `--out <file>`). It never overwrites its input and
refuses a ROM that is already patched. With the plain hack it gives exactly the patch target. To keep some features
and drop others, pass a subset: `--features banlist,clauses,levelcap,rules,souldew,arceus,formes,abilitylock` (all
eight by default; `abilitylock` needs `clauses`); `--list` prints the sites. `--allow-other-sha1` lets it try
another US Platinum-based ROM, still refusing unless every site holds the expected bytes.

## Input and output

| | file | size | SHA-1 | CRC32 |
|---|---|---|---|---|
| input | `Pokemon Following Renegade Platinum (v2.0) [Platinum].nds` (byte-identical to the release `Pokemon Following Renegade Platinum (v2.0).nds`) | 134217728 | `9fe37a855782265c8567d5d19aebe6a8ebae9bd6` | `3A23536C` |
| output | `Pokemon Following Renegade Platinum (v2.0) [Platinum] [Un-Nerf UNTESTED].nds` | 134217728 | `2202d71070369c53099639fd6ef6c201b7f26bde` | `3DB1CB9D` |

The hack's base is `Pokemon - Platinum Version (USA).nds` (rev 0, SHA-1 `ce81046eda7d232513069519cb2085349896dec7`);
the patches are keyed to the plain hack, not to the clean game. The BPS refuses any other source CRC32 (clean
Platinum included).

## Not in this set

* **6-Pokemon Battle Tower and the flexible 1-6 team sizes:** they widen Battle Tower arrays on the heap and cannot be
  an in-place edit; they are a later step. Every facility keeps its retail team size, and the battle-rule team-size
  check is unchanged (the full build's "2 to 6 in doubles" rule belongs to that step).
* **"ArceusDoubles":** named in the Compendium's root README for Platinum, but there is no source for it and the full
  build holds no Arceus change beyond the four above, so nothing is mapped.
* **Arceus without Multitype:** the full build reports the form's type for any Arceus outside battle, whatever its
  Ability; here the published `platinum_arceus_formtype.patch` behaviour is kept (only a Multitype Arceus).
* **Shaymin in the Day Care and when frozen in battle:** these reverts are unchanged, as in the full build.
* **Trading caveat:** a Shaymin-Sky traded from this game keeps its Sky Forme, as in the full build; Diamond and
  Pearl have no Sky Forme.
