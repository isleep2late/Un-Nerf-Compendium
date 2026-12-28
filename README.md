# The Un-Nerf Compendium

**2026-12-16:** the default Gen 1 patches make the Pokemon Tower Marowak catchable (stored types Ground / Ghost), and the default Gen 1 to Gen 4 patches make TMs reusable (Gen 5 and later games already do); details at the top of each game's README. In Gen 1 and Gen 2 a TM also cannot be tossed or sold; in Gen 3 it can still be sold, and in Gen 4 it can still be tossed or sold. Every one of these ROMs was checked on an emulator core (a TM taught twice, count unchanged); nobody has played them through.

A one-stop collection of patches that restore Pokemon games to how a lot of us wish they still played:
un-nerfed abilities and items, lifted Battle Frontier / Subway / Maison / Tree / Tower ban lists and
clauses, form-driven typing, and permanent alternate formes, across **Generations 3 through 9 plus
BDSP**. The included **PKHaX** save editor (desktop and mobile) adds Gen 1-2 save editing, an
all-games level-255 cap, **emulator save-state editing for Gens 1-7** — including the Space World '97
prototype and live in-battle typing edits — and now opens **ROM hack saves** (beta, see
[ROM hack saves](#rom-hack-saves-beta)). A smaller Linux version is new too.

> You supply your own **legally-dumped** games. **Nothing copyrighted is distributed here, so do NOT
> ask for ROMs, CIAs, or saves** - only small patch tools and patch files.

Join our Discord: https://discord.gg/hackmons

---

## What is included

| Gen | Game(s) | What it removes / restores | Delivered as | Folder |
|-----|---------|----------------------------|--------------|--------|
| 1 | Red/Blue/Yellow | RBY sprite/type "desync" combos; **level up to 255**; **"No Move" glitch move (0x00)**; **Any% 2-swap save corrupter** (patches the save file exactly as it is on disk: party count 255 + valid checksum, timestamped backup first, Trainer ID untouched, unsaved editor changes not included — desktop and mobile) | PKHaX | `PKHaX/` |
| 2 | Gold/Silver/Crystal | **level up to 255** in the save editor;  **"No Move" glitch move (0x00)** | PKHaX | `PKHaX/` |
| **UNTESTED DRAFT** 1 | Red / Blue | **2026-12-28: Bill's garden** behind his house, and glitch Pokemon safe to catch there and in Glitch City; build 16 (default since 2026-12-08): **Pikachu learns Surf and Fly**; **Mew behind the truck** at the Vermilion dock (return after the S.S. Anne has left, STRENGTH, press A on the truck); **Pokemon Center New York moves** on wild and gift Pokemon (1 in 2); **all three starter balls, both Mt. Moon fossils and both Fighting Dojo balls can be taken**, and the post-game of build 16 | IPS + BPS | `gen1_rb/` |
| **UNTESTED DRAFT** 1 | Yellow | **2026-12-28: Bill's garden** behind his house, and glitch Pokemon safe to catch there and in Glitch City; build 16 (default since 2026-12-07): the Red / Blue set, plus **the starter Pikachu can evolve** and the Raichu still follows you with its friendship kept, **the EEVEE and CLEFAIRY balls in Oak's lab can be taken** (checked on an emulator core), and the post-game of build 16 | IPS + BPS | `gen1_yellow/` |
| **UNTESTED BETA** 1 | Aka / Midori / Ao (Japanese Red / Green / Blue) | **2026-12-28: Bill's garden** behind his house, and glitch Pokemon safe to catch there and in Glitch City; the Red / Blue set on the Japanese games, in two forms: **Japanese text kept** (Aka, Midori and Ao) and **English translation + Un-Nerf** (Red, Green, Blue; on pocketrgb-en v1.0.1) | IPS + BPS | `gen1_rgb_jp/` |
| **UNTESTED DRAFT** 1 | Pocket Monsters Pikachu (Japanese Yellow, Rev 0 to 3) | **2026-12-28: Bill's garden** behind his house, and glitch Pokemon safe to catch there and in Glitch City; build 13 (default since 2026-12-07): the Yellow set on the Japanese game, Japanese text kept (no English form), with **the EEVEE and CLEFAIRY balls in Oak's lab** (checked on an emulator core on all four revisions) and the post-game of build 13 | IPS + BPS | `gen1_yellow_jp/` |
| **UNTESTED BETA** 2 | Gold / Silver | **Pikachu learns Surf and Fly**; **Pokemon Center New York moves** on wild Pokemon and hatching eggs (1 in 2) | IPS + BPS | `gen2_gs/` |
| **UNTESTED BETA** 2 | Crystal (1.0 and 1.1) | **Battle Tower** ban list (Mewtwo, Mew, Lugia, Ho-Oh, Celebi) + Species/Item Clause + level limit removed, **auto-level to the room's level**; **Pikachu learns Surf and Fly**; **Pokemon Center New York moves** on wild Pokemon and hatching eggs (1 in 2) | IPS + BPS | `gen2_crystal/` |
| **UNTESTED BETA** 2 proto | **Space World '97 demo** (Gold / Silver prototype) | **working Save and Continue** (the prototype could not keep a game), for Gold and Silver with and without the debug menu, and as **English translation + saving** for Gold (on pokegold-spaceworld-en f4abc3d); keep one save per language | IPS + BPS | `gen2_spaceworld/` |
| 2 proto | **Space World '97 demo** (Gold/Silver prototype) | **save-state (RAM) editing**: party, level 255, DVs, moves, **persistent disguises**, **volatile battle typing** — the unpatched prototype cannot reload its own save, so RAM is the only place edits survive there | PKHaX + PKHaX Mobile | `PKHaX/`, `PKHaX-Mobile/` |
| 1-7 | Retail games in an emulator | **save-state editing** (mGBA, BGB, SameBoy, VBA-M, melonDS, DeSmuME, Citra/Azahar): the embedded cartridge save opens in the full editor and writes back into the state; the live in-RAM party is editable directly — incl. persistent Gen 1 typing/sprite desyncs and mid-battle typing edits for Gens 2-5 | PKHaX + PKHaX Mobile | `PKHaX/`, `PKHaX-Mobile/` |
| 3 | Emerald | Frontier ban list + level cap + Species/Item Clause; Soul Dew un-nerf; any-ability; **level up to 255** in the save editor. The default `3_Emerald_Full_Hackmons_v3.ips` / `bps/Emerald_UnNerf_Full.bps` is the unified one (take every choice, self-trade, catch every, post-game, events, LEVEL255, EVTOTAL, REMATCH, FACILITY, GYMTEAMS); its 2026-12-08 build (`1502df33...`) gave no Pokemon and was rebuilt on 2026-12-09 (`3914e4ef...`: a new game gives the starter, `givemon` and a wild encounter on the mGBA core; the rest is untested). Deoxys forms are only in the older source build (`gen3_emerald/bps/deoxys-forms-before-20261208/`), not in the default; the 6-Pokemon Tower is a separate source patch, not in AllChoices and not checked in game | IPS + source patch + PKHaX | `gen3_emerald/`, `PKHaX/` |
| 4 | Platinum | Frontier ban list + Species/Item Clause; permanent Giratina-O/Rotom/Sky-Shaymin; Soul Dew un-nerf; Arceus form-typing (incl. doubles); 6-Pokemon Tower; AbilityLock; **level up to 255** in the save editor. Covers Platinum rev 0 only (rev 1 dumps are not covered yet); the post-game lane has an open Route 201 fault (HK-10) | xdelta + source patches | `gen4_platinum/` |
| 5 | Black 2 / White 2 | Subway + Institute + PWT ban list + Species/Item Clause (legal party size kept, no PWT freeze); Arceus form-typing; **Pokéstar Studios props usable (no Bad Egg)**; **level up to 255** in the save editor | Python + xdelta + PKHaX | `gen5_bw2/`, `gen45_nds_arceus_typefix/` |
| 6 | Omega Ruby / Alpha Sapphire | Maison ban list + clauses + team-size + 510 EV cap; forme persistence (full Hoopa); Arceus form-typing; **hacked Abilities stay on Xerneas**; **any Pokemon can use Hyperspace Fury**; **level up to 255** in the save editor | Python (cia/3ds) + Azahar load/mods + **one complete patch** | `gen6_oras/`, `gen67_arceus_typefix/` |
| 7 | Ultra Sun / Ultra Moon | Tree ban list + clauses; Prankster/Gale Wings/Parental Bond/Soul Dew un-nerfs (+ matching text); forme persistence; Arceus+Silvally form-typing; **Protean-Arceus/Silvally**; **any Pokemon can use Hyperspace Fury and Dark Void**; **level up to 255** in the save editor. Not yet checked in game: the Tree rules and the Gens 6-7 fixes from #70 | Python (cia; complete patch takes .3ds too) + Azahar load/mods + **one complete patch** | `gen7_usum/`, `gen67_arceus_typefix/` |
| 8 | Sword / Shield | Tower Species/Item Clause; Crowned + Eternamax persistence; Dynamax unlock; **the other version's wild-only Pokemon are wild in both, with their own version as origin** (UNTESTED, `CatchEvery` + `catch_every/`); **level up to 255** in the save editor | LayeredFS pchtxt/ips + BPS + Python | `gen8_swsh/` |
| Switch | Brilliant Diamond / Shining Pearl | Tower ban list + Species/Item Clause; **every version exclusive is wild in both (field and Grand Underground), with its own version as origin** (UNTESTED, `catchevery.pchtxt` + `bdsp_catch_every.py`); **level up to 255** in the save editor | exefs ips/pchtxt + Python | `bdsp/` |
| Switch | Let's Go Pikachu / Eevee | **every version exclusive is wild in both, with its own version as origin** (UNTESTED, `CatchEvery` + `lgpe_catch_every.py`) | exefs ips/pchtxt + Python | `lgpe/` |
| **UNTESTED BETA** Switch | Legends: Arceus 1.1.1 | unified default: B3 take-every-choice, **level up to 255**, EFFORT (any Grit item raises any stat below effort level 10), FACILITY255, FACILITYHACKMONS, TEAMS and REMATCH (MultiBot Hackmons teams), **Wonder Card deliveries** (PCEVENTS), RESPAWNPLUS (Forces of Nature, Darkrai and Shaymin come back) | LayeredFS pchtxt/ips + recipe zip (RomFS BPS) | `legends_arceus/` |
| **UNTESTED BETA** Switch | Legends: Z-A | unified default: **level up to 255**, EVTOTAL, REMATCH, FACILITY255, FACILITYHACKMONS, **event gifts from the Pokemon Center lady** (PCEVENTS) | LayeredFS pchtxt/ips + RomFS BPS + recipe zips | `legends_za/` |
| 9 | Scarlet / Violet | **v1.0.0 Treasures of Ruin stats restored** (the day-one 1.0.1 nerf undone), optional Gen 8 Zacian/Zamazenta/Cresselia stats; **every version exclusive spawns in both versions** (UNTESTED, `sv_catch_every.py`); **level up to 255** in the save editor | Python (extracted romfs personal data) + PKHaX | `gen9_sv/` |
| **UNTESTED BETA** 3 | Ruby / Sapphire (rev 0) | Battle Tower ban list + Lv 50 limit + Species/Item Clause; Soul Dew Tower gate; any-ability (PK3 byte 0x1E) | IPS + BPS | `gen3_rs/` |
| **UNTESTED BETA** 4 | Diamond / Pearl (Rev 5) | Battle Tower ban list + Species/Item Clause + level rules; Soul Dew in the Tower; Arceus form-typing. melonDS check: ban list, Lv 50, Soul Dew, Arceus typing pass; the Tower counter still refuses a party without 3 different species/item pairs | xdelta + BPS + Python | `gen4_dp/` |
| **CORE-PROVEN BETA** 4 | HeartGold / SoulSilver | Battle Frontier ban list (all five facilities) + Species/Item Clause; Soul Dew in the Frontier; Arceus form-typing; permanent Giratina-O/Shaymin-Sky/Rotom. Proven on melonDS in the Battle Tower (2026-12-07, the Un-Nerf-only build before the 2026-12-08 unified default, which has had a boot test and, on 2026-12-09, a wild battle from a save, no gift checked): ban list, clauses, Lv 50, Soul Dew, Arceus typing, Shaymin-Sky, Giratina-O in battle; not yet checked: the other four facilities, Day Care/link form resets, hardware | BPS + xdelta + Python (ndspy) | `gen4_hgss/` |
| **UNTESTED BETA** 5 | Black / White | Subway/link ban list + Species/Item Clause; Arceus form-typing | xdelta + BPS + Python | `gen5_bw/` |
| **UNTESTED BETA** 6 | X / Y | Maison ban list + Soul Dew ban; Maison 510 EV cap; hacked Abilities stay on Xerneas; Arceus form-typing; forme persistence | Python (3ds) + Azahar load/mods (1.0 and 1.5) | `gen6_xy/` |
| **UNTESTED BETA** 7 | Sun / Moon | Tree ban list + clauses; Prankster/Gale Wings/Parental Bond/Soul Dew un-nerfs (+ matching text); forme persistence; Arceus+Silvally form-typing; any Pokemon can use Hyperspace Fury and Dark Void | Python (3ds) + xdelta + Azahar load/mods (1.0 and 1.2) | `gen7_sm/` |
| **UNTESTED BETA** 3 (hack) | Heart & Soul 2.0.6 (Emerald hack) | Frontier ban list + Species/Item Clause; party-menu duplicate checks | IPS + BPS from the plain hack | `hacks/gen3_emerald/heart-and-soul-2.0.6/` |
| **UNTESTED BETA** 3 (hack) | Lazarus 2.0 (Emerald hack) | Frontier ban list + Lv 50 limit + Species/Item Clause; party-menu level cap and duplicate checks | IPS + BPS from the plain hack | `hacks/gen3_emerald/lazarus-2/` |
| **UNTESTED BETA** 3 (hack) | Emerald Seaglass 3.0 (Emerald hack) | Frontier ban list + Lv 50 limit + Species/Item Clause; party-menu level cap and duplicate checks | IPS + BPS from the plain hack | `hacks/gen3_emerald/seaglass-3.0/` |
| **UNTESTED BETA** 3 (hack) | SoulGold GBA 1.1.4 (Emerald hack) | Frontier ban list + Species/Item Clause; party-menu duplicate checks | IPS + BPS from the plain hack | `hacks/gen3_emerald/soulgold-gba-1.1.4/` |
| **UNTESTED BETA** 3 (hack) | Gaia 3.2 (FireRed hack) | Union Room Lv 30 limit; any-ability (byte 0x1E, 2..135); FireRed parity edits | IPS + BPS from the plain hack | `hacks/gen3_frlg/gaia-3.2/` |
| **UNTESTED BETA** 3 (hack) | Odyssey 4.1 (FireRed hack) | Union Room Lv 30 limit; any-ability (byte 0x1E, 2..252); FireRed parity edits | IPS + BPS from the plain hack | `hacks/gen3_frlg/odyssey-4.1/` |
| **UNTESTED BETA** 3 (hack) | Vega Fairy Edition EX 1.4 (FireRed hack) | Union Room Lv 30 limit; any-ability (byte 0x1E, 2..77); FireRed parity edits | IPS + BPS from the plain hack | `hacks/gen3_frlg/vega-1.4/` |
| **UNTESTED BETA** 3 (hack) | Ghost Grey 1.03 (FireRed hack) | Union Room Lv 30 limit; any-ability (byte 0x1E, 2..138); FireRed parity edits | IPS + BPS from the plain hack | `hacks/gen3_frlg/ghostgrey-1.03/` |
| **UNTESTED BETA** 3 (hack) | Unbound 2.1.1.1 (FireRed hack, CFRU) | Union Room Lv 30 invite/accept check only | IPS + BPS from the plain hack | `hacks/gen3_frlg/unbound-2.1.1.1/` |
| **UNTESTED BETA** 3 (hack) | Radical Red 4.1 (FireRed hack, CFRU) | Union Room Lv 30 invite/accept check only | IPS + BPS from the plain hack | `hacks/gen3_frlg/radicalred-4.1/` |
| **UNTESTED BETA** 4 (hack) | Following Renegade Platinum 2.0 (Platinum hack) | Frontier ban list + Species/Item Clause + level and rule caps; Soul Dew in the Frontier; Arceus form-typing; permanent Giratina-O/Sky-Shaymin; AbilityLock. melonDS check: ban list, Tower party-menu duplicates, the Tower counter (Pikachu@Leftovers x3 enters and battles) and Arceus typing pass | xdelta + BPS + Python from the plain hack | `hacks/gen4_platinum/frp-2.0/` |
| **UNTESTED BETA** 5 (hack) | Boundless Black 2 v1.0.9 (Black 2 hack) | level 255; no 510 EV total; edited saves are not erased | xdelta from the plain hack + PKHaX | `hacks/gen5_bw2/boundless-1.0.9/` |
| **UNTESTED BETA** 5 (hack) | Boundless Black 2 v1.0.10 (Black 2 hack) | level 255; no 510 EV total; level 255 in the Battle Subway, Trial House and PWT (a NoFacility patch leaves the facilities as they were); edited saves are not erased | xdelta from the plain hack + PKHaX | `hacks/gen5_bw2/boundless-1.0.10/` |
| **UNTESTED BETA** 5 (hack) | Boundless Black 2 v1.1.0 (Black 2 hack) | level 255 (with Exp. to next level and the exp bar past 100); no 510 EV total; level 255 in the Battle Subway, Trial House and PWT (a NoFacility patch leaves the facilities as they were; an optional NoRules patch lets your Pokemon keep their own level there against level-50 opponents and accepts any team); edited saves are not erased | xdelta from the plain hack + PKHaX | `hacks/gen5_bw2/boundless-1.1.0/` |
| **UNTESTED BETA** 5 (hack) | Boundless Black 2 Definitive Edition v1.0.9.3 (Boundless add-on) | the same as Boundless v1.0.9 | xdelta from the plain add-on + PKHaX | `hacks/gen5_bw2/boundless-definitive-1.0.9.3/` |
| **UNTESTED BETA** 5 (hack) | Boundless Black 2 Definitive Edition v1.0.10.8 (Boundless add-on) | the same as Boundless v1.0.10, with or without the facility change | xdelta from the plain add-on + PKHaX | `hacks/gen5_bw2/boundless-definitive-1.0.10.8/` |
| **UNTESTED BETA** 5 (hack) | Boundless Black 2 Definitive Edition v1.1.0.5 (Boundless add-on by Background_Border_33, https://rep0mancer.github.io/boundless-black-2-graf-keks-definitive-edition/) | the same as Boundless v1.1.0, facility change included (or the optional NoRules patch) | xdelta from the plain add-on + PKHaX | `hacks/gen5_bw2/boundless-definitive-1.1.0.5/` |
| **UNTESTED BETA** 6 (hack) | Rising Ruby 2.1.0 (Omega Ruby hack) | the OR/AS set (Maison rules, EV cap, Xerneas Ability, Arceus form-typing, forme persistence, Hyperspace Fury) | Python (3ds) + Azahar load/mods (IPS + BPS) from the plain hack | `hacks/gen6_oras/rising-ruby-2.1.0/` |
| **UNTESTED BETA** 6 (hack) | Rutile Ruby 2.2 (Omega Ruby hack) | the OR/AS set (Maison rules, EV cap, Xerneas Ability, Arceus form-typing, forme persistence, Hyperspace Fury) | Python (3ds) + Azahar load/mods (IPS + BPS) from the plain hack | `hacks/gen6_oras/rutile-ruby-2.2/` |
| **UNTESTED BETA** 6 (hack) | Sinking Sapphire 2.1.0 (Alpha Sapphire hack) | the OR/AS set (Maison rules, EV cap, Xerneas Ability, Arceus form-typing, forme persistence, Hyperspace Fury) | Python (3ds) + Azahar load/mods (IPS + BPS) from the plain hack | `hacks/gen6_oras/sinking-sapphire-2.1.0/` |
| **UNTESTED BETA** 6 (hack) | Star Sapphire 2.2 (Alpha Sapphire hack) | the OR/AS set (Maison rules, EV cap, Xerneas Ability, Arceus form-typing, forme persistence, Hyperspace Fury) | Python (3ds) + Azahar load/mods (IPS + BPS) from the plain hack | `hacks/gen6_oras/star-sapphire-2.2/` |
| **UNTESTED BETA** 6 (hack) | Rav-Yin Y (Y hack) | the X/Y set (Maison rules, EV cap, Xerneas Ability, Arceus form-typing, forme persistence) | Azahar load/mods (IPS + BPS) from the plain hack | `hacks/gen6_xy/rav-yin-y/` |
| **UNTESTED BETA** 6 (hack) | Xtreme-Yang X (X hack) | the X/Y set (Maison rules, EV cap, Xerneas Ability, Arceus form-typing, forme persistence) | Azahar load/mods (IPS + BPS) from the plain hack | `hacks/gen6_xy/xtreme-yang-x/` |
| **UNTESTED BETA** 7 (hack) | Nova Sun Expanded 1.9 (Sun hack) | the Sun/Moon set; the two new descriptions go into the hack's own text | xdelta + Azahar load/mods (IPS + BPS) from the plain hack | `hacks/gen7_sm/nova-sun-1.9/` |
| **UNTESTED BETA** 7 (hack) | Umbra Moon Expanded 1.9 (Moon hack) | the Sun/Moon set; the two new descriptions go into the hack's own text | xdelta + Azahar load/mods (IPS + BPS) from the plain hack | `hacks/gen7_sm/umbra-moon-1.9/` |
| **UNTESTED BETA** 7 (hack) | Supernova Sun Expanded 1.0.5 (Ultra Sun hack) | level 255 and no 510 EV total (added 2026-12-12) plus the Ultra Sun / Ultra Moon move and ability set; the two new descriptions merged into the hack's own text | Python (3ds) + Azahar load/mods from the plain hack; a 1.2 update set too (untested) | `hacks/gen7_usum/supernova-sun-1.0.5/` |
| **UNTESTED BETA** 7 (hack) | Penumbra Moon Expanded 1.0.5 (Ultra Moon hack) | level 255 and no 510 EV total (added 2026-12-12) plus the Ultra Sun / Ultra Moon move and ability set; the two new descriptions merged into the hack's own text | Python (3ds) + Azahar load/mods from the plain hack; a 1.2 update set too (untested) | `hacks/gen7_usum/penumbra-moon-1.0.5/` |
| **UNTESTED BETA** 3 | Emerald e-Reader (RestorationProject e-Reader restoration) | the Emerald unified default ported onto the e-Reader ROM, e-Reader / Mystery Gift menu kept; two steps: the RestorationProject patch on the clean dump, then ours (boot, reusable TMs, LEVEL255, PC delivery checked on an mGBA core) | IPS + BPS from the e-Reader ROM | `gen3_emerald_ereader/` |
| **UNTESTED BETA** 3 | FireRed / LeafGreen e-Reader (rev 0, RestorationProject e-Reader restoration) | the FRLG unified default ported onto the e-Reader ROMs, e-Reader / Mystery Gift menu kept; two steps as for Emerald (boot, reusable TMs, LEVEL255, Mystery Gift man checked on an mGBA core) | IPS + BPS from the e-Reader ROM | `gen3_frlg_ereader/` |
| **UNTESTED BETA** GameCube | Colosseum / XD: Gale of Darkness (USA) | battle rules: level min / max, level sum, species and item clause; XD legendary ban and Soul Dew ban (booted for 60 s only) | Python (disc image) + BPS (`main.dol`) | `gc_colosseum_xd/` |
| **UNTESTED BETA** N64 | Pokemon Stadium (USA rev 0 / 1 / 2) | Mewtwo and Mew in every cup, species clause; optional Levels patch also removes the cup level range and level-sum checks (not booted; rev 2 header CRC caveat on hardware). Stadium 2 not covered | IPS + BPS + Python | `n64_stadium/` |
| **UNTESTED BETA** 5 (add-on) | Black / White / Black 2 / White 2 | Poke Transfer takes Pokemon that know HMs; applies **after** the main Gen 5 patch; needs FlashMe or an emulator for Download Play | xdelta + BPS from the Un-Nerf output | `gen5_poketransfer/` |

### Untested beta folders

The folders marked **UNTESTED BETA** in the table above were built on 2026-10-23 with no in-game test: nobody has
booted a patched game, entered a facility or fought a battle with them yet. Each was made from static analysis
(decompilations, reference builds and disassembly), and every check was static: the main one is that every patch
re-applies to its stated input and gives the expected output byte for byte. Each folder's README says UNTESTED BETA at the top and names the
exact input dump it needs. Keep a backup of your save before you try one, and please report what misbehaves.

- `gen1_rb/` (Red / Blue), `gen1_yellow/` (Yellow), `gen2_gs/` (Gold / Silver), `gen2_crystal/` (Crystal): built on
  2026-11-23 from the pret disassemblies; the new routines were run in an emulator with test inputs, the games
  themselves were not played
- `gen1_rgb_jp/` (Japanese Red / Green / Blue and their English translation), `gen1_yellow_jp/` (Japanese Yellow),
  `gen2_spaceworld/` (Space World '97 demo, saving): built on 2026-11-29; an automated tester played them in one
  emulator (PyBoy) by key presses, no person has played them
- `gen3_rs/` (Ruby / Sapphire), `gen4_dp/` (Diamond / Pearl), `gen5_bw/` (Black / White), `gen6_xy/` (X / Y),
  `gen7_sm/` (Sun / Moon). `gen4_dp/` was run on the melonDS core on 2026-12-07 (one check failed, see its README)
- `gen4_hgss/` (HeartGold / SoulSilver), marked **CORE-PROVEN BETA**: run on the melonDS core on 2026-12-07 (the Un-Nerf-only build; the 2026-12-08 unified
  default has had a boot test and, on 2026-12-09, a wild battle from a save, no gift checked); the Battle Tower checks pass, the other four Frontier facilities and hardware are not checked yet (see its README)
- `hacks/gen3_emerald/`: `heart-and-soul-2.0.6/`, `lazarus-2/`, `seaglass-3.0/`, `soulgold-gba-1.1.4/`
- `hacks/gen3_frlg/`: `gaia-3.2/`, `odyssey-4.1/`, `vega-1.4/`, `ghostgrey-1.03/`, `unbound-2.1.1.1/`, `radicalred-4.1/`
- `hacks/gen4_platinum/frp-2.0/`
- `hacks/gen5_bw2/boundless-1.0.10/`
- `hacks/gen5_bw2/boundless-1.0.9/`
- `hacks/gen5_bw2/boundless-1.1.0/`
- `hacks/gen5_bw2/boundless-definitive-1.0.10.8/`
- `hacks/gen5_bw2/boundless-definitive-1.0.9.3/`
- `hacks/gen5_bw2/boundless-definitive-1.1.0.5/`
- `hacks/gen6_xy/`: `rav-yin-y/`, `xtreme-yang-x/`
- `hacks/gen7_sm/`: `nova-sun-1.9/`, `umbra-moon-1.9/`
- `hacks/gen7_usum/`: `supernova-sun-1.0.5/`, `penumbra-moon-1.0.5/`
- `gen3_emerald_ereader/`, `gen3_frlg_ereader/` (e-Reader UNC), `gc_colosseum_xd/`, `n64_stadium/`, `gen5_poketransfer/`:
  added 2026-12-17; each README says what was checked and what is untested

The `hacks/` patches go from the **plain hack** (as its author ships it) to the Un-Nerf build of that hack; they do
not apply to the vanilla game.

*Please note that lvl 255 is an experimental feature across all games. YMMV.*

*On the Gen 9 stat restore: no Sword/Shield update ever changed a base stat — the Treasures of Ruin
and the Zacian/Zamazenta/Cresselia values all changed inside Scarlet/Violet (the day-one 1.0.1 patch
and the Gen 8→9 transition respectively), so `gen9_sv/` restores those. The Neutralizing Gas behavior
change (SV 3.0.0) is code-side rather than a stat, so the folder documents your options instead of
pretending to patch it.*

PKHaX (a patched PKHeX save editor) lives in `PKHaX/` (Windows), `PKHaX-Linux/` (Linux) and
`PKHaX-Mobile/` (Android and iOS). The built programs go on the rolling **PKHaX** GitHub Release; see
[Where to get PKHaX](#where-to-get-pkhax).

To keep some features and drop others, see **[Features / how to disable each one](#features--how-to-disable-each-one)**
at the bottom - it lists, per game, exactly which patch / tagged block / byte to omit for each feature.

---

## General requirements

- **Python 3** (3.8+), standard library only - nothing to install. Windows users can double-click the
  `.bat` runners (the USUM ones are now in `gen7_usum/`).
- Your own **dumped** game file. 3DS must be **decrypted** (e.g. a GodMode9 dump). For xdelta patches
  (gen 4/5) use Delta Patcher or `xdelta3 -d -s "clean.nds" patch.xdelta out.nds`. For IPS use Lunar
  IPS / Flips. For Switch use LayeredFS.
- Every tool checks the original bytes before writing and outputs a new file, so it cannot silently
  corrupt the wrong input. **Test in a fresh battle after a clean boot, not from an old save state.**

---

## PKHaX

A patched PKHeX. On top of stock it adds: Gen-1 RBY sprite/type desync combos; an **all-games level-255
cap** (HaX mode lets you set any Pokemon's stored party level up to 255 in every generation and it
persists in-game — see "Level 255" below); the **Gen-1 "No Move" glitch move** (a dropdown entry for move `0x00`,
separate from `(None)`, that keeps its PP and slot so the corrupted move is selectable in battle on
real hardware); the **Gen-1 Any% 2-swap save corrupter** (`Tools > Corrupt Gen 1 save...` on desktop, a
button on mobile: always writes a timestamped backup first, then patches the file exactly as it is on disk — party
count 255, checksum recomputed so CONTINUE loads it, the Trainer ID never touched, unsaved editor changes not
included; byte-identical to the standalone `corrupt-save-gen1.py`); a Gen-3 any-ability dropdown (all 78, written to PK3 0x1E for the patched
Emerald); **Space World '97 save-state (RAM) editing** (party, disguises, battle typing — desktop and mobile); Deoxys form box icons; status-condition editing in every generation (a dropdown for Gen 1/2,
a lower-left clickable icon for Gen 3+ — see "Status condition editing" below); and loosened legality
where the un-nerf ROMs make otherwise-"illegal" mons valid. New: **ROM hack saves** and a Gen 3
**Enigma Berry editor** (both below). It is built on PKHeX 26.12.02. Source is in `PKHaX/`; how to
build each version is in `PKHaX/PKHaX_README.md`.

### Where to get PKHaX

There are three versions: Windows, Linux, and the phone app (Android and iOS). They use the same save code and
the same ROM hack library, but not every version has every page (see the notes).

| Version | Release file (to be attached, see below) | Notes |
|---|---|---|
| Windows (x64) | `PKHaX_win-x64_net10.zip` | Unzip and run `PKHaX.exe`. Needs the .NET 10 Desktop Runtime. **NOT VERIFIED:** this version has not been run on Windows. |
| Linux (x64) | `PKHaX-linux-x64.tar.gz` | The program inside is one self-contained file, no runtime needed: `tar -xzf PKHaX-linux-x64.tar.gz`, then `./PKHaX-linux-x64/PKHaX`. A smaller window: no event flags, mystery gifts, batch editor, box layout tools, legality panel, Enigma Berry page or Export profile. Run only with Unbound, on an earlier build of this version. |
| Android | `PKHaX.apk` | See "PKHaX Mobile" below. Run in an Android emulator only, not yet on a phone. |
| iOS | `PKHaX-unsigned.ipa` | See "PKHaX Mobile" below. **NOT VERIFIED:** no iOS build with ROM hack support has been made or run yet. |

The builds with ROM hack support will be attached to the rolling **PKHaX** release:
https://github.com/isleep2late/Un-Nerf-Compendium/releases/tag/PKHaX. Files on that release dated before
2026-11-22 are older builds without ROM hack support.

The Windows exe does not work under Wine 9.0 (any menu stops it), so it is not a way to run PKHaX on Linux; use
the Linux version.

### ROM hack saves (beta)

PKHaX can now read a ROM hack's tables and open its saves, with the hack's own Pokemon, moves, items and abilities.
For a few hacks it can also write them. **This is a beta.** Read the tables below before you edit, and keep a
copy of your save.

**How to use it:**

1. Open "ROM hacks": **File > ROM hacks...** on Windows, the left side of the window (or Browse) on Linux,
   the **ROM hacks** card on Android.
2. Add the hack: either the hack's ROM, or its patch plus your own clean game. Patches can be IPS, IPS32,
   UPS, BPS or xdelta. UPS, BPS and xdelta patches name the clean game they need and refuse a wrong one.
   An IPS patch cannot check its input, so choose the right game yourself. An exported profile
   (`.pkhaxprofile.json` or `.is2lprofile`) also works.
3. PKHaX reads the hack's tables (species, moves, items, abilities, level-up moves) and its save format, and
   says how many species, moves, items and abilities it found.
4. Open the hack's save. When asked "Which game is this save from?", pick the hack.

**PKHaX downloads no ROM or patch, and no ROM is copied.** PKHaX keeps only the tables it read from your own file, on
your device: `~/.local/share/pkhax/hacks/` on Linux, a `pkhax/hacks/` folder in your local app data on
Windows and Android. GB, GBC, GBA and DS ROMs are read. 3DS images are not read; they are refused with a
message.

**Which hacks' tables were read.** Run over copies of 27 hack ROMs, every table of the hack's generation was
read on 19 of them, including Inclement Emerald, Scorched Silver, Team Rocket Edition, Super MarioMon,
Seaglass, Heart & Soul, SoulGold GBA and Crystal Clear. Unbound 2.1.1.1 gives 1294 species, 930 moves, 729
items and 293 abilities. Some tables are short on Elite Redux, Ghost Grey and Yellow Legacy Plus (move stats)
and Pokemon Brown (moves and items). PKHaX refuses Lazarus, Star Beasts, Polished Crystal and Prism. This was
measured with the PKHaX library on the ROM files, not in the app windows, except for Unbound (Linux and an
Android emulator).

**Which hack saves can be written.** A save in a hack's own format (CFRU or expansion) is written only for the
exact ROM images below. For each one,
a save edited with PKHaX's save code was booted in the real game (mGBA), the game showed the edits, saved from
its own menu, and every listed field came back.

| Hack (exact ROM) | Save format | Fields the game kept | Measured |
|---|---|---|---|
| Unbound 2.1.1.1 (SHA-1 `b4776b82...`) | CFRU | Species, Nickname, Moves, IVs, EVs, EXP, Party level, Held item, Ball, Friendship, Hidden ability | In the game. Also end to end in the Linux version (an earlier build of this version): a party nickname and an IV edited and saved there, and real Unbound loaded the save and showed the new nickname. |
| Radical Red 4.1 (SHA-1 `964f951a...`) | CFRU | the same 11 fields | In the game, with PKHaX's save code; not through an app window. |
| Emerald Seaglass 3.0 (SHA-1 `b9f4d332...`) | expansion | Nickname, Moves, IVs, EVs, Nature, Ability slot, Held item, Ball, Friendship | In the game, with PKHaX's save code; not through an app window. Species, EXP and level are not in this list. |

- Any field not in the list stays locked. Money was not edited in these runs; PKHaX locks it while it does not
  know where the hack keeps money. CFRU boxes 23 to 25 are never written.
- In this version a **party** Pokemon's species, EXP and level stay locked in the app, even on these three ROMs.
  Boxed Pokemon are not under that lock. (This is what the code does; not seen on a screen.)
- Every write first makes a dated backup beside the save (`<save>.<date-time>.bak`). PKHaX never overwrites
  or deletes a backup. If the backup fails, nothing is written. If the file changed since it was opened, nothing
  is written. After a write in a hack's own format, open the save again before the next edit. (Seen on Linux. On
  Windows this is what the code does; not seen on a screen.)
- On **Android, hack saves in a hack's own format are always read-only**: the party is shown, the boxes are
  only counted.

**Which hack saves open read-only.**

- Unbound with the Z-A Megas 1.2 add-on (its tables are read: 1314 species, 769 items), any other build of
  Unbound or Radical Red, and other CFRU hacks.
- Every other expansion hack or version, and Heart & Soul.
- Hacks that keep the retail save layout when opened in the hack editor.
- Hacks that open in the normal editor (the save keeps the retail layout) are read-only when the hack has
  species, moves or items PKHeX cannot hold, when PKHaX cannot tell the save format, or when writing the save
  back unchanged would change bytes. Otherwise PKHaX allows the write. **NOT VERIFIED:** no save written this
  way has been loaded in a game.
- A Gen 3 save that looks like the retail game (Emerald, FireRed/LeafGreen, Ruby/Sapphire) asks whether it is
  from the unmodified game, and stays read-only until you say yes.
- If PKHaX tells you to run "Check this hack's saves", that check is not in this version; the save stays
  read-only.

**What is refused.** 3DS images (a profile exported from isleep2late Files works instead); a file PKHaX does not recognise; a profile with no
tables; the wrong clean game for a UPS, BPS or xdelta patch; a hack's own save format before its ROM is added.
On Android also: ROMs and patched results above 64 MiB, and a CFRU save inside a save state.

On Android, an Unbound save can be refused once with "PKHaX noted 0x01121999 for this hack". Add the hack's
ROM again in ROM hacks, then open the save again; it then opens (seen in an Android emulator).

### Enigma Berry editor (Gen 3)

Edits the e-Reader berry record (what item 175, the Enigma Berry, does) in Ruby, Sapphire, Emerald,
FireRed and LeafGreen saves, with presets such as "Quick Claw, always first" and "Focus Band, always holds".
Windows: **Enigma Berry (e-Reader berry record)...** in the Gen 3 Misc editor. Android: a page. The Linux
version has none. Only the active save slot is edited. Hack saves show the record read-only.

- **Measured in real Emerald:** with the record set this way, Quick Claw at 100 or 101 moved first 20 of 20
  turns against a faster wild Pokemon (0 of 20 at 0, 3 of 20 at the stock 20), and Focus Band at 100 held at
  1 HP for 17 turns. Those test saves were written by a script that uses the same layout, not by PKHaX.
- **NOT VERIFIED:** a save written by PKHaX's Enigma Berry form or page loaded in a game; FireRed, LeafGreen,
  Ruby and Sapphire in a game; the berry's CHECK TAG text (do not open its tag screen). The Windows form and
  the Android page have not been seen on a screen.

### PKHaX: NOT VERIFIED

- **Windows:** nothing of the new version was run on Windows. File > ROM hacks..., the hack save editor,
  Export profile and the Enigma Berry form are built but have not been seen on a screen. Under Wine 9.0 any
  menu stops the program.
- **Windows faults known from the code (the last one seen under Wine):** the move legality marks in the Pokemon editor stay on while a hack
  is active; changing the language with a hack save open shows stock names until you open it again; a save
  state's live party is not checked against your ROM hacks; a CFRU save inside a `.zip` opens read-only as
  FireRed instead of being refused; a ROM given as the start argument is ignored.
- **Linux:** run only with Unbound 2.1.1.1 and its megas build, on an earlier build of the same version.
  Untested: any other hack, drag and drop from a file manager. Seen and not fixed: an Unbound Beldum's ability
  line reads "Slot 2: -------". A hard-linked save is split from its other names by a write. After a write that
  does not read back, the backup is not put back (PKHaX names it and refuses further writes).
- **Android:** run only in an emulator (API 35, x86_64), never on a phone. The Two saves page cannot open a hack's
  own-format save as save B, and was not run.
- **iOS:** no build from this source; no ROM hack feature was run on iOS.
- Hack saves that keep the retail layout: no written save loaded in a game (for example Renegade Platinum).
- The six Z-A ability names of the megas add-on.
- The licence list shipped with the Linux version has not been checked against its contents.

### Emulator save states — Gens 1-7

Save-state editing is no longer SpaceWorld-only. PKHaX opens **emulator save states** for the retail
Gen 1-7 games and finds every piece of Pokémon data inside:

| Emulator | State | Consoles |
|---|---|---|
| **mGBA** | `.ss0`-`.ss9` (PNG-wrapped or raw) | Game Boy, Game Boy Color, Game Boy Advance |
| **BGB** | `.sn0`-`.sn9`, `.sna` (BESS) | Game Boy, Game Boy Color |
| **SameBoy / Emulicious** | `.s0`-`.s9`, BESS states | Game Boy, Game Boy Color |
| **VisualBoyAdvance-M** | `.sgm` | GB and GBA |
| **melonDS** | `.ml1`-`.ml9`, `.mln` | Nintendo DS |
| **DeSmuME** | `.dst`, `.ds0`-`.ds9` | Nintendo DS |
| **PyBoy** and other raw dumps | `.state` | Game Boy |
| **Citra / Azahar / Lime3DS** | `.cst` | Nintendo 3DS |

Drop a state on `PKHaX.exe` (or open it in PKHaX Mobile) and a picker shows what was found:

- **The game's save file, when the state carries one.** mGBA and BESS states embed the cartridge
  SRAM, and DS states embed the 512 KB flash save — that is the *complete* save, so it opens in the
  **full editor**: boxes, bag, trainer, everything the save-file editor can do. Exporting offers to
  write the edits back **into the state file** (a `.bak` of the original is kept).
- **The live party in console RAM.** Gen 1/2 parties are located at the exact WRAM addresses from the
  pret disassemblies (Red/Blue, Yellow, Gold/Silver, Crystal are all distinguished automatically);
  Gen 3/4 parties are found by scanning for validly-checksummed encrypted party structures, so
  Emerald/FRLG's save-block ASLR does not matter. Party edits are synced back into RAM, so they are
  live the moment the state is loaded — no in-game save or reset needed.
- **Typing and sprites.** Gen 1 stores each Pokémon's two type bytes *in the party structure*, so Gen 1
  type edits are persistent and battle-live, and the classic sprite/type desync (list byte vs data byte)
  is editable per slot — the same levers PKHaX already exposes for Gen 1 saves. Gen 2 derives types from
  the species except during battle, so a state taken mid-battle offers the volatile battle-typing editor
  (the SpaceWorld model). **Gen 3-7 typing is battle-volatile too, and now editable**: a state taken
  mid-battle offers a battle-typing editor over the engine's live battler structures. Gens 3-5 anchor on
  your party (so Emerald/FRLG's shifting addresses don't matter) and were verified in-game — a wild
  Zigzagoon edited to Steel resists Tackle, and edited to Ghost is immune to it. **Gens 6-7 (X/Y, ORAS,
  SM, USUM on Citra/Azahar)** edit the 3DS battle engine's cached BTL_POKEPARAM type bytes, located by a
  coincidence-proof signature (the decrypted species is repeated inside the block) cross-checked against
  each Pokémon's natural typing, writing both of the engine's double-buffered copies. The offsets and
  the effect were confirmed on a live Azahar battle: writing Ghost onto a Normal-type foe flips a Ghost
  move from "No effect" to "Super effective". In every generation a species swap that keeps the stored
  stats also acts as a Gen-1-style disguise until the game next recalculates.

Coverage now runs **Gen 1 through Gen 7**: Gens 1-3 on mGBA/BGB/VBA-M states, Gens 4-5 on melonDS and
DeSmuME states, and Gens 6-7 on Citra-family `.cst` states (party located by checksum scan inside the
decompressed console RAM; edits are re-compressed into a state the same emulator build loads).
**Nintendo Switch (Gens 8-9 and Let's Go) cannot be supported this way: no Switch emulator has save
states** — not Ryujinx or any of its continuations (the current maintainers explicitly declined the
feature), and not yuzu or any of its forks. On real hardware the equivalent live-RAM route is
sys-botbase + LiveHeX (PKHeX-Plugins), and JKSV for save dumps — both work with stock PKHeX/PKHaX.

The scan never runs over compressed data (a PNG-wrapped state is properly unpacked first), so the
garbage-party false positives of build 2026-08-18 are structurally impossible now. BizHawk `.State`
files are zip+zstd archives and are refused with a clear message rather than misread.

### Space World '97 save states — RAM editing

PKHaX opens **emulator save states** for the 1997 Space World Gold/Silver prototype. Drop one on
`PKHaX.exe` and a SpaceWorld party editor opens: species, level (up to 255), DVs, stat experience,
moves with PP Ups, nickname and OT, **disguises**, and the **battle types**. It also opens the demo's own
32 KB battery file.

Names are read and written in the file's own character map: the prototype's Japanese one, or the Latin
one of the English translation. PKHaX works the language out once when the file is opened (from where the
Pokedex flags sit and from the name bytes) and shows it in the **Names** box (desktop) or the **Name
language** row (mobile). If the guess is wrong, pick Japanese or English there; the choice is remembered
for that file. A file with an empty Pokedex whose names are made only of bytes both maps share cannot be
told apart and is the case where you may have to. A name you did not change is left byte for byte as it
was, and a name that cannot be written in the file's map is refused and the old one kept.

On the unpatched prototype this is RAM editing rather than save editing. Its save routine works and
writes a valid battery file, but the main menu computes the save-file check into `A` and immediately
overwrites it, so `Continue` is unreachable and the game can never load what it wrote; there a save
state is the only place a hacked party survives. A build with a working Save and Continue patch reads
the battery file back, edited party included.

Two SpaceWorld-specific notes:

- **Disguises are persistent.** The game copies level, status, HP and all five stats out of the stored
  party entry and only *then* derives types from the species, so changing the species byte alone gives
  a Pokemon that shows one species' name, dex number, sprite and types while fighting with another's
  stats. The editor's "Disguise (keep stored stats)" box does exactly that.
- **Typing is volatile.** The stored entry has no type bytes at all; the editable copies live in the
  battle structure and are re-derived on every send-out, so a type edit applies to the currently active
  Pokemon and is lost when it switches. The editor only enables that section for a state taken during a
  battle.

Species, base stats, types, moves and the character map all come from the pret `pokegold-spaceworld`
disassembly. Recognition runs only after PKHeX's own save detection has already declined a file, and a
32 KB file is only treated as SpaceWorld when its party block is structurally valid **and** all three of
the prototype's checksums verify — so a Gold/Silver/Crystal save is never at risk of being read as one.

**It works on the phone too.** PKHaX Mobile opens the same states: pick one with "Open save file" and a
**SpaceWorld party** button appears, with the party list, a per-slot editor (species, level, DVs, moves,
nickname/OT, the disguise switch, max/recalculate) and the battle-type rows when the state was taken during
a battle. The PC-box, battle-team, bag and trainer pages hide themselves for a SpaceWorld state, because the
prototype has none of those in a form PKHeX models — the party is the whole product (its PC save routine is
dummied out with an unconditional `ret`).

### PKHaX Mobile — iOS and Android

PKHaX now runs on your phone. `PKHaX-Mobile/` is a **.NET MAUI** app that references this repo's own
`PKHaX/PKHeX.Core` and `PKHaX/PKHaX.Hacks` directly (and compiles the patch readers in `PKHaX/PKHaX.Patching`),
so it inherits **every** fork feature above — Gen-3 any-ability, the Gen-1 sprite/type desync, Deoxys forms,
"No Move", level 255, the ROM hacks card and the Enigma Berry page — and picks up each upstream PKHeX sync
automatically the next time it is built. There is no second copy of the save logic to keep in step. ROM hack
saves in a hack's own format are read-only on the phone (see [ROM hack saves](#rom-hack-saves-beta) above).

It edits the save **in place**, wherever your emulator keeps it: Android uses the Storage Access
Framework with a persisted read/write grant, iOS a security-scoped bookmark, so "Save changes to file"
overwrites the original rather than a copy. The UI is built for touch — a swipeable three-wide box grid,
tap a Pokemon to edit species, level, ability (the full list, so Gen-3 any-ability works exactly as on
desktop), shiny and moves. **Illegal-edit mode is on by default**, which is the whole point of the `HaX`
spelling; a legality read-out is shown but never blocks a write.

Grab `PKHaX.apk` (Android) or `PKHaX-unsigned.ipa` (iOS) from the release assets (the copies there dated
2026-10-05 have no ROM hack support; the new APK will be attached there, and no new iOS build exists yet). Android installs
directly — enable "install unknown apps" for your browser or file manager. The iOS build is unsigned, so
sideload it with **AltStore**, **Sideloadly** or **iMazing**, which re-sign it with your own Apple ID; if
you have a paid Apple Developer account you can instead build an ad-hoc signed copy yourself (see
`PKHaX-Mobile/docs/ios-cloud-build.md`). The app also checks for newer builds on launch (it reads
`https://hackmons.com/downloads/pkhax-latest.json`, not the GitHub release) and offers a one-tap in-place
upgrade that keeps your settings.

Building it yourself: Android needs only the .NET 10 SDK plus the Android SDK and works on Linux,
Windows or macOS — run `PKHaX-Mobile/build-android-local.sh`, or
`dotnet build PKHaX-Mobile/src/PKHaX.Mobile.csproj -c Release -f net10.0-android -p:AndroidPackageFormats=apk`.
That is fine for your own phone; the release APK is built differently (see `PKHaX/PKHaX_README.md`).
iOS binaries can only be produced on macOS (Apple's rule), so the included GitHub Actions workflow
`.github/workflows/build-mobile.yml` builds both platforms on a hosted macOS runner — no Mac of your own
required. It starts on its own only for pushes that change `PKHaX-Mobile/` or `PKHaX/PKHeX.Core/`, not
`PKHaX/PKHaX.Hacks/` or `PKHaX/PKHaX.Patching/`; start it by hand after those. Full notes in `PKHaX-Mobile/README.md` (it does not
describe the ROM hack pages yet).

### Team + PC pop-out, and battle team editing

Two long-standing PKHeX limitations are gone.

**Battle teams are editable.** Stock PKHeX padlocks the box slots your registered battle teams point
at and refuses to write them, so the Pokemon on a battle team could not be edited at all. PKHaX now
allows writes to *battle-team* locks specifically (other lock types, e.g. starters, stay protected),
toggleable in Settings → SlotWrite → `AllowBattleTeamEdits`. A new **Battle Team Manager** lists every
team with its six slots (sprite plus the box/slot it points at), and lets you assign a slot, clear a
slot, clear a whole team, and flip each team's Locked flag. Generation 7 teams are index lists into
your boxes (editing a slot edits the box Pokemon it references); Generation 6's Battle Box is separate
storage and is handled as such.

**Pop-out "Team + PC" window (all generations).** Opens with **Ctrl+T**, or from the box pop-out menu
next to "Single Box" / "All Boxes". It shows your **party**, your **battle teams** (only for saves that
have them), and a full **PC box** with its box switcher side by side, and you can **click and drag
Pokemon freely between all three** — party to box, box to team, team to party, and across to the main
window's box view, exactly like PKHeX's normal drag-and-drop. Dropping onto a Generation 7 team slot
writes the box slot that team slot references; the panels refresh live.

### Level 255 (all games)

Every generation stores a party Pokemon's level as a single byte that the game engine reads directly (the box format has no level byte — only EXP). RBY and GSC read this byte, and so does every later game; no game
clamps a pre-existing level byte back to 100 (the level-up routine only refuses to *raise* a mon past
100, and Gen 2's `CorrectPartyErrors` clamp is dead/unreferenced code). So a save-edited level-255 mon
persists. In HaX mode, PKHaX lets you type a level up to 255 for any Gen-1 (PK1) or Gen-2 (PK2) mon; it
writes the value to the stored level byte (`Stat_Level`) and stops the party-stat refresh from resetting
it. Three small source changes implement this — see `PKHaX/LEVEL255_CHANGES.md`.

Caveats: the 8-bit stat formula overflows at very high levels, so stats may look wrapped rather than
cleanly huge (the level itself stays 255); legality will flag the mon (expected for a HaX feature); and
a >100 mon cannot be traded Gen-1 -> Gen-2 over the Time Capsule (`ValidateOTTrademon` rejects level
>100), so edit each game's save directly.

### Un-Nerf rules on patched saves (untested, 2026-12-03)

PKHaX, PKHaX Mobile and PKHaX for Linux can follow the Un-Nerf add-ons a save was played with: levels up to 255 with
the right experience for each growth curve, EV totals past 510 (252 per stat in Gens 6-9), and the Un-Nerf event flags
shown as their own group. The first time you open a save that looks patched, PKHaX asks once whether to use these rules
for that save; you can change the three switches later. Written and built, not yet tested on a real save. The code is
`PKHaX/PKHaX.Hacks` (the rules library) and each head's Un-Nerf view.

### Status condition editing (all generations)

You can now set a Pokemon's status condition (Sleep / Poison / Burn / Freeze / Paralysis) in every
generation:

- **Gen 1 and Gen 2:** an explicit **Status dropdown** in the editor's "Gen-1:" / "Gen-2:" panel
  (the same panel that holds the Gen-1 sprite/type controls). For Gen 1/2 the chosen status is also
  carried in the Showdown set export/import and shown when you hover a Pokemon's sprite (see "Gen 1/2
  Showdown desync export/import" / `PKHaX/GEN12_DESYNC_CHANGES.md`).
- **All other generations (3+):** a clickable status icon in the **lower-left corner** of the entity
  editor. It is blank (effectively invisible) until a status is set — just click that lower-left area to
  open the picker and choose a status; once set, the matching status sprite appears there. (Visibility is
  controlled by the existing "Show Status Condition" setting, which is on by default.)

---

## Pokéstar Studios props (Black 2 / White 2)

Pokéstar Studios movie opponents live in BW2 at internal species indices **652–684** — above the
National-Dex max of 649. They have real personal data (base stats, types) and battle sprites, but the
game never lets you *own* one, and injecting one made it show up as a **Bad Egg**.

**What the Bad Egg actually was (the myth, busted).** It is *not* a species check. A prop written with a
valid checksum is a fully valid Pokémon; the game's per-mon validator (arm9 `0x201DDC8`) only flags
`checksumFailed` when a freshly-computed checksum ≠ the stored one — there is **no species gate** in that
path (confirmed against the Gen-4/5 decomp and by disassembly). The Bad Egg was a **timing race**: during
party-load the game briefly modifies a prop's data block, and if the validator runs in that window it
sees a transient mismatch and sets the *sticky* `checksumFailed` bit. melonDS usually wins the race
(prop shows fine); DeSmuME loses it consistently (Bad Egg). This was proven by diffing two melonDS save
states — identical clean arm9, byte-identical valid prop, the only difference being that one had the
`checksumFailed` flag set. (Full write-up in `POKESTAR.md` / the project log.)

**The fix (ROM).** A minimal arm9 code-cave: at the validator's flag-set site, read the prop's decrypted,
PID-unshuffled species; if it is a prop (652–684), take the "valid" path and never set `checksumFailed`.
Non-props are untouched, so genuinely corrupt saves still show Bad Eggs. It is folded into the BW2 patch
alongside the ban-list removal, clause removal, Arceus form-typing, and the prop back-sprite fix; apply
the provided xdelta to a clean Black 2 / White 2, or run `gen5_bw2/tools/bw2_pokestar_build.py`.
Verified by Unicorn-emulating the patched validator across every PID shuffle value.

**The fix (PKHaX).** The 17 user-facing props (`Pokestar UFO`, `Pokestar F-00`, `Pokestar Smeargle`, …)
carry their exact Showdown names, import/export as sets, appear in the B2W2 species dropdown and search,
and are treated as registered dex mons with **BST 100** (Smeargle keeps real Smeargle stats). Because
652–684 collide with Gen-6 National-Dex numbers (652 = Chesnaught, 660 = Diggersby, …), **every prop
lookup is gated to Gen-5 context**, so Gen-6+ editing is completely unaffected. Props now show their
Pokéstar name on hover (not "Diggersby"/"Delphox") and preview an extracted sprite instead of the Gen-6
Pokémon. Drag a prop onto a party slot, save, and load the patched ROM.

---

## Features / how to disable each one

The "I want everything EXCEPT feature X" guide. Each game ships as a small set of patches; for every
feature below you get the exact thing to remove. Two patch kinds:

- **Source patches** (`.patch` for the decomp games, `.py` scripts): editable as TEXT. Every feature is
  wrapped in a tagged block - search for the tag and delete that block, then re-apply / rebuild. Tags
  used: `// UN-NERF [name]`, `// PKHaX [name]`, `# UNNERF: [name]`.
- **Binary patches** (`.ips`, `.xdelta`, exefs `.ips`/`.pchtxt`): you cannot comment a binary diff. To
  drop a feature, use the per-feature **single-purpose patch** instead of the all-in-one, or skip the
  listed byte edit. The per-feature breakdown below lets you rebuild a custom binary.

**Correction (2026-12-09):** the tags named in this guide (`// UN-NERF BanList`, `// PKHaX AnyAbility`, `# UNNERF: [name]`
and the rest) are not in the files shipped here: the `.patch` files use free-form `// UN-NERF:` comments and no `.py`
script carries `# UNNERF:` tags.

**Gen 3 - Emerald (`gen3_emerald/`).** For **everything in one file** (Frontier unban + clauses + Soul
Dew + any-ability + **Deoxys forms**), apply the prebuilt **`bps/deoxys-forms-before-20261208/Emerald_UnNerf_Full.xdelta`** to a clean
Emerald — it reproduces the finished decomp build (`Emerald_UNBANNED_..._DEOXYS.gba`). The `.ips` files
below are a lighter, retail-native subset (they do **not** include Deoxys forms or 6-mon, which are
decomp-source changes):
- **All-in-one IPS** `3_Emerald_Full_Hackmons_v3.ips` = patch 1 + patch 2 + flash-save fix (Frontier
  unban + clauses + Soul Dew + any-ability); since 2026-12-08 it is the unified default, which also carries
  everything in `gen3_emerald/README.md` (rebuilt 2026-12-09, output `3914e4ef...`). **No Deoxys / 6-mon** — use the full xdelta for those.
- **Frontier unban + clauses + Soul Dew un-nerf** -> apply only `history/gen3_emerald/1_Emerald_FrontierUnlock_SoulDew.ips`
  (decomp tags `// UN-NERF Frontier`, `// UN-NERF SoulDew`).
- **Any-ability (PK3 0x1E)** -> apply only `history/gen3_emerald/2_Emerald_AnyAbility.ips` (decomp tag `// PKHaX AnyAbility`).
- **Deoxys forms** -> in the decomp `.patch`, delete the `// UN-NERF Deoxys*` blocks (stats / sprites /
  icons / summary / default-form / trade); each sub-feature is its own tag. (Already in the full xdelta.)
- **6-Pokemon party** -> `emerald_6pokemon_full.patch`; omit (or delete `// UN-NERF PartySize`) for legal sizes.

**Gen 4 - Platinum (`gen4_platinum/`).** The prebuilt **`Platinum_UnNerf_Full.xdelta`** is the full
build — it includes **every** feature below (ban list + clauses + Soul Dew + Giratina-O/Rotom/Shaymin
persistence + Arceus form-typing + Arceus doubles + 6-Pokemon + AbilityLock). Apply it to a clean
Platinum for the complete un-nerf. The source `.patch` files below tag each feature so you can build a
custom subset instead.
- **Ban list** -> arm9 banned-species zero (tag `// UN-NERF BanList`).
- **Species + Item Clause** -> two arm9 gates (tag `// UN-NERF Clauses`).
- **Forme persistence (Giratina-O/Rotom/Shaymin-Sky)** -> overlay 5 `0x021F6DC2: C0 46 -> 01 D1` to
  revert (tag `// UN-NERF FormePersist`).
- **Giratina-O no-orb battle revert kill** -> overlay 16 `0x02259FBD: E0 -> D1` to restore stock
  (tag `// UN-NERF GiratinaBattleRevert`).
- **Soul Dew un-nerf** -> overlay `0x0225A5F0` + `0x0225A61E` (restore stock bytes; tag `// UN-NERF SoulDew`).
- **Arceus doubles typing** -> the doubles eligibility/distinctness neutralization (tag `// UN-NERF ArceusDoubles`).
- **6-Pokemon** -> `platinum_6pokemon_singles.patch`; omit for legal sizes (tag `// UN-NERF PartySize`).
- **AbilityLock** -> carried by the full build only: its source patch (`Platinum_AbilityLock_pokemon_c.patch`) is not in the Compendium.
- **Arceus form-typing (incl. the ??? form!)** -> `platinum_arceus_formtype.patch`; makes a no-plate
  Arceus keep its PKHeX-set form's type (form id == type id, so the Gen-4-only **???** form = type 9
  works and is Battle-Tower-legal). Omit for stock plate-only typing (tag `// UN-NERF ArceusFormType`).

**Gen 5 - Black 2 / White 2 (`gen5_bw2/`, `gen45_nds_arceus_typefix/`).** One patch, one script - both do
everything (ban list + clauses + Arceus form-typing + Pokéstar props usable + prop back-sprites):
- **Everything at once** -> apply the prebuilt `gen5_bw2/*_UnNerf_Pokestar.xdelta`, **or** run
  `gen5_bw2/bw2_nobanlist.py` (byte-identical result; the script needs `pip install ndspy`).
- **Ban list / Species Clause / Item Clause only** -> `bw2_nobanlist.py --banlist-only` (pure-stdlib, no deps).
- **Drop or rebuild individual pieces** -> the steps live in `gen5_bw2/tools/` (`bw2_pokestar_build.py`,
  `bw2_pokestar_validator_fix.py`, `bw2_pokestar_sprites.py`) plus `gen45_nds_arceus_typefix/`; run only
  the ones you want. See `gen5_bw2/POKESTAR.md`.
- **Arceus type-by-form** -> `gen45_nds_arceus_typefix/bw2_arceus_typefix.py`; don't run it to keep stock
  Multitype-only typing.
- (6-mon and forme-persistence are not included for BW2.)

**Gen 6 - ORAS (`gen6_oras/`, `gen67_arceus_typefix/`).** Python patchers - each feature is a function/flag:
- **Maison unban / clauses / team-size / EV cap** -> `oras_nobanlist.py` + `oras_no_restrictions.py` +
  `oras_evcap.py`; run only the ones you want (team-size and EV-cap are separate tagged blocks).
- **Forme persistence + Hoopa** -> `gen6_oras/formepersist.py` (`--full` for Hoopa).
- **Hacked Abilities stay on Xerneas** -> `gen6_oras/oras_xerneas_ability.py`. Xerneas keeps Fairy
  Aura by default; what this removes is the engine putting Fairy Aura *back* on a Xerneas whose
  Ability you edited. Run it, then set the Ability in PKHaX as you would for any other Pokemon.
  Skip this script to keep the stock behaviour. Details, and why the obvious fixes do not work, are
  in **"Why Xerneas was the one Pokemon you could not re-ability"** below.
- **Arceus form-typing (getter cave)** -> `gen67_arceus_typefix/`; skip for stock plate-only typing.
- **Hyperspace Fury for any Pokemon** -> `gen6_oras/oras_hyperspace_fury.py` (one byte in the RomFS
  `DllBattle.cro`, `0xBC55F`: `1A` -> `EA`); skip it to keep Hyperspace Fury Hoopa-Unbound-only. Dark
  Void needs nothing in ORAS: Gen 6 never restricted it.
- **Everything at once** -> `gen6_oras/complete_unnerf.py` (see "One complete patch per generation").

**Gen 7 - USUM (`gen7_usum/`, `gen67_arceus_typefix/`).**
- **Battle Tree unban / clauses** -> `gen7_usum/unnerf.py --mode nbl`.
- **Prankster / Gale Wings / Parental Bond / Soul Dew un-nerfs** -> `unnerf.py --mode prankster` /
  `galewings` / `parentalbond` / `souldew` (or `all`); each is independent, matching text via `gametext.py`.
- **Forme persistence + Hoopa** -> `gen7_usum/formepersist.py`.
- **Arceus + Silvally form-typing** -> `gen67_arceus_typefix/` (USUM path).
- **Protean on Arceus/Silvally** -> the Battle.cro species-list clear (`{0x1ED,0x305} -> 0xFFFF` at
  +0x102670); skip that 4-byte edit to keep their type locked.
- **Hyperspace Fury / Dark Void for any Pokemon** -> `unnerf.py --mode hyperspacefury` / `darkvoid`
  (both are in `all`); one byte each in `Battle.cro` (`0xC8267` and `0xC45C3`: `1A` -> `EA`). Skip a mode
  to keep that move locked to Hoopa-Unbound / Darkrai.
- **Everything at once** -> `gen7_usum/complete_unnerf.py` (see "One complete patch per generation").

**Gen 8 - SwSh (`gen8_swsh/`).** LayeredFS - per title-ID you get `NoTowerClause/`, `FormePersist/`,
`DynamaxCandyAll/`. Include only the subfolders for the features you want; each is self-contained.

**BDSP (`bdsp/`).** LayeredFS - the exefs `noclause` overlay (Tower banlist + clauses) is the only
feature; omit it to keep stock.

> **Why not "one patch per game with inline comments" for the binary games?** A binary diff
> (`.ips`/`.xdelta`) is just "write these bytes here" - there's no text to comment. So the binary games
> get feature granularity as **separate single-purpose patches** (above), while the decomp games
> (Emerald, Platinum) carry the inline `// UN-NERF` / `// PKHaX` tags you delete to drop a feature.

---

## Known limitations

A few things are deliberately not done, because the game engine fights back harder than a patch can
reach:

- **Arceus cannot change type in ORAS** - neither through Protean nor through Conversion, Conversion 2,
  Reflect Type or Camouflage, which refuse an Arceus user (an inline species check in `DllBattle.cro`).
  In USUM the same moves read the `{Arceus, Silvally}` list that the Arceus feature already clears.
- **Protean on Arceus/Silvally works in USUM but not ORAS.** In Gen 6 the Arceus type is re-derived
  from its forme *inside the move pipeline* on every move, so it cannot be removed without breaking
  move processing; Gen 7 keeps the re-derivation out of that path, so clearing the `{Arceus, Silvally}`
  type-lock list is enough there. Castform and Kecleon Protean work in ORAS (no species block on them).
- **6-Pokémon facility teams are Emerald/Platinum only.** Raising the party-size limit above the legal
  cap in **BW2 and USUM** crashes on team confirm — the team buffer is fixed-size, and only the decomp
  games (Emerald, Platinum) can rebuild it.
- **Permanent Giratina-Origin / Sky-Shaymin in BW2** is not done (it needs binary reverse-engineering
  of the forme-revert path that the decomp Platinum patch handles in source).
- **Nintendo Switch save states do not exist.** No Switch emulator (Ryujinx and its continuations, or
  yuzu and its forks) implements save states, so Gens 8/9 and Let's Go stop at the save-file editor;
  their live-RAM route on real hardware is sys-botbase + LiveHeX. See "Emulator save states".

---

## Why Xerneas was the one Pokemon you could not re-ability

Worth writing down, because almost every guess about this turns out to be wrong.

**It is not a legality check, and it is not simply "all three Ability slots are Fairy Aura."**
Plenty of species have one Ability in all three slots — Arceus, Deoxys, Yveltal, Zygarde — and none
of them is ability-locked. Three identical slots are the *enabling condition*, not the lock.

The lock is a **runtime re-derivation**. Whenever the engine changes a Pokemon's forme it recomputes
the Ability from the personal table and stores the result back over whatever was there:

```
r0 = <personal ability getter>(species, newForm, abilitySlot)
     pml::pokepara::CoreParam::SetTokusei(mon, r0)
```

Two facts combine to make this fatal for Xerneas specifically. Its `FormStatsIndex` is 0, so Neutral
and Active share a single personal row and *every* slot index resolves to Fairy Aura. And it is put
through a forme change on the way into a battle. So the stored byte is overwritten going in, and
overwritten again coming out — which is why the old "store it as Xerneas-Active" trick only ever
survived a single battle.

**What does not work:** NOPing the forme-change call. That was the first thing tried and it fails.
`ChangeFormNo` has **32 callers**; silencing the one that is easy to find still leaves the path the
battle module actually uses, and Fairy Aura comes back exactly as before.

**What does work:** guard the *write* instead of the callers. `SetTokusei` has only **three** call
sites in the whole executable, and the two that re-derive from the personal table become

```
cmp   rN, #0x2CC        ; species 716?
blne  SetTokusei        ; store only if it is not Xerneas
```

Guarding the sink covers every path that reaches it, including calls made from the battle module.
The third call site is left alone deliberately: both of its callers zero a buffer and build a
Pokemon from a stack template, so it *constructs* a Pokemon rather than rewriting a saved one.

Nine instruction words in total. Both patched functions happen to have a spare slot immediately
after the call, so the displaced instruction is relocated into it and no code is lost. The guard
only fires for species 716, so Megas, Primals, Zygarde, Kyogre/Groudon, Hoopa and every other forme
keep re-deriving normally. Everything written lives in the ExeFS, so the RomFS and its hash chain
are never touched.

**Side effects:** none that are visible. Xerneas keeps Fairy Aura unless you change it, its Neutral
and Active formes share one personal row so their stats, typing and Abilities are identical anyway,
and the script is idempotent — running it twice is a no-op. It locates its patch sites by matching
the surrounding instructions rather than by hardcoded offsets, works on Omega Ruby and Alpha
Sapphire alike, and refuses to write anything if a site does not match.


## Credits

Builds on community findings, including SmolJoltik and ABZB (Platinum Frontier forme/banlist),
MeroMero (gen-5 Subway/PWT regulation offsets), theSLAYER’s prior work on Gen 5 Pokestar editing,
Kurt (kwsch) for creating and maintaining [PKHeX](https://github.com/kwsch/PKHeX) — the save editor
our PKHaX build is based on — and the broader projectpokemon.org and hackmons.com
research threads.

## One complete patch per generation (added 2026-10)

`gen6_oras/complete_unnerf.py` (Omega Ruby / Alpha Sapphire) and `gen7_usum/complete_unnerf.py` (Ultra Sun /
Ultra Moon) put **every** un-nerf for the game into a new copy of your decrypted dump in one pass. They are
the same file; each copy reads the patch set that sits next to it, `azahar-mods/<title id>/all/`, so the
complete patch is always exactly the sum of the per-feature patches in this repo:

- **Omega Ruby / Alpha Sapphire:** Battle Maison ban list + Species/Item Clause + team size + 510 EV cap,
  forme persistence (full Hoopa), Arceus form-typing, hacked Abilities stay on Xerneas, Hyperspace Fury for
  any Pokemon.
- **Ultra Sun / Ultra Moon:** Battle Tree ban list + Species/Item Clause, Prankster / Gale Wings / Parental
  Bond / Soul Dew un-nerfs and their rewritten descriptions, forme persistence (full Hoopa), the Poke Resort
  forme fix, Arceus + Silvally form-typing, Protean on Arceus/Silvally, Hyperspace Fury and Dark Void for any
  Pokemon.

```
python gen6_oras/complete_unnerf.py "Pokemon Omega Ruby (USA) (En,Ja,Fr,De,Es,It,Ko) (Rev 2).3ds"
python gen7_usum/complete_unnerf.py "Pokemon Ultra Moon (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds" --out "UM complete.3ds"
python gen7_usum/complete_unnerf.py game.3ds --verify      (check only, write nothing)
```

Windows users can drag the dump onto `complete_unnerf.bat`. The input is only read; the result is written
next to it as `<name> [Un-Nerf Complete].3ds` unless `--out` says otherwise. It takes a decrypted `.3ds` (the
No-Intro dumps work; a trimmed `.3ds` gives a trimmed result) or a decrypted `.cia` whose `.code` is stored
flat (all US/UM `.cia`s). Every patch is applied as BPS, so a dump that is not the expected v1.0 file is
refused before anything is written; the RomFS hash tree of the input is checked first as well. The No-Intro Omega Ruby / Alpha Sapphire dumps store
`.code` compressed, so the tool stores the patched `.code` uncompressed, clears the compression flag and
moves the RomFS and the later partitions to make room (an untrimmed dump keeps its size). Every hash a loader can
check is rewritten: exheader, ExeFS, every touched RomFS hash block at all three levels, both NCCH
superblock hashes, and for a `.cia` the TMD. (The battle modules' own CRO hash slots are left as they are,
like every earlier `Battle.cro` un-nerf: emulators do not check them; real hardware needs a custom firmware
that skips the CRO/CRR check.)

**Do not install the game's update data** (USUM 1.2, ORAS 1.4) for a patched game: the update ships its own
`.code` and battle engine (`Battle.cro` and the text archive for USUM, `DllBattle.cro` for ORAS), which
replace the patched ones and switch most un-nerfs off. The patches are for the v1.0 base game only, and the
`load/mods` IPS files must not be used with an update installed (they would land on moved code).

## Hyperspace Fury and Dark Void (added 2026-10)

From Gen 6, Hyperspace Fury fails unless Hoopa-Unbound uses it ("But X can't use the move!", or "But Hoopa
can't use it the way it is now!" for Hoopa-Confined), and from Gen 7 Dark Void fails unless Darkrai uses it.
In the battle engine both are per-move event handlers that run before the move executes: the handler reads
the user's species (and, for Hyperspace Fury, its forme) and, if it is the wrong Pokemon, writes the failure
reason the game then prints. The patch turns the handler's first conditional branch into an unconditional
jump to its own return, so the handler never writes a failure reason, for any user. Nothing else changes:
the legitimate users already took that exit, the handlers belong to these two moves only, and Hyperspace
Fury's other handlers (the ones that break through protection) are untouched.

| game | file | handler | patched byte | effect |
|---|---|---|---|---|
| Omega Ruby / Alpha Sapphire | RomFS `DllBattle.cro` | `0xBC544` | `0xBC55F`: `1A` -> `EA` | Hyperspace Fury for any Pokemon |
| Ultra Sun / Ultra Moon | RomFS `Battle.cro` | `0xC824C` | `0xC8267`: `1A` -> `EA` | Hyperspace Fury for any Pokemon |
| Ultra Sun / Ultra Moon | RomFS `Battle.cro` | `0xC45A8` | `0xC45C3`: `1A` -> `EA` | Dark Void for any Pokemon |

Omega Ruby and Alpha Sapphire carry Dark Void with no user restriction at all, so ORAS needs no Dark Void
patch. The tools: `gen6_oras/oras_hyperspace_fury.py`, `gen7_usum/unnerf.py --mode hyperspacefury` /
`--mode darkvoid` (both included in `--mode all`), the `features/` and `all/` load-time patches under each
`azahar-mods/`, and the complete patches above.

## Load-time patch sets (added 2026-09)

The whole-ROM xdeltas are also available as BPS keyed to the No-Intro dumps, with a `SOURCES.md` naming the expected dump (name, size, SHA-1, CRC32): `gen3_emerald/bps/`, `gen4_platinum/bps/`, `gen5_bw2/bps/`. The 3DS un-nerfs are available as Azahar `load/mods` IPS/BPS sets that patch the untouched game at load time instead of rewriting the dump: `gen6_oras/azahar-mods/` and `gen7_usum/azahar-mods/`, each with a README covering layout, base-file hashes and the update caveat. These were derived from the existing xdeltas and scripts and add no new features. The 2026-10 additions
(Hyperspace Fury for ORAS and USUM, Dark Void for USUM) were derived the same way: run the tool on a copy of
the dump, diff the file it changed. **Correction (2026-10-11):** Azahar applies `romfs_ext/` patches only to
files at the RomFS root, so through `load/mods` the `.code`, `Battle.cro` and `DllBattle.cro` features work
but the nested `a/1/4/1`, `a/1/7/0` and `a/0/3/2` patches (Battle Tree / Maison ban lists and clauses, the
USUM descriptions) are silently skipped. The complete patches and the Python tools are not affected.
**Correction (2026-10-14):** the Black 2 / White 2 Arceus form-typing appended 16 personal rows but no
learnset (`a/0/1/8`) or evolution (`a/0/1/9`) rows for them, so levelling up an Arceus holding a plate
crashed the game ("An error has occurred"). `gen45_nds_arceus_typefix/bw2_arceus_typefix.py` now adds those
rows, and the `gen5_bw2/` xdeltas and `gen5_bw2/bps/` files were rebuilt; the new target hashes are in
`gen5_bw2/bps/SOURCES.md`. The `gen5_bw2/history/live/` ban-list patches do not touch these files and are unchanged.

## Live (in-place) patches (added 2026-09)

Some of the un-nerfs are same-size, in-place edits and can be applied to a game that is already running; others are rebuilt ROMs and cannot. Each folder now says which: `gen5_bw2/history/live/` (moved there on 2026-12-08) holds the Black 2 / White 2 ban-list + clause removal as length-preserving IPS32 and BPS patches (the Arceus and Pokéstar parts stay whole-ROM), and `gen3_emerald/LIVE.md`, `gen4_platinum/LIVE.md`, `gen6_oras/azahar-mods/LIVE.md`, `gen7_usum/azahar-mods/LIVE.md` state what is live-safe there and what a running game would see. No new features; the same edits, classified.

## Untested post-game drafts (2026-12-01)

Written and built, **never played by a person**. Each lives in a `postgame-untested/` subfolder; for Gens 1-5 that folder moved under `history/` when the
one-patch-per-game defaults came in on 2026-12-08 (paths below). Read that folder's README first, check your dump's SHA-1, and keep a backup of your save.

| Gen | Game(s) | Folder | Delivered as |
|-----|---------|--------|--------------|
| 1 | Red / Blue, Yellow (build 11) | `history/gen1_rb/postgame-untested/`, `history/gen1_yellow/postgame-untested/` | IPS + BPS (automated suite passed)  Red / Blue build 16 is now the default in `gen1_rb/` and Yellow build 16 in `gen1_yellow/`. |
| 1 | Midori / Ao and the RGB translations (build 9) | `history/gen1_rgb_jp/postgame-untested/` | IPS + BPS (automated suite, one known red row) |
| 1 | Japanese Yellow Rev 0-3 (build 8) | `history/gen1_yellow_jp/postgame-untested/` | IPS + BPS (automated suite passed) |
| 2 | Crystal 1.0/1.1, Gold / Silver | `history/gen2_crystal/postgame-untested/`, `history/gen2_gs/postgame-untested/` | IPS + BPS |
| 2 proto | Space World '97 (on Save and Continue) | `gen2_spaceworld/postgame-untested/` | IPS + BPS |
| 3 | Emerald (on the Hackmons v3 IPS) | `history/gen3_emerald/postgame-untested/` | IPS |
| 3 | FireRed / LeafGreen rev 0 (Un-Nerf + post-game) | `history/gen3_frlg/postgame-untested/` | IPS + BPS |
| 3 | Ruby / Sapphire rev 0 | `history/gen3_rs/postgame-untested/` | IPS |
| 4 | Diamond / Pearl Rev 5 | `gen4_dp/history/postgame-untested/` | BPS |
| 4 | Platinum rev 0 | `gen4_platinum/history/postgame-untested/` | xdelta |
| 4 | HeartGold / SoulSilver | `gen4_hgss/history/postgame-untested/` | source and build scripts only |
| 5 | Black / White, Black 2 / White 2 | `gen5_bw/history/postgame-untested/`, `gen5_bw2/history/postgame-untested/` | Python patch tool |
| 6 | X / Y, Omega Ruby / Alpha Sapphire | `gen6_xy/postgame-untested/`, `gen6_oras/postgame-untested/` | Azahar load/mods (IPS) |
| 7 | Sun / Moon, Ultra Sun / Ultra Moon | `gen7_sm/postgame-untested/`, `gen7_usum/postgame-untested/` | Azahar load/mods (IPS) |

In general, after the Champion: single-copy TMs, vitamins and gift TMs come back, legendaries and one-time encounters
come back, and the event items or tickets are handed out in game. Some folders add new placements (Pokemon the game
never gave in that version); their READMEs say which.

Note on the `postgame-untested/source` folders: paths that start with `/path/to` were absolute paths on the build machine; point them at your own folders before running a script.

## Optional Un-Nerf add-on blocks (untested draft, 2026-12-03)

Written and built for is2l v1.0.4, **never played by a person**. Each patch was only checked on copies: it applies, its
result matches by SHA-1, and blocks combine as intended. Keep a backup of your save.

Every block is optional. You add only the ones you want, on top of that game's Un-Nerf build:

| Block | What it does |
|-------|--------------|
| `level255` | Pokemon can level past 100, up to 255; experience follows each growth curve |
| `evtotal` | EVs are no longer capped at 510 in total (Gens 6-9 keep 252 per stat) |
| `facility255` | Solo battle facilities (Battle Tower, Frontier, Maison, Tree, Subway, PWT and the rest) level the opponents to 255 |
| `facilityhackmons` | A "hackmons" facility mode: opponents get teams generated in the game; the `-pool` forms use a fixed pool instead |
| `rematch` | After your first Champion win, the Gym Leaders, Elite Four and Champion can be rematched with type-themed teams at levels 100, 100, 150, 200, 250 and then 255; TMs are given again |
| `choices`, `pieces`, `starters`, `bothoptions`, `legends`, `returns` | Hack and Switch extras: every starter or gift choice can be taken, legendaries come back after the Champion |

Where they are:
- `addons/<game>/`: one file per block, and one file per combination where two blocks touch the same bytes (for example
  `...addon-level255+rematch.bps`). The folder name is the game and the first 8 characters of the SHA-1 of the build the
  add-ons go on.
- `is2l/`: the index the is2l and iswitch2late apps read (`unc-index.json` lists every data file with its size and
  SHA-256; `addons.json` says which file to apply for which ticked blocks and in what order). With the apps you only tick
  the blocks you want; new or changed patches reach the apps through this index, with no app update.

By hand: apply the game's Un-Nerf build first, then each add-on you want, one at a time. If you want two blocks that
have a combined file, use the combined file instead of the two single ones.

Some add-ons are not in this repository yet: their patch files still carried bytes from the retail games and are being
rebuilt. `is2l/addons.json` already lists them, so the apps will not be able to download those until they are added.

## Event deliveries and catch-every, Gens 1-9 (untested, 2026-12-09)

Built on 2026-12-09 and **never played by a person**. Each patch was checked on copies only (it applies and its result
matches by SHA-1; most blocks also passed host or Unicorn tests); round 2 added boot smoke tests: X, Omega Ruby, Sun, Moon, Ultra Sun, Ultra Moon and Let's Go Pikachu boot in an emulator, and the Gen 4/5 DS defaults boot to the intro; nothing was played past that). The SHA-1 of every default patch and of the file it
gives is in `SHA1SUMS-unc-default.txt`, which now also lists the 3DS `code.ips` files (the two Let's Go `romfs.is2lpack`
lines carry counts in those fields instead: 2276 romfs entries, 197 of them BPS). Each game folder's README has the
details and limits.

| Game(s) | New in the default | Folder |
|---------|--------------------|--------|
| Red / Blue / Yellow, Pikachu (JP), Aka / Midori / Ao | self-trade no longer answers YES by itself; Japanese Green/Blue and the English translation get the event delivery man; new Japanese Aka patch (full default: take-all, catch every, LEVEL255, REMATCH LIVE) | `gen1_rb/`, `gen1_yellow/`, `gen1_yellow_jp/`, `gen1_rgb_jp/` |
| Space World '97 | optional `STARTERS` add-on: all three Johto starters at the start (and all three in the lab) | `gen2_spaceworld/` |
| Diamond / Pearl | the other version's box legendary at Spear Pillar after the Champion; more PC events (47) | `gen4_dp/` |
| HeartGold / SoulSilver | the other version's swarm species and Embedded Tower legend, caught as the other version; PC events 23 | `gen4_hgss/` |
| Black / White, Black 2 / White 2 | the other version's dragon (and in B2/W2 the other Lati), roamer and swarm-only species, caught as the other version; PC events 33 | `gen5_bw/`, `gen5_bw2/` |
| X / Y | **PCEVENTS**: the Mystery Gift delivery girl in every Pokemon Center hands out each X/Y Wonder Card Pokemon (392 cards) | `gen6_xy/` |
| Omega Ruby / Alpha Sapphire | **PCEVENTS**: the delivery woman hands out every ORAS Wonder Card (467, items included) | `gen6_oras/` |
| Sun / Moon | **PCEVENTS** (276 cards); Type: Null repeats; a second Cosmog with the other game as origin (both Solgaleo and Lunala); the Master Ball gift twice; Ultra Beasts after the Looker quest; boot fix (CRO mapping address moved, 1.0 sets boot in Azahar) | `gen7_sm/` |
| Ultra Sun / Ultra Moon | **PCEVENTS** (102 cards); Type: Null repeats; a second Cosmog; the other game's Ultra Wormhole legendaries and Ultra Beasts; boot fix (CRO mapping address moved, 1.0 sets boot in Azahar) | `gen7_usum/` |
| Let's Go Pikachu / Eevee | **PCEVENTS** (15 cards, to the Box after a heal); EVTOTAL and FACILITY255; the partner-move fix for the Polished Pikachu / Enhanced Eevee hack | `lgpe/` |
| Sword / Shield | **PCEVENTS** (81 cards, from the Pokemon Center PC); Type: Null and Cosmog offered again; the unified RomFS files are now in the repository | `gen8_swsh/` |
| Brilliant Diamond / Shining Pearl | **PCEVENTS** (all 18 cards; Underground items refused when that bag is full); Ramanas Park doors alternate between versions; the other box legendary at Spear Pillar; linked-save gifts enabled | `bdsp/` |
| Scarlet / Violet | **PCEVENTS** (81 cards per version, to the Box after the nurse); the missing unified Lua patches are now in the repository | `gen9_sv/` |
| Legends: Arceus | PCEVENTS, REMATCH, EFFORT, TEAMS, RESPAWNPLUS | `legends_arceus/` |
| Legends: Z-A | PCEVENTS, REMATCH, FACILITY255, FACILITYHACKMONS | `legends_za/` |
| Hacks | event delivery man in Following Renegade Platinum and the four Blaze Black 2 / Volt White 2 Redux builds; Unbound add-ons; EVTOTAL for Gaia, Odyssey, Vega and Ghost Grey | `hacks/`, `addons/` |
