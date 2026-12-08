# Current state: build 13 (2026-12-02), gift Pokemon are given again after the Champion
**UNTESTED DRAFT (2026-12-02): written and built, never played. Do not use on a save you care about; keep a backup.**

Build 13 is build 12 plus the gift re-gives below. It was only built and checked by script: both diffs rebuild all
four ROMs byte for byte from fresh trees, every patch re-applies to its clean input, the header and global checksums
are right and the space and patch checks pass. The emulator suite was not run on build 13.

## What changed in build 13

The owner's rulings say "ALL events should be a yes after championship", and gifts recur in every other generation.
So after the Hall of Fame each gift comes back every time you enter its map again (leave and come back; a battle on
the map does not count). It is quiet and optional: nothing is announced, and the giver behaves exactly as the first
time, with the game's own gift code and conditions:

- **Magikarp salesman** (Mt. Moon Pokemon Center): offers MAGIKARP again for 500.
- **EEVEE** (Celadon Mansion roof house): the Poke Ball is back on the table.
- **LAPRAS** (Silph Co. 7F): the worker gives LAPRAS again.
- **HITMONLEE and HITMONCHAN** (Fighting Dojo): both balls are back, and both can be taken (as since build 11).
- **Mt. Moon fossils**: both fossils are back on B2F; after the Champion taking one never makes the Super Nerd walk
  over again.
- **OLD AMBER** (Pewter Museum back room): the scientist gives it again.
- **The Kanto starters**: BULBASAUR from the girl in Cerulean (her usual PIKACHU friendship check), CHARMANDER from
  the trainer on Route 24 and SQUIRTLE from the police officer in Vermilion are offered again.
- **Refused when full**: a full party sends the Pokemon to the PC box and a full box refuses it (the ball or the
  offer stays); a full bag refuses a fossil or the OLD AMBER, as the game always did.
- How: new rows in the bank $3F map-entry tables (`engine/unnerf_items.asm`) clear each gift's event flag and show
  its object again on map entry after the Hall of Fame, the same tables that bring back the TMs and legendaries. The
  LAPRAS flag (BIT_GOT_LAPRAS of wStatusFlags4) is cleared on entering Silph Co. 7F. The fossil script helper in
  bank $12 (`scripts/MtMoonB2FUnNerf.asm`) sets the default map script when you are in the Hall of Fame. Sizes:
  UNNERF_BANK3F_SIZE 3143 -> 3198 and UNNERF_BANK12_SIZE 35 -> 43. No native code changed and no save fields are
  added.

## Build 13 fingerprints

| Rev | ROM SHA-1 | IPS SHA-1 | BPS SHA-1 |
|---|---|---|---|
| 0 | `3ad3e7d7894815f7c22a88f6b198628118110bc6` | `e87971631e127f2ec12a14d7784e9c7e58e5970c` | `93b32474e0c65379f6026dccce1fe14f7b1161ce` |
| 1 | `9df9802f939ad8c5436a31f2a91c1970426798cd` | `1c1c9218603497df6edb8258011b3227b89645a0` | `db0dfe935ce55c864cc107a0390aaae852c77051` |
| 2 | `1b4fa1524d703c78795cfd1f794acab433c78752` | `66058c6af98365b462e79aa3f741b91fc7a4c342` | `02198861880512e160b0b8c965b3be32b3e7e908` |
| 3 | `51fe9f5625bbc9508635a487327d808b2f44e196` | `3b0aee3d89a26f95c7d3ae93dd02f2ae38992df4` | `6467bafdc872d611e300dfd97a9ceac7490e9bcc` |

Source: `source/pokeyellow-jp_f282e72a_unnerf.diff` (whole Un-Nerf) and `source/postgame_build13_vs_build12.diff`.

# Build 12 (2026-12-02), a third Poke Ball with CLEFAIRY in Professor Oak's lab (owner answer 18b)


Build 12 is build 11 plus the CLEFAIRY ball below. It was only built and checked by script: both diffs rebuild all
four ROMs byte for byte from fresh trees, every patch re-applies to its clean input, the header and global checksums
are right and the space and patch checks pass (the space audit now lists the two new in-place sites and the new
block in bank $3D). The emulator suite was not run on build 12. Like build 11, this is there from the start of a
new game.

## What changed in build 12

- **A third Poke Ball in Professor Oak's lab, with CLEFAIRY** (in the manga CLEFAIRY was the third starter). It sits
  on the table to the left of the EEVEE ball, where Red and Green have their third ball, so nothing you walk past is
  blocked. Like the EEVEE ball it is optional and quiet. Before you have PIKACHU it is just a Poke Ball (the game's
  own "モンスターボールだ / なかに　#が　はいってるぞ！") and never starts the rival's scene; during the rival's scene
  and the walk to Oak it does nothing. After you have PIKACHU, pressing A on it shows CLEFAIRY's Pokedex page and
  asks "モンスターボールだ / ピッピを　とるか？"; YES gives CLEFAIRY at level 5 and the ball disappears for good, NO leaves
  it. Before or after the rival battle, and on any later visit. A full party sends it to the PC box; with the box
  full too the game refuses as it does for gifts, and the ball stays. So PIKACHU, EEVEE and CLEFAIRY can all be had.
- How: the lab's object list in bank 7 has no room to grow (the bank is full), so the ball is added as a tenth
  sprite when the map is drawn (a `callfar` at the start of the bank $3F map-block hook, code in a new block in bank
  $3D, `scripts/OaksLabClefairyUnNerf.asm`). Its text ID is 28, one past the lab's main text table, which is the
  first entry of the lab's second text table; that entry now points at the bank 7 trampoline the truck already uses,
  which sends the lab to the CLEFAIRY code. The second table is no longer loaded (its nine entries are the same as
  the first nine of the main table, which is now loaded instead). Two native changes, both in place and 2 bytes. The
  ball's "taken" mark is one more spare bit at the end of the game's own object-flag array (after the Lance and
  S.S. ANNE room balls), which the clean game never reads; the room-ball row for it has an empty before-Champion mask
  so the ball is there from the start.

## Build 12 fingerprints

| Rev | ROM SHA-1 | IPS SHA-1 | BPS SHA-1 |
|---|---|---|---|
| 0 | `4e83007a0aff09916d222aa25c372c694c85e0fd` | `c54bdf9a1d3f8949a75cc6461abc330e18042132` | `bccd08a42d5d1678d6650d36efbb3aec975e5459` |
| 1 | `2b3ced11eb86da006c0a899356adf775f31f6d10` | `6a6fb2874ad07a251e1fd2906d4116613e875539` | `a1df264efea74f9ae4872349d57ac5f52a182f18` |
| 2 | `d6346fdbdd4062e5cc04bafea38db0d3b7269b39` | `399e012ed67584dbdb4c5bba2071757f2c919080` | `93af14ee4d79076b60abef2e2a2c0ecc859862fd` |
| 3 | `7be9c5c9c6e153ab92188327d4338c5f0c22f299` | `cfcbf803e1309f03b03ca7f26a1ce9605e9fc088` | `af61f3a6dc856953c494eb528440e57caa9e007e` |

Source: `source/pokeyellow-jp_f282e72a_unnerf.diff` (whole Un-Nerf) and `source/postgame_build12_vs_build11.diff`.

