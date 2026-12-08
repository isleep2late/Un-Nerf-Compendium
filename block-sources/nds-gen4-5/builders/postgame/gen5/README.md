**UNTESTED DRAFT (2026-12-02): written and built, never played. Do not use on a save you care about; keep a backup.**

# Gen 5 - Pokemon Black / White and Black 2 / White 2: Un-Nerf choices and post-game draft, build q5

Build q5 adds the owner's answer 18 (every starter and every either/or gift can be taken, optionally) to the
Un-Nerf line of all four games, and keeps the post-game draft on top of it. The earlier builds are kept: build 1
in `out/` and `logs/` (tool in `b1/`), q3 in `out-q3/` and `logs-q3/` (tool in `bq3/`), q4 in `out-q4/` and
`logs-q4/` (tool in `bq4/`). Nothing in this build was booted or played. Every patch below builds, applies to its
clean input and gives the ROM in `out-q5/` byte for byte, and every ROM has a valid header checksum.

## What you need

Start from the No-Intro dump of your game (the file names are the ones in `Pokemon ROMs/Clean`):

| Game | Clean dump CRC32 | Un-Nerf with the choices | Un-Nerf with the choices and the post-game |
|---|---|---|---|
| Black | `4F6E5580` | `out-q5/patches/Black_UnNerf_from_clean.bps` | `out-q5/patches/Black_UnNerf_Postgame_from_clean.bps` |
| White | `B552501C` | `out-q5/patches/White_UnNerf_from_clean.bps` | `out-q5/patches/White_UnNerf_Postgame_from_clean.bps` |
| Black 2 | `D4427FD1` | `out-q5/patches/Black2_UnNerf_from_clean.bps` | `out-q5/patches/Black2_UnNerf_Postgame_from_clean.bps` |
| White 2 | `777EB04F` | `out-q5/patches/White2_UnNerf_from_clean.bps` | `out-q5/patches/White2_UnNerf_Postgame_from_clean.bps` |

Already have the published Un-Nerf ROM? Use `<Game>_Choices_over_UnNerf.bps` (choices only) or
`<Game>_Postgame_over_UnNerf.bps` (choices and post-game) on it. Already have the q5 Un-Nerf with the choices?
`<Game>_Postgame_over_UnNerf_Choices.bps` stacks the post-game on it. Any BPS patcher works (Flips, Rom
Patcher JS, or `python3 gen5_bps.py apply PATCH ROM OUT`). Each patch refuses the wrong ROM.

## New in q5: take every starter and both (or all) of every either/or gift

The game plays exactly as it always did: you pick one, the rivals pick theirs, the battles and the story flags
are the game's own, and nothing is announced. What is new is that the choice does not go away. Go back to it
and press A, and it offers what you have not taken yet. You can leave with one, two or all three. Taking an extra
one never changes which Pokemon a rival uses: the game's own record of your first pick (work 0x4030) is never
written. Each extra is given by the game's own give step, so a full party or a full bag refuses the way the game
does.

**Black and White**
- Starters: after the first battles in your room, check the gift box again. Instead of "The box is empty", it
  opens and shows the three again. Pick one you do not have yet to take it ("You chose ...!"); picking the one you
  already took closes the box. With a full party: "You have no room in your party!" (from the player). Because
  Black/White start the two rival battles right after the first pick, the extra starters come after those
  battles; this is the closest the game allows without changing its scene.
- Cover Fossil / Plume Fossil (the backpacker at Relic Castle): after you take one, talk to him again and he
  offers the menu again with only the fossil you have not taken.
- Miracle Seed / Mystic Water / Charcoal (the Pokedex fan in the Nacrene City warehouse): talk to him again;
  the menu lists only the items you have not received.
- Leaf Stone / Fire Stone / Water Stone (the Striaton City stone giver): the same, all three.
- Pansage / Pansear / Panpour (the Dreamyard woman): after she gives the one for your first starter, talk to
  her again and she offers each of the other two in turn ("Say, do you want this ...?"), with her own words,
  yes/no, nickname and party-full refusal. Say no to the first to be asked about the second. After the
  Champion, once you have all three, her q4 once-per-visit re-give still works.

