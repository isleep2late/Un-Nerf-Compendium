# HeartGold / SoulSilver Un-Nerf (the one UNC default)

## 2026-12-16: TMs never run out (emulator check below)

A last in-place step (`../block-sources/nds-gen4-5/builders/infinite-tms/g4_infinite_tms.py <hgss_unnerf.py> <in.nds> <out.nds>`, with a python that has ndspy) unpacks the ARM9, turns the "not an HM move" branch before the bag removal in the party menu's teach routine into an always-taken branch (one site), and packs it again with the HeartGold/SoulSilver builder's own checks. RAM addresses do not move. TMs can still be tossed and sold. Checked 2026-12-16 on a melonDS core, on every ROM of this folder, each booted from a test save: one TM01 set to a count of 1 was taught through the game's menus to two party members, both learned Focus Punch and the count stayed 1; the earlier build ends at 0 after the first teach. Nobody has played it through.
**UNTESTED ON HARDWARE (2026-12-08).** One patch per game, built in one pass from the clean USA dump. Everything that
used to be an add-on, mix or draft (post-game, PC events, LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS, REMATCH,
LIVE, gym teams) is now inside the default. The older add-ons and drafts are in `history/` and are not offered.

## Files

| file | what |
|---|---|
| `HeartGold_UnNerf.xdelta`, `HeartGold_UnNerf.bps` | clean HeartGold (USA) -> the default (xdelta3 / BPS, same output) |
| `SoulSilver_UnNerf.xdelta`, `SoulSilver_UnNerf.bps` | clean SoulSilver (USA) -> the default |
| `hgss_unnerf.py` | the Un-Nerf step only (ban list, clauses, Soul Dew, Arceus typing, formes, catch every, take every choice); first step of the builder |
| `../block-sources/nds-gen4-5/builders/unified/hgss.py` | the builder: runs every step below from the clean dump and writes the ROM the patches give |
| `history/` | old post-game drafts (`postgame-untested/`) and the old PCEVENTS add-on (`delivery/`); not part of the default |

## Exact inputs and outputs

| | file | size | SHA-1 | CRC32 |
|---|---|---|---|---|
| HeartGold input | `Pokemon - HeartGold Version (USA).nds` | 134217728 | `4fcded0e2713dc03929845de631d0932ea2b5a37` | `C180A0E9` |
| HeartGold output | `Pokemon - HeartGold Version (USA) [Un-Nerf].nds` | 134217728 | `b2995a81c07cdea2bc825ad017881afc787954ce` | `98B08B85` |
| SoulSilver input | `Pokemon - SoulSilver Version (USA).nds` | 134217728 | `f8dc38ea20c17541a43b58c5e6d18c1732c7e582` | `D8EA6090` |
| SoulSilver output | `Pokemon - SoulSilver Version (USA) [Un-Nerf].nds` | 134217728 | `aed5e10ae31a4a2eebbca5d72e3dd0f1230ca046` | `963DBEA7` |

Both the xdelta and the BPS were re-applied to the clean dumps and give these SHA-1s.

## What is in it (the builder's STEPS, one switch per line)

Comment a line out of `STEPS` in `unified/hgss.py` and rebuild to leave that feature out (a different SHA-1 then).