# Build 11 (2026-12-02), both of every either/or gift (owner answer 18)


Build 11 is build 10 plus the optional extra gifts below. It was only built and checked by script: both diffs
rebuild all four ROMs byte for byte from fresh trees, every patch re-applies to its clean input, the header and
global checksums are right and the space and patch checks pass (the space audit now lists the seven new in-place
sites). The emulator suite was not run on build 11. Unlike the post-game parts, this change is there from the start
of a new game.

## What changed in build 11

Nothing is announced and nothing is forced; the game plays as before and the extra Poke Balls simply stay:
- **Professor Oak's lab.** Your rival still snatches the EEVEE ball and you still get PIKACHU; his team and the
  rival battle are unchanged. The EEVEE ball now stays on the table: after you have PIKACHU, pressing A on it shows
  EEVEE's Pokedex page and asks "モンスターボールだ / イーブイを　とるか？"; YES gives EEVEE at level 5 and the ball
  disappears. Before or after the rival battle, and on any later visit. A full party sends it to the PC box; a full
  box too refuses as gifts do. The three Kanto starters stay the game's own gifts with their own conditions; the
  owner's separate request for an extra CLEFAIRY ball is in build 12 (see above).
- **Mt. Moon fossils.** The Super Nerd still walks over and claims the other fossil, but it no longer disappears;
  press A on it to take it too (a full bag refuses as before). Taking the second one does not make him walk again.
