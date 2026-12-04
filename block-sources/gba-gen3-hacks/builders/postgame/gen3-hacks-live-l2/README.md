UNTESTED DRAFT (2026-12-03, lane L2 quant15). Built and checked on the host only; nothing here was booted, played or run on a device. Nothing here goes to the Un-Nerf Compendium.

# Gen 3 hacks (FireRed family, Emerald family, Heart & Soul / SoulGold / Elite Redux) on rematch/livegen-q14

A copy of `gen3-hacks-live-q13` (em, x3, tools) with `fr/tools/h2.py` from `gen3-hacks-live-r1` (R1's POOL move/item ids).
Earlier READMEs: `README.q2.md` (Q2), `README.r1.md` (R1). No earlier folder was written.

## Changes
- `tools/livecommon.py` LG_BLOB/HERE and `tools/gen_tables.py` -> `rematch/livegen-q14` (tables byte-identical to the old ones).
- `tools/pkg_live.py`: every add-on is compared with the newest lane that serves that hack (K3 for Unbound, Unbound Z-A,
  Radical Red, Gaia, SoulGold GBA, Heart & Soul; Q2 for the Emerald family and Elite Redux; R1 for Ghost Grey, Vega,
  Odyssey): non-LIVE add-ons byte for byte; LIVE add-ons differ only inside their own sites or the earlier lane's sites
  (the generator region moves when the 168-byte-larger blob no longer fits the old 0xFF run), and the region holds the
  q14 blob byte for byte.
- `x3/tools/k1.py` `h1_ranges32()`: the LIVE region search now also avoids lane H1's LEVEL255/EVTOTAL bytes read with
  the IPS32 decoder. `h1_ranges()` parses H1's IPS32 file as plain IPS and returned nothing useful, so with the larger
  blob Heart & Soul's FACILITYHACKMONS region landed on LEVEL255's bytes at 0x1E68000 (first run: 7 FAILs). The old
  function is still used for the K1 block regions, so non-LIVE add-ons are unchanged.

## Gate (`gate.sh`, `gate.out`): GATE PASS
- Packaging and SHA-1 proofs: fr 7 hacks, em 6, x3 3, every hack 0 failed (singles, pairs both orders, LIVE/POOL/mixed sets on
  the plain hack and its Un-Nerf build, all-blocks IPS).
- build.sh all blocks = the packaged LIVE lane set and build.sh none = the plain hack, all 16 hacks.
- Unicorn (every LIVE hook + blob, output = livegen.c): fr 2304 cases / 2216 calls, em 3216 / 2832, x3 1872 / 1680, 0 failures.
  Deepest stack 1200 B (Heart & Soul REMATCH); a game run must confirm it is harmless.
- Several hack tables have more than 200 damaging moves (Unbound 215, Radical Red 216, Elite Redux 214, ...): the C
  generator takes its uncached path there (R5's fallback); the outputs are the same either way.

Supersedes: `gen3-hacks-live/{fr,em,x3}` (K3), `gen3-hacks-live-q13/{em,x3}` (Q2) and `gen3-hacks-live-r1/fr` (R1) for
every hack, except Heart & Soul's FACILITYHACKMONS (LIVE), whose newest build is `gen3-hacks-live-p2-l2`.
