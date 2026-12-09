# Pokemon Polished Crystal (v3.2.3): Un-Nerf add-on blocks

**UNTESTED: built and re-applied on copies only; never played.**

Input: Pokemon Polished Crystal v3.2.3, SHA-1 `6930b48af5844d373e3c9130f26d6dd1084cf4ed` (the sibling folder
`hack-c9c6be36f981` is the same pair of blocks for the prebuilt `c9c6be36f981dc7af535321a73c6a4eed410340c`; no copy of
that ROM is on the build machine).

## What is here

| Block | File | What it does |
|---|---|---|
| LEVEL255 | `LEVEL255.ips` | levels go past 100 up to 255; experience follows each growth curve |
| EVTOTAL | `EVTOTAL.ips` | lifts the 510 EV total, so every stat can reach its own maximum |

`trailer/` holds the header-checksum bytes for each mix. Both blocks are byte patches over the hack's ROM.

## Blocks the main games have and this hack does not (2026-12-09), and why

None of these was added in this pass. Each main-game block is a switch in a pokecrystal source overlay
(`block-sources/gb-gen2/crystal/pokecrystal/overlay/`). Polished Crystal is a different code base: its own party
structure (natures, abilities, EVs in place of Stat Experience), its own trainer data format, its own map scripts and
its own Battle Tower and Battle Factory. The overlay cannot be built over it, and the Polished Crystal source at the
v3.2.3 build is not on the build machine, so every block below would be a hand port at byte level.

| Block | Status | Reason |
|---|---|---|
| REMATCH (LIVE), GYMTEAMS | not done | The team generator (`block-sources/shared/generator`) writes the plain Gen 2 party structure; Polished Crystal's is longer and laid out differently, so a generated team would be read wrong. Needs the hack's source and a Polished writer for the generator. The hack has its own Gym Leader rematches. |
| FACILITY255, FACILITYHACKMONS | not done | The hack replaces the Battle Tower code and adds the Battle Factory; the Crystal hooks do not exist in it. |
| PCEVENTS (event delivery man) | not done | The delivery man only gives events PKHeX accepts for the game. PKHeX and PKHaX refuse Polished Crystal saves (own save format), so there is no legal event list to give. |
| Take every choice, trade with yourself, catch every Pokemon | not done | Source switches in pokecrystal map scripts and the link code; not portable without the hack's source. The hack's own documentation says every Pokemon is obtainable in one game without trading; this was not rechecked here. |

To add them: put the Polished Crystal source at the tag that builds `6930b48a` on the build machine, port the
overlay switches to it, add a Polished party writer to the generator, and package against this ROM.
