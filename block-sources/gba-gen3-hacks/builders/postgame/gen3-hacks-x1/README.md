UNTESTED DRAFT: built and applied only (BUILD GATE). Nothing here was booted, played or emulated.

# X1: Gen 3 FireRed-family hacks, the missing pieces (v1.0.4, lane X1-frlg-family-pieces)

This folder supersedes `../gen3-hacks-h2` (copied, then extended; H2's folder is untouched). It rebuilds every H2
block (PIECES, REMATCH, FACILITY255, FACILITYHACKMONS: byte-identical add-ons to H2's except Odyssey REMATCH) and adds:

- **CHOICES** (new block, switch line `BLOCKS+=(CHOICES)` in `build.sh`, on by default): the hack-specific starter
  and either/or gift events, optional and quiet as the owner defined (answers 5 and 18): the unpicked ones stay and can
  be taken with A, nothing is forced, the rival's team is unchanged. Code: `tools/choices_x1.py`.
- **REMATCH, Odyssey**: Kozuki (badge 3, map 1.108) and Kitt (badge 6, map 1.86), met through step triggers, now have
  rematch sites: the trigger script's entry is wrapped; after game clear and with the leader's badge, stepping there asks
  "<name> wants a rematch with a hacked team. Accept?" (Yes: the leader's own no-intro trainerbattle with the hacked
  team; No, or earlier in the game: the hack's own trigger script, unchanged). Rosters: `tools/rosters_h2.py`
  (`coord_site`), teams regenerated for Odyssey (11 leaders; the first 9 rows equal H2's rosters).

Hacks (read in place from `/mnt/hdd2/Pokemon_ROM_Hacks_Ready/Plain`, never written, none downloaded): Unbound 2.1.1.1,
Unbound + Z-A Megas 1.2, Radical Red 4.1, Gaia 3.2, Odyssey 4.1, Vega FE EX 1.4, Ghost Grey 1.03. They stack with lane
R8b's LEVEL255 / EVTOTAL add-ons.

## CHOICES per hack (every site found in the hack's own map scripts; new code in a 0x800 cave checked free)
| Hack | Event (map) | Shape |
|---|---|---|
| Radical Red | Oak's lab starters (4.3), every starter set of var 0x5123 | BALLS: after the choice (VAR 0x4055 >= 3) a ball offers its Pokemon; species per set evaluated from the hack's own chain; the rival's `removeobject VAR_TEMP_4` nopped |
| Ghost Grey, Vega | Oak's lab starters (4.3), FireRed layout | BALLS: the "last Pokemon" script offers the ball's VAR_TEMP_2; rival's ball stays |
| Gaia | Prof. Redwood's starters (4.5) | BALLS: after the pick (var 0x4015 != 0) a ball offers its Pokemon; the rival's take and the closing scene no longer remove the other balls |
| Gaia | Belle's evolved Kanto starter (3.6, step trigger) | OFFER: after her gift the other two (level 25, their own held items) |
| Odyssey | Saya's three trios (4.2): Kanto 5, Johto 15, Hoenn 25 | OFFER: after each gift the other two of that trio |
| Unbound (+ Z-A) | cage scene (4.10) | OFFER: the third Pokemon is offered before it "leaves, disheartened" (the rival's species is the hack's own later gift, Melony's house ball 4.2) |

OFFER = Yes/No per option right after the hack's own gift, same level and held item bytes as the hack's givemon.
Not applicable (no either/or): Radical Red fossils 9.3 (repeatable shard exchange; Mt. Moon pair and Cinnabar revive are
H2 PIECES), Vega fossils 12.4 (five separate gifts, each revived). A taken Pokemon goes to the party or the PC (the
game's givemon); both full: "There's no more room for Pokemon!" and nothing is given. Scratch species var: the hack's
last free saved var (profiles.json free_vars[-1], not used by REMATCH).

## Gate (`gate.sh` through slot2)
Rosters, generator, profiles, both builds, add-ons and every stacking proof (singles, pairs both orders, full set two
orders, plain hack and Un-Nerf build), then `tools/verify_x1.py` (every CHOICES / step-trigger script walked from its
patched site on the all-blocks ROM, every command decodes). Outputs as H2: `out/hacks/<hack>/addons/*.ips|bps`,
`addons.json`, `caps-signatures.json`, `sites.json`, `gate.json`, the all-blocks ROM and IPS; merged
`out/hacks/caps-signatures.json`, `out/hacks/addons-index.json`, `out/SHA1SUMS`, `out/verify_x1.json`.