| step | what |
|---|---|
| UNNERF | Frontier ban list off, Species/Item clauses off, Soul Dew in the Frontier, Arceus form typing, forme persistence (details below) |
| EXCLUSIVES | catch every Pokemon: the other version's wild exclusives, caught with the other version as origin |
| TAKEALL | every starter from Elm, Oak and Steven; Kyle in Violet City trades with yourself (trade evolution included) |
| POSTGAME | after the Champion (FLAG_GAME_CLEAR): 54 item balls and 20 TM/gift givers come back, legendaries/statics re-armed, Elm gives a Master Ball each visit, the Spiky-eared Pichu, Celebi (Ilex Forest shrine) and Arceus (Sinjoh) events open for any Pichu/Celebi/Arceus in the party, the Mart deliveryman gives an Enigma Stone, a Manaphy Egg and Arceus Lv 80. Rebuilt from source (pret pokeheartgold scripts) |
| LEVEL255 | levels up to 255; summary, battle party and level-up screens show levels 128-255 and wider numbers |
| EVTOTAL | the 510 EV total is lifted (255 in every stat) |
| REMATCH | gym leaders, Elite Four, Champion, Kanto leaders, Red and Blue offer rematches after the Champion; team from the gymteams ladder, levels 100/100/150/200/250/255 by won rematches |
| FACILITY255 | Frontier singles/doubles at Lv 255 for both sides (multi keeps the retail rule) |
| FACILITYHACKMONS | Frontier sets with 255 EVs in every flagged stat |
| LIVE | REMATCH teams and Frontier sets are generated in the game (MultiBot rules) instead of baked pools |
| PCEVENTS | the Mart deliveryman hands out the 23 English-distributed event cards the save has not received (every English card, also those that shared a card ID: Mew, Celebi x3, Jirachi x2, Deoxys, Darkrai, Shaymin, Heatran, Raikou/Entei/Suicune x2, Pikachu x2, Eevee, Crobat, Riolu, Electivire, Magmortar), real event data |
| GYMTEAMS | first-fight gym leader teams: MultiBot type-themed Hackmons teams |

Post-game deliveryman and the PC event cards: the cards cover Celebi and Jirachi, so the post-game new-placement
Celebi Lv 30 and Jirachi Lv 5 are off (`PG_CELEBI_GIFT 0`, `PG_JIRACHI_GIFT 0` in `POSTGAME_GIFTS`). No English card
gives Arceus or Manaphy, so the post-game Arceus Lv 80 and the Manaphy Egg stay; the Champion-gated Celebi and Arceus
events stay reachable (Celebi from the card, Arceus from the deliveryman). The deliveryman hands out the event cards
first; once those are all received (or none is pending) he gives the post-game gifts.

255 / EV bypass: LEVEL255 and EVTOTAL are on. Levels 128-255 are drawn by the R8a display fix (static check of all 35
sites on both games; no screen with a level above 127 has been looked at yet).

## 2026-12-09 update: more of the other version, more event cards (untested)

Boot smoke test (2026-12-09, libmds headless melonDS core, no save): both outputs in the table above (HeartGold and SoulSilver) boot and reach the opening controls explanation after a few A presses. Nothing past the intro was played.
Later the same night (same core, harness-driven, test saves): CONTINUE works on two saves and the party reads from RAM; in Ice
Path a wild battle starts and ends with RUN (Swinub Lv21 in HeartGold, Golbat Lv22 in SoulSilver). No gift (Elm's machine, the
Poke Mart deliveryman) was checked.

The outputs above (SHA-1 `84a16537...` HeartGold, `d89fc251...` SoulSilver; before: `e7455b67...`, `b302cf0f...`) add:

- **Other version's swarms.** The swarm exclusives join the catch-every tables on the same swarm maps and slots:
  HeartGold gets SoulSilver's MAWILE and GULPIN, SoulSilver gets HeartGold's SABLEYE and BALTOY. They are caught as
  the other version (origin game SoulSilver in HeartGold, HeartGold in SoulSilver), like every other catch-every Pokemon.
- **The other Embedded Tower legend.** Once the Embedded Tower event is done (`VAR_SCENE_EMBEDDED_TOWER` 4) and this
  version's legend is caught, the other room opens: HeartGold can catch GROUDON, SoulSilver KYOGRE (both caught as the
  other version, the same origin wrapper). The Route 47 warp follows the same rule.
- **Every English event card.** PC events now give every English card in PKHeX's `wc4.pkl` (23), not one per card ID;
  cards that shared an ID get a free ID (2000 and up) so the save keeps them apart.

Checked: the builder runs clean from the clean dumps and both patches (xdelta and BPS) re-apply to give the SHA-1s
above. Not checked: playing it, catching the new Pokemon, receiving the new cards.

## Building it yourself

