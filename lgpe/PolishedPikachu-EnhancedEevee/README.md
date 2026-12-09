# Let's Go Polished Pikachu / Enhanced Eevee (Dio Vento, Nov 2018): Un-Nerf

The hack's move table `romfs/bin/pokelib/waza/waza_data.bin` lowers the base power of 11 partner moves. The Un-Nerf
variant keeps every other file of the hack and leaves that one file out, so the game's own move table is used.
No game data is in this folder.

| Move (id) | Retail 1.0.0/1.0.2 | Hack | Un-Nerf |
|---|---|---|---|
| Zippy Zap (729) | 50 | 22 | 50 |
| Splishy Splash (730) | 90 | 25 | 90 |
| Floaty Fall (731) | 90 | 65 | 90 |
| Bouncy Bubble (733), Buzzy Buzz (734), Sizzly Slide (735), Glitzy Glow (736), Baddy Bad (737), Sappy Seed (738), Freezy Frost (739), Sparkly Swirl (740) | 90 | 40 | 90 |

Run on a copy of the hack's mod folder (the `atmosphere` or `load` folder of either game, or both):

```
python3 lgpe_hack_unnerf.py "<hack mod folder>"
```

It moves each `waza_data.bin` whose SHA-1 is the hack's (`4fbd541fcc2f096148d1e44ed617753b8da02bbf`, the same in
both games and in both the `atmosphere/contents/<TitleID>` and `load/<TitleID>/<mod>` layouts) to
`waza_data.bin.hack-nerfed.bak`, leaves the retail table (`793eb6943972149229380312af067700872fd55a`) alone and stops
on any other file without changing anything. Title IDs: Pikachu `010003F003A34000`, Eevee `0100187003A36000`, game
1.0.0 or 1.0.2 (1.0.2 keeps the 1.0.0 move table).

Checked on a copy of the hack (both layouts, both games): 4 tables moved aside, a second run changes nothing, and the
result matches the owner's [Un-Nerf] folder file for file (the only extra file is the `.bak`, which the game never reads). UNTESTED in game.

## The UNC with the hack

The hack does not change ExeFS, so `../LetsGo*/<TitleID>/UNC/exefs/` (LEVEL255, EVTOTAL, LIVE REMATCH, PCEVENTS,
CatchEvery rows and `subsdk9`) has the same build ids and loads with the hack. `UNC/romfs.is2lpack` is built over
retail files: do not lay it over the hack (it would replace the hack's trainers and encounters). The hack's own
REMATCH and GIFTSBOTH RomFS layers are in `addons/let-s-go-*-hack-pokemon-lets-go-polished-pikachu-enhanced-eevee/`.
CatchEvery with the hack: the hack puts version exclusives in both games, so a species caught in the hack can be
marked with the other game's version; PKHeX checks the retail tables, so such a catch can show as not legal.
