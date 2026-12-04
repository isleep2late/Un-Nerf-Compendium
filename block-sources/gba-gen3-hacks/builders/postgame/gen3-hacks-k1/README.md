UNTESTED DRAFT. Built and checked by SHA-1 only; nothing here was booted, played or emulated as a game.

# Lane K1 (v1.0.4 Quantization): Heart & Soul 2.0.6, SoulGold GBA 1.1.4, Elite Redux 2.65b2

This folder finishes lane X3's work (`../gen3-hacks-x3`) for these three hacks and supersedes its output.

## Blocks

Each block is one line in `build.sh`. Every block is on by default; comment a line out to leave that block out of the build.

| Block | What it does |
|---|---|
| REMATCH | Lane X3's block. Heart & Soul and SoulGold now use a 16-byte hook that keeps r3 (battleTypeFlags). |
| FACILITY255 | Heart & Soul: X3's block, unchanged. SoulGold: new; `CreateFacilityMon` 0x0807E3A0 is wrapped at its level argument (enemy party, solo modes). Elite Redux: adds the Pike and Pyramid wild re-level (0x08093E90, 0x080957DC). |
| FACILITYHACKMONS | Lane X3's block, unchanged. |
| PIECES | Returning legendaries. Heart & Soul and Elite Redux: X3's block, unchanged. SoulGold: new; 37 hide flags read from its own map tables. They are cleared on map loads once Lance's trainer flag is set. |
| CHOICES | New. All three starters, and both of every either/or gift or fossil. Optional and quiet. See `tools/k1choices.py`. |

LEVEL255 and EVTOTAL are separate add-ons:
- Heart & Soul and Elite Redux use lane H1's.
- SoulGold uses the rebuild in `h1fix/`. These are copies of H1's tools with two fixes:
  - the party builder clamp at 0x0808CE0A/0E is raised to 255;
  - the EV field ids are SoulGold's own, 34-39.

## Files

| Path | Contents |
|---|---|
| `out/hacks/<hack>/` | The add-ons (IPS and BPS for each block), the all-blocks IPS and BPS, `addons.json`, `caps-signatures.json` and `gate.json`. |
| `out/h1fix/soulgold-gba/` | SoulGold's LEVEL255 and EVTOTAL. |
| `out/mix-soulgold.json` | The SoulGold mix proofs. |
| `out/source/*/x3-report.json` | Every site, with how it was found. |
| `out/source/*/k1check.json` | Host-side unicorn checks of the hooks. |

## Commands

- Gate: `/home/gyarados/AI/is2l-cloud/results-logs/slot2.sh bash gate.sh`. The result ends with `GATE PASS` in `gate.out`.
- Build: `/home/gyarados/AI/is2l-cloud/results-logs/slot2.sh bash build.sh`. This builds the source switch.

## Inputs and sources

- The roster and pool files in `out/gen/` are copies of lane X3's generator output.
- Lane H3's `h3.py` and lane H2's `h2lib.py` are imported read-only.
- Script command lengths come from each hack's own `event.inc`. `k1cmd.py` writes them to `build/cmdlen_*.json`.