Needs Python 3 with ndspy 4.2.0, `arm-none-eabi-gcc` (post-game scripts, PC events and LIVE code), a checkout of
pret `pokeheartgold` (scripts are assembled from it; pass `--pret`), and the PKHeX.Core `wc4.pkl` in `../PKHaX`.
Build `../block-sources/nds-gen4-5/builders/rematch/livegen` first if `build/ds-thumb/livegen.o` is missing.
```
python3 ../block-sources/nds-gen4-5/builders/unified/hgss.py "Pokemon - HeartGold Version (USA).nds" --out HG.nds --work scratch-hg
```
Same input, same output (built twice, same SHA-1).

## Core proof (melonDS / libmds, 2026-12-07)

The Un-Nerf-only HeartGold and SoulSilver ROMs of that day (before catch every, take every choice and the unified build) were run on the libmds melonDS core with a
SoulSilver save edited in PKHeX (party set, player put in the Battle Tower lobby). Each check was also run on the clean
ROM as a control where one exists. What the game itself did:

| check | patched | clean |
|---|---|---|
| Battle Tower with Mewtwo, Ho-Oh, Kyogre | entered, save prompt (HG and SS) | "You must have 3 different Pokemon to enter." |
| Battle Tower with 3x Pikachu, all holding Leftovers | entered, save prompt (HG and SS) | refused at the counter |
| 2x Latios both holding Soul Dew + Arceus | entered, battle started (SS) | (banned) |
| Level | Lv 100 Pokemon enter and battle at Lv 50 | |
| Soul Dew in the Tower | Latios Swift, same opponent and roll: 44/48 HP-bar pixels with Soul Dew vs 29/48 with Up-Grade (x1.52), HG and SS | (Latios banned) |
| Arceus form 10, no Plate, summary screen | Type FIRE (HG and SS) | Type NORMAL |
| Shaymin-Sky, clock at 23:10, boot and party menu | stays Sky (HG and SS) | turns Land on boot |
| Giratina-Origin, no Griseous Orb, leading in a Tower battle | battles with Origin stats (SS) | (banned) |

Not checked yet: the Battle Factory, Hall, Castle and Arcade (only the Tower); Arceus's type inside battle; the
Shaymin-Sky freeze in battle; the Day Care and pre-communication form resets; Rotom (no test that tells patched from
clean); hardware.

## What changes

Addresses are RAM addresses in the decompressed ARM9 (`main`), overlay 1 (`field`) and overlay 12 (battle);
HeartGold and SoulSilver use the same addresses and the same bytes for every edit.

**Battle Frontier ban list (all five facilities).** The five Frontier callers of
`IsPokemonBannedFromBattleFrontier` get "not banned": `PartyIsValidForFrontier` (Tower, Castle, Arcade
registration, 0x0204A62E), `BattleHall_DoesPartyContainEligibleMons` (Hall, 0x0204F0F6) and the party-menu
selection checks for the Tower (0x0207B3AC), Hall (0x0207B438) and Castle/Arcade (0x0207B4C0). Mewtwo, Mew,
Lugia, Ho-Oh, Celebi, Kyogre, Groudon, Rayquaza, Jirachi, Deoxys, Dialga, Palkia, Giratina, Phione, Manaphy,
Darkrai, Shaymin, Arceus and Spiky-eared Pichu can all enter. The function itself is untouched, so the link and
Wi-Fi rulesets that call it (Ubers clause, two-legendary limit) work as in retail.

**Species Clause and Item Clause.** `PartyIsValidForFrontier` no longer drops a Pokemon for a duplicate item
(0x0204A63A) and no longer requires a unique species/item team (0x0204A684); the Tower's registered-team check
`FrontierFieldSystem_PartyHasDuplicateSpeciesOrItems` returns 0 (0x0204AB10); the party-menu confirm checks for
the Tower (`sub_0207BA78`, species and items) and Castle/Arcade (`sub_0207BB88`, species) return 0.

**Soul Dew.** The two `BATTLE_TYPE_FRONTIER` gates in `CalcMoveDamage` are gone (0x0225736C attacker,
0x0225739A defender), so Latias/Latios holding the Soul Dew get +50 % Sp. Atk and Sp. Def in the Frontier too.
The link-battle Soul Dew rule is a Wi-Fi ruleset entry and stays.