**Black 2 and White 2**
- Starters: while Bianca stands at the Aspertia City lookout (before and after the first Hugh battle, until
  she leaves with your mother), talk to her again: "Ta-daaa!", the case opens, and you can take a starter you
  do not have yet. With a full party she says "You have no room in your party!".
- Cover Fossil / Plume Fossil: take one on the museum tour or in Lenora's study as usual; then talk to Lenora
  in her study and she offers the other one.
- Miracle Seed / Mystic Water / Charcoal (the boy in the Battle Company building, Castelia City): talk to him
  again; the menu lists only what you have not received.

How it works: one saved work value per game holds a bit for each option taken (Black/White 0x40F4, Black 2/
White 2 0x415C; neither appears in any script or event file of the game, which the build checks). The game's
own scripts are hooked at four kinds of place, each checked byte for byte before it is changed: the
"already given?" check (it answers "not yet" while options remain), each menu entry (hidden once taken), each
give (records the bit), and the starter and Dreamyard talk scripts (offer what is left). A save that took one
of these before this patch gets one more of each choice, then that choice is closed.

`--no-choices` builds the post-game without this; `--choices-only` builds the Un-Nerf with only this (that is
how `out-q5/<Game> [Un-Nerf UNTESTED].nds` is made).

Checked and left as the game has it:
- Black 2/White 2 Castelia artist (the type of the day, five berries): a daily repeatable gift, not a one-time
  choice.
- Gible/Dratini (Black 2/White 2) and Black City/White Forest: chosen by the version, not in the game.
- No Kanto/Hoenn/Sinnoh starter gifts exist in Gen 5.

## What changes after you beat the Champion

Nothing changes before the Champion, except that Black/White players with a Liberty Pass or a Lock Capsule
use them as normal.