- **Fighting Dojo.** Taking HITMONLEE no longer locks HITMONCHAN (or the other way round).
- How: every native change is in place and the same size (the rival's and the Super Nerd's `predef HideObject`
  become `predef ShowObject`, the EEVEE ball's first instructions become a farcall, the two fossil set-script calls
  point to a 16-byte routine in bank $12's free block, the Dojo checks test one event each); the EEVEE offer is in
  bank $3F's block (`scripts/OaksLabStartersUnNerf.asm`).
- **Legendaries after the Champion (owner answer 5), checked:** Mewtwo, Articuno, Zapdos, Moltres, both Snorlax,
  the eight Power Plant Voltorb and Electrode and the truck MEW all come back on map entry after the Hall of Fame,
  caught or not (`engine/unnerf_items.asm`). Nothing is missing.

## Build 11 fingerprints

| Rev | ROM SHA-1 | IPS SHA-1 | BPS SHA-1 |
|---|---|---|---|
| 0 | `fa309af908bb7857769c44fc2745a1e72243c480` | `15d88c218f2f7e2f42d8e102279cde5bec86ff10` | `4e77fecbd87041394948f54127ba33f8bdba4410` |
| 1 | `d6d9a22922e153e77b9f0aded1d491e43b42437c` | `140a3bcb5f0580556828dcfaa009774a409b02cb` | `448bafc93eac2526a11ba9fee7d261d025f5b36c` |
| 2 | `1f87e3cf95fb4fc62469b784852210f5ee33b1b6` | `95f1b3054ef69d43cd627990387ef78e5da00f80` | `a8905988fa87852d28c2ee70163108fc80237f37` |
| 3 | `4aaf4e00a4925be0b40855cc25442ac3db628685` | `60a5625bc3740d0d6677818c7e3a0fbe0accd4d0` | `eb02a9321cd37acd3f340ccd4ade57c29ae79719` |

Source: `source/pokeyellow-jp_f282e72a_unnerf.diff` (whole Un-Nerf) and `source/postgame_build11_vs_build10.diff`.

# Build 10 (2026-12-01), the rest of the owner's ruling 2 (sealed areas)


Build 10 is build 9 plus the sealed areas build 9 left closed. It was only built and checked by script: both diffs
rebuild all four ROMs byte for byte from fresh trees, every patch re-applies to its clean input, the header and
global checksums are right and the space and patch checks pass. The emulator suite was not run on build 10.
Everything below starts after your first Hall of Fame; before it the game plays as build 9 does.

## What changed in build 10

- **The Route 6 and Route 11 corners and the east end of Route 4 open** (ruling 2). They are reached from Vermilion
  City's north-east yard and Cerulean City's south-west pocket, whose edge walls are gone. The English builds
  walled these spots because, right after a map crossing, the game judged the first step, SURF and CUT by the
  previous map's picture; that is how SURF could carry you off the map. Build 10 fixes the cause: after the Hall
  of Fame the game rebuilds its picture of the new map at the moment you cross, and the strip of the next map that
  each map shows past its edge now carries the next map's post-game blocks too (48 strip rows on 15 maps).
- **Owner choices written but switched off** (set in the environment of `mkareas10.py`, then `build10.sh`):
  the Route 16 pond with a SURF exception on Cycling Road (`UNNERF_R16_SURF=1`; getting off the water puts you back
  on the bicycle) and the south-edge sea (`UNNERF_SOUTH_SEA=1`). Each one fits on every revision; both together do
  not fit in bank $3F of revision 3 (Pikachu 1.3) by about 66 bytes, so choosing both needs one table moved.
  `UNNERF_EDGE_POCKETS=0` gives build 9's walls back.

## Build 10 fingerprints

| Rev | ROM SHA-1 | IPS SHA-1 | BPS SHA-1 |
|---|---|---|---|
| 0 | `2a527df5b6ceeb091b5671a4d669021e79558110` | `da7385ca6a78fd987b3f5d73cac071659b0c0187` | `7f53f5da55d2b950763e56a8ab7e48f391e67df6` |
| 1 | `ef13f64f7c30faa81e3b9c8663b93be0ca3348fd` | `fcaa82784a0462f1daddf1ec57be127144c6a48b` | `6ede5d9b2e74539d289498e35d5c327a1751dacd` |
| 2 | `f8aaa3e607d5daa9e1d4dbc23f6bfeb9ebea26a6` | `6d4c626c709ecb7d784c8c19464dd000936436cf` | `485758e4f0c0220a6f754eb860aa5e8dc4231bf8` |
| 3 | `f43b83112320630124aa881e1813e45a4985c10b` | `f77e2f1b32b10c95e17883c06da72e0ebee1f783` | `30631607982cec143096e71f7f07a0ea1bb7c11c` |

Source: `source/pokeyellow-jp_f282e72a_unnerf.diff` (whole Un-Nerf) and `source/postgame_build10_vs_build9.diff`.

# Build 9 (2026-12-01), the owner's rulings 2, 4, 6 and 11 to 13 completed


Build 9 is build 8 plus the parts of the owner's rulings that build 8 left open. It was only built and checked by
script: both diffs rebuild all four ROMs byte for byte from fresh trees, every patch re-applies to its clean input and
the header and global checksums are right. The emulator suite was not run on build 9. Everything below starts after
your first Hall of Fame; before it the game plays as build 8 does.

## What changed in build 9

- **The truck MEW comes back** (ruling 13, "all events"). After the Hall of Fame its caught flag is cleared each time
  you enter the dock, so it is behind the truck again (STRENGTH still needed).
- **The Power Plant's eight Voltorb and Electrode come back** (rulings 11 to 13): shown again and their beaten flags
  cleared on each Power Plant entry, like Zapdos. If you stand on one's square when you enter, it still comes back
  (this build has no standing-square guard, unlike the English builds).
- **Hidden RARE CANDY and CALCIUM come back** (ruling 6): RARE CANDY in Pokemon Mansion B1F, Route 17 and Cerulean
  City, and CALCIUM on Route 13. Each entry of the map clears the game's own found-flag of that spot. Other hidden
  items do not come back.
- **Four more glitch Pokemon in Glitch City** (ruling 4): DA (filed under FEAROW), E8 (SEAKING), F0 (CHARIZARD) and
  F5 (SNORLAX), the entries that pass the same strict checks as E9, EC and F4 once the correct name table and the
  corrected cry check are used. Like the others they appear only when you own the species they are filed under, at
  level 100 with that species' stats and moves.
- **Two more pockets open** (ruling 2): Route 23's bottom-left pocket, with its bottom square walled by the game's own
  block so it no longer leads into Route 22's trees (the fix the other Japanese builds use), and Cerulean City's
  south-west pocket with the walls the English Yellow build uses. Neither was walked in an emulator on this build.
- Not built (need the owner): the south-edge sea, the Route 16 pond, and the Route 6 and Route 11 corners.

## Build 9 fingerprints

| Rev | ROM SHA-1 | IPS SHA-1 | BPS SHA-1 |
|---|---|---|---|
| 0 | `c45eef908c8c7cdacb4be2f1ef2273275182747b` | `989c943f2024e962916a39b8e5c094170e899037` | `0bfe50805cc4b94e9d1b8617f817729d0a741779` |
| 1 | `353d51bff06e694d9df424b6e14a3e21128d0f89` | `99ec0522d4405c3cdd69bd79d14d4769cf72c764` | `9b305f74888083067f8adf5d06cc7d2408af13bc` |
| 2 | `e315ccd100a044b2cac8f4e069bf00f349d19aae` | `635a498768e79af25a72f0bd00aaae32ab38d3f5` | `14777b973244e6384bf0802bb37c1e461c0f8331` |
| 3 | `5880fe71f16aa96bbc07e7a1532f5bd647ab7c6a` | `eb9b36589228d46e9d047459467518069cd8769e` | `9a5481f6a40d5564373f223546d4c5c01235919e` |

Source: `source/pokeyellow-jp_f282e72a_unnerf.diff` (whole Un-Nerf) and `source/postgame_build9_vs_build8.diff`.

# Build 8 (2026-12-01), the owner's later rulings 9 to 14

Build 8 is build 7 plus the owner's later rulings. **Untested by a person; tested only by the automated suite in an
emulator (1764 checks pass, 0 fail).** Everything below starts after your first Hall of Fame; before it the game plays
as build 7 does.

## What changed in build 8

- **Glitch City is entered through the two capsules in Bill's room, not through his PC.** Face either capsule (the
  cell separator machines at the top of the room) and press A. After the Hall of Fame, after you helped Bill, and with a
  Pokemon that knows Fly in the party, the game shows its own line (TELEPORTER is displayed on the PC monitor) with
  YES/NO. YES runs the game's own Cell Separator (its text and sounds) and takes you to the Route 14 Glitch City.
  NO does nothing. Otherwise the capsules do nothing, as before. **Bill's PC is the game's own PC again**, at every
  point of the game (it shows Bill's favourite Pokemon list).
- **MissingNo. lives in Glitch City.** It is index $56 (name けつばん), level 100, with the classic Kabutops-fossil
  picture in battle and Kabutops' back picture when it is yours. Its data is a fixed set chosen to be safe: Bird/Normal,
  33/136/0/29/6, catch rate 29, moves WATER GUN, WATER GUN, SKY ATTACK. It appears even if you own none of the other
  glitch Pokemon's numbers. Its known side effects are removed:
  - meeting it no longer adds 128 to your sixth bag item, and catching it no longer marks Cubone as seen (the Pokedex
    flags are simply not written for Pokedex number 0);
  - no new Pokedex page opens when you catch it;
  - its pictures are real pictures, so nothing is written past the picture buffers: the Hall of Fame records and the
    saved game stay intact.
  - What still happens, as in the clean game for any MissingNo.: its status screen and the Hall of Fame PC show no
    picture (the game's own "Rhydon trap"), and its Pokedex number shows as 000.
- **Giovanni's TM27 and the Master Ball come back.** Giovanni already returned to the Viridian Gym on every visit
  (build 5) and gives TM27 again. Now the Silph Co. president on 11F gives the Master Ball again each time you enter
  11F. Both use their own text; a full bag gets their own no-room text and nothing.
- **The legendaries and both Snorlax come back.** Each time you enter their map, Mewtwo (Cerulean Cave B1F),
  Articuno (Seafoam Islands B4F), Zapdos (Power Plant), Moltres (Victory Road 2F) and the Snorlax on Routes 12 and 16
  are there again, caught or not, so you can catch several. The Snorlax sleep again until you play the Poke Flute.
- Gym leaders' TMs already came back on every visit (build 5); nothing changed there.

## Build 8 fingerprints

| Rev | ROM SHA-1 (first 12) | IPS SHA-1 (first 12) | BPS SHA-1 (first 12) |
|---|---|---|---|
| 0 | 7cab2b226f6c | 1231d94f3fb7 | 9b4000ac92bf |
| 1 | a3d3c30f4b3e | a2d9ef36f6ce | d3a43ecdde9e |
| 2 | 7f87569abcb3 | 6d05447d2dde | 8107c0faa020 |
| 3 | 89092b937e0c | 7471e5ce544c | eb0cefe39bc5 |

---

# Earlier state: build 7 (2026-12-01), the whole post-game (stages 1 to 3), with the verifiers' fixes

Build 7 is build 6 with the defects found by the two independent checks fixed. It has the post-game areas (stage 1),
the regenerating items (stage 2) and Glitch City (stage 3). **Untested by a person; tested only by the automated suite
in an emulator.**

Everything in the post-game starts after your first Hall of Fame (the saved Hall of Fame count is 1 or more). Before
that the game plays as builds 3 to 6 did, and now also keeps the roof girl's clean behaviour (see below).

## What changed in build 7

- **A crash is gone.** In build 6 you could walk from Vermilion City's north-east yard straight into a small pocket on
  Route 6 or Route 11. Right after crossing, the screen still showed sea past the map edge, and using Surf there sent
  the game to a map that does not exist (grey screen). The yard's top edge and its right edge are now fenced with the
  game's own fence blocks, so those two pockets cannot be entered any more. The yard itself stays open (71 cells).
- **The Route 16 pond is no longer opened.** Its only shore is on the Cycling Road, where the game always refuses Surf
  ("Cycling is fun! Forget SURFing!"), so it could never be reached. Opening it would need a change to the Cycling Road
  rule or a new path through the trees, which is left to the owner.
- **The Route 18 field can now be entered.** Its opening was on the cell where a trainer always stands. It moved one
  block down, to (43,15), next to a free cell.
- **The Celadon roof girl** gives your drink back when your bag is full only after the Hall of Fame. Before it she keeps
  it, as in the clean game.
- **Saves move between this build and the clean game again**, before and after the Hall of Fame, except in the places
  listed under "Please do not". Builds 4 to 6 had moved two maps' text and script tables (Underground Path north-south,
  Lance's room), so a save made in one of those two maps crashed or showed garbage when continued on the other game.
  Every map header now has the clean game's text and script addresses. After the Hall of Fame, Lance's room switches to
  its copy of the text table (with the new ball's text) by its own script.

## What the post-game gives you

**1. New places (stage 1).** Made only from the game's own map blocks:
- Route 1's side bay and two top strips, Route 2's strip, grass and two pockets.
- The Route 25 lake, the ponds on Routes 6, 12 and 24, the Fuchsia City pond, the Route 13 channel and Route 14's
  east water.
- Small pockets on Route 18, Route 23, Saffron, Viridian, Pewter and Vermilion.
- Lance's side room (you are no longer walked to Lance, so you can step right into it; a MAX ELIXER is hidden there).
- The S.S. Anne is back in Vermilion while you carry the S.S. Ticket, with a sixth cabin open in B1F.
- Wild Pokemon in the opened grass and water: 81 fully evolved or single-stage species, level 100, DVs all 15 or the
  shiny spread with Attack 15, full stat experience, competitive moves. Caught ones keep all of it.

**2. Items come back (stage 2).** Each time you enter a map:
- Every TM that exists only once, every Rare Candy ball and every vitamin ball comes back at its own spot.
- Every TM giver gives again (the eight gym leaders and the other 9 people).
- Two new balls: a RARE CANDY in Lance's side room, a PP UP in the sixth S.S. Anne cabin.
- Key items, HMs, fossils, the Master Ball, gift Pokemon and hidden items never come back.
- The Celadon roof girl gives your drink back when your bag is full (only after the Hall of Fame).

**3. Glitch City (stage 3, new in build 6).** Bill's PC in his house (Route 25) can send you to Glitch City:
- **When:** after the Hall of Fame, after you helped Bill, and when a Pokemon in your party knows **Fly**. Otherwise
  the PC does exactly what it did before.
- **How:** stand at the PC and press A. The PC shows its own line (TELEPORTER is displayed on the PC monitor) with
  YES/NO. **NO** shows Bill's favourite Pokemon list as before. **YES** runs the game's own Cell Separator (its text
  and sounds) and you arrive in the Route 14 Glitch City, the same place the old Safari Zone trick takes you. No new
  text was written.
- **Why Fly:** Glitch City has no exit. Fly (or Teleport, or blacking out) takes you home. An HM move cannot be
  forgotten, so the way out cannot be lost. Saving there is safe: you continue in the same spot.
- **Wild Pokemon there are glitch Pokemon,** and only there. They are level 100 with the same maxed DVs and stat
  experience as the other post-game Pokemon. Their stats and moves come from the real Pokemon with the same Pokedex
  number (their glitch move lists are never used). You only meet ones whose Pokedex number you already own, so a catch
  never opens a broken Pokedex page. If you own none of those numbers, nothing appears.
- **Which ones:** three, picked because nothing about them can damage the game: glitch E9 (Pokedex No. 33, moves of
  NIDORINO), glitch EC and glitch F4 (both No. 17, moves of PIDGEOTTO). They can be caught (party or PC box), shown in
  the party, the PC and the Pokedex, used in battle, left at the Day Care and taken into the Hall of Fame. All of that
  was tested, and the Hall of Fame records and the rest of the save stayed intact.
- **MissingNo. is not offered.** In this game it adds 128 to the 6th item in your bag when you meet it, marks Pokedex
  No. 104 as seen when you catch it, and its picture can write past the picture buffers. Making it safe would need new
  data, so it was left out (see REPORT.md).

## Please do not

- Trade a glitch Pokemon to another game or to a Gen 2 game.
- Continue a save made after the Hall of Fame inside an opened area, Lance's room or side room, any S.S. Anne map,
  the dock or Glitch City on an older build or the clean game. You may stand in a wall or out of bounds there, and in
  Lance's room the saved text table is this build's copy, which the clean game does not have.

## Files in this build

| File | For |
|---|---|
| `Pikachu_UnNerf.ips`, `bps/Pikachu_UnNerf.bps` | Rev 0 |
| `Pikachu11_UnNerf.ips`, `bps/Pikachu11_UnNerf.bps` | Rev 1 |
| `Pikachu12_UnNerf.ips`, `bps/Pikachu12_UnNerf.bps` | Rev 2 |
| `Pikachu13_UnNerf.ips`, `bps/Pikachu13_UnNerf.bps` | Rev 3 |

Apply each patch to the clean ROM of its own revision (the input SHA-1s are in the "Input" table further down; they
did not change). The result must have the SHA-1 below.

| Rev | Output SHA-1 | Output CRC32 | IPS SHA-1 | BPS SHA-1 |
|---|---|---|---|---|
| 0 | `f6364c90a0c66adf391e75f89dedbdbbb57b2366` | `ec3e7c6f` | `7688cf1eb42abaccfea70def55191665345ec1a0` | `060ade934e181f88ed52c46277cc316483ffcb2a` |
| 1 | `0789027e1ca3c4bb0feabc23af3b65ca59fc0e2a` | `16b5cd33` | `6ee8be237c5681f101eb7c6d8ab70c0fa869966c` | `238180c371423cf697993ae87a2f11eec7577950` |
| 2 | `0d10902e0f97f2ea618f3bb9264b56ebc51a73b9` | `2766215b` | `5078957a103b3ae3003b1755643703dd7684f222` | `c856dd00d7200bb18ebb9b62dde87d4ba3241511` |
| 3 | `8071c3d55c79a94614acd41d5e2c67bea5fe4d46` | `738aa56c` | `0acb8423365c175bdff92aba99f30357be97f7b6` | `32e140681ce8d8d1d9ccdd2bf46ad8f4da584c43` |

The output tables further down describe build 2 and are kept as history.

# Build 5 (2026-12-01), regenerating items (stage 2)

Build 5 has everything in build 4 (below), plus regenerating items after your first Hall of Fame. Before it the game
plays as build 4 does, with two exceptions: the two new item balls (Lance's side room, the sixth S.S. Anne cabin) are
kept hidden, and the Celadon roof girl gives your drink back when your bag is full (see below).

After the Hall of Fame (saved Hall of Fame count 1 or more), every time you enter a map (by a door, stairs, a map edge,
Fly, a black-out or Continue; not when you return from a battle):

- **Item balls come back** at their own spots: every TM that exists only once in the game (TM03, 04, 08, 10, 12, 14, 16,
  19, 20, 22, 25, 26, 30, 40, 43, 44, 45, 47; TM08 and TM44 are on the S.S. Anne, which is in port while you carry the
  S.S. Ticket), every Rare Candy ball (11) and every HP UP, PROTEIN, IRON, CARBOS and CALCIUM ball (17).
- **TM givers give again**: the eight gym leaders (talk to them again; no rematch), the Viridian City fisher (TM42), the
  Celadon City old man (TM41), the Celadon Dept. Store 3F clerk (TM18), the roof girl (TM13, TM48, TM49, one drink
  each), the Copycat (TM31, for a Poke Doll), Mr. Psychic (TM29), the Route 12 gate girl (TM39), the Cinnabar Lab
  scientist (TM35), the Silph Co. 2F worker (TM36), the Cerulean Rocket in the back yard (TM28) and Giovanni in his gym
  (TM27; he stands in the gym again each time you enter it).
- **Two new item balls**: a RARE CANDY in Lance's side room (it comes back when you enter the Indigo Plateau lobby, so
  one per Elite Four run) and a PP UP in the sixth S.S. Anne cabin.
- Key items, HMs, fossils, the Master Ball, gift Pokemon, hidden items and every other ball never come back.
- **Roof girl, full bag**: she used to keep your drink when your bag was full; now she gives it back with her usual
  "bag is full" line. This also applies before the Hall of Fame.
- A ball you cannot take (bag full) stays where it is, as in the first visit of the clean game.

Saves: nothing is added to the save layout. Two unused object flags (the room balls) are set in a save that entered
those rooms; the clean game and older builds ignore them. A save made after taking items continues on the clean game
and older builds, where the taken items simply stay taken.

# Build 4 (2026-12-01), the post-game areas (stage 1)

Build 4 has everything below (builds 1 to 3), plus the post-game areas. Before your first Hall of Fame the game plays
as build 3 does. After it (the saved Hall of Fame count is 1 or more):

- **New places open**, using only the game's own map blocks: Route 1's side bay and its two top strips (with the
  pockets of Viridian City behind them), the strip and grass on Route 2 and its north and south pockets, the Route 25
  lake, the ponds on Routes 6, 12, 16 and 24, the Fuchsia City pond, the Route 13 channel, Route 14's east water, the
  Route 18 field, three Route 23 pockets and one more at its south-east end, Saffron's two top corners, Viridian's
  south-west and south-east corners, Pewter's south-east and south-west corners and Vermilion's north-east yard (which
  also opens small pockets on Routes 6 and 11).
- **Wild Pokemon in the opened grass and water** (Route 1 bay, Route 2 grass, and every opened lake, pond, channel and
  water strip): the 81 fully evolved or single-stage species of the Route 1 bay, level 100, DVs all 15 or the shiny
  spread with Attack 15, full stat experience, competitive move sets, at Route 1's rate. Caught ones keep all of this.
  Fishing there is unchanged. Repel does not stop them.
- **Lance's side room** is open during an Elite Four rematch. After the Hall of Fame you are no longer walked to Lance
  when you enter his room, so you can step into the side room on your right; the door behind you still closes when you
  walk up to Lance. A MAX ELIXER is hidden in the side room (the game's unused hidden MAX ELIXER, moved there).
- **The S.S. Anne is back in Vermilion** while you carry the S.S. Ticket. The sailor checks the ticket as before the
  ship left, the gambler says the ship is in the harbor, and you can board (trainers you beat keep
  their after-battle lines) and leave again. In B1F a sixth cabin is open (the door at the right end of the corridor).
  **Without the ticket in your bag (left in the PC) the dock is as in build 3**: no ship, and the truck Mew can be
  reached by Surf. With the ship in port the truck cannot be reached, as in the clean game before the ship left.

**Saves:** a save made after the Hall of Fame inside any opened area, in Lance's side room, on any S.S. Anne map or in
the dock must be continued on this build. On an older build or the clean game you may stand inside a wall, and leaving
the sixth cabin there drops you in the wrong place.

Not built (see REPORT.md): the south-edge sea strips (owner undecided), Cerulean City's south-west pocket and Route
23's south-west pocket (both let the player walk off the map in the emulator test), Glitch City (stage 3; added in build 6).

# Gen 1 - Pocket Monsters Pikachu (Japanese Yellow): Pikachu Surf and Fly, the starter evolves and still follows, the truck, New York moves, a battle with Professor Oak
**UNTESTED BETA (build 2, 2026-11-29; no person has played a patched game yet).**

Status: **not yet played by a person**. This is the Japanese counterpart of `gen1_yellow`: the same changes, made in the
Japanese game, with the game's text left in Japanese (the new truck and Oak messages are written in kana). The patches
were built from the disassembly of the Japanese game (Narishma-gb/pokeyellow-jp, commit f282e72a): the unmodified build
reproduces all four revisions byte for byte, the changes were made in the source, and each patch is the difference
between the two builds of one revision. What was checked: every patch re-applies to its stated input and gives the
stated output byte for byte; no existing code or data moved; the RAM and save layout are identical to the clean game.
An automated tester then played all four revisions in an emulator (PyBoy) by key presses: Surf and Fly taught to Pikachu
and Raichu from HM03 and HM02, surfing on Pikachu, the starter Raichu and its follower, the sailor, the dock without the
ship, the truck Mew (running away, fainting it and catching it), the Pikachu's Beach minigame, the New York moves in
wild battles and on the gift Eevee (also when it goes to the PC box), the Oak battle (won, lost, refused, repeated, before
and after the Hall of Fame, with the starter Pikachu following), and saves moved between the patched and the clean game, including a save made inside the
dock and one made in the lab after Oak battles. Not played: link play and trades, real hardware. Keep a backup of your save before you try them, and
please report what misbehaves.

**There is no English form of this patch.** No English translation of Japanese Yellow was available to build on, and
none was written for this. The English translation projects used for Red, Green and Blue do not cover Yellow.

- **Pikachu and Raichu can learn Surf and Fly** from HM03 and HM02 (two bits in each one's TM/HM compatibility data).
  The clean game already shows the surfing Pikachu sprite for any Pikachu that knows Surf and already opens the
  Pikachu's Beach minigame for it; with HM03 this no longer needs a Pikachu from the Nintendo 64 games.
- **The starter Pikachu can evolve**: the Thunder Stone is no longer refused. A Raichu with your trainer ID and name
  counts as the starter: it keeps walking behind you (drawn as Pikachu, as the game has no other follower picture) and
  keeps its friendship, mood, voice and face screens. The surfing sprite and the beach minigame stay Pikachu-only.
- **The truck**: after the S.S. Anne has left, the sailor in Vermilion City still says so but lets you through, so
  you can return to the dock. The ship is gone: there is open water where it was, and the way onto it is closed.
  Surf to the walkway on the right, use Strength (かいりき) from the party menu, then face the truck and press A: a
  **level 5 Mew** jumps out as a wild battle. If it faints or you run, it is there again the next time; once caught it
  is gone for good. Without Strength the truck only shows a hint. The truck does not move.
- **Pokemon Center New York moves**: wild and gift Pokemon of the listed species have a 1 in 2 chance of knowing a
  move that was only ever given out at the Pokemon Center New York (table below). New in build 2: this also works for a
  gift Pokemon that goes to the PC box because your party is full.
- **New in build 2: battle Professor Oak.** The game has a trainer class for Professor Oak with three teams, but the
  clean game never lets you fight him. After you have entered the Hall of Fame once, talk to Oak in his lab in Pallet
  Town. His normal talk comes first and is not changed: he rates your Pokedex, and with a complete Pokedex he
  congratulates you exactly as before. Then he asks if you want to battle (YES/NO). NO ends the talk. YES starts the
  battle. You can battle him again as often as you like.

## Battling Professor Oak

- **When**: after your first Hall of Fame entry. The game counts Hall of Fame entries in your save; Oak checks that count
  is not 0. Before that, Oak talks exactly as in the clean game and never asks.
- **Nothing is lost**: his whole normal talk runs first, to its end. The question only comes after his last normal
  text box. The Pokedex rating, the complete-Pokedex congratulation, the diploma in Celadon and the Hall of Fame are
  not touched.
- **His team** is the game's own unused data, unchanged: Tauros 66, Exeggutor 67, Arcanine 68, a final starter at 69
  and Gyarados 70. His picture, name, AI and prize (6930 yen) are the game's own too.
- **Which starter he uses**: Yellow has no starter choice, so it follows your rival's Eevee. Oak uses the same team
  number the game uses for your rival's Champion team: rival with Jolteon, Oak has Blastoise; rival with Flareon, Oak
  has Venusaur; rival with Vaporeon, Oak has Charizard. In each case your rival's Eevee type beats Oak's starter.
- **If you win**: Oak says a short line at the end of the battle and you get the prize money. You are back in the lab
  in front of him, and he says one more short line there. Press A to close it. Talk to him again to battle again. The
  lab line shows once per win; leaving the lab and coming back does not show it again.
- **If you lose**: the same as losing any trainer battle: you black out, lose half your money and wake up at the last
  place you healed. (The clean game skips blacking out in Oak's lab, because of the first rival battle there. The
  patch keeps that for the rival and turns it off only for Oak.)

The new Oak messages:

| When | Text |
|---|---|
| After his normal talk | オーキド『どうじゃ　(your name) / わしと　しょうぶ　してみるか？ |
| When you win (in the battle) | オーキド『ほっほう！　みごとじゃ！ / また　いつでも　かかって　こい！ |
| When you win (back in the lab) | オーキド『いや　まいった！ / (your name)は　つよく　なったのう |

The three new messages on the truck (build 1):

| When | Text |
|---|---|
| Strength not in use | ふるい　トラックだ / かいりきを　つかえば / うらを　しらべられそうだ |
| Strength in use | トラックの　うらから / なにかが　とびだしてきた！ |
| Mew already caught | ふるい　トラックが / あるだけだ |

## Files

| File | For | What |
|---|---|---|
| `Pikachu_UnNerf.ips` | Rev 0 | everything above, IPS (1059 bytes, 22 records) |
| `bps/Pikachu_UnNerf.bps` | Rev 0 | the same change as a BPS (1049 bytes, checks the input CRC32) |
| `Pikachu11_UnNerf.ips` | Rev 1 | everything above, IPS (1060 bytes, 22 records) |
| `bps/Pikachu11_UnNerf.bps` | Rev 1 | the same change as a BPS (1067 bytes, checks the input CRC32) |
| `Pikachu12_UnNerf.ips` | Rev 2 | everything above, IPS (1060 bytes, 22 records) |
| `bps/Pikachu12_UnNerf.bps` | Rev 2 | the same change as a BPS (1066 bytes, checks the input CRC32) |
| `Pikachu13_UnNerf.ips` | Rev 3 | everything above, IPS (1059 bytes, 22 records) |
| `bps/Pikachu13_UnNerf.bps` | Rev 3 | the same change as a BPS (1051 bytes, checks the input CRC32) |

One patch per revision; a patch for one revision does not fit another. Build 2 replaces build 1 (same file names). Apply
build 2 to the clean ROM, not on top of build 1.

## Input (exact), how to apply, output

| Game | Input SHA-1 | Input CRC32 | Output SHA-1 | Output CRC32 |
|---|---|---|---|---|
| Rev 0 | `1fb6c264e950d97ce3fd99b347e485b2150df4ff` | `4ec85504` | `44e62ad1c4d130e67715c17d71c0164b7e9b8b84` | `e35508b1` |
| Rev 1 | `28e4b8531ea4ea1de5a396fccb0cfba51b06b149` | `a2545d33` | `8810cbde23ce70c36e167693152233b7ec6bbaf6` | `d32abdbf` |
| Rev 2 | `91864ecdf26d1c593bde4d9ed615520eb57d5e41` | `fd3da7ff` | `411b3f05f746bc031acf2fbeb494d512e0c8c499` | `dff05d63` |
| Rev 3 | `a40298a8123613ee60cd7aab204d788b8425976e` | `e9e6483a` | `f2562bb944ea3643a4bd9804430b3da9f3393925` | `34135de8` |

The inputs are the four revisions of ポケットモンスター ピカチュウ (Japan, Game Boy, SGB enhanced, 1,048,576 bytes),
listed in the disassembly as "Pocket Monsters - Yellow (J) (V1.0)" to "(V1.3)". The header version byte at `0x14C` is
`00`, `01`, `02` or `03`. Check your dump's SHA-1 first; other games and regions are not supported. The IPS files do
not check the input; the BPS files refuse a wrong input. Apply with Floating IPS, Lunar IPS, Rom Patcher JS or any
IPS/BPS tool. The result must have the output SHA-1 above. The ROM size is unchanged; the header checksums are already
correct in the output.

Saves are compatible both ways with the clean game: nothing in the save file or in RAM was added or moved. (Since the
post-game builds this holds everywhere before the Hall of Fame; after it, see "Please do not" at the top. Builds 4 to 6
broke it in two maps, fixed in build 7.) The truck
Mew uses three event flags the clean game never reads. A save made inside the dock loads in the clean game too; the
clean game then draws the ship again, while the dock's warp count and sign list stay as they were saved until the map
is entered afresh. In the clean game a starter Raichu is an ordinary Raichu and does not follow. The Oak battle uses no
new saved data: it reads the Hall of Fame count and the rival's Eevee value the game already saves. The mark for the
lab line after a win is the trainer class byte of the last battle, which is not saved. A save made in the
lab after Oak battles loads in the clean game, where Oak just gives his normal talk.

## What each change does (ROM offsets)

Offsets are the same in all four revisions unless two are given (Rev 0 / Rev 1 to 3).

| Feature | Offset | Size | Where (pokeyellow-jp) |
|---|---|---|---|
| Surf and Fly | `0x38698`, `0x386B4` | 1 byte each | TM/HM bits of Pikachu and Raichu in `BaseStats` |
| Starter evolves | `0xD8BF` / `0xD8B6` | 1 byte | `ItemUseEvoStone`: the refusal branch is never taken |
| Starter Raichu | `0xFCDC5`, `0xFCE27`, `0xFD0DF` | 16 bytes | `IsStarterPikachuAliveInOurParty`, `IsThisMonStarterPikachu`, `IsPlayerPikachuAsleepInParty`: the species test accepts Pikachu or Raichu |
| Sailor | `0x1A18D` | 2 bytes | `VermilionCityDefaultScript`: `jr nz, .ship_departed` becomes `ret nz` |
| Sailor | `0x1A2D2`, `0x1A306` | 1 and 16 bytes | `VermilionCitySailor1Text`: the "ship set sail" branch also lets you pass, like the ticket branch |
| Dock | `0x1E5D5` | 3 bytes | the first instruction of `VermilionDock_Script` becomes a jump to the new code (the script and text addresses the game stores in the save stay the clean ones) |
| Dock | `0x1E73F` | 2 bytes | the dock's one text entry (an unused empty text) now points at the truck text |
| Dock, Oak | `0x1FFEB` | 20 bytes, new | end of bank 7: three short entry points that call the new code in bank `$3F` (map script, truck text, Oak talk; build 2 adds the 3-byte Oak entry and a 2-byte jump after the truck entry, and the map script entry now goes to a new routine that runs the dock script on the dock and the lab-line check in the lab) |
| New York moves | `0xF5A1` / `0xF598` | 5 bytes | `_AddPartyMon`: the move fill goes through the new routine |
| New York moves | `0xFE30` / `0xFE27` | 157 bytes, new | end of bank 3: routine and table for gift Pokemon |
| New York moves | `0x3F048` | 5 bytes | `LoadEnemyMonData`: the wild move fill goes through the new routine |
| New York moves | `0x3FFE3` | 19 bytes, new | end of bank `$0F`: entry point that calls the new code in bank `$3F` for wild battles and, since build 2, for gift Pokemon sent to the PC box (the battle test `dec a / ret nz` became `cp 2 / ret nc`, one byte longer) |
| All of the above | `0xFF262` | 671 bytes, new | end of bank `$3F`: the shared starter species test (12 bytes), the wild-battle routine and table, the dock script (sets the two truck signs at (20,0) and (21,0), removes the ship and its entrance once it has left, checks whether Mew was caught), the truck script and its three texts; from `0xFF429` (216 bytes, new in build 2) the Oak talk code and its two texts, the after-battle check, the lab-line script and its text |
| Oak | `0x1CB1F` | 2 bytes | `OaksLabOak1Text`: the `jp .done` after `predef DisplayDexRating` now jumps to the Oak entry point in bank 7 |
| Oak | `0x1C499` | 2 bytes | `OaksLab_ScriptPointers`: the entry of the lab's last script state (`SCRIPT_OAKSLAB_NOOP`, which only returned) now points at the map script entry in bank 7; in the lab that runs the lab-line check and otherwise does nothing |
| Oak | `0x1FFEC` | 2 bytes | the map script entry in bank 7 (`UnNerfDock_Script`) now loads the address of the new routine in bank `$3F` instead of the dock script; on the dock that routine jumps straight to the dock script |
| Oak | `0x42D` / `0x437` | 2 bytes | `OverworldLoop`, after a battle: the "no blackout in Oak's lab" jump now goes to the new code below |
| Oak | `0x3FE8` / `0x3FE9` | 14 bytes, new | end of bank 0: calls a check in bank `$3F`. If the trainer just fought was PROF.OAK and all your Pokemon fainted, you black out as after any lost battle; otherwise the game goes on as the clean game does in the lab |
| Header | `0x14E` | 2 bytes | global checksum |

Where the new code sits: banks 7 and `$0F` of this game are full to within 21 and 29 bytes, so the dock script and the
wild-battle routine could not go at the end of those banks as in the English patch. They sit in bank `$3F` and are
reached through short entry points. The Oak talk is in bank 7 too; its 2-byte jump goes to a 3-byte entry point at
`0x1FFF6` (bank 7 now has 1 leftover byte after the new code), which runs the Oak code in bank `$3F`. The 14-byte
blackout jump is in bank 0 (the home bank), in its 23 (Rev 0: 24) leftover bytes at the end; 9 (Rev 0: 10) are left.
The lab line needed no new bytes in bank 7: two 2-byte addresses there were changed (the lab's last script entry and
the map script entry), and the work is done in bank `$3F`.

The space the new code uses is not blank in any revision. The ends of these banks hold leftover bytes, which the
disassembly keeps as `garbage` files, and the new code replaces the first bytes of those leftovers; every leftover
byte after it is unchanged. Only the bank 3 block in Revision 3 is fully blank. Clean bytes that are neither `00` nor
`FF` under each new block (counted by a script):

| Block | Size | Rev 0 | Rev 1 | Rev 2 | Rev 3 |
|---|---|---|---|---|---|
| end of bank 0, `0x3FE8` / `0x3FE9` (new in build 2) | 14 | 14 | 14 | 14 | 14 |
| end of bank 3, `0xFE30` / `0xFE27` | 157 | 139 | 106 | 104 | 0 |
| end of bank 7, `0x1FFEB` (build 1: 15) | 20 | 19 | 18 | 18 | 4 |
| end of bank `$0F`, `0x3FFE3` (build 1: 18) | 19 | 19 | 18 | 18 | 19 |
| end of bank `$3F`, `0xFF262` (build 1: 455) | 671 | 627 | 357 | 345 | 627 |
| Total (build 1: 645) | 881 | 818 | 513 | 499 | 664 |

That these bytes are unused rests on the disassembly, not on their being blank: the unmodified tree rebuilds all four
ROMs byte for byte with these bytes as unnamed data, the clean build has no label inside any of the five blocks, and
no test run reached them. It was not proved by tracing every possible access.

The dock's map header and object data are not changed: the two truck signs are written to RAM by the dock's map
script, in the same RAM fields the game fills from the object data.

## Pokemon Center New York moves in this patch

The New York machines (2001 to 2003) only served Gold, Silver and Crystal. These are the 33 species and move pairs from
that list where both the species and the move exist in Generation I, so the real ones could be traded back through the
Time Capsule. None of them can be obtained in the clean games.

| Species | Special move |
|---|---|
| Spearow | SonicBoom |
| Nidoran (female) | Lovely Kiss |
| Nidoran (male) | Lovely Kiss |
| Oddish | Leech Seed |
| Psyduck | Petal Dance, Tri Attack |
| Poliwag | Growth, Lovely Kiss |
| Machop | Thrash |
| Bellsprout | Lovely Kiss |
| Tentacool | Confuse Ray |
| Ponyta | Low Kick |
| Doduo | Low Kick |
| Magnemite | Agility |
| Voltorb | Agility |
| Onix | Sharpen |
| Drowzee | Amnesia |
| Cubone | Fury Attack |
| Lickitung | DoubleSlap |
| Horsea | Haze |
| Goldeen | Swords Dance |
| Scyther | SonicBoom |
| Pinsir | Rock Throw |
| Tauros | Quick Attack |
| Magikarp | Bubble |
| Lapras | Bite |
| Eevee | Growth |
| Omanyte | Rock Throw |
| Kabuto | Rock Throw |
| Aerodactyl | Rock Throw |
| Snorlax | Lovely Kiss, Splash |
| Dratini | Hydro Pump |

When it is decided: when the Pokemon itself is created. A wild Pokemon gets its hidden stats (DVs) at the moment the
battle starts, and the special move follows from them: an odd Special DV means it has the move (1 in 2), and for
Psyduck, Poliwag and Snorlax the Speed DV picks which of the two. The move goes into the first empty move slot, or over
the fourth move when all four are taken. A caught Pokemon keeps the same DVs, so it has the same move the wild one
showed in battle. Gift Pokemon (Eevee, Lapras, the fossils, the Magikarp) are decided when they are handed over. Nothing
is decided when the save file is created: save in front of Snorlax and each attempt is a fresh roll. Trainers'
Pokemon are never affected.

Source: Bulbapedia, "List of PCNY event Pokemon distributions in Generation II".

## Notes

- A legality checker will flag a Pikachu or Raichu that knows Fly, a truck Mew with your own trainer name, and most Pokemon carrying a New York move. Surf on
  Pikachu is accepted only where the checker allows Pokemon Stadium moves.
- Link trades with a clean game should work; the clean game treats these Pokemon as ordinary data. This was not run.
- The new Japanese text has not been proofread by a native speaker.
- Not checked: real cartridges, Super Game Boy, link cable play, the Nintendo 64 games, the Game Boy Printer.
- Oak's Tauros is on the New York list, but trainer Pokemon never get a New York move: the routine skips trainer
  battles, and trainer Pokemon have fixed DVs with an even Special DV.

## What was tested, and how

All of this was run on all four revisions with PyBoy (headless, DMG mode), on build 2. 149 checks per revision, 596 in
total, 0 failed (80 of them per revision are the build 1 checks, all still passing; 69 are new for build 2). A new game was started by key presses; the party, bag, badges and event flags were then written to RAM, and the
player was sent to the test place by changing the destination of the bedroom stairs warp in RAM and walking onto it.
Everything after that was key presses unless it says otherwise. The same key presses were run on the clean ROM as a
control.

| What | How | Result |
|---|---|---|
| Patches | IPS and BPS applied to the clean ROM with two separately written appliers | stated output, byte for byte; BPS refuses a wrong input |
| Surf and Fly | HM03 and HM02 used from the bag on Pikachu and on Raichu | all four learned; on the clean ROM none |
| Surfing | Surf chosen from the party menu on the pier | surfing; the player sprite in video RAM is the surfing Pikachu picture |
| Pikachu's Beach | talked to the man in the Summer Beach House | minigame starts for a Pikachu taught Surf by HM03; not for a Raichu with Surf; not on the clean ROM |
| Starter | Thunder Stone used from the bag | starter Pikachu becomes Raichu, the stone is used up; on the clean ROM it is refused |
| Starter Raichu | walked, turned to it, pressed A | it follows and answers; a Raichu of another trainer does not; on the clean ROM a Raichu with your ID does not |
| Sailor, ship in port | walked onto the sailor's tile | no ticket: pushed back; with ticket: dock entered, ship there, boarding works |
| Ship leaves | left the ship with the HM01 flag set | the departure plays and the player is walked out, as on the clean ROM; going back in shows the dock without the ship |
| Sailor, ship gone | walked onto the sailor's tile | patched: let through into the dock; clean: pushed back |
| Dock | looked at map RAM, walked down the pier | ship blocks replaced by walkway and water, one warp left, the old entrance cannot be walked onto |
| Truck | A without Strength; Strength from the party menu, then A | hint text only; then a wild level 5 Mew |
| Mew | ran; fought until it fainted; threw a Master Ball | there again after running and after fainting; caught: in the party at level 5; afterwards the truck shows text only |
| New York moves, wild | battle started by writing the species to RAM (the way the game starts its fixed encounters); 32 species, levels 5 and 40, 60 each | every moveset is the clean moveset plus the special move exactly when the Special DV is odd; 1782 of 3600 (Rev 0) and 1804 of 3600 (Rev 1, 2, 3) had the move; both moves seen for Psyduck, Poliwag and Snorlax; the two unlisted species never had one |
| New York moves, gift | the Eevee in Celadon taken by key presses 300 times with random press timing | Growth exactly when the Special DV is odd; 127, 155, 141 and 143 of 300 on Rev 0 to 3; never on the clean ROM |
| New York moves, gift to the PC box | the same Eevee taken 120 times with a full party (six Pokemon written to RAM) | it goes to the box; Growth exactly when the Special DV is odd; 72, 54, 61 and 62 of 120 on Rev 0 to 3; never on the clean ROM |
| Oak, before the Hall of Fame | Hall of Fame count 0 (RAM), A on Oak, every text box read until the talk ended | the same text boxes as the clean ROM (9), no question, no battle |
| Oak, Hall of Fame by the game | the Hall of Fame room entered by the stairs-warp trick, the game's own walk-in, Hall of Fame, credits and save, then continue by key presses | count 0 before, 1 after the reload; Oak then asks; on the clean ROM the same run gives count 1 and no question |
| Oak, talk unchanged | complete Pokedex (151) and 60 owned, count 1, every text box compared with the clean ROM | the 9 clean boxes, unchanged, then one box with the question and YES/NO; with 151 the box before it is the clean congratulation |
| Oak, NO | chose いいえ | talk ends, no battle; all event flags, object flags, Pokedex flags, Hall of Fame count and lab script equal the clean ROM's |
| Oak, YES | chose はい, then pressed A until the battle ended | trainer battle against PROF.OAK with ProfOakPic, Tauros 66, Exeggutor 67, Arcanine 68, starter 69, Gyarados 70; won; Oak's line shown; prize 6930; back on the same tile in the lab |
| Oak, lab line | after each win (5 per revision), read the text box tiles, waited, pressed A | the lab line shown once, with the right text; it stays open until A and closes on A; then the game takes input on the same tile. Walking out of the lab and back in: no line. After a loss and after the lab rival battle: no line |
| Oak, Pikachu following | party Mewtwo and your own starter Pikachu (RAM), battle won by key presses | Pikachu shown on the tile behind you before and after the battle; the lab line shown and closed; you can walk away |
| Oak, which team | rival value 1, 2, 3 and 0 (RAM) | Blastoise, Venusaur, Charizard team; 0 gives the Blastoise team |
| Oak, again | two battles in a row (party HP refilled by RAM between them) | both won the same way; no flag changed by the two battles |
| Oak, lose | a level 5 Rattata (RAM), pressed A until it fainted | blacked out, money 10000 to 5000, woke up at the last blackout map with the party healed; the same as the clean ROM when the same battle is forced in the bedroom |
| Lab rival, lose | the lab rival battle forced by RAM and lost | no blackout, the same as the clean ROM (the clean rule for the lab is kept for the rival) |
| Oak, save | saved in the lab after two Oak battles, loaded in the clean ROM | loads; Oak gives his clean talk there |
| Saves | saved by key presses, loaded in the other ROM | dock save with the caught Mew loads on the clean ROM and back; a clean save loads on the patched ROM, Surf is taught there, and that save loads on the clean ROM again |
| Layout | compared the symbol files of both builds | all RAM and save labels at the same address (3420 in Rev 0, 3422 in Rev 1 to 3); of the ROM labels (17408 in Rev 0, 17410 in Rev 1 to 3) only one moved, a label inside the 16 rewritten bytes of the sailor's text |
| Space used | counted the clean bytes under the five new blocks | see the table under the offsets: 818, 513, 499 and 664 of the 881 replaced bytes are not `00`/`FF` in Rev 0 to 3; the clean build has no label inside the blocks |

Not tested: a person playing; real hardware; link play and trades; using Fly in the field; the starter Raichu at a
Pokemon Center and in the PC box; gift Pokemon other than Eevee; wild battles started by walking in grass; New York
moves in other trainer battles (only Oak's battles were run); a real save that reached the Hall of Fame by playing
through the Elite Four (the Elite Four and the Champion were not fought; the Hall of Fame room was entered directly);
Oak's battle music.