**Arceus form-typing.** An Arceus with Multitype and no Plate takes the type of its form (form id = type id,
including the ??? form 9) instead of turning Normal; with a Plate it behaves as in retail.
`GetArceusTypeByHeldItemEffect` (0x02071C28) is rewritten as a 16-entry table lookup that keeps its old entry
and adds a second entry (0x02071C2A) that returns a fallback instead of Normal when no Plate is held; its unused
tail (0x02071C50-0x02071C9E) is zero-filled. Callers: the party/PC `TYPE_1`/`TYPE_2` getter
(`GetBoxMonDataInternal`, 0x0206EBF0, fallback = the form), `BoxMon_UpdateArceusForm` (0x02071C00, the form is
rewritten only when a Plate is held, so viewing the party or moving items no longer resets a PKHaX-set form), the
battle form check (`Battler_CheckWeatherFormChange`, 0x02256CE2, battle form re-derived only with a Plate) and
`Battler_GetType` (0x02258570, no Plate keeps the battler's own type instead of Normal). Taking a Plate away
leaves Arceus in the Plate's form, as in the Platinum set. The five Arceus sites belong together (the callers
use the new entry), so `--features` treats them as one feature.

**Forme persistence (Giratina-O, Shaymin-Sky, Rotom).** `BoxMon_UpdateGiratinaForm` sets Origin when the
Griseous Orb is held and otherwise leaves the form alone (0x02071CDC); Giratina-O no longer reverts in battle
without the Orb (0x02256D76; it still reverts if it Transformed, as in retail); `BoxMon_UpdateShayminForm`
ignores requests for Land Forme, which covers night, the PC, the Day Care and trades (0x02071D92; the Gracidea
still turns a Land Shaymin into Sky); the battle subscript that turns a frozen Shaymin-Sky back
(`a/0/0/1` member 293, `CheckShayminForm`) ends at once (one word, 0x20 -> 0xE0); the Day Care
(`ScrCmd_DaycareSanitizeMon`, 0x0204D040) and the pre-communication party check (`ScrCmd_CommSanitizeParty`,
overlay 1 0x022013D4) no longer reset Giratina, Rotom or Shaymin forms (the Griseous Orb is still moved to the
bag there). Once Origin or Sky, a Pokemon stays that way until you change it in PKHaX.