**Black and White**
- Liberty Garden: the harbor sailor sails without the Liberty Pass, and Victini waits in the basement.
- Mr. Lock gives TM95 without the Lock Capsule (the game's own give; it refuses when the bag is full).
- Zorua: the Castelia scene that normally needs an event Celebi in the party plays without it.
- Zoroark: Lostlorn Forest acts as if an event Entei, Raikou or Suicune were in the party. The scene may name
  Entei, because that is the first beast the game checks.
- Legendaries come back each time you leave and re-enter their place: Cobalion, Terrakion, Virizion,
  Volcarona, Kyurem, Reshiram/Zekrom at Dragonspiral, Landorus and Victini.
- Tornadus (Black) or Thundurus (White) starts roaming again whenever you enter Route 7 and it is not already
  roaming, even after you caught it. New in q4: the game only lets this command run from a full script, not
  from a map's entry script (build q3 would have frozen the game on Route 7), so the entry script now only
  raises a map-local signal and a frame script on Route 7 does the spawn.
- The five Darmanitan statues on Route 4 come back each time you enter. Each still needs a Rage Candy Bar,
  and the man's reward talk stays once.
- New placements (event Pokemon the game only reacts to): Meloetta Lv 10 from the Castelia man, Genesect
  Lv 10 from the P2 Laboratory memo. Once per visit, only when that species is not in your party.
- Gifts come back each time you enter their map: the Larvesta Egg, the Magikarp gift, both Exp. Shares, the
  Soothe Bell, Prism Scale, Scope Lens, Eviolite, Macho Brace and Float Stone. The game's own giver hands them
  out, with its own "no room" refusal.
- New in q4, story gifts, once per visit after the Champion:
  - Amulet Coin: talk to the man who gave it; he gives it again with his own words and the game's own
    "bag full" refusal.
  - Pansage/Pansear/Panpour: the Dreamyard woman offers the monkey again, with her own party-full refusal.
  - Lucky Egg: Professor Juniper is back where she stood in that cave and gives it again when you talk to her
    (with the game's own "bag full" message). The other person who left with her is back too; talking to them
    does nothing.

**Black 2 and White 2**
- Legendaries come back each time you re-enter their place: Cobalion, Terrakion, Virizion, Volcarona, the
  Regis and Regigigas, Reshiram/Zekrom at Dragonspiral, Kyurem at Giant Chasm, Uxie, Mesprit, Azelf,
  Cresselia, Heatran and Latias/Latios.
- Non-legendary statics come back each time too: the Nature Preserve Haxorus, the Seaside Cave Crustle,
  Jellicent, Braviary and Mandibuzz (the same daily statics the game already brings back each day).
- New placements: Victini Lv 15 (Liberty Garden basement), Keldeo Lv 10 (Pledge Grove rock), Meloetta Lv 10
  (Castelia man), Genesect Lv 10 (P2 Laboratory memo). Once per visit, only without the species in the party.
- Key System: on the first visit after the Champion to the map the Hall of Fame sends you to, the game's own
  key animation gives the other version's keys (Black 2: Easy and Iceberg; White 2: Challenge and Iron) and
  the City key. New in q3: the City key is switched on as well, so you can pick the other city in the menu.
- Gifts come back each time you enter their map: the Happiny Egg, Deerling, Eevee, Scope Lens, Amulet Coin,
  Eviolite, Soothe Bell, Macho Brace, Exp. Share, Float Stone and the post-Champion Master Ball.
- New in q4: the Prism Scale in the Undella Town Pokemon Center comes back too (its map entry is a shared
  global script, so the re-give is a second entry script beside it, which the game runs as well).
- New in q4: Zorua from Rood in Driftveil (Rood asks again, with his own party-full refusal), the shiny Gible
  (Black 2) or Dratini (White 2) in Floccesy for finishing every Black Tower/White Treehollow area (only once you
  have earned it), and the Marvelous Bridge Magikarp salesman (500 again).
- New in q4: Professor Juniper is back in Celestial Tower and gives the Lucky Egg again when you talk to her.

`python3 gen5_postgame.py IN.nds --out OUT.nds --no-gifts` builds without any gift re-gives (story gifts
included), and `--no-city-key` leaves the Key System menu as the game has it.

`--scene-replays` (off in the shipped build; your call) also brings back the two story gifts whose giver only
exists inside a cutscene, by replaying that cutscene on map entry after the Champion, and only while that item
is not in your bag:
- Black/White Master Ball: the Professor Juniper scene plays again on entry and she gives a Master Ball.
- Black 2/White 2 first Exp. Share: the Battle Company janitor walks up again and gives one.
The build checks this switch too (it runs the tool with it on every base), but no shipped ROM has it.

## Answer 5 check: battled legendaries come back after the Champion (post-game ROMs)

Every legendary and static below comes back each time you re-enter its place after the Champion, whether you
beat it, ran or caught it (the tool resets its hide flag, or its state value, and its caught flag):
- Black/White: Cobalion, Terrakion, Virizion, Volcarona, Kyurem, Reshiram/Zekrom at Dragonspiral, Landorus,
  Victini (Liberty Garden, no Liberty Pass needed), Tornadus/Thundurus (roaming again on Route 7 entry), the five
  Darmanitan, Zorua and Zoroark (their event-Pokemon checks pass), Meloetta and Genesect (new placements).
- Black 2/White 2: Cobalion, Terrakion, Virizion, Volcarona, Regirock, Regice, Registeel, Regigigas, Reshiram/
  Zekrom at Dragonspiral, Kyurem, Uxie, Mesprit, Azelf, Cresselia, Heatran, Latias/Latios, Haxorus, Crustle,
  Jellicent, Braviary/Mandibuzz, Victini, Keldeo, Meloetta, Genesect (placements); Musharna is already daily.

Missing:
- Black/White Keldeo: no reaction site in the game (above).
- The story Reshiram/Zekrom at N's Castle (Black/White) and the story Kyurem fights in Black 2/White 2 before
  Giant Chasm: forced story battles the game repeats until caught; the post-game versions above are covered.
- Pokemon disguised as items (Foongus/Amoonguss) and Hidden Grotto Pokemon: not legendaries; the grottos refill
  by the game's own rule. Not changed.
- Tornadus/Thundurus/Landorus in Black 2/White 2: Dream Radar only, no encounter in the game.
- None of this was run on a game.

## Not in this build

- Black/White Keldeo: the Moor of Icirrus scene has no person to talk to, so there is no reaction site for a
  new placement.
- Black/White Master Ball and the Black 2/White 2 first Exp. Share: only with `--scene-replays` (above).
- Entree Forest, Dream Radar, Memory Link: no game data to unlock.

## How it is built

`build.sh` (run through the shared heavy-job queue) makes the Un-Nerf base of each game, runs
`gen5_postgame.py --choices-only` on it (the Un-Nerf with the choices), then `gen5_postgame.py` (choices and
post-game), applies both from-clean patches to the clean dump and compares the result with the ROM, writes the readable listing (`logs-q5/*-dump.txt`) and the BPS patches, and checks
every patch by applying it again. Black 2 and White 2 bases come from the published Un-Nerf BPS patches; the
Black 2 base therefore matches the published Un-Nerf (`ed5b3acc4cd7`) again. (Its 227-byte difference to a
fresh rebuild is the secure area of the dump the published patch was made from, not a tool change.)

- `gen5_postgame.py`: the patch tool (Python 3, standard library only). New in q4: it reads the game's own
  script permission table and refuses any new map-entry script that uses a command the game does not allow
  there; it reads each zone's people so a gift that brings a person back checks that the flag really hides
  that person.
- `gen5_postgame_dump.py`: prints every new or changed script.
- `gen5_bps.py`: BPS apply, create and compose (numpy).
- `bw1_field_commands.json`: the Black/White script command table (609 commands), read from the game's own
  command handlers; `tools/bw1cmd/` holds the scripts that made it. Decoding every Black/White script with it
  leaves 9 commands it cannot place out of about 75,000.

The new scripts stay inside the game's script archive, which now fits back in its own place in all four
games (identical script files share one copy), so no data sits past the DSi area any more.

## Checks to run first

New in q5:
- Black/White: after the room battles, the gift box opens again, gives the two other starters, refuses with a
  full party; the "no room" balloon comes from the player (a new use of the game's message window).
- Black/White: the backpacker, the Nacrene fan, the Striaton stone giver and the Dreamyard woman offer only what
  is left; each closes after the last one.
- Black 2/White 2: Bianca at the lookout before and after the Hugh battle; Lenora's study after the museum tour;
  the Battle Company boy.
- Rivals: Cheren, Bianca and Hugh still use the Pokemon chosen against your first pick.
- Old saves that took a choice before the patch: one more, then closed.

Earlier builds:

1. Boot each ROM; new game and continue.
2. A save from before the Champion: Castelia, Route 4, Route 7, Lostlorn Forest behave as before.
3. Black 2 with flag 0x0960 set: the key animation, then Key System > City shows the other city.
4. Black: Route 7 re-entry after catching Tornadus puts it back on the roaming map.
5. Black: Route 4 statues come back; the reward man does not give twice.
6. Any gift above: re-enter the map, the giver gives again; with a full party or bag, the giver refuses.
7. Black/White: Juniper in the Lucky Egg cave after the Champion: she and the other person stand apart, not on
   one tile; the Amulet Coin man and the Dreamyard woman give again once per visit.
8. Black 2/White 2: Undella Pokemon Center still heals and its counters work (the new entry script runs
   beside the shared one); Celestial Tower Juniper; Driftveil Rood; Floccesy after all Black Tower areas.

## Work 0x415C (Black 2 / White 2): static check against pokebw2

Static source check (2026-12-02, `postgame/gen3-choices/static_free_check.py`, output `static_free_check.json`, exit 0 = no clash). Source search only, nothing played.

- pokebw2 lists the number only as an unnamed slot (`generated/vars.txt`: `EVENT_WORK_0x415c`).
- No file under `src`, `include`, `res/field` (scripts included) or `config` uses 0x415C or 16732 as a value (20442 files read).
- Result: no clash, no rebuild. Black / White work 0x40F4 and script works 0x8050-0x8053 have no source on this machine and stay a measurement.