| site | feature | region | function (pokeheartgold) | address | bytes | new code |
|---|---|---|---|---|---|---|
| ban-1 | banlist | ARM9 | `PartyIsValidForFrontier` | `0x0204A62E` | 4 | `movs r0,#0` instead of the ban-list call |
| ban-2 | banlist | ARM9 | `BattleHall_DoesPartyContainEligibleMons` | `0x0204F0F6` | 4 | the same |
| ban-3 | banlist | ARM9 | `sub_0207B364` (Tower party menu) | `0x0207B3AC` | 4 | the same |
| ban-4 | banlist | ARM9 | `sub_0207B418` (Hall party menu) | `0x0207B438` | 4 | the same |
| ban-5 | banlist | ARM9 | `sub_0207B4A0` (Castle/Arcade party menu) | `0x0207B4C0` | 4 | the same |
| clause-1 | clauses | ARM9 | `PartyIsValidForFrontier` | `0x0204A63A` | 2 | never drops a Pokemon for a duplicate item |
| clause-2 | clauses | ARM9 | `PartyIsValidForFrontier` | `0x0204A684` | 4 | `SpeciesAndItem_ValidateAllUnique` -> TRUE |
| clause-3 | clauses | ARM9 | `FrontierFieldSystem_PartyHasDuplicateSpeciesOrItems` | `0x0204AB10` | 4 | returns 0 |
| clause-4 | clauses | ARM9 | `sub_0207BA78` (Tower confirm) | `0x0207BA78` | 4 | returns 0 |
| clause-5 | clauses | ARM9 | `sub_0207BB88` (Castle/Arcade confirm) | `0x0207BB88` | 4 | returns 0 |
| souldew-1 | souldew | overlay 12 | `CalcMoveDamage` (attacker) | `0x0225736C` | 2 | Frontier gate removed |
| souldew-2 | souldew | overlay 12 | `CalcMoveDamage` (defender) | `0x0225739A` | 2 | Frontier gate removed |
| arceus-1 | arceus | ARM9 | `GetArceusTypeByHeldItemEffect` | `0x02071C28` | 118 | table lookup with a fallback entry; tail zero-filled |
| arceus-2 | arceus | ARM9 | `BoxMon_UpdateArceusForm` | `0x02071C00` | 32 | form set only when a Plate is held |
| arceus-3 | arceus | ARM9 | `GetBoxMonDataInternal` | `0x0206EBF0` | 8 | type from the form when no Plate |
| arceus-4 | arceus | overlay 12 | `Battler_CheckWeatherFormChange` | `0x02256CE2` | 30 | battle form changed only with a Plate |
| arceus-5 | arceus | overlay 12 | `Battler_GetType` | `0x02258570` | 2 | no Plate keeps the battler's type |
| forme-1 | formes | ARM9 | `BoxMon_UpdateGiratinaForm` | `0x02071CDC` | 2 | no Orb: form kept |
| forme-2 | formes | ARM9 | `BoxMon_UpdateShayminForm` | `0x02071D92` | 10 | Land Forme requests ignored |
| forme-3 | formes | overlay 12 | `Battler_CheckWeatherFormChange` | `0x02256D76` | 2 | Giratina-O kept in battle without the Orb |
| forme-4 | formes | ARM9 | `ScrCmd_DaycareSanitizeMon` | `0x0204D040` | 2 | form reset skipped |
| forme-5 | formes | overlay 1 | `ScrCmd_CommSanitizeParty` | `0x022013D4` | 2 | form reset skipped |
| forme-6 | formes | `a/0/0/1` member 293 | `CheckShayminForm` battle subscript | word 0 | 4 | `0x20` -> `0xE0`, the subscript ends at once |

## Take every starter and trade with yourself (2026-12-08, untested)

The script's `takeall` feature (on by default; it needs `exclusives`) adds:

* Elm's lab: after you have your starter, the starter machine offers the other two Johto starters (a menu of the ones not yet taken, then the game's own give). Once all three are taken it says what it said before.
* Oak's lab: taking one Kanto starter no longer hides the other two balls or blocks them; each ball can be taken once.
* Steven in Saffron City: after you take a Hoenn starter he stays and asks you to come back; talking to him again shows a menu of the starters not taken yet. He leaves (as before) after the third.
* Violet City, Kyle: after his Bellsprout-for-Onix trade he offers to trade again; you pick a party Pokemon and get it back through the game's own trade scene. A Pokemon that evolves by trading (with its held item where needed) evolves, the same way as a link trade. Eggs are refused.

How: script edits in `a/0/1/2` members 740, 837, 843, 864 (in-place overwrites plus code appended to the member) and new lines appended to `a/0/2/7` banks 537, 543, 562; both archives grow and are moved to the free space at the ROM end. The trade wrapper (268 bytes) goes into ITCM right after the `exclusives` wrappers (0x01FF86A0); the `CallTask_NPCTrade` task literal (0x02067A5C) points to it. The grown ARM9 no longer fits before the ARM9 overlay table, so the table moves to the ROM end. New flags 0x18C-0x18E (Johto) and 0x230-0x232 (Hoenn), unused by the game. HeartGold and SoulSilver get the same edits. HG/SS has no fossil choice (Rock Smash gives fossils at random).

Checked (2026-12-08, on the `hgss_unnerf.py` output): the script gives `bed05fd1...` / `76f8e0e8...` from the clean dumps (`--features` without `takeall` still gives the catch-every-Pokemon output `115d2614...` / `715b4923...`; since the 2026-12-09 update added species to its catch-every lists (#93) the script gives `4a8892dc...` / `d1d14070...`, without `takeall` `758e7564...` / `1bb428a9...` (checked 2026-12-09, ndspy 4.2.0), and it still prints the 12-08 hash as the expected one; the patch files are not affected); the edited archive members equal the ones the builder makes; the trade wrapper was run from both patched ROMs in an ARM emulator (other trades untouched, self-trade copy, trade evolution started and finished); both ROMs boot on libmds to the opening and load a completed save into the overworld. Not checked: playing through the four scripts, a PKHeX check of a Pokemon they give, a console.

Builder: `../block-sources/nds-gen4-5/builders/takeall-gen4/takeall_hgss.py` (writes the recipe that is in `hgss_unnerf.py` as `TAKEALL`).

## Catch every Pokemon (2026-12-08, untested)

The script's `exclusives` feature (on by default) puts every wild Pokemon the other version has and this one lacks into this version's own encounter tables, on the same map, encounter type (morning, day and night grass, surfing, rock smash, the three rods) and slot, at the other version's levels. A Pokemon of such a species is caught as a Pokemon of the other version (origin game SoulSilver in HeartGold, HeartGold in SoulSilver), so it is legal; every other Pokemon keeps this version as its origin. The two origin wrappers (one around adding a caught wild Pokemon to the party, one around the capture writing the origin game) sit in free ITCM space; the encounter edits are same-size writes into `a/0/3/7` (HeartGold) or `a/1/3/6` (SoulSilver). No species of this version leaves the wild.

| HeartGold gains (caught as SoulSilver) | SoulSilver gains (caught as HeartGold) |
|---|---|
| Vulpix, Meowth, Persian, Ledyba, Ledian, Teddiursa, Ursaring, Delibird, Skarmory (143 slots) | Mankey, Primeape, Growlithe, Spinarak, Ariados, Gligar, Mantine, Phanpy, Donphan (99 slots) |
| Mawile, Gulpin (swarm only in SoulSilver): added 2026-12-09, see "Other version's swarms" above | Sableye, Baltoy (swarm only in HeartGold): added 2026-12-09, see above |

Headbutt trees are not changed. `hgss_unnerf.py --features` without `exclusives` still gives the earlier output (`93f95059...`, `587ecbb1...`).

Checked (on the `hgss_unnerf.py` output): the origin wrappers were run from the patched ROMs in an ARM emulator for every species and origin value; a Pokemon built for every placed slot passes PKHeX legality as a wild Pokemon of the other version (242 of 242) and fails as one of this version (242 of 242); both ROMs boot on libmds to the opening, and a completed HeartGold save loads into Ice Path and gives wild battles whose Pokemon carry HeartGold as origin. Not checked: playing, catching a placed Pokemon on a console.

Analysis tool: `../block-sources/nds-gen4-5/builders/exclusives-gen4/hgss4.py`.

## Skipped, and why

| feature | why |
|---|---|
| 6-Pokemon Battle Tower singles | out of scope for this beta (stream S8-22b); needs the struct-tail widening that is not built yet |
| AbilityLock | Platinum's AbilityLock source patch is not in the Compendium and its location was never found, so there is nothing to carry over |
| Platinum's "Arceus doubles" change | no source and no HG/SS analogue identified; two Arceus in one team already work because the Species Clause is gone |
| Level cap | nothing to lift: HG/SS have no Frontier entry cap (the Tower, Castle and Arcade party menus allow Lv 100). The Lv 50 rule is a scaling rule (Pokemon above 50 fight at 50), kept as the Black 2/White 2 set keeps it |
| Battle Hall Lv 30 minimum and same-species pair | not clauses: the Hall scales opponents from your Pokemon's level and keeps its records per species, so these stay |
| Link/Wi-Fi rulesets | the Soul Dew rule, Ubers clause and two-legendary limit of the link rulesets are not Frontier rules and stay as retail |
| Receptionist's list of banned Pokemon | text only; it can still name legendaries when you have too few eligible Pokemon for other reasons |

## Older Un-Nerf-only builds

`python3 hgss_unnerf.py <clean dump>` still writes the Un-Nerf + catch every + take every choice ROM
(`bed05fd1...` HeartGold, `76f8e0e8...` SoulSilver before the 2026-12-09 update; `4a8892dc...` / `d1d14070...` since), which is the first step of the builder; it is not the default.
